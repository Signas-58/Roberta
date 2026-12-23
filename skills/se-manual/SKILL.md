---
name: se-manual
description: Generate a Sketchy Blueprint User Manual (docs/USER_MANUAL.md, .html, and vector .pdf in blueprint or paper themes) with AST-traced Rough.js/Excalidraw maps and Playwright storyboard captures.
---

# Roberta Skill: `se-manual`

Use this skill whenever building or updating user manuals, visual flows, or Blueprint Scribble-Sketch documentation. **Role split:** You (the Agent) act as the **Director** by defining user flows in `.se-context/manual-storyboard.json`; Roberta acts as the **Camera & Publisher** via `manual --sync`.

## Visual Standard (Abstract vs. Full Book)
- **GitHub Abstract (`README.md`):** Fenced cleanly inside `<!-- ROBERTA:ABSTRACT:START --> ... <!-- ROBERTA:ABSTRACT:END -->` using a hybrid layout (full-width Hero sketch + concise 2-line abstract + Full Book links + scriptless `docs/diagrams/architecture.svg` + up to 2 side-by-side workflow highlights). Custom README prose outside the markers is never overwritten.
- **Full Illustrated Book (`docs/USER_MANUAL.md`, `.html`, `.pdf`):** Contains every captured flow step, CAD Title Block cover stamp, and `SHEET` footers in `--theme blueprint` (`#0B192C` + `#00F3FF`) or ink-saver `--theme paper` (`#F8FAFC` + `#1E3A8A`), with numbered circular badges (`1`, `2`, `3`) aligned to CSS DOM bounding boxes (`mock_routes` prevents live API spam).

## Procedure

1. **Author or Update `.se-context/manual-storyboard.json`:**
   Define optional `"abstract"`, `base_url`, optional `start_command`, `mock_routes` (for `POST /api/*`), and sequential `flows`:
   - Web steps: `goto`, `click`, `fill`, `hover`, `toggle`, `wait`, `viewport` (`desktop` / `mobile`), with `highlight` CSS selector(s)
   - CLI/AI steps: `cli_run` (captures styled, secret-redacted terminal output PNGs)
   - README Abstract selection: set `"featured_in_readme": "hero"` on the main hero step and `"featured_in_readme": "highlight"` (or `true`) on up to 2 secondary workflow steps (falls back to Step 1 as Hero when omitted).

2. **Run Unified Manual Sync (`AST Map` + `Storyboard Capture` + `Full Book HTML/PDF` + `README Abstract`):**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py manual --sync --path . --pdf --theme blueprint
   ```
   *(Pass `--theme paper` for physical print handouts, `--skip-capture` to recompile docs without launching a browser, or `--no-readme` to leave `README.md` untouched.)*

3. **Custom Annotated Screenshots (Optional Ad-Hoc):**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py sketch --input "<screenshot.png>" --output "docs/sketches/<screen>-sketch.png" --title "<TITLE>" --callouts "<callouts.json>"
   ```
