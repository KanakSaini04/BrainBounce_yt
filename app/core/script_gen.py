from __future__ import annotations

import json
import re
from typing import Any, Callable

import requests

from .storage import detect_category

LogFn = Callable[[str], None]


def _word_count(text: str) -> int:
    return len(re.findall(r"\S+", text))


def _clean_sentence(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


_DANGLING_TAIL = {
    "a", "an", "the", "of", "to", "in", "on", "for", "and", "or", "at", "with",
    "that", "as", "is", "are", "was", "were", "by", "from", "into", "if", "so",
    "you", "we", "they", "it", "this", "these", "those", "its", "their", "your",
    "our", "my", "who", "which", "whose", "where", "when", "while", "because",
    "but", "yet", "nor", "than", "then", "also", "only", "just", "very", "more",
    "less", "such", "both", "even", "still", "will", "would", "could", "should",
    "can", "may", "might", "must", "not", "no", "make", "have", "has", "had",
    "been", "being", "about", "over", "under", "between", "through", "toward",
    "towards", "including", "like", "near", "around", "before", "after",
}


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", _clean_sentence(text)) if s.strip()]


def _trim_complete_words(words: list[str], max_words: int, add_period: bool = False) -> str:
    """Trim to max_words without leaving dangling stopwords or fake periods mid-phrase."""
    if len(words) <= max_words:
        out = " ".join(words).rstrip(",;:")
        return out
    short = words[:max_words]
    while len(short) > 4 and short[-1].lower().rstrip(",;:.!?") in _DANGLING_TAIL:
        short.pop()
    out = " ".join(short).rstrip(",;:-—–")
    if add_period and out and out[-1] not in ".!?":
        out += "."
    return out


def _sentence_for_span(text: str, start_idx: int) -> str:
    """Return the specific sentence in text that contains character index start_idx."""
    cleaned = _clean_sentence(text)
    pos = 0
    for s in _sentences(cleaned):
        end = pos + len(s)
        found = cleaned.find(s, pos)
        if found != -1 and found <= start_idx <= found + len(s):
            return s
        pos = max(end, pos + 1)
    return _sentences(cleaned)[0] if _sentences(cleaned) else cleaned


def _extract_headline(text: str, topic: str, idx: int) -> str:
    """Return a clean, readable complete headline without ugly mid-sentence cuts."""
    sents = _sentences(text)
    if not sents:
        return topic
    first_sent = sents[0].strip().rstrip(".")
    # Split on natural hard clause breaks first
    clauses = re.split(r"[:;—–]\s*", first_sent)
    candidate = clauses[0].strip() if 4 <= len(clauses[0].split()) <= 14 else first_sent
    words = candidate.split()
    if len(words) <= 12:
        return candidate.rstrip(",;:")
    # Prefer a complete comma clause if it reads well on its own
    comma_parts = [p.strip() for p in candidate.split(",") if p.strip()]
    if len(comma_parts) > 1 and 5 <= len(comma_parts[0].split()) <= 12:
        if comma_parts[0].split()[-1].lower() not in _DANGLING_TAIL:
            return comma_parts[0]
    # Otherwise trim cleanly at <= 12 words without dangling tail words
    return _trim_complete_words(words, 12, add_period=False)


def _extract_body_line(text: str, headline: str) -> str:
    """Extract a complete, non-repeating supporting sentence for editorial cards."""
    sents = _sentences(text)
    h_norm = headline.lower().rstrip(".!?")
    cand = ""
    # Prefer the second full sentence if available and not identical to headline
    for s in sents[1:]:
        if s.lower().rstrip(".!?") != h_norm:
            cand = s
            break
    if not cand and sents:
        first = sents[0]
        # If headline is only a prefix of sentence 1, use the remainder after headline
        if first.lower().startswith(h_norm) and len(first) > len(headline) + 12:
            rem = first[len(headline):].lstrip(" ,:;—–-")
            if rem:
                cand = rem[0].upper() + rem[1:]
        elif first.lower().rstrip(".!?") != h_norm:
            cand = first
    if not cand:
        return ""
    words = cand.split()
    if len(words) <= 28:
        return cand
    # Prefer first complete comma/semicolon clause under 28 words
    clauses = [c.strip() for c in re.split(r"[;—–]\s*", cand) if c.strip()]
    if len(clauses) > 1 and 6 <= len(clauses[0].split()) <= 28:
        c0 = clauses[0].rstrip(",;:")
        return c0 + ("." if c0[-1] not in ".!?" else "")
    return _trim_complete_words(words, 24, add_period=False) + "…"


def _format_number_short(num_str: str, unit: str) -> str:
    u = unit.lower().strip()
    if "trillion" in u:
        return f"{num_str}T"
    if "billion" in u:
        return f"{num_str}B"
    if "million" in u:
        return f"{num_str}M"
    if "percent" in u or u == "%":
        return f"{num_str}%"
    return num_str


def _extract_real_metric(text: str) -> tuple[str, str] | None:
    """Extract a REAL numeric metric from text and the exact sentence containing it."""
    cleaned = _clean_sentence(text)

    # 1. Currency + scale: "$1.8 trillion" or "$330"
    m = re.search(
        r"(?:\$|£)\s*(\d+(?:,\d{3})*(?:\.\d+)?)\s*(trillion|billion|million|T|B|M)?\b",
        cleaned,
        re.I,
    )
    if m:
        sym = "$" if "$" in m.group(0) else "£"
        val = m.group(1)
        unit = m.group(2) or ""
        sub = _sentence_for_span(cleaned, m.start())
        return (f"{sym}{_format_number_short(val, unit)}", _trim_complete_words(sub.split(), 18, add_period=False))

    m = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(trillion|billion|million)\s*(?:dollars|pounds|euros)?\b",
        cleaned,
        re.I,
    )
    if m:
        val = m.group(1)
        unit = m.group(2)
        sym = "£" if "pound" in m.group(0).lower() else "$"
        sub = _sentence_for_span(cleaned, m.start())
        return (f"{sym}{_format_number_short(val, unit)}", _trim_complete_words(sub.split(), 18, add_period=False))

    # 2. Percentages: "14 percent" or "20%"
    m = re.search(r"\b(\d+(?:\.\d+)?)\s*(%|percent)\b", cleaned, re.I)
    if m:
        val = m.group(1)
        sub = _sentence_for_span(cleaned, m.start())
        prefix = "+" if re.search(r"\b(up|grew|grown|surged|lifted|gain|gains|rose|rising|climb)\b", sub, re.I) else ""
        return (f"{prefix}{val}%", _trim_complete_words(sub.split(), 18, add_period=False))

    # 3. Large index numbers like "7,300" (ignore years 2020-2035)
    m = re.search(r"\b(\d{1,3}(?:,\d{3})+)\b", cleaned)
    if m:
        sub = _sentence_for_span(cleaned, m.start())
        return (m.group(1), _trim_complete_words(sub.split(), 18, add_period=False))

    return None


