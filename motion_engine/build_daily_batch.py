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

from assets_gen import make_physics_thumbnail, make_quiz_thumbnail, write_srt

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
    {
        "uid": "e5",
        "question": "8 + 4 ÷ 2 = ?",
        "options": ["6", "10", "8", "12"],
        "correctIndex": 1,
        "explanation": "Divide first: 8 + 2 = 10",
        "voiceQ": "Easy one. Eight plus four divided by two.",
        "voiceA": "Ten! Divide first.",
    },
    {
        "uid": "e6",
        "question": "15 - 3 × 4 = ?",
        "options": ["48", "3", "6", "12"],
        "correctIndex": 1,
        "explanation": "Multiply first: 15 - 12 = 3",
        "voiceQ": "Easy one. Fifteen minus three times four.",
        "voiceA": "Three! Multiply first.",
    },
    {
        "uid": "e7",
        "question": "9 + 9 ÷ 9 = ?",
        "options": ["2", "10", "18", "9"],
        "correctIndex": 1,
        "explanation": "Divide first: 9 + 1 = 10",
        "voiceQ": "Easy one. Nine plus nine divided by nine.",
        "voiceA": "Ten! Not two.",
    },
    {
        "uid": "e8",
        "question": "20 ÷ 4 + 3 = ?",
        "options": ["8", "5", "2", "11"],
        "correctIndex": 0,
        "explanation": "Divide first: 5 + 3 = 8",
        "voiceQ": "Easy one. Twenty divided by four, plus three.",
        "voiceA": "Eight!",
    },
    {
        "uid": "e9",
        "question": "7 × 2 - 4 = ?",
        "options": ["14", "10", "6", "12"],
        "correctIndex": 1,
        "explanation": "Multiply first: 14 - 4 = 10",
        "voiceQ": "Easy one. Seven times two minus four.",
        "voiceA": "Ten!",
    },
    {
        "uid": "e10",
        "question": "12 - 6 ÷ 2 = ?",
        "options": ["3", "9", "6", "8"],
        "correctIndex": 1,
        "explanation": "Divide first: 12 - 3 = 9",
        "voiceQ": "Easy one. Twelve minus six divided by two.",
        "voiceA": "Nine! Divide first.",
    },
    {
        "uid": "e11",
        "question": "4 + 4 × 4 = ?",
        "options": ["32", "20", "16", "24"],
        "correctIndex": 1,
        "explanation": "Multiply first: 4 + 16 = 20",
        "voiceQ": "Easy one. Four plus four times four.",
        "voiceA": "Twenty! Always multiply first.",
    },
    {
        "uid": "e12",
        "question": "18 ÷ 3 × 2 = ?",
        "options": ["3", "12", "9", "6"],
        "correctIndex": 1,
        "explanation": "Left to right: 6 × 2 = 12",
        "voiceQ": "Easy one. Eighteen divided by three, times two.",
        "voiceA": "Twelve! Go left to right.",
    },
    {
        "uid": "e13",
        "question": "5 × 5 - 5 = ?",
        "options": ["0", "20", "25", "15"],
        "correctIndex": 1,
        "explanation": "Multiply first: 25 - 5 = 20",
        "voiceQ": "Easy one. Five times five minus five.",
        "voiceA": "Twenty!",
    },
    {
        "uid": "e14",
        "question": "30 ÷ 5 + 5 = ?",
        "options": ["3", "11", "10", "6"],
        "correctIndex": 1,
        "explanation": "Divide first: 6 + 5 = 11",
        "voiceQ": "Easy one. Thirty divided by five, plus five.",
        "voiceA": "Eleven!",
    },
    {
        "uid": "e15",
        "question": "2 + 8 ÷ 4 = ?",
        "options": ["2.5", "4", "6", "3"],
        "correctIndex": 1,
        "explanation": "Divide first: 2 + 2 = 4",
        "voiceQ": "Easy one. Two plus eight divided by four.",
        "voiceA": "Four! Divide first.",
    },
    {
        "uid": "e16",
        "question": "9 × 0 + 9 = ?",
        "options": ["0", "9", "18", "81"],
        "correctIndex": 1,
        "explanation": "Multiply first: 0 + 9 = 9",
        "voiceQ": "Easy one. Nine times zero plus nine.",
        "voiceA": "Nine! Not zero.",
    },
    {
        "uid": "e17",
        "question": "16 - 4 × 3 = ?",
        "options": ["36", "4", "8", "12"],
        "correctIndex": 1,
        "explanation": "Multiply first: 16 - 12 = 4",
        "voiceQ": "Easy one. Sixteen minus four times three.",
        "voiceA": "Four!",
    },
    {
        "uid": "e18",
        "question": "24 ÷ 6 + 2 = ?",
        "options": ["3", "6", "4", "8"],
        "correctIndex": 1,
        "explanation": "Divide first: 4 + 2 = 6",
        "voiceQ": "Easy one. Twenty-four divided by six, plus two.",
        "voiceA": "Six!",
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
    {
        "uid": "m5",
        "question": "2, 6, 18, 54, ?",
        "options": ["108", "162", "124", "216"],
        "correctIndex": 1,
        "explanation": "Multiply by 3: 54 × 3 = 162",
        "voiceQ": "Medium. Two, six, eighteen, fifty-four. What's next?",
        "voiceA": "One sixty-two! Times three.",
    },
    {
        "uid": "m6",
        "question": "1, 1, 2, 3, 5, 8, ?",
        "options": ["11", "13", "15", "12"],
        "correctIndex": 1,
        "explanation": "Add last two: 5 + 8 = 13",
        "voiceQ": "Medium. One, one, two, three, five, eight. Next?",
        "voiceA": "Thirteen! Classic Fibonacci.",
    },
    {
        "uid": "m7",
        "question": "4, 7, 12, 19, 28, ?",
        "options": ["37", "39", "41", "38"],
        "correctIndex": 1,
        "explanation": "Add +3, +5, +7, +9, +11 -> 39",
        "voiceQ": "Medium. Four, seven, twelve, nineteen, twenty-eight. Next?",
        "voiceA": "Thirty-nine! Add eleven.",
    },
    {
        "uid": "m8",
        "question": "64, 32, 16, 8, ?",
        "options": ["2", "4", "6", "0"],
        "correctIndex": 1,
        "explanation": "Divide by 2 each step: 8 ÷ 2 = 4",
        "voiceQ": "Medium. Sixty-four, thirty-two, sixteen, eight. Next?",
        "voiceA": "Four! Half each time.",
    },
    {
        "uid": "m9",
        "question": "2, 5, 11, 23, ?",
        "options": ["45", "47", "46", "49"],
        "correctIndex": 1,
        "explanation": "Double and add 1: 23 × 2 + 1 = 47",
        "voiceQ": "Medium. Two, five, eleven, twenty-three. What's next?",
        "voiceA": "Forty-seven! Double plus one.",
    },
    {
        "uid": "m10",
        "question": "81, 72, 63, 54, ?",
        "options": ["46", "45", "44", "48"],
        "correctIndex": 1,
        "explanation": "Subtract 9 each step: 54 - 9 = 45",
        "voiceQ": "Medium. Eighty-one, seventy-two, sixty-three, fifty-four. Next?",
        "voiceA": "Forty-five!",
    },
    {
        "uid": "m11",
        "question": "3, 6, 12, 24, ?",
        "options": ["36", "48", "42", "54"],
        "correctIndex": 1,
        "explanation": "Double each number: 24 × 2 = 48",
        "voiceQ": "Medium. Three, six, twelve, twenty-four. Next?",
        "voiceA": "Forty-eight!",
    },
    {
        "uid": "m12",
        "question": "1, 8, 27, 64, ?",
        "options": ["100", "125", "128", "81"],
        "correctIndex": 1,
        "explanation": "Cube numbers: 5 × 5 × 5 = 125",
        "voiceQ": "Medium. One, eight, twenty-seven, sixty-four. Next?",
        "voiceA": "One twenty-five! Five cubed.",
    },
    {
        "uid": "m13",
        "question": "10, 20, 40, 70, ?",
        "options": ["100", "110", "120", "90"],
        "correctIndex": 1,
        "explanation": "Add +10, +20, +30, +40 -> 110",
        "voiceQ": "Medium. Ten, twenty, forty, seventy. What's next?",
        "voiceA": "One ten! Plus forty.",
    },
    {
        "uid": "m14",
        "question": "99, 88, 77, 66, ?",
        "options": ["54", "55", "44", "56"],
        "correctIndex": 1,
        "explanation": "Subtract 11 each step: 66 - 11 = 55",
        "voiceQ": "Medium. Ninety-nine, eighty-eight, seventy-seven, sixty-six. Next?",
        "voiceA": "Fifty-five!",
    },
    {
        "uid": "m15",
        "question": "2, 4, 8, 16, 32, ?",
        "options": ["48", "64", "60", "72"],
        "correctIndex": 1,
        "explanation": "Double each number: 32 × 2 = 64",
        "voiceQ": "Medium. Two, four, eight, sixteen, thirty-two. Next?",
        "voiceA": "Sixty-four!",
    },
    {
        "uid": "m16",
        "question": "15% of 200 = ?",
        "options": ["15", "30", "25", "35"],
        "correctIndex": 1,
        "explanation": "10% is 20, 5% is 10 -> 30",
        "voiceQ": "Medium. What is fifteen percent of two hundred?",
        "voiceA": "Thirty!",
    },
    {
        "uid": "m17",
        "question": "7² - 9 = ?",
        "options": ["5", "40", "42", "38"],
        "correctIndex": 1,
        "explanation": "7 squared is 49, minus 9 = 40",
        "voiceQ": "Medium. Seven squared minus nine.",
        "voiceA": "Forty!",
    },
    {
        "uid": "m18",
        "question": "25% of 80 = ?",
        "options": ["15", "20", "25", "40"],
        "correctIndex": 1,
        "explanation": "Divide by 4: 80 ÷ 4 = 20",
        "voiceQ": "Medium. What is twenty-five percent of eighty?",
        "voiceA": "Twenty!",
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
    {
        "uid": "h5",
        "question": "Bat & ball cost $1.10.\nBat is $1 more than ball.\nBall costs?",
        "options": ["$0.10", "$0.05", "$0.15", "$0.01"],
        "correctIndex": 1,
        "explanation": "$0.05 + $1.05 = $1.10!",
        "voiceQ": "Hard one. A bat and ball cost one dollar ten. The bat is one dollar more. What does the ball cost?",
        "voiceA": "Five cents! Not ten.",
    },
    {
        "uid": "h6",
        "question": "You pass the person in\n2nd place in a race.\nYour new place?",
        "options": ["1st", "2nd", "3rd", "4th"],
        "correctIndex": 1,
        "explanation": "You took THEIR spot — 2nd place!",
        "voiceQ": "Hard one. You pass the person in second place. What place are you in?",
        "voiceA": "Second place! Comment your score.",
    },
    {
        "uid": "h7",
        "question": "How many months in\na year have 28 days?",
        "options": ["1", "12", "2", "6"],
        "correctIndex": 1,
        "explanation": "Every single month has 28 days!",
        "voiceQ": "Hard one. How many months in a year have twenty-eight days?",
        "voiceA": "All twelve!",
    },
    {
        "uid": "h8",
        "question": "A rooster lays an egg\non a sloped roof.\nWhich way does it roll?",
        "options": ["Left", "Neither", "Right", "Down"],
        "correctIndex": 1,
        "explanation": "Roosters don't lay eggs!",
        "voiceQ": "Hard one. A rooster lays an egg on a sloped roof. Which way does it roll?",
        "voiceA": "Neither! Roosters don't lay eggs.",
    },
    {
        "uid": "h9",
        "question": "What has hands\nbut cannot clap?",
        "options": ["Robot", "Clock", "Chair", "Tree"],
        "correctIndex": 1,
        "explanation": "A clock has hour & minute hands!",
        "voiceQ": "Hard one. What has hands but cannot clap?",
        "voiceA": "A clock! Comment your score.",
    },
    {
        "uid": "h10",
        "question": "3 cats catch 3 mice\nin 3 min. How long for\n100 cats & 100 mice?",
        "options": ["100 min", "3 min", "33 min", "1 min"],
        "correctIndex": 1,
        "explanation": "Each cat still takes 3 minutes!",
        "voiceQ": "Hard one. Three cats catch three mice in three minutes. One hundred cats, one hundred mice?",
        "voiceA": "Three minutes!",
    },
    {
        "uid": "h11",
        "question": "What gets wetter\nthe more it dries?",
        "options": ["Sponge", "Towel", "Cloud", "Hair"],
        "correctIndex": 1,
        "explanation": "A towel dries you by getting wet!",
        "voiceQ": "Hard one. What gets wetter the more it dries?",
        "voiceA": "A towel!",
    },
    {
        "uid": "h12",
        "question": "Before Mt. Everest was\nfound, what was the\ntallest mountain?",
        "options": ["K2", "Everest", "Fuji", "Alps"],
        "correctIndex": 1,
        "explanation": "It was still Mt. Everest!",
        "voiceQ": "Hard one. Before Mount Everest was discovered, what was the tallest mountain?",
        "voiceA": "Still Mount Everest!",
    },
    {
        "uid": "h13",
        "question": "Divide 30 by half\nand add 10.\nWhat do you get?",
        "options": ["25", "70", "40", "15"],
        "correctIndex": 1,
        "explanation": "30 ÷ 0.5 = 60, plus 10 = 70!",
        "voiceQ": "Hard one. Divide thirty by half and add ten.",
        "voiceA": "Seventy! Dividing by half doubles it.",
    },
    {
        "uid": "h14",
        "question": "How many times can you\nsubtract 5 from 25?",
        "options": ["5", "Once", "4", "0"],
        "correctIndex": 1,
        "explanation": "After once, it becomes 20!",
        "voiceQ": "Hard one. How many times can you subtract five from twenty-five?",
        "voiceA": "Only once! After that it's twenty.",
    },
    {
        "uid": "h15",
        "question": "A plane crashes on the\nUS-Canada border.\nWhere bury survivors?",
        "options": ["US", "Nowhere", "Canada", "Both"],
        "correctIndex": 1,
        "explanation": "You don't bury survivors!",
        "voiceQ": "Hard one. A plane crashes on the US-Canada border. Where do you bury survivors?",
        "voiceA": "Nowhere! They're alive.",
    },
    {
        "uid": "h16",
        "question": "You have 3 apples and\ntake away 2.\nHow many do YOU have?",
        "options": ["1", "2", "3", "0"],
        "correctIndex": 1,
        "explanation": "YOU took 2, so you have 2!",
        "voiceQ": "Hard one. You have three apples and take away two. How many do you have?",
        "voiceA": "Two! You took them.",
    },
    {
        "uid": "h17",
        "question": "What goes up\nbut never comes down?",
        "options": ["Rain", "Age", "Ball", "Smoke"],
        "correctIndex": 1,
        "explanation": "Your age only goes up!",
        "voiceQ": "Hard one. What goes up but never comes down?",
        "voiceA": "Your age! Comment your score.",
    },
    {
        "uid": "h18",
        "question": "The more of this\nthere is, the less you see.\nWhat is it?",
        "options": ["Light", "Darkness", "Glass", "Fog"],
        "correctIndex": 1,
        "explanation": "Darkness!",
        "voiceQ": "Hard one. The more of this there is, the less you see. What is it?",
        "voiceA": "Darkness! Subscribe for more.",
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
        (1, "EASY", e, 0.5, 6.5, 3.0),
        (2, "MEDIUM", m, 10.0, 6.5, 3.0),
        (3, "HARD", h, 19.5, 6.5, 4.0),
    ]

    rounds_json = []
    voice_lines = []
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

    # Build SRT subtitles synced to voiceover lines
    srt_entries = []
    for idx, (st, txt) in enumerate(voice_lines):
        nxt = voice_lines[idx + 1][0] - 0.1 if idx + 1 < len(voice_lines) else DURATION_S
        srt_entries.append((st, min(DURATION_S, max(st + 1.5, nxt)), txt))
    write_srt(srt_entries, day_dir / "quiz_short.srt")
    make_quiz_thumbnail(e["question"], day_dir / "quiz_short.png")

    meta = (
        f"TITLE: 90% Fail Question #3! (Easy to Hard Quiz)\n\n"
        f"DESCRIPTION:\n"
        f"Can you solve all 3 levels before the timer runs out?\n"
        f"Comment your score below: 0/3, 1/3, 2/3, or 3/3!\n\n"
        f"#quiz #brainteaser #mathquiz #trivia #shorts #riddles #brainbounce\n\n"
        f"TAGS: quiz, math quiz, brain teaser, trivia shorts, riddles, iq test, brainbounce, shorts\n\n"
        f"PINNED COMMENT:\n"
        f"Be honest — did you get #3 right on your first try? Drop your score!\n"
    )
    (day_dir / "quiz_short.txt").write_text(meta, encoding="utf-8")
    return out_mp4


MELODIES = {
    "pentatonic": PENTATONIC,
    # Public-domain Ode to Joy motif (Beethoven)
    "ode_to_joy": [
        329.63, 329.63, 349.23, 392.00, 392.00, 349.23, 329.63, 293.66,
        261.63, 261.63, 293.66, 329.63, 329.63, 293.66, 293.66,
        329.63, 329.63, 349.23, 392.00, 392.00, 349.23, 329.63, 293.66,
        261.63, 261.63, 293.66, 329.63, 293.66, 261.63, 261.63,
    ],
    # Public-domain folk motif (Korobeiniki)
    "korobeiniki": [
        659.25, 493.88, 523.25, 587.33, 523.25, 493.88, 440.00, 440.00,
        523.25, 659.25, 587.33, 523.25, 493.88, 523.25, 587.33, 659.25,
        523.25, 440.00, 440.00,
    ],
}

PHYSICS_MODE_HOOKS = {
    "grow": (
        "Every bounce makes\nthe ball BIGGER",
        "Wait for the final bounce...",
        "Every Bounce Makes The Ball Bigger...",
    ),
    "multiply": (
        "Every 3 bounces\nDOUBLES the balls",
        "How many survive 30s?",
        "Every 3 Bounces Multiplies The Balls!",
    ),
    "rings": (
        "Break ALL 4 rings\nbefore 30 seconds",
        "Can it escape the last ring?",
        "Can The Ball Break All 4 Rings?",
    ),
    "shatter": (
        "Every hit SHATTERS\na piece of the wall",
        "Wait for the final breach...",
        "Every Bounce Shatters The Wall!",
    ),
    "infinity_rings": (
        "INFINITE Rings!\nHow many can it break?",
        "They never stop coming...",
        "Ball vs INFINITE Rings! (How Many Break?)",
    ),
    "shrink_ring": (
        "The ring SHRINKS\nevery single second",
        "Can it survive?",
        "Bouncing Ball vs SHRINKING Ring!",
    ),
    "twin_rings": (
        "2 Balls vs 5\nSpinning Rings",
        "Which ball breaks free first?",
        "2 Balls vs 5 Spinning Rings!",
    ),
}


def build_physics_only(
    log: dict[str, Any], day_dir: Path, physics_mode: str = "random"
) -> Path:
    seed = random.randint(1000, 999999)
    log["physics_seeds"].append(seed)
    rng = random.Random(seed)

    all_modes = ["grow", "multiply", "rings", "shatter", "infinity_rings", "shrink_ring", "twin_rings"]
    if physics_mode == "random":
        mode = rng.choice(all_modes)
    else:
        mode = physics_mode

    hook_top, hook_sub, title_prefix = PHYSICS_MODE_HOOKS[mode]
    melody_name = rng.choice(list(MELODIES.keys()))
    melody = MELODIES[melody_name]

    arena_r = 400.0
    ball_r = 22.0 if mode == "grow" else 18.0
    escape_frame = int(26.5 * FPS)

    substeps = 8
    dt = (1.0 / FPS) / substeps
    x = rng.uniform(-60.0, 60.0)
    y = -110.0 if mode not in ("rings", "infinity_rings", "twin_rings") else 0.0
    vx = rng.choice([-1.0, 1.0]) * rng.uniform(320.0, 420.0)
    vy = rng.uniform(60.0, 160.0)
    gravity = 760.0
    speed_boost = 1.02 if mode == "grow" else 1.012
    color_idx = 0

    # Concentric / Infinity / Twin rings setup
    rings_meta: list[dict[str, Any]] = []
    active_ring_idx = 0
    if mode == "rings":
        ring_radii = [170.0, 245.0, 320.0, 400.0]
        ring_colors = ["#FFE600", "#3B82F6", "#EF4444", "#FFFFFF"]
        ring_speeds = [1.8, -1.5, 1.3, -1.1]
        for i, rr in enumerate(ring_radii):
            rings_meta.append({
                "radius": rr,
                "breakFrame": int((6.5 * (i + 1)) * FPS),
                "speedDeg": ring_speeds[i],
                "color": ring_colors[i],
            })
    elif mode == "infinity_rings":
        for i in range(10):
            rings_meta.append({
                "radius": 165.0 + i * 52.0,
                "breakFrame": int((2.6 * (i + 1)) * FPS),
                "speedDeg": 1.9 if i % 2 == 0 else -1.6,
                "color": FLAT_BALL_COLORS[i % len(FLAT_BALL_COLORS)],
            })
    elif mode == "twin_rings":
        ring_radii = [165.0, 225.0, 285.0, 345.0, 405.0]
        for i, rr in enumerate(ring_radii):
            rings_meta.append({
                "radius": rr,
                "breakFrame": int((5.2 * (i + 1)) * FPS),
                "speedDeg": 2.1 if i % 2 == 0 else -1.8,
                "color": FLAT_BALL_COLORS[i % len(FLAT_BALL_COLORS)],
            })

    # Shatter walls setup (16 arc segments)
    walls_meta: list[dict[str, Any]] = []
    if mode == "shatter":
        n_walls = 16
        step = 360.0 / n_walls
        for i in range(n_walls):
            walls_meta.append({
                "id": i,
                "startDeg": round(i * step, 1),
                "endDeg": round((i + 1) * step, 1),
                "breakFrame": 99999,
                "color": FLAT_BALL_COLORS[i % len(FLAT_BALL_COLORS)],
            })

    # Extra balls for multiply / twin_rings mode
    extra_states: list[dict[str, Any]] = []
    extra_tracks: list[list[dict[str, Any]]] = []
    MAX_EXTRA = 15
    if mode == "twin_rings":
        extra_states.append({
            "x": -x,
            "y": -20.0,
            "vx": -vx,
            "vy": vy * 0.85,
            "r": 18.0,
            "color": "#3B82F6",
            "spawnFrame": 0,
        })
        extra_tracks.append([])
    arena_radii: list[float] = []

    frames = []
    bounces = []
    particles = []
    escaped = False
    last_bounce_frame = -10

    def spawn_burst(f_idx: int, bx: float, by: float, count: int, clr: str | None = None) -> None:
        for i in range(count):
            pa = (2.0 * math.pi * i) / count + rng.uniform(-0.1, 0.1)
            pspd = rng.uniform(180.0, 560.0)
            particles.append({
                "frame": f_idx,
                "x": round(bx, 1),
                "y": round(by, 1),
                "vx": round(math.cos(pa) * pspd, 1),
                "vy": round(math.sin(pa) * pspd, 1),
                "color": clr if clr else FLAT_BALL_COLORS[i % len(FLAT_BALL_COLORS)],
                "size": round(rng.uniform(6.0, 14.0), 1),
            })

    for f in range(TOTAL_FRAMES):
        # Concentric / Infinity / Twin ring break trigger
        if mode in ("rings", "infinity_rings", "twin_rings"):
            while (
                active_ring_idx < len(rings_meta)
                and f >= rings_meta[active_ring_idx]["breakFrame"]
            ):
                rr = (
                    max(95.0, rings_meta[active_ring_idx]["radius"] - f * 0.14)
                    if mode == "infinity_rings"
                    else rings_meta[active_ring_idx]["radius"]
                )
                rc = rings_meta[active_ring_idx]["color"]
                for k in range(18):
                    ang = (2.0 * math.pi * k) / 18.0
                    spawn_burst(f, math.cos(ang) * rr, math.sin(ang) * rr, 2, rc)
                active_ring_idx += 1

        if f == escape_frame and not escaped:
            escaped = True
            angle = math.atan2(y, x) if (x != 0 or y != 0) else -math.pi / 2
            vx = math.cos(angle) * 760.0
            vy = math.sin(angle) * 760.0 - 150.0
            spawn_burst(f, x, y, 42)

        if mode == "shrink_ring":
            cur_arena_r = max(135.0, arena_r - (f / max(1, escape_frame)) * 255.0)
        elif mode == "infinity_rings" and active_ring_idx < len(rings_meta):
            cur_arena_r = max(95.0, rings_meta[active_ring_idx]["radius"] - f * 0.14)
        elif mode in ("rings", "twin_rings") and active_ring_idx < len(rings_meta):
            cur_arena_r = rings_meta[active_ring_idx]["radius"]
        else:
            cur_arena_r = arena_r
        arena_radii.append(round(cur_arena_r, 1))

        for _ in range(substeps):
            vy += gravity * dt
            x += vx * dt
            y += vy * dt

            if not escaped:
                max_r = max(40.0, cur_arena_r - ball_r)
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
                            if mode == "grow":
                                ball_r = min(135.0, ball_r + 2.4)
                            bounces.append({
                                "timeS": round(f / FPS, 4),
                                "frame": f,
                                "x": round(x, 1),
                                "y": round(y, 1),
                                "color": FLAT_BALL_COLORS[color_idx],
                            })
                            # Multiply mode: spawn extra ball every 3rd bounce
                            if (
                                mode == "multiply"
                                and len(bounces) % 3 == 0
                                and len(extra_states) < MAX_EXTRA
                            ):
                                ang = math.atan2(vy, vx) + rng.uniform(-0.85, 0.85)
                                bspd = max(360.0, min(900.0, math.hypot(vx, vy)))
                                extra_states.append({
                                    "x": x,
                                    "y": y,
                                    "vx": math.cos(ang) * bspd,
                                    "vy": math.sin(ang) * bspd,
                                    "r": 16.0,
                                    "color": FLAT_BALL_COLORS[(color_idx + len(extra_states)) % len(FLAT_BALL_COLORS)],
                                    "spawnFrame": f,
                                })
                                extra_tracks.append([
                                    {"x": 0, "y": 0, "r": 0, "color": "#000000", "escaped": False}
                                    for _ in range(f)
                                ])
                            # Shatter mode: break closest unbroken wall segment
                            if mode == "shatter":
                                hit_deg = (math.degrees(math.atan2(y, x)) + 360.0) % 360.0
                                for w in walls_meta:
                                    if w["breakFrame"] > f and w["startDeg"] <= hit_deg < w["endDeg"]:
                                        w["breakFrame"] = f
                                        spawn_burst(f, x, y, 8, w["color"])
                                        break

            # Step extra balls in multiply mode
            for eb in extra_states:
                eb["vy"] += gravity * dt
                eb["x"] += eb["vx"] * dt
                eb["y"] += eb["vy"] * dt
                if not escaped:
                    mr = arena_r - eb["r"]
                    d = math.hypot(eb["x"], eb["y"])
                    if d >= mr and d > 1e-6:
                        enx, eny = eb["x"] / d, eb["y"] / d
                        eb["x"] = enx * mr
                        eb["y"] = eny * mr
                        evn = eb["vx"] * enx + eb["vy"] * eny
                        if evn > 0:
                            eb["vx"] -= 2.0 * evn * enx
                            eb["vy"] -= 2.0 * evn * eny

        frames.append({
            "x": round(x, 1),
            "y": round(y, 1),
            "r": round(ball_r, 1),
            "color": FLAT_BALL_COLORS[color_idx],
            "escaped": escaped,
        })
        for idx_eb, eb in enumerate(extra_states):
            extra_tracks[idx_eb].append({
                "x": round(eb["x"], 1),
                "y": round(eb["y"], 1),
                "r": round(eb["r"], 1),
                "color": eb["color"],
                "escaped": escaped,
            })

    (SRC_DIR / "physicsOnlyData.json").write_text(
        json.dumps({
            "mode": mode,
            "arenaRadius": arena_r,
            "arenaRadii": arena_radii,
            "escapeFrame": escape_frame,
            "hookTop": hook_top,
            "hookSub": hook_sub,
            "frames": frames,
            "extraBalls": extra_tracks,
            "rings": rings_meta,
            "walls": walls_meta,
            "bounces": bounces,
            "particles": particles,
        }),
        encoding="utf-8",
    )

    audio = np.zeros(int(DURATION_S * SR), dtype=np.float32)
    for i, b in enumerate(bounces):
        freq = melody[i % len(melody)]
        add_tone(audio, b["timeS"], freq, 0.36, 0.34, decay=8.5)
    esc_s = escape_frame / FPS
    for f_hz, dt_s in ((523.25, 0.0), (659.25, 0.04), (783.99, 0.08), (1046.5, 0.12)):
        add_tone(audio, esc_s + dt_s, f_hz, 0.85, 0.30, decay=4.0)

    wav_path = OUT_DIR / "_physics_only_audio.wav"
    normalize_and_save(audio, wav_path, peak_target=0.84)

    out_mp4 = day_dir / "physics_short.mp4"
    render_and_mux("PhysicsOnlyShort", wav_path, out_mp4)
    wav_path.unlink(missing_ok=True)

    srt_entries = [
        (0.0, 3.0, hook_top.replace("\n", " ")),
        (3.0, max(4.5, esc_s - 0.5), hook_sub),
        (esc_s, DURATION_S, f"It escaped at {len(bounces)} bounces!"),
    ]
    write_srt(srt_entries, day_dir / "physics_short.srt")
    make_physics_thumbnail(len(bounces), hook_top, day_dir / "physics_short.png")

    meta = (
        f"TITLE: {title_prefix} ({len(bounces)} Bounces)\n\n"
        f"DESCRIPTION:\n"
        f"Sound ON! Mode: {mode.upper()} | Melody: {melody_name.replace('_', ' ').title()}.\n"
        f"Did you expect it to escape at {len(bounces)} bounces?\n\n"
        f"#satisfying #bouncingball #physics #simulation #oddlysatisfying #shorts #brainbounce\n\n"
        f"TAGS: bouncing ball, {mode}, satisfying, physics simulation, oddly satisfying, ball escape, brainbounce, shorts\n\n"
        f"PINNED COMMENT:\n"
        f"Which mode next: GROW, MULTIPLY, RINGS, or SHATTER? Comment below!\n"
    )
    (day_dir / "physics_short.txt").write_text(meta, encoding="utf-8")
    return out_mp4


ODD_PAIRS = [
    ("8", "3", "Number"),
    ("9", "6", "Number"),
    ("O", "Q", "Letter"),
    ("M", "W", "Letter"),
    ("E", "F", "Letter"),
    ("5", "S", "Number"),
    ("1", "I", "Number"),
    ("B", "R", "Letter"),
    ("P", "R", "Letter"),
    ("C", "G", "Letter"),
    ("2", "Z", "Number"),
    ("0", "D", "Number"),
]

WHO_BANK = [
    ("w1", "LAND AREA", "Which country is BIGGER?", "BRAZIL", "8.5M km²", "AUSTRALIA", "7.7M km²", "left"),
    ("w2", "POPULATION", "Which has MORE people?", "JAPAN", "124M", "MEXICO", "130M", "right"),
    ("w3", "WORLD CUPS", "More FIFA World Cups?", "BRAZIL", "5", "GERMANY", "4", "left"),
    ("w4", "LAND AREA", "Which country is BIGGER?", "INDIA", "3.3M km²", "ARGENTINA", "2.8M km²", "left"),
    ("w5", "LAND AREA", "Which country is BIGGER?", "CANADA", "10.0M km²", "USA", "9.8M km²", "left"),
    ("w6", "WORLD CUPS", "More FIFA World Cups?", "ITALY", "4", "FRANCE", "2", "left"),
    ("w7", "WORLD CUPS", "More FIFA World Cups?", "ARGENTINA", "3", "ENGLAND", "1", "left"),
    ("w8", "POPULATION", "Which has MORE people?", "INDONESIA", "280M", "PAKISTAN", "245M", "left"),
    ("w9", "LAND AREA", "Which country is BIGGER?", "ALGERIA", "2.4M km²", "EGYPT", "1.0M km²", "left"),
    ("w10", "LAND AREA", "Which country is BIGGER?", "RUSSIA", "17.1M km²", "CHINA", "9.6M km²", "left"),
    ("w11", "POPULATION", "Which has MORE people?", "NIGERIA", "230M", "BRAZIL", "212M", "left"),
    ("w12", "LAND AREA", "Which country is BIGGER?", "KAZAKHSTAN", "2.7M km²", "MEXICO", "2.0M km²", "left"),
]


def build_odd_one_out(log: dict[str, Any], day_dir: Path) -> Path:
    rng = random.Random(random.randint(1000, 999999))
    chosen = rng.sample(ODD_PAIRS, 3)
    specs = [
        (1, "EASY", 5, 5, 0.0, 7.0, 3.0),
        (2, "MEDIUM", 6, 6, 10.0, 7.0, 3.0),
        (3, "HARD", 7, 7, 20.0, 7.0, 3.0),
    ]
    rounds_json = []
    voice_lines = []
    for (rid, lvl, rows, cols, st, cd, rev), (common, odd, kind) in zip(specs, chosen):
        odd_idx = rng.randrange(rows * cols)
        prompt = f"Find the ODD {kind}!"
        rounds_json.append({
            "id": rid,
            "level": lvl,
            "prompt": prompt,
            "rows": rows,
            "cols": cols,
            "common": common,
            "odd": odd,
            "oddIndex": odd_idx,
            "startFrame": int(round(st * FPS)),
            "countdownFrames": int(round(cd * FPS)),
            "revealFrames": int(round(rev * FPS)),
        })
        voice_lines.append((st + 0.1, f"Level {rid}. {prompt}"))
        voice_lines.append((st + cd + 0.05, f"There it is! The odd one is {odd}."))

    (SRC_DIR / "oddOneOutData.json").write_text(
        json.dumps({"rounds": rounds_json}, indent=2),
        encoding="utf-8",
    )

    audio = synthesize_kokoro_lines(voice_lines)
    for rid, lvl, rows, cols, st, cd, rev in specs:
        add_tone(audio, st, 520.0, 0.09, 0.18, decay=28.0)
        for tick in (3, 2, 1):
            add_tone(audio, st + cd - tick, 880.0, 0.08, 0.22, decay=24.0)
        add_tone(audio, st + cd, 523.25, 0.45, 0.25, decay=6.0)
        add_tone(audio, st + cd + 0.06, 659.25, 0.45, 0.22, decay=6.0)
    add_bgm(audio, gain=0.05)

    wav_path = OUT_DIR / "_odd_one_out_audio.wav"
    normalize_and_save(audio, wav_path, peak_target=0.82)
    out_mp4 = day_dir / "odd_one_out_short.mp4"
    render_and_mux("OddOneOutShort", wav_path, out_mp4)
    wav_path.unlink(missing_ok=True)

    srt_entries = []
    for idx, (st, txt) in enumerate(voice_lines):
        nxt = voice_lines[idx + 1][0] - 0.1 if idx + 1 < len(voice_lines) else DURATION_S
        srt_entries.append((st, min(DURATION_S, max(st + 1.5, nxt)), txt))
    write_srt(srt_entries, day_dir / "odd_one_out_short.srt")
    make_quiz_thumbnail("Find The ODD One Out!", day_dir / "odd_one_out_short.png")

    meta = (
        "TITLE: Only 1% Spot All 3 Odd Ones Out! (Eye Test)\n\n"
        "DESCRIPTION:\n"
        "Can your eyes beat the 7-second timer on all 3 grids?\n"
        "Comment your score: 1/3, 2/3, or 3/3!\n\n"
        "#oddoneout #eyetest #quiz #puzzle #shorts #brainbounce\n\n"
        "TAGS: odd one out, find the odd one out, eye test, visual puzzle, brain game, quiz shorts, brainbounce, shorts\n\n"
        "PINNED COMMENT:\n"
        "Which level got you? Drop your score below!\n"
    )
    (day_dir / "odd_one_out_short.txt").write_text(meta, encoding="utf-8")
    return out_mp4


def build_who_has_more(log: dict[str, Any], day_dir: Path) -> Path:
    rng = random.Random(random.randint(1000, 999999))
    chosen = rng.sample(WHO_BANK, 3)
    specs = [(1, 0.0, 7.0, 3.0), (2, 10.0, 7.0, 3.0), (3, 20.0, 7.0, 3.0)]
    rounds_json = []
    voice_lines = []
    for (rid, st, cd, rev), (uid, cat, q, ln, lv, rn, rv, win) in zip(specs, chosen):
        rounds_json.append({
            "id": rid,
            "category": cat,
            "question": q,
            "leftName": ln,
            "leftValue": lv,
            "rightName": rn,
            "rightValue": rv,
            "winner": win,
            "startFrame": int(round(st * FPS)),
            "countdownFrames": int(round(cd * FPS)),
            "revealFrames": int(round(rev * FPS)),
        })
        wname = ln if win == "left" else rn
        voice_lines.append((st + 0.1, f"{ln} or {rn}. {q}"))
        voice_lines.append((st + cd + 0.05, f"{wname} wins!"))

    (SRC_DIR / "whoHasMoreData.json").write_text(
        json.dumps({"rounds": rounds_json}, indent=2),
        encoding="utf-8",
    )

    audio = synthesize_kokoro_lines(voice_lines)
    for rid, st, cd, rev in specs:
        add_tone(audio, st, 520.0, 0.09, 0.18, decay=28.0)
        for tick in (3, 2, 1):
            add_tone(audio, st + cd - tick, 880.0, 0.08, 0.22, decay=24.0)
        add_tone(audio, st + cd, 523.25, 0.45, 0.25, decay=6.0)
        add_tone(audio, st + cd + 0.06, 783.99, 0.45, 0.22, decay=6.0)
    add_bgm(audio, gain=0.05)

    wav_path = OUT_DIR / "_who_has_more_audio.wav"
    normalize_and_save(audio, wav_path, peak_target=0.82)
    out_mp4 = day_dir / "who_has_more_short.mp4"
    render_and_mux("WhoHasMoreShort", wav_path, out_mp4)
    wav_path.unlink(missing_ok=True)

    srt_entries = []
    for idx, (st, txt) in enumerate(voice_lines):
        nxt = voice_lines[idx + 1][0] - 0.1 if idx + 1 < len(voice_lines) else DURATION_S
        srt_entries.append((st, min(DURATION_S, max(st + 1.5, nxt)), txt))
    write_srt(srt_entries, day_dir / "who_has_more_short.srt")
    make_quiz_thumbnail(f"{chosen[0][3]} vs {chosen[0][5]}!", day_dir / "who_has_more_short.png")

    meta = (
        f"TITLE: {chosen[0][3]} vs {chosen[0][5]} — Can You Get 3/3?\n\n"
        "DESCRIPTION:\n"
        "Two rivals, one question, 7 seconds each!\n"
        "Comment your score: 0/3, 1/3, 2/3, or 3/3!\n\n"
        "#trivia #geography #quiz #whohasmore #shorts #brainbounce\n\n"
        "TAGS: who has more, country comparison, geography quiz, trivia shorts, brainbounce, shorts\n\n"
        "PINNED COMMENT:\n"
        "Which matchup surprised you most? Drop your score!\n"
    )
    (day_dir / "who_has_more_short.txt").write_text(meta, encoding="utf-8")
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
            "ffmpeg", "-nostdin", "-y",
            "-i", str(tmp_video),
            "-i", str(audio_wav),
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


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--only",
        choices=["quiz", "physics", "odd", "who", "both", "all"],
        default="both",
    )
    parser.add_argument(
        "--physics-mode",
        choices=[
            "random",
            "grow",
            "multiply",
            "rings",
            "shatter",
            "infinity_rings",
            "shrink_ring",
            "twin_rings",
        ],
        default="random",
    )
    args = parser.parse_args()

    today = datetime.date.today().isoformat()
    day_dir = OUT_DIR / today
    day_dir.mkdir(parents=True, exist_ok=True)

    log = load_used_log()
    log["day_count"] = log.get("day_count", 0) + 1

    # Ensure imported JSONs exist before Remotion bundles Root.tsx
    if not (SRC_DIR / "quizOnlyData.json").exists():
        (SRC_DIR / "quizOnlyData.json").write_text('{"rounds":[]}', encoding="utf-8")
    if not (SRC_DIR / "physicsOnlyData.json").exists():
        (SRC_DIR / "physicsOnlyData.json").write_text(
            '{"mode":"grow","arenaRadius":400,"escapeFrame":795,"hookTop":"","hookSub":"","frames":[{"x":0,"y":0,"r":22,"color":"#FFE600","escaped":false}],"bounces":[],"particles":[]}',
            encoding="utf-8",
        )
    if not (SRC_DIR / "oddOneOutData.json").exists():
        (SRC_DIR / "oddOneOutData.json").write_text('{"rounds":[]}', encoding="utf-8")
    if not (SRC_DIR / "whoHasMoreData.json").exists():
        (SRC_DIR / "whoHasMoreData.json").write_text('{"rounds":[]}', encoding="utf-8")

    built = []
    if args.only in ("physics", "both", "all"):
        print(f">>> Building PhysicsOnlyShort (mode={args.physics_mode})...")
        built.append(build_physics_only(log, day_dir, physics_mode=args.physics_mode))
    if args.only in ("quiz", "both", "all"):
        print(">>> Building QuizOnlyShort...")
        built.append(build_quiz_only(log, day_dir))
    if args.only in ("odd", "all"):
        print(">>> Building OddOneOutShort...")
        built.append(build_odd_one_out(log, day_dir))
    if args.only in ("who", "all"):
        print(">>> Building WhoHasMoreShort...")
        built.append(build_who_has_more(log, day_dir))

    save_used_log(log)
    print("\nDONE:")
    for p in built:
        print(f"  {p} ({p.stat().st_size / (1024*1024):.1f} MB)")


if __name__ == "__main__":
    main()
