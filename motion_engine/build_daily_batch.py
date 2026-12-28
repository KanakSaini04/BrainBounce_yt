"""
100% Free, 100% Offline Daily YouTube Shorts Batch Builder.
Generates BOTH separate high-retention formats (+ optional combined Short)
with ready-to-upload human titles, descriptions, tags, and pinned comments.

Formats:
  1. QuizOnlyShort    -> Real Quiz Blitz flat blue/red/white/yellow TV style (3 rounds + Kokoro voiceover)
  2. PhysicsOnlyShort -> Pure black RoBounce/ViralBalls flat style (grow + bounce lines + marimba chimes)

Usage:
  python build_daily_batch.py --only quiz
  python build_daily_batch.py --only physics
  python build_daily_batch.py --only both
"""
from __future__ import annotations

import argparse
import datetime
import json
import math
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

BASE_DIR = Path(__file__).resolve().parent.parent
MOTION_DIR = Path(__file__).resolve().parent
SRC_DIR = MOTION_DIR / "src"
OUT_DIR = MOTION_DIR / "out"
USED_LOG = OUT_DIR / "used_log.json"

KOKORO_MODEL = BASE_DIR / "1_Voice_Engine" / "models" / "kokoro-v1.0.fp16.onnx"
KOKORO_VOICES = BASE_DIR / "1_Voice_Engine" / "models" / "voices-v1.0.bin"
BGM_PATH = BASE_DIR / "library" / "music" / "01_dark_tech_ambient.wav"
CHROME_EXE = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
REMOTION_CMD = str(MOTION_DIR / "node_modules" / ".bin" / "remotion.cmd")

FPS = 30
SR = 44100
DURATION_S = 30.0
TOTAL_FRAMES = int(DURATION_S * FPS)

PENTATONIC = [
    261.63, 293.66, 329.63, 392.00, 440.00,
    523.25, 587.33, 659.25, 783.99, 880.00,
    1046.50, 1174.66,
]

FLAT_BALL_COLORS = ["#FFE600", "#EF4444", "#22C55E", "#3B82F6", "#F97316", "#FFFFFF"]

# Curated non-AI, human-crafted math & logic questions
EASY_BANK = [
    {
        "uid": "e1",
        "question": "6 + 6 ÷ 3 = ?",
        "options": ["4", "8", "12", "6"],
        "correctIndex": 1,
        "explanation": "Divide first: 6 + 2 = 8",
        "voiceQ": "Easy one. Six plus six divided by three.",
        "voiceA": "Eight! Divide first.",
    },
    {
        "uid": "e2",
        "question": "10 - 2 × 3 = ?",
        "options": ["24", "4", "6", "14"],
        "correctIndex": 1,
        "explanation": "Multiply first: 10 - 6 = 4",
        "voiceQ": "Easy one. Ten minus two times three.",
        "voiceA": "Four! Multiply before you subtract.",
    },
    {
        "uid": "e3",
        "question": "3 + 5 × 2 = ?",
        "options": ["16", "13", "11", "10"],
        "correctIndex": 1,
        "explanation": "Multiply first: 3 + 10 = 13",
        "voiceQ": "Easy one. Three plus five times two.",
        "voiceA": "Thirteen! Always multiply first.",
    },
    {
        "uid": "e4",
        "question": "Half of 2 + 2 = ?",
        "options": ["2", "3", "4", "1"],
        "correctIndex": 1,
        "explanation": "Half of 2 is 1, then + 2 = 3",
        "voiceQ": "Easy one. Half of two, plus two.",
        "voiceA": "Three! Not two.",
    },
]

