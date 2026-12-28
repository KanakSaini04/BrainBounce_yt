"""
Reusable local generator for Quiz + Satisfying Bouncing Ball Physics Shorts.
100% free, 100% offline:
- Kokoro-82M local ONNX TTS (Apache 2.0)
- Exact 2D ball-in-ring physics simulation -> src/quizPhysicsData.json
- Procedural marimba/chime bounce SFX synced to exact collision timestamps
- Ambient BGM ducking from library/music/01_dark_tech_ambient.wav
"""
from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Any

import numpy as np
import soundfile as sf

BASE_DIR = Path(__file__).resolve().parent.parent
MOTION_DIR = Path(__file__).resolve().parent
SRC_DIR = MOTION_DIR / "src"
OUT_DIR = MOTION_DIR / "out"
KOKORO_MODEL = BASE_DIR / "1_Voice_Engine" / "models" / "kokoro-v1.0.fp16.onnx"
KOKORO_VOICES = BASE_DIR / "1_Voice_Engine" / "models" / "voices-v1.0.bin"
BGM_PATH = BASE_DIR / "library" / "music" / "01_dark_tech_ambient.wav"

FPS = 30
SR = 44100
DURATION_S = 30.0
TOTAL_FRAMES = int(DURATION_S * FPS)

ROUNDS = [
    {
        "id": 1,
        "level": "EASY",
        "accent": "#22d3ee",
        "levelColor": "#22c55e",
        "question": "8 + 8 ÷ 2 = ?",
        "options": ["8", "12", "16", "10"],
        "correctIndex": 1,
        "explanation": "Division comes first: 8 + 4 = 12",
        "startS": 2.2,
        "countdownS": 6.0,
        "revealS": 3.0,
        "voiceQ": "Easy one. Eight plus eight divided by two.",
        "voiceA": "Twelve! Always divide first.",
        "ballColor": "#22d3ee",
        "seed": 101,
    },
    {
        "id": 2,
        "level": "MEDIUM",
        "accent": "#f59e0b",
        "levelColor": "#f59e0b",
        "question": "2, 6, 18, 54, ?",
        "options": ["108", "148", "162", "124"],
        "correctIndex": 2,
        "explanation": "Multiply by 3 each time: 54 × 3 = 162",
        "startS": 11.2,
        "countdownS": 6.0,
        "revealS": 3.0,
        "voiceQ": "Medium. Two, six, eighteen, fifty-four. What's next?",
        "voiceA": "One sixty-two! Times three every step.",
        "ballColor": "#f59e0b",
        "seed": 202,
    },
    {
        "id": 3,
        "level": "HARD",
        "accent": "#fb7185",
        "levelColor": "#ef4444",
        "question": "Bat + Ball = $1.10\nBat is $1.00 more.\nBall = ?",
        "options": ["$0.10", "$0.05", "$0.15", "$0.01"],
        "correctIndex": 1,
        "explanation": "$0.05 + $1.05 = $1.10!",
        "startS": 20.2,
        "countdownS": 6.0,
        "revealS": 3.8,
        "voiceQ": "Hard one. Bat and ball are one ten. Bat is one dollar more. Ball cost?",
        "voiceA": "Five cents! Subscribe for Part Two.",
        "ballColor": "#fb7185",
        "seed": 303,
    },
]

# C-major / A-minor lush pentatonic frequencies (Hz) for hypnotic bounce chimes
PENTATONIC = [
    261.63, 293.66, 329.63, 392.00, 440.00,
    523.25, 587.33, 659.25, 783.99, 880.00,
    1046.50, 1174.66,
]


