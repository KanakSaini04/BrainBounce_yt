from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def _fmt_srt_time(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hrs = ms_total // 3_600_000
    rem = ms_total % 3_600_000
    mins = rem // 60_000
    rem %= 60_000
    secs = rem // 1000
    ms = rem % 1000
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


def _wrap_caption(text: str, max_chars: int = 44) -> str:
    words = text.split()
    lines: list[str] = []
    cur = ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return "\n".join(lines[:2])


def _split_caption_phrases(text: str, max_words: int = 9) -> list[str]:
    clean = re.sub(r"\s+", " ", text).strip()
    if not clean:
        return []
    words = clean.split()
    phrases: list[str] = []
    for i in range(0, len(words), max_words):
        phrases.append(" ".join(words[i : i + max_words]))
    return phrases


def build_captions_srt(timed_scenes: list[dict[str, Any]], out_srt: Path) -> Path:
    """
    Build clean YouTube-style captions.srt aligned to each scene's exact duration.
    Uses Edge-TTS word/sentence boundaries when available, falling back to proportional chunks.
    """
    entries: list[str] = []
    idx = 1

    for scene in timed_scenes:
        s_start = float(scene["start"])
        s_dur = max(0.2, float(scene["duration"]))
        cues = scene.get("cues") or []
        word_cues = [c for c in cues if c.get("type") == "WordBoundary" and c.get("text")]

        if word_cues:
            # Group words into crisp 6-8 word caption lines
            group: list[dict[str, Any]] = []
            for wc in word_cues:
                group.append(wc)
                txt = " ".join(x["text"] for x in group)
                if len(group) >= 7 or len(txt) >= 44 or wc["text"].endswith((".", "?", "!")):
                    t0 = s_start + float(group[0]["start"])
                    t1 = s_start + float(group[-1]["end"])
                    if t1 <= t0:
                        t1 = t0 + 0.4
                    entries.append(f"{idx}\n{_fmt_srt_time(t0)} --> {_fmt_srt_time(t1)}\n{_wrap_caption(txt)}\n")
                    idx += 1
                    group = []
            if group:
                txt = " ".join(x["text"] for x in group)
                t0 = s_start + float(group[0]["start"])
                t1 = s_start + max(float(group[-1]["end"]), float(group[0]["start"]) + 0.4)
                entries.append(f"{idx}\n{_fmt_srt_time(t0)} --> {_fmt_srt_time(t1)}\n{_wrap_caption(txt)}\n")
                idx += 1
        else:
            phrases = _split_caption_phrases(scene["narration"], max_words=9)
            if not phrases:
                continue
            total_chars = sum(max(1, len(p)) for p in phrases)
            cursor = s_start
            for p in phrases:
                share = (max(1, len(p)) / total_chars) * s_dur
                t0 = cursor
                t1 = min(s_start + s_dur, cursor + share)
                entries.append(f"{idx}\n{_fmt_srt_time(t0)} --> {_fmt_srt_time(t1)}\n{_wrap_caption(p)}\n")
                idx += 1
                cursor = t1

    out_srt.write_text("\n".join(entries), encoding="utf-8")
    return out_srt
