r"""
Local YouTube Data API v3 Shorts Uploader for BrainBounce_yt (@BrainBounce_yt).

Uses:
  C:\Users\kanak\Music\BrainBounce_yt\secrets\youtube_client_secret.json
Saves one-time OAuth token to:
  C:\Users\kanak\Music\BrainBounce_yt\secrets\token.json

Usage:
  python upload_youtube.py --video out\2026-12-28\quiz_short.mp4 --meta out\2026-12-28\quiz_short.txt --privacy private
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

BASE_DIR = Path(__file__).resolve().parent.parent
SECRETS_DIR = BASE_DIR / "secrets"
CLIENT_SECRET = SECRETS_DIR / "youtube_client_secret.json"
TOKEN_PATH = SECRETS_DIR / "token.json"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
]


def parse_meta_txt(meta_path: Path) -> tuple[str, str, list[str]]:
    text = meta_path.read_text(encoding="utf-8")
    title = "BrainBounce Short #Shorts"
    desc = "#Shorts"
    tags = ["shorts", "quiz", "brainteaser", "satisfying", "physics", "brainbounce"]

    m_title = re.search(r"TITLE:\s*(.+)", text)
    if m_title:
        title = m_title.group(1).strip()
        if "#shorts" not in title.lower():
            title = f"{title} #Shorts"
        title = title[:100]

    m_desc = re.search(r"DESCRIPTION:\s*(.+?)(?:\n\s*PINNED COMMENT:|\Z)", text, flags=re.S)
    if m_desc:
        desc = m_desc.group(1).strip()
        if "#shorts" not in desc.lower():
            desc = f"{desc}\n\n#Shorts"

    found_tags = re.findall(r"#([A-Za-z0-9_]+)", desc)
    if found_tags:
        tags = list(dict.fromkeys([t.lower() for t in found_tags] + ["shorts"]))[:15]

    return title, desc, tags


def get_youtube_service():
    if not CLIENT_SECRET.exists():
        raise FileNotFoundError(f"Missing OAuth JSON: {CLIENT_SECRET}")

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH), SCOPES)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print(">>> Opening browser for one-time YouTube authorization...")
            print(">>> Pick channel: BrainBounce_yt (@BrainBounce_yt)")
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
            creds = flow.run_local_server(port=0)
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def upload_short(video_path: Path, meta_path: Path, privacy: str = "private", publish_at: str | None = None) -> str:
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    if meta_path.exists():
        title, desc, tags = parse_meta_txt(meta_path)
    else:
        title, desc, tags = video_path.stem.replace("_", " ").title() + " #Shorts", "#Shorts", ["shorts"]

    status_body: dict[str, object] = {
        "privacyStatus": "private" if publish_at else privacy,
        "selfDeclaredMadeForKids": False,
    }
    if publish_at:
        status_body["publishAt"] = publish_at

    body = {
        "snippet": {
            "title": title,
            "description": desc,
            "tags": tags,
            "categoryId": "24",  # Entertainment
            "defaultLanguage": "en",
        },
        "status": status_body,
    }

    yt = get_youtube_service()
    media = MediaFileUpload(str(video_path), mimetype="video/mp4", resumable=True, chunksize=4 * 1024 * 1024)
    request = yt.videos().insert(part="snippet,status", body=body, media_body=media)

    print(f">>> Uploading: {video_path.name}")
    print(f"    Title:   {title}")
    print(f"    Privacy: {status_body['privacyStatus']}")
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"    Progress: {int(status.progress() * 100)}%")

    vid = response["id"]
    print(f"UPLOADED: https://youtube.com/shorts/{vid}")
    return vid


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True, help="Path to MP4 file")
    parser.add_argument("--meta", default="", help="Path to .txt metadata file")
    parser.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    parser.add_argument("--publish-at", default="", help="Optional ISO-8601 UTC schedule time, e.g. 2026-12-29T14:00:00Z")
    args = parser.parse_args()

    v_path = Path(args.video)
    m_path = Path(args.meta) if args.meta else v_path.with_suffix(".txt")
    try:
        upload_short(v_path, m_path, args.privacy, args.publish_at or None)
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
