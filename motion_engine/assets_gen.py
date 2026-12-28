r"""
Flat, crisp, zero-gradient graphic & subtitle generator for BrainBounce_yt.
Generates:
  - SRT subtitle files synced to exact voice/event timestamps
  - Quiz Blitz style flat PNG thumbnails (1080x1920)
  - Pure black RoBounce style flat PNG thumbnails (1080x1920)
  - Channel Logo (800x800) & Banner (2560x1440)
"""
from __future__ import annotations

import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"

BG_BLUE = "#0057E7"
DARK_BLUE = "#0038A8"
SHADOW_BLUE = "#00267A"
HEADER_RED = "#E60023"
GOLD_YELLOW = "#FFE600"
CORRECT_GREEN = "#00C853"
BLACK = "#000000"
INK = "#111111"
WHITE = "#FFFFFF"


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        r"C:\Windows\Fonts\ariblk.ttf",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\impact.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()


def _fmt_srt_time(seconds: float) -> str:
    ms = int(round(max(0.0, seconds) * 1000))
    hrs, rem = divmod(ms, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def write_srt(entries: list[tuple[float, float, str]], out_path: Path) -> Path:
    lines = []
    for idx, (start_s, end_s, text) in enumerate(entries, 1):
        lines.append(
            f"{idx}\n"
            f"{_fmt_srt_time(start_s)} --> {_fmt_srt_time(end_s)}\n"
            f"{text.strip()}\n"
        )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines), encoding="utf-8")
    return out_path