MEDIUM_BANK = [
    {
        "uid": "m1",
        "question": "3, 9, 27, 81, ?",
        "options": ["162", "243", "324", "216"],
        "correctIndex": 1,
        "explanation": "Multiply by 3: 81 × 3 = 243",
        "voiceQ": "Medium. Three, nine, twenty-seven, eighty-one. What's next?",
        "voiceA": "Two forty-three! Times three each time.",
    },
    {
        "uid": "m2",
        "question": "1, 4, 9, 16, 25, ?",
        "options": ["30", "36", "49", "32"],
        "correctIndex": 1,
        "explanation": "Square numbers: 6 × 6 = 36",
        "voiceQ": "Medium. One, four, nine, sixteen, twenty-five. What's next?",
        "voiceA": "Thirty-six! Six squared.",
    },
    {
        "uid": "m3",
        "question": "5, 10, 20, 40, ?",
        "options": ["60", "80", "90", "100"],
        "correctIndex": 1,
        "explanation": "Double each number: 40 × 2 = 80",
        "voiceQ": "Medium. Five, ten, twenty, forty. What comes next?",
        "voiceA": "Eighty! Double every step.",
    },
    {
        "uid": "m4",
        "question": "100, 91, 82, 73, ?",
        "options": ["64", "63", "65", "62"],
        "correctIndex": 0,
        "explanation": "Subtract 9 each step: 73 - 9 = 64",
        "voiceQ": "Medium. One hundred, ninety-one, eighty-two, seventy-three. Next?",
        "voiceA": "Sixty-four! Minus nine each step.",
    },
]

HARD_BANK = [
    {
        "uid": "h1",
        "question": "5 machines make 5 toys\nin 5 min.\n100 machines = 100 toys?",
        "options": ["100 min", "5 min", "20 min", "1 min"],
        "correctIndex": 1,
        "explanation": "Each machine still takes 5 minutes!",
        "voiceQ": "Hard one. Five machines make five toys in five minutes. One hundred machines, one hundred toys?",
        "voiceA": "Five minutes! Subscribe for Part Two.",
    },
    {
        "uid": "h2",
        "question": "I'm an odd number.\nTake away 1 letter,\nI become even.",
        "options": ["Nine", "Seven", "Eleven", "Five"],
        "correctIndex": 1,
        "explanation": "SEVEN minus S = EVEN!",
        "voiceQ": "Hard one. I am an odd number. Remove one letter and I become even.",
        "voiceA": "Seven! Take away the S.",
    },
    {
        "uid": "h3",
        "question": "A lily pad doubles\nevery day. Full in 48.\nHalf full on day?",
        "options": ["24", "47", "46", "36"],
        "correctIndex": 1,
        "explanation": "It doubles on day 48, so half full on 47!",
        "voiceQ": "Hard one. Lily pad doubles daily. Full on day forty-eight. Half full on what day?",
        "voiceA": "Day forty-seven! Comment your score.",
    },
    {
        "uid": "h4",
        "question": "3 doctors say\nRobert is their brother.\nNo brothers. How?",
        "options": ["Cousins", "Sisters", "Twins", "Step"],
        "correctIndex": 1,
        "explanation": "All three doctors are his sisters!",
        "voiceQ": "Hard one. Three doctors say Robert is their brother. Robert has no brothers. How?",
        "voiceA": "They are his sisters! Comment your score.",
    },
]

PHYSICS_HOOKS = [
    ("Every bounce makes\nthe ball BIGGER", "Wait for the final bounce..."),
    ("Can the ball ESCAPE\nbefore 30 seconds?", "Watch how fast it gets..."),
    ("Each bounce plays a\nhigher note", "Sound ON for the ending"),
]


def load_used_log() -> dict[str, Any]:
    if USED_LOG.exists():
        try:
            return json.loads(USED_LOG.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"quiz_uids": [], "physics_seeds": [], "day_count": 0}


def save_used_log(log: dict[str, Any]) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    USED_LOG.write_text(json.dumps(log, indent=2), encoding="utf-8")


def pick_unused(bank: list[dict[str, Any]], used: list[str]) -> dict[str, Any]:
    fresh = [q for q in bank if q["uid"] not in used]
    if not fresh:
        fresh = bank
    return random.choice(fresh)


def synthesize_kokoro_lines(lines: list[tuple[float, str]]) -> np.ndarray:
    """Synthesize offline US voiceover with local Kokoro-82M FP16 ONNX."""
    buf = np.zeros(int(DURATION_S * SR), dtype=np.float32)
    try:
        from kokoro_onnx import Kokoro
    except ImportError:
        print("WARN: kokoro_onnx not installed; skipping voiceover.", file=sys.stderr)
        return buf

    if not KOKORO_MODEL.exists() or not KOKORO_VOICES.exists():
        print("WARN: Kokoro model missing; skipping voiceover.", file=sys.stderr)
        return buf

    kokoro = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    for start_s, text in lines:
        samples, src_sr = kokoro.create(text, voice="am_michael", speed=1.08, lang="en-us")
        samples = np.asarray(samples, dtype=np.float32)
        if src_sr != SR:
            new_len = int(len(samples) * SR / src_sr)
            samples = np.interp(
                np.linspace(0, len(samples) - 1, new_len),
                np.arange(len(samples)),
                samples,
            ).astype(np.float32)
        idx = int(start_s * SR)
        end = min(len(buf), idx + len(samples))
        if end > idx:
            buf[idx:end] += samples[: end - idx] * 0.92
    return buf


