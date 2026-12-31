"""
4-Ball Color Ring Race Short Generator (Blue, Yellow, Purple, Red)
Inspired by Orbitly's ring-race format — 100% original code-generated physics,
flat vector SVG graphics, and procedural pentatonic audio chimes.

Outputs:
  motion_engine/out/today_2026-12-31/ring_race_01.mp4
  motion_engine/out/today_2026-12-31/ring_race_01.srt
  motion_engine/out/today_2026-12-31/ring_race_01.txt
"""
from __future__ import annotations

import argparse
import json
import math
import random
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

from assets_gen import write_srt
from config_loader import build_node_env, find_chrome, find_remotion_cmd, load_config

CFG = load_config()
BRAND_TAG = CFG.get("brand_hashtag", "#brainbounce")

MOTION_DIR = Path(__file__).resolve().parent
SRC_DIR = MOTION_DIR / "src"
OUT_DIR = MOTION_DIR / "out"
BATCH_DIR = OUT_DIR / "today_2026-12-31"

FPS = 30
SR = 44100
DURATION_S = 30.0
TOTAL_FRAMES = int(DURATION_S * FPS)
SUBSTEPS = 8
BALL_R = 17.0

PENTATONIC = [
    261.63, 293.66, 329.63, 392.00, 440.00,
    523.25, 587.33, 659.25, 783.99, 880.00,
    1046.50, 1174.66,
]

BALL_DEFS = [
    {"id": "blue", "name": "Blue", "color": "#3B82F6", "pitch_off": 0},
    {"id": "yellow", "name": "Yellow", "color": "#FFE600", "pitch_off": 1},
    {"id": "purple", "name": "Purple", "color": "#A855F7", "pitch_off": 2},
    {"id": "red", "name": "Red", "color": "#EF4444", "pitch_off": 3},
]

RING_DEFS = [
    {"radius": 140.0, "speedDeg": 1.45, "gapDeg": 48.0, "offsetDeg": 10.0, "color": "#FFFFFF"},
    {"radius": 210.0, "speedDeg": -1.25, "gapDeg": 48.0, "offsetDeg": 140.0, "color": "#E5E7EB"},
    {"radius": 280.0, "speedDeg": 1.10, "gapDeg": 48.0, "offsetDeg": 255.0, "color": "#D1D5DB"},
    {"radius": 350.0, "speedDeg": -0.95, "gapDeg": 50.0, "offsetDeg": 60.0, "color": "#9CA3AF"},
    {"radius": 420.0, "speedDeg": 0.85, "gapDeg": 52.0, "offsetDeg": 195.0, "color": "#FFFFFF"},
]


def add_tone(buf: np.ndarray, t_s: float, freq: float, dur_s: float, amp: float, decay: float = 8.0) -> None:
    start = int(t_s * SR)
    if start < 0 or start >= len(buf):
        return
    n = min(int(dur_s * SR), len(buf) - start)
    t = np.arange(n, dtype=np.float32) / SR
    wave = np.sin(2.0 * np.pi * freq * t) + 0.22 * np.sin(4.0 * np.pi * freq * t)
    env = np.exp(-decay * t)
    buf[start : start + n] += (wave * env * amp).astype(np.float32)


def angle_in_gap(angle_deg: float, ring_rot_deg: float, gap_deg: float) -> bool:
    rel = ((angle_deg - ring_rot_deg) % 360.0 + 360.0) % 360.0
    half = gap_deg / 2.0
    return rel <= half or rel >= 360.0 - half


