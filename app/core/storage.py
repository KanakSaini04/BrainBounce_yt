from __future__ import annotations

import json
import re
import shutil
from pathlib import Path
from typing import Callable

from .config import (
    FINAL_OUTPUT_DIR,
    MAX_FINAL_VIDEOS,
    WAREHOUSE_CATEGORIES,
    WAREHOUSE_DIR,
    ensure_dirs,
)

LogFn = Callable[[str], None]


def detect_category(topic: str, fallback: str = "Uncategorized") -> str:
    """Classify a video folder into AI, Tech, Finance, or Uncategorized."""
    low = topic.lower()
    if any(k in low for k in ("ai", "gpt", "llm", "neural", "agent", "openai", "gemini", "claude", "anthropic", "model")):
        return "AI"
    if any(k in low for k in ("stock", "market", "finance", "bank", "gdp", "economy", "inflation", "invest", "fed", "sp500", "s&p", "dollar", "pound", "trillion", "billion", "crash", "boom")):
        return "Finance"
    if any(k in low for k in ("chip", "nvidia", "tech", "software", "cloud", "quantum", "hardware", "gpu", "cpu", "apple", "microsoft", "google", "amazon", "cyber")):
        return "Tech"
    return fallback if fallback in WAREHOUSE_CATEGORIES else "Uncategorized"


def _read_folder_category(folder: Path, default_cat: str = "AI") -> str:
    meta_json = folder / "script.json"
    if meta_json.exists():
        try:
            data = json.loads(meta_json.read_text(encoding="utf-8"))
            cat = str(data.get("category", "")).strip()
            if cat in WAREHOUSE_CATEGORIES:
                return cat
            return detect_category(str(data.get("topic", folder.name)), fallback=default_cat)
        except Exception:
            pass
    cleaned = re.sub(r"^\d{8}_\d{6}_", "", folder.name).replace("_", " ")
    return detect_category(cleaned, fallback=default_cat)


def list_final_videos() -> list[Path]:
    """Return finaloutput video folders sorted oldest -> newest (FIFO order)."""
    ensure_dirs()
    dirs = [d for d in FINAL_OUTPUT_DIR.iterdir() if d.is_dir()]
    dirs.sort(key=lambda p: (p.name, p.stat().st_mtime))
    return dirs


def list_warehouse_videos() -> dict[str, list[Path]]:
    """Return mapping of category -> list of archived video folders (newest first)."""
    ensure_dirs()
    out: dict[str, list[Path]] = {}
    for cat in WAREHOUSE_CATEGORIES:
        cat_dir = WAREHOUSE_DIR / cat
        items = [d for d in cat_dir.iterdir() if d.is_dir()]
        items.sort(key=lambda p: p.name, reverse=True)
        out[cat] = items
    return out


def enforce_fifo_to_warehouse(
    max_videos: int = MAX_FINAL_VIDEOS,
    default_category: str = "AI",
    log: LogFn | None = None,
) -> list[tuple[str, str]]:
    """
    Keep ONLY the newest `max_videos` (default: 3) folders inside finaloutput/.
    Older folders are moved (FIFO) into warehouse/<category>/<folder_name>/.
    Returns list of (folder_name, destination_category) for moved items.
    """
    ensure_dirs()
    moved: list[tuple[str, str]] = []
    videos = list_final_videos()

    while len(videos) > max_videos:
        oldest = videos.pop(0)
        category = _read_folder_category(oldest, default_cat=default_category)
        dest_dir = WAREHOUSE_DIR / category
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest = dest_dir / oldest.name
        if dest.exists():
            shutil.rmtree(dest, ignore_errors=True)
        shutil.move(str(oldest), str(dest))
        moved.append((oldest.name, category))
        if log:
            log(f"FIFO -> Warehouse [{category}]: {oldest.name}")
    return moved
