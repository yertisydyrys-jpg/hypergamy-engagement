
import json
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_smoke_benchmark():
    path = ROOT / "data/benchmark/raw/smoke_test.jsonl"

    with path.open(encoding="utf-8") as file:
        rows = [json.loads(line) for line in file]

    assert len(rows) == 9

    groups = defaultdict(list)

    for row in rows:
        assert len(row["results"]) == 20

        assert row["error_count"] == sum(
            x["error"] for x in row["results"]
        )

        assert row["elapsed_seconds"] > 0
        assert row["throughput_rps"] > 0

        assert all(
            x["latency_ms"] >= 0
            for x in row["results"]
        )

        groups[(row["phase"], row["repeat"])].append(row)

    assert len(groups) == 3

    for group in groups.values():
        assert len(group) == 3

        assert {r["method"] for r in group} == {
            "sequential",
            "thread_pool",
            "async_io",
        }

        expected = {
            x["request_id"]: x["status"]
            for x in group[0]["results"]
        }

        assert len(expected) == 20

        for row in group:
            actual = {
                x["request_id"]: x["status"]
                for x in row["results"]
            }

            assert actual == expected


if __name__ == "__main__":
    test_smoke_benchmark()
    print("PASS: 9 runs, 180 requests")
    print("PASS: Identical workloads")
    print("PASS: Identical HTTP statuses")
    print("PASS: Valid latency and throughput")
    print("PASS: Consistent error counts")
