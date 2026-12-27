from __future__ import annotations

import json
import re
from typing import Any, Callable

import requests

from .storage import detect_category

LogFn = Callable[[str], None]


def _word_count(text: str) -> int:
    return len(re.findall(r"\S+", text))


def _extract_headline(text: str, topic: str, idx: int) -> str:
    clean = re.sub(r"[^a-zA-Z0-9\s$£%.,'-]", "", text).strip()
    words = clean.split()
    if len(words) <= 7:
        return clean.rstrip(".,")
    return " ".join(words[:7]).rstrip(".,") + "..."


def _split_into_scenes(
    topic: str,
    full_script: str,
    style_prefix: str,
    niche: str,
    max_words_per_scene: int = 38,
) -> list[dict[str, Any]]:
    sentences = re.split(r"(?<=[.!?])\s+", full_script.strip())
    sentences = [s.strip() for s in sentences if s.strip()]
    if not sentences:
        raise ValueError("Script is empty.")

    chunks: list[str] = []
    cur: list[str] = []
    cur_words = 0
    for sent in sentences:
        w = _word_count(sent)
        if cur and cur_words + w > max_words_per_scene:
            chunks.append(" ".join(cur))
            cur = [sent]
            cur_words = w
        else:
            cur.append(sent)
            cur_words += w
    if cur:
        chunks.append(" ".join(cur))

    scenes: list[dict[str, Any]] = []
    total = len(chunks)
    for i, text in enumerate(chunks, start=1):
        has_numbers = bool(re.search(r"(\$|£|%|\d+\s*(billion|million|trillion|x|percent))", text, re.I))
        if i == 1:
            vtype = "image"
        elif has_numbers and (i % 2 == 0):
            vtype = "stat_card"
        elif i % 3 == 0:
            vtype = "chart"
        else:
            vtype = "image"

        headline = _extract_headline(text, topic, i)
        prompt = f"{style_prefix}. Scene about {topic}: {headline}. Context: {niche}."
        scene: dict[str, Any] = {
            "id": i,
            "narration": text,
            "visual_type": vtype,
            "headline": headline,
            "visual_prompt": prompt,
        }
        if vtype == "stat_card":
            m = re.search(
                r"((?:\$|£)\s?\d+(?:\.\d+)?\s*(?:B|M|T|billion|million|trillion)?|\d+(?:\.\d+)?%|\d+(?:\.\d+)?x)",
                text,
                re.I,
            )
            scene["metric"] = m.group(1).strip() if m else f"0{i}/{total:02d}"
            scene["subtext"] = headline
        elif vtype == "chart":
            scene["chart_title"] = headline[:48]
            scene["chart_labels"] = ["2023", "2024", "2025", "2026"]
            scene["chart_values"] = [28 + (i * 3) % 15, 46 + (i * 4) % 18, 69 + (i * 5) % 15, 92]
        scenes.append(scene)
    return scenes


def _generate_with_gemini(
    topic: str, niche: str, target_minutes: int, api_key: str, model: str, style_prefix: str
) -> dict[str, Any]:
    target_words = max(120, int(target_minutes * 145))
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = f"""You are a senior YouTube scriptwriter for a top US/UK {niche} channel.
Write an engaging, original, monetizable narration script about: "{topic}".
Target length: ~{target_words} words (~{target_minutes} minutes).
Include a closing note stating this is educational only, not financial advice.
Return STRICT JSON ONLY with keys: title, alt_titles, description, tags, thumbnail_prompt, scenes (id, narration, visual_type, headline, visual_prompt)."""
    resp = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=90)
    resp.raise_for_status()
    raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
    parsed = json.loads(raw)
    if not parsed.get("scenes"):
        raise ValueError("Gemini response missing scenes.")
    return parsed


def _generate_with_ollama(topic: str, niche: str, target_minutes: int, base_url: str, model: str) -> str:
    target_words = max(120, int(target_minutes * 145))
    prompt = (
        f"Write an engaging, original YouTube narration script for a US/UK {niche} channel "
        f'about "{topic}". Target roughly {target_words} words. Plain spoken narration only. '
        "End with: This video is for educational purposes only, not financial advice."
    )
    resp = requests.post(
        f"{base_url.rstrip('/')}/api/generate",
        json={"model": model, "prompt": prompt, "stream": False},
        timeout=180,
    )
    resp.raise_for_status()
    text = resp.json().get("response", "").strip()
    if not text:
        raise ValueError("Empty response from Ollama.")
    return text


