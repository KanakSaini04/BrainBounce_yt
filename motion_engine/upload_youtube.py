r"""
Local YouTube Data API v3 Shorts Uploader for BrainBounce_yt (@BrainBounce_yt).

Supports:
  - Title, Description, Tags (parsed from matching .txt metadata file)
  - Custom Thumbnail (--thumbnail <path.jpg|png>, or auto-detected <video>.png/.jpg)
  - Subtitles / Captions (--subtitle <path.srt>, or auto-detected <video>.srt)
  - Privacy (private / unlisted / public) & Scheduling (--publish-at ISO-8601 UTC)

Uses:
  secrets\youtube_client_secret.json
Saves one-time OAuth token to:
  secrets\token.json

Usage:
  python upload_youtube.py --video out\2026-12-28\quiz_short.mp4 --privacy private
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

from config_loader import load_config
from publish_registry import check_duplicate, record_published

CFG = load_config()
CHANNEL_NAME = CFG["channel_name"]
CHANNEL_HANDLE = CFG["channel_handle"]
DEFAULT_TAGS = CFG["default_tags"]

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
    title = f"{CHANNEL_NAME} Short #Shorts"
    desc = "#Shorts"
    tags = list(DEFAULT_TAGS)

    m_title = re.search(r"TITLE:\s*(.+)", text)
    if m_title:
        title = m_title.group(1).strip()
        if "#shorts" not in title.lower():
            title = f"{title} #Shorts"
        title = title[:100]

    m_desc = re.search(
        r"DESCRIPTION:\s*(.+?)(?:\n\s*(?:TAGS:|SUBTITLE:|PINNED COMMENT:)|\Z)",
        text,
        flags=re.S,
    )
    if m_desc:
        desc = m_desc.group(1).strip()
        if "#shorts" not in desc.lower():
            desc = f"{desc}\n\n#Shorts"

    m_tags = re.search(r"TAGS:\s*(.+)", text)
    if m_tags:
        parsed = [t.strip().lstrip("#") for t in m_tags.group(1).split(",") if t.strip()]
        if parsed:
            tags = list(dict.fromkeys(parsed + ["shorts"]))[:20]
    else:
        found_tags = re.findall(r"#([A-Za-z0-9_]+)", desc)
        if found_tags:
            tags = list(dict.fromkeys([t.lower() for t in found_tags] + ["shorts"]))[:15]

    return title, desc, tags


def get_youtube_service():
    if not CLIENT_SECRET.exists():
        raise FileNotFoundError(f"Missing OAuth JSON: {CLIENT_SECRET}")

    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print(">>> Opening browser for one-time YouTube authorization...")
            print(f">>> Pick channel: {CHANNEL_NAME} ({CHANNEL_HANDLE})")
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
            creds = flow.run_local_server(port=0)
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return build("youtube", "v3", credentials=creds)


def find_companion(video_path: Path, explicit: str, exts: tuple[str, ...]) -> Path | None:
    if explicit:
        p = Path(explicit)
        return p if p.exists() else None
    for ext in exts:
        cand = video_path.with_suffix(ext)
        if cand.exists():
            return cand
    return None


def upload_short(
    video_path: Path,
    meta_path: Path,
    privacy: str = "private",
    publish_at: str | None = None,
    thumb_path: Path | None = None,
    srt_path: Path | None = None,
    allow_duplicate: bool = False,
) -> str:
    if not video_path.exists():
        raise FileNotFoundError(f"Video not found: {video_path}")

    if meta_path.exists():
        title, desc, tags = parse_meta_txt(meta_path)
    else:
        title, desc, tags = video_path.stem.replace("_", " ").title() + " #Shorts", "#Shorts", ["shorts"]

    # Strict uniqueness gate — block duplicate MP4, title, or script/subtitles
    if not allow_duplicate:
        is_dup, reason = check_duplicate(video_path, title, srt_path)
        if is_dup:
            raise RuntimeError(f"BLOCKED BY UNIQUENESS GATE: {reason}")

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
    print(f"    Tags:    {', '.join(tags)}")
    print(f"    Privacy: {status_body['privacyStatus']}")
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"    Progress: {int(status.progress() * 100)}%")

    vid = response["id"]
    print(f"UPLOADED: https://youtube.com/shorts/{vid}")
    record_published(vid, video_path, title, str(status_body["privacyStatus"]), srt_path)
    print("RECORDED: out\\published_log.json")

    # Optional custom thumbnail
    if thumb_path and thumb_path.exists():
        try:
            mime = "image/png" if thumb_path.suffix.lower() == ".png" else "image/jpeg"
            yt.thumbnails().set(
                videoId=vid,
                media_body=MediaFileUpload(str(thumb_path), mimetype=mime),
            ).execute()
            print(f"THUMBNAIL SET: {thumb_path.name}")
        except Exception as exc:
            print(f"WARN: Thumbnail upload skipped ({exc})", file=sys.stderr)

    # Optional SRT subtitle upload (requires youtube.force-ssl scope if enabled)
    if srt_path and srt_path.exists():
        try:
            yt.captions().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": vid,
                        "language": "en",
                        "name": "English",
                        "isDraft": False,
                    }
                },
                media_body=MediaFileUpload(str(srt_path), mimetype="application/octet-stream"),
            ).execute()
            print(f"SUBTITLE SET: {srt_path.name}")
        except Exception as exc:
            print(f"WARN: Subtitle upload skipped ({exc})", file=sys.stderr)

    return vid


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video", required=True, help="Path to MP4 file")
    parser.add_argument("--meta", default="", help="Path to .txt metadata file")
    parser.add_argument("--thumbnail", default="", help="Optional path to .png/.jpg thumbnail")
    parser.add_argument("--subtitle", default="", help="Optional path to .srt subtitle file")
    parser.add_argument("--no-thumbnail", action="store_true", help="Skip uploading custom thumbnail")
    parser.add_argument("--privacy", choices=["private", "unlisted", "public"], default="private")
    parser.add_argument("--publish-at", default="", help="Optional ISO-8601 UTC schedule time")
    parser.add_argument("--allow-duplicate", action="store_true", help="Override uniqueness gate")
    args = parser.parse_args()

    v_path = Path(args.video)
    m_path = Path(args.meta) if args.meta else v_path.with_suffix(".txt")
    t_path = None if args.no_thumbnail else find_companion(v_path, args.thumbnail, (".png", ".jpg", ".jpeg"))
    s_path = find_companion(v_path, args.subtitle, (".srt",))
    try:
        upload_short(
            v_path,
            m_path,
            args.privacy,
            args.publish_at or None,
            t_path,
            s_path,
            allow_duplicate=args.allow_duplicate,
        )
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
