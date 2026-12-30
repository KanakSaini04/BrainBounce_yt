r"""
Read-only YouTube Channel Inspector for BrainBounce_yt (@BrainBounce_yt).

Lists channel stats (subscribers, total views, video count) and recent videos
(including Private / Unlisted / Public) with views, likes, comments, and status.

Uses:
  secrets\youtube_client_secret.json
  secrets\token.json

Usage:
  python check_channel.py
  python check_channel.py --max 25
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

from config_loader import load_config

CFG = load_config()
CHANNEL_NAME = CFG["channel_name"]
CHANNEL_HANDLE = CFG["channel_handle"]

BASE_DIR = Path(__file__).resolve().parent.parent
SECRETS_DIR = BASE_DIR / "secrets"
CLIENT_SECRET = SECRETS_DIR / "youtube_client_secret.json"
TOKEN_PATH = SECRETS_DIR / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def get_youtube_service():
    if not CLIENT_SECRET.exists():
        raise FileNotFoundError(f"Missing OAuth JSON: {CLIENT_SECRET}")

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)
        # If existing token lacks readonly scope, re-run OAuth flow once
        if creds and creds.scopes and "https://www.googleapis.com/auth/youtube.readonly" not in creds.scopes:
            print(">>> Existing token is upload-only. Re-authorizing with read-only access...")
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print(f">>> Opening browser to authorize {CHANNEL_NAME} (upload + read-only stats)...")
            print(f">>> Pick channel: {CHANNEL_NAME} ({CHANNEL_HANDLE})")
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
            creds = flow.run_local_server(port=0)
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def inspect_channel(max_results: int = 15) -> None:
    yt = get_youtube_service()

    ch_resp = yt.channels().list(
        part="snippet,statistics,contentDetails",
        mine=True,
    ).execute()

    items = ch_resp.get("items", [])
    if not items:
        print("No channel found for the authorized account.")
        return

    ch = items[0]
    title = ch["snippet"]["title"]
    handle = ch["snippet"].get("customUrl", "")
    stats = ch.get("statistics", {})
    uploads_playlist = ch["contentDetails"]["relatedPlaylists"]["uploads"]

    print(f"=== {title} ({handle}) ===")
    print(f"Subscribers: {stats.get('subscriberCount', '0')}")
    print(f"Total Views: {stats.get('viewCount', '0')}")
    print(f"Video Count: {stats.get('videoCount', '0')}")
    print()

    pl_resp = yt.playlistItems().list(
        part="contentDetails",
        playlistId=uploads_playlist,
        maxResults=min(50, max_results),
    ).execute()

    video_ids = [it["contentDetails"]["videoId"] for it in pl_resp.get("items", [])]
    if not video_ids:
        print("No uploaded videos yet.")
        return

    v_resp = yt.videos().list(
        part="snippet,statistics,status,contentDetails",
        id=",".join(video_ids),
    ).execute()

    print(f"Recent Videos ({len(v_resp.get('items', []))}):")
    for v in v_resp.get("items", []):
        vid = v["id"]
        vtitle = v["snippet"]["title"]
        privacy = v["status"]["privacyStatus"]
        pub = v["snippet"].get("publishedAt", "")[:10]
        vstats = v.get("statistics", {})
        views = vstats.get("viewCount", "0")
        likes = vstats.get("likeCount", "0")
        comments = vstats.get("commentCount", "0")
        print(f"- [{privacy.upper()}] {vtitle}")
        print(f"  Date: {pub} | Views: {views} | Likes: {likes} | Comments: {comments}")
        print(f"  URL:  https://youtube.com/shorts/{vid}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--max", type=int, default=15, help="Max recent videos to list")
    args = parser.parse_args()
    try:
        inspect_channel(args.max)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
