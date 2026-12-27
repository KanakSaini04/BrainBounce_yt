from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Any, Callable

from .config import load_config, make_project_dir
from .packaging import write_packaging
from .render import render_final_video
from .script_gen import generate_script_data
from .timing_gen import build_captions_srt
from .visual_gen import generate_visuals
from .voice_gen import synthesize_scenes

LogFn = Callable[[str], None]
ProgressFn = Callable[[float, str], None]


def run_pipeline(
    topic: str,
    cfg: dict[str, Any] | None = None,
    custom_script: str = "",
    target_minutes: int | None = None,
    keep_temp: bool = False,
    log: LogFn | None = None,
    progress: ProgressFn | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> Path:
    """Run the full 6-step pipeline and return the created project directory."""
    active_cfg = cfg if cfg is not None else load_config()

    def _log(msg: str) -> None:
        if log:
            log(msg)

    def _prog(val: float, stage: str) -> None:
        if progress:
            progress(val, stage)

    project_dir = make_project_dir(topic)
    _log(f"Project folder: {project_dir}")

    # 1. Script
    _prog(0.08, "1/6 Script")
    script_data = generate_script_data(
        topic=topic,
        cfg=active_cfg,
        custom_script=custom_script,
        target_minutes=target_minutes,
        log=_log,
    )
    script_path = project_dir / "script.json"
    script_path.write_text(json.dumps(script_data, indent=2), encoding="utf-8")
    scenes = script_data["scenes"]
    _log(f"Script ready: {len(scenes)} scenes (source: {script_data.get('source', 'unknown')}).")

    # 2. Voice
    _prog(0.24, "2/6 Voice")
    narration_wav, timed_scenes = synthesize_scenes(
        scenes=scenes,
        project_dir=project_dir,
        cfg=active_cfg,
        log=_log,
        cancel_check=cancel_check,
    )

    # 3. Timing & Captions
    _prog(0.42, "3/6 Captions")
    captions_srt = build_captions_srt(timed_scenes, project_dir / "captions.srt")
    _log(f"Captions saved: {captions_srt.name}")

    # 4. Visuals
    _prog(0.58, "4/6 Visuals")
    scenes_with_visuals = generate_visuals(
        timed_scenes=timed_scenes,
        project_dir=project_dir,
        cfg=active_cfg,
        log=_log,
        cancel_check=cancel_check,
    )

    # Update script.json with exact timings & image paths
    script_data["scenes"] = [
        {k: v for k, v in sc.items() if k != "cues"} for sc in scenes_with_visuals
    ]
    script_path.write_text(json.dumps(script_data, indent=2), encoding="utf-8")

    # 5. Render
    _prog(0.76, "5/6 Render")
    final_mp4 = render_final_video(
        scenes=scenes_with_visuals,
        narration_wav=narration_wav,
        captions_srt=captions_srt,
        project_dir=project_dir,
        cfg=active_cfg,
        log=_log,
        cancel_check=cancel_check,
    )

    # 6. Packaging
    _prog(0.95, "6/6 Packaging")
    write_packaging(script_data, scenes_with_visuals, project_dir)

    if not keep_temp:
        for tmp_name in ("_audio_parts", "_video_parts"):
            shutil.rmtree(project_dir / tmp_name, ignore_errors=True)

    _prog(1.0, "Done")
    _log(f"Finished: {final_mp4}")
    return project_dir
