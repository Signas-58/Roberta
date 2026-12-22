"""Blueprint Scribble-Sketch UI Renderer for Roberta SE Toolkit.

Converts real application screenshots into loose-ink white/cyan wireframes
mounted inside a hand-drawn browser frame on the #0B192C engineering grid,
with optional hand-drawn callout boxes, leader arrows, and technical labels.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import random
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TOOLKIT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_GRID = TOOLKIT_ROOT / "assets" / "blueprint-grid.png"

INK_WHITE = (242, 248, 255)
INK_CYAN = (0, 243, 255)
INK_SOFT_BLUE = (112, 196, 232)
FRAME_BG = (14, 34, 60)
PAPER_TINT = (232, 242, 252)


def _load_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/segoeuib.ttf" if bold else "C:/Windows/Fonts/segoeui.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _sketch_line(
    draw: ImageDraw.ImageDraw,
    p1: tuple[float, float],
    p2: tuple[float, float],
    color: tuple[int, int, int],
    width: int = 2,
    roughness: float = 1.6,
    rng: random.Random | None = None,
) -> None:
    """Draw a multi-stroke slightly jittered hand-drawn ink line."""
    rng = rng or random.Random(42)
    x1, y1 = p1
    x2, y2 = p2
    length = math.hypot(x2 - x1, y2 - y1)
    steps = max(4, int(length / 26))

    for stroke in range(2):
        pts: list[tuple[float, float]] = []
        jitter_scale = roughness * (1.0 if stroke == 0 else 0.65)
        for i in range(steps + 1):
            t = i / steps
            bx = x1 + (x2 - x1) * t
            by = y1 + (y2 - y1) * t
            # Less jitter at endpoints so corners still meet cleanly
            edge_damp = 0.4 if i in (0, steps) else 1.0
            jx = bx + rng.uniform(-jitter_scale, jitter_scale) * edge_damp
            jy = by + rng.uniform(-jitter_scale, jitter_scale) * edge_damp
            pts.append((jx, jy))
        draw.line(pts, fill=color, width=max(1, width - stroke))


def _sketch_rect(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    color: tuple[int, int, int],
    width: int = 2,
    roughness: float = 1.8,
    rng: random.Random | None = None,
) -> None:
    x1, y1, x2, y2 = box
    _sketch_line(draw, (x1, y1), (x2, y1), color, width, roughness, rng)
    _sketch_line(draw, (x2, y1), (x2, y2), color, width, roughness, rng)
    _sketch_line(draw, (x2, y2), (x1, y2), color, width, roughness, rng)
    _sketch_line(draw, (x1, y2), (x1, y1), color, width, roughness, rng)


def _sketch_arrow(
    draw: ImageDraw.ImageDraw,
    start: tuple[float, float],
    end: tuple[float, float],
    color: tuple[int, int, int],
    width: int = 2,
    rng: random.Random | None = None,
) -> None:
    _sketch_line(draw, start, end, color, width=width, roughness=1.5, rng=rng)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    head_len = 14
    for delta in (2.55, -2.55):
        hx = end[0] + head_len * math.cos(angle + delta)
        hy = end[1] + head_len * math.sin(angle + delta)
        _sketch_line(draw, end, (hx, hy), color, width=width, roughness=0.9, rng=rng)


def _screenshot_to_blueprint_wireframe(
    img_bgr: np.ndarray,
    target_w: int,
    target_h: int,
) -> Image.Image:
    """Convert a BGR screenshot into a crisp blueprint ink wireframe image."""
    resized = cv2.resize(img_bgr, (target_w, target_h), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY)

    # Bilateral filter preserves UI edges while flattening photographic noise
    smooth = cv2.bilateralFilter(gray, d=7, sigmaColor=55, sigmaSpace=55)

    # Combine adaptive threshold (structural blocks) + Canny (sharp UI outlines)
    edges_canny = cv2.Canny(smooth, 35, 115)
    edges_adapt = cv2.adaptiveThreshold(
        smooth,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY_INV,
        15,
        6,
    )
    combined = cv2.bitwise_or(edges_canny, cv2.bitwise_and(edges_adapt, cv2.dilate(edges_canny, np.ones((3, 3), np.uint8))))

    # Subtle pencil-sketch shading layer from inverted blurred luminance
    inv = 255 - smooth
    blur = cv2.GaussianBlur(inv, (21, 21), 0)
    sketch_shade = cv2.divide(smooth, 255 - blur + 1, scale=256)

    # Compose onto blueprint paper-dark surface with crisp white/cyan ink
    canvas = np.zeros((target_h, target_w, 3), dtype=np.uint8)
    # Faint blueprint navy base with subtle structural fill from original luminance
    lum_norm = (sketch_shade.astype(np.float32) / 255.0)
    canvas[:, :, 0] = np.clip(14 + lum_norm * 26, 0, 255).astype(np.uint8)
    canvas[:, :, 1] = np.clip(36 + lum_norm * 46, 0, 255).astype(np.uint8)
    canvas[:, :, 2] = np.clip(64 + lum_norm * 66, 0, 255).astype(np.uint8)

    # Draw primary ink edges in crisp white and secondary edges in cyan
    dilated = cv2.dilate(combined, np.ones((2, 2), np.uint8), iterations=1)
    edge_mask = dilated > 40
    strong_mask = edges_canny > 90

    canvas[edge_mask] = INK_SOFT_BLUE
    canvas[strong_mask] = INK_WHITE

    return Image.fromarray(canvas, mode="RGB")


def render_ui_sketch(
    input_image: Path,
    output_path: Path,
    title: str = "UI BLUEPRINT WIREFRAME",
    subtitle: str = "ROBERTA SCRIBBLE-SKETCH RENDER",
    callouts: list[dict[str, Any]] | None = None,
    grid_path: Path | None = None,
) -> Path:
    """Render a UI screenshot onto the blueprint grid as an annotated ink wireframe."""
    input_image = Path(input_image).resolve()
    output_path = Path(output_path).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    grid_file = Path(grid_path) if grid_path else DEFAULT_GRID
    if not grid_file.exists():
        from engine.grid_generator import generate_blueprint_grid
        generate_blueprint_grid(grid_file)

    canvas = Image.open(grid_file).convert("RGB")
    cw, ch = canvas.size
    draw = ImageDraw.Draw(canvas)
    rng = random.Random(108)

    # Header block
    title_font = _load_font(34, bold=True)
    sub_font = _load_font(18, bold=False)
    label_font = _load_font(19, bold=True)

    draw.text((64, 52), title.upper(), fill=INK_WHITE, font=title_font)
    draw.text((64, 96), subtitle.upper(), fill=INK_CYAN, font=sub_font)
    _sketch_line(draw, (64, 128), (cw - 64, 128), INK_SOFT_BLUE, width=2, roughness=1.4, rng=rng)

    # Load input screenshot via OpenCV (Windows Unicode-safe via fromfile)
    raw_bytes = np.fromfile(str(input_image), dtype=np.uint8)
    img_bgr = cv2.imdecode(raw_bytes, cv2.IMREAD_COLOR)
    if img_bgr is None:
        raise ValueError(f"Could not read image file: {input_image}")

    src_h, src_w = img_bgr.shape[:2]

    # Fit screenshot inside central blueprint window frame
    max_w = int(cw * 0.72)
    max_h = int(ch * 0.68)
    scale = min(max_w / src_w, max_h / src_h)
    wire_w = max(200, int(src_w * scale))
    wire_h = max(140, int(src_h * scale))

    frame_top_bar = 38
    frame_x = (cw - wire_w) // 2
    frame_y = 165 + (max_h - wire_h) // 2

    # Browser/window chrome background
    draw.rectangle(
        [frame_x, frame_y - frame_top_bar, frame_x + wire_w, frame_y + wire_h],
        fill=FRAME_BG,
    )

    wireframe = _screenshot_to_blueprint_wireframe(img_bgr, wire_w, wire_h)
    canvas.paste(wireframe, (frame_x, frame_y))

    # Hand-drawn browser frame & window dots
    _sketch_rect(
        draw,
        (frame_x, frame_y - frame_top_bar, frame_x + wire_w, frame_y + wire_h),
        INK_WHITE,
        width=3,
        roughness=2.0,
        rng=rng,
    )
    _sketch_line(
        draw,
        (frame_x, frame_y),
        (frame_x + wire_w, frame_y),
        INK_SOFT_BLUE,
        width=2,
        roughness=1.5,
        rng=rng,
    )
    for idx in range(3):
        cx = frame_x + 22 + idx * 20
        cy = frame_y - frame_top_bar // 2
        draw.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], outline=INK_CYAN if idx == 0 else INK_WHITE, width=2)
    draw.text((frame_x + 92, frame_y - frame_top_bar + 10), input_image.name, fill=INK_SOFT_BLUE, font=sub_font)

    # Dimension tick marks (architectural blueprint feel)
    dim_y = frame_y - frame_top_bar - 18
    _sketch_line(draw, (frame_x, dim_y), (frame_x + wire_w, dim_y), INK_SOFT_BLUE, width=1, roughness=0.9, rng=rng)
    draw.line([(frame_x, dim_y - 6), (frame_x, dim_y + 6)], fill=INK_SOFT_BLUE, width=1)
    draw.line([(frame_x + wire_w, dim_y - 6), (frame_x + wire_w, dim_y + 6)], fill=INK_SOFT_BLUE, width=1)

    # Render optional callout boxes (normalized 0..1 or CSS/pixel coords relative to screenshot)
    callouts = callouts or []
    badge_font = _load_font(16, bold=True)
    used_left_ys: list[int] = []
    used_right_ys: list[int] = []

    def _next_free_y(desired_y: int, used_ys: list[int], min_gap: int = 40) -> int:
        y = max(156, min(ch - 92, desired_y))
        while any(abs(y - u) < min_gap for u in used_ys):
            y += min_gap
            if y > ch - 92:
                y = max(156, desired_y - min_gap)
                while any(abs(y - u) < min_gap for u in used_ys) and y > 156:
                    y -= min_gap
                break
        used_ys.append(y)
        return y

    for i, c in enumerate(callouts):
        num = int(c.get("number", i + 1))
        label = str(c.get("label", f"COMPONENT {num}")).upper()
        rx = float(c.get("x", 0.1))
        ry = float(c.get("y", 0.1))
        rw = float(c.get("w", 0.25))
        rh = float(c.get("h", 0.15))
        units = str(c.get("units", "")).lower()
        dsf = float(c.get("device_scale_factor", 1.0))

        is_normalized = units == "norm" or (
            units != "css" and units != "px" and rx <= 1.0 and ry <= 1.0 and rw <= 1.0 and rh <= 1.0
        )

        if is_normalized:
            bx1 = int(frame_x + rx * wire_w)
            by1 = int(frame_y + ry * wire_h)
            bx2 = int(bx1 + rw * wire_w)
            by2 = int(by1 + rh * wire_h)
        else:
            coord_scale = (dsf * scale) if units == "css" else scale
            bx1 = int(frame_x + rx * coord_scale)
            by1 = int(frame_y + ry * coord_scale)
            bx2 = int(bx1 + rw * coord_scale)
            by2 = int(by1 + rh * coord_scale)

        # Clamp highlight box cleanly inside wireframe bounds
        bx1 = max(frame_x + 2, min(frame_x + wire_w - 6, bx1))
        by1 = max(frame_y + 2, min(frame_y + wire_h - 6, by1))
        bx2 = max(bx1 + 4, min(frame_x + wire_w - 2, bx2))
        by2 = max(by1 + 4, min(frame_y + wire_h - 2, by2))

        _sketch_rect(draw, (bx1, by1, bx2, by2), INK_CYAN, width=2, roughness=1.7, rng=rng)

        # Draw circular numbered badge at top-left corner of the highlight box
        badge_r = 12
        badge_cx = max(frame_x + badge_r, bx1)
        badge_cy = max(frame_y + badge_r, by1)
        draw.ellipse(
            [badge_cx - badge_r, badge_cy - badge_r, badge_cx + badge_r, badge_cy + badge_r],
            fill=INK_CYAN,
            outline=INK_WHITE,
            width=2,
        )
        draw.text((badge_cx, badge_cy), str(num), fill=(11, 25, 44), font=badge_font, anchor="mm")

        # Place numbered badge + label in left or right margin without collisions
        place_left = (bx1 + bx2) / 2 < cw / 2
        short_label = label if len(label) <= 22 else f"{label[:20]}.."
        if place_left:
            lx = 48
            ly = _next_free_y(by1, used_left_ys)
            m_cx, m_cy = lx + 12, ly + 12
            anchor = (min(frame_x - 10, lx + 38 + len(short_label) * 11), ly + 12)
            target = (bx1 - 4, (by1 + by2) // 2)
        else:
            lx = frame_x + wire_w + 36
            ly = _next_free_y(by1, used_right_ys)
            m_cx, m_cy = lx + 12, ly + 12
            anchor = (lx - 6, ly + 12)
            target = (bx2 + 4, (by1 + by2) // 2)

        draw.ellipse(
            [m_cx - badge_r, m_cy - badge_r, m_cx + badge_r, m_cy + badge_r],
            fill=FRAME_BG,
            outline=INK_CYAN,
            width=2,
        )
        draw.text((m_cx, m_cy), str(num), fill=INK_CYAN, font=badge_font, anchor="mm")
        draw.text((lx + 30, ly + 2), short_label, fill=INK_WHITE, font=label_font)
        _sketch_arrow(draw, anchor, target, INK_CYAN, width=2, rng=rng)

    # Footer stamp
    draw.text(
        (64, ch - 56),
        "ROBERTA SE TOOLKIT // BLUEPRINT SCRIBBLE-SKETCH ENGINE",
        fill=INK_SOFT_BLUE,
        font=sub_font,
    )

    canvas.save(output_path, format="PNG")
    return output_path


def load_callouts_file(callouts_path: Path | None) -> list[dict[str, Any]]:
    if not callouts_path:
        return []
    data = json.loads(Path(callouts_path).read_text(encoding="utf-8"))
    if not isinstance(data, list):
        raise ValueError("Callouts JSON must be a list of {label, x, y, w, h} objects.")
    return data
