r"""
7-Day x Every-3-Hours Content Queue & Quota-Safe Scheduler for BrainBounce_yt.

Generates 56 unique slots (8/day x 7 days), rotating across:
  - Physics / Rings tricks: infinity_rings, rings, shrink_ring, twin_rings, multiply, shatter, grow
  - Quiz / Brain Teaser formats: quiz, odd, who

Respects YouTube Data API v3 free quota (10,000 units/day ~ 6 uploads/day max).
Uses publish_registry.py so no duplicate video or title is ever uploaded.

Usage:
  python schedule_7days.py --init               # build 56-slot schedule queue (JSON + MD)
  python schedule_7days.py --render-next 6      # render next 6 pending slots
  python schedule_7days.py --upload-next 5      # upload next 5 rendered slots (quota-safe)
  python schedule_7days.py --status             # show queue progress
"""
from __future__ import annotations

import argparse
import datetime
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

from config_loader import load_config

CFG = load_config()
CHANNEL_NAME = CFG["channel_name"]
SHORTS_PER_DAY = int(CFG.get("shorts_per_day", 6))

MOTION_DIR = Path(__file__).resolve().parent
OUT_DIR = MOTION_DIR / "out"
QUEUE_JSON = OUT_DIR / "7day_schedule_queue.json"
QUEUE_MD = OUT_DIR / "7day_schedule_queue.md"
ANALYTICS_JSON = OUT_DIR / "analytics_report.json"
VENV_PY = sys.executable

PHYSICS_MODES = [
    "infinity_rings",
    "rings",
    "shrink_ring",
    "twin_rings",
    "multiply",
    "shatter",
    "grow",
]

# Default high-retention rotation inspired by reference.py
ROTATION: list[tuple[str, str]] = [
    ("physics", "infinity_rings"),
    ("quiz", ""),
    ("physics", "rings"),
    ("odd", ""),
    ("physics", "shrink_ring"),
    ("who", ""),
    ("physics", "multiply"),
    ("physics", "shatter"),
    ("physics", "twin_rings"),
    ("quiz", ""),
    ("physics", "grow"),
    ("odd", ""),
    ("physics", "infinity_rings"),
    ("who", ""),
]