def simulate_round_physics(r: dict[str, Any]) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    """Precompute exact 2D ball-in-circle physics at 30fps (sub-stepped for accuracy)."""
    rng = random.Random(r["seed"])
    arena_r = 210.0
    ball_r = 18.0
    max_r = arena_r - ball_r

    total_s = r["countdownS"] + r["revealS"]
    n_frames = int(round(total_s * FPS))
    reveal_frame = int(round(r["countdownS"] * FPS))

    substeps = 8
    dt = (1.0 / FPS) / substeps

    # Initial position & velocity
    x = rng.uniform(-45.0, 45.0)
    y = -75.0
    vx = rng.choice([-1.0, 1.0]) * rng.uniform(220.0, 290.0)
    vy = rng.uniform(40.0, 110.0)
    gravity = 560.0
    speed_boost = 1.032

    frames: list[dict[str, Any]] = []
    bounces: list[dict[str, Any]] = []
    particles: list[dict[str, Any]] = []
    color_idx = 0
    palette = ["#22d3ee", "#a78bfa", "#f472b6", "#facc15", "#34d399", "#fb7185"]

    escaped = False
    for f in range(n_frames):
        t_s = r["startS"] + f / FPS
        progress = min(1.0, f / max(1, reveal_frame))

        if f == reveal_frame and not escaped:
            escaped = True
            # Dramatic burst outward from current position
            angle = math.atan2(y, x) if (x != 0 or y != 0) else -math.pi / 2
            vx = math.cos(angle) * 520.0
            vy = math.sin(angle) * 520.0 - 120.0
            for i in range(28):
                pa = (2.0 * math.pi * i) / 28.0 + rng.uniform(-0.1, 0.1)
                pspd = rng.uniform(160.0, 420.0)
                particles.append({
                    "frame": f,
                    "x": round(x, 2),
                    "y": round(y, 2),
                    "vx": round(math.cos(pa) * pspd, 2),
                    "vy": round(math.sin(pa) * pspd, 2),
                    "color": palette[i % len(palette)],
                    "size": round(rng.uniform(5.0, 12.0), 1),
                })

        for _ in range(substeps):
            vy += gravity * dt
            x += vx * dt
            y += vy * dt

            if not escaped:
                dist = math.hypot(x, y)
                if dist >= max_r and dist > 1e-6:
                    nx, ny = x / dist, y / dist
                    # Push inside boundary
                    x = nx * max_r
                    y = ny * max_r
                    # Reflect velocity
                    vn = vx * nx + vy * ny
                    if vn > 0:
                        vx -= 2.0 * vn * nx
                        vy -= 2.0 * vn * ny
                        # Gentle energy boost & slight tangential kick so it never gets stuck
                        vx *= speed_boost
                        vy *= speed_boost
                        # Cap speed so visuals stay smooth
                        spd = math.hypot(vx, vy)
                        if spd > 690.0:
                            scale = 690.0 / spd
                            vx *= scale
                            vy *= scale
                        # Record bounce (debounce tiny double-hits)
                        if not bounces or (t_s - bounces[-1]["timeS"]) > 0.08:
                            color_idx += 1
                            bounces.append({
                                "timeS": round(t_s, 4),
                                "frame": f,
                                "x": round(x, 2),
                                "y": round(y, 2),
                                "angle": round(math.atan2(ny, nx), 3),
                                "noteIdx": color_idx % len(PENTATONIC),
                                "color": palette[color_idx % len(palette)],
                                "progress": round(progress, 3),
                            })

        # Slightly grow ball as it bounces for viral satisfying feel
        cur_r = ball_r + min(12.0, len(bounces) * 0.8) if not escaped else ball_r + 12.0
        cur_color = palette[color_idx % len(palette)] if not escaped else "#22c55e"
        frames.append({
            "x": round(x, 2),
            "y": round(y, 2),
            "r": round(cur_r, 1),
            "color": cur_color,
            "escaped": escaped,
        })

    return frames, bounces, particles


def synth_marimba(freq: float, dur_s: float = 0.28, amp: float = 0.28) -> np.ndarray:
    t = np.linspace(0, dur_s, int(SR * dur_s), endpoint=False)
    env = np.exp(-t * 14.0) * (1.0 - np.exp(-t * 500.0))
    wave = (
        np.sin(2 * math.pi * freq * t)
        + 0.35 * np.sin(2 * math.pi * freq * 2.0 * t) * np.exp(-t * 22.0)
        + 0.12 * np.sin(2 * math.pi * freq * 3.98 * t) * np.exp(-t * 35.0)
    )
    return (wave * env * amp).astype(np.float32)


