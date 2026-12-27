from __future__ import annotations

import json
import re
from typing import Any, Callable

import requests

LogFn = Callable[[str], None]


def _word_count(text: str) -> int:
    return len(re.findall(r"\S+", text))


def _split_into_scenes(
    topic: str,
    full_script: str,
    style_prefix: str,
    niche: str,
    max_words_per_scene: int = 38,
) -> list[dict[str, Any]]:
    """Split a plain narration script into balanced scenes with visual cues."""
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
        # Mix visuals: editorial cards/charts every 3rd scene, images for the rest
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


def _extract_headline(text: str, topic: str, idx: int) -> str:
    clean = re.sub(r"[^a-zA-Z0-9\s$£%.,'-]", "", text).strip()
    words = clean.split()
    if len(words) <= 7:
        return clean.rstrip(".,")
    return " ".join(words[:7]).rstrip(".,") + "..."


def _generate_with_gemini(
    topic: str, niche: str, target_minutes: int, api_key: str, model: str, style_prefix: str
) -> dict[str, Any]:
    target_words = max(120, int(target_minutes * 145))
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    prompt = f"""You are a senior YouTube scriptwriter for a top US/UK {niche} channel (like ColdFusion or Plain Bagel).
Write an engaging, original, monetizable narration script about: "{topic}".

Requirements:
- Target length: ~{target_words} words (~{target_minutes} minutes at natural speaking pace).
- Hook the viewer in the very first sentence. No clichés like "Hey guys welcome back".
- Audience: United States and United Kingdom. Use natural English, USD/GBP figures where relevant, and concrete reasoning.
- Return STRICT JSON ONLY (no markdown fences) with this exact shape:
{{
  "title": "Compelling YouTube title under 65 chars",
  "alt_titles": ["Title option 2", "Title option 3"],
  "description": "SEO-friendly 2-3 sentence description",
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
  "thumbnail_prompt": "High-contrast YouTube thumbnail prompt, bold subject, minimal text",
  "scenes": [
    {{
      "id": 1,
      "narration": "1-3 crisp spoken sentences.",
      "visual_type": "image",
      "headline": "Short 4-6 word visual label",
      "visual_prompt": "{style_prefix}. Detailed scene prompt."
    }}
  ]
}}
Use visual_type as "image", "stat_card" (include "metric" and "subtext"), or "chart" (include "chart_title", "chart_labels", "chart_values"). Keep ~30-40 words per scene."""

    resp = requests.post(
        url,
        json={"contents": [{"parts": [{"text": prompt}]}]},
        timeout=90,
    )
    resp.raise_for_status()
    data = resp.json()
    raw = data["candidates"][0]["content"]["parts"][0]["text"].strip()
    raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.I)
    parsed = json.loads(raw)
    if not parsed.get("scenes"):
        raise ValueError("Gemini response missing scenes.")
    return parsed


