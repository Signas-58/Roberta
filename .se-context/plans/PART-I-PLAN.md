# Roberta — Part I Implementation Plan: HTML & PDF Blueprint User Manual Exporter

> **Status:** Completed & Verified  
> **Created:** 2026-12-20  
> **Managed by:** Roberta SE Toolkit

## 1. Module Scope & Boundaries
### Owned by Part I
- **`engine/manual_exporter.py`:**
  - Converts `docs/USER_MANUAL.md` (or any project Markdown manual) into a **100% self-contained, single-file Blueprint HTML document** (`docs/USER_MANUAL.html`) styled in Roberta's `#0B192C` engineering grid + `#F8FAFC`/`#00F3FF` typography with clean `@media print` page breaks.
  - **Self-Contained Asset Embedding:** Safely resolves relative Markdown images (`diagrams/*.svg`, `sketches/*.png`) inside `project_root`:
    - Inlines `.svg` graphics directly (scaling responsively inside Blueprint cards).
    - Base64-embeds `.png`/`.jpg`/`.webp` images as `data:` URIs so the `.html` file renders cleanly offline or when shared over email/Slack/Discord with zero broken links.
  - **Zero-Dependency PDF Export (`--pdf`):** Uses locally installed Chromium (`chrome.exe` or `msedge.exe` `--headless=new --print-to-pdf=...`, both verified present on this machine) to compile `docs/USER_MANUAL.pdf` directly from the exported HTML, with graceful warning if no headless browser is available on another machine.
- **CLI Integration (`bin/roberta_cli.py`):**
  - `roberta_cli.py export-manual [--path .] [--input docs/USER_MANUAL.md] [--out docs/USER_MANUAL.html] [--pdf]`
- **Verification (`scripts/verify_roberta.py`):**
  - Add Check #11 verifying HTML export, SVG/PNG embedding, path-traversal blocking, and live `--pdf` generation (`%PDF-` magic header check).

### Explicitly Deferred to Part J
- Multi-route headless screenshot capture (`engine/screen_capturer.py` + `capture` command), `se-manual` skill updates, global plugin sync, and `v0.3.0` release push.

## 2. Applied Patterns & Prior Lessons
- **Zero Extra Package Bloat (`Pre-Flight Gate`):** Using stdlib Python + locally installed `chrome.exe`/`msedge.exe` avoids heavyweight WeasyPrint/GTK/ReportLab/Playwright binaries.
- **Security Hardening (`01-security-hardening.md`):**
  - Path-jail all Markdown image paths inside `project_root` (blocks `../` traversal outside repo).
  - Escape raw text with `html.escape()` so user manual content cannot inject `<script>` tags into exported HTML.
  - Execute headless browser with `subprocess.run([...], shell=False, timeout=30)`.

## 3. Exact Files to Create / Modify
| Action | Path | Purpose / Interface |
| :--- | :--- | :--- |
| Create | `engine/manual_exporter.py` | `export_manual(project_root, input_md=None, output_html=None, export_pdf=False) -> dict` |
| Modify | `bin/roberta_cli.py` | Add `export-manual` subcommand |
| Modify | `scripts/verify_roberta.py` | Add Check #11 testing HTML embedding, path-jail safety & PDF generation |

## 4. Verification Criteria
- [ ] `roberta_cli.py export-manual --path . --pdf` produces `docs/USER_MANUAL.html` (with inlined Blueprint architecture SVG) and valid `docs/USER_MANUAL.pdf`.
- [ ] `scripts/verify_roberta.py` passes **11/11 checks**.
