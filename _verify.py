import sys

sys.path.insert(0, ".")
from app.core.config import load_config, get_system_health, SCRIPTS_DIR
from app.core.compliance import run_compliance_check
import app.core.pipeline
import app.app
import voice_engine
import timing_engine
import image_engine
import video_engine

print("IMPORTS_OK")
cfg = load_config()
for label, status, ok in get_system_health(cfg):
    tag = "OK" if ok else "WARN"
    print(f"[{tag}] {label}: {status}")

script_path = SCRIPTS_DIR / "video_01_script.txt"
if script_path.exists():
    text = script_path.read_text(encoding="utf-8")
    res = run_compliance_check(
        topic="The $1.8 Trillion AI Test: Crash or Boom in 2027?",
        script_text=text,
        scenes=[],
        exclude_name="test_video_01",
    )
    print("COMPLIANCE:", res)
