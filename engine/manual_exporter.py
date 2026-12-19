"""HTML & PDF Blueprint User Manual Exporter for Roberta SE Toolkit.

Converts a project's Markdown manual (`docs/USER_MANUAL.md`) into a
self-contained Blueprint-styled HTML document (inlining SVGs and base64-encoding
PNG/JPG sketches safely inside `project_root`) and optionally compiles a PDF
using locally installed Chrome or Edge in headless mode.
"""

from __future__ import annotations

import base64
from datetime import date
import html
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from typing import Any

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
        # Strip any script blocks defensively
        svg_text = re.sub(r"(?is)<script.*?>.*?</script>", "", svg_text)
        svg_text = re.sub(r"^\s*<\?xml[^>]*\?>\s*", "", svg_text)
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

    # 1. Protect inline images first
    def _img_repl(m: re.Match[str]) -> str:
        return _stash(_render_image(m.group(1), m.group(2), md_dir, project_root))

    work = re.sub(r"!\[([^\]]*)\]\(([^)]+)\)", _img_repl, text)

    # 2. Protect inline code spans
    def _code_repl(m: re.Match[str]) -> str:
        return _stash(f"<code>{html.escape(m.group(1))}</code>")

    work = re.sub(r"`([^`]+)`", _code_repl, work)

    # 3. Protect Markdown links
    def _link_repl(m: re.Match[str]) -> str:
        label = html.escape(m.group(1))
        href = m.group(2).strip()
        if href.lower().startswith(("javascript:", "vbscript:")):
            return label
        return _stash(f'<a href="{html.escape(href, quote=True)}">{label}</a>')

    work = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", _link_repl, work)

    # 4. Escape remaining raw text
    work = html.escape(work)

    # 5. Bold and italic
    work = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", work)
    work = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", work)

    # 6. Restore stashed HTML fragments
    for key, val in placeholders.items():
        work = work.replace(key, val)

    return work


