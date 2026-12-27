from __future__ import annotations

import subprocess
import textwrap
import urllib.parse
from pathlib import Path
from typing import Any, Callable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import requests
from PIL import Image, ImageDraw, ImageFont

LogFn = Callable[[str], None]

BG_DARK = (9, 13, 24)
PANEL_DARK = (17, 25, 42)
BORDER_SUBTLE = (42, 56, 82)
GRID_LINE = (16, 24, 40)
CYAN = (56, 189, 248)
AMBER = (245, 158, 11)
TEXT_MAIN = (241, 245, 249)
TEXT_MUTED = (148, 163, 184)


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _parse_res(resolution: str) -> tuple[int, int]:
    try:
        w, h = resolution.lower().split("x")
        return int(w), int(h)
    except Exception:
        return 1280, 720


def _draw_canvas_bg(img: Image.Image, draw: ImageDraw.ImageDraw, size: tuple[int, int], sid: int, total: int) -> None:
    w, h = size
    step = max(48, w // 22)
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=GRID_LINE, width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=GRID_LINE, width=1)
    # Subtle top progress bar across the video
    draw.rectangle([0, 0, w, 5], fill=(22, 32, 50))
    frac = max(0.02, min(1.0, sid / max(1, total)))
    draw.rectangle([0, 0, int(w * frac), 5], fill=CYAN)