def _extract_real_chart(text: str) -> dict[str, Any] | None:
    """Only create a chart when the narration explicitly compares 2+ REAL numeric values."""
    # Case A: "$1.8T vs $1.1T" / "1.8 trillion ... up from 1.1 trillion"
    t_matches = re.findall(r"(?:\$|£)?(\d+(?:\.\d+)?)\s*(trillion|billion|T|B)\b", text, re.I)
    if len(t_matches) >= 2:
        vals = [float(v) for v, _ in t_matches[:3]]
        unit = "T" if "t" in t_matches[0][1].lower() else "B"
        years = re.findall(r"\b(202[4-9])\b", text)
        if len(years) >= len(vals):
            labels = years[: len(vals)]
        else:
            labels = [f"Point {k+1}" for k in range(len(vals))]
        if len(vals) == 2 and "from" in text.lower() and vals[0] > vals[1]:
            vals = [vals[1], vals[0]]
            if len(years) >= 2:
                labels = sorted(years[:2])
        return {
            "chart_title": _extract_headline(text, "", 0),
            "chart_labels": labels,
            "chart_values": vals,
            "chart_unit": f"${{v:.1f}}{unit}",
            "chart_suffix": unit,
        }

    # Case B: Percentage comparison ("20 percent ... 5 percent")
    p_matches = re.findall(r"\b(\d+(?:\.\d+)?)\s*(?:%|percent)\b", text, re.I)
    if len(p_matches) >= 2:
        vals = [float(v) for v in p_matches[:3]]
        labels = [f"Metric {k+1}" for k in range(len(vals))]
        if "gdp" in text.lower() and len(vals) == 2:
            labels = ["Digital / AI", "Overall GDP"] if vals[0] > vals[1] else ["Overall GDP", "Digital / AI"]
        return {
            "chart_title": _extract_headline(text, "", 0),
            "chart_labels": labels,
            "chart_values": vals,
            "chart_unit": "{v:.0f}%",
            "chart_suffix": "%",
        }

    # Case C: Index levels ("7,300 ... 6,000 ... 6,500" or "dip to 6,000, recovering toward 6,500")
    i_matches = re.findall(r"\b(\d{1,3}(?:,\d{3})+)\b", text)
    if len(i_matches) >= 2:
        vals = [float(v.replace(",", "")) for v in i_matches[:3]]
        low_txt = text.lower()
        if len(vals) == 3 and any(w in low_txt for w in ("dip", "downside", "low", "drop")):
            labels = ["Start 2027", "Downside Dip", "Year-End"]
        elif len(vals) == 2 and any(w in low_txt for w in ("dip", "downside", "low", "drop")):
            labels = ["Downside Dip", "Year-End Recovery"]
        elif len(vals) == 2 and "from" in low_txt and "to" in low_txt:
            labels = ["From", "To"]
        elif len(vals) == 2:
            labels = ["Level 1", "Level 2"]
        else:
            labels = [f"Level {k+1}" for k in range(len(vals))]
        return {
            "chart_title": _extract_headline(text, "", 0),
            "chart_labels": labels,
            "chart_values": vals,
            "chart_unit": "{v:,.0f}",
            "chart_suffix": "",
        }

    return None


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
        headline = _extract_headline(text, topic, i)
        body = _extract_body_line(text, headline)
        prompt = f"{style_prefix}. Scene about {topic}: {headline}. Context: {niche}."

        real_chart = _extract_real_chart(text) if i > 1 else None
        real_metric = _extract_real_metric(text) if (i > 1 and not real_chart) else None

        if i == 1:
            vtype = "image"
        elif real_chart:
            vtype = "chart"
        elif real_metric:
            vtype = "stat_card"
        else:
            vtype = "image"

        scene: dict[str, Any] = {
            "id": i,
            "total_scenes": total,
            "narration": text,
            "visual_type": vtype,
            "headline": headline,
            "body": body,
            "visual_prompt": prompt,
        }
        if vtype == "stat_card" and real_metric:
            scene["metric"] = real_metric[0]
            scene["subtext"] = real_metric[1]
        elif vtype == "chart" and real_chart:
            scene.update(real_chart)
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
