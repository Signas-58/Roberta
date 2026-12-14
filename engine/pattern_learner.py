"""Pattern & Design DNA Learner for Roberta SE Toolkit.

Scans reference repositories to extract recurring architecture conventions,
preferred libraries, API route structures, and UI/UX design tokens while
strictly ignoring secret/env files.
"""

from __future__ import annotations

from collections import Counter
from datetime import date
import json
from pathlib import Path
import re
from typing import Any


IGNORED_DIRS = {
    ".git",
    ".venv",
    "venv",
    "node_modules",
    "__pycache__",
    ".next",
    "dist",
    "build",
    "out",
    "target",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
}

SECRET_FILENAME_PATTERNS = (
    ".env",
    "secret",
    "credential",
    "token",
    "id_rsa",
    ".pem",
    ".key",
)

HEX_COLOR_RE = re.compile(r"#(?:[0-9a-fA-F]{6}|[0-9a-fA-F]{3})\b")
CSS_VAR_RE = re.compile(r"(--[a-zA-Z0-9_-]+)\s*:\s*([^;}{]+);")


def _is_secret_file(path: Path) -> bool:
    lower_name = path.name.lower()
    return any(pat in lower_name for pat in SECRET_FILENAME_PATTERNS)


def _iter_safe_files(repo_path: Path):
    for item in repo_path.rglob("*"):
        if any(part in IGNORED_DIRS for part in item.parts):
            continue
        if item.is_file() and not _is_secret_file(item):
            yield item


