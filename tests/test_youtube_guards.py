"""Safety checks for the optional collector. No credentials, API calls or fixtures."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import collect_youtube_api as collector  # noqa: E402


def test_missing_key_stops_before_optional_imports(monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="YOUTUBE_API_KEY is missing"):
        collector.client()


def test_review_columns_not_in_export():
    assert not {"title", "channel", "description", "video_id", "position"} & set(collector.POST_FIELDS)
    with (collector.DATA / "posts.csv").open(encoding="utf-8") as stream:
        fields = tuple(stream.readline().strip().split(","))
    assert collector.POST_FIELDS == fields + ("duration_sec", "note")


def test_existing_review_blocks_recollection(tmp_path, monkeypatch):
    monkeypatch.setattr(collector, "REVIEW", tmp_path / "review.csv")
    collector.REVIEW.touch()
    monkeypatch.setattr(sys, "argv", ["collect_youtube_api.py", "collect"])
    with pytest.raises(collector.ReviewError, match="Prior collection"):
        collector.main()
    assert collector.REVIEW.read_bytes() == b""
