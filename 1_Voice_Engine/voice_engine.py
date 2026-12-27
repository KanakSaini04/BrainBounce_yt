from __future__ import annotations

import asyncio
import subprocess
from pathlib import Path
from typing import Any, Callable

import edge_tts

from app.core.config import VOICE_ENGINE_DIR, find_binary

LogFn = Callable[[str], None]

KOKORO_MODELS_DIR = VOICE_ENGINE_DIR / "models"
KOKORO_MODEL_CANDIDATES = (
    KOKORO_MODELS_DIR / "kokoro-v1.0.onnx",
    KOKORO_MODELS_DIR / "kokoro-v1.0.fp16.onnx",
    KOKORO_MODELS_DIR / "kokoro-v1.0.int8.onnx",
)
KOKORO_VOICES_PATH = KOKORO_MODELS_DIR / "voices-v1.0.bin"

_kokoro_instance = None


def find_kokoro_model() -> tuple[Path | None, Path | None]:
    model = next((p for p in KOKORO_MODEL_CANDIDATES if p.exists()), None)
    voices = KOKORO_VOICES_PATH if KOKORO_VOICES_PATH.exists() else None
    return model, voices


def _get_kokoro():
    global _kokoro_instance
    if _kokoro_instance is not None:
        return _kokoro_instance
    model, voices = find_kokoro_model()
    if not model or not voices:
        raise FileNotFoundError(f"Kokoro model/voices not found in {KOKORO_MODELS_DIR}")
    from kokoro_onnx import Kokoro
    _kokoro_instance = Kokoro(str(model), str(voices))
    return _kokoro_instance


def _run_kokoro_tts(text: str, voice: str, audio_path: Path, speed: float = 1.0) -> list[dict[str, Any]]:
    import soundfile as sf
    kokoro = _get_kokoro()
    kokoro_voice = voice if voice.startswith(("af_", "am_", "bf_", "bm_")) else "am_michael"
    lang = "en-gb" if kokoro_voice.startswith("b") else "en-us"
    samples, sample_rate = kokoro.create(text, voice=kokoro_voice, speed=speed, lang=lang)
    sf.write(str(audio_path), samples, sample_rate)
    return []


async def _run_edge_tts(
    text: str,
    voice: str,
    rate: str,
    audio_path: Path,
    vtt_path: Path,
) -> list[dict[str, Any]]:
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
        ffprobe, "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return float(res.stdout.strip())


def _concat_audio_files(parts: list[Path], out_wav: Path) -> None:
    ffmpeg = find_binary("ffmpeg")
    list_file = out_wav.parent / "_audio_concat.txt"
    list_file.write_text(
        "\n".join(f"file '{p.resolve().as_posix()}'" for p in parts),
        encoding="utf-8",
    )
    cmd = [
        ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(list_file),
        "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(out_wav),
    ]
    subprocess.run(cmd, capture_output=True, text=True, check=True)
    list_file.unlink(missing_ok=True)


def synthesize_scenes(
    scenes: list[dict[str, Any]],
    output_dir: Path,
    cfg: dict[str, Any],
    log: LogFn | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> tuple[Path, list[dict[str, Any]]]:
    def _log(msg: str) -> None:
        if log:
            log(msg)

    engine = str(cfg.get("voice_engine", "edge-tts")).lower()
    voice = cfg.get("voice_name", "en-US-AndrewNeural")
    rate = cfg.get("voice_rate", "+0%")
    audio_dir = output_dir / "_audio_parts"
    audio_dir.mkdir(parents=True, exist_ok=True)

    use_kokoro = engine == "kokoro"
    if use_kokoro:
        m, v = find_kokoro_model()
        if not m or not v:
            _log("Kokoro model missing — falling back to Edge-TTS.")
            use_kokoro = False

    part_paths: list[Path] = []
    timed_scenes: list[dict[str, Any]] = []
    cursor = 0.0

    for scene in scenes:
        if cancel_check and cancel_check():
            raise RuntimeError("Cancelled by user.")
        sid = int(scene["id"])
        text = scene["narration"].strip()

        if use_kokoro:
            part_path = audio_dir / f"scene_{sid:03d}.wav"
            _log(f"Voice Engine [Kokoro offline] {sid}/{len(scenes)}...")
            cues = _run_kokoro_tts(text, voice, part_path)
        else:
            part_path = audio_dir / f"scene_{sid:03d}.mp3"
            srt_path = audio_dir / f"scene_{sid:03d}.srt"
            _log(f"Voice Engine [Edge-TTS] {sid}/{len(scenes)} ({voice})...")
            try:
                cues = asyncio.run(_run_edge_tts(text, voice, rate, part_path, srt_path))
            except Exception as exc:
                m, v = find_kokoro_model()
                if m and v:
                    _log(f"Edge-TTS failed ({exc.__class__.__name__}) — locking Kokoro offline for remaining scenes.")
                    use_kokoro = True
                    part_path = audio_dir / f"scene_{sid:03d}.wav"
                    cues = _run_kokoro_tts(text, voice, part_path)
                else:
                    raise

        dur = get_audio_duration(part_path)
        enriched = dict(scene)
        enriched["start"] = round(cursor, 3)
        enriched["end"] = round(cursor + dur, 3)
        enriched["duration"] = round(dur, 3)
        enriched["audio_part"] = str(part_path)
        enriched["cues"] = cues
        timed_scenes.append(enriched)
        part_paths.append(part_path)
        cursor += dur

    out_wav = output_dir / "narration.wav"
    _log(f"Merging {len(part_paths)} parts -> narration.wav ({cursor:.1f}s)...")
    _concat_audio_files(part_paths, out_wav)
    return out_wav, timed_scenes