def markdown_to_html_body(md_text: str, md_dir: Path, project_root: Path) -> str:
    """Convert Markdown manual text to safe HTML blocks."""
    # Remove HTML comments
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

        # Fenced code block
        if stripped.startswith("```"):
            lang = html.escape(stripped[3:].strip())
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1  # consume closing fence
            lang_attr = f' data-lang="{lang}"' if lang else ""
            out.append(f"<pre{lang_attr}><code>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        # Horizontal rule
        if re.match(r"^-{3,}$|^\*{3,}$", stripped):
            out.append("<hr />")
            i += 1
            continue

        # Headings
        hm = re.match(r"^(#{1,4})\s+(.+)$", stripped)
        if hm:
            lvl = len(hm.group(1))
            out.append(f"<h{lvl}>{_render_inline(hm.group(2), md_dir, project_root)}</h{lvl}>")
            i += 1
            continue

        # Blockquote
        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            inner = "<br />".join(_render_inline(ql, md_dir, project_root) for ql in quote_lines)
            out.append(f"<blockquote>{inner}</blockquote>")
            continue

        # Markdown table
        if stripped.startswith("|") and i + 1 < n and re.match(r"^\|[\s:|-]+\|$", lines[i + 1].strip()):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2  # skip header + separator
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

        # Unordered list
        if re.match(r"^[-*]\s+", stripped):
            items: list[str] = []
            while i < n and re.match(r"^\s*[-*]\s+", lines[i]):
                item_text = re.sub(r"^\s*[-*]\s+", "", lines[i])
                items.append(f"<li>{_render_inline(item_text, md_dir, project_root)}</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue

        # Ordered list
        if re.match(r"^\d+\.\s+", stripped):
            items = []
            while i < n and re.match(r"^\s*\d+\.\s+", lines[i]):
                item_text = re.sub(r"^\s*\d+\.\s+", "", lines[i])
                items.append(f"<li>{_render_inline(item_text, md_dir, project_root)}</li>")
                i += 1
            out.append("<ol>" + "".join(items) + "</ol>")
            continue

        # Paragraph (collect consecutive text lines)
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


def wrap_blueprint_html(title: str, body_html: str) -> str:
    safe_title = html.escape(title)
    today = date.today().isoformat()
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{safe_title}</title>
  <style>
    :root {{
      --bp-navy: #0B192C;
      --bp-panel: #102542;
      --bp-grid: #162E4E;
      --bp-major: #1E3A5F;
      --bp-white: #F8FAFC;
      --bp-cyan: #00F3FF;
      --bp-soft: #94B8D8;
    }}
    * {{ box-sizing: border-box; }}
    html, body {{
      margin: 0;
      padding: 0;
      background-color: var(--bp-navy);
      background-image:
        linear-gradient(to right, var(--bp-grid) 1px, transparent 1px),
        linear-gradient(to bottom, var(--bp-grid) 1px, transparent 1px),
        linear-gradient(to right, var(--bp-major) 1px, transparent 1px),
        linear-gradient(to bottom, var(--bp-major) 1px, transparent 1px);
      background-size: 24px 24px, 24px 24px, 120px 120px, 120px 120px;
      color: var(--bp-white);
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      line-height: 1.65;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }}
    .page-shell {{
      max-width: 1020px;
      margin: 28px auto;
      padding: 36px 42px;
      background: rgba(11, 25, 44, 0.92);
      border: 2px solid #409CC8;
      border-radius: 6px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
    }}
    .bp-banner {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      border-bottom: 1.5px solid var(--bp-major);
      padding-bottom: 12px;
      margin-bottom: 24px;
      font-family: Consolas, "Courier New", monospace;
      font-size: 12px;
      letter-spacing: 1px;
      color: var(--bp-cyan);
    }}
    h1, h2, h3, h4 {{
      font-family: Consolas, "Courier New", monospace;
      color: var(--bp-white);
      margin-top: 1.5em;
      margin-bottom: 0.55em;
    }}
    h1 {{ font-size: 28px; color: var(--bp-cyan); margin-top: 0.2em; }}
    h2 {{
      font-size: 20px;
      border-bottom: 1px solid var(--bp-major);
      padding-bottom: 6px;
    }}
    h3 {{ font-size: 16px; color: #70C4E8; }}
    a {{ color: var(--bp-cyan); text-decoration: none; border-bottom: 1px dashed rgba(0, 243, 255, 0.5); }}
    blockquote {{
      margin: 16px 0;
      padding: 12px 18px;
      background: rgba(16, 37, 66, 0.78);
      border-left: 3px solid var(--bp-cyan);
      color: var(--bp-soft);
    }}
    code {{
      font-family: Consolas, "Courier New", monospace;
      background: rgba(30, 58, 95, 0.65);
      color: var(--bp-cyan);
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 0.9em;
    }}
    pre {{
      background: #071220;
      border: 1px solid var(--bp-major);
      border-left: 3px solid var(--bp-cyan);
      padding: 14px 16px;
      border-radius: 4px;
      overflow-x: auto;
      break-inside: avoid;
    }}
    pre code {{
      background: transparent;
      color: var(--bp-white);
      padding: 0;
      font-size: 13px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin: 16px 0;
      background: rgba(16, 37, 66, 0.72);
      break-inside: avoid;
    }}
    th, td {{
      border: 1px solid var(--bp-major);
      padding: 10px 12px;
      text-align: left;
      vertical-align: top;
      font-size: 14px;
    }}
    th {{
      background: rgba(30, 58, 95, 0.8);
      color: var(--bp-cyan);
      font-family: Consolas, "Courier New", monospace;
    }}
    hr {{
      border: none;
      border-top: 1px dashed var(--bp-major);
      margin: 24px 0;
    }}
    .blueprint-figure {{
      margin: 20px 0;
      padding: 12px;
      background: #071220;
      border: 1.5px solid #409CC8;
      border-radius: 6px;
      text-align: center;
      break-inside: avoid;
    }}
    .blueprint-figure svg, .blueprint-figure img {{
      max-width: 100%;
      height: auto;
      display: block;
      margin: 0 auto;
    }}
    figcaption {{
      margin-top: 8px;
      font-family: Consolas, "Courier New", monospace;
      font-size: 12px;
      color: var(--bp-soft);
    }}
    .asset-warn {{
      padding: 10px 14px;
      margin: 12px 0;
      border: 1px dashed #FFB800;
      color: #FFB800;
      font-family: Consolas, monospace;
      font-size: 13px;
    }}
    @page {{
      size: A4;
      margin: 10mm;
    }}
    @media print {{
      .page-shell {{
        margin: 0;
        box-shadow: none;
        max-width: none;
      }}
    }}
  </style>
</head>
<body>
  <main class="page-shell">
    <div class="bp-banner">
      <span>ROBERTA SE TOOLKIT // BLUEPRINT EDITION</span>
      <span>EXPORTED {today}</span>
    </div>
    {body_html}
  </main>
</body>
</html>
"""


def compile_html_to_pdf(html_path: Path, pdf_path: Path) -> bool:
    """Compile a standalone HTML manual to PDF using local Chrome or Edge."""
    browser = find_headless_browser()
    if not browser:
        return False

    html_path = Path(html_path).resolve()
    pdf_path = Path(pdf_path).resolve()
    pdf_path.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="roberta_pdf_") as profile_dir:
        cmd = [
            browser,
            "--headless=new",
            "--disable-gpu",
            "--no-first-run",
            "--no-default-browser-check",
            f"--user-data-dir={profile_dir}",
            f"--print-to-pdf={pdf_path}",
            "--print-to-pdf-no-header",
            html_path.as_uri(),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
        return proc.returncode == 0 and pdf_path.exists() and pdf_path.stat().st_size > 0


def export_manual(
    project_root: Path,
    input_md: Path | None = None,
    output_html: Path | None = None,
    export_pdf: bool = False,
) -> dict[str, Any]:
    """Export a project's Markdown User Manual to standalone Blueprint HTML (and optional PDF)."""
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

    full_html = wrap_blueprint_html(title, body_html)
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
        "pdf_requested": export_pdf,
        "pdf_generated": pdf_generated,
    }
