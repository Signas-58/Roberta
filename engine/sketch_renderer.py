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
import zlib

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
    """Convert a BGR screenshot into a 100%-readable Blueprint Duotone render without blurring text."""
    interp = cv2.INTER_LANCZOS4 if target_w <= img_bgr.shape[1] else cv2.INTER_CUBIC
    resized = cv2.resize(img_bgr, (target_w, target_h), interpolation=interp)
    gray = cv2.cvtColor(resized, cv2.COLOR_BGR2GRAY).astype(np.float32)

    # Use median luminance so a bright open modal on a dark page doesn't invert page polarity
    median_lum = float(np.median(gray))
    base_lum = (255.0 - gray) if median_lum > 140.0 else gray

    # Micro unsharp clarity for small 10-14px UI fonts (preserves glyphs cleanly without thick edge dilation)
    blur_small = cv2.GaussianBlur(base_lum, (0, 0), sigmaX=0.8)
    sharp_lum = np.clip(base_lum + 0.35 * (base_lum - blur_small), 0.0, 255.0)
    t_raw = sharp_lum / 255.0

    # Midtone/gamma lift so muted secondary text (placeholders, sub-labels) stays legible on #0D213D
    t_lifted = np.where(
        t_raw <= 0.09,
        t_raw * 0.72,
        np.power(np.clip((t_raw - 0.05) / 0.95, 0.0, 1.0), 0.64),
    )

    # Subtle color-saturation cue to let UI accents tilt cleanly toward vibrant Blueprint cyan
    chroma = np.max(resized, axis=2).astype(np.float32) - np.min(resized, axis=2).astype(np.float32)
    accent = np.clip((chroma - 28.0) / 160.0, 0.0, 1.0)
    mid_tint = 4.0 * t_lifted * (1.0 - t_lifted)

    # Deep Blueprint Navy (13, 33, 61) -> Slate Blueprint Midtones -> Crisp Legible Ice-White (244, 250, 255)
    r_ch = 13.0 + t_lifted * 231.0 - accent * 22.0 * (1.0 - t_lifted * 0.5)
    g_ch = 33.0 + t_lifted * 217.0 + mid_tint * 14.0 + accent * 18.0
    b_ch = 61.0 + t_lifted * 194.0 + mid_tint * 26.0 + accent * 24.0

    # Faint 24px architectural grid blended ONLY into flat dark background regions (never across text)
    bg_weight = 1.0 - np.clip(t_raw / 0.22, 0.0, 1.0)
    grid_mask = np.zeros((target_h, target_w), dtype=np.float32)
    grid_mask[::24, :] = 1.0
    grid_mask[:, ::24] = 1.0
    grid_mask[::120, :] = 1.35
    grid_mask[:, ::120] = 1.35
    grid_delta = grid_mask * bg_weight * 0.11

    r_ch = np.clip(r_ch + grid_delta * 75.0, 0.0, 255.0)
    g_ch = np.clip(g_ch + grid_delta * 135.0, 0.0, 255.0)
    b_ch = np.clip(b_ch + grid_delta * 210.0, 0.0, 255.0)

    canvas = np.stack([r_ch, g_ch, b_ch], axis=2).astype(np.uint8)
    return Image.fromarray(canvas, mode="RGB")


def _rgb_to_bgr(rgb: tuple[int, int, int]) -> tuple[int, int, int]:
    return (rgb[2], rgb[1], rgb[0])


def _clamp_pt(
    x: float,
    y: float,
    bounds: tuple[int, int, int, int],
) -> tuple[int, int]:
    min_x, min_y, max_x, max_y = bounds
    return int(round(max(min_x, min(max_x, x)))), int(round(max(min_y, min(max_y, y))))


