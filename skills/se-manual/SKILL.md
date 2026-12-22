---
name: se-manual
description: Generate a Sketchy Blueprint User Manual (docs/USER_MANUAL.md, .html, and vector .pdf in blueprint or paper themes) with AST-traced Rough.js/Excalidraw maps and Playwright storyboard captures.
---

# Roberta Skill: `se-manual`

Use this skill whenever building or updating user manuals, visual flows, or Blueprint Scribble-Sketch documentation. **Role split:** You (the Agent) act as the **Director** by defining user flows in `.se-context/manual-storyboard.json`; Roberta acts as the **Camera & Publisher** via `manual --sync`.

## Visual Standard
- Deep blueprint navy (`#0B192C`) + cyan (`#00F3FF`) in `--theme blueprint`, or ink-saver vellum (`#F8FAFC`) + cobalt (`#1E3A8A`) in `--theme paper`
- Inline local `Rough.js` hand-drawn borders, CAD Title Block cover stamp, and `SHEET` print footers
- Numbered circular ink badges (`1`, `2`, `3`) aligned to CSS DOM bounding boxes (with `mock_routes` preventing live API spam)

## Procedure

1. **Author or Update `.se-context/manual-storyboard.json`:**
   Define `base_url`, optional `start_command`, `mock_routes` (for `POST /api/*`), and sequential `flows`:
   - Web steps: `goto`, `click`, `fill`, `hover`, `toggle`, `wait`, `viewport` (`desktop` / `mobile`), with `highlight` CSS selector(s)
   - CLI/AI steps: `cli_run` (captures styled, secret-redacted terminal output PNGs)

2. **Run Unified Manual Sync (`AST Map` + `Storyboard Capture` + `Rough.js HTML/PDF`):**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py manual --sync --path . --pdf --theme blueprint
   ```
   *(Pass `--theme paper` for physical print handouts, or `--skip-capture` to recompile docs without launching a browser.)*

3. **Custom Annotated Screenshots (Optional Ad-Hoc):**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py sketch --input "<screenshot.png>" --output "docs/sketches/<screen>-sketch.png" --title "<TITLE>" --callouts "<callouts.json>"
   ```
