---
name: se-manual
description: Generate a Blueprint Scribble-Sketch User Manual (docs/USER_MANUAL.md, .html, and .pdf) with AST-traced Rough.js/Excalidraw system connector maps and automated headless UI route sketches.
---

# Roberta Skill: `se-manual`

Use this skill whenever the user asks to generate a User Manual, visual architecture diagrams, or Blueprint Scribble-Sketch illustrations of an application.

## Visual Standard
- Deep blueprint navy canvas (`#0B192C`) with `#1E3A5F` engineering grid lines
- Crisp white (`#F8FAFC`) and neon-cyan (`#00F3FF`) hand-drawn ink outlines
- Editable `.excalidraw` JSON paired with rendered `.svg` connector maps
- Shareable standalone Blueprint `.html` & `.pdf` handouts

## Procedure

1. **Generate AST-Traced Hand-Drawn System Connector Map (`.excalidraw` + `.svg`):**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py diagram --path . --out docs/diagrams --name architecture --mode ast
   ```

2. **Capture Live Routes & Render Blueprint Ink Sketches (When UI Exists):**
   For running local dev servers (`http://localhost:3000`, etc.), capture desktop (`1440x900`) or mobile (`390x844`) views and convert them straight into Blueprint wireframes:
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py capture --urls "http://localhost:3000/" --out-dir docs/sketches --viewport desktop --sketch
   ```
   Or convert an existing screenshot PNG manually with optional callout annotations (`[{"label": "...", "x": 0.1, "y": 0.1, "w": 0.3, "h": 0.2}]`):
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py sketch --input "<screenshot.png>" --output "docs/sketches/<screen>-sketch.png" --title "<SCREEN TITLE>" --callouts "<callouts.json>"
   ```

3. **Compile `docs/USER_MANUAL.md` & Export Standalone HTML / PDF:**
   Use `C:\Workspace\Roberta\templates\USER_MANUAL.md.tpl` as the base structure, embed `diagrams/architecture.svg` and `sketches/*.png`, document env variable names (never values), and export shareable handouts:
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py export-manual --path . --pdf
   ```
