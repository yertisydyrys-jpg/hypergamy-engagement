"""Dispatch YouTube collection and decrypt the private review only on this machine."""
import argparse
import json
import os
import secrets
import subprocess
import tempfile
import time
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from nacl.public import PrivateKey, PublicKey, SealedBox

import collect_youtube_api as yt

REPO = "yertisydyrys-jpg/hypergamy-engagement"
WORKFLOW = f"repos/{REPO}/actions/workflows/youtube.yml"
ARTIFACT = "youtube-encrypted"


def runner():
    """Executed only by the manual GitHub Actions workflow."""
    recipient = PublicKey(bytes.fromhex(os.environ["RECIPIENT"]))
    prior = json.loads(os.environ["PRIOR"])
    for query in yt.QUERIES:
        count, ranks = prior[query]
        if not (0 <= count <= yt.TARGET and count <= len(ranks)):
            raise yt.ReviewError("Invalid prior counts.")
    posts, skipped, review = [], [], []
    api, execute = yt.client()
    yt.extend(api, execute, posts, skipped, review, prior)
    payload = json.dumps([posts, skipped, review]).encode()
    Path("youtube.sealed").write_bytes(SealedBox(recipient).encrypt(payload))
    print(f"Encrypted {len(posts)} new candidate(s) and {len(skipped)} skipped positions.")


def gh(*args, payload=None):
    """Do not forward credential-bearing diagnostics or any raw API response to logs."""
    result = subprocess.run(
        ["gh", *args], input=payload, capture_output=True, timeout=60,
    )
    if result.returncode:
        denied = b"403" in result.stderr or b"403" in result.stdout
        reason = "HTTP 403. Check Actions permissions." if denied else "Check gh auth status and Actions access."
        raise yt.ReviewError(f"GitHub {args[0]} failed. {reason}")
    return result.stdout


def dispatch(inputs):
    body = json.dumps({"ref": "main", "inputs": inputs}).encode()
    gh("api", WORKFLOW + "/dispatches", "--method", "POST", "--input", "-", payload=body)
    title = "YouTube " + inputs["request_id"]
    run = None
    for _ in range(120):
        time.sleep(6)
        if not run:
            url = WORKFLOW + "/runs?event=workflow_dispatch&branch=main&per_page=30"
            runs = json.loads(gh("api", url))["workflow_runs"]
            run = next((r for r in runs if r["display_title"] == title), None)
            if not run:
                continue
            print(f"https://github.com/{REPO}/actions/runs/{run['id']}", flush=True)
        else:
            run = json.loads(gh("api", f"repos/{REPO}/actions/runs/{run['id']}"))
        if run["status"] == "completed":
            if run["conclusion"] != "success":
                raise yt.ReviewError("The collection job did not succeed. Check its log. Local files unchanged.")
            return run["id"]
    raise yt.ReviewError("Timed out waiting for GitHub Actions. Check the run before retrying.")


def wait_for_zip(run_id, timeout=900):
    """Keep the one-time private key alive while the user downloads the original ZIP."""
    name = f"youtube-{run_id}.zip"
    path = yt.ROOT / name
    print(f"Automatic download failed. Do not rerun collection or close this process. "
          f"Download the {ARTIFACT} ZIP from the Actions run and save it "
          f"as {name} in the repository root within {timeout // 60} minutes.", flush=True)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with ZipFile(path) as archive:
                if (archive.namelist() != ["youtube.sealed"] or
                        archive.getinfo("youtube.sealed").file_size > 25 * 1024 * 1024):
                    raise yt.ReviewError("Unexpected artifact contents. No review files written.")
                return archive.read("youtube.sealed")
        except (FileNotFoundError, BadZipFile, PermissionError):
            # Browsers can create the file before the download has completed.
            time.sleep(2)
    raise yt.ReviewError("Timed out waiting for the encrypted ZIP. No review files written.")


def download(run_id):
    try:
        with tempfile.TemporaryDirectory(dir=yt.ROOT) as folder:
            gh("run", "download", str(run_id), "--repo", REPO, "--name", ARTIFACT, "--dir", folder)
            return (Path(folder) / "youtube.sealed").read_bytes()
    except (yt.ReviewError, subprocess.TimeoutExpired, FileNotFoundError):
        return wait_for_zip(run_id)


def collect(action):
    posts, skipped, review = yt.prepare(action)
    prior = yt.history(posts, skipped)
    if all(count == yt.TARGET for count, _ in prior.values()):
        print("Both queries are full. No dispatch necessary.")
        return
    private = PrivateKey.generate()
    inputs = {
        "request_id": secrets.token_hex(12),
        "recipient": bytes(private.public_key).hex(),
        "prior": json.dumps(prior, separators=(",", ":")),
    }
    run_id = dispatch(inputs)
    new_posts, new_skipped, new_review = json.loads(SealedBox(private).decrypt(download(run_id)))
    if yt.prepare(action) != (posts, skipped, review):
        raise yt.ReviewError("The local review changed while collecting. No files written.")
    posts.extend(new_posts)
    skipped.extend(new_skipped)
    review.extend(new_review)
    # Check that the new records extend the saved ranks without overlap or gaps.
    yt.history(posts, skipped)
    ids = [p["video_id"] for p in posts]
    if len(set(ids)) != len(ids) or sorted(ids) != sorted(r["video_id"] for r in review):
        raise yt.ReviewError("Duplicate or mismatched video IDs. No files written.")
    yt.save(action, posts, skipped, review)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("collect", "refill", "runner"))
    args = parser.parse_args()
    if args.action == "runner":
        runner()
    else:
        collect(args.action)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except yt.ReviewError as exc:
        raise SystemExit(str(exc)) from None
    except FileNotFoundError as exc:
        if exc.filename == "gh":
            raise SystemExit("Install the GitHub CLI and sign in with gh auth login.") from None
        raise SystemExit("Missing review or encrypted artifact. Check the run and local files.") from None
    except Exception as exc:
        raise SystemExit(f"Private collection stopped ({type(exc).__name__}).") from None
