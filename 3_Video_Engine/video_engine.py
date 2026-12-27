from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable

from app.core.config import MUSIC_DIR, find_binary

LogFn = Callable[[str], None]


def _parse_res(resolution: str) -> tuple[int, int]:
    try:
        w, h = resolution.lower().split("x")
        return int(w), int(h)
    except Exception:
        return 1280, 720


def _pick_bgm() -> Path | None:
    if not MUSIC_DIR.exists():
        return None
    for ext in ("*.mp3", "*.wav", "*.m4a"):
        files = sorted(MUSIC_DIR.glob(ext))
        if files:
            return files[0]
    return None


def _render_scene_clip(
    image_path: Path,
    duration: float,
    out_mp4: Path,
    size: tuple[int, int],
    fps: int,
    zoom_in: bool,
) -> None:
    ffmpeg = find_binary("ffmpeg")
    w, h = size
    sw, sh = min(w * 2, 2560), min(h * 2, 1440)
    frames = max(2, int(round(duration * fps)))
    z_expr = f"min(1.0+0.05*on/{frames},1.05)" if zoom_in else f"max(1.05-0.05*on/{frames},1.0)"
    vf = (
        f"scale={sw}:{sh}:force_original_aspect_ratio=increase,"
        f"crop={sw}:{sh},"
        f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps},"
        f"format=yuv420p"
    )
    cmd = [
        ffmpeg, "-y", "-i", str(image_path),
        "-vf", vf, "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "21",
        "-an", str(out_mp4),
    ]
    subprocess.run(cmd, capture_output=True, text=True, check=True)


def render_final_video(
    scenes: list[dict[str, Any]],
    narration_wav: Path,
    captions_srt: Path,
    output_dir: Path,
    cfg: dict[str, Any],
    log: LogFn | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> Path:
    def _log(msg: str) -> None:
        if log:
            log(msg)

    ffmpeg = find_binary("ffmpeg")
    size = _parse_res(cfg.get("resolution", "1280x720"))
    fps = int(cfg.get("fps", 30))
    caption_enabled = bool(cfg.get("caption_enabled", True))
    font_size = min(int(cfg.get("caption_font_size", 19)), 20)
    bgm_vol = float(cfg.get("bgm_volume", 0.08))

    clips_dir = output_dir / "_video_parts"
    clips_dir.mkdir(parents=True, exist_ok=True)

    clip_paths: list[Path] = []
    for i, sc in enumerate(scenes):
        if cancel_check and cancel_check():
            raise RuntimeError("Cancelled by user.")
        clip_p = clips_dir / f"clip_{int(sc['id']):03d}.mp4"
        dur = max(0.5, float(sc["duration"]))
        _log(f"Video Engine clip {i + 1}/{len(scenes)} ({dur:.1f}s)...")
        _render_scene_clip(Path(sc["image_path"]), dur, clip_p, size, fps, zoom_in=(i % 2 == 0))
        clip_paths.append(clip_p)

    concat_file = clips_dir / "_video_concat.txt"
    concat_file.write_text("\n".join(f"file '{p.resolve().as_posix()}'" for p in clip_paths), encoding="utf-8")
    joined_video = clips_dir / "_joined.mp4"
    _log("Video Engine joining clips...")
    subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(joined_video)],
        capture_output=True, text=True, check=True,
    )

    out_mp4 = output_dir / "final_video.mp4"
    bgm = _pick_bgm() if bgm_vol > 0 else None

    tmp_srt_dir = Path(tempfile.mkdtemp(prefix="aivideo_srt_"))
    tmp_srt = tmp_srt_dir / "captions.srt"
    shutil.copyfile(captions_srt, tmp_srt)
    srt_filter_path = tmp_srt.as_posix().replace(":", r"\:")

    try:
        vf_parts: list[str] = ["fade=t=in:st=0:d=0.4"]
        if caption_enabled and captions_srt.exists() and captions_srt.stat().st_size > 0:
            # Clean bottom-safe captions seated below the card safe zone (cards end at 72% height)
            style = (
                f"FontName=Segoe UI,FontSize={font_size},Bold=1,"
                "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
                "BackColour=&H99090D18,BorderStyle=3,Outline=3,Shadow=0,MarginV=24,MarginL=80,MarginR=80,Alignment=2"
            )
            vf_parts.append(f"subtitles='{srt_filter_path}':force_style='{style}'")
        vf_str = ",".join(vf_parts)

        cmd = [ffmpeg, "-y", "-i", str(joined_video), "-i", str(narration_wav)]
        if bgm:
            _log(f"Mixing Library music: {bgm.name} (vol {bgm_vol})")
            cmd += [
                "-stream_loop", "-1", "-i", str(bgm),
                "-filter_complex",
                f"[0:v]{vf_str}[vout];[1:a]volume=1.0[va];[2:a]volume={bgm_vol}[vb];[va][vb]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map", "[vout]", "-map", "[aout]",
            ]
        else:
            cmd += ["-vf", vf_str, "-map", "0:v", "-map", "1:a"]

        cmd += [
            "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out_mp4),
        ]
        _log("Encoding final_video.mp4...")
        subprocess.run(cmd, capture_output=True, text=True, check=True)
    finally:
        shutil.rmtree(tmp_srt_dir, ignore_errors=True)

    return out_mp4