def make_quiz_thumbnail(question_line: str, out_path: Path) -> Path:
    w, h = 1080, 1920
    img = Image.new("RGB", (w, h), BG_BLUE)
    d = ImageDraw.Draw(img)

    # Solid red top banner
    d.rectangle([0, 0, w, 340], fill=HEADER_RED)
    d.rectangle([0, 340, w, 360], fill=SHADOW_BLUE)
    f_banner = _font(112)
    d.text((w // 2, 175), "90% FAIL #3!", fill=GOLD_YELLOW, font=f_banner, anchor="mm",
           stroke_width=8, stroke_fill=INK)

    # White card with solid offset shadow
    cx0, cy0, cx1, cy1 = 90, 560, w - 90, 1180
    d.rounded_rectangle([cx0, cy0 + 22, cx1, cy1 + 22], radius=44, fill=SHADOW_BLUE)
    d.rounded_rectangle([cx0, cy0, cx1, cy1], radius=44, fill=WHITE, outline=INK, width=12)

    q_clean = question_line.replace("\n", " ")
    f_q = _font(88 if len(q_clean) <= 18 else 64)
    d.text((w // 2, (cy0 + cy1) // 2), question_line, fill=INK, font=f_q, anchor="mm", align="center")

    # Yellow badge CTA
    bx0, by0, bx1, by1 = 190, 1320, w - 190, 1480
    d.rounded_rectangle([bx0, by0 + 16, bx1, by1 + 16], radius=36, fill=SHADOW_BLUE)
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=36, fill=GOLD_YELLOW, outline=INK, width=10)
    d.text((w // 2, (by0 + by1) // 2), "CAN YOU SOLVE IT?", fill=INK, font=_font(62), anchor="mm")

    # Difficulty pills row
    pills = [("EASY", CORRECT_GREEN, WHITE), ("MED", GOLD_YELLOW, INK), ("HARD", HEADER_RED, WHITE)]
    px = 130
    for label, bg, fg in pills:
        d.rounded_rectangle([px, 1600, px + 240, 1700], radius=24, fill=bg, outline=INK, width=8)
        d.text((px + 120, 1650), label, fill=fg, font=_font(44), anchor="mm")
        px += 290

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def make_physics_thumbnail(bounces_count: int, hook_top: str, out_path: Path) -> Path:
    w, h = 1080, 1920
    img = Image.new("RGB", (w, h), BLACK)
    d = ImageDraw.Draw(img)

    d.text((w // 2, 290), hook_top, fill=WHITE, font=_font(72), anchor="mm", align="center")

    # Crisp white broken ring in center
    cx, cy, r = w // 2, 980, 380
    bbox = [cx - r, cy - r, cx + r, cy + r]
    d.arc(bbox, start=25, end=335, fill=WHITE, width=22)

    # Geometric bounce lines
    pts = [(cx - 260, cy - 160), (cx + 220, cy + 200), (cx - 120, cy + 310), (cx + 280, cy - 120)]
    for x, y in pts:
        d.line([x, y, cx + 60, cy - 40], fill="#3B82F6", width=5)

    # Solid yellow ball + outline
    br = 68
    d.ellipse([cx + 60 - br, cy - 40 - br, cx + 60 + br, cy - 40 + br], fill=GOLD_YELLOW, outline=WHITE, width=6)

    # Bounce count badge
    d.text((w // 2, 1540), f"{bounces_count} BOUNCES", fill=GOLD_YELLOW, font=_font(92), anchor="mm")
    d.text((w // 2, 1660), "WAIT FOR THE END!", fill="#AAAAAA", font=_font(48), anchor="mm")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def make_channel_logo(out_path: Path | None = None) -> Path:
    """4x supersampled flat vector-style icon logo (800x800, zero AI, zero watermark)."""
    out_path = out_path or (ASSETS_DIR / "brainbounce_logo.png")
    scale = 4
    size = 800 * scale
    img = Image.new("RGB", (size, size), BG_BLUE)
    d = ImageDraw.Draw(img)

    cx, cy = int(size * 0.46), int(size * 0.54)
    r = int(235 * scale)
    stroke = int(68 * scale)

    # Outer crisp black ring outline + pure white broken ring (gap top-right)
    bbox = [cx - r, cy - r, cx + r, cy + r]
    d.arc(bbox, start=348, end=292, fill=INK, width=stroke + 24 * scale)
    d.arc(bbox, start=352, end=288, fill=WHITE, width=stroke)

    # Two clean flat white motion arcs
    for mr, m_start, m_end in ((290, 300, 326), (320, 308, 330)):
        mr_s = mr * scale
        mb = [cx - mr_s, cy - mr_s, cx + mr_s, cy + mr_s]
        d.arc(mb, start=m_start, end=m_end, fill=WHITE, width=10 * scale)

    # Crisp escaping solid yellow ball with bold black outline
    angle = math.radians(-38)
    dist = 315 * scale
    bx = cx + int(math.cos(angle) * dist)
    by = cy + int(math.sin(angle) * dist)
    br = int(78 * scale)
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=GOLD_YELLOW, outline=INK, width=16 * scale)

    img = img.resize((800, 800), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def make_channel_banner(out_path: Path | None = None) -> Path:
    """2x supersampled flat vector-style YouTube banner (2560x1440, safe center band)."""
    out_path = out_path or (ASSETS_DIR / "brainbounce_banner.png")
    scale = 2
    w, h = 2560 * scale, 1440 * scale
    img = Image.new("RGB", (w, h), BG_BLUE)
    d = ImageDraw.Draw(img)

    # Safe center band (centered vertically, generous blue padding for TV/mobile)
    y0, y1 = 505 * scale, 935 * scale
    stripe = 24 * scale
    d.rectangle([0, y0 - stripe, w, y0], fill=SHADOW_BLUE)
    d.rectangle([0, y0, w, y1], fill=HEADER_RED)
    d.rectangle([0, y1, w, y1 + stripe], fill=SHADOW_BLUE)

    # Left mini ring + escaping ball inside safe area
    lx, ly, lr = 720 * scale, 720 * scale, 92 * scale
    d.arc([lx - lr, ly - lr, lx + lr, ly + lr], start=348, end=292, fill=INK, width=36 * scale)
    d.arc([lx - lr, ly - lr, lx + lr, ly + lr], start=352, end=288, fill=WHITE, width=26 * scale)
    bx, by, br = lx + 92 * scale, ly - 74 * scale, 30 * scale
    d.ellipse([bx - br, by - br, bx + br, by + br], fill=GOLD_YELLOW, outline=INK, width=8 * scale)

    # Crisp title + hard offset shadow (zero blur, zero gradient)
    f_title = _font(124 * scale)
    tx, ty = 1410 * scale, 678 * scale
    d.text((tx + 8 * scale, ty + 8 * scale), "BRAINBOUNCE", fill=INK, font=f_title, anchor="mm")
    d.text((tx, ty), "BRAINBOUNCE", fill=WHITE, font=f_title, anchor="mm",
           stroke_width=4 * scale, stroke_fill=INK)

    d.text((tx, 816 * scale), "QUIZZES   •   PHYSICS   •   DAILY",
           fill=GOLD_YELLOW, font=_font(40 * scale), anchor="mm")

    img = img.resize((2560, 1440), Image.Resampling.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


if __name__ == "__main__":
    logo = make_channel_logo()
    banner = make_channel_banner()
    print("LOGO:  ", logo)
    print("BANNER:", banner)
