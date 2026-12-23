"""Semantic Versioning (MAJOR.MINOR.PATCH) & README.md Sync Engine for Roberta."""

from __future__ import annotations

from datetime import date
import json
from pathlib import Path
import re
import subprocess
from typing import Any

from engine.context_manager import append_progress

SEMVER_RE = re.compile(r"\bv?(\d+)\.(\d+)\.(\d+)\b")
README_VERSION_LINE_RE = re.compile(
    r"^(\*\*Version:\*\*\s*`?v?)(\d+\.\d+\.\d+)(`?.*)$",
    re.MULTILINE,
)
README_ABSTRACT_START = "<!-- ROBERTA:ABSTRACT:START -->"
README_ABSTRACT_END = "<!-- ROBERTA:ABSTRACT:END -->"

# Files that do not require a README/version bump on their own
NON_CODE_PREFIXES = (".se-context/", "docs/", "assets/", ".vscode/", ".idea/")
NON_CODE_NAMES = {"README.md", "CHANGELOG.md", ".gitignore", "uv.lock", "package-lock.json"}


def _git(project_root: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(project_root),
        capture_output=True,
        text=True,
        check=False,
    )


def _is_git_repo(project_root: Path) -> bool:
    proc = _git(project_root, "rev-parse", "--is-inside-work-tree")
    return proc.returncode == 0 and proc.stdout.strip().lower() == "true"


def parse_current_version(project_root: Path) -> str:
    """Read current MAJOR.MINOR.PATCH from README.md, plugin.json, pyproject.toml, or package.json."""
    project_root = Path(project_root).resolve()

    readme = project_root / "README.md"
    if readme.exists():
        text = readme.read_text(encoding="utf-8", errors="ignore")
        m = README_VERSION_LINE_RE.search(text)
        if m:
            return m.group(2)

    for json_name in ("plugin.json", "package.json"):
        jf = project_root / json_name
        if jf.exists():
            try:
                ver = str(json.loads(jf.read_text(encoding="utf-8")).get("version", ""))
                m = SEMVER_RE.search(ver)
                if m:
                    return f"{m.group(1)}.{m.group(2)}.{m.group(3)}"
            except (json.JSONDecodeError, OSError):
                pass

    pyproj = project_root / "pyproject.toml"
    if pyproj.exists():
        text = pyproj.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r'^version\s*=\s*"(\d+\.\d+\.\d+)"', text, re.MULTILINE)
        if m:
            return m.group(1)

    return "0.1.0"


def bump_semver(version: str, bump: str) -> str:
    """Increment MAJOR.MINOR.PATCH according to bump ('major', 'minor', or 'patch')."""
    m = SEMVER_RE.search(version)
    if not m:
        raise ValueError(f"Invalid SemVer string: {version}")
    major, minor, patch = int(m.group(1)), int(m.group(2)), int(m.group(3))
    b = bump.strip().lower()
    if b == "major":
        return f"{major + 1}.0.0"
    if b == "minor":
        return f"{major}.{minor + 1}.0"
    if b == "patch":
        return f"{major}.{minor}.{patch + 1}"
    raise ValueError(f"Unsupported bump type '{bump}'. Expected: major, minor, or patch.")


def _is_substantive_change(rel_posix: str) -> bool:
    name = Path(rel_posix).name
    if name in NON_CODE_NAMES:
        return False
    if any(rel_posix.startswith(prefix) for prefix in NON_CODE_PREFIXES):
        return False
    return True


