"""Backwards-compatible facade for manual export (consolidated into engine/manual_builder.py)."""

from __future__ import annotations

from engine.manual_builder import (
    compile_html_to_pdf,
    export_manual,
    find_headless_browser,
    markdown_to_html_body,
    sync_manual,
    wrap_blueprint_html,
)

__all__ = [
    "compile_html_to_pdf",
    "export_manual",
    "find_headless_browser",
    "markdown_to_html_body",
    "sync_manual",
    "wrap_blueprint_html",
]
