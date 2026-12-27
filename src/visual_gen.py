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

# Sleek dark editorial palette for US/UK Tech, AI & Finance
BG_DARK = (11, 16, 28)
PANEL_DARK = (20, 29, 48)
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


def render_stat_card(scene: dict[str, Any], out_path: Path, size: tuple[int, int]) -> Path:
    """Create a crisp dark-mode finance/tech metric card."""
    w, h = size
    img = Image.new("RGB", (w, h), BG_DARK)
    draw = ImageDraw.Draw(img)

    step = max(48, w // 20)
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=(19, 28, 45), width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=(19, 28, 45), width=1)

    pad_x, pad_y = int(w * 0.12), int(h * 0.16)
    draw.rounded_rectangle(
        [pad_x, pad_y, w - pad_x, h - pad_y],
        radius=28,
        fill=PANEL_DARK,
        outline=(51, 65, 85),
        width=2,
    )
    draw.rectangle([pad_x + 48, pad_y, pad_x + 210, pad_y + 6], fill=CYAN)

    f_label = _load_font(int(h * 0.036), bold=True)
    draw.text((pad_x + 48, pad_y + int(h * 0.07)), "KEY METRIC", font=f_label, fill=AMBER)

    metric = str(scene.get("metric", "40%+"))
    f_metric = _load_font(int(h * 0.19), bold=True)
    bbox = draw.textbbox((0, 0), metric, font=f_metric)
    mw = bbox[2] - bbox[0]
    draw.text(((w - mw) // 2, int(h * 0.34)), metric, font=f_metric, fill=CYAN)

    sub = str(scene.get("subtext") or scene.get("headline") or "")
    f_sub = _load_font(int(h * 0.048), bold=False)
    wrapped = textwrap.wrap(sub, width=38)[:2]
    ty = int(h * 0.61)
    for line in wrapped:
        lb = draw.textbbox((0, 0), line, font=f_sub)
        lw = lb[2] - lb[0]
        draw.text(((w - lw) // 2, ty), line, font=f_sub, fill=TEXT_MAIN)
        ty += int(h * 0.068)

    img.save(out_path, "PNG")
    return out_path


def render_chart_card(scene: dict[str, Any], out_path: Path, size: tuple[int, int]) -> Path:
    """Create a sleek dark-mode matplotlib bar/trend chart for Tech & Finance."""
    w, h = size
    dpi = 100
    fig, ax = plt.subplots(figsize=(w / dpi, h / dpi), dpi=dpi)
    fig.patch.set_facecolor("#0B101C")
    ax.set_facecolor("#11192A")

    labels = scene.get("chart_labels") or ["2023", "2024", "2025", "2026"]
    values = scene.get("chart_values") or [30, 52, 74, 95]
    title = str(scene.get("chart_title") or scene.get("headline") or "Market Trend")

    palette = ["#334155", "#0284C7", "#0EA5E9", "#F59E0B"]
    colors = [palette[i % len(palette)] for i in range(len(values))]
    bars = ax.bar(labels, values, color=colors, width=0.55, edgecolor="none", zorder=3)

    ax.grid(axis="y", color="#1E293B", linestyle="--", linewidth=0.9, zorder=0)
    ax.set_title(title, color="#F1F5F9", fontsize=20, fontweight="bold", pad=22)
    ax.tick_params(colors="#CBD5E1", labelsize=13)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color("#334155")

    max_v = max(values) if values else 100
    ax.set_ylim(0, max_v * 1.22)
    for bar, v in zip(bars, values):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            v + max_v * 0.03,
            f"{v}",
            ha="center",
            va="bottom",
            color="#F8FAFC",
            fontsize=13,
            fontweight="bold",
        )

    plt.tight_layout(pad=3.2)
    fig.savefig(out_path, facecolor=fig.get_facecolor(), dpi=dpi)
    plt.close(fig)
    return out_path


def render_editorial_card(scene: dict[str, Any], out_path: Path, size: tuple[int, int]) -> Path:
    """Guaranteed local styled headline slide (dark-mode Tech/AI/Finance theme)."""
    w, h = size
    img = Image.new("RGB", (w, h), BG_DARK)
    draw = ImageDraw.Draw(img)

    # Subtle background grid
    step = max(56, w // 18)
    for x in range(0, w, step):
        draw.line([(x, 0), (x, h)], fill=(18, 26, 42), width=1)
    for y in range(0, h, step):
        draw.line([(0, y), (w, y)], fill=(18, 26, 42), width=1)

    draw.rectangle([0, 0, int(w * 0.015), h], fill=CYAN)
    draw.rounded_rectangle(
        [int(w * 0.09), int(h * 0.20), int(w * 0.91), int(h * 0.80)],
        radius=24,
        fill=PANEL_DARK,
        outline=(51, 65, 85),
        width=2,
    )

    f_tag = _load_font(int(h * 0.034), bold=True)
    sid = int(scene.get("id", 1))
    draw.text((int(w * 0.14), int(h * 0.28)), f"CHAPTER {sid:02d}  •  US / UK BRIEF", font=f_tag, fill=AMBER)

    title = str(scene.get("headline") or scene.get("narration", "")[:60])
    f_title = _load_font(int(h * 0.072), bold=True)
    lines = textwrap.wrap(title, width=28)[:3]
    ty = int(h * 0.37)
    for line in lines:
        draw.text((int(w * 0.14), ty), line, font=f_title, fill=TEXT_MAIN)
        ty += int(h * 0.095)

    # Bottom accent line
    draw.rectangle(
        [int(w * 0.14), int(h * 0.71), int(w * 0.32), int(h * 0.718)],
        fill=CYAN,
    )

    img.save(out_path, "PNG")
    return out_path


def _try_custom_image_api(
    prompt: str, url_template: str, out_path: Path, size: tuple[int, int]
) -> bool:
    """
    Optional configurable image endpoint set in config.json ("image_api_url").
    Supported placeholders: {prompt}, {width}, {height}.
    """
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
    """Optional local SD CLI command configured in config.json ("local_sd_command")."""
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
    project_dir: Path,
    cfg: dict[str, Any],
    log: LogFn | None = None,
    cancel_check: Callable[[], bool] | None = None,
) -> list[dict[str, Any]]:
    """
    Hybrid visual generator:
    - stat_card / chart -> instant local dark-mode graphic (Pillow / matplotlib)
    - image -> optional custom image_api_url -> optional local_sd_command -> local editorial card
    """
    def _log(msg: str) -> None:
        if log:
            log(msg)

    size = _parse_res(cfg.get("resolution", "1280x720"))
    mode = cfg.get("visual_mode", "hybrid")
    image_api_url = str(cfg.get("image_api_url", "")).strip()
    local_sd_cmd = str(cfg.get("local_sd_command", "")).strip()

    vis_dir = project_dir / "visuals"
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
            _log(f"Visual {sid}/{len(timed_scenes)}: dark-mode stat card")
            render_stat_card(scene, out_path, size)
        elif vtype == "chart":
            _log(f"Visual {sid}/{len(timed_scenes)}: dark-mode chart")
            render_chart_card(scene, out_path, size)
        else:
            ok = False
            if mode in ("hybrid", "api") and image_api_url:
                _log(f"Visual {sid}/{len(timed_scenes)}: fetching API image...")
                ok = _try_custom_image_api(prompt, image_api_url, out_path, size)
            if not ok and mode in ("hybrid", "local") and local_sd_cmd:
                _log(f"Visual {sid}/{len(timed_scenes)}: running local SD command...")
                ok = _try_local_sd(prompt, local_sd_cmd, out_path)
            if not ok:
                _log(f"Visual {sid}/{len(timed_scenes)}: dark-mode editorial slide")
                render_editorial_card(scene, out_path, size)

        enriched = dict(scene)
        enriched["image_path"] = str(out_path)
        result.append(enriched)
    return result
