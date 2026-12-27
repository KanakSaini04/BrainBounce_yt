import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from app.core.config import SCRIPTS_DIR, get_system_health, load_config
from app.core.pipeline import run_pipeline


def main() -> None:
    cfg = load_config()
    print("=== AiVideo Studio System Check ===")
    for label, status, ok in get_system_health(cfg):
        tag = "OK" if ok else "WARN"
        print(f"  [{tag}] {label}: {status}")

    script_file = SCRIPTS_DIR / "video_01_script.txt"
    if not script_file.exists():
        raise FileNotFoundError(f"Script not found: {script_file}")

    script_text = script_file.read_text(encoding="utf-8")
    topic = "The $1.8 Trillion AI Test: Crash or Boom in 2027?"

    print(f"\n=== Rendering Video #1 ({topic}) ===")
    out_dir = run_pipeline(
        topic=topic,
        cfg=cfg,
        custom_script=script_text,
        target_minutes=10,
        category="AI",
        log=lambda msg: print(msg),
        progress=lambda val, stage: print(f"  [{int(val * 100):3d}%] {stage}"),
    )
    print(f"\n=== DONE ===\nOutput: {out_dir}")


if __name__ == "__main__":
    main()