def synth_tick(amp: float = 0.22) -> np.ndarray:
    dur_s = 0.055
    t = np.linspace(0, dur_s, int(SR * dur_s), endpoint=False)
    env = np.exp(-t * 75.0)
    wave = np.sin(2 * math.pi * 1350.0 * t) + 0.5 * np.sin(2 * math.pi * 2700.0 * t)
    return (wave * env * amp).astype(np.float32)


def synth_pop(amp: float = 0.24) -> np.ndarray:
    dur_s = 0.09
    t = np.linspace(0, dur_s, int(SR * dur_s), endpoint=False)
    freq = 320.0 + 480.0 * (1.0 - np.exp(-t * 35.0))
    phase = 2 * math.pi * np.cumsum(freq) / SR
    env = np.exp(-t * 38.0) * (1.0 - np.exp(-t * 600.0))
    return (np.sin(phase) * env * amp).astype(np.float32)


def synth_ding(amp: float = 0.32) -> np.ndarray:
    dur_s = 0.75
    t = np.linspace(0, dur_s, int(SR * dur_s), endpoint=False)
    notes = [523.25, 659.25, 783.99, 1046.50]
    out = np.zeros_like(t)
    for i, f in enumerate(notes):
        delay = i * 0.045
        mask = t >= delay
        td = t[mask] - delay
        env = np.exp(-td * 4.8) * (1.0 - np.exp(-td * 300.0))
        out[mask] += np.sin(2 * math.pi * f * td) * env * (0.28 if i < 3 else 0.36)
    return (out * amp).astype(np.float32)


def synth_burst(amp: float = 0.26) -> np.ndarray:
    dur_s = 0.42
    t = np.linspace(0, dur_s, int(SR * dur_s), endpoint=False)
    freq = 220.0 * np.exp(-t * 4.5) + 70.0
    phase = 2 * math.pi * np.cumsum(freq) / SR
    env = np.exp(-t * 9.0) * (1.0 - np.exp(-t * 400.0))
    noise = np.random.default_rng(7).normal(0, 0.25, len(t)) * np.exp(-t * 16.0)
    return ((np.sin(phase) * env + noise) * amp).astype(np.float32)


def mix_at(mix: np.ndarray, clip: np.ndarray, time_s: float, gain: float = 1.0) -> None:
    start = int(round(time_s * SR))
    if start < 0 or start >= len(mix):
        return
    end = min(len(mix), start + len(clip))
    mix[start:end] += clip[: end - start] * gain


def resample_linear(audio: np.ndarray, orig_sr: int, target_sr: int) -> np.ndarray:
    if orig_sr == target_sr or len(audio) == 0:
        return audio
    new_len = int(round(len(audio) * target_sr / orig_sr))
    x_old = np.linspace(0.0, 1.0, len(audio), endpoint=False)
    x_new = np.linspace(0.0, 1.0, new_len, endpoint=False)
    return np.interp(x_new, x_old, audio).astype(np.float32)


def generate_voiceover_segments() -> list[tuple[float, np.ndarray]]:
    """Generate crisp offline US voiceover with local Kokoro-82M."""
    from kokoro_onnx import Kokoro

    print("[TTS] Loading local Kokoro-82M FP16...")
    kokoro = Kokoro(str(KOKORO_MODEL), str(KOKORO_VOICES))
    voice = "am_michael"
    segments: list[tuple[float, np.ndarray]] = []

    items = [(0.15, "Ninety percent fail number three!", 1.12)]
    for r in ROUNDS:
        items.append((r["startS"] + 0.15, r["voiceQ"], 1.12))
        items.append((r["startS"] + r["countdownS"] + 0.05, r["voiceA"], 1.10))

    for start_s, text, speed in items:
        samples, sr = kokoro.create(text, voice=voice, speed=speed, lang="en-us")
        wav = resample_linear(np.asarray(samples, dtype=np.float32), int(sr), SR)
        # Normalize each segment cleanly
        peak = float(np.max(np.abs(wav)))
        if peak > 1e-4:
            wav = wav / peak * 0.88
        segments.append((start_s, wav))
        print(f"  [{start_s:5.2f}s] {len(wav)/SR:.2f}s | {text}")
    return segments


