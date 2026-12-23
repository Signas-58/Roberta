"""Unified Sketchy Blueprint HTML/PDF Manual Builder & Sync Engine for Roberta.

Consolidates Markdown parsing, safe inline SVG/base64 asset embedding,
dual-theme Rough.js HTML rendering (`--theme blueprint | paper`), Playwright
vector PDF export, and end-to-end `sync_manual()` orchestration.
"""

from __future__ import annotations

import base64
from datetime import date
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Any

from engine.ast_graph import build_ast_graph
from engine.context_manager import get_project_tier
from engine.version_manager import parse_current_version

TOOLKIT_ROOT = Path(__file__).resolve().parent.parent
HTML_TEMPLATE = TOOLKIT_ROOT / "templates" / "blueprint-manual.html.tpl"
ROUGH_BUNDLE = TOOLKIT_ROOT / "engine" / "node_modules" / "roughjs" / "bundled" / "rough.js"

README_ABSTRACT_START = "<!-- ROBERTA:ABSTRACT:START -->"
README_ABSTRACT_END = "<!-- ROBERTA:ABSTRACT:END -->"

SPEC_META_PREFIX_RE = re.compile(
    r"^(?:\*\*)?(?:project tier|tier|status|initialized|last updated|managed by|version|author)\s*:",
    re.IGNORECASE,
)

BROWSER_CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
]

IMAGE_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
}


def find_headless_browser() -> str | None:
    """Locate Chrome or Edge on the local system without downloading extra runtimes."""
    env_bin = os.environ.get("ROBERTA_BROWSER_BIN", "").strip()
    if env_bin and Path(env_bin).exists():
        return env_bin

    for cmd_name in ("chrome", "msedge", "google-chrome", "chromium"):
        found = shutil.which(cmd_name)
        if found:
            return found

    for cand in BROWSER_CANDIDATES:
        if Path(cand).exists():
            return cand
    return None


def _is_within_root(target: Path, root: Path) -> bool:
    try:
        target.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _render_image(alt: str, raw_src: str, md_dir: Path, project_root: Path) -> str:
    safe_alt = html.escape(alt)
    src = raw_src.strip()

    if src.lower().startswith(("javascript:", "vbscript:", "file:")):
        return f'<div class="asset-warn">[Blocked unsafe image URL: {html.escape(src)}]</div>'

    if src.startswith(("http://", "https://", "data:")):
        return (
            f'<figure class="blueprint-figure">'
            f'<img src="{html.escape(src, quote=True)}" alt="{safe_alt}" />'
            f'<figcaption>{safe_alt}</figcaption></figure>'
        )

    target = (md_dir / src).resolve()
    if not _is_within_root(target, project_root):
        return (
            f'<div class="asset-warn">[Blocked image outside project root: '
            f'{html.escape(src)}]</div>'
        )

    if not target.exists() or not target.is_file():
        return f'<div class="asset-warn">[Missing asset: {html.escape(src)}]</div>'

    ext = target.suffix.lower()
    if ext == ".svg":
        svg_text = target.read_text(encoding="utf-8", errors="ignore")
        svg_text = re.sub(r"(?is)<script.*?>.*?</script>", "", svg_text)
        svg_text = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", svg_text)
        svg_text = re.sub(r"<svg\b", '<svg class="inline-svg"', svg_text, count=1)
        return (
            f'<figure class="blueprint-figure svg-figure">'
            f'{svg_text}'
            f'<figcaption>{safe_alt}</figcaption></figure>'
        )

    mime = IMAGE_MIME.get(ext)
    if mime:
        encoded = base64.b64encode(target.read_bytes()).decode("ascii")
        return (
            f'<figure class="blueprint-figure">'
            f'<img src="data:{mime};base64,{encoded}" alt="{safe_alt}" />'
            f'<figcaption>{safe_alt}</figcaption></figure>'
        )

    return f'<div class="asset-warn">[Unsupported image format: {html.escape(src)}]</div>'


