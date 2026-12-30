r"""
Permanent Uniqueness Gate & Publish Record for BrainBounce_yt (@BrainBounce_yt).

Blocks duplicate uploads by checking:
  1. SHA-256 hash of the MP4 file (catches renamed copies)
  2. Normalized title (catches repeated titles)
  3. Subtitle / content fingerprint (catches re-rendered identical scripts)

Stores record in:
  motion_engine\out\published_log.json

Usage:
  python publish_registry.py             # list all published videos
  python publish_registry.py --check <mp4> --title "..."
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import re
from pathlib import Path
from typing import Any

MOTION_DIR = Path(__file__).resolve().parent
OUT_DIR = MOTION_DIR / "out"
REGISTRY_PATH = OUT_DIR / "published_log.json"


def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def normalize_title(title: str) -> str:
    t = re.sub(r"#shorts\b", "", title, flags=re.I)
    t = re.sub(r"[^a-z0-9]+", " ", t.lower()).strip()
    return t


def content_fingerprint(srt_path: Path | None) -> str:
    if not srt_path or not srt_path.exists():
        return ""
    raw = srt_path.read_text(encoding="utf-8", errors="ignore")
    # Strip timestamps/numbers so only spoken/shown words are hashed
    words = re.sub(r"\d{2}:\d{2}:\d{2},\d{3}\s*-->\s*\d{2}:\d{2}:\d{2},\d{3}", "", raw)
    words = re.sub(r"[^a-z0-9]+", " ", words.lower()).strip()
    if not words:
        return ""
    return hashlib.sha256(words.encode("utf-8")).hexdigest()[:16]


def load_registry() -> list[dict[str, Any]]:
    if not REGISTRY_PATH.exists():
        return []
    try:
        data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_registry(entries: list[dict[str, Any]]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REGISTRY_PATH.write_text(json.dumps(entries, indent=2), encoding="utf-8")


def check_duplicate(
    video_path: Path,
    title: str,
    srt_path: Path | None = None,
) -> tuple[bool, str]:
    """Returns (is_duplicate, reason)."""
    entries = load_registry()
    v_hash = sha256_file(video_path)
    n_title = normalize_title(title)
    fp = content_fingerprint(srt_path)

    for e in entries:
        if e.get("video_sha256") and e["video_sha256"] == v_hash:
            return (
                True,
                f"Duplicate MP4 file hash already published as {e.get('url')} ({e.get('title')})",
            )
        if n_title and e.get("norm_title") == n_title:
            return (
                True,
                f"Duplicate title already published as {e.get('url')} ({e.get('title')})",
            )
        if fp and e.get("content_fp") and e["content_fp"] == fp:
            return (
                True,
                f"Duplicate script/subtitle content already published as {e.get('url')} ({e.get('title')})",
            )
    return (False, "")


def record_published(
    video_id: str,
    video_path: Path,
    title: str,
    privacy: str,
    srt_path: Path | None = None,
) -> dict[str, Any]:
    entries = load_registry()
    entry = {
        "video_id": video_id,
        "url": f"https://youtube.com/shorts/{video_id}",
        "title": title,
        "norm_title": normalize_title(title),
        "video_file": str(video_path),
        "video_sha256": sha256_file(video_path) if video_path.exists() else "",
        "content_fp": content_fingerprint(srt_path),
        "privacy": privacy,
        "published_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    entries.append(entry)
    save_registry(entries)
    return entry


def print_registry() -> None:
    from config_loader import load_config
    channel_name = load_config()["channel_name"]
    entries = load_registry()
    print(f"=== {channel_name} Published Record ({len(entries)} videos) ===")
    if not entries:
        print("  (empty)")
        return
    for i, e in enumerate(entries, 1):
        print(f"{i}. [{e.get('published_at', '')[:10]}] {e.get('title')} ({e.get('privacy')})")
        print(f"   URL:  {e.get('url')}")
        print(f"   File: {e.get('video_file')}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", default="", help="Check if an MP4 is a duplicate")
    parser.add_argument("--title", default="", help="Title to check against registry")
    parser.add_argument("--srt", default="", help="Optional SRT path for content fingerprint")
    args = parser.parse_args()

    if args.check:
        is_dup, reason = check_duplicate(
            Path(args.check),
            args.title,
            Path(args.srt) if args.srt else None,
        )
        if is_dup:
            print(f"BLOCKED (DUPLICATE): {reason}")
            raise SystemExit(2)
        print("OK (UNIQUE): Safe to publish.")
        return

    print_registry()


if __name__ == "__main__":
    main()