def simulate_race(seed: int) -> dict[str, Any]:
    rng = random.Random(seed)
    dt = (1.0 / FPS) / SUBSTEPS
    gravity = 520.0

    states: list[dict[str, Any]] = []
    for i, b in enumerate(BALL_DEFS):
        ang = rng.uniform(0.0, math.tau)
        spd = rng.uniform(290.0, 410.0)
        states.append({
            "id": b["id"],
            "name": b["name"],
            "color": b["color"],
            "pitch_off": b["pitch_off"],
            "x": rng.uniform(-35.0, 35.0),
            "y": rng.uniform(-55.0, -10.0),
            "vx": math.cos(ang) * spd,
            "vy": math.sin(ang) * spd - 90.0,
            "ring_idx": 0,
            "score": 0,
            "winFrame": -1,
            "last_chime": -10,
        })

    tracks: list[list[dict[str, Any]]] = [[] for _ in states]
    particles: list[dict[str, Any]] = []
    sound_events: list[tuple[float, float, float]] = []  # (time_s, freq, amp)

    winner_name = ""
    winner_color = "#FFFFFF"
    winner_frame = -1

    def spawn_burst(frame: int, x: float, y: float, color: str, count: int = 16) -> None:
        for _ in range(count):
            ang = rng.uniform(0.0, math.tau)
            spd = rng.uniform(120.0, 460.0)
            particles.append({
                "frame": frame,
                "x": round(x, 1),
                "y": round(y, 1),
                "vx": round(math.cos(ang) * spd, 1),
                "vy": round(math.sin(ang) * spd, 1),
                "color": color,
                "size": round(rng.uniform(5.0, 10.0), 1),
            })

    for f in range(TOTAL_FRAMES):
        for s_step in range(SUBSTEPS):
            frac_f = f + s_step / SUBSTEPS
            for st in states:
                st["vy"] += gravity * dt
                st["x"] += st["vx"] * dt
                st["y"] += st["vy"] * dt

                r_idx = st["ring_idx"]
                if r_idx < len(RING_DEFS):
                    rg = RING_DEFS[r_idx]
                    max_r = rg["radius"] - BALL_R - 7.0
                    d = math.hypot(st["x"], st["y"])
                    if d >= max_r and d > 1e-6:
                        hit_deg = math.degrees(math.atan2(st["y"], st["x"]))
                        rot_deg = (rg["offsetDeg"] + frac_f * rg["speedDeg"]) % 360.0
                        if angle_in_gap(hit_deg, rot_deg, rg["gapDeg"]):
                            # Escaped this ring! +1 point
                            st["ring_idx"] += 1
                            st["score"] += 1
                            spawn_burst(f, st["x"], st["y"], st["color"], count=18)
                            freq = PENTATONIC[(st["pitch_off"] + st["score"] * 2) % len(PENTATONIC)]
                            sound_events.append((f / FPS, freq, 0.28))
                            if st["ring_idx"] == len(RING_DEFS):
                                st["winFrame"] = f
                                if winner_frame < 0:
                                    winner_frame = f
                                    winner_name = st["name"]
                                    winner_color = st["color"]
                                    for hz, off in ((523.25, 0.0), (659.25, 0.05), (783.99, 0.10), (1046.5, 0.15)):
                                        sound_events.append((f / FPS + off, hz, 0.30))
                        else:
                            # Elastic bounce inside the ring
                            nx, ny = st["x"] / d, st["y"] / d
                            st["x"] = nx * max_r
                            st["y"] = ny * max_r
                            vn = st["vx"] * nx + st["vy"] * ny
                            if vn > 0:
                                boost = 1.015
                                st["vx"] = (st["vx"] - 2.0 * vn * nx) * boost
                                st["vy"] = (st["vy"] - 2.0 * vn * ny) * boost
                                # Gentle speed cap so physics stays crisp
                                sp = math.hypot(st["vx"], st["vy"])
                                if sp > 820.0:
                                    st["vx"] *= 820.0 / sp
                                    st["vy"] *= 820.0 / sp
                                elif sp < 310.0:
                                    st["vx"] *= 310.0 / sp
                                    st["vy"] *= 310.0 / sp
                                if f - st["last_chime"] >= 5:
                                    st["last_chime"] = f
                                    freq = PENTATONIC[(st["pitch_off"] + r_idx) % len(PENTATONIC)]
                                    sound_events.append((f / FPS, freq, 0.14))

        for i, st in enumerate(states):
            tracks[i].append({
                "x": round(st["x"], 1),
                "y": round(st["y"], 1),
                "score": st["score"],
            })

    # If nobody cleared all 5 rings in 30s, crown the highest score
    if winner_frame < 0:
        best = max(states, key=lambda s: (s["score"], math.hypot(s["x"], s["y"])))
        winner_name = best["name"]
        winner_color = best["color"]
        winner_frame = TOTAL_FRAMES - 60
        for hz, off in ((523.25, 0.0), (659.25, 0.05), (783.99, 0.10), (1046.5, 0.15)):
            sound_events.append((winner_frame / FPS + off, hz, 0.28))

    return {
        "data": {
            "hookTop": "PICK YOUR COLOR!\nWHO WINS THE RACE?",
            "hookSub": "Blue · Yellow · Purple · Red",
            "winnerName": winner_name,
            "winnerColor": winner_color,
            "winnerFrame": winner_frame,
            "ballRadius": BALL_R,
            "rings": RING_DEFS,
            "balls": [
                {"id": s["id"], "name": s["name"], "color": s["color"], "winFrame": s["winFrame"]}
                for s in states
            ],
            "tracks": tracks,
            "particles": particles,
        },
        "sound_events": sound_events,
        "winner_name": winner_name,
        "winner_frame": winner_frame,
        "scores": {s["name"]: s["score"] for s in states},
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=int(time.time()) % 100000)
    parser.add_argument("--out-stem", default="ring_race_01")
    parser.add_argument("--race-num", type=int, default=1)
    args = parser.parse_args()

    BATCH_DIR.mkdir(parents=True, exist_ok=True)
    sim = simulate_race(args.seed)
    data_path = SRC_DIR / "ringRaceData.json"
    data_path.write_text(json.dumps(sim["data"]), encoding="utf-8")

    # Build audio WAV
    audio = np.zeros(int(DURATION_S * SR), dtype=np.float32)
    for t_s, freq, amp in sim["sound_events"]:
        add_tone(audio, t_s, freq, 0.30, amp, decay=9.0)
    peak = float(np.max(np.abs(audio)))
    if peak > 1e-6:
        audio = audio * (0.85 / peak)
    wav_path = OUT_DIR / "_ring_race_audio.wav"
    sf.write(str(wav_path), audio, SR)

    # Render via Remotion
    env = build_node_env()
    remotion_cmd = find_remotion_cmd(MOTION_DIR)
    chrome_exe = find_chrome()
    tmp_video = OUT_DIR / "_tmp_RingRaceShort.mp4"
    cmd = [remotion_cmd, "render", "RingRaceShort", str(tmp_video), "--concurrency=8", "--overwrite"]
    if chrome_exe:
        cmd.append(f"--browser-executable={chrome_exe}")
    print(f">>> Rendering RingRaceShort (seed={args.seed}, winner={sim['winner_name']}, scores={sim['scores']})...")
    subprocess.run(cmd, cwd=str(MOTION_DIR), env=env, check=True)

    # Mux with FFmpeg (explicit -t 30.0 avoids FFmpeg 9.1 -shortest hang)
    out_mp4 = BATCH_DIR / f"{args.out_stem}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-y",
            "-i", str(tmp_video),
            "-i", str(wav_path),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-ar", "48000",
            "-ac", "2",
            "-t", str(DURATION_S),
            str(out_mp4),
        ],
        check=True,
    )
    tmp_video.unlink(missing_ok=True)
    wav_path.unlink(missing_ok=True)

    win_s = max(5.0, sim["winner_frame"] / FPS)
    srt_entries = [
        (0.0, 3.0, "Pick your color! Blue, Yellow, Purple, or Red?"),
        (3.0, win_s - 0.5, "Each ring a ball escapes is plus 1 point!"),
        (win_s, DURATION_S, f"{sim['winner_name']} wins Race #{args.race_num}! Did you guess right?"),
    ]
    write_srt(srt_entries, BATCH_DIR / f"{args.out_stem}.srt")

    meta = (
        f"TITLE: Blue, Yellow, Purple or Red? Which Ball Wins Ring Race #{args.race_num}! #Shorts\n\n"
        f"DESCRIPTION:\n"
        f"Pick your color in the comments BEFORE the race ends: Blue, Yellow, Purple, or Red!\n"
        f"Each spinning ring a ball escapes = +1 point.\n"
        f"Winner of Race #{args.race_num}: comment if you picked right!\n"
        f"Season rule: first color to 10 wins takes the trophy. Follow for daily races!\n\n"
        f"100% code-generated physics, flat graphics, and procedural music.\n\n"
        f"#shorts #bouncingball #marblerace #ringrace #satisfying #physics #simulation #oddlysatisfying {BRAND_TAG}\n\n"
        f"TAGS: bouncing ball, ring race, marble race, satisfying, physics simulation, oddly satisfying, "
        f"ball escape, pick your color, spinning rings, 4 balls, viral shorts, trending shorts, brain game, "
        f"challenge, asmr physics, simulation shorts, satisfying video, color race, daily race, shorts\n\n"
        f"PINNED COMMENT:\n"
        f"Which color did you pick — Blue, Yellow, Purple, or Red? First to 10 wins the season!\n"
    )
    (BATCH_DIR / f"{args.out_stem}.txt").write_text(meta, encoding="utf-8")
    print(f"DONE: {out_mp4}")


if __name__ == "__main__":
    main()
