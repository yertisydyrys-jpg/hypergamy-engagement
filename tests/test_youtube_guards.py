"""Offline safety checks for the optional YouTube collector."""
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
    assert collector.POST_FIELDS == fields


def test_existing_review_blocks_recollection(tmp_path, monkeypatch):
    monkeypatch.setattr(collector, "REVIEW", tmp_path / "review.csv")
    monkeypatch.setattr(collector, "FINAL", tmp_path / "final.csv")
    collector.REVIEW.touch()
    monkeypatch.setattr(sys, "argv", ["collect_youtube_api.py", "collect"])
    with pytest.raises(collector.ReviewError, match="Prior collection"):
        collector.main()
    assert collector.REVIEW.read_bytes() == b""


def test_api_error_hides_untrusted_message():
    from types import SimpleNamespace

    failure = SimpleNamespace(
        resp=SimpleNamespace(status=403),
        content=b'{"error":{"message":"private","errors":[{"reason":"quotaExceeded"}]}}',
    )
    message = collector.api_error(failure)
    assert "quota" in message and "403" in message and "private" not in message
    failure.content = b"private proxy failure"
    assert "private" not in collector.api_error(failure)


def test_checker_stops_without_credentials(monkeypatch):
    import subprocess

    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    result = subprocess.run([sys.executable, str(collector.ROOT / "check_youtube_api.py")],
                            capture_output=True, text=True)
    assert result.returncode != 0
    assert "YOUTUBE_API_KEY is missing" in result.stderr
    assert not result.stdout


def test_empty_search_does_not_block_retry(monkeypatch, tmp_path):
    for name in ("CANDIDATES", "SKIPPED", "REVIEW", "FINAL"):
        monkeypatch.setattr(collector, name, tmp_path / getattr(collector, name).name)
    monkeypatch.setattr(collector, "client", lambda: (None, None))
    monkeypatch.setattr(collector, "extend", lambda *args: None)
    monkeypatch.setattr(sys, "argv", ["collect_youtube_api.py", "collect"])
    with pytest.raises(collector.ReviewError, match="no items"):
        collector.main()
    assert not list(tmp_path.iterdir())
