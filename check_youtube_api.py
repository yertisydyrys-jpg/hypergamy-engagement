"""Verify YouTube Data API access without collecting or displaying video data."""
from src.collect_youtube_api import client


def main():
    api, execute = client()
    result = execute(api.videos().list(
        part="statistics", id="dQw4w9WgXcQ", fields="items(statistics(viewCount))",
    ))
    if not result.get("items"):
        raise SystemExit("YouTube answered but the check video was unavailable.")
    print("OK: YouTube Data API v3 accepted the request. No records written.")


if __name__ == "__main__":
    main()
