"""
Automated YouTube Comment Handler (Keyword Rules + Optional AI Hook).

Fetches recent top-level comment threads on the channel, skips self-comments
and already-replied threads, generates concise replies using fixed keyword
rules and/or an optional local Ollama AI endpoint, and posts replies via the
YouTube Data API v3 (`youtube.force-ssl` scope).

Dedup record:
  secrets/replied_comments.json   (gitignored)

Usage:
  python motion_engine/handle_comments.py --dry-run
  python motion_engine/handle_comments.py --mode keywords
  python motion_engine/handle_comments.py --mode hybrid --max-videos 10 --max-replies 20
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from config_loader import load_config

CFG = load_config()
CHANNEL_NAME = CFG["channel_name"]
CHANNEL_HANDLE = CFG["channel_handle"]

BASE_DIR = Path(__file__).resolve().parent.parent
SECRETS_DIR = BASE_DIR / "secrets"
CLIENT_SECRET = SECRETS_DIR / "youtube_client_secret.json"
TOKEN_PATH = SECRETS_DIR / "token.json"
REPLIED_LOG = SECRETS_DIR / "replied_comments.json"

READ_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]
WRITE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/youtube.force-ssl",
]

KEYWORD_RULES: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"(?i)(song|music|bgm|track)"),
        f"BGM: Original code-generated audio by {CHANNEL_NAME}! 🎵",
    ),
    (
        re.compile(r"(?i)(answer|solution|which one|correct)"),
        "Check the timer at the end of the video for the full breakdown! 🧠",
    ),
    (
        re.compile(r"(?i)(part 2|more|next)"),
        "New challenge dropping soon! Make sure to subscribe! 🚀",
    ),
    (
        re.compile(r"(?i)^(a|b|c|1|2|3)$"),
        "Great guess! Let us know if you got 3/3! 👇",
    ),
    (
        re.compile(r"(?i)^(blue|yellow|purple|red)$"),
        "Locked in! Watch till the end to see if your color wins! 🏆",
    ),
]


def get_youtube_service(require_write: bool = True):
    if not CLIENT_SECRET.exists():
        raise FileNotFoundError(
            f"Missing OAuth JSON: {CLIENT_SECRET}\nSee secrets/README.md for setup."
        )

    needed_scope = (
        "https://www.googleapis.com/auth/youtube.force-ssl"
        if require_write
        else "https://www.googleapis.com/auth/youtube.readonly"
    )
    target_scopes = WRITE_SCOPES if require_write else READ_SCOPES

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
        if creds and creds.scopes and needed_scope not in creds.scopes:
            print(f">>> Existing token lacks {needed_scope}. Re-authorizing...")
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print(f">>> Opening browser to authorize {CHANNEL_NAME} ({CHANNEL_HANDLE})...")
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), target_scopes)
            creds = flow.run_local_server(port=0)
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def load_replied_ids() -> dict[str, dict[str, str]]:
    if not REPLIED_LOG.exists():
        return {}
    try:
        data = json.loads(REPLIED_LOG.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (json.JSONDecodeError, OSError):
        return {}


def save_replied_ids(records: dict[str, dict[str, str]]) -> None:
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    REPLIED_LOG.write_text(json.dumps(records, indent=2), encoding="utf-8")


def match_keyword_reply(comment_text: str) -> str | None:
    cleaned = comment_text.strip()
    for pattern, reply in KEYWORD_RULES:
        if pattern.search(cleaned):
            return reply
    return None


def generate_ai_reply(comment_text: str) -> str:
    """
    Optional AI reply hook (local Ollama endpoint via OLLAMA_URL / OLLAMA_MODEL).
    Enforces a strict 20-word cap and returns "" when no endpoint is configured.
    """
    ollama_url = os.environ.get("OLLAMA_URL", "").strip()
    if not ollama_url:
        return ""
    model = os.environ.get("OLLAMA_MODEL", "llama3.2:1b")
    prompt = (
        f"Reply warmly and playfully as YouTube Shorts channel {CHANNEL_NAME} "
        f"to this viewer comment in 12 words or fewer. No links, no hashtags.\n"
        f"Comment: {comment_text.strip()[:240]}\nReply:"
    )
    payload = json.dumps({"model": model, "prompt": prompt, "stream": False}).encode("utf-8")
    req = urllib.request.Request(
        f"{ollama_url.rstrip('/')}/api/generate",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            text = str(data.get("response", "")).strip().replace("\n", " ")
            words = text.split()
            return " ".join(words[:20]) if words else ""
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError):
        return ""


def choose_reply(comment_text: str, mode: str) -> str | None:
    if mode == "keywords":
        return match_keyword_reply(comment_text)
    if mode == "ai":
        return generate_ai_reply(comment_text) or None
    # hybrid: keywords first, then AI fallback
    return match_keyword_reply(comment_text) or (generate_ai_reply(comment_text) or None)


def get_my_channel_id(yt) -> str:
    resp = yt.channels().list(part="id", mine=True).execute()
    items = resp.get("items", [])
    if not items:
        raise RuntimeError("No YouTube channel found for authorized account.")
    return items[0]["id"]


def get_recent_video_ids(yt, channel_id: str, max_videos: int) -> set[str]:
    ch = yt.channels().list(part="contentDetails", id=channel_id).execute()
    uploads_id = (
        ch.get("items", [{}])[0]
        .get("contentDetails", {})
        .get("relatedPlaylists", {})
        .get("uploads")
    )
    if not uploads_id:
        return set()
    resp = yt.playlistItems().list(
        part="contentDetails",
        playlistId=uploads_id,
        maxResults=min(50, max(1, max_videos)),
    ).execute()
    return {
        item["contentDetails"]["videoId"]
        for item in resp.get("items", [])
        if "contentDetails" in item
    }


def handle_comments(
    dry_run: bool = False,
    mode: str = "hybrid",
    max_videos: int = 10,
    max_replies: int = 20,
) -> None:
    yt = get_youtube_service(require_write=not dry_run)
    channel_id = get_my_channel_id(yt)
    allowed_videos = get_recent_video_ids(yt, channel_id, max_videos)
    replied = load_replied_ids()

    try:
        threads_resp = yt.commentThreads().list(
            part="snippet,replies",
            allThreadsRelatedToChannelId=channel_id,
            maxResults=50,
            order="time",
        ).execute()
    except HttpError as exc:
        print(f"ERROR fetching comments: {exc}", file=sys.stderr)
        sys.exit(1)

    threads = threads_resp.get("items", [])
    print(f"Fetched {len(threads)} recent comment thread(s) for {CHANNEL_NAME} ({mode}, dry_run={dry_run}).")

    acted = 0
    for th in threads:
        if acted >= max_replies:
            print(f"Reached max replies cap ({max_replies}). Stopping for quota safety.")
            break

        thread_id = th["id"]
        top_snip = th["snippet"]["topLevelComment"]["snippet"]
        comment_id = th["snippet"]["topLevelComment"]["id"]
        video_id = th["snippet"].get("videoId", "")
        author_id = top_snip.get("authorChannelId", {}).get("value", "")
        author_name = top_snip.get("authorDisplayName", "viewer")
        text = top_snip.get("textOriginal") or top_snip.get("textDisplay") or ""

        if allowed_videos and video_id and video_id not in allowed_videos:
            continue
        if author_id == channel_id:
            continue
        if comment_id in replied:
            continue

        # Skip if we already replied in YouTube thread
        existing_replies = th.get("replies", {}).get("comments", [])
        if any(r["snippet"].get("authorChannelId", {}).get("value") == channel_id for r in existing_replies):
            continue

        reply_text = choose_reply(text, mode)
        if not reply_text:
            continue

        print(f"\n[{video_id}] {author_name}: {text!r}")
        print(f"  -> REPLY: {reply_text!r}")

        if dry_run:
            acted += 1
            continue

        try:
            yt.comments().insert(
                part="snippet",
                body={
                    "snippet": {
                        "parentId": thread_id,
                        "textOriginal": reply_text,
                    }
                },
            ).execute()
            replied[comment_id] = {
                "video_id": video_id,
                "reply": reply_text,
                "replied_at": datetime.datetime.now().isoformat(timespec="seconds"),
            }
            save_replied_ids(replied)
            acted += 1
        except HttpError as exc:
            print(f"  ERROR posting reply: {exc}", file=sys.stderr)
            if "quotaExceeded" in str(exc):
                print("STOPPED: Hit YouTube daily API quota.", file=sys.stderr)
                break

    action_word = "Proposed" if dry_run else "Posted"
    print(f"\nDONE: {action_word} {acted} reply/replies.")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Preview replies without posting")
    parser.add_argument(
        "--mode",
        choices=["keywords", "ai", "hybrid"],
        default="hybrid",
        help="Reply strategy (default: hybrid)",
    )
    parser.add_argument("--max-videos", type=int, default=10, help="Number of recent videos to check")
    parser.add_argument("--max-replies", type=int, default=20, help="Safety cap on replies per run")
    args = parser.parse_args()
    handle_comments(
        dry_run=args.dry_run,
        mode=args.mode,
        max_videos=args.max_videos,
        max_replies=args.max_replies,
    )


if __name__ == "__main__":
    main()
