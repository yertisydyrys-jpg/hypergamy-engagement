
"""Measured HTTP benchmark for sequential, threaded and async clients."""

import argparse
import asyncio
import json
import random
import time
import threading
import platform
import sys

from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import requests
import aiohttp


BASE_URL = "http://127.0.0.1:8765"
SEED = 42
TIMEOUT = 10

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "benchmark" / "raw"


def make_result(request_id, start, status, error):
    return {
        "request_id": request_id,
        "latency_ms": (time.perf_counter() - start) * 1000,
        "status": status,
        "error": error,
    }


def sync_request(session, request_id):
    start = time.perf_counter()
    status = None

    try:
        response = session.get(
            f"{BASE_URL}/video",
            params={"id": request_id},
            timeout=TIMEOUT,
        )

        status = response.status_code

        if status == 200:
            response.json()

        error = status != 200

    except (requests.RequestException, ValueError):
        error = True

    return make_result(request_id, start, status, error)


def sequential(request_ids):
    with requests.Session() as session:
        return [
            sync_request(session, request_id)
            for request_id in request_ids
        ]


def threaded(request_ids, workers):
    local = threading.local()
    sessions = []
    lock = threading.Lock()

    def task(request_id):
        if not hasattr(local, "session"):
            local.session = requests.Session()

            with lock:
                sessions.append(local.session)

        return sync_request(local.session, request_id)

    try:
        with ThreadPoolExecutor(max_workers=workers) as executor:
            return list(executor.map(task, request_ids))

    finally:
        for session in sessions:
            session.close()


async def async_request(session, semaphore, request_id):
    async with semaphore:
        start = time.perf_counter()
        status = None

        try:
            async with session.get(
                f"{BASE_URL}/video",
                params={"id": request_id},
            ) as response:

                status = response.status

                if status == 200:
                    await response.json()
                else:
                    await response.read()

                error = status != 200

        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            error = True

        return make_result(request_id, start, status, error)


async def asynchronous(request_ids, workers):
    semaphore = asyncio.Semaphore(workers)

    connector = aiohttp.TCPConnector(
        limit=workers,
        limit_per_host=workers,
    )

    timeout = aiohttp.ClientTimeout(total=TIMEOUT)

    async with aiohttp.ClientSession(
        connector=connector,
        timeout=timeout,
    ) as session:

        return await asyncio.gather(
            *[
                async_request(session, semaphore, request_id)
                for request_id in request_ids
            ]
        )


def run_batch(method, workers, request_ids):
    start = time.perf_counter()

    if method == "sequential":
        results = sequential(request_ids)

    elif method == "thread_pool":
        results = threaded(request_ids, workers)

    elif method == "async_io":
        results = asyncio.run(
            asynchronous(request_ids, workers)
        )

    else:
        raise ValueError(f"Unknown method: {method}")

    elapsed = time.perf_counter() - start

    errors = sum(row["error"] for row in results)
    total = len(results)

    return {
        "method": method,
        "workers": workers,
        "requests": total,
        "elapsed_seconds": elapsed,
        "throughput_rps": total / elapsed,
        "successful_rps": (total - errors) / elapsed,
        "error_count": errors,
        "error_rate": errors / total,
        "results": results,
    }


def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--sizes", nargs="+", type=int,
        default=[100, 300, 500]
    )

    parser.add_argument(
        "--workers", nargs="+", type=int,
        default=[4, 8, 16]
    )

    parser.add_argument("--repeats", type=int, default=10)
    parser.add_argument("--warmup", type=int, default=3)
    parser.add_argument("--output", default="benchmark.jsonl")

    args = parser.parse_args()

    if (
        min(args.sizes) < 1
        or min(args.workers) < 1
        or args.repeats < 1
        or args.warmup < 0
    ):
        parser.error("Invalid benchmark configuration")

    health = requests.get(
        f"{BASE_URL}/health",
        timeout=TIMEOUT
    )
    health.raise_for_status()

    OUT.mkdir(parents=True, exist_ok=True)
    output = OUT / args.output

    configurations = [("sequential", 1)]

    for workers in args.workers:
        configurations.append(("thread_pool", workers))
        configurations.append(("async_io", workers))

    rng = random.Random(SEED)

    metadata = {
        "seed": SEED,
        "python": sys.version,
        "os": platform.platform(),
        "processor": platform.processor(),
        "requests_version": requests.__version__,
        "aiohttp_version": aiohttp.__version__,
        "sizes": args.sizes,
        "workers": args.workers,
        "repeats": args.repeats,
        "warmup": args.warmup,
        "timeout_seconds": TIMEOUT,
    }

    metadata_path = output.with_suffix(".metadata.json")

    metadata_path.write_text(
        json.dumps(metadata, indent=2),
        encoding="utf-8"
    )

    run_id = 0

    with output.open("w", encoding="utf-8") as file:

        for size in args.sizes:

            for phase, count in [
                ("warmup", args.warmup),
                ("eval", args.repeats),
            ]:

                for repeat in range(count):

                    # Identical workload for every method
                    # within the same experimental block.
                    offset = (
                        size * 100000
                        + repeat * size
                        + (10000000 if phase == "warmup" else 0)
                    )

                    request_ids = list(
                        range(offset, offset + size)
                    )

                    order = configurations.copy()
                    rng.shuffle(order)

                    for method, workers in order:

                        run_id += 1

                        result = run_batch(
                            method, workers, request_ids
                        )

                        result.update({
                            "run_id": run_id,
                            "phase": phase,
                            "repeat": repeat,
                            "batch_size": size,
                        })

                        file.write(
                            json.dumps(result) + "\n"
                        )
                        file.flush()

                        print(
                            f"{run_id:03d} | "
                            f"{phase:6s} | "
                            f"{method:12s} | "
                            f"workers={workers:2d} | "
                            f"n={size:3d} | "
                            f"time={result['elapsed_seconds']:.2f}s | "
                            f"rps={result['throughput_rps']:.2f} | "
                            f"errors={result['error_count']}",
                            flush=True
                        )

    print(f"\nResults saved to: {output}")
    print(f"Metadata saved to: {metadata_path}")


if __name__ == "__main__":
    main()