def add_tone(buf: np.ndarray, start_s: float, freq: float, dur_s: float, amp: float, decay: float = 9.0) -> None:
    idx = int(start_s * SR)
    n = int(dur_s * SR)
    if idx < 0 or idx >= len(buf):
        return
    end = min(len(buf), idx + n)
    t = np.arange(end - idx, dtype=np.float32) / SR
    wave = (
        np.sin(2.0 * np.pi * freq * t)
        + 0.28 * np.sin(2.0 * np.pi * freq * 2.0 * t)
    ) * np.exp(-decay * t) * amp
    # Quick 3ms fade-in to avoid clicks
    fi = min(len(wave), int(0.003 * SR))
    if fi > 0:
        wave[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
    buf[idx:end] += wave


def add_bgm(buf: np.ndarray, gain: float = 0.08) -> None:
    if not BGM_PATH.exists():
        return
    bgm, bgm_sr = sf.read(str(BGM_PATH), dtype="float32")
    if bgm.ndim > 1:
        bgm = bgm.mean(axis=1)
    if bgm_sr != SR:
        new_len = int(len(bgm) * SR / bgm_sr)
        bgm = np.interp(
            np.linspace(0, len(bgm) - 1, new_len),
            np.arange(len(bgm)),
            bgm,
        ).astype(np.float32)
    needed = len(buf)
    if len(bgm) < needed:
        reps = int(math.ceil(needed / len(bgm)))
        bgm = np.tile(bgm, reps)
    buf += bgm[:needed] * gain


def normalize_and_save(buf: np.ndarray, out_wav: Path, peak_target: float = 0.85) -> None:
    peak = float(np.max(np.abs(buf)))
    if peak > 1e-6:
        buf = buf * (peak_target / peak)
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(out_wav), buf, SR, subtype="PCM_16")


def build_quiz_only(log: dict[str, Any], day_dir: Path) -> Path:
    e = pick_unused(EASY_BANK, log["quiz_uids"])
    m = pick_unused(MEDIUM_BANK, log["quiz_uids"])
    h = pick_unused(HARD_BANK, log["quiz_uids"])
    log["quiz_uids"].extend([e["uid"], m["uid"], h["uid"]])

    rounds_raw = [
        (1, "EASY", e, 2.2, 6.0, 3.0),
        (2, "MEDIUM", m, 11.2, 6.0, 3.0),
        (3, "HARD", h, 20.2, 6.0, 3.8),
    ]

    rounds_json = []
    voice_lines = [(0.15, "Three levels. Only one in ten gets the last one!")]
    for rid, lvl, q, start_s, cd_s, rev_s in rounds_raw:
        rounds_json.append({
            "id": rid,
            "level": lvl,
            "question": q["question"],
            "options": q["options"],
            "correctIndex": q["correctIndex"],
            "explanation": q["explanation"],
            "startFrame": int(round(start_s * FPS)),
            "countdownFrames": int(round(cd_s * FPS)),
            "revealFrames": int(round(rev_s * FPS)),
        })
        voice_lines.append((start_s + 0.15, q["voiceQ"]))
        voice_lines.append((start_s + cd_s + 0.05, q["voiceA"]))

    (SRC_DIR / "quizOnlyData.json").write_text(
        json.dumps({"rounds": rounds_json}, indent=2),
        encoding="utf-8",
    )

    audio = synthesize_kokoro_lines(voice_lines)
    for rid, lvl, q, start_s, cd_s, rev_s in rounds_raw:
        # Card pop
        add_tone(audio, start_s, 520.0, 0.09, 0.18, decay=28.0)
        # Final 3s countdown ticks
        for tick in (3, 2, 1):
            add_tone(audio, start_s + cd_s - tick, 880.0, 0.08, 0.22, decay=24.0)
        # Victory chord on reveal
        add_tone(audio, start_s + cd_s, 523.25, 0.45, 0.26, decay=6.0)
        add_tone(audio, start_s + cd_s + 0.05, 659.25, 0.45, 0.22, decay=6.0)
        add_tone(audio, start_s + cd_s + 0.10, 783.99, 0.50, 0.20, decay=5.5)

    add_bgm(audio, gain=0.06)
    wav_path = OUT_DIR / "_quiz_only_audio.wav"
    normalize_and_save(audio, wav_path, peak_target=0.82)

    out_mp4 = day_dir / "quiz_short.mp4"
    render_and_mux("QuizOnlyShort", wav_path, out_mp4)
    wav_path.unlink(missing_ok=True)

    meta = (
        f"TITLE: 90% Fail Question #3! (Easy to Hard Quiz)\n\n"
        f"DESCRIPTION:\n"
        f"Can you solve all 3 levels before the timer runs out?\n"
        f"Comment your score below: 0/3, 1/3, 2/3, or 3/3!\n\n"
        f"#quiz #brainteaser #mathquiz #trivia #shorts #riddles\n\n"
        f"PINNED COMMENT:\n"
        f"Be honest — did you get #3 right on your first try? Drop your score!\n"
    )
    (day_dir / "quiz_short.txt").write_text(meta, encoding="utf-8")
    return out_mp4


