"""Cross-Agent Rule Sync Engine for Roberta SE Toolkit.

Mirrors Roberta's lean constitution (`rules/AGENTS.md`) into agent-agnostic
project rule files (`AGENTS.md`, `.windsurfrules`, `CODEX.md`) so Antigravity,
Codex, Windsurf, and Cursor share identical engineering & safety rules.

On Windows without Developer Mode / Admin privileges, `os.symlink()` raises
`WinError 1314`; `sync_rules()` degrades automatically to a SHA-256 stamped
managed copy and supports `--check` freshness verification.
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
from typing import Any

TOOLKIT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE_RULE = TOOLKIT_ROOT / "rules" / "AGENTS.md"
DEFAULT_TARGETS = ("AGENTS.md", ".windsurfrules", "CODEX.md")

SYNC_STAMP_RE = re.compile(r"^<!--\s*AUTO-SYNCED BY ROBERTA[^>]*\|\s*sha256:([a-f0-9]+)\s*-->")


def _sha256_short(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def sync_rules(
    project_root: Path,
    targets: list[str] | tuple[str, ...] = DEFAULT_TARGETS,
    source_path: Path | None = None,
    check_only: bool = False,
) -> dict[str, Any]:
    """Sync or check Roberta's core rules across agent-agnostic files in project_root."""
    project_root = Path(project_root).resolve()
    src = (Path(source_path) if source_path else DEFAULT_SOURCE_RULE).resolve()
    if not src.exists():
        raise FileNotFoundError(f"Source rule file not found: {src}")

    src_text = src.read_text(encoding="utf-8")
    digest = _sha256_short(src_text)
    stamp = f"<!-- AUTO-SYNCED BY ROBERTA | sha256:{digest} -->"
    managed_body = f"{stamp}\n\n{src_text}"

    results: list[dict[str, Any]] = []
    all_in_sync = True

    for rel_name in targets:
        target = (project_root / rel_name).resolve()
        if check_only:
            if not target.exists() and not target.is_symlink():
                status = "MISSING"
                mode = "none"
                all_in_sync = False
            elif target.is_symlink():
                try:
                    resolved = target.resolve()
                    same = resolved == src or target.read_text(encoding="utf-8") == src_text
                    status = "IN_SYNC" if same else "STALE"
                except OSError:
                    status = "STALE"
                if status != "IN_SYNC":
                    all_in_sync = False
                mode = "symlink"
            else:
                cur = target.read_text(encoding="utf-8", errors="ignore")
                m = SYNC_STAMP_RE.match(cur)
                if m and m.group(1) == digest and cur == managed_body:
                    status = "IN_SYNC"
                else:
                    status = "STALE"
                    all_in_sync = False
                mode = "copy"

            results.append({"target": rel_name, "path": str(target), "mode": mode, "status": status})
            continue

        # Sync mode: attempt symlink first, fall back to managed copy on Windows WinError 1314
        if target.is_symlink() or target.exists():
            target.unlink()
        target.parent.mkdir(parents=True, exist_ok=True)

        mode = "symlink"
        try:
            os.symlink(src, target)
        except OSError:
            target.write_text(managed_body, encoding="utf-8")
            mode = "copy"

        results.append(
            {
                "target": rel_name,
                "path": str(target),
                "mode": mode,
                "status": "IN_SYNC",
            }
        )

    return {
        "project": project_root.name,
        "source": str(src),
        "sha256": digest,
        "in_sync": all_in_sync,
        "results": results,
    }
