r"""
Pure vector SVG -> headless Chrome renderer for BrainBounce_yt logo & banner.
Zero PIL arc bugs, zero AI image generators, zero watermarks.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from config_loader import find_chrome, load_config

CFG = load_config()
BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
CHROME_EXE = find_chrome()

LOGO_SVG = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body { width: 800px; height: 800px; background: #0B0F19; overflow: hidden; }
  svg { display: block; width: 800px; height: 800px; }
</style>
</head>
<body>
<svg viewBox="0 0 800 800" xmlns="http://www.w3.org/2000/svg">
  <!-- Clean solid dark base -->
  <rect width="800" height="800" fill="#0B0F19"/>
  <!-- Outer subtle frame ring for depth -->
  <circle cx="400" cy="400" r="320" fill="#111827" stroke="#1F2937" stroke-width="6"/>
  <!-- Main crisp rounded broken ring (open top-right) -->
  <g transform="rotate(-42 400 400)">
    <circle cx="400" cy="400" r="215" fill="none" stroke="#FFFFFF" stroke-width="48"
            stroke-linecap="round" stroke-dasharray="1095 256" stroke-dashoffset="-128"/>
  </g>
  <!-- Small crisp accent dot inside bottom-left showing bounce trail -->
  <circle cx="338" cy="462" r="14" fill="#FFE600" opacity="0.28"/>
  <circle cx="394" cy="406" r="24" fill="#FFE600" opacity="0.52"/>
  <circle cx="458" cy="342" r="36" fill="#FFE600" opacity="0.78"/>
  <!-- Main crisp bouncing ball escaping the gap -->
  <circle cx="536" cy="264" r="64" fill="#FFE600"/>
  <!-- Minimalist geometric highlight (no AI glow) -->
  <circle cx="516" cy="244" r="16" fill="#FFFFFF" opacity="0.55"/>
</svg>
</body>
</html>
"""

BANNER_SVG = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body {
    width: 2560px; height: 1440px; background: #0B0F19;
    font-family: "Segoe UI", "Arial Black", Arial, sans-serif;
    overflow: hidden;
  }
  svg { display: block; width: 2560px; height: 1440px; }
</style>
</head>
<body>
<svg viewBox="0 0 2560 1440" xmlns="http://www.w3.org/2000/svg">
  <rect width="2560" height="1440" fill="#0B0F19"/>
  <!-- Subtle geometric horizontal rule accents -->
  <line x1="0" y1="508" x2="2560" y2="508" stroke="#1E293B" stroke-width="3"/>
  <line x1="0" y1="932" x2="2560" y2="932" stroke="#1E293B" stroke-width="3"/>
  <!-- Safe center card (1546x423 zone centered at 1280,720) -->
  <rect x="520" y="536" width="1520" height="368" rx="44" fill="#111827" stroke="#1F2937" stroke-width="4"/>

  <!-- Left brand mark -->
  <g transform="translate(835, 720)">
    <g transform="rotate(-42)">
      <circle cx="0" cy="0" r="88" fill="none" stroke="#FFFFFF" stroke-width="20"
              stroke-linecap="round" stroke-dasharray="448 105" stroke-dashoffset="-52"/>
    </g>
    <circle cx="-12" cy="12" r="9" fill="#FFE600" opacity="0.45"/>
    <circle cx="22" cy="-22" r="15" fill="#FFE600" opacity="0.75"/>
    <circle cx="58" cy="-58" r="28" fill="#FFE600"/>
    <circle cx="49" cy="-67" r="7" fill="#FFFFFF" opacity="0.55"/>
  </g>

  <!-- Crisp wordmark -->
  <text x="990" y="716" fill="#FFFFFF" font-size="112" font-weight="900" letter-spacing="-2">
    Brain<tspan fill="#FFE600">Bounce</tspan>
  </text>

  <!-- Clean category line -->
  <text x="994" y="794" fill="#94A3B8" font-size="34" font-weight="700" letter-spacing="8">
    QUIZZES  ·  BOUNCING PHYSICS  ·  DAILY
  </text>
</svg>
</body>
</html>
"""


WATERMARK_SVG = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  html, body { width: 150px; height: 150px; background: transparent; overflow: hidden; }
  svg { display: block; width: 150px; height: 150px; }
</style>
</head>
<body>
<svg viewBox="0 0 150 150" xmlns="http://www.w3.org/2000/svg">
  <!-- Subtle dark backing circle for legibility on bright and dark videos -->
  <circle cx="75" cy="75" r="70" fill="#0B0F19" fill-opacity="0.82"/>
  <!-- Main crisp rounded broken ring (open top-right) -->
  <g transform="rotate(-42 75 75)">
    <circle cx="75" cy="75" r="44" fill="none" stroke="#FFFFFF" stroke-width="11"
            stroke-linecap="round" stroke-dasharray="224 52" stroke-dashoffset="-26"/>
  </g>
  <!-- Crisp bounce trail dots -->
  <circle cx="67" cy="83" r="4" fill="#FFE600" opacity="0.45"/>
  <circle cx="84" cy="66" r="7" fill="#FFE600" opacity="0.78"/>
  <!-- Main yellow ball escaping the gap -->
  <circle cx="104" cy="46" r="14" fill="#FFE600"/>
  <circle cx="99.5" cy="41.5" r="3.5" fill="#FFFFFF" opacity="0.6"/>
</svg>
</body>
</html>
"""


def render_svg_html(
    html: str, width: int, height: int, out_png: Path, transparent: bool = False
) -> Path:
    ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_html = ASSETS_DIR / f"_tmp_{out_png.stem}.html"
    tmp_html.write_text(html, encoding="utf-8")
    if not CHROME_EXE:
        raise FileNotFoundError(
            "Google Chrome / Chromium not found. Install Chrome or set CHROME_PATH."
        )
    args = [
        CHROME_EXE,
        "--headless=new",
        "--no-sandbox",
        "--disable-gpu",
        "--hide-scrollbars",
    ]
    if transparent:
        args.append("--default-background-color=00000000")
    args.extend([
        f"--window-size={width},{height}",
        f"--screenshot={out_png}",
        tmp_html.as_uri(),
    ])
    subprocess.run(args, check=True)
    tmp_html.unlink(missing_ok=True)
    return out_png


if __name__ == "__main__":
    logo = render_svg_html(LOGO_SVG, 800, 800, ASSETS_DIR / "brainbounce_logo.png")
    banner = render_svg_html(BANNER_SVG, 2560, 1440, ASSETS_DIR / "brainbounce_banner.png")
    watermark = render_svg_html(
        WATERMARK_SVG, 150, 150, ASSETS_DIR / "brainbounce_watermark.png", transparent=True
    )
    print("LOGO:     ", logo)
    print("BANNER:   ", banner)
    print("WATERMARK:", watermark)