def render_stat_card(scene: dict[str, Any], out_path: Path, size: tuple[int, int]) -> Path:
    w, h = size
    sid = int(scene.get("id", 1))
    total = int(scene.get("total_scenes", max(sid, 1)))
    img = Image.new("RGB", (w, h), BG_DARK)
    draw = ImageDraw.Draw(img)
    _draw_canvas_bg(img, draw, size, sid, total)

    # Keep card strictly above the bottom caption safe zone (bottom <= 0.72 * h)
    pad_x, pad_top, pad_bot = int(w * 0.11), int(h * 0.11), int(h * 0.28)
    draw.rounded_rectangle(
        [pad_x, pad_top, w - pad_x, h - pad_bot],
        radius=26,
        fill=PANEL_DARK,
        outline=BORDER_SUBTLE,
        width=2,
    )
    draw.rectangle([pad_x + 48, pad_top, pad_x + 220, pad_top + 6], fill=CYAN)

    f_label = _load_font(int(h * 0.032), bold=True)
    draw.text((pad_x + 48, pad_top + int(h * 0.055)), "KEY DATA POINT", font=f_label, fill=AMBER)

    metric = str(scene.get("metric", "")).strip()
    if not metric:
        return render_editorial_card(scene, out_path, size)

    # Auto-scale hero metric so long values never overflow
    metric_size = int(h * 0.19) if len(metric) <= 6 else int(h * 0.14)
    f_metric = _load_font(metric_size, bold=True)
    bbox = draw.textbbox((0, 0), metric, font=f_metric)
    mw = bbox[2] - bbox[0]
    mh = bbox[3] - bbox[1]
    card_center_y = pad_top + int((h - pad_bot - pad_top) * 0.44)
    draw.text(((w - mw) // 2, card_center_y - mh // 2 - int(h * 0.02)), metric, font=f_metric, fill=CYAN)

    sub = str(scene.get("subtext") or scene.get("headline") or "")
    f_sub = _load_font(int(h * 0.044), bold=False)
    wrapped = textwrap.wrap(sub, width=42)[:2]
    ty = card_center_y + mh // 2 + int(h * 0.04)
    for line in wrapped:
        lb = draw.textbbox((0, 0), line, font=f_sub)
        lw = lb[2] - lb[0]
        draw.text(((w - lw) // 2, ty), line, font=f_sub, fill=TEXT_MAIN)
        ty += int(h * 0.062)

    img.save(out_path, "PNG")
    return out_path


def render_chart_card(scene: dict[str, Any], out_path: Path, size: tuple[int, int]) -> Path:
    w, h = size
    dpi = 100
    labels = scene.get("chart_labels") or []
    values = scene.get("chart_values") or []
    if not labels or not values or len(labels) != len(values):
        return render_editorial_card(scene, out_path, size)

    fig, ax = plt.subplots(figsize=(w / dpi, h / dpi), dpi=dpi)
    fig.patch.set_facecolor("#090D18")
    ax.set_facecolor("#11192A")

    title = str(scene.get("chart_title") or scene.get("headline") or "")
    unit_fmt = str(scene.get("chart_unit") or "{v:,.1f}")

    palette = ["#38BDF8", "#0284C7", "#F59E0B", "#22C55E"]
    colors = [palette[i % len(palette)] for i in range(len(values))]
    bars = ax.bar(labels, values, color=colors, width=0.52, edgecolor="none", zorder=3)

    ax.grid(axis="y", color="#1E293B", linestyle="--", linewidth=0.9, zorder=0)
    ax.set_title(title, color="#F1F5F9", fontsize=19, fontweight="bold", pad=18)
    ax.tick_params(colors="#CBD5E1", labelsize=13)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#334155")

    max_v = max(values) if values else 100
    min_v = min(values) if values else 0
    if min_v > 0 and max_v > 1000:
        ax.set_ylim(min_v * 0.85, max_v * 1.12)
    else:
        ax.set_ylim(0, max_v * 1.24)

    for bar, v in zip(bars, values):
        try:
            txt = unit_fmt.format(v=v)
        except Exception:
            txt = f"{v:g}"
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            v + (max_v - ax.get_ylim()[0]) * 0.035,
            txt,
            ha="center",
            va="bottom",
            color="#F8FAFC",
            fontsize=14,
            fontweight="bold",
        )

    # Extra bottom margin so captions never collide with x-axis labels
    fig.subplots_adjust(left=0.10, right=0.92, top=0.82, bottom=0.28)
    fig.savefig(out_path, facecolor=fig.get_facecolor(), dpi=dpi)
    plt.close(fig)
    return out_path


def render_editorial_card(scene: dict[str, Any], out_path: Path, size: tuple[int, int]) -> Path:
    w, h = size
    sid = int(scene.get("id", 1))
    total = int(scene.get("total_scenes", max(sid, 1)))
    img = Image.new("RGB", (w, h), BG_DARK)
    draw = ImageDraw.Draw(img)
    _draw_canvas_bg(img, draw, size, sid, total)

    # Left vertical accent bar
    draw.rectangle([0, 0, int(w * 0.012), h], fill=CYAN)

    # Card strictly above bottom caption safe zone (bottom <= 0.72 * h)
    pad_x, pad_top, pad_bot = int(w * 0.09), int(h * 0.12), int(h * 0.28)
    draw.rounded_rectangle(
        [pad_x, pad_top, w - pad_x, h - pad_bot],
        radius=24,
        fill=PANEL_DARK,
        outline=BORDER_SUBTLE,
        width=2,
    )

    f_tag = _load_font(int(h * 0.031), bold=True)
    draw.text((pad_x + 48, pad_top + int(h * 0.055)), f"POINT {sid:02d} / {total:02d}  •  US / UK BRIEF", font=f_tag, fill=AMBER)

    title = str(scene.get("headline") or "")
    body = str(scene.get("body") or "")

    f_title = _load_font(int(h * 0.064), bold=True)
    title_lines = textwrap.wrap(title, width=32)[:2]
    ty = pad_top + int(h * 0.125)
    for line in title_lines:
        draw.text((pad_x + 48, ty), line, font=f_title, fill=TEXT_MAIN)
        ty += int(h * 0.088)

    # Accent divider
    ty += int(h * 0.018)
    draw.rectangle([pad_x + 48, ty, pad_x + 210, ty + 5], fill=CYAN)
    ty += int(h * 0.042)

    if body:
        f_body = _load_font(int(h * 0.038), bold=False)
        body_lines = textwrap.wrap(body, width=54)[:3]
        for line in body_lines:
            if ty + int(h * 0.05) < h - pad_bot - 16:
                draw.text((pad_x + 48, ty), line, font=f_body, fill=TEXT_MUTED)
                ty += int(h * 0.056)

    img.save(out_path, "PNG")
    return out_path


def _try_custom_image_api(prompt: str, url_template: str, out_path: Path, size: tuple[int, int]) -> bool:
    if not url_template:
        return False
    w, h = size
    encoded = urllib.parse.quote(prompt[:420], safe="")
    try:
        url = url_template.format(prompt=encoded, width=w, height=h)
        resp = requests.get(url, timeout=30)
        if resp.status_code == 200 and resp.content[:8].startswith((b"\x89PNG", b"\xff\xd8\xff")):
            out_path.write_bytes(resp.content)
            with Image.open(out_path) as im:
                im.convert("RGB").resize(size, Image.Resampling.LANCZOS).save(out_path, "PNG")
            return True
    except Exception:
        pass
    return False


def _try_local_sd(prompt: str, cmd_template: str, out_path: Path) -> bool:
    if not cmd_template:
        return False
    try:
        cmd = cmd_template.format(prompt=prompt.replace('"', "'"), output=str(out_path))
        res = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=180)
        return res.returncode == 0 and out_path.exists() and out_path.stat().st_size > 10_000
    except Exception:
        return False


def generate_visuals(
    timed_scenes: list[dict[str, Any]],
    output_dir: Path,
    cfg: dict[str, Any],
    log: LogFn | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> list[dict[str, Any]]:
    def _log(msg: str) -> None:
        if log:
            log(msg)

    size = _parse_res(cfg.get("resolution", "1280x720"))
    mode = cfg.get("visual_mode", "hybrid")
    image_api_url = str(cfg.get("image_api_url", "")).strip()
    local_sd_cmd = str(cfg.get("local_sd_command", "")).strip()

    vis_dir = output_dir / "visuals"
    vis_dir.mkdir(parents=True, exist_ok=True)

    result: list[dict[str, Any]] = []
    for scene in timed_scenes:
        if cancel_check and cancel_check():
            raise RuntimeError("Cancelled by user.")
        sid = int(scene["id"])
        vtype = scene.get("visual_type", "image")
        out_path = vis_dir / f"scene_{sid:03d}.png"
        prompt = scene.get("visual_prompt") or scene.get("headline") or ""

        if vtype == "stat_card":
            _log(f"Image Engine {sid}/{len(timed_scenes)}: dark-mode stat card ({scene.get('metric', '')})")
            render_stat_card(scene, out_path, size)
        elif vtype == "chart":
            _log(f"Image Engine {sid}/{len(timed_scenes)}: real data chart")
            render_chart_card(scene, out_path, size)
        else:
            ok = False
            if mode in ("hybrid", "api") and image_api_url:
                _log(f"Image Engine {sid}/{len(timed_scenes)}: fetching API image...")
                ok = _try_custom_image_api(prompt, image_api_url, out_path, size)
            if not ok and mode in ("hybrid", "local") and local_sd_cmd:
                _log(f"Image Engine {sid}/{len(timed_scenes)}: running local SD...")
                ok = _try_local_sd(prompt, local_sd_cmd, out_path)
            if not ok:
                _log(f"Image Engine {sid}/{len(timed_scenes)}: editorial slide")
                render_editorial_card(scene, out_path, size)

        enriched = dict(scene)
        enriched["image_path"] = str(out_path)
        result.append(enriched)
    return result
