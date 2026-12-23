"""Antigravity Lifecycle Hook Handler for Roberta SE Toolkit.

Handles two native Antigravity events:
  1. PreToolUse (run_command): Gates `git push` when code changed without updating
     README.md & Semantic Version (MAJOR.MINOR.PATCH).
  2. Stop: Watches for substantive repo changes at the end of a turn and prompts
     Antigravity (at most once per turn via `continuationActive`) to check and
     update README.md, SemVer, and .se-context/ docs.

Strictly emits valid protojson on stdout and fails open on non-git folders.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import sys

# Ensure Roberta's source engine is importable even when running from ~/.gemini/config/plugins/roberta/
ROBERTA_SOURCE = Path(r"C:\Workspace\Roberta")
if str(ROBERTA_SOURCE) not in sys.path:
    sys.path.insert(0, str(ROBERTA_SOURCE))

from engine.version_manager import check_readme_sync

GIT_PUSH_RE = re.compile(r"(?i)\bgit\s+push\b")
DESTRUCTIVE_CMD_RE = re.compile(
    r"(?i)(?:"
    r"\brm\s+-[a-z]*r[a-z]*f\b"
    r"|\brm\s+-[a-z]*f[a-z]*r\b"
    r"|\bgit\s+push\b[^\n]*(?:--force\b|--force-with-lease\b|\s-f\b)"
    r"|\bgit\s+reset\s+--hard\b"
    r"|\bDROP\s+(?:TABLE|DATABASE|SCHEMA)\b"
    r"|\bTRUNCATE\s+TABLE\b"
    r"|\bprisma\s+migrate\s+reset\b"
    r")"
)


def handle_pre_tool_use(payload: dict) -> dict:
    tool_call = payload.get("toolCall") or {}
    if tool_call.get("name") != "run_command":
        return {}

    args = tool_call.get("args") or {}
    cmd_line = str(args.get("CommandLine") or args.get("commandLine") or "")

    if DESTRUCTIVE_CMD_RE.search(cmd_line):
        return {
            "decision": "force_ask",
            "reason": (
                "Roberta Safety Guardrail (06-ai-safety-guardrails): High-blast-radius destructive command detected "
                "(e.g., force-push, recursive delete, hard reset, or destructive DB operation). "
                "Explicit user confirmation is required before execution."
            ),
        }

    if not GIT_PUSH_RE.search(cmd_line):
        return {}

    cwd = payload.get("cwd") or (payload.get("workspacePaths") or [""])[0]
    if not cwd or not Path(cwd).exists():
        return {}

    status = check_readme_sync(Path(cwd), include_unpushed=True)
    if not status["needs_update"]:
        return {}

    bump = status["suggested_bump"]
    files_preview = ", ".join(status["changed_code_files"][:4])
    sb_note = ""
    if status.get("storyboard_needs_sync"):
        sb_note = " New UI/API/CLI files were added without refreshing `.se-context/manual-storyboard.json` — consider running `manual --sync` too."
    elif status.get("abstract_needs_sync"):
        sb_note = " Storyboard or manual docs exist without synced `README.md` Abstract markers — run `manual --sync`."
    return {
        "decision": "deny",
        "reason": (
            f"Roberta Pre-Push Gate: {status['reason']} ({files_preview}).{sb_note} "
            f"Before pushing to GitHub, update README.md and bump the Semantic Version (MAJOR.MINOR.PATCH) — "
            f"e.g. run `C:\\Workspace\\Roberta\\.venv\\Scripts\\python.exe C:\\Workspace\\Roberta\\bin\\roberta_cli.py "
            f"release --bump {bump} --summary \"<summary>\"`, commit the update, and then push."
        ),
    }


def handle_stop(payload: dict) -> dict:
    # Prevent infinite loops: only prompt on normal completion when not already continuing
    if payload.get("continuationActive"):
        return {}
    if payload.get("terminationReason") not in (None, "", "NO_TOOL_CALL"):
        return {}

    cwd = payload.get("cwd") or (payload.get("workspacePaths") or [""])[0]
    if not cwd or not Path(cwd).exists():
        return {}

    # On Stop, only inspect uncommitted working-tree changes made during this session
    status = check_readme_sync(Path(cwd), include_unpushed=False)
    if (
        not status["needs_update"]
        and not status.get("storyboard_needs_sync")
        and not status.get("abstract_needs_sync")
    ):
        return {}

    bump = status["suggested_bump"]
    files_preview = ", ".join((status["changed_code_files"] or status.get("added_route_files") or [])[:4])
    notes = []
    if status["needs_update"]:
        notes.append(
            f"{status['reason']} ({files_preview}). Check whether README.md "
            f"(SemVer `{status['current_version']}` -> `{bump}`) and `.se-context/` docs need updating."
        )
    if status.get("storyboard_needs_sync"):
        routes_preview = ", ".join(status.get("added_route_files", [])[:3])
        notes.append(
            f"New UI/API/CLI files ({routes_preview}) added — update `.se-context/manual-storyboard.json` "
            f"and run `roberta_cli.py manual --sync --pdf` so both `README.md` Abstract and `docs/USER_MANUAL.*` stay current."
        )
    elif status.get("abstract_needs_sync"):
        notes.append(
            "Manual or storyboard assets changed without syncing the fenced `<!-- ROBERTA:ABSTRACT:START/END -->` "
            "block in `README.md` — run `roberta_cli.py manual --sync --pdf`."
        )
    return {
        "decision": "continue",
        "reason": "Roberta Repo Watcher: " + " ".join(notes),
    }


def main() -> int:
    try:
        raw = sys.stdin.read().strip()
        payload = json.loads(raw) if raw else {}
        event = payload.get("hookEventName", "")

        if event == "PreToolUse":
            result = handle_pre_tool_use(payload)
        elif event == "Stop":
            result = handle_stop(payload)
        else:
            result = {}

        print(json.dumps(result))
    except Exception:
        # Fail open so a hook error never blocks normal IDE usage
        print("{}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