def _render_inline(text: str, md_dir: Path, project_root: Path) -> str:
    """Convert inline Markdown safely with HTML escaping and code-span protection."""
    placeholders: dict[str, str] = {}
    counter = 0

    def _stash(rendered_html: str) -> str:
        nonlocal counter
        key = f"\x00PH{counter}\x00"
        counter += 1
        placeholders[key] = rendered_html
        return key

    def _img_repl(m: re.Match[str]) -> str:
        return _stash(_render_image(m.group(1), m.group(2), md_dir, project_root))

    work = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _img_repl, text)

    def _code_repl(m: re.Match[str]) -> str:
        return _stash(f"<code>{html.escape(m.group(1))}</code>")

    work = re.sub(r"`([^`]+)`", _code_repl, work)

    def _link_repl(m: re.Match[str]) -> str:
        label = html.escape(m.group(1))
        href = m.group(2).strip()
        if href.lower().startswith(("javascript:", "vbscript:")):
            return label
        return _stash(f'<a href="{html.escape(href, quote=True)}">{label}</a>')

    work = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link_repl, work)
    work = html.escape(work)
    work = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", work)
    work = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", work)

    for key, val in placeholders.items():
        work = work.replace(key, val)

    return work


def markdown_to_html_body(md_text: str, md_dir: Path, project_root: Path) -> str:
    """Convert Markdown manual text to safe HTML blocks."""
    lines = re.sub(r"<!--[\s\S]*?-->", "", md_text).splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            lang = html.escape(stripped[3:].strip())
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            lang_attr = f' data-lang="{lang}"' if lang else ""
            out.append(f"<pre{lang_attr}><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        if re.match(r"^-{3,}$|^\*{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            out.append(f"<h{lvl}>{_render_inline(hm.group(2), md_dir, project_root)}</h{lvl}>")
            i += 1
            continue

        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            inner = "<br />".join(_render_inline(ql, md_dir, project_root) for ql in quote_lines)
            out.append(f"<blockquote>{inner}</blockquote>")
            continue

        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: list[list[str]] = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th_html = "".join(f"<th>{_render_inline(h, md_dir, project_root)}</th>" for h in headers)
            tr_html = "\n".join(
                "<tr>" + "".join(f"<td>{_render_inline(c, md_dir, project_root)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            out.append(f"<table><thead><tr>{th_html}</tr></thead><tbody>{tr_html}</tbody></table>")
            continue

        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]):
                item_text = re.sub(r"^\s*[-*]\s+", "", lines[i])
                items.append(f"<li>{_render_inline(item_text, md_dir, project_root)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                item_text = re.sub(r"^\s*\d+\.\s+", "", lines[i])
                items.append(f"<li>{_render_inline(item_text, md_dir, project_root)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        para_lines: list[str] = []
        while i < n:
            cur = lines[i].strip()
            if (
                not cur
                or cur.startswith(("#", ">", "```", "|"))
                or re.match(r"^[-*]\s+|^\d+\.\s+|^-{3,}$", cur)
            ):
                break
            para_lines.append(cur)
            i += 1
        out.append(f"<p>{_render_inline(' '.join(para_lines), md_dir, project_root)}</p>")

    return "\n".join(out)


def wrap_blueprint_html(
    title: str,
    body_html: str,
    project_name: str = "Project",
    version: str = "0.1.0",
    tier: int = 2,
    theme: str = "blueprint",
) -> str:
    """Wrap rendered Markdown HTML inside the Sketchy Rough.js Blueprint template."""
    norm_theme = "paper" if str(theme).strip().lower() == "paper" else "blueprint"
    theme_class = "theme-paper" if norm_theme == "paper" else "theme-blueprint"
    theme_label = "PAPER (PRINT)" if norm_theme == "paper" else "BLUEPRINT (DARK)"

    rough_inline = ""
    if ROUGH_BUNDLE.exists():
        # Guard closing script sequence inside inline JS
        rough_inline = ROUGH_BUNDLE.read_text(encoding="utf-8", errors="ignore").replace("</script>", "<\\/script>")

    template = HTML_TEMPLATE.read_text(encoding="utf-8")
    replacements = {
        "TITLE": html.escape(title),
        "THEME_CLASS": theme_class,
        "THEME_LABEL": theme_label,
        "PROJECT_NAME": html.escape(project_name),
        "VERSION": html.escape(version),
        "TIER": str(tier),
        "DATE": date.today().isoformat(),
        "BODY_HTML": body_html,
        "ROUGH_JS_INLINE": rough_inline,
    }
    for key, val in replacements.items():
        template = template.replace(f"{{{{{key}}}}}", val)
    return template


def compile_html_to_pdf(html_path: Path, pdf_path: Path) -> bool:
    """Compile Blueprint HTML to vector PDF via Playwright (waiting for Rough.js) or CLI fallback."""
    browser = find_headless_browser()
    if not browser:
        return False

    html_path = Path(html_path).resolve()
    pdf_path = Path(pdf_path).resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    # 1. Preferred: Playwright waits for inline Rough.js frames before emitting vector PDF
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            br = p.chromium.launch(
                executable_path=browser,
                headless=True,
                args=["--no-first-run", "--no-default-browser-check"],
            )
            try:
                page = br.new_page()
                page.goto(html_path.as_uri(), wait_until="load", timeout=20000)
                page.wait_for_function("window.__ROBERTA_ROUGH_DONE === true", timeout=10000)
                page.pdf(
                    path=str(pdf_path),
                    format="A4",
                    print_background=True,
                    prefer_css_page_size=True,
                )
            finally:
                br.close()
        if pdf_path.exists() and pdf_path.stat().st_size > 0:
            return True
    except Exception:
        pass

    # 2. Fallback: Chrome/Edge headless --print-to-pdf CLI
    with tempfile.TemporaryDirectory(prefix="roberta_pdf_") as profile_dir:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile_dir}",
            f"--print-to-pdf={pdf_path}",
            html_path.as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        return proc.returncode == 0 and pdf_path.exists() and pdf_path.stat().st_size > 0


def export_manual(
    project_root: Path,
    input_md: Path | None = None,
    output_html: Path | None = None,
    export_pdf: bool = False,
    theme: str = "blueprint",
) -> dict[str, Any]:
    """Export a project's Markdown User Manual to standalone Sketchy Blueprint HTML/PDF."""
    project_root = Path(project_root).resolve()
    md_path = (Path(input_md) if input_md else (project_root / "docs" / "USER_MANUAL.md")).resolve()
    if not md_path.exists():
        raise FileNotFoundError(f"User manual not found: {md_path}")

    html_path = (
        Path(output_html) if output_html else md_path.with_suffix(".html")
    ).resolve()
    html_path.parent.mkdir(parents=True, exist_ok=True)

    md_text = md_path.read_text(encoding="utf-8")
    body_html = markdown_to_html_body(md_text, md_path.parent, project_root)
    title_match = re.search(r"^#\s+(.+)$", md_text, re.MULTILINE)
    title = title_match.group(1).strip() if title_match else f"{project_root.name} User Manual"

    version = parse_current_version(project_root)
    tier = get_project_tier(project_root, default=2)

    full_html = wrap_blueprint_html(
        title=title,
        body_html=body_html,
        project_name=project_root.name,
        version=version,
        tier=tier,
        theme=theme,
    )
    html_path.write_text(full_html, encoding="utf-8")

    pdf_path: Path | None = None
    pdf_generated = False
    if export_pdf:
        candidate_pdf = html_path.with_suffix(".pdf")
        pdf_generated = compile_html_to_pdf(html_path, candidate_pdf)
        if pdf_generated:
            pdf_path = candidate_pdf

    return {
        "input_md": str(md_path),
        "output_html": str(html_path),
        "output_pdf": str(pdf_path) if pdf_path else None,
        "theme": "paper" if str(theme).strip().lower() == "paper" else "blueprint",
        "pdf_requested": export_pdf,
        "pdf_generated": pdf_generated,
    }


def _generate_architecture_diagram(project_root: Path, diag_dir: Path) -> bool:
    script = TOOLKIT_ROOT / "engine" / "diagram_generator.js"
    diag_dir.mkdir(parents=True, exist_ok=True)
    graph = build_ast_graph(project_root)
    cmd = ["node", str(script), "--project", str(project_root), "--out-dir", str(diag_dir), "--name", "architecture"]

    if not graph.get("fallback"):
        with tempfile.TemporaryDirectory(prefix="roberta_man_ast_") as tmp_dir:
            spec_file = Path(tmp_dir) / "ast_spec.json"
            spec_file.write_text(json.dumps(graph, indent=2), encoding="utf-8")
            proc = subprocess.run([*cmd, "--spec", str(spec_file)], capture_output=True, text=True, check=False)
            return proc.returncode == 0
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return proc.returncode == 0


def _read_env_names(project_root: Path) -> list[str]:
    env_names: list[str] = []
    for fname in (".env.example", ".env.template"):
        fpath = project_root / fname
        if fpath.exists():
            for line in fpath.read_text(encoding="utf-8", errors="ignore").splitlines():
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                env_names.append(line.split("=", 1)[0].strip())
    return sorted(set(env_names))


def _safe_alt(text: str) -> str:
    cleaned = re.sub(r"[\r\n\t]+", " ", str(text or "")).strip()
    return cleaned.replace("[", "(").replace("]", ")")


def _safe_cell(text: str) -> str:
    cleaned = re.sub(r"\s+", " ", str(text or "")).strip()
    return cleaned.replace("|", "\\|")


def _clip_abstract(text: str, max_chars: int = 280) -> str:
    cleaned = re.sub(r"\s+", " ", text).strip()
    if not cleaned:
        return ""
    sentences = re.split(r"(?<=[.!?])\s+", cleaned)
    picked: list[str] = []
    for sent in sentences[:2]:
        candidate = " ".join([*picked, sent])
        if len(candidate) <= max_chars or not picked:
            picked.append(sent)
        else:
            break
    out = " ".join(picked).strip()
    if len(out) > max_chars:
        out = out[: max_chars - 3].rsplit(" ", 1)[0].rstrip(",;:") + "..."
    return out


def _extract_project_abstract(project_root: Path, sb_path: Path, fallback: str = "") -> str:
    if sb_path.exists():
        try:
            sb_data = json.loads(sb_path.read_text(encoding="utf-8"))
            override = str(sb_data.get("abstract", "")).strip()
            if override:
                return _clip_abstract(override)
        except (json.JSONDecodeError, OSError):
            pass

    spec_file = project_root / ".se-context" / "SPEC.md"
    if spec_file.exists():
        para_lines: list[str] = []
        for raw_ln in spec_file.read_text(encoding="utf-8", errors="ignore").splitlines():
            ln = raw_ln.strip()
            if not ln:
                if para_lines:
                    break
                continue
            if ln.startswith(("#", ">", "|", "<!--", "---", "***", "```")):
                if para_lines:
                    break
                continue
            if re.match(r"^(?:[-*]|\d+\.)\s+", ln):
                if para_lines:
                    break
                continue
            stripped_for_meta = ln.lstrip("*` ").strip()
            if SPEC_META_PREFIX_RE.match(stripped_for_meta):
                if para_lines:
                    break
                continue
            para_lines.append(ln)
        if para_lines:
            return _clip_abstract(" ".join(para_lines))

    return _clip_abstract(fallback) if fallback else f"Automated engineering documentation for **{project_root.name}**."


def _merge_storyboard_featured_flags(
    steps: list[dict[str, Any]],
    sb_path: Path,
) -> list[dict[str, Any]]:
    if not steps:
        return []
    merged = [dict(st) for st in steps]
    if not sb_path.exists():
        return merged

    try:
        spec = json.loads(sb_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return merged

    sb_flags: dict[int, Any] = {}
    idx = 0
    for flow in (spec.get("flows") or []):
        for step_spec in (flow.get("steps") or []):
            idx += 1
            if "featured_in_readme" in step_spec:
                sb_flags[idx] = step_spec["featured_in_readme"]

    for item in merged:
        step_num = int(item.get("step", 0))
        if step_num in sb_flags:
            item["featured_in_readme"] = sb_flags[step_num]
    return merged


def _select_readme_visuals(
    steps: list[dict[str, Any]],
    project_root: Path,
) -> tuple[dict[str, Any] | None, list[dict[str, Any]]]:
    valid_steps: list[dict[str, Any]] = []
    for st in steps:
        raw_rel = str(st.get("sketch_image", "")).strip()
        if not raw_rel:
            continue
        candidate = (project_root / raw_rel).resolve()
        if not _is_within_root(candidate, project_root):
            continue
        if not candidate.exists() or not candidate.is_file():
            continue
        entry = dict(st)
        entry["_rel_posix"] = candidate.relative_to(project_root).as_posix()
        valid_steps.append(entry)

    if not valid_steps:
        return None, []

    def _is_hero(val: Any) -> bool:
        return isinstance(val, str) and val.strip().lower() == "hero"

    def _is_truthy_highlight(val: Any) -> bool:
        if val is True:
            return True
        return isinstance(val, str) and val.strip().lower() in ("highlight", "true", "yes")

    hero = next((s for s in valid_steps if _is_hero(s.get("featured_in_readme"))), None)
    if hero is None:
        hero = next((s for s in valid_steps if _is_truthy_highlight(s.get("featured_in_readme"))), None)
    if hero is None:
        hero = valid_steps[0]

    hero_step_num = hero.get("step")
    highlights: list[dict[str, Any]] = []
    for st in valid_steps:
        if st.get("step") == hero_step_num:
            continue
        flag = st.get("featured_in_readme")
        if _is_hero(flag) or _is_truthy_highlight(flag):
            highlights.append(st)
        if len(highlights) == 2:
            break

    return hero, highlights


def _is_safe_static_svg(svg_path: Path, project_root: Path) -> bool:
    if not svg_path.exists() or not svg_path.is_file() or not _is_within_root(svg_path, project_root):
        return False
    svg_text = svg_path.read_text(encoding="utf-8", errors="ignore")
    return not re.search(r"<script\b", svg_text, re.IGNORECASE)


def _render_readme_abstract_block(
    project_root: Path,
    steps: list[dict[str, Any]],
    abstract_text: str,
    include_diagram: bool = True,
) -> tuple[str, dict[str, Any] | None, list[dict[str, Any]]]:
    hero, highlights = _select_readme_visuals(steps, project_root)
    docs_dir = project_root / "docs"

    lines: list[str] = [README_ABSTRACT_START]
    if hero is not None:
        lines.append(f"![{_safe_alt(hero.get('caption', 'System Hero Blueprint'))}](./{hero['_rel_posix']})")
        lines.append("")

    link_parts: list[str] = []
    if (docs_dir / "USER_MANUAL.md").exists():
        link_parts.append("[Read the Full Illustrated Manual (Markdown)](./docs/USER_MANUAL.md)")
    if (docs_dir / "USER_MANUAL.pdf").exists():
        link_parts.append("[Download Blueprint PDF](./docs/USER_MANUAL.pdf)")

    if abstract_text:
        lines.append(f"> {abstract_text}")
    if link_parts:
        prefix = "> " if abstract_text else ""
        lines.append(prefix + " · ".join(link_parts))

    diag_svg = docs_dir / "diagrams" / "architecture.svg"
    if include_diagram and _is_safe_static_svg(diag_svg, project_root):
        lines.extend(
            [
                "",
                "### System Architecture",
                f"![{_safe_alt(project_root.name)} System Connector Map](./docs/diagrams/architecture.svg)",
            ]
        )

    if len(highlights) == 2:
        h1, h2 = highlights
        t1 = _safe_cell(str(h1.get("flow") or h1.get("caption") or "Workflow 1"))
        t2 = _safe_cell(str(h2.get("flow") or h2.get("caption") or "Workflow 2"))
        if t1 == t2:
            t1 = f"{t1} (Step {int(h1.get('step', 1)):02d})"
            t2 = f"{t2} (Step {int(h2.get('step', 2)):02d})"
        c1 = _safe_cell(str(h1.get("caption", "")))
        c2 = _safe_cell(str(h2.get("caption", "")))
        lines.extend(
            [
                "",
                "### Key Workflows",
                f"| ① {t1} | ② {t2} |",
                "| :---: | :---: |",
                f"| ![{_safe_alt(c1)}](./{h1['_rel_posix']}) | ![{_safe_alt(c2)}](./{h2['_rel_posix']}) |",
                f"| *{c1}* | *{c2}* |",
            ]
        )
    elif len(highlights) == 1:
        h1 = highlights[0]
        c1 = str(h1.get("caption", "")).strip()
        lines.extend(
            [
                "",
                "### Key Workflow",
                f"![{_safe_alt(c1)}](./{h1['_rel_posix']})",
            ]
        )
        if c1:
            lines.append(f"*{_safe_cell(c1)}*")

    lines.append(README_ABSTRACT_END)
    return "\n".join(lines), hero, highlights


def _insert_below_readme_preamble(existing_text: str, fenced_block: str) -> str:
    lines = existing_text.splitlines()
    h1_idx = next((idx for idx, ln in enumerate(lines) if re.match(r"^#\s+.+", ln.strip())), None)
    if h1_idx is None:
        return fenced_block + "\n\n" + existing_text.lstrip()

    insert_at = h1_idx + 1
    while insert_at < len(lines):
        cur = lines[insert_at].strip()
        if not cur or cur.startswith("**Version:**") or cur.startswith("[!["):
            insert_at += 1
            continue
        break

    before = "\n".join(lines[:insert_at]).rstrip()
    after = "\n".join(lines[insert_at:]).lstrip("\r\n")
    if after:
        return f"{before}\n\n{fenced_block}\n\n{after}\n"
    return f"{before}\n\n{fenced_block}\n"


def sync_readme_abstract(
    project_root: Path,
    steps: list[dict[str, Any]],
    abstract_text: str = "",
    include_diagram: bool = True,
) -> dict[str, Any]:
    """Non-destructively inject or refresh the ROBERTA:ABSTRACT block inside README.md."""
    project_root = Path(project_root).resolve()
    readme_path = project_root / "README.md"
    fenced_block, hero, highlights = _render_readme_abstract_block(
        project_root=project_root,
        steps=steps,
        abstract_text=abstract_text,
        include_diagram=include_diagram,
    )

    if not readme_path.exists():
        version = parse_current_version(project_root)
        starter = (
            f"# {project_root.name}\n\n"
            f"**Version:** `v{version}`\n\n"
            f"{fenced_block}\n\n"
            f"## Changelog\n"
        )
        readme_path.write_text(starter, encoding="utf-8")
        return {
            "updated": True,
            "path": str(readme_path),
            "warning": "",
            "hero_step": hero.get("step") if hero else None,
            "highlight_count": len(highlights),
        }

    text = readme_path.read_text(encoding="utf-8")
    start_idx = text.find(README_ABSTRACT_START)
    end_idx = text.find(README_ABSTRACT_END)

    if (start_idx != -1) != (end_idx != -1):
        return {
            "updated": False,
            "path": str(readme_path),
            "warning": "Unpaired ROBERTA:ABSTRACT marker in README.md; skipping abstract update.",
            "hero_step": hero.get("step") if hero else None,
            "highlight_count": len(highlights),
        }

    if start_idx != -1 and end_idx != -1:
        if end_idx < start_idx:
            return {
                "updated": False,
                "path": str(readme_path),
                "warning": "Reversed ROBERTA:ABSTRACT markers in README.md; skipping abstract update.",
                "hero_step": hero.get("step") if hero else None,
                "highlight_count": len(highlights),
            }
        updated_text = text[:start_idx] + fenced_block + text[end_idx + len(README_ABSTRACT_END) :]
    else:
        updated_text = _insert_below_readme_preamble(text, fenced_block)

    readme_path.write_text(updated_text, encoding="utf-8")
    return {
        "updated": True,
        "path": str(readme_path),
        "warning": "",
        "hero_step": hero.get("step") if hero else None,
        "highlight_count": len(highlights),
    }


def sync_manual(
    project_root: Path,
    theme: str = "blueprint",
    export_pdf: bool = False,
    run_capture: bool = True,
    base_url: str | None = None,
    sync_readme: bool = True,
) -> dict[str, Any]:
    """Run the full manual sync pipeline: AST diagram -> storyboard capture -> USER_MANUAL -> README Abstract."""
    project_root = Path(project_root).resolve()
    docs_dir = project_root / "docs"
    docs_dir.mkdir(parents=True, exist_ok=True)

    # 1. Generate AST-traced connector map
    diagram_ok = _generate_architecture_diagram(project_root, docs_dir / "diagrams")

    # 2. Run storyboard capture if manual-storyboard.json exists
    sb_path = project_root / ".se-context" / "manual-storyboard.json"
    capture_summary: dict[str, Any] = {"executed": False, "steps": [], "skipped_reason": ""}
    if run_capture and sb_path.exists():
        from engine.capture_engine import _is_url_reachable, run_storyboard

        spec = json.loads(sb_path.read_text(encoding="utf-8"))
        flows = spec.get("flows") or []
        has_web = any(s.get("action", "goto") != "cli_run" for f in flows for s in (f.get("steps") or []))
        target_url = (base_url or spec.get("base_url") or "http://127.0.0.1:3000").strip()
        start_cmd = str(spec.get("start_command", "")).strip()

        if has_web and not start_cmd and not _is_url_reachable(target_url):
            capture_summary["skipped_reason"] = (
                f"Web storyboard target {target_url} is offline and no start_command is set."
            )
        else:
            cap_res = run_storyboard(
                project_root=project_root,
                storyboard_path=sb_path,
                out_dir=docs_dir / "manual-assets",
                base_url=base_url,
            )
            capture_summary = {
                "executed": True,
                "manifest": cap_res["manifest_path"],
                "steps": cap_res["steps"],
                "skipped_reason": "",
            }
    elif not run_capture:
        # Load existing capture manifest if present so USER_MANUAL.md still embeds existing step sketches
        existing_manifest = docs_dir / "manual-assets" / "capture-manifest.json"
        if existing_manifest.exists():
            try:
                capture_summary["steps"] = json.loads(existing_manifest.read_text(encoding="utf-8")).get("steps", [])
            except (json.JSONDecodeError, OSError):
                pass

    # Merge any updated featured_in_readme flags from manual-storyboard.json onto steps
    steps = _merge_storyboard_featured_flags(capture_summary.get("steps") or [], sb_path)

    # 3. Synthesize or refresh docs/USER_MANUAL.md
    version = parse_current_version(project_root)
    tier = get_project_tier(project_root, default=2)
    today = date.today().isoformat()

    overview = _extract_project_abstract(
        project_root=project_root,
        sb_path=sb_path,
        fallback=f"Automated living technical manual for **{project_root.name}**.",
    )

    lines = [
        f"# {project_root.name} — User Manual",
        "",
        f"> **Version:** `v{version}` | **Tier:** `Tier {tier}` | **Synced:** {today}  ",
        "> **Visual Standard:** Roberta Sketchy Blueprint Engine",
        "",
        "## 1. System Overview",
        overview,
        "",
    ]

    if diagram_ok and (docs_dir / "diagrams" / "architecture.svg").exists():
        lines.extend(
            [
                "## 2. System Architecture Map",
                "",
                f"![{project_root.name} System Connector Map](diagrams/architecture.svg)",
                "",
                "*Editable Excalidraw source:* [docs/diagrams/architecture.excalidraw](diagrams/architecture.excalidraw)",
                "",
            ]
        )

    lines.append("## 3. Illustrated User Flows")
    if steps:
        lines.append("")
        current_flow = None
        for st in steps:
            if st["flow"] != current_flow:
                current_flow = st["flow"]
                lines.append(f"### {current_flow}")
            rel_img = Path(st["sketch_image"])
            try:
                img_from_docs = (project_root / rel_img).relative_to(docs_dir).as_posix()
            except ValueError:
                img_from_docs = rel_img.as_posix()
            lines.extend(
                [
                    f"**Step {st['step']:02d} (`{st['action']}` · `{st['viewport']}`):** {st['caption']}",
                    "",
                    f"![Step {st['step']:02d}: {st['caption']}]({img_from_docs})",
                    "",
                ]
            )
    else:
        lines.extend(
            [
                "",
                "- *No captured storyboard steps yet. Edit `.se-context/manual-storyboard.json` and run `roberta_cli.py manual --sync`.*",
                "",
            ]
        )

    env_names = _read_env_names(project_root)
    lines.extend(["## 4. Configuration & Environment", ""])
    if env_names:
        lines.append("Required / optional environment variables (never commit values):")
        for ev in env_names:
            lines.append(f"- `{ev}`")
    else:
        lines.append("- No `.env.example` variables declared.")

    lines.extend(
        [
            "",
            "## 5. Troubleshooting",
            "",
            "| Symptom | Likely Cause | Fix |",
            "| :--- | :--- | :--- |",
            "| Storyboard capture skipped | Local app server offline & no `start_command` | Start dev server or pass `--base-url` |",
            "| PDF missing `--theme` colors | Browser print background disabled | Compile via `roberta_cli.py manual --sync --pdf` |",
            "",
        ]
    )

    manual_md = docs_dir / "USER_MANUAL.md"
    manual_md.write_text("\n".join(lines), encoding="utf-8")

    # 4. Export Blueprint / Paper HTML + Vector PDF
    exp = export_manual(
        project_root=project_root,
        input_md=manual_md,
        output_html=docs_dir / "USER_MANUAL.html",
        export_pdf=export_pdf,
        theme=theme,
    )

    # 5. Non-destructively sync GitHub README Abstract (after PDF exists so PDF link is verified)
    readme_res: dict[str, Any] = {
        "updated": False,
        "path": str(project_root / "README.md"),
        "warning": "",
        "hero_step": None,
        "highlight_count": 0,
    }
    if sync_readme:
        readme_res = sync_readme_abstract(
            project_root=project_root,
            steps=steps,
            abstract_text=overview,
            include_diagram=diagram_ok,
        )

    return {
        "manual_md": str(manual_md),
        "output_html": exp["output_html"],
        "output_pdf": exp["output_pdf"],
        "pdf_generated": exp["pdf_generated"],
        "theme": exp["theme"],
        "diagram_generated": diagram_ok,
        "capture_executed": capture_summary["executed"],
        "capture_steps": len(steps),
        "capture_skipped_reason": capture_summary.get("skipped_reason", ""),
        "readme_updated": readme_res["updated"],
        "readme_path": readme_res["path"],
        "readme_warning": readme_res["warning"],
        "abstract_hero_step": readme_res["hero_step"],
        "abstract_highlight_count": readme_res["highlight_count"],
    }