def _parse_package_json(repo_path: Path) -> dict[str, list[str]]:
    pkg_file = repo_path / "package.json"
    if not pkg_file.exists():
        return {"dependencies": [], "devDependencies": []}
    try:
        data = json.loads(pkg_file.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {"dependencies": [], "devDependencies": []}
    return {
        "dependencies": sorted(data.get("dependencies", {}).keys()),
        "devDependencies": sorted(data.get("devDependencies", {}).keys()),
    }


def _parse_pyproject(repo_path: Path) -> list[str]:
    pyproject = repo_path / "pyproject.toml"
    if not pyproject.exists():
        return []
    try:
        text = pyproject.read_text(encoding="utf-8")
    except OSError:
        return []
    deps: list[str] = []
    in_deps = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("dependencies") and "[" in stripped:
            in_deps = True
            continue
        if in_deps:
            if "]" in stripped:
                in_deps = False
                continue
            cleaned = stripped.strip('", ')
            if cleaned and not cleaned.startswith("#"):
                pkg_name = re.split(r"[<>=!~\[; ]", cleaned)[0]
                if pkg_name:
                    deps.append(pkg_name)
    return sorted(set(deps))


def _parse_requirements(repo_path: Path) -> list[str]:
    req_file = repo_path / "requirements.txt"
    if not req_file.exists():
        return []
    deps: list[str] = []
    try:
        for line in req_file.read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            pkg_name = re.split(r"[<>=!~\[; ]", stripped)[0]
            if pkg_name:
                deps.append(pkg_name)
    except OSError:
        return []
    return sorted(set(deps))


def scan_repository(repo_path: Path) -> dict[str, Any]:
    """Scan a single repository and return its extracted engineering & UI DNA."""
    repo_path = Path(repo_path).resolve()
    if not repo_path.exists() or not repo_path.is_dir():
        raise FileNotFoundError(f"Repository path does not exist: {repo_path}")

    top_level_dirs = sorted(
        p.name
        for p in repo_path.iterdir()
        if p.is_dir() and p.name not in IGNORED_DIRS
    )

    ext_counts: Counter[str] = Counter()
    hex_colors: Counter[str] = Counter()
    css_vars: dict[str, str] = {}
    api_routes: list[str] = []
    component_dirs: set[str] = set()

    for file_path in _iter_safe_files(repo_path):
        rel = file_path.relative_to(repo_path)
        ext = file_path.suffix.lower()
        if ext:
            ext_counts[ext] += 1

        rel_posix = rel.as_posix()
        if "/api/" in f"/{rel_posix}" or rel_posix.startswith("api/"):
            api_routes.append(rel_posix)
        if "components" in rel.parts:
            idx = rel.parts.index("components")
            component_dirs.add("/".join(rel.parts[: idx + 1]))

        if ext in {".css", ".scss", ".tsx", ".ts", ".jsx", ".js", ".html"}:
            try:
                content = file_path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
            for color in HEX_COLOR_RE.findall(content):
                hex_colors[color.upper()] += 1
            if ext in {".css", ".scss"}:
                for var_name, var_val in CSS_VAR_RE.findall(content):
                    css_vars[var_name] = var_val.strip()

    node_pkgs = _parse_package_json(repo_path)
    py_pkgs = sorted(set(_parse_pyproject(repo_path) + _parse_requirements(repo_path)))

    stacks: list[str] = []
    all_node = set(node_pkgs["dependencies"] + node_pkgs["devDependencies"])
    if "next" in all_node:
        stacks.append("Next.js")
    elif "react" in all_node:
        stacks.append("React")
    if "tailwindcss" in all_node:
        stacks.append("Tailwind CSS")
    if ext_counts[".ts"] or ext_counts[".tsx"]:
        stacks.append("TypeScript")
    if ext_counts[".py"] or py_pkgs:
        stacks.append("Python")

    return {
        "name": repo_path.name,
        "path": str(repo_path),
        "scanned_on": date.today().isoformat(),
        "stacks": stacks,
        "top_level_dirs": top_level_dirs,
        "file_extensions": dict(ext_counts.most_common(12)),
        "node_dependencies": node_pkgs["dependencies"],
        "node_dev_dependencies": node_pkgs["devDependencies"],
        "python_dependencies": py_pkgs,
        "api_routes": sorted(api_routes)[:40],
        "component_dirs": sorted(component_dirs),
        "top_hex_colors": [c for c, _ in hex_colors.most_common(15)],
        "css_variables": dict(list(css_vars.items())[:30]),
    }


def compile_dna_markdown(profiles: list[dict[str, Any]], output_dir: Path) -> list[Path]:
    """Compile scanned repo profiles into reusable DNA Markdown & JSON files."""
    output_dir = Path(output_dir).resolve()
    output_dir.mkdir(parents=True, exist_ok=True)

    today = date.today().isoformat()
    repo_names = [p["name"] for p in profiles]

    node_counter: Counter[str] = Counter()
    py_counter: Counter[str] = Counter()
    color_counter: Counter[str] = Counter()
    dir_counter: Counter[str] = Counter()
    css_vars_merged: dict[str, str] = {}
    api_examples: list[str] = []

    for prof in profiles:
        for dep in prof.get("node_dependencies", []):
            node_counter[dep] += 1
        for dep in prof.get("python_dependencies", []):
            py_counter[dep] += 1
        for col in prof.get("top_hex_colors", []):
            color_counter[col] += 1
        for d in prof.get("top_level_dirs", []):
            dir_counter[d] += 1
        css_vars_merged.update(prof.get("css_variables", {}))
        api_examples.extend(prof.get("api_routes", [])[:10])

    # 1. Machine-readable JSON
    json_path = output_dir / "dna-profile.json"
    json_path.write_text(json.dumps(profiles, indent=2), encoding="utf-8")

    # 2. Frontend DNA
    frontend_lines = [
        "# Frontend Design & Component DNA",
        "",
        f"> **Compiled:** {today}  ",
        f"> **Learned From:** {', '.join(repo_names)}",
        "",
        "## Preferred UI & Frontend Libraries",
    ]
    if node_counter:
        for dep, count in node_counter.most_common(20):
            frontend_lines.append(f"- `{dep}` (used in {count}/{len(profiles)} repos)")
    else:
        frontend_lines.append("- *No Node/frontend packages detected in scanned repos yet.*")

    frontend_lines.extend(["", "## Recurring Color Palette (Hex Tokens)"])
    if color_counter:
        for col, count in color_counter.most_common(12):
            frontend_lines.append(f"- `{col}` (seen in {count} repo(s))")
    else:
        frontend_lines.append("- *No hex color tokens detected yet.*")

    if css_vars_merged:
        frontend_lines.extend(["", "## Extracted CSS Custom Properties"])
        for k, v in list(css_vars_merged.items())[:20]:
            frontend_lines.append(f"- `{k}: {v};`")

    frontend_path = output_dir / "frontend-dna.md"
    frontend_path.write_text("\n".join(frontend_lines) + "\n", encoding="utf-8")

    # 3. Backend & Architecture DNA
    backend_lines = [
        "# Backend & Architecture DNA",
        "",
        f"> **Compiled:** {today}  ",
        f"> **Learned From:** {', '.join(repo_names)}",
        "",
        "## Recurring Top-Level Directory Conventions",
    ]
    for d, count in dir_counter.most_common(15):
        backend_lines.append(f"- `{d}/` ({count}/{len(profiles)} repos)")

    backend_lines.extend(["", "## Preferred Python / Backend Libraries"])
    if py_counter:
        for dep, count in py_counter.most_common(20):
            backend_lines.append(f"- `{dep}` (used in {count}/{len(profiles)} repos)")
    else:
        backend_lines.append("- *No Python packages detected in scanned repos yet.*")

    if api_examples:
        backend_lines.extend(["", "## Observed API Route Patterns"])
        for route in sorted(set(api_examples))[:15]:
            backend_lines.append(f"- `{route}`")

    backend_path = output_dir / "backend-dna.md"
    backend_path.write_text("\n".join(backend_lines) + "\n", encoding="utf-8")

    return [json_path, frontend_path, backend_path]
