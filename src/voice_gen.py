from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from typing import Any, Callable

import edge_tts

from .config import find_binary

LogFn = Callable[[str], None]


async def _run_edge_tts(
    text: str,
    voice: str,
    rate: str,
    audio_path: Path,
    vtt_path: Path,
) -> list[dict[str, Any]]:
    """Synthesize speech with Edge-TTS and capture exact timing boundaries."""
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    submaker = edge_tts.SubMaker()
    cues: list[dict[str, Any]] = []

    with open(audio_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] in ("WordBoundary", "SentenceBoundary"):
                submaker.feed(chunk)
                start_s = chunk["offset"] / 10_000_000.0
                dur_s = chunk["duration"] / 10_000_000.0
                cues.append(
                    {
                        "type": chunk["type"],
                        "start": start_s,
                        "end": start_s + dur_s,
                        "text": chunk.get("text", ""),
                    }
                )

    vtt_path.write_text(submaker.get_srt(), encoding="utf-8")
    return cues


def get_audio_duration(path: Path) -> float:
    ffprobe = find_binary("ffprobe")
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def _concat_audio_files(parts: list[Path], out_wav: Path) -> None:
    ffmpeg = find_binary("ffmpeg")
    list_file = out_wav.parent / "_audio_concat.txt"
    lines = [f"file '{p.resolve().as_posix()}'" for p in parts]
    list_file.write_text("\n".join(lines), encoding="utf-8")
    cmd = [
        ffmpeg,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
        "-ar",
        "24000",
        "-ac",
        "1",
        "-c:a",
        "pcm_s16le",
        str(out_wav),
    ]
    subprocess.run(cmd, capture_output=True, text=True, check=True)
    list_file.unlink(missing_ok=True)


def synthesize_scenes(
    scenes: list[dict[str, Any]],
    project_dir: Path,
    cfg: dict[str, Any],
    log: LogFn | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> tuple[Path, list[dict[str, Any]]]:
    """
    Generate narration per scene so every scene cut matches the audio EXACTLY.
    Returns (narration_wav_path, timed_scenes_list).
    """
    def _log(msg: str) -> None:
        if log:
            log(msg)

    voice = cfg.get("voice_name", "en-US-AndrewNeural")
    rate = cfg.get("voice_rate", "+0%")
    engine = cfg.get("voice_engine", "edge-tts")

    audio_dir = project_dir / "_audio_parts"
    audio_dir.mkdir(parents=True, exist_ok=True)

    if engine == "kokoro":
        _log("Kokoro offline model hook active — falling back to Edge-TTS unless local model is configured.")

    part_paths: list[Path] = []
    timed_scenes: list[dict[str, Any]] = []
    cursor = 0.0

    for scene in scenes:
        if cancel_check and cancel_check():
            raise RuntimeError("Cancelled by user.")
        sid = int(scene["id"])
        text = scene["narration"].strip()
        mp3_path = audio_dir / f"scene_{sid:03d}.mp3"
        srt_path = audio_dir / f"scene_{sid:03d}.srt"

        _log(f"Voice scene {sid}/{len(scenes)} ({voice})...")
        cues = asyncio.run(_run_edge_tts(text, voice, rate, mp3_path, srt_path))
        dur = get_audio_duration(mp3_path)

        enriched = dict(scene)
        enriched["start"] = round(cursor, 3)
        enriched["end"] = round(cursor + dur, 3)
        enriched["duration"] = round(dur, 3)
        enriched["audio_part"] = str(mp3_path)
        enriched["cues"] = cues
        timed_scenes.append(enriched)
        part_paths.append(mp3_path)
        cursor += dur

    out_wav = project_dir / "narration.wav"
    _log(f"Merging {len(part_paths)} voice parts -> narration.wav ({cursor:.1f}s)...")
    _concat_audio_files(part_paths, out_wav)
    return out_wav, timed_scenes