def build_physics_only(log: dict[str, Any], day_dir: Path) -> Path:
    seed = random.randint(1000, 999999)
    log["physics_seeds"].append(seed)
    rng = random.Random(seed)

    hook_top, hook_sub = random.choice(PHYSICS_HOOKS)
    arena_r = 400.0
    ball_r = 22.0
    escape_frame = int(26.5 * FPS)

    substeps = 8
    dt = (1.0 / FPS) / substeps
    x = rng.uniform(-70.0, 70.0)
    y = -130.0
    vx = rng.choice([-1.0, 1.0]) * rng.uniform(310.0, 410.0)
    vy = rng.uniform(60.0, 150.0)
    gravity = 760.0
    speed_boost = 1.022
    color_idx = 0

    frames = []
    bounces = []
    particles = []
    escaped = False
    last_bounce_frame = -10

    for f in range(TOTAL_FRAMES):
        if f == escape_frame and not escaped:
            escaped = True
            angle = math.atan2(y, x) if (x != 0 or y != 0) else -math.pi / 2
            vx = math.cos(angle) * 760.0
            vy = math.sin(angle) * 760.0 - 150.0
            for i in range(44):
                pa = (2.0 * math.pi * i) / 44.0 + rng.uniform(-0.08, 0.08)
                pspd = rng.uniform(220.0, 620.0)
                particles.append({
                    "frame": f,
                    "x": round(x, 1),
                    "y": round(y, 1),
                    "vx": round(math.cos(pa) * pspd, 1),
                    "vy": round(math.sin(pa) * pspd, 1),
                    "color": FLAT_BALL_COLORS[i % len(FLAT_BALL_COLORS)],
                    "size": round(rng.uniform(7.0, 16.0), 1),
                })

        for _ in range(substeps):
            vy += gravity * dt
            x += vx * dt
            y += vy * dt

            if not escaped:
                max_r = max(40.0, arena_r - ball_r)
                dist = math.hypot(x, y)
                if dist >= max_r and dist > 1e-6:
                    nx, ny = x / dist, y / dist
                    x = nx * max_r
                    y = ny * max_r
                    vn = vx * nx + vy * ny
                    if vn > 0:
                        vx -= 2.0 * vn * nx
                        vy -= 2.0 * vn * ny
                        spd = math.hypot(vx, vy)
                        if spd < 1150.0:
                            vx *= speed_boost
                            vy *= speed_boost
                        if f - last_bounce_frame >= 4:
                            last_bounce_frame = f
                            color_idx = (color_idx + 1) % len(FLAT_BALL_COLORS)
                            ball_r = min(135.0, ball_r + 2.4)
                            bounces.append({
                                "timeS": round(f / FPS, 4),
                                "frame": f,
                                "x": round(x, 1),
                                "y": round(y, 1),
                                "color": FLAT_BALL_COLORS[color_idx],
                            })

        frames.append({
            "x": round(x, 1),
            "y": round(y, 1),
            "r": round(ball_r, 1),
            "color": FLAT_BALL_COLORS[color_idx],
            "escaped": escaped,
        })

    (SRC_DIR / "physicsOnlyData.json").write_text(
        json.dumps({
            "arenaRadius": arena_r,
            "escapeFrame": escape_frame,
            "hookTop": hook_top,
            "hookSub": hook_sub,
            "frames": frames,
            "bounces": bounces,
            "particles": particles,
        }),
        encoding="utf-8",
    )

    audio = np.zeros(int(DURATION_S * SR), dtype=np.float32)
    for i, b in enumerate(bounces):
        freq = PENTATONIC[i % len(PENTATONIC)]
        add_tone(audio, b["timeS"], freq, 0.36, 0.34, decay=8.5)
    # Escape burst chord
    esc_s = escape_frame / FPS
    for f_hz, dt_s in ((523.25, 0.0), (659.25, 0.04), (783.99, 0.08), (1046.5, 0.12)):
        add_tone(audio, esc_s + dt_s, f_hz, 0.85, 0.30, decay=4.0)

    wav_path = OUT_DIR / "_physics_only_audio.wav"
    normalize_and_save(audio, wav_path, peak_target=0.84)

    out_mp4 = day_dir / "physics_short.mp4"
    render_and_mux("PhysicsOnlyShort", wav_path, out_mp4)
    wav_path.unlink(missing_ok=True)

    meta = (
        f"TITLE: Every Bounce Makes The Ball Bigger... ({len(bounces)} Bounces)\n\n"
        f"DESCRIPTION:\n"
        f"Sound ON! Every bounce speeds up, grows the ball, and plays a higher note.\n"
        f"Did you expect it to escape at {len(bounces)} bounces?\n\n"
        f"#satisfying #bouncingball #physics #simulation #oddlysatisfying #shorts\n\n"
        f"PINNED COMMENT:\n"
        f"How many bounces did you guess before watching the end?\n"
    )
    (day_dir / "physics_short.txt").write_text(meta, encoding="utf-8")
    return out_mp4