def check_readme_sync(project_root: Path, include_unpushed: bool = True) -> dict[str, Any]:
    """Check whether code changed without updating README.md or SemVer version."""
    project_root = Path(project_root).resolve()
    readme = project_root / "README.md"
    readme_exists = readme.exists()
    readme_has_semver = False
    readme_has_abstract = False

    if readme_exists:
        readme_text = readme.read_text(encoding="utf-8", errors="ignore")
        readme_has_semver = bool(README_VERSION_LINE_RE.search(readme_text))
        s_idx = readme_text.find(README_ABSTRACT_START)
        e_idx = readme_text.find(README_ABSTRACT_END)
        readme_has_abstract = s_idx != -1 and e_idx != -1 and s_idx < e_idx

    current_version = parse_current_version(project_root)

    if not _is_git_repo(project_root):
        return {
            "is_git_repo": False,
            "current_version": current_version,
            "readme_exists": readme_exists,
            "readme_has_semver": readme_has_semver,
            "readme_has_abstract": readme_has_abstract,
            "abstract_needs_sync": False,
            "needs_update": False,
            "storyboard_needs_sync": False,
            "added_route_files": [],
            "suggested_bump": "patch",
            "changed_code_files": [],
            "readme_touched": False,
            "reason": "Not a git repository.",
        }

    changed_files: set[str] = set()
    added_files: set[str] = set()

    # 1. Working tree + staged changes (use -uall so nested untracked routes/files are expanded)
    status_proc = _git(project_root, "status", "--porcelain", "-uall")
    if status_proc.returncode == 0:
        for line in status_proc.stdout.splitlines():
            if len(line) < 4:
                continue
            code = line[:2]
            rel = line[3:].strip().strip('"').replace("\\", "/")
            if " -> " in rel:
                rel = rel.split(" -> ")[-1]
            changed_files.add(rel)
            if "A" in code or "?" in code:
                added_files.add(rel)

    # 2. Unpushed commits relative to upstream (for pre-push checks)
    if include_unpushed:
        up_proc = _git(project_root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
        if up_proc.returncode == 0 and up_proc.stdout.strip():
            diff_proc = _git(project_root, "diff", "--name-status", "@{u}..HEAD")
            if diff_proc.returncode == 0:
                for line in diff_proc.stdout.splitlines():
                    parts = line.split("\t")
                    if len(parts) >= 2:
                        rel = parts[-1].strip().replace("\\", "/")
                        changed_files.add(rel)
                        if parts[0].startswith("A"):
                            added_files.add(rel)

    readme_touched = any(f.lower() == "readme.md" for f in changed_files)
    storyboard_touched = any("manual-storyboard.json" in f.lower() for f in changed_files)
    code_changes = sorted(f for f in changed_files if _is_substantive_change(f))
    added_code = [f for f in added_files if _is_substantive_change(f)]

    route_added = [
        f
        for f in added_code
        if any(
            marker in f.lower()
            for marker in ("page.", "route.", "/api/", "cli.py", "app.py", "main.py")
        )
    ]
    storyboard_exists = (project_root / ".se-context" / "manual-storyboard.json").exists()
    manual_exists = (project_root / "docs" / "USER_MANUAL.md").exists()
    storyboard_needs_sync = bool(storyboard_exists and route_added and not storyboard_touched)
    manual_doc_touched = any(
        f in changed_files
        and (
            f == ".se-context/manual-storyboard.json"
            or f == "docs/USER_MANUAL.md"
            or f.startswith("docs/manual-assets/")
        )
        for f in changed_files
    )
    abstract_needs_sync = bool(
        storyboard_exists
        and ((manual_exists and not readme_has_abstract) or (manual_doc_touched and not readme_touched))
    )

    suggested_bump = "minor" if added_code else "patch"

    needs_update = False
    reasons: list[str] = []
    if code_changes and not readme_touched:
        needs_update = True
        reasons.append(f"{len(code_changes)} code/config file(s) changed without updating README.md")
    if code_changes and not readme_has_semver:
        needs_update = True
        reasons.append("README.md is missing a Semantic Version (MAJOR.MINOR.PATCH) marker")

    return {
        "is_git_repo": True,
        "current_version": current_version,
        "readme_exists": readme_exists,
        "readme_has_semver": readme_has_semver,
        "readme_has_abstract": readme_has_abstract,
        "abstract_needs_sync": abstract_needs_sync,
        "needs_update": needs_update,
        "storyboard_needs_sync": storyboard_needs_sync,
        "added_route_files": route_added,
        "suggested_bump": suggested_bump,
        "changed_code_files": code_changes,
        "readme_touched": readme_touched,
        "reason": "; ".join(reasons) if reasons else "README.md and Semantic Version are up to date.",
    }


def _sync_manifest_version(project_root: Path, new_version: str) -> list[str]:
    updated: list[str] = []

    for json_name in ("plugin.json", "package.json"):
        jf = project_root / json_name
        if not jf.exists():
            continue
        try:
            data = json.loads(jf.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            continue
        if "version" in data:
            data["version"] = new_version
            jf.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
            updated.append(json_name)

    pyproj = project_root / "pyproject.toml"
    if pyproj.exists():
        text = pyproj.read_text(encoding="utf-8")
        new_text, count = re.subn(
            r'^(version\s*=\s*")(\d+\.\d+\.\d+)(")',
            rf"\g<1>{new_version}\g<3>",
            text,
            count=1,
            flags=re.MULTILINE,
        )
        if count:
            pyproj.write_text(new_text, encoding="utf-8")
            updated.append("pyproject.toml")

    return updated


def bump_and_sync_readme(
    project_root: Path,
    bump: str,
    summary: str,
    sync_manifests: bool = True,
) -> dict[str, Any]:
    """Bump MAJOR.MINOR.PATCH, update README.md version + Changelog, and sync manifests."""
    project_root = Path(project_root).resolve()
    old_version = parse_current_version(project_root)
    new_version = bump_semver(old_version, bump)
    today = date.today().isoformat()

    readme = project_root / "README.md"
    if not readme.exists():
        readme.write_text(
            f"# {project_root.name}\n\n**Version:** `v{new_version}`\n\n## Changelog\n\n- **v{new_version}** ({today}): {summary.strip()}\n",
            encoding="utf-8",
        )
    else:
        text = readme.read_text(encoding="utf-8")
        if README_VERSION_LINE_RE.search(text):
            text = README_VERSION_LINE_RE.sub(rf"\g<1>{new_version}\g<3>", text, count=1)
        else:
            # Insert version line cleanly right after the first H1 heading (or at top)
            h1_match = re.search(r"^#\s+.+$", text, re.MULTILINE)
            if h1_match:
                pos = h1_match.end()
                text = text[:pos] + f"\n\n**Version:** `v{new_version}`" + text[pos:]
            else:
                text = f"**Version:** `v{new_version}`\n\n" + text

        changelog_entry = f"- **v{new_version}** ({today}): {summary.strip()}"
        cl_match = re.search(r"^##\s+Changelog\s*$", text, re.MULTILINE | re.IGNORECASE)
        if cl_match:
            pos = cl_match.end()
            text = text[:pos] + f"\n\n{changelog_entry}" + text[pos:]
        else:
            text = text.rstrip() + f"\n\n## Changelog\n\n{changelog_entry}\n"

        readme.write_text(text, encoding="utf-8")

    synced_manifests = _sync_manifest_version(project_root, new_version) if sync_manifests else []

    if (project_root / ".se-context" / "PROGRESS.md").exists():
        append_progress(project_root, "Completed", f"Released v{new_version}: {summary.strip()}")

    return {
        "old_version": old_version,
        "new_version": new_version,
        "readme": str(readme),
        "synced_manifests": synced_manifests,
    }


def install_git_pre_push_hook(project_root: Path, python_exe: str, cli_path: Path) -> Path:
    """Install a local .git/hooks/pre-push script that enforces README.md & SemVer sync."""
    project_root = Path(project_root).resolve()
    hooks_dir = project_root / ".git" / "hooks"
    if not hooks_dir.exists():
        raise FileNotFoundError(f"Not a git repository (missing {hooks_dir}).")

    hook_file = hooks_dir / "pre-push"
    py_posix = str(python_exe).replace("\\", "/")
    cli_posix = str(cli_path.resolve()).replace("\\", "/")

    script = (
        "#!/bin/sh\n"
        "# Installed by Roberta SE Toolkit — README & SemVer Pre-Push Gate\n"
        f'"{py_posix}" "{cli_posix}" release --check --strict --path .\n'
        "status=$?\n"
        "if [ $status -ne 0 ]; then\n"
        '  echo ""\n'
        '  echo "[Roberta Pre-Push Gate] Update README.md & MAJOR.MINOR.PATCH version before pushing:"\n'
        f'  echo "  \\"{py_posix}\\" \\"{cli_posix}\\" release --bump patch --summary \\"Describe update\\""\n'
        "  exit 1\n"
        "fi\n"
        "exit 0\n"
    )
    hook_file.write_text(script, encoding="utf-8", newline="\n")
    return hook_file
