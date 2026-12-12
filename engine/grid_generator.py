"""Generate the Roberta Blueprint engineering grid canvas (1920x1080)."""

from __future__ import annotations

from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw


BASE_NAVY = (11, 25, 44)        # #0B192C
MINOR_GRID = (22, 46, 78)       # subtle minor lines
MAJOR_GRID = (30, 58, 95)       # #1E3A5F major grid lines
BORDER_CYAN = (64, 156, 200)    # subtle blueprint border accent


def generate_blueprint_grid(
    output_path: Path,
    width: int = 1920,
    height: int = 1080,
    minor_step: int = 24,
    major_step: int = 120,
) -> Path:
    """Create a deep-navy blueprint engineering grid canvas with subtle vignette."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Create radial vignette background around BASE_NAVY
    y_idx, x_idx = np.ogrid[:height, :width]
    cx, cy = width / 2.0, height / 2.0
    dist = np.sqrt(((x_idx - cx) / cx) ** 2 + ((y_idx - cy) / cy) ** 2)
    vignette = np.clip(1.08 - 0.24 * (dist ** 1.6), 0.78, 1.08)

    base = np.zeros((height, width, 3), dtype=np.uint8)
    for channel, val in enumerate(BASE_NAVY):
        base[:, :, channel] = np.clip(val * vignette, 0, 255).astype(np.uint8)

    img = Image.fromarray(base, mode="RGB")
    draw = ImageDraw.Draw(img)

    # Minor grid lines
    for x in range(0, width, minor_step):
        if x % major_step != 0:
            draw.line([(x, 0), (x, height)], fill=MINOR_GRID, width=1)
    for y in range(0, height, minor_step):
        if y % major_step != 0:
            draw.line([(0, y), (width, y)], fill=MINOR_GRID, width=1)

    # Major grid lines
    for x in range(0, width, major_step):
        draw.line([(x, 0), (x, height)], fill=MAJOR_GRID, width=1)
    for y in range(0, height, major_step):
        draw.line([(0, y), (width, y)], fill=MAJOR_GRID, width=1)

    # Subtle outer technical frame
    margin = 28
    draw.rectangle(
        [margin, margin, width - margin, height - margin],
        outline=BORDER_CYAN,
        width=2,
    )
    draw.rectangle(
        [margin + 6, margin + 6, width - margin - 6, height - margin - 6],
        outline=MAJOR_GRID,
        width=1,
    )

    img.save(output_path, format="PNG")
    return output_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    out = generate_blueprint_grid(root / "assets" / "blueprint-grid.png")
    print(f"Generated blueprint grid: {out}")
