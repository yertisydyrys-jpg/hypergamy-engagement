
"""Controlled local HTTP API for reproducible benchmarking."""

import json
import time
import random
import argparse

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs


SEED = 42


def response_profile(request_id):
    """Generate identical response conditions for each request ID."""
    rng = random.Random(SEED + request_id)

    return {
        "delay_ms": rng.uniform(30.0, 120.0),
        "error": rng.random() < 0.02,
        "views": rng.randint(1000, 1000000),
        "likes": rng.randint(10, 1000),
        "comments": rng.randint(0, 100),
    }


class MockAPIHandler(BaseHTTPRequestHandler):

    protocol_version = "HTTP/1.1"

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")

        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)

        if parsed.path == "/health":
            self.send_json(200, {"status": "ok"})
            return

        if parsed.path != "/video":
            self.send_json(404, {"error": "Not found"})
            return

        params = parse_qs(parsed.query)

        try:
            request_id = int(params["id"][0])

            if request_id < 0:
                raise ValueError

        except (KeyError, ValueError, IndexError):
            self.send_json(400, {"error": "Invalid request ID"})
            return

        profile = response_profile(request_id)

        time.sleep(profile["delay_ms"] / 1000.0)

        if profile["error"]:
            self.send_json(
                503,
                {"error": "Simulated service unavailable"}
            )
            return

        self.send_json(
            200,
            {
                "video_id": request_id,
                "views": profile["views"],
                "likes": profile["likes"],
                "comments": profile["comments"],
            },
        )

    def log_message(self, format, *args):
        # Disable per-request logging during benchmarks.
        pass


def create_server(host="127.0.0.1", port=8765):
    return ThreadingHTTPServer(
        (host, port),
        MockAPIHandler
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    server = create_server(port=args.port)

    print(f"Mock API running on http://127.0.0.1:{args.port}")
    print(f"Random seed: {SEED}")
    print("Press Ctrl+C to stop.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
