"""Collect ranked YouTube candidates. Only the local reviewer assigns topics."""
import argparse
import csv
import hashlib
import json
import logging
import os
import re
import ssl
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/real"
CANDIDATES = DATA / "youtube_candidates.csv"
SKIPPED = DATA / "youtube_skipped.csv"
REVIEW = ROOT / "youtube_review_LOCAL.csv"
FINAL = DATA / "youtube_posts.csv"
QUERIES = ("hypergamy", "гипергамия")
TARGET = 25
TOPICS = {"Female Perspectives on Hypergamy", "Male Perspectives on Hypergamy",
          "Neutral/Analytical"}
POST_FIELDS = ("post_id", "platform", "url", "published_date", "collected_at",
               "views", "likes", "comments", "shares", "hashtags", "topic",
               "search_query", "age_days", "duration_sec", "note")
RANK_FIELDS = ("position", "query", "video_id")
REVIEW_FIELDS = ("video_id", "url", "title", "topic")


class ReviewError(Exception):
    """Safe, local validation message for the reviewer."""


def read_csv(path, fields):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if tuple(reader.fieldnames or ()) != fields:
            raise ReviewError(f"Unexpected columns in {path.name}. Keep the original header.")
        return list(reader)


def write_csv(path, fields, rows):
    temp = path.with_suffix(".csv.tmp")
    with temp.open("x", encoding="utf-8-sig" if path == REVIEW else "utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    temp.replace(path)


def transport():
    """Honor the environment proxy and its CA, and never forward the key on redirects."""
    import httplib2
    import socks  # noqa: F401 -- required for httplib2 to honor HTTPS_PROXY

    ca = (os.environ.get("SSL_CERT_FILE") or os.environ.get("REQUESTS_CA_BUNDLE")
          or ssl.get_default_verify_paths().cafile)
    http = httplib2.Http(timeout=30, ca_certs=ca)
    http.follow_redirects = False
    return http


def api_error(exc):
    """Translate known API error codes without echoing the response, headers or URI."""
    hints = {
        "keyInvalid": "Replace the invalid key in the environment settings.",
        "API_KEY_INVALID": "Replace the invalid key in the environment settings.",
        "accessNotConfigured": "Enable YouTube Data API v3 in the key's Google Cloud project.",
        "SERVICE_DISABLED": "Enable YouTube Data API v3 in the key's Google Cloud project.",
        "quotaExceeded": "Daily quota exhausted. Wait for the quota reset.",
        "dailyLimitExceeded": "Daily quota exhausted. Wait for the quota reset.",
        "rateLimitExceeded": "Rate limited. Retry later.",
        "ipRefererBlocked": "Check application restrictions for this runtime.",
        "API_KEY_SERVICE_BLOCKED": "Check whether this key permits YouTube Data API v3.",
        "API_KEY_IP_ADDRESS_BLOCKED": "Check allowed outbound IP addresses for this key.",
        "API_KEY_HTTP_REFERRER_BLOCKED": "Check application restrictions for this runtime.",
    }
    status = exc.resp.status
    try:
        error = json.loads(exc.content)["error"]
        for detail in error.get("details", []) + error.get("errors", []):
            if detail.get("reason") in hints:
                return f"HTTP {status}: {hints[detail['reason']]}"
    except (ValueError, KeyError, TypeError, AttributeError):
        pass
    return f"HTTP {status}: YouTube request failed. Check API permissions and quota."


def client():
    try:
        key = os.environ["YOUTUBE_API_KEY"].strip()
    except KeyError:
        key = ""
    if not key:
        raise SystemExit("YOUTUBE_API_KEY is missing. Collection stopped.")
    if not re.fullmatch(r"[A-Za-z0-9_-]+", key):
        raise SystemExit("YOUTUBE_API_KEY must contain only the value, without quotes or assignment.")
    try:
        from googleapiclient.discovery import build
        from googleapiclient.errors import HttpError
        import isodate  # noqa: F401

        http = transport()
        api = build("youtube", "v3", http=http, static_discovery=True, cache_discovery=False)
    except ImportError:
        raise SystemExit("Run python -m pip install -r requirements-collect.txt") from None
    except Exception:
        raise SystemExit("Cannot initialize YouTube client. Check dependencies and TLS settings.") from None

    def execute(request):
        if not request.uri.startswith("https://youtube.googleapis.com/youtube/v3/"):
            raise SystemExit("Unexpected YouTube endpoint. No request sent.")
        disabled = logging.root.manager.disable
        logging.disable(logging.CRITICAL)
        request.headers["X-Goog-Api-Key"] = key
        try:
            return request.execute(num_retries=2)
        except HttpError as exc:
            raise SystemExit(api_error(exc)) from None
        except ssl.SSLError:
            raise SystemExit("TLS verification failed. Check SSL_CERT_FILE and proxy CA.") from None
        except Exception as exc:
            raise SystemExit(f"YouTube request failed ({type(exc).__name__}). Check network and proxy.") from None
        finally:
            request.headers.pop("X-Goog-Api-Key", None)
            logging.disable(disabled)

    return api, execute


def candidate(item, query, position, today):
    """Return a sanitized post and a local review row, or a reason for exclusion."""
    import isodate

    if not item:
        return None, "unavailable"
    if item.get("status", {}).get("privacyStatus") != "public":
        return None, "not_public"
    snippet = item.get("snippet", {})
    try:
        duration = int(isodate.parse_duration(item["contentDetails"]["duration"]).total_seconds())
        published = datetime.fromisoformat(snippet["publishedAt"]).astimezone(timezone.utc).date()
    except (KeyError, TypeError, ValueError, OverflowError):
        return None, "invalid_metadata"
    if duration <= 240:
        return None, "duration_le_240"
    stats = item.get("statistics", {})
    metrics = {"views": "viewCount", "likes": "likeCount", "comments": "commentCount"}
    counts = {field: str(int(stats[name])) if stats.get(name) is not None else ""
              for field, name in metrics.items()}
    flags = {"likes": "likes_hidden", "comments": "comments_off", "views": "views_missing"}
    title = " ".join(snippet.get("title", "").split())
    text = title + " " + snippet.get("description", "")
    tags = dict.fromkeys(re.findall(r"(?<!\w)#\w+", text))
    url = "https://www.youtube.com/watch?v=" + item["id"]
    post = dict(position=position, video_id=item["id"], platform="YouTube", url=url,
                published_date=published.isoformat(), collected_at=today.isoformat(),
                **counts, shares="", hashtags=" ".join(tags), topic="", search_query=query,
                age_days=(today - published).days, duration_sec=duration,
                note="|".join(flag for name, flag in flags.items() if counts[name] == ""))
    if title.startswith(("=", "+", "-", "@")):
        title = "'" + title
    return post, dict(video_id=item["id"], url=url, title=title, topic="")


def fingerprint(video_id):
    return hashlib.sha256(video_id.encode("ascii")).hexdigest()[:32]


def history(posts, skipped):
    """Keep public dispatch inputs free of titles, URLs, labels and raw video IDs."""
    result = {}
    for query in QUERIES:
        selected = [p for p in posts if p["search_query"] == query]
        rows = selected + [s for s in skipped if s["query"] == query]
        rows.sort(key=lambda row: int(row["position"]))
        if any(int(row["position"]) != i for i, row in enumerate(rows, 1)):
            raise ReviewError("Missing or duplicate rank. Restore the previous collection.")
        result[query] = [len(selected), [fingerprint(row["video_id"]) for row in rows]]
    return result


def extend(api, execute, posts, skipped, review, prior=None):
    """Replay prior ranks before filling vacancies. Do not remeasure reviewed posts."""
    if prior is None:
        prior = history(posts, skipped)
    seen = {digest for _, ranks in prior.values() for digest in ranks}
    for query in QUERIES:
        count, previous = prior[query]
        position = 0
        token = None
        tokens = set()
        while count < TARGET:
            page = execute(api.search().list(
                part="snippet", q=query, type="video", order="relevance", maxResults=50,
                pageToken=token, fields="nextPageToken,items(id(videoId))",
            ))
            ids = [r["id"]["videoId"] for r in page.get("items", [])]
            new = []
            for video_id in ids:
                position += 1
                if position <= len(previous):
                    if previous[position - 1] != fingerprint(video_id):
                        raise ReviewError("Search order changed. Prior files have been preserved.")
                else:
                    new.append((position, video_id))
            batch = list(dict.fromkeys(v for _, v in new if fingerprint(v) not in seen))
            items = {}
            if batch:
                response = execute(api.videos().list(part="snippet,contentDetails,statistics,status",
                                                     id=",".join(batch)))
                items = {item["id"]: item for item in response.get("items", [])}
            today = datetime.now(timezone.utc).date()
            for rank, vid in new:
                if count == TARGET:
                    break
                if fingerprint(vid) in seen:
                    post, detail = None, "duplicate"
                else:
                    post, detail = candidate(items.get(vid), query, rank, today)
                seen.add(fingerprint(vid))
                if post is None:
                    skipped.append(dict(position=rank, query=query, video_id=vid, reason=detail))
                else:
                    posts.append(post)
                    review.append(detail)
                    count += 1
            token = page.get("nextPageToken")
            if not token:
                if position < len(previous):
                    raise ReviewError("Search ended before the prior ranks. Files unchanged.")
                break
            if token in tokens:
                raise ReviewError("Repeated pagination cursor. Files unchanged.")
            tokens.add(token)


def load_review(require_complete):
    posts = read_csv(CANDIDATES, POST_FIELDS + ("position", "video_id"))
    if len({p["video_id"] for p in posts}) != len(posts):
        raise ReviewError("Duplicate candidate ID. Restore the original file.")
    skipped = read_csv(SKIPPED, RANK_FIELDS + ("reason",))
    review = read_csv(REVIEW, REVIEW_FIELDS)
    by_id = {row["video_id"]: row for row in review}
    if len(by_id) != len(review) or not by_id.keys() <= {p["video_id"] for p in posts}:
        raise ReviewError("Duplicate or unknown review ID. Restore the original IDs.")
    kept = []
    for post in posts:
        row = by_id.get(post["video_id"])
        if row is None:
            skipped.append(dict(position=post["position"], query=post["search_query"],
                                video_id=post["video_id"], reason="off_topic"))
            continue
        if row["url"] != post["url"] or row["topic"] is None:
            raise ReviewError("Review URL or columns changed. Edit only topic or delete the row.")
        topic = row["topic"].strip()
        if topic not in TOPICS and (require_complete or topic):
            raise ReviewError("Missing or invalid review topic. Check README.md.")
        post["topic"] = topic
        kept.append(post)
    return kept, skipped, review


def report(posts, skipped):
    print(f"Retained {len(posts)}/{len(QUERIES)*TARGET}. Pending review: "
          f"{sum(not p['topic'] for p in posts)}.")
    for query in QUERIES:
        print(query, sum(p["search_query"] == query for p in posts))
    for field in ("likes", "comments"):
        print(f"Missing {field}: {sum(p[field] == '' for p in posts)}")
    print("Missing either:", sum(p["likes"] == "" or p["comments"] == "" for p in posts))
    reasons = Counter(row["reason"] for row in skipped)
    for name in sorted(set(reasons) | {"duration_le_240", "off_topic"}):
        print(f"Skipped {name}: {reasons[name]}")


def prepare(action):
    if action != "report" and FINAL.exists():
        raise ReviewError("Final export already exists. Refusing to overwrite it.")
    if action == "collect":
        if any(p.exists() for p in (CANDIDATES, SKIPPED, REVIEW)):
            raise ReviewError("Prior collection exists. Use report or refill.")
        return [], [], []
    return load_review(require_complete=action != "report")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("collect", "report", "refill", "finalize"))
    parser.add_argument("--confirm-review", action="store_true")
    args = parser.parse_args()

    posts, skipped, review = prepare(args.action)
    if args.action == "report":
        report(posts, skipped)
        return
    if args.action == "finalize":
        if not args.confirm_review or not posts:
            raise ReviewError("A nonempty reviewed sample and --confirm-review are required.")
    else:
        api, execute = client()
        extend(api, execute, posts, skipped, review)
    save(args.action, posts, skipped, review)