def _next_start_utc() -> str:
    now = datetime.datetime.now(datetime.timezone.utc)
    # Round up to next 4-hour UTC mark (at least 2h ahead)
    target = now + datetime.timedelta(hours=2)
    next_hr = ((target.hour // 4) + 1) * 4
    day_add = 1 if next_hr >= 24 else 0
    dt = (target + datetime.timedelta(days=day_add)).replace(
        hour=next_hr % 24, minute=0, second=0, microsecond=0
    )
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_analytics_rotation() -> tuple[list[tuple[str, str]], str]:
    """Build a weighted rotation from analytics_report.json if available."""
    if not ANALYTICS_JSON.exists():
        return ROTATION, "default balanced rotation"
    try:
        report = json.loads(ANALYTICS_JSON.read_text(encoding="utf-8"))
        ranked = [f for f in report.get("ranked_formats", []) if f in ("physics", "quiz", "odd", "who")]
        total_analyzed = int(report.get("total_videos_analyzed", 0))
        if not ranked or total_analyzed == 0:
            return ROTATION, "default balanced rotation (no analytics rows yet)"
    except (json.JSONDecodeError, OSError):
        return ROTATION, "default balanced rotation"

    # Weighted cycle: #1 gets 4 slots, #2 gets 3, #3 gets 2, #4 gets 1 (keeps variety)
    weights = [4, 3, 2, 1]
    pool: list[str] = []
    for fmt, w in zip(ranked, weights):
        pool.extend([fmt] * w)

    # Interleave so the same format doesn't repeat back-to-back
    result: list[tuple[str, str]] = []
    p_idx = 0
    remaining = list(pool)
    last_fmt = ""
    while remaining:
        pick_i = next((i for i, f in enumerate(remaining) if f != last_fmt), 0)
        fmt = remaining.pop(pick_i)
        last_fmt = fmt
        if fmt == "physics":
            result.append(("physics", PHYSICS_MODES[p_idx % len(PHYSICS_MODES)]))
            p_idx += 1
        else:
            result.append((fmt, ""))
    return result, f"analytics-weighted ({' > '.join(ranked)})"


def load_queue() -> list[dict[str, Any]]:
    if not QUEUE_JSON.exists():
        return []
    return json.loads(QUEUE_JSON.read_text(encoding="utf-8"))


def save_queue(queue: list[dict[str, Any]]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    QUEUE_JSON.write_text(json.dumps(queue, indent=2), encoding="utf-8")
    write_markdown(queue)


def write_markdown(queue: list[dict[str, Any]]) -> None:
    done_render = sum(1 for q in queue if q.get("rendered"))
    done_upload = sum(1 for q in queue if q.get("uploaded"))
    lines = [
        f"# {CHANNEL_NAME} — 7-Day Schedule ({SHORTS_PER_DAY} Shorts/Day · {len(queue)} Shorts)",
        "",
        f"- **Total slots:** {len(queue)} ({SHORTS_PER_DAY}/day × 7 days)",
        f"- **Rendered:** {done_render} / {len(queue)}",
        f"- **Uploaded / Scheduled:** {done_upload} / {len(queue)}",
        "- **Quota rule:** YouTube Data API v3 free tier = 10,000 units/day (~6 uploads/day max).",
        "",
        "| # | Publish (UTC) | IST | Format | Mode | Status | Video / URL |",
        "|---|---|---|---|---|---|---|",
    ]
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    for q in queue:
        dt_utc = datetime.datetime.fromisoformat(q["publish_at"].replace("Z", "+00:00"))
        dt_ist = dt_utc.astimezone(ist).strftime("%b %d %I:%M %p")
        status = (
            "Uploaded"
            if q.get("uploaded")
            else "Rendered"
            if q.get("rendered")
            else "Pending"
        )
        link = q.get("url") or q.get("video_file") or "-"
        lines.append(
            f"| {q['slot']} | `{q['publish_at']}` | {dt_ist} | `{q['format']}` | `{q['physics_mode'] or '-'}` | {status} | {link} |"
        )
    QUEUE_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")


def init_queue(start_utc: str | None = None, days: int = 7) -> list[dict[str, Any]]:
    start_str = start_utc or _next_start_utc()
    start = datetime.datetime.fromisoformat(start_str.replace("Z", "+00:00"))
    rotation, mode_label = build_analytics_rotation()
    step_hours = 24.0 / max(1, SHORTS_PER_DAY)
    total_slots = days * SHORTS_PER_DAY
    print(f"Rotation mode: {mode_label}")
    queue: list[dict[str, Any]] = []
    for i in range(total_slots):
        pub = start + datetime.timedelta(hours=step_hours * i)
        fmt, pmode = rotation[i % len(rotation)]
        queue.append({
            "slot": i + 1,
            "publish_at": pub.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "format": fmt,
            "physics_mode": pmode,
            "rendered": False,
            "uploaded": False,
            "video_file": "",
            "url": "",
        })
    save_queue(queue)
    return queue


def render_next(count: int) -> None:
    queue = load_queue()
    if not queue:
        queue = init_queue()
    slot_dir = OUT_DIR / "7day_queue"
    slot_dir.mkdir(parents=True, exist_ok=True)
    today_dir = OUT_DIR / datetime.date.today().isoformat()

    rendered = 0
    for q in queue:
        if q.get("rendered"):
            continue
        if rendered >= count:
            break
        fmt = q["format"]
        pmode = q["physics_mode"] or "random"
        cmd = [VENV_PY, str(MOTION_DIR / "build_daily_batch.py"), "--only", fmt]
        if fmt == "physics":
            cmd.extend(["--physics-mode", pmode])
        print(f"\n>>> Rendering slot {q['slot']}/{len(queue)} ({fmt} {pmode}) for {q['publish_at']}...")
        subprocess.run(cmd, cwd=str(MOTION_DIR), check=True)

        src_stem = {
            "physics": "physics_short",
            "quiz": "quiz_short",
            "odd": "odd_one_out_short",
            "who": "who_has_more_short",
        }[fmt]
        dst_stem = f"slot_{q['slot']:02d}_{fmt}" + (f"_{pmode}" if fmt == "physics" else "")
        for ext in (".mp4", ".png", ".srt", ".txt"):
            src = today_dir / f"{src_stem}{ext}"
            if src.exists():
                shutil.copy2(src, slot_dir / f"{dst_stem}{ext}")
        q["rendered"] = True
        q["video_file"] = str(slot_dir / f"{dst_stem}.mp4")
        save_queue(queue)
        rendered += 1
    print(f"\nDONE: Rendered {rendered} slot(s). Queue updated: {QUEUE_MD}")


def upload_next(count: int) -> None:
    queue = load_queue()
    uploaded = 0
    for q in queue:
        if not q.get("rendered") or q.get("uploaded"):
            continue
        if uploaded >= count:
            break
        mp4 = Path(q["video_file"])
        if not mp4.exists():
            print(f"SKIP slot {q['slot']}: missing {mp4}")
            continue
        print(f"\n>>> Uploading slot {q['slot']}/56 -> {q['publish_at']}...")
        proc = subprocess.run(
            [
                VENV_PY,
                str(MOTION_DIR / "upload_youtube.py"),
                "--video", str(mp4),
                "--publish-at", q["publish_at"],
            ],
            cwd=str(MOTION_DIR),
            capture_output=True,
            text=True,
        )
        print(proc.stdout)
        if proc.returncode != 0:
            print(proc.stderr, file=sys.stderr)
            if "quotaExceeded" in (proc.stderr + proc.stdout):
                print("STOPPED: Hit YouTube daily API quota. Resume tomorrow with --upload-next 6")
                break
            continue
        for line in proc.stdout.splitlines():
            if line.startswith("UPLOADED: "):
                q["url"] = line.replace("UPLOADED: ", "").strip()
        q["uploaded"] = True
        save_queue(queue)
        uploaded += 1
    print(f"\nDONE: Uploaded {uploaded} slot(s). Queue updated: {QUEUE_MD}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--init", action="store_true", help="Create 56-slot 7-day queue")
    parser.add_argument("--render-next", type=int, default=0, help="Render next N pending slots")
    parser.add_argument("--upload-next", type=int, default=0, help="Upload next N rendered slots")
    parser.add_argument("--status", action="store_true", help="Show queue counts")
    args = parser.parse_args()

    if args.init:
        q = init_queue()
        print(f"Initialized {len(q)} slots -> {QUEUE_MD}")
    if args.render_next > 0:
        render_next(args.render_next)
    if args.upload_next > 0:
        upload_next(args.upload_next)
    if args.status or (not args.init and args.render_next == 0 and args.upload_next == 0):
        q = load_queue()
        print(
            f"Queue: {len(q)} slots | Rendered: {sum(1 for x in q if x.get('rendered'))} | "
            f"Uploaded: {sum(1 for x in q if x.get('uploaded'))}"
        )


if __name__ == "__main__":
    main()
