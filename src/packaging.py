from __future__ import annotations

from pathlib import Path
from typing import Any


def _fmt_chapter(seconds: float) -> str:
    secs = max(0, int(seconds))
    m, s = divmod(secs, 60)
    h, m = divmod(m, 60)
    if h:
        return f"{h:d}:{m:02d}:{s:02d}"
    return f"{m:02d}:{s:02d}"


def write_packaging(
    script_data: dict[str, Any],
    timed_scenes: list[dict[str, Any]],
    project_dir: Path,
) -> tuple[Path, Path]:
    """Write YouTube metadata.txt (titles, description, chapters, tags) and thumbnail_prompt.txt."""
    title = script_data.get("title", script_data.get("topic", "Untitled"))
    alt_titles = script_data.get("alt_titles") or []
    description = script_data.get("description", "")
    tags = script_data.get("tags") or []
    thumb_prompt = script_data.get("thumbnail_prompt", "")

    chapters: list[str] = ["00:00 Intro"]
    step = max(1, len(timed_scenes) // 5)
    for sc in timed_scenes[step::step]:
        label = str(sc.get("headline") or f"Part {sc['id']}").replace("...", "").strip()
        chapters.append(f"{_fmt_chapter(float(sc['start']))} {label}")

    lines = [
        "=== TITLE OPTIONS ===",
        f"1. {title}",
    ]
    for idx, t in enumerate(alt_titles, start=2):
        lines.append(f"{idx}. {t}")

    lines += [
        "",
        "=== DESCRIPTION ===",
        description,
        "",
        "Chapters:",
        *chapters,
        "",
        "Note: Educational and informational content only. Not financial advice.",
        "",
        "=== TAGS ===",
        ", ".join(tags),
        "",
        "=== THUMBNAIL PROMPT ===",
        thumb_prompt,
        "",
    ]

    meta_path = project_dir / "metadata.txt"
    meta_path.write_text("\n".join(lines), encoding="utf-8")

    thumb_path = project_dir / "thumbnail_prompt.txt"
    thumb_path.write_text(thumb_prompt + "\n", encoding="utf-8")
    return meta_path, thumb_path