def save(action, posts, skipped, review):
    if action == "collect" and not posts and not skipped:
        raise ReviewError("Both searches returned no items. No files written. Check API access.")
    DATA.mkdir(parents=True, exist_ok=True)
    posts.sort(key=lambda p: (QUERIES.index(p["search_query"]), int(p["position"])))
    skipped.sort(key=lambda p: (QUERIES.index(p["query"]), int(p["position"])))
    for index, post in enumerate(posts, 1):
        post["post_id"] = f"yt{index:03d}"
    write_csv(CANDIDATES, POST_FIELDS + ("position", "video_id"), posts)
    write_csv(SKIPPED, RANK_FIELDS + ("reason",), skipped)
    if action == "finalize":
        write_csv(FINAL, POST_FIELDS, [{field: p[field] for field in POST_FIELDS} for p in posts])
    else:
        write_csv(REVIEW, REVIEW_FIELDS, review)
    report(posts, skipped)
    if action != "finalize":
        print(f"Review topics in {REVIEW.name}. The analysis input is unchanged.")


if __name__ == "__main__":
    os.umask(0o077)
    try:
        main()
    except (OSError, csv.Error) as exc:
        raise SystemExit(f"Local file or connection error ({type(exc).__name__}).") from None
    except ReviewError as exc:
        raise SystemExit(str(exc)) from None
    except Exception as exc:
        # API exceptions may contain URLs or headers. Do not print their contents.
        status = getattr(getattr(exc, "resp", None), "status", "unknown")
        raise SystemExit(f"Collection stopped ({type(exc).__name__}, HTTP {status}).") from None
