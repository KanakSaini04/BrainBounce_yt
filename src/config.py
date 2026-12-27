from __future__ import annotations

import json
import re
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT_DIR / "config.json"
PROJECTS_DIR = ROOT_DIR / "projects"
ASSETS_DIR = ROOT_DIR / "assets"
MUSIC_DIR = ASSETS_DIR / "music"
FONTS_DIR = ASSETS_DIR / "fonts"

DEFAULT_CONFIG: dict[str, Any] = {
    "app_name": "AiVideo Studio",
    "niche": "AI & Tech Finance",
    "audience": "US / UK",
    "target_minutes": 10,
    "resolution": "1280x720",
    "fps": 30,
    "voice_engine": "edge-tts",
    "voice_name": "en-US-AndrewNeural",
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
    "pexels_api_key": "",
    "local_sd_command": "",
}

US_UK_VOICES = [
    ("US — Andrew (Warm, Natural)", "en-US-AndrewNeural"),
    ("US — Brian (Deep Documentary)", "en-US-BrianNeural"),
    ("US — Christopher (Clear Explainer)", "en-US-ChristopherNeural"),
    ("US — Ava (Sharp, Modern)", "en-US-AvaNeural"),
    ("UK — Ryan (Crisp British)", "en-GB-RyanNeural"),
    ("UK — Thomas (Calm British)", "en-GB-ThomasNeural"),
    ("UK — Sonia (Natural British)", "en-GB-SoniaNeural"),
]

RESOLUTIONS = [
    ("720p Fast (1280x720)", "1280x720"),
    ("1080p HD (1920x1080)", "1920x1080"),
]


def ensure_dirs() -> None:
    for d in (PROJECTS_DIR, ASSETS_DIR, MUSIC_DIR, FONTS_DIR):
        d.mkdir(parents=True, exist_ok=True)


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
    # Common WinGet fallback path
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


def make_project_dir(topic: str) -> Path:
    ensure_dirs()
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    proj = PROJECTS_DIR / f"{stamp}_{slugify(topic)}"
    (proj / "visuals").mkdir(parents=True, exist_ok=True)
    return proj
