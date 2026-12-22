"""Backwards-compatible facade for screen capture (consolidated into engine/capture_engine.py)."""

from __future__ import annotations

from engine.capture_engine import (
    capture_routes,
    parse_viewport,
    run_storyboard,
    validate_capture_url,
)

__all__ = [
    "capture_routes",
    "parse_viewport",
    "run_storyboard",
    "validate_capture_url",
]