def main() -> None:
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    mix = np.zeros(int(round(DURATION_S * SR)), dtype=np.float32)

    # 1. Subtle ambient bed
    if BGM_PATH.exists():
        bgm, bgm_sr = sf.read(str(BGM_PATH), dtype="float32")
        if bgm.ndim > 1:
            bgm = bgm.mean(axis=1)
        bgm = resample_linear(bgm, int(bgm_sr), SR)
        if len(bgm) < len(mix):
            reps = int(math.ceil(len(mix) / len(bgm)))
            bgm = np.tile(bgm, reps)
        bgm = bgm[: len(mix)]
        mix += bgm * 0.16

    # 2. Physics simulation + frame-synced procedural bounce SFX
    pop_sfx = synth_pop()
    tick_sfx = synth_tick()
    ding_sfx = synth_ding()
    burst_sfx = synth_burst()

    export_rounds = []
    for r in ROUNDS:
        frames, bounces, particles = simulate_round_physics(r)
        print(f"[PHYS] Round {r['id']} ({r['level']}): {len(frames)} frames, {len(bounces)} bounces")

        # Card appear pop
        mix_at(mix, pop_sfx, r["startS"], 0.9)

        # Every single physics bounce gets a tuned pentatonic marimba chime!
        for b in bounces:
            freq = PENTATONIC[b["noteIdx"]]
            # Subtle pitch/volume lift as countdown nears zero
            gain = 0.55 + 0.35 * b["progress"]
            mix_at(mix, synth_marimba(freq, dur_s=0.24, amp=0.30), b["timeS"], gain)

        # Last 3 seconds urgency ticks
        reveal_s = r["startS"] + r["countdownS"]
        for k in (3, 2, 1):
            mix_at(mix, tick_sfx, reveal_s - k, 0.85)

        # Reveal ding + ball escape burst
        mix_at(mix, ding_sfx, reveal_s, 1.05)
        mix_at(mix, burst_sfx, reveal_s, 0.80)

        export_rounds.append({
            "id": r["id"],
            "level": r["level"],
            "accent": r["accent"],
            "levelColor": r["levelColor"],
            "question": r["question"],
            "options": r["options"],
            "correctIndex": r["correctIndex"],
            "explanation": r["explanation"],
            "startFrame": int(round(r["startS"] * FPS)),
            "countdownFrames": int(round(r["countdownS"] * FPS)),
            "revealFrames": int(round(r["revealS"] * FPS)),
            "ballColor": r["ballColor"],
            "frames": frames,
            "bounces": bounces,
            "particles": particles,
        })

    # 3. Local Kokoro-82M voiceover
    vo_segments = generate_voiceover_segments()
    for start_s, wav in vo_segments:
        mix_at(mix, wav, start_s, 0.95)

    # Gentle soft limiter so audio never clips
    peak = float(np.max(np.abs(mix)))
    if peak > 0.96:
        mix = np.tanh(mix / peak * 1.15) * 0.92

    audio_out = OUT_DIR / "quiz_physics_audio.wav"
    sf.write(str(audio_out), mix, SR, subtype="PCM_16")
    print(f"[AUDIO] Saved {audio_out} ({len(mix)/SR:.2f}s, peak={float(np.max(np.abs(mix))):.2f})")

    data_out = SRC_DIR / "quizPhysicsData.json"
    data = {
        "fps": FPS,
        "durationS": DURATION_S,
        "totalFrames": TOTAL_FRAMES,
        "arenaRadius": 210,
        "rounds": export_rounds,
    }
    data_out.write_text(json.dumps(data), encoding="utf-8")
    print(f"[DATA] Saved {data_out} ({data_out.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
