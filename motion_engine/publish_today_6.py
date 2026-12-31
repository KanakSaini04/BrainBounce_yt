"""
Render & upload 6 analytics-weighted Shorts staggered across today (31/12/2026 IST),
with NO custom thumbnails (saves API quota, 6/6 fit inside one 10,000-unit window).
"""
from __future__ import annotations

import datetime
import shutil
import subprocess
import sys
from pathlib import Path

MOTION_DIR = Path(__file__).resolve().parent
OUT_DIR = MOTION_DIR / "out"
BATCH_DIR = OUT_DIR / "today_2026-12-31"
PY = sys.executable

SLOTS: list[tuple[str, str, str]] = [
    ("odd", "", "2026-12-30T23:00:00Z"),
    ("physics", "infinity_rings", "2026-12-31T02:00:00Z"),
    ("odd", "", "2026-12-31T05:00:00Z"),
    ("physics", "shatter", "2026-12-31T08:00:00Z"),
    ("who", "", "2026-12-31T11:00:00Z"),
    ("physics", "twin_rings", "2026-12-31T14:00:00Z"),
]

SRC_STEM = {
    "physics": "physics_short",
    "quiz": "quiz_short",
    "odd": "odd_one_out_short",
    "who": "who_has_more_short",
}


def main() -> None:
    BATCH_DIR.mkdir(parents=True, exist_ok=True)
    today_dir = OUT_DIR / datetime.date.today().isoformat()

    for idx, (fmt, pmode, pub_utc) in enumerate(SLOTS, 1):
        dst_stem = f"today_{idx:02d}_{fmt}" + (f"_{pmode}" if fmt == "physics" else "")
        dst_mp4 = BATCH_DIR / f"{dst_stem}.mp4"

        if not dst_mp4.exists():
            cmd = [PY, str(MOTION_DIR / "build_daily_batch.py"), "--only", fmt]
            if fmt == "physics":
                cmd.extend(["--physics-mode", pmode])
            print(f"\n>>> [{idx}/6] Rendering {fmt} {pmode} for {pub_utc}...", flush=True)
            subprocess.run(cmd, cwd=str(MOTION_DIR), check=True)
            src_stem = SRC_STEM[fmt]
            for ext in (".mp4", ".srt", ".txt"):
                src = today_dir / f"{src_stem}{ext}"
                if src.exists():
                    shutil.copy2(src, BATCH_DIR / f"{dst_stem}{ext}")
        else:
            print(f"\n>>> [{idx}/6] Using existing {dst_mp4.name}", flush=True)

        print(f">>> [{idx}/6] Uploading {dst_mp4.name} -> {pub_utc} (no thumbnail)...", flush=True)
        res = subprocess.run(
            [
                PY,
                str(MOTION_DIR / "upload_youtube.py"),
                "--video", str(dst_mp4),
                "--no-thumbnail",
                "--publish-at", pub_utc,
            ],
            cwd=str(MOTION_DIR),
            capture_output=True,
            text=True,
        )
        print(res.stdout, flush=True)
        if res.returncode != 0:
            print(res.stderr, file=sys.stderr, flush=True)
            if "quotaExceeded" in (res.stderr + res.stdout):
                print("STOPPED: Hit YouTube daily API quota.", flush=True)
                break


if __name__ == "__main__":
    main()
