"""Offline checks of Actions handoff. No real credentials or stored study fixtures."""
import os
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
pytest.importorskip("nacl")
pytest.importorskip("isodate")
import youtube_actions as remote  # noqa: E402

yt = remote.yt


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(yt, "DATA", tmp_path)
    for field in ("CANDIDATES", "SKIPPED", "REVIEW", "FINAL"):
        monkeypatch.setattr(yt, field, tmp_path / getattr(yt, field).name)

    def dispatch(inputs):
        assert set(inputs) == {"prior", "request_id", "recipient"}
        assert "title" not in inputs["prior"] and "topic" not in inputs["prior"]
        monkeypatch.setenv("PRIOR", inputs["prior"])
        monkeypatch.setenv("RECIPIENT", inputs["recipient"])
        remote.runner()
        return 1

    monkeypatch.setattr(remote, "dispatch", dispatch)
    monkeypatch.setattr(remote, "download", lambda _: Path("youtube.sealed").read_bytes())
    monkeypatch.setattr(yt, "TARGET", 1)
    return tmp_path


def test_encrypted_round_trip_and_refill(workspace, monkeypatch):
    api = Mock()
    api.search.return_value.list.side_effect = lambda **kw: kw
    api.videos.return_value.list.side_effect = lambda **kw: kw

    def execute(request):
        if "q" in request:
            assert request["maxResults"] == 50 and request["order"] == "relevance"
            if request["q"] == yt.QUERIES[0]:
                if not request["pageToken"]:
                    return {"items": [{"id": {"videoId": "short"}}], "nextPageToken": "next"}
                ids = ["first", "next"]
            else:
                ids = ["first", "second"]
            return {"items": [{"id": {"videoId": v}} for v in ids]}
        return {"items": [
            {"id": v, "status": {"privacyStatus": "public"},
             "snippet": {"publishedAt": "2026-01-01T00:00:00Z", "title": "private title"},
             "contentDetails": {"duration": "PT240S" if v == "short" else "PT241S"},
             "statistics": {"commentCount": "0"}}
            for v in reversed(request["id"].split(","))
        ]}

    monkeypatch.setattr(yt, "client", lambda: (api, execute))
    remote.collect("collect")
    posts, skipped, review = yt.load_review(False)
    assert [p["video_id"] for p in posts] == ["first", "second"]
    assert [p["reason"] for p in skipped] == ["duration_le_240", "duplicate"]
    assert posts[0]["likes"] == "" and posts[0]["comments"] == "0"
    assert b"private title" not in Path("youtube.sealed").read_bytes()
    assert b"private title" not in yt.CANDIDATES.read_bytes()
    assert not yt.FINAL.exists()
    with pytest.raises(yt.ReviewError, match="Missing or invalid"):
        remote.collect("refill")
    review[1]["topic"] = "Neutral/Analytical"
    yt.write_csv(yt.REVIEW, yt.REVIEW_FIELDS, review[1:])
    remote.collect("refill")
    kept, skipped, _ = yt.load_review(False)
    assert [p["video_id"] for p in kept] == ["next", "second"]
    assert kept[1]["topic"] == "Neutral/Analytical" and not kept[0]["topic"]
    assert sum(s["reason"] == "off_topic" for s in skipped) == 1


def test_missing_secret_stops_before_artifact(workspace, monkeypatch):
    monkeypatch.delenv("YOUTUBE_API_KEY", raising=False)
    with pytest.raises(SystemExit, match="YOUTUBE_API_KEY is missing"):
        remote.collect("collect")
    assert not list(workspace.iterdir())


def test_tampered_artifact_cannot_be_opened(workspace, monkeypatch):
    from nacl.exceptions import CryptoError
    monkeypatch.setattr(remote, "dispatch", lambda _: 1)
    monkeypatch.setattr(remote, "download", lambda _: os.urandom(256))
    with pytest.raises(CryptoError):
        remote.collect("collect")
    assert not list(workspace.iterdir())


def test_changed_ranks_stop_before_new_measurements():
    api = Mock()
    previous = yt.history([{"position": 1, "video_id": "a", "search_query": yt.QUERIES[0]}], [])
    with pytest.raises(yt.ReviewError, match="Search order changed"):
        yt.extend(api, lambda _: {"items": [{"id": {"videoId": "b"}}]}, [], [], [], previous)
    api.videos.assert_not_called()


def test_failed_download_reads_same_run_without_redispatch(monkeypatch, tmp_path):
    from zipfile import ZipFile

    monkeypatch.setattr(yt, "ROOT", tmp_path)
    download = Mock(side_effect=yt.ReviewError("Forbidden"))
    monkeypatch.setattr(remote, "gh", download)
    ciphertext = os.urandom(128)
    with ZipFile(tmp_path / "youtube-123.zip", "w") as archive:
        archive.writestr("youtube.sealed", ciphertext)
    assert remote.download(123) == ciphertext
    download.assert_called_once()
    assert not (tmp_path / "youtube.sealed").exists()


def test_unexpected_archive_member_rejected(tmp_path, monkeypatch):
    from zipfile import ZipFile

    monkeypatch.setattr(yt, "ROOT", tmp_path)
    with ZipFile(tmp_path / "youtube-456.zip", "w") as archive:
        archive.writestr("unexpected.csv", b"")
    with pytest.raises(yt.ReviewError, match="Unexpected artifact"):
        remote.wait_for_zip(456)
    assert not (tmp_path / "unexpected.csv").exists()