def _generate_with_ollama(
    topic: str, niche: str, target_minutes: int, base_url: str, model: str
) -> str:
    target_words = max(120, int(target_minutes * 145))
    prompt = (
        f"Write an engaging, original YouTube narration script for a US/UK {niche} channel "
        f'about "{topic}". Target roughly {target_words} words. '
        "Start with a strong hook sentence. Plain spoken narration only — no headings, no bullet points, no stage directions."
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
    """Zero-API fallback script generator so the pipeline always runs end-to-end."""
    if target_minutes <= 1:
        return (
            f"Right now, {topic} is quietly reshaping how money and technology move across the US and UK. "
            "Investors are watching three signals closely: adoption speed, profit margins, and regulatory risk. "
            "In the last year alone, capital has shifted faster than most analysts expected, pushing valuations by over 40%. "
            "If you ignore the fundamentals behind the headlines, it is easy to buy the hype at the wrong time. "
            "Smart money focuses on cash flow, real demand, and long-term durability rather than short-term noise."
        )
    paragraphs = [
        f"Right now, {topic} is one of the biggest stories in {niche}, and most people watching from the sidelines are missing what is actually happening underneath the headlines.",
        "Across the United States and the United Kingdom, billions of dollars are rotating into infrastructure, software, and energy systems designed to support this exact shift.",
        "When you look past the hype, three numbers explain almost everything: customer adoption, gross margins, and the cost of capital. Over the past 12 months, early leaders have grown revenues by more than 35% while trimming operating costs.",
        "Compare that to smaller competitors still burning cash just to stay visible. In a higher interest rate environment, Wall Street and the City of London reward real profits, not slide decks.",
        "There is also a second force quietly changing the game: regulation. Policy decisions in Washington and Westminster rarely move overnight, yet they determine who gets to keep their market share for the next decade.",
        "For everyday viewers and retail investors, the takeaway is simple. Separate the real product from the marketing cycle, watch the balance sheet, and never assume a winning trend moves in a straight line.",
    ]
    # Repeat structured analysis angles lightly if user requested a longer fallback test
    while _word_count(" ".join(paragraphs)) < min(target_minutes * 110, 1200):
        paragraphs.append(
            f"Looking deeper into {topic}, the gap between institutional expectations and public perception continues to widen. "
            "Every major cycle follows the same rhythm: rapid excitement, a sharp reality check, and finally a smaller group of durable winners that compound quietly over time."
        )
    return " ".join(paragraphs)


def generate_script_data(
    topic: str,
    cfg: dict[str, Any],
    custom_script: str = "",
    target_minutes: int | None = None,
    log: LogFn | None = None,
) -> dict[str, Any]:
    """Return a complete script.json dictionary for a topic."""
    niche = cfg.get("niche", "AI & Tech Finance")
    style_prefix = cfg.get("style_prefix", "")
    minutes = target_minutes if target_minutes is not None else int(cfg.get("target_minutes", 10))
    provider = cfg.get("script_provider", "auto")

    def _log(msg: str) -> None:
        if log:
            log(msg)

    # 1. User pasted their own script
    if custom_script and custom_script.strip():
        _log("Using custom pasted script.")
        scenes = _split_into_scenes(topic, custom_script, style_prefix, niche)
        return {
            "topic": topic,
            "title": topic[:65],
            "alt_titles": [f"Why {topic} Matters Now", f"The Truth About {topic}"],
            "description": f"An in-depth breakdown of {topic} for US and UK viewers covering tech, AI, and finance.",
            "tags": ["tech", "ai", "finance", "us market", "uk market"],
            "thumbnail_prompt": f"Dramatic high-contrast YouTube thumbnail about {topic}, dark navy background, glowing cyan and gold accents, bold clean subject, no clutter",
            "source": "custom",
            "scenes": scenes,
        }

    # 2. Gemini API if configured
    gemini_key = str(cfg.get("gemini_api_key", "")).strip()
    if provider in ("auto", "gemini") and gemini_key:
        try:
            _log("Generating script with Gemini API...")
            data = _generate_with_gemini(
                topic, niche, minutes, gemini_key, cfg.get("gemini_model", "gemini-2.5-flash"), style_prefix
            )
            data.setdefault("topic", topic)
            data["source"] = "gemini"
            return data
        except Exception as exc:
            _log(f"Gemini API skipped ({exc}). Trying fallback...")

    # 3. Local Ollama if running
    if provider in ("auto", "ollama"):
        try:
            _log("Trying local Ollama script writer...")
            raw_text = _generate_with_ollama(
                topic, niche, minutes, cfg.get("ollama_url", "http://localhost:11434"), cfg.get("ollama_model", "llama3.2")
            )
            scenes = _split_into_scenes(topic, raw_text, style_prefix, niche)
            return {
                "topic": topic,
                "title": topic[:65],
                "alt_titles": [f"{topic}: What Nobody Tells You", f"Inside {topic}"],
                "description": f"Deep dive into {topic} — how AI, technology, and markets are shifting across the US and UK.",
                "tags": ["tech news", "ai", "finance", "investing", "economy"],
                "thumbnail_prompt": f"High-contrast editorial YouTube thumbnail for {topic}, dark studio background, dramatic lighting",
                "source": "ollama",
                "scenes": scenes,
            }
        except Exception as exc:
            _log(f"Ollama unavailable ({exc.__class__.__name__}). Using built-in script.")

    # 4. Built-in instant fallback (zero API)
    _log("Using built-in US/UK script generator (no API key needed).")
    text = _builtin_script(topic, niche, minutes)
    scenes = _split_into_scenes(topic, text, style_prefix, niche)
    return {
        "topic": topic,
        "title": f"{topic} — Explained Simply",
        "alt_titles": [
            f"Why {topic} Matters Right Now (US & UK)",
            f"The Real Money Behind {topic}",
        ],
        "description": (
            f"A clear breakdown of {topic} covering technology, AI trends, and financial impact "
            "for US and UK viewers."
        ),
        "tags": ["tech", "ai", "finance", "stock market", "business", "us economy", "uk economy"],
        "thumbnail_prompt": (
            f"Editorial high-contrast YouTube thumbnail representing {topic}, dark navy background, "
            "crisp cyan and amber lighting, clean bold focal object, cinematic look"
        ),
        "source": "builtin",
        "scenes": scenes,
    }