def _builtin_script(topic: str, niche: str, target_minutes: int) -> str:
    base = [
        f"Right now, {topic} is one of the biggest stories in {niche}, and most viewers are missing what is happening underneath the headlines.",
        "Across the United States and the United Kingdom, billions of dollars are rotating into infrastructure, software, and energy systems built for this shift.",
        "Three numbers explain almost everything: customer adoption, gross margins, and the cost of capital. Over the past 12 months, early leaders have grown revenue over 35% while trimming costs.",
        "For everyday viewers, the takeaway is simple: focus on cash flow, real demand, and long-term durability. This video is for educational purposes only, not financial advice.",
    ]
    while target_minutes > 2 and _word_count(" ".join(base)) < min(target_minutes * 110, 1200):
        base.insert(
            -1,
            f"Looking deeper into {topic}, the gap between institutional expectations and retail sentiment continues to widen as markets separate real profits from short-term hype.",
        )
    return " ".join(base)


def generate_script_data(
    topic: str,
    cfg: dict[str, Any],
    custom_script: str = "",
    target_minutes: int | None = None,
    category: str | None = None,
    log: LogFn | None = None,
) -> dict[str, Any]:
    niche = cfg.get("niche", "AI & Tech Finance")
    style_prefix = cfg.get("style_prefix", "")
    minutes = target_minutes if target_minutes is not None else int(cfg.get("target_minutes", 10))
    provider = cfg.get("script_provider", "auto")
    resolved_cat = category if category else detect_category(topic, fallback=str(cfg.get("default_category", "AI")))

    def _log(msg: str) -> None:
        if log:
            log(msg)

    if custom_script and custom_script.strip():
        _log(f"Using custom script (category: {resolved_cat}).")
        return {
            "topic": topic,
            "category": resolved_cat,
            "title": topic[:65],
            "alt_titles": [f"Why {topic} Matters Now", f"The Truth About {topic}"],
            "description": f"An in-depth breakdown of {topic} for US and UK viewers covering tech, AI, and finance.",
            "tags": ["tech", "ai", "finance", "us market", "uk market"],
            "thumbnail_prompt": f"High-contrast YouTube thumbnail about {topic}, dark navy background, cyan and gold accents",
            "source": "custom",
            "scenes": _split_into_scenes(topic, custom_script, style_prefix, niche),
        }

    gemini_key = str(cfg.get("gemini_api_key", "")).strip()
    if provider in ("auto", "gemini") and gemini_key:
        try:
            _log("Generating script with Gemini API...")
            data = _generate_with_gemini(
                topic, niche, minutes, gemini_key, cfg.get("gemini_model", "gemini-2.5-flash"), style_prefix
            )
            data.setdefault("topic", topic)
            data["category"] = resolved_cat
            data["source"] = "gemini"
            return data
        except Exception as exc:
            _log(f"Gemini skipped ({exc}). Trying fallback...")

    if provider in ("auto", "ollama"):
        try:
            _log("Trying local Ollama script writer...")
            raw_text = _generate_with_ollama(
                topic, niche, minutes, cfg.get("ollama_url", "http://localhost:11434"), cfg.get("ollama_model", "llama3.2")
            )
            return {
                "topic": topic,
                "category": resolved_cat,
                "title": topic[:65],
                "alt_titles": [f"{topic}: What Nobody Tells You", f"Inside {topic}"],
                "description": f"Deep dive into {topic} for US and UK viewers.",
                "tags": ["tech news", "ai", "finance", "investing"],
                "thumbnail_prompt": f"High-contrast editorial YouTube thumbnail for {topic}",
                "source": "ollama",
                "scenes": _split_into_scenes(topic, raw_text, style_prefix, niche),
            }
        except Exception as exc:
            _log(f"Ollama unavailable ({exc.__class__.__name__}). Using built-in script.")

    _log(f"Using built-in US/UK script generator (category: {resolved_cat}).")
    text = _builtin_script(topic, niche, minutes)
    return {
        "topic": topic,
        "category": resolved_cat,
        "title": f"{topic} — Explained Simply",
        "alt_titles": [f"Why {topic} Matters Right Now (US & UK)", f"The Real Money Behind {topic}"],
        "description": f"Clear breakdown of {topic} covering technology, AI trends, and financial impact for US & UK viewers.",
        "tags": ["tech", "ai", "finance", "us economy", "uk economy"],
        "thumbnail_prompt": f"Editorial high-contrast YouTube thumbnail representing {topic}, dark navy background",
        "source": "builtin",
        "scenes": _split_into_scenes(topic, text, style_prefix, niche),
    }
