"""
YouTube Analytics API v2 Puller & Format Scorer.

Pulls per-video performance (last N days) and recommends a weighted format
rotation for schedule_7days.py (--init automatically uses the output).

Requires:
  1. YouTube Data API v3 enabled in Google Cloud Console
  2. YouTube Analytics API enabled in Google Cloud Console
  3. secrets/youtube_client_secret.json present

Saves:
  motion_engine/out/analytics_report.json
  motion_engine/out/analytics_report.md

Usage:
  python motion_engine/analytics.py
  python motion_engine/analytics.py --days 14
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from collections import defaultdict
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
MOTION_DIR = Path(__file__).resolve().parent
OUT_DIR = MOTION_DIR / "out"
SECRETS_DIR = BASE_DIR / "secrets"
CLIENT_SECRET = SECRETS_DIR / "youtube_client_secret.json"
TOKEN_PATH = SECRETS_DIR / "token.json"
REPORT_JSON = OUT_DIR / "analytics_report.json"
REPORT_MD = OUT_DIR / "analytics_report.md"

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]


def classify_format(title: str) -> str:
    t = title.lower()
    if any(k in t for k in ("odd one out", "spot all", "eye test")):
        return "odd"
    if any(k in t for k in ("bounce", "ring", "wall", "ball", "shatter", "multiply", "shrink", "twin")):
        return "physics"
    if any(k in t for k in (" vs ", "who has more", "get 3/3")):
        return "who"
    if any(k in t for k in ("quiz", "question", "riddle", "iq", "fail", "math")):
        return "quiz"
    return "other"


def get_credentials() -> Credentials:
    if not CLIENT_SECRET.exists():
        raise FileNotFoundError(
            f"Missing OAuth JSON: {CLIENT_SECRET}\n"
            "See secrets/README.md for setup instructions."
        )

    required_scope = "https://www.googleapis.com/auth/yt-analytics.readonly"
    creds = None
    if TOKEN_PATH.exists():
        creds = Credentials.from_authorized_user_file(str(TOKEN_PATH))
        if creds and creds.scopes and required_scope not in creds.scopes:
            print(">>> Existing token lacks yt-analytics.readonly scope. Re-authorizing...")
            creds = None

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            print(f">>> Opening browser to authorize {CHANNEL_NAME} ({CHANNEL_HANDLE}) with Analytics access...")
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
            creds = flow.run_local_server(port=0)
        SECRETS_DIR.mkdir(parents=True, exist_ok=True)
        TOKEN_PATH.write_text(creds.to_json(), encoding="utf-8")

    return creds


def fetch_video_titles(yt_data, video_ids: list[str]) -> dict[str, str]:
    titles: dict[str, str] = {}
    for i in range(0, len(video_ids), 50):
        chunk = video_ids[i : i + 50]
        resp = yt_data.videos().list(part="snippet", id=",".join(chunk)).execute()
        for item in resp.get("items", []):
            titles[item["id"]] = item["snippet"].get("title", item["id"])
    return titles


def run_analytics(days: int = 28) -> dict[str, Any]:
    creds = get_credentials()
    yt_data = build("youtube", "v3", credentials=creds)
    yt_analytics = build("youtubeAnalytics", "v2", credentials=creds)

    end_date = datetime.date.today()
    start_date = end_date - datetime.timedelta(days=days)

    try:
        resp = yt_analytics.reports().query(
            ids="channel==MINE",
            startDate=start_date.isoformat(),
            endDate=end_date.isoformat(),
            metrics=(
                "views,estimatedMinutesWatched,averageViewDuration,"
                "averageViewPercentage,likes,comments,shares,subscribersGained"
            ),
            dimensions="video",
            sort="-views",
            maxResults=50,
        ).execute()
    except HttpError as exc:
        if exc.resp.status == 403:
            print("\n[ERROR] YouTube Analytics API returned 403 Forbidden.", file=sys.stderr)
            print("Fix: Enable 'YouTube Analytics API' in Google Cloud Console for your project,", file=sys.stderr)
            print("     then re-run this script.", file=sys.stderr)
        raise

    rows = resp.get("rows", []) or []
    video_ids = [r[0] for r in rows]
    titles = fetch_video_titles(yt_data, video_ids) if video_ids else {}

    videos: list[dict[str, Any]] = []
    by_format: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for r in rows:
        vid, views, mins, avg_dur, avg_pct, likes, comments, shares, subs = r
        title = titles.get(vid, vid)
        fmt = classify_format(title)
        engagement_rate = ((likes + comments + shares) / views * 100.0) if views > 0 else 0.0
        # Cap retention at 120% and damp low-view (<100) sample noise
        clamped_ret = min(float(avg_pct), 120.0)
        confidence = min(1.0, float(views) / 100.0)
        raw_score = (clamped_ret * 0.6) + (min(views, 10000) / 100.0 * 0.25) + (engagement_rate * 2.0 * 0.15)
        score = raw_score * confidence
        entry = {
            "video_id": vid,
            "title": title,
            "format": fmt,
            "views": int(views),
            "minutes_watched": round(float(mins), 2),
            "avg_view_duration_s": round(float(avg_dur), 1),
            "avg_view_pct": round(float(avg_pct), 1),
            "likes": int(likes),
            "comments": int(comments),
            "shares": int(shares),
            "subs_gained": int(subs),
            "engagement_pct": round(engagement_rate, 2),
            "score": round(score, 2),
        }
        videos.append(entry)
        if fmt in ("physics", "quiz", "odd", "who"):
            by_format[fmt].append(entry)

    format_scores: dict[str, dict[str, Any]] = {}
    for fmt in ("physics", "quiz", "odd", "who"):
        items = by_format.get(fmt, [])
        if items:
            avg_score = sum(x["score"] for x in items) / len(items)
            avg_ret = sum(x["avg_view_pct"] for x in items) / len(items)
            total_views = sum(x["views"] for x in items)
            format_scores[fmt] = {
                "videos": len(items),
                "total_views": total_views,
                "avg_retention_pct": round(avg_ret, 1),
                "avg_score": round(avg_score, 2),
            }
        else:
            format_scores[fmt] = {
                "videos": 0,
                "total_views": 0,
                "avg_retention_pct": 0.0,
                "avg_score": 0.0,
            }

    # Rank formats by avg_score; fallback to balanced order when no data
    ranked = sorted(
        format_scores.items(),
        key=lambda kv: (kv[1]["avg_score"], kv[1]["total_views"]),
        reverse=True,
    )
    ranked_formats = [k for k, _ in ranked]

    report = {
        "generated_at": datetime.datetime.now().isoformat(timespec="seconds"),
        "window_days": days,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "total_videos_analyzed": len(videos),
        "ranked_formats": ranked_formats,
        "format_scores": format_scores,
        "videos": videos,
    }

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    REPORT_JSON.write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_markdown(report)
    print(f"Saved analytics report -> {REPORT_MD}")
    print(f"Top format order: {' > '.join(ranked_formats)}")
    return report


def write_markdown(report: dict[str, Any]) -> None:
    lines = [
        f"# {CHANNEL_NAME} — YouTube Analytics Report ({report['window_days']} Days)",
        "",
        f"- **Range:** `{report['start_date']}` → `{report['end_date']}`",
        f"- **Videos Analyzed:** {report['total_videos_analyzed']}",
        f"- **Recommended Format Priority:** `{' > '.join(report['ranked_formats'])}`",
        "",
        "## Format Performance",
        "",
        "| Format | Videos | Total Views | Avg Retention % | Score |",
        "|---|---|---|---|---|",
    ]
    for fmt in report["ranked_formats"]:
        s = report["format_scores"][fmt]
        lines.append(
            f"| `{fmt}` | {s['videos']} | {s['total_views']} | {s['avg_retention_pct']}% | {s['avg_score']} |"
        )

    lines.extend([
        "",
        "## Top Videos",
        "",
        "| Title | Format | Views | Retention % | Avg Dur (s) | Likes | Subs |",
        "|---|---|---|---|---|---|---|",
    ])
    for v in report["videos"][:20]:
        lines.append(
            f"| {v['title']} | `{v['format']}` | {v['views']} | {v['avg_view_pct']}% | "
            f"{v['avg_view_duration_s']} | {v['likes']} | {v['subs_gained']} |"
        )
    REPORT_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--days", type=int, default=28, help="Lookback window in days")
    args = parser.parse_args()
    run_analytics(days=args.days)


if __name__ == "__main__":
    main()
