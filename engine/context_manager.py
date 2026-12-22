"""Living context & phased plan manager for Roberta SE Toolkit."""

from __future__ import annotations

from datetime import date
from pathlib import Path
import re


TOOLKIT_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = TOOLKIT_ROOT / "templates"


def _today() -> str:
    return date.today().isoformat()


def _render_template(template_name: str, variables: dict[str, str]) -> str:
    template_path = TEMPLATES_DIR / template_name
    if not template_path.exists():
        raise FileNotFoundError(f"Template not found: {template_path}")
    content = template_path.read_text(encoding="utf-8")
    for key, value in variables.items():
        content = content.replace(f"{{{{{key}}}}}", value)
    return content


def init_context(
    project_root: Path,
    project_name: str | None = None,
    force: bool = False,
) -> list[Path]:
    """Initialize `.se-context/` and core Markdown living docs in a project."""
    project_root = Path(project_root).resolve()
    name = project_name or project_root.name
    se_dir = project_root / ".se-context"
    plans_dir = se_dir / "plans"
    plans_dir.mkdir(parents=True, exist_ok=True)

    variables = {
        "PROJECT_NAME": name,
        "DATE": _today(),
    }

    mapping = {
        "SPEC.md": "SPEC.md.tpl",
        "ARCHITECTURE.md": "ARCHITECTURE.md.tpl",
        "PROGRESS.md": "PROGRESS.md.tpl",
        "DECISIONS.md": "DECISIONS.md.tpl",
        "TECH_DEBT.md": "TECH_DEBT.md.tpl",
        "manual-storyboard.json": "manual-storyboard.json.tpl",
    }

    written: list[Path] = []
    for filename, tpl_name in mapping.items():
        target = se_dir / filename
        if target.exists() and not force:
            continue
        target.write_text(_render_template(tpl_name, variables), encoding="utf-8")
        written.append(target)

    return written


def create_part_plan(
    project_root: Path,
    part_id: str,
    title: str,
    scope: str = "",
    project_name: str | None = None,
    force: bool = False,
) -> Path:
    """Create `.se-context/plans/PART-<ID>-PLAN.md` from PART_PLAN.md.tpl."""
    project_root = Path(project_root).resolve()
    name = project_name or project_root.name
    normalized_id = re.sub(r"[^A-Za-z0-9_-]", "", part_id.strip().upper())
    if not normalized_id:
        raise ValueError("part_id must contain at least one alphanumeric character.")

    plans_dir = project_root / ".se-context" / "plans"
    plans_dir.mkdir(parents=True, exist_ok=True)
    target = plans_dir / f"PART-{normalized_id}-PLAN.md"

    if target.exists() and not force:
        raise FileExistsError(
            f"Plan already exists: {target}. Pass force=True to overwrite."
        )

    scope_block = scope.strip() if scope.strip() else "- <!-- Describe concrete module deliverables -->"
    variables = {
        "PROJECT_NAME": name,
        "PART_ID": normalized_id,
        "PART_TITLE": title.strip(),
        "PART_SCOPE": scope_block,
        "DATE": _today(),
    }
    target.write_text(_render_template("PART_PLAN.md.tpl", variables), encoding="utf-8")
    return target


def append_progress(
    project_root: Path,
    section: str,
    entry: str,
) -> Path:
    """Append a timestamped item under a section in `.se-context/PROGRESS.md`."""
    project_root = Path(project_root).resolve()
    progress_file = project_root / ".se-context" / "PROGRESS.md"
    if not progress_file.exists():
        init_context(project_root)

    text = progress_file.read_text(encoding="utf-8")
    today = _today()

    # Update Last Updated header if present
    text = re.sub(
        r"(> \*\*Last Updated:\*\* ).*",
        rf"\g<1>{today}",
        text,
        count=1,
    )

    checkbox = "[x]" if section.strip().lower() == "completed" else "[ ]"
    bullet = f"- {checkbox} ({today}) {entry.strip()}"

    header_pattern = re.compile(rf"(^##\s+{re.escape(section.strip())}\s*$)", re.MULTILINE | re.IGNORECASE)
    match = header_pattern.search(text)
    if match:
        insert_pos = match.end()
        text = text[:insert_pos] + f"\n{bullet}" + text[insert_pos:]
    else:
        text = text.rstrip() + f"\n\n## {section.strip()}\n{bullet}\n"

    progress_file.write_text(text, encoding="utf-8")
    return progress_file


def log_decision(
    project_root: Path,
    title: str,
    decision: str,
    rationale: str,
    alternatives: str = "None documented.",
) -> Path:
    """Append a numbered ADR entry to `.se-context/DECISIONS.md`."""
    project_root = Path(project_root).resolve()
    decisions_file = project_root / ".se-context" / "DECISIONS.md"
    if not decisions_file.exists():
        init_context(project_root)

    text = decisions_file.read_text(encoding="utf-8")
    today = _today()

    text = re.sub(
        r"(> \*\*Last Updated:\*\* ).*",
        rf"\g<1>{today}",
        text,
        count=1,
    )

    existing_nums = [int(n) for n in re.findall(r"^##\s+ADR-(\d+):", text, re.MULTILINE)]
    next_num = (max(existing_nums) + 1) if existing_nums else 1

    adr_block = (
        f"\n\n---\n\n"
        f"## ADR-{next_num:03d}: {title.strip()}\n"
        f"- **Date:** {today}\n"
        f"- **Status:** Accepted\n"
        f"- **Decision:** {decision.strip()}\n"
        f"- **Rationale:** {rationale.strip()}\n"
        f"- **Alternatives Considered:** {alternatives.strip()}\n"
    )
    decisions_file.write_text(text.rstrip() + adr_block, encoding="utf-8")
    return decisions_file


def get_project_tier(project_root: Path, default: int = 2) -> int:
    """Read Project Tier (1, 2, or 3) from `.se-context/SPEC.md`."""
    spec_file = Path(project_root).resolve() / ".se-context" / "SPEC.md"
    if not spec_file.exists():
        return default
    text = spec_file.read_text(encoding="utf-8", errors="ignore")
    match = re.search(r"Project Tier:\s*\**\s*Tier\s*([123])", text, re.IGNORECASE)
    if match:
        return int(match.group(1))
    return default
