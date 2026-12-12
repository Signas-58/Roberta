"""Architecture Drift & Secret-Leakage Auditor for Roberta SE Toolkit."""

from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from engine.pattern_learner import IGNORED_DIRS, scan_repository

# High-confidence secret patterns (reports location & rule name only — NEVER raw secret text)
SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("GitHub Personal Access Token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b")),
    ("OpenAI / Anthropic API Key", re.compile(r"\bsk-[A-Za-z0-9_-]{20,}\b")),
    ("AWS Access Key ID", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b")),
    ("Private Key Header", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
    (
        "Hardcoded Secret Assignment",
        re.compile(r"""(?i)\b(?:api_key|secret_key|private_key|auth_token)\s*[:=]\s*["'][A-Za-z0-9_\-./+=]{16,}["']"""),
    ),
]

SCANNABLE_EXTS = {
    ".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs",
    ".json", ".yaml", ".yml", ".toml", ".md", ".html", ".css", ".sh", ".ps1",
}


def _scan_secrets(project_root: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for path in project_root.rglob("*"):
        if any(part in IGNORED_DIRS for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in SCANNABLE_EXTS:
            continue
        # Skip auditor's own regex definitions file
        if path.name == "drift_auditor.py":
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue

        for line_no, line in enumerate(lines, start=1):
            for rule_name, pattern in SECRET_PATTERNS:
                if pattern.search(line):
                    findings.append(
                        {
                            "file": path.relative_to(project_root).as_posix(),
                            "line": line_no,
                            "rule": rule_name,
                        }
                    )
    return findings


def audit_project(project_root: Path) -> dict[str, Any]:
    """Compare actual repository layout & dependencies against `.se-context/ARCHITECTURE.md`."""
    project_root = Path(project_root).resolve()
    arch_file = project_root / ".se-context" / "ARCHITECTURE.md"

    profile = scan_repository(project_root)
    arch_text = arch_file.read_text(encoding="utf-8") if arch_file.exists() else ""

    undocumented_dirs: list[str] = []
    for d in profile["top_level_dirs"]:
        if d.startswith(".") or d in {"docs", "assets", "tests"}:
            continue
        if arch_text and d not in arch_text:
            undocumented_dirs.append(d)

    undocumented_routes: list[str] = []
    for route in profile["api_routes"]:
        if arch_text and route not in arch_text and Path(route).stem not in arch_text:
            undocumented_routes.append(route)

    secret_findings = _scan_secrets(project_root)

    status = "PASS"
    if secret_findings:
        status = "FAIL"
    elif not arch_file.exists() or undocumented_dirs or undocumented_routes:
        status = "WARN"

    return {
        "project": project_root.name,
        "status": status,
        "has_architecture_md": arch_file.exists(),
        "stacks": profile["stacks"],
        "undocumented_dirs": undocumented_dirs,
        "undocumented_routes": undocumented_routes,
        "secret_findings": secret_findings,
    }


def format_audit_report(result: dict[str, Any]) -> str:
    lines = [
        f"=== Roberta Architecture Drift Audit: {result['project']} ===",
        f"Status: {result['status']}",
        f"ARCHITECTURE.md present: {result['has_architecture_md']}",
        f"Detected stacks: {', '.join(result['stacks']) or 'Unknown'}",
    ]
    if result["undocumented_dirs"]:
        lines.append("Undocumented top-level directories:")
        for d in result["undocumented_dirs"]:
            lines.append(f"  - {d}/")
    if result["undocumented_routes"]:
        lines.append("Undocumented API routes:")
        for r in result["undocumented_routes"]:
            lines.append(f"  - {r}")
    if result["secret_findings"]:
        lines.append("CRITICAL — Potential hardcoded secrets detected:")
        for f in result["secret_findings"]:
            lines.append(f"  ! {f['file']}:{f['line']} ({f['rule']})")
    else:
        lines.append("Secret scan: 0 potential hardcoded secrets found.")
    return "\n".join(lines)


if __name__ == "__main__":
    import sys

    target = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    res = audit_project(target)
    print(format_audit_report(res))
    if "--json" in sys.argv:
        print(json.dumps(res, indent=2))
