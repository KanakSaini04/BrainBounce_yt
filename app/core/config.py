from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import requests

ROOT_DIR = Path(__file__).resolve().parent.parent.parent

# Organization folders (every part isolated in its own folder)
VOICE_ENGINE_DIR = ROOT_DIR / "1_Voice_Engine"
IMAGE_ENGINE_DIR = ROOT_DIR / "2_Image_Engine"
VIDEO_ENGINE_DIR = ROOT_DIR / "3_Video_Engine"
FINAL_OUTPUT_DIR = ROOT_DIR / "finaloutput"
WAREHOUSE_DIR = ROOT_DIR / "warehouse"
LIBRARY_DIR = ROOT_DIR / "library"
MUSIC_DIR = LIBRARY_DIR / "music"
FONTS_DIR = LIBRARY_DIR / "fonts"
SCRIPTS_DIR = LIBRARY_DIR / "scripts"
LOGS_DIR = ROOT_DIR / "app" / "logs"
DOCS_DIR = ROOT_DIR / "docs"
CORE_DIR = ROOT_DIR / "app" / "core"
APP_DIR = ROOT_DIR / "app"

CONFIG_PATH = ROOT_DIR / "config.json"
RUNS_LEDGER = LOGS_DIR / "runs.json"

# FIFO limit for finaloutput/
MAX_FINAL_VIDEOS = 3
WAREHOUSE_CATEGORIES = ("AI", "Tech", "Finance", "Uncategorized")

# Allow clean imports from numbered engine folders
for _eng_dir in (VOICE_ENGINE_DIR, IMAGE_ENGINE_DIR, VIDEO_ENGINE_DIR):
    _p = str(_eng_dir)
    if _p not in sys.path:
        sys.path.insert(0, _p)

DEFAULT_CONFIG: dict[str, Any] = {
    "app_name": "AiVideo Studio",
    "niche": "AI & Tech Finance",
    "default_category": "AI",
    "audience": "US / UK",
    "target_minutes": 10,
    "resolution": "1280x720",
    "fps": 30,
    "max_final_videos": MAX_FINAL_VIDEOS,
    "voice_engine": "edge-tts",
    "voice_name": "en-US-AndrewNeural",
    "voice_locked": True,
    "voice_rate": "+0%",
    "visual_mode": "hybrid",
    "style_prefix": (
        "Sleek editorial cinematic digital illustration, dark moody studio lighting, "
        "clean minimalist tech and finance aesthetic, high contrast, subtle cyan and "
        "amber accents, no text, no watermark"
    ),
    "caption_enabled": True,
    "caption_font_size": 22,
    "bgm_volume": 0.08,
    "script_provider": "auto",
    "gemini_api_key": "",
    "gemini_model": "gemini-2.5-flash",
    "ollama_url": "http://localhost:11434",
    "ollama_model": "llama3.2",
    "image_api_url": "",
    "pexels_api_key": "",
    "local_sd_command": "",
}

VOICE_ENGINE_OPTIONS = [
    ("Edge-TTS (Online, Default)", "edge-tts"),
    ("Kokoro-82M (Offline Local)", "kokoro"),
]

US_UK_VOICES = [
    ("US — Andrew (Locked Default)", "en-US-AndrewNeural"),
    ("US — Brian (Deep Documentary)", "en-US-BrianNeural"),
    ("US — Christopher (Clear Explainer)", "en-US-ChristopherNeural"),
    ("US — Ava (Sharp, Modern)", "en-US-AvaNeural"),
    ("UK — Ryan (Crisp British)", "en-GB-RyanNeural"),
    ("UK — Thomas (Calm British)", "en-GB-ThomasNeural"),
    ("UK — Sonia (Natural British)", "en-GB-SoniaNeural"),
]

KOKORO_VOICES = [
    ("US — Michael (Offline Default)", "am_michael"),
    ("US — Adam (Deep Offline)", "am_adam"),
    ("US — Heart (Warm Female)", "af_heart"),
    ("US — Bella (Clear Female)", "af_bella"),
    ("UK — George (British Male)", "bm_george"),
    ("UK — Emma (British Female)", "bf_emma"),
]

RESOLUTIONS = [
    ("720p Fast (1280x720)", "1280x720"),
    ("1080p HD (1920x1080)", "1920x1080"),
]


def ensure_dirs() -> None:
    for d in (
        VOICE_ENGINE_DIR,
        IMAGE_ENGINE_DIR,
        VIDEO_ENGINE_DIR,
        FINAL_OUTPUT_DIR,
        WAREHOUSE_DIR,
        LIBRARY_DIR,
        MUSIC_DIR,
        FONTS_DIR,
        SCRIPTS_DIR,
        LOGS_DIR,
        DOCS_DIR,
        CORE_DIR,
        APP_DIR,
    ):
        d.mkdir(parents=True, exist_ok=True)
    for cat in WAREHOUSE_CATEGORIES:
        (WAREHOUSE_DIR / cat).mkdir(parents=True, exist_ok=True)


