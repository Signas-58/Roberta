---
name: se-manual
description: Generate a Blueprint Scribble-Sketch User Manual (docs/USER_MANUAL.md) with Rough.js/Excalidraw system connector maps and annotated blueprint UI wireframes converted from live screenshots.
---

# Roberta Skill: `se-manual`

Use this skill whenever the user asks to generate a User Manual, visual architecture diagrams, or Blueprint Scribble-Sketch illustrations of an application.

## Visual Standard
- Deep blueprint navy canvas (`#0B192C`) with `#1E3A5F` engineering grid lines
- Crisp white (`#F8FAFC`) and neon-cyan (`#00F3FF`) hand-drawn ink outlines
- Editable `.excalidraw` JSON paired with rendered `.svg` connector maps

## Procedure

1. **Generate Hand-Drawn System Connector Map (`.excalidraw` + `.svg`):**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py diagram --path . --out docs/diagrams --name architecture
   ```

2. **Convert UI Screenshots into Blueprint Ink Sketches (When UI Exists):**
   Capture screenshots of key screens (e.g., via the browser subagent or provided PNGs), optionally define callouts JSON `[{"label": "...", "x": 0.1, "y": 0.1, "w": 0.3, "h": 0.2}]`, and run:
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py sketch --input "<screenshot.png>" --output "docs/sketches/<screen>-sketch.png" --title "<SCREEN TITLE>" --callouts "<callouts.json>"
   ```

3. **Compile `docs/USER_MANUAL.md`:**
   Use `C:\Workspace\Roberta\templates\USER_MANUAL.md.tpl` as the base structure, embed the generated `diagrams/architecture.svg` and `sketches/*.png` images, document configuration/env variable names (never values), and include troubleshooting steps.
