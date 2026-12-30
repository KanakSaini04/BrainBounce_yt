"""
One-command cross-platform setup for this YouTube Shorts factory.
Creates .venv, installs Python & Node dependencies, downloads Kokoro-82M
offline voice models, and prepares secrets/ for YouTube OAuth.

Usage:
  python setup.py
  python setup.py --skip-models
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
VENV_DIR = BASE_DIR / ".venv"
MOTION_DIR = BASE_DIR / "motion_engine"
MODELS_DIR = BASE_DIR / "1_Voice_Engine" / "models"
SECRETS_DIR = BASE_DIR / "secrets"

MODEL_FILES = {
    "kokoro-v1.0.fp16.onnx": (
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
        "model-files-v1.1/kokoro-v1.0.fp16.onnx"
    ),
    "voices-v1.0.bin": (
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
        "model-files-v1.1/voices-v1.0.bin"
    ),
}


def venv_python() -> Path:
    if sys.platform == "win32":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def download_file(url: str, dest: Path) -> None:
    if dest.exists() and dest.stat().st_size > 1_000_000:
        print(f"[OK] {dest.name} already exists.")
        return
    print(f"[DL] Downloading {dest.name} ...")
    tmp = dest.with_suffix(dest.suffix + ".part")
    urllib.request.urlretrieve(url, str(tmp))
    tmp.replace(dest)
    size_mb = dest.stat().st_size / (1024 * 1024)
    print(f"[OK] Saved {dest.name} ({size_mb:.1f} MB)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-models", action="store_true", help="Skip downloading Kokoro-82M models")
    args = parser.parse_args()

    # 1. Check required system binaries
    for tool in ("node", "npm", "ffmpeg"):
        if not shutil.which(tool):
            print(f"[WARN] '{tool}' not found on PATH. Install it before rendering Shorts.")

    # 2. Create .venv
    py = venv_python()
    if not py.exists():
        print("[1/4] Creating .venv ...")
        subprocess.run([sys.executable, "-m", "venv", str(VENV_DIR)], check=True)
    else:
        print("[1/4] .venv already exists.")

    # 3. Install Python packages
    print("[2/4] Installing Python requirements ...")
    subprocess.run([str(py), "-m", "pip", "install", "-r", str(BASE_DIR / "requirements.txt")], check=True)

    # 4. Install Node / Remotion packages
    print("[3/4] Installing Remotion (npm install) ...")
    npm_cmd = "npm.cmd" if sys.platform == "win32" else "npm"
    subprocess.run([npm_cmd, "install"], cwd=str(MOTION_DIR), check=True)

    # 5. Download Kokoro-82M offline voice models
    if not args.skip_models:
        print("[4/4] Checking Kokoro-82M offline voice models ...")
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        for name, url in MODEL_FILES.items():
            download_file(url, MODELS_DIR / name)
    else:
        print("[4/4] Skipped Kokoro-82M model download.")

    # 6. Prepare secrets/ directory
    SECRETS_DIR.mkdir(parents=True, exist_ok=True)
    secret_file = SECRETS_DIR / "youtube_client_secret.json"

    print("\n=== Setup Complete ===")
    print("Next steps:")
    print("  1. Edit config.json with your channel name, handle, and tags.")
    if not secret_file.exists():
        print("  2. Add your Google Cloud OAuth JSON to secrets/youtube_client_secret.json")
        print("     (see secrets/README.md for 4-step instructions).")
    print(f"  3. Build Shorts:  {py} motion_engine/build_daily_batch.py --only all")
    print(f"  4. Connect YT:    {py} motion_engine/check_channel.py --max 10")


if __name__ == "__main__":
    main()
