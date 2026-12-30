"""
Cross-platform configuration & binary discovery helper.
Reads repo-root config.json (and optional config.local.json override) so anyone
can fork the repo, change their channel branding in one file, and run on
Windows, macOS, or Linux.
"""
from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent.parent
CONFIG_PATH = BASE_DIR / "config.json"
LOCAL_CONFIG_PATH = BASE_DIR / "config.local.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "channel_name": "MyShortsChannel",
    "channel_handle": "@MyShortsChannel",
    "brand_hashtag": "#shorts",
    "default_tags": ["shorts", "quiz", "brainteaser", "satisfying", "physics"],
    "default_privacy": "private",
    "voice": "am_michael",
    "voice_speed": 1.08,
    "shorts_per_day": 6,
}


def load_config() -> dict[str, Any]:
    cfg = dict(DEFAULT_CONFIG)
    for path in (CONFIG_PATH, LOCAL_CONFIG_PATH):
        if path.exists():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    cfg.update(loaded)
            except (json.JSONDecodeError, OSError):
                pass
    return cfg


def find_chrome() -> str | None:
    """Return path to Chrome/Chromium executable, or None to let Remotion auto-detect."""
    env_path = os.environ.get("CHROME_PATH") or os.environ.get("BROWSER_EXECUTABLE")
    if env_path and Path(env_path).exists():
        return env_path

    candidates: list[str] = []
    if sys.platform == "win32":
        program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        program_files_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
        local_app = os.environ.get("LOCALAPPDATA", "")
        candidates.extend([
            str(Path(program_files) / "Google" / "Chrome" / "Application" / "chrome.exe"),
            str(Path(program_files_x86) / "Google" / "Chrome" / "Application" / "chrome.exe"),
            str(Path(local_app) / "Google" / "Chrome" / "Application" / "chrome.exe") if local_app else "",
            str(Path(program_files) / "Microsoft" / "Edge" / "Application" / "msedge.exe"),
        ])
    elif sys.platform == "darwin":
        candidates.extend([
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/Applications/Chromium.app/Contents/MacOS/Chromium",
        ])

    for path in candidates:
        if path and Path(path).exists():
            return path

    for name in ("google-chrome", "chromium", "chromium-browser", "chrome"):
        found = shutil.which(name)
        if found:
            return found

    return None


def find_remotion_cmd(motion_dir: Path) -> str:
    """Return platform-appropriate path to the local Remotion CLI binary."""
    bin_dir = motion_dir / "node_modules" / ".bin"
    if sys.platform == "win32":
        cmd = bin_dir / "remotion.cmd"
        if cmd.exists():
            return str(cmd)
    unix_cmd = bin_dir / "remotion"
    if unix_cmd.exists():
        return str(unix_cmd)
    return "remotion"


def build_node_env() -> dict[str, str]:
    """Return os.environ copy with standard Node.js install dirs appended if present."""
    env = os.environ.copy()
    sep = ";" if sys.platform == "win32" else ":"
    extra_dirs: list[str] = []
    if sys.platform == "win32":
        pf = os.environ.get("ProgramFiles", r"C:\Program Files")
        extra_dirs.append(str(Path(pf) / "nodejs"))
    elif sys.platform == "darwin":
        extra_dirs.extend(["/opt/homebrew/bin", "/usr/local/bin"])
    else:
        extra_dirs.append("/usr/local/bin")

    current_path = env.get("PATH", "")
    for d in extra_dirs:
        if Path(d).exists() and d not in current_path:
            current_path = f"{current_path}{sep}{d}" if current_path else d
    env["PATH"] = current_path
    return env


def find_bold_font_paths() -> list[str]:
    """Return prioritized list of bold sans-serif font paths across OSes."""
    if sys.platform == "win32":
        win_fonts = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        return [
            str(win_fonts / "ariblk.ttf"),
            str(win_fonts / "arialbd.ttf"),
            str(win_fonts / "impact.ttf"),
            str(win_fonts / "segoeuib.ttf"),
        ]
    if sys.platform == "darwin":
        return [
            "/System/Library/Fonts/Supplemental/Arial Black.ttf",
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Supplemental/Impact.ttf",
            "/Library/Fonts/Arial Bold.ttf",
        ]
    return [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
    ]