def load_config() -> dict[str, Any]:
    ensure_dirs()
    cfg = dict(DEFAULT_CONFIG)
    if CONFIG_PATH.exists():
        try:
            loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                cfg.update(loaded)
        except Exception:
            pass
    return cfg


def save_config(cfg: dict[str, Any]) -> None:
    ensure_dirs()
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")


def find_binary(name: str) -> str:
    found = shutil.which(name)
    if found:
        return found
    local_app = Path.home() / "AppData" / "Local" / "Microsoft" / "WinGet" / "Packages"
    if local_app.exists():
        matches = list(local_app.rglob(f"{name}.exe"))
        if matches:
            return str(matches[0])
    raise FileNotFoundError(
        f"'{name}' not found on PATH. Install FFmpeg with: winget install Gyan.FFmpeg"
    )


def slugify(text: str, max_len: int = 42) -> str:
    slug = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower()).strip("_")
    return (slug[:max_len] or "video").strip("_")


def make_output_dir(topic: str) -> Path:
    """Create a new video folder inside finaloutput/."""
    ensure_dirs()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    proj = FINAL_OUTPUT_DIR / f"{stamp}_{slugify(topic)}"
    (proj / "visuals").mkdir(parents=True, exist_ok=True)
    return proj


def get_system_health(cfg: dict[str, Any]) -> list[tuple[str, str, bool]]:
    """Return list of (label, status_text, is_ok) for the Monitor tab."""
    ensure_dirs()
    checks: list[tuple[str, str, bool]] = []

    try:
        find_binary("ffmpeg")
        find_binary("ffprobe")
        checks.append(("FFmpeg / FFprobe", "OK — Installed", True))
    except Exception:
        checks.append(("FFmpeg / FFprobe", "MISSING", False))

    voice = cfg.get("voice_name", "en-US-AndrewNeural")
    locked = " (Locked)" if cfg.get("voice_locked") else ""
    checks.append(("Voice (Edge-TTS)", f"OK — {voice}{locked}", True))

    kokoro_dir = VOICE_ENGINE_DIR / "models"
    k_model = next(
        (
            p
            for p in (
                kokoro_dir / "kokoro-v1.0.onnx",
                kokoro_dir / "kokoro-v1.0.fp16.onnx",
                kokoro_dir / "kokoro-v1.0.int8.onnx",
            )
            if p.exists()
        ),
        None,
    )
    k_voices = kokoro_dir / "voices-v1.0.bin"
    if k_model and k_voices.exists():
        mb = k_model.stat().st_size / (1024 * 1024)
        checks.append(("Kokoro-82M (Offline)", f"OK — {k_model.name} ({mb:.0f} MB)", True))
    else:
        checks.append(("Kokoro-82M (Offline)", "Missing model/voices", False))

    try:
        res = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if res.returncode == 0 and res.stdout.strip():
            checks.append(("GPU", f"OK — {res.stdout.strip().splitlines()[0]}", True))
        else:
            checks.append(("GPU", "CPU mode", False))
    except Exception:
        checks.append(("GPU", "Not detected (CPU mode)", False))

    ollama_url = str(cfg.get("ollama_url", "http://localhost:11434")).rstrip("/")
    try:
        r = requests.get(f"{ollama_url}/api/tags", timeout=1.5)
        if r.status_code == 200:
            models = [m.get("name", "") for m in r.json().get("models", [])]
            label = f"OK — {len(models)} model(s)" if models else "Running (no model pulled)"
            checks.append(("Ollama (Local LLM)", label, bool(models)))
        else:
            checks.append(("Ollama (Local LLM)", "Offline (optional)", False))
    except Exception:
        checks.append(("Ollama (Local LLM)", "Offline (optional)", False))

    final_count = len([d for d in FINAL_OUTPUT_DIR.iterdir() if d.is_dir()])
    max_v = int(cfg.get("max_final_videos", MAX_FINAL_VIDEOS))
    checks.append(("FinalOutput (FIFO)", f"{final_count}/{max_v} videos", final_count <= max_v))

    wh_count = sum(
        1 for cat in WAREHOUSE_DIR.iterdir() if cat.is_dir() for d in cat.iterdir() if d.is_dir()
    )
    checks.append(("Warehouse Archive", f"{wh_count} archived video(s)", True))

    music_files = [p for ext in ("*.mp3", "*.wav", "*.m4a") for p in MUSIC_DIR.glob(ext)]
    checks.append(
        ("Library Music", f"OK — {len(music_files)} track(s)" if music_files else "Empty (optional)", bool(music_files))
    )

    docs_ok = (ROOT_DIR / "LICENSE").exists() and (DOCS_DIR / "RULES_AND_COMPLIANCE.md").exists()
    checks.append(("Docs & License", "OK — Complete" if docs_ok else "Missing files", docs_ok))

    return checks
