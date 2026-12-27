from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Callable

from .config import MUSIC_DIR, find_binary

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
    # Supersample slightly for smoother Ken Burns zoom
    sw, sh = min(w * 2, 2560), min(h * 2, 1440)
    frames = max(2, int(round(duration * fps)))
    if zoom_in:
        z_expr = f"min(1.0+0.08*on/{frames},1.08)"
    else:
        z_expr = f"max(1.08-0.08*on/{frames},1.0)"

    vf = (
        f"scale={sw}:{sh}:force_original_aspect_ratio=increase,"
        f"crop={sw}:{sh},"
        f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={w}x{h}:fps={fps},"
        f"format=yuv420p"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(image_path),
        "-vf",
        vf,
        "-t",
        f"{duration:.3f}",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "21",
        "-an",
        str(out_mp4),
    ]
    subprocess.run(cmd, capture_output=True, text=True, check=True)


def render_final_video(
    scenes: list[dict[str, Any]],
    narration_wav: Path,
    captions_srt: Path,
    project_dir: Path,
    cfg: dict[str, Any],
    log: LogFn | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> Path:
    """Assemble scene clips + audio + burned-in captions + optional BGM into final_video.mp4."""
    def _log(msg: str) -> None:
        if log:
            log(msg)

    ffmpeg = find_binary("ffmpeg")
    size = _parse_res(cfg.get("resolution", "1280x720"))
    fps = int(cfg.get("fps", 30))
    caption_enabled = bool(cfg.get("caption_enabled", True))
    font_size = int(cfg.get("caption_font_size", 22))
    bgm_vol = float(cfg.get("bgm_volume", 0.08))

    clips_dir = project_dir / "_video_parts"
    clips_dir.mkdir(parents=True, exist_ok=True)

    clip_paths: list[Path] = []
    for i, sc in enumerate(scenes):
        if cancel_check and cancel_check():
            raise RuntimeError("Cancelled by user.")
        img_p = Path(sc["image_path"])
        dur = max(0.5, float(sc["duration"]))
        clip_p = clips_dir / f"clip_{int(sc['id']):03d}.mp4"
        _log(f"Render clip {i + 1}/{len(scenes)} ({dur:.1f}s)...")
        _render_scene_clip(img_p, dur, clip_p, size, fps, zoom_in=(i % 2 == 0))
        clip_paths.append(clip_p)

    # Concat scene clips (rock-solid for long 10-min videos with 30+ scenes)
    concat_file = clips_dir / "_video_concat.txt"
    concat_file.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in clip_paths),
        encoding="utf-8",
    )
    joined_video = clips_dir / "_joined.mp4"
    _log("Joining scenes...")
    subprocess.run(
        [ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_file), "-c", "copy", str(joined_video)],
        capture_output=True,
        text=True,
        check=True,
    )

    out_mp4 = project_dir / "final_video.mp4"
    bgm = _pick_bgm() if bgm_vol > 0 else None

    # Copy SRT to a safe temp path without '=' or colons that break ffmpeg subtitles filter
    tmp_srt_dir = Path(tempfile.mkdtemp(prefix="aivideo_srt_"))
    tmp_srt = tmp_srt_dir / "captions.srt"
    shutil.copyfile(captions_srt, tmp_srt)
    srt_filter_path = tmp_srt.as_posix().replace(":", r"\:")

    try:
        vf_parts: list[str] = ["fade=t=in:st=0:d=0.35"]
        if caption_enabled and captions_srt.exists() and captions_srt.stat().st_size > 0:
            style = (
                f"FontName=Segoe UI,FontSize={font_size},Bold=1,"
                "PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
                "BackColour=&H88000000,BorderStyle=3,Outline=2,Shadow=0,MarginV=28,Alignment=2"
            )
            vf_parts.append(f"subtitles='{srt_filter_path}':force_style='{style}'")

        vf_str = ",".join(vf_parts)

        cmd = [ffmpeg, "-y", "-i", str(joined_video), "-i", str(narration_wav)]
        if bgm:
            _log(f"Mixing background music: {bgm.name} (vol {bgm_vol})")
            cmd += [
                "-stream_loop",
                "-1",
                "-i",
                str(bgm),
                "-filter_complex",
                f"[0:v]{vf_str}[vout];[1:a]volume=1.0[va];[2:a]volume={bgm_vol}[vb];[va][vb]amix=inputs=2:duration=first:dropout_transition=2[aout]",
                "-map",
                "[vout]",
                "-map",
                "[aout]",
            ]
        else:
            cmd += [
                "-vf",
                vf_str,
                "-map",
                "0:v",
                "-map",
                "1:a",
            ]

        cmd += [
            "-c:v",
            "libx264",
            "-preset",
            "medium",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]

        _log("Encoding final_video.mp4 with captions & audio...")
        subprocess.run(cmd, capture_output=True, text=True, check=True)
    finally:
        shutil.rmtree(tmp_srt_dir, ignore_errors=True)

    return out_mp4
