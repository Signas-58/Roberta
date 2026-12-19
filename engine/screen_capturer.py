"""Headless Multi-Route Screen Capture & Blueprint Sketch Pipeline for Roberta.

Captures live web routes (localhost dev servers or HTTPS URLs) via locally
installed Chrome/Edge headless mode and optionally pipes each screenshot
straight into `render_ui_sketch()` for Blueprint Scribble-Sketch wireframes.
"""

from __future__ import annotations

import ipaddress
from pathlib import Path
import re
import subprocess
import tempfile
from typing import Any
from urllib.parse import urlparse

from engine.manual_exporter import find_headless_browser
from engine.sketch_renderer import render_ui_sketch

LOCAL_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}
VIEWPORT_PRESETS = {
    "desktop": (1440, 900),
    "mobile": (390, 844),
}


def parse_viewport(viewport: str) -> tuple[int, int]:
    """Parse 'WIDTHxHEIGHT' or preset ('desktop' / 'mobile') into (width, height)."""
    key = viewport.strip().lower()
    if key in VIEWPORT_PRESETS:
        return VIEWPORT_PRESETS[key]
    match = re.fullmatch(r"(\d{3,4})x(\d{3,4})", key)
    if not match:
        raise ValueError(
            f"Invalid viewport '{viewport}'. Use 'desktop', 'mobile', or 'WIDTHxHEIGHT' (e.g., 1440x900)."
        )
    w, h = int(match.group(1)), int(match.group(2))
    if not (240 <= w <= 3840 and 240 <= h <= 2160):
        raise ValueError(f"Viewport dimensions out of supported range: {w}x{h}")
    return w, h


def validate_capture_url(raw_url: str, project_root: Path | None = None) -> str:
    """Validate URL to block SSRF against cloud metadata or arbitrary local files."""
    url = raw_url.strip()
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()

    if scheme == "file":
        if project_root is None:
            raise ValueError(f"Blocked file:// URL without project root: {url}")
        target = Path(parsed.path.lstrip("/") if parsed.path.startswith("/") and ":" in parsed.path else parsed.path).resolve()
        try:
            target.relative_to(Path(project_root).resolve())
        except ValueError as exc:
            raise ValueError(f"Blocked file:// URL outside project root: {url}") from exc
        return url

    if scheme == "http":
        if host not in LOCAL_LOOPBACK_HOSTS:
            raise ValueError(
                f"Plain http:// capture is restricted to localhost/127.0.0.1 for security; got '{host}'."
            )
        return url

    if scheme != "https" or not host:
        raise ValueError(f"Unsupported or missing URL scheme/host for capture: {url}")

    # Reject private, loopback, or cloud metadata IPs over https://
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified:
            raise ValueError(f"Blocked private/metadata IP URL: {url}")
    except ValueError as exc:
        if "Blocked private/metadata" in str(exc):
            raise

    return url


def _slug_for_url(url: str, index: int) -> str:
    parsed = urlparse(url)
    raw = f"{parsed.path or 'home'}".strip("/")
    if not raw:
        raw = "home"
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", raw).strip("-").lower()
    return f"{index + 1:02d}-{slug or 'route'}"


def capture_routes(
    urls: list[str],
    out_dir: Path,
    viewport: str = "1440x900",
    to_sketch: bool = False,
    title: str = "",
    project_root: Path | None = None,
) -> list[dict[str, Any]]:
    """Capture screenshots of one or more URLs and optionally render Blueprint sketches."""
    if not urls:
        raise ValueError("At least one URL is required.")

    browser = find_headless_browser()
    if not browser:
        raise RuntimeError(
            "Headless Chrome/Edge binary not found. Install Chrome/Edge or set ROBERTA_BROWSER_BIN."
        )

    w, h = parse_viewport(viewport)
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    for idx, raw_url in enumerate(urls):
        safe_url = validate_capture_url(raw_url, project_root=project_root)
        slug = _slug_for_url(safe_url, idx)
        raw_png = out_dir / f"{slug}.png"

        with tempfile.TemporaryDirectory(prefix="roberta_cap_") as profile_dir:
            cmd = [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                "--virtual-time-budget=2500",
                f"--window-size={w},{h}",
                f"--user-data-dir={profile_dir}",
                f"--screenshot={raw_png}",
                safe_url,
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
            if proc.returncode != 0 or not raw_png.exists() or raw_png.stat().st_size == 0:
                raise RuntimeError(
                    f"Failed to capture {safe_url} (exit {proc.returncode}): {proc.stderr.strip()}"
                )

        item: dict[str, Any] = {
            "url": safe_url,
            "viewport": f"{w}x{h}",
            "screenshot": str(raw_png),
            "sketch": None,
        }

        if to_sketch:
            sketch_png = out_dir / f"{slug}-sketch.png"
            route_label = urlparse(safe_url).path or "/"
            sketch_title = title.strip() or f"ROUTE WIREFRAME // {route_label}"
            render_ui_sketch(
                input_image=raw_png,
                output_path=sketch_png,
                title=sketch_title,
                subtitle=f"ROBERTA AUTO-CAPTURE ({w}x{h})",
            )
            item["sketch"] = str(sketch_png)

        results.append(item)

    return results
