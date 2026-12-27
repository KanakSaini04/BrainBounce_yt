from __future__ import annotations

import re
from typing import Any

from .config import FINAL_OUTPUT_DIR, WAREHOUSE_DIR, slugify

RISKY_PHRASES = [
    "guaranteed profit",
    "guaranteed return",
    "risk-free",
    "100% guaranteed",
    "get rich quick",
    "double your money",
    "financial advice",
]

SAFE_DISCLAIMER_MARKERS = [
    "not financial advice",
    "educational purposes only",
    "informational purposes only",
]


def _existing_slug_matches(slug: str, exclude_name: str = "") -> list[str]:
    matches: list[str] = []
    if FINAL_OUTPUT_DIR.exists():
        matches += [
            d.name for d in FINAL_OUTPUT_DIR.iterdir()
            if d.is_dir() and d.name != exclude_name and d.name.endswith(f"_{slug}")
        ]
    if WAREHOUSE_DIR.exists():
        for cat in WAREHOUSE_DIR.iterdir():
            if cat.is_dir():
                matches += [
                    f"{cat.name}/{d.name}"
                    for d in cat.iterdir()
                    if d.is_dir() and d.name.endswith(f"_{slug}")
                ]
    return matches


def run_compliance_check(
    topic: str,
    script_data: dict[str, Any],
    target_minutes: int = 10,
    exclude_name: str = "",
) -> dict[str, Any]:
    scenes = script_data.get("scenes") or []
    full_text = " ".join(str(s.get("narration", "")) for s in scenes).strip()
    lower = full_text.lower()
    words = len(re.findall(r"\S+", full_text))
    est_minutes = round(words / 145.0, 1)

    warnings: list[str] = []

    if target_minutes >= 8 and words < 1050:
        warnings.append(
            f"Script has {words} words (~{est_minutes} min). Target 1,200–1,500 words for 8–10 min mid-roll eligibility."
        )

    has_safe = any(m in lower for m in SAFE_DISCLAIMER_MARKERS)
    if not has_safe:
        warnings.append(
            "Closing narration lacks 'not financial advice / educational purposes only' disclaimer."
        )

    for phrase in RISKY_PHRASES:
        if phrase == "financial advice" and has_safe:
            continue
        if phrase in lower:
            warnings.append(f"Flagged phrase found: '{phrase}'. Review for YouTube finance compliance.")

    matches = _existing_slug_matches(slugify(topic), exclude_name=exclude_name)
    if matches:
        warnings.append(f"Existing video(s) share this topic slug: {', '.join(matches[:2])}.")

    return {
        "passed": len(warnings) == 0,
        "word_count": words,
        "est_minutes": est_minutes,
        "warnings": warnings,
    }