def _draw_loose_rounded_cv2(
    bgr: np.ndarray,
    box: tuple[int, int, int, int],
    bounds: tuple[int, int, int, int],
    color_rgb: tuple[int, int, int],
    rng: random.Random,
) -> tuple[int, int, int, int]:
    """Draw a loose, hand-sketched rounded frame around wide/large targets using LINE_AA."""
    bx1, by1, bx2, by2 = box
    pad_x, pad_y = 8, 6
    x1, y1 = _clamp_pt(bx1 - pad_x, by1 - pad_y, bounds)
    x2, y2 = _clamp_pt(bx2 + pad_x, by2 + pad_y, bounds)
    w, h = max(12, x2 - x1), max(12, y2 - y1)
    cr = min(14, w // 4, h // 4)

    # Rounded perimeter control points
    corners = [
        (x1 + cr, y1), (x2 - cr, y1), (x2, y1 + cr), (x2, y2 - cr),
        (x2 - cr, y2), (x1 + cr, y2), (x1, y2 - cr), (x1, y1 + cr), (x1 + cr, y1),
    ]
    bgr_col = _rgb_to_bgr(color_rgb)
    bgr_soft = _rgb_to_bgr(INK_SOFT_BLUE)

    for stroke in range(2):
        pts: list[list[int]] = []
        amp = 1.6 if stroke == 0 else 1.0
        for seg_idx in range(len(corners) - 1):
            ax, ay = corners[seg_idx]
            bx, by = corners[seg_idx + 1]
            sub = max(3, int(math.hypot(bx - ax, by - ay) / 22))
            for k in range(sub):
                t = k / sub
                px, py = _clamp_pt(
                    ax + (bx - ax) * t + rng.uniform(-amp, amp),
                    ay + (by - ay) * t + rng.uniform(-amp, amp),
                    bounds,
                )
                pts.append([px, py])
        pts.append(list(_clamp_pt(corners[-1][0] + rng.uniform(-amp, amp), corners[-1][1] + rng.uniform(-amp, amp), bounds)))
        arr = np.array(pts, dtype=np.int32).reshape((-1, 1, 2))
        cv2.polylines(
            bgr,
            [arr],
            isClosed=False,
            color=bgr_col if stroke == 0 else bgr_soft,
            thickness=2 if stroke == 0 else 1,
            lineType=cv2.LINE_AA,
        )
    return x1, y1, x2, y2


def _draw_doodle_circle_cv2(
    bgr: np.ndarray,
    box: tuple[int, int, int, int],
    bounds: tuple[int, int, int, int],
    color_rgb: tuple[int, int, int],
    rng: random.Random,
) -> tuple[int, int, int, int]:
    """Draw overlapping hand-sketched doodle oval loops padded cleanly outside text glyphs."""
    bx1, by1, bx2, by2 = box
    bw = max(8.0, float(bx2 - bx1))
    bh = max(8.0, float(by2 - by1))
    cx = (bx1 + bx2) * 0.5
    cy = (by1 + by2) * 0.5
    rx = max(22.0, 0.58 * bw + 8.0)
    ry = max(16.0, 0.65 * bh + 6.0)
    tilt = rng.uniform(-0.045, 0.045)
    cos_t, sin_t = math.cos(tilt), math.sin(tilt)

    bgr_col = _rgb_to_bgr(color_rgb)
    bgr_soft = _rgb_to_bgr(INK_SOFT_BLUE)

    all_xs: list[int] = []
    all_ys: list[int] = []
    for stroke in range(2):
        pts: list[list[int]] = []
        steps = 64
        t_start = 0.0 if stroke == 0 else 0.18
        t_end = (2.26 * math.pi) if stroke == 0 else (2.06 * math.pi)
        p1, p2 = rng.uniform(0, 6.28), rng.uniform(0, 6.28)
        scale_r = 1.0 if stroke == 0 else 1.03
        for idx in range(steps + 1):
            theta = t_start + (t_end - t_start) * (idx / steps)
            wobble = 1.0 + 0.032 * math.sin(3.0 * theta + p1) + 0.022 * math.cos(2.0 * theta + p2)
            ex = rx * scale_r * wobble * math.cos(theta) + rng.uniform(-0.7, 0.7)
            ey = ry * (1.0 if stroke == 0 else 0.97) * wobble * math.sin(theta) + rng.uniform(-0.7, 0.7)
            px = cx + ex * cos_t - ey * sin_t
            py = cy + ex * sin_t + ey * cos_t
            cpx, cpy = _clamp_pt(px, py, bounds)
            pts.append([cpx, cpy])
            all_xs.append(cpx)
            all_ys.append(cpy)

        arr = np.array(pts, dtype=np.int32).reshape((-1, 1, 2))
        cv2.polylines(
            bgr,
            [arr],
            isClosed=False,
            color=bgr_col if stroke == 0 else bgr_soft,
            thickness=2 if stroke == 0 else 1,
            lineType=cv2.LINE_AA,
        )

    return min(all_xs), min(all_ys), max(all_xs), max(all_ys)


def _draw_curved_arrow_cv2(
    bgr: np.ndarray,
    start: tuple[float, float],
    end: tuple[float, float],
    color_rgb: tuple[int, int, int],
    rng: random.Random,
) -> None:
    """Draw a smooth anti-aliased quadratic Bezier ink arrow to the circled target."""
    ax, ay = start
    tx, ty = end
    curve_dir = -1.0 if ay >= ty else 1.0
    curve_amp = max(14.0, min(32.0, abs(tx - ax) * 0.14))
    ctrl_x = (ax + tx) * 0.5
    ctrl_y = (ay + ty) * 0.5 + curve_dir * curve_amp + rng.uniform(-4.0, 4.0)

    pts: list[list[int]] = []
    steps = 28
    for i in range(steps + 1):
        t = i / steps
        mt = 1.0 - t
        px = mt * mt * ax + 2.0 * mt * t * ctrl_x + t * t * tx + rng.uniform(-0.4, 0.4)
        py = mt * mt * ay + 2.0 * mt * t * ctrl_y + t * t * ty + rng.uniform(-0.4, 0.4)
        pts.append([int(round(px)), int(round(py))])

    arr = np.array(pts, dtype=np.int32).reshape((-1, 1, 2))
    bgr_col = _rgb_to_bgr(color_rgb)
    cv2.polylines(bgr, [arr], isClosed=False, color=bgr_col, thickness=2, lineType=cv2.LINE_AA)

    tail_x, tail_y = pts[-4]
    head_x, head_y = pts[-1]
    angle = math.atan2(head_y - tail_y, head_x - tail_x)
    head_len = 13.0
    for delta in (2.6, -2.6):
        hx = int(round(head_x + head_len * math.cos(angle + delta)))
        hy = int(round(head_y + head_len * math.sin(angle + delta)))
        cv2.line(bgr, (head_x, head_y), (hx, hy), color=bgr_col, thickness=2, lineType=cv2.LINE_AA)


def render_ui_sketch(
    input_image: Path,
    output_path: Path,
    title: str = "UI BLUEPRINT WIREFRAME",
    subtitle: str = "ROBERTA SCRIBBLE-SKETCH RENDER",
    callouts: list[dict[str, Any]] | None = None,
    grid_path: Path | None = None,
) -> Path:
    """Render a readable Blueprint Duotone screenshot with doodle circles and curved ink arrows."""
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
    frame_seed = zlib.crc32(f"{title}|{subtitle}".encode("utf-8"))
    rng = random.Random(frame_seed)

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

    # Render optional callout highlights (seeded doodle ovals/frames + anti-aliased Bezier ink arrows)
    callouts = callouts or []
    badge_font = _load_font(16, bold=True)
    used_left_ys: list[int] = []
    used_right_ys: list[int] = []
    wire_bounds = (frame_x + 3, frame_y + 3, frame_x + wire_w - 3, frame_y + wire_h - 3)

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

    # Precompute clamped pixel callout coordinates & margin placements
    prepared: list[dict[str, Any]] = []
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

        bx1 = max(frame_x + 4, min(frame_x + wire_w - 8, bx1))
        by1 = max(frame_y + 4, min(frame_y + wire_h - 8, by1))
        bx2 = max(bx1 + 6, min(frame_x + wire_w - 4, bx2))
        by2 = max(by1 + 6, min(frame_y + wire_h - 4, by2))

        c_seed = zlib.crc32(f"{title}|{i}:{num}:{bx1},{by1},{bx2},{by2}".encode("utf-8"))
        c_rng = random.Random(c_seed)

        box_w = bx2 - bx1
        box_h = by2 - by1
        explicit_style = str(c.get("style", "")).lower()
        use_loose_frame = (
            explicit_style == "rect"
            or (box_w > 0.72 * wire_w and box_h > 0.60 * wire_h)
            or (box_h > 0 and (box_w / box_h) > 4.5)
        )
        prepared.append(
            {
                "num": num,
                "label": label,
                "box": (bx1, by1, bx2, by2),
                "loose_frame": use_loose_frame,
                "rng": c_rng,
            }
        )

    # Draw smooth anti-aliased doodle loops / loose frames + curved Bezier arrows via OpenCV
    if prepared:
        canvas_bgr = cv2.cvtColor(np.array(canvas), cv2.COLOR_RGB2BGR)
        for item in prepared:
            bx1, by1, bx2, by2 = item["box"]
            c_rng = item["rng"]
            if item["loose_frame"]:
                d_box = _draw_loose_rounded_cv2(canvas_bgr, item["box"], wire_bounds, INK_CYAN, c_rng)
            else:
                d_box = _draw_doodle_circle_cv2(canvas_bgr, item["box"], wire_bounds, INK_CYAN, c_rng)
            item["doodle_box"] = d_box

            place_left = (bx1 + bx2) / 2 < cw / 2
            short_label = item["label"] if len(item["label"]) <= 22 else f"{item['label'][:20]}.."
            if place_left:
                lx = 48
                ly = _next_free_y(by1, used_left_ys)
                anchor = (min(frame_x - 10, lx + 38 + len(short_label) * 11), ly + 12)
                target = (max(frame_x, d_box[0] - 4), (d_box[1] + d_box[3]) // 2)
            else:
                lx = frame_x + wire_w + 36
                ly = _next_free_y(by1, used_right_ys)
                anchor = (lx - 6, ly + 12)
                target = (min(frame_x + wire_w, d_box[2] + 4), (d_box[1] + d_box[3]) // 2)

            item["place"] = (lx, ly, short_label)
            _draw_curved_arrow_cv2(canvas_bgr, anchor, target, INK_CYAN, c_rng)

        canvas = Image.fromarray(cv2.cvtColor(canvas_bgr, cv2.COLOR_BGR2RGB), mode="RGB")
        draw = ImageDraw.Draw(canvas)

        # Render crisp numbered badges & margin labels on top
        badge_r = 12
        for item in prepared:
            num = item["num"]
            dx1, dy1, dx2, dy2 = item["doodle_box"]
            lx, ly, short_label = item["place"]

            badge_cx = max(frame_x + badge_r, min(frame_x + wire_w - badge_r, dx1 + badge_r // 2))
            badge_cy = max(frame_y + badge_r, min(frame_y + wire_h - badge_r, dy1 + badge_r // 2))
            draw.ellipse(
                [badge_cx - badge_r, badge_cy - badge_r, badge_cx + badge_r, badge_cy + badge_r],
                fill=INK_CYAN,
                outline=INK_WHITE,
                width=2,
            )
            draw.text((badge_cx, badge_cy), str(num), fill=(11, 25, 44), font=badge_font, anchor="mm")

            m_cx, m_cy = lx + 12, ly + 12
            draw.ellipse(
                [m_cx - badge_r, m_cy - badge_r, m_cx + badge_r, m_cy + badge_r],
                fill=FRAME_BG,
                outline=INK_CYAN,
                width=2,
            )
            draw.text((m_cx, m_cy), str(num), fill=INK_CYAN, font=badge_font, anchor="mm")
            draw.text((lx + 30, ly + 2), short_label, fill=INK_WHITE, font=label_font)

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
