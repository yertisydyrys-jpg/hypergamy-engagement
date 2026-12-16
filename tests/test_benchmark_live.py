import threading
import math

import pytest

from src import benchmark
from src.mock_api_server import create_server, response_profile


@pytest.fixture
def mock_api(monkeypatch):
    server = create_server(
        host="127.0.0.1",
        port=0,
    )

    thread = threading.Thread(
        target=server.serve_forever,
        daemon=True,
    )
    thread.start()

    port = server.server_address[1]

    monkeypatch.setattr(
        benchmark,
        "BASE_URL",
        f"http://127.0.0.1:{port}",
    )

    try:
        yield
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)


def test_response_profile_deterministic():
    assert response_profile(42) == response_profile(42)


def test_response_profile_delay():
    for request_id in range(100):
        profile = response_profile(request_id)
        assert 30 <= profile["delay_ms"] <= 120


def test_live_benchmark(mock_api):
    request_ids = list(range(20))

    configurations = [
        ("sequential", 1),
        ("thread_pool", 4),
        ("async_io", 4),
    ]

    expected = {
        request_id: (
            503 if response_profile(request_id)["error"]
            else 200
        )
        for request_id in request_ids
    }

    for method, workers in configurations:
        result = benchmark.run_batch(
            method,
            workers,
            request_ids,
        )

        assert result["requests"] == 20
        assert len(result["results"]) == 20
        assert result["elapsed_seconds"] > 0
        assert result["throughput_rps"] > 0

        actual = {
            row["request_id"]: row["status"]
            for row in result["results"]
        }

        assert actual == expected

        assert result["error_count"] == sum(
            status != 200
            for status in expected.values()
        )

        assert all(
            math.isfinite(row["latency_ms"])
            and row["latency_ms"] >= 0
            for row in result["results"]
        )