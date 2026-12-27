from __future__ import annotations

import json
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from .compliance import run_compliance_check
from .config import MAX_FINAL_VIDEOS, load_config, make_output_dir
from .logger import PipelineLogger, record_run
from .packaging import write_packaging
from .script_gen import generate_script_data
from .storage import enforce_fifo_to_warehouse

# Engine imports (numbered folders added to sys.path inside core.config)
from image_engine import generate_visuals
from timing_engine import build_captions_srt
from video_engine import render_final_video
from voice_engine import get_audio_duration, synthesize_scenes

LogFn = Callable[[str], None]
ProgressFn = Callable[[float, str], None]


def run_pipeline(
    topic: str,
    cfg: dict[str, Any] | None = None,
    custom_script: str = "",
    target_minutes: int | None = None,
    category: str | None = None,
    keep_temp: bool = False,
    log: LogFn | None = None,
    progress: ProgressFn | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> Path:
    """Run the 7-step pipeline into finaloutput/, then enforce 3-video FIFO -> warehouse/<category>/."""
    active_cfg = cfg if cfg is not None else load_config()
    logger = PipelineLogger(run_name="run", ui_callback=log)
    t_start = time.time()
    minutes = target_minutes if target_minutes is not None else int(active_cfg.get("target_minutes", 10))
    max_final = int(active_cfg.get("max_final_videos", MAX_FINAL_VIDEOS))

    def _prog(val: float, stage: str) -> None:
        if progress:
            progress(val, stage)

    output_dir = make_output_dir(topic)
    logger.info(f"Output folder: {output_dir}")

    status = "FAILED"
    duration_sec = 0.0
    warnings: list[str] = []
    resolved_cat = category or str(active_cfg.get("default_category", "AI"))

    try:
        # 1. Script
        _prog(0.08, "1/7 Script")
        script_data = generate_script_data(
            topic=topic,
            cfg=active_cfg,
            custom_script=custom_script,
            target_minutes=minutes,
            category=category,
            log=logger,
        )
        resolved_cat = script_data.get("category", resolved_cat)
        script_path = output_dir / "script.json"
        script_path.write_text(json.dumps(script_data, indent=2), encoding="utf-8")
        scenes = script_data["scenes"]
        logger.info(f"Script ready: {len(scenes)} scenes | Category: {resolved_cat} | Source: {script_data.get('source')}")

        # 2. Compliance
        _prog(0.16, "2/7 Compliance Check")
        comp = run_compliance_check(topic, script_data, target_minutes=minutes, exclude_name=output_dir.name)
        warnings = comp["warnings"]
        logger.info(
            f"Compliance: {comp['word_count']} words (~{comp['est_minutes']} min) | "
            f"{'PASS' if comp['passed'] else f'{len(warnings)} warning(s)'}"
        )
        for w in warnings:
            logger.info(f"  [WARN] {w}")
        (output_dir / "compliance_report.json").write_text(json.dumps(comp, indent=2), encoding="utf-8")

        # 3. Voice Engine
        _prog(0.28, "3/7 Voice Engine")
        narration_wav, timed_scenes = synthesize_scenes(
            scenes=scenes,
            output_dir=output_dir,
            cfg=active_cfg,
            log=logger,
            cancel_check=cancel_check,
        )
        duration_sec = get_audio_duration(narration_wav)

        # 4. Captions
        _prog(0.44, "4/7 Captions")
        captions_srt = build_captions_srt(timed_scenes, output_dir / "captions.srt")
        logger.info(f"Captions saved: {captions_srt.name}")

        # 5. Image Engine
        _prog(0.60, "5/7 Image Engine")
        scenes_with_visuals = generate_visuals(
            timed_scenes=timed_scenes,
            output_dir=output_dir,
            cfg=active_cfg,
            log=logger,
            cancel_check=cancel_check,
        )
        script_data["scenes"] = [{k: v for k, v in sc.items() if k != "cues"} for sc in scenes_with_visuals]
        script_path.write_text(json.dumps(script_data, indent=2), encoding="utf-8")

        # 6. Video Engine
        _prog(0.78, "6/7 Video Engine")
        final_mp4 = render_final_video(
            scenes=scenes_with_visuals,
            narration_wav=narration_wav,
            captions_srt=captions_srt,
            output_dir=output_dir,
            cfg=active_cfg,
            log=logger,
            cancel_check=cancel_check,
        )

        # 7. Packaging + FIFO Warehouse rotation
        _prog(0.95, "7/7 Packaging & FIFO")
        write_packaging(script_data, scenes_with_visuals, output_dir)

        if not keep_temp:
            for tmp_name in ("_audio_parts", "_video_parts"):
                shutil.rmtree(output_dir / tmp_name, ignore_errors=True)

        moved = enforce_fifo_to_warehouse(
            max_videos=max_final,
            default_category=resolved_cat,
            log=logger,
        )
        if moved:
            logger.info(f"Archived {len(moved)} older video(s) to warehouse/.")

        status = "SUCCESS"
        _prog(1.0, "Done")
        logger.info(f"Finished: {final_mp4}")
        return output_dir
    finally:
        elapsed = round(time.time() - t_start, 1)
        record_run(
            {
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "topic": topic,
                "category": resolved_cat,
                "status": status,
                "duration_sec": round(duration_sec, 1),
                "render_time_sec": elapsed,
                "voice": active_cfg.get("voice_name", ""),
                "resolution": active_cfg.get("resolution", ""),
                "warnings": len(warnings),
                "output_dir": str(output_dir),
                "log_file": str(logger.log_path),
            }
        )