def render_and_mux(comp_id: str, audio_wav: Path, out_mp4: Path) -> None:
    env = os.environ.copy()
    env["PATH"] = env.get("PATH", "") + r";C:\Program Files\nodejs"
    tmp_video = OUT_DIR / f"_tmp_{comp_id}.mp4"

    subprocess.run(
        [
            REMOTION_CMD, "render", comp_id, str(tmp_video),
            f"--browser-executable={CHROME_EXE}",
            "--concurrency=8",
            "--overwrite",
        ],
        cwd=str(MOTION_DIR),
        env=env,
        check=True,
    )

    subprocess.run(
        [
            "ffmpeg", "-y",
            "-i", str(tmp_video),
            "-i", str(audio_wav),
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac",
            "-b:a", "192k",
            "-shortest",
            str(out_mp4),
        ],
        check=True,
    )
    tmp_video.unlink(missing_ok=True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--only", choices=["quiz", "physics", "both"], default="both")
    args = parser.parse_args()

    today = datetime.date.today().isoformat()
    day_dir = OUT_DIR / today
    day_dir.mkdir(parents=True, exist_ok=True)

    log = load_used_log()
    log["day_count"] = log.get("day_count", 0) + 1

    # Ensure both imported JSONs exist before Remotion bundles Root.tsx
    if not (SRC_DIR / "quizOnlyData.json").exists():
        (SRC_DIR / "quizOnlyData.json").write_text('{"rounds":[]}', encoding="utf-8")
    if not (SRC_DIR / "physicsOnlyData.json").exists():
        (SRC_DIR / "physicsOnlyData.json").write_text(
            '{"arenaRadius":400,"escapeFrame":795,"hookTop":"","hookSub":"","frames":[{"x":0,"y":0,"r":22,"color":"#FFE600","escaped":false}],"bounces":[],"particles":[]}',
            encoding="utf-8",
        )

    built = []
    if args.only in ("physics", "both"):
        print(">>> Building PhysicsOnlyShort...")
        built.append(build_physics_only(log, day_dir))
    if args.only in ("quiz", "both"):
        print(">>> Building QuizOnlyShort...")
        built.append(build_quiz_only(log, day_dir))

    save_used_log(log)
    print("\nDONE:")
    for p in built:
        print(f"  {p} ({p.stat().st_size / (1024*1024):.1f} MB)")


if __name__ == "__main__":
    main()
