# Roberta — User Manual

> **Generated:** 2026-12-20  
> **Visual Style:** Roberta Blueprint Scribble-Sketch (`#0B192C` Navy + `#00F3FF` Cyan Ink)

## 1. Overview
**Roberta** is a global Software Engineering (SE) Companion and Google Antigravity Plugin designed to replace ad-hoc "vibe coding" with disciplined, spec-driven software engineering.

Across every repository you open in Antigravity, Roberta:
1. **Enforces Modular Part-by-Part Planning (`Part A` → `Part N`):** Decomposes features into decoupled modules and pauses for your discussion and approval before writing code.
2. **Learns Your Coding & Design DNA:** Scans approved reference repos to extract stack libraries, directory layouts, and UI color/CSS tokens (while strictly ignoring `.env*` and secret files).
3. **Maintains Living `.se-context/` Docs:** Keeps `SPEC.md`, `ARCHITECTURE.md`, `PROGRESS.md`, `DECISIONS.md`, and `plans/PART-*.md` current.
4. **Generates Blueprint Scribble-Sketch Visuals:** Converts UI screenshots into `#0B192C` loose-ink wireframes and renders Rough.js + editable `.excalidraw` system connector maps.
5. **Audits Drift & Secrets:** Flags undocumented modules/routes and catches accidental hardcoded secrets before they ship.

---

## 2. System Architecture Map

![Roberta System Connector Map](diagrams/architecture.svg)

*Editable Excalidraw source:* [docs/diagrams/architecture.excalidraw](diagrams/architecture.excalidraw)

---

## 3. Using Roberta in Google Antigravity

Once installed globally via `scripts/install_global.ps1` into `~/.gemini/config/plugins/roberta/`, Roberta's lean constitution (`rules/AGENTS.md`) and 5 on-demand skills activate automatically across all workspaces:

| Skill | When to Use | Example Prompt |
| :--- | :--- | :--- |
| **`se-init`** | Start a project or learn reference DNA | *"Initialize SE context for this repo and learn patterns from my portfolio."* |
| **`se-plan`** | Before coding any multi-file feature | *"Decompose this dashboard into Part A to Part C and draft Part A Implementation Plan."* |
| **`se-track`** | After completing a milestone or ADR | *"Update progress, log our database decision, and run a drift audit."* |
| **`se-manual`** | Generate visual docs & diagrams | *"Generate the Blueprint User Manual and system connector map."* |
| **`se-tour`** | Returning to a repo after time away | *"Give me a senior tech-lead tour of this project."* |

---

## 4. Direct CLI Reference

Invoke Roberta's CLI directly using her isolated `uv` environment:

```powershell
# Initialize .se-context/ in a project
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py init --path . --name MyApp

# Create a Part A Implementation Plan
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py plan --part A --title "Core Engine" --path .

# Learn coding & UI DNA from reference repositories
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py learn --repos "C:\Workspace\RepoA" "C:\Workspace\RepoB"

# Generate AST-traced Rough.js Blueprint SVG + editable .excalidraw connector map
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py diagram --path . --out docs/diagrams --mode ast

# Capture live web routes via headless Chrome/Edge and turn them into Blueprint sketches
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py capture --urls "http://localhost:3000/" --out-dir docs/sketches --viewport desktop --sketch

# Convert an existing UI screenshot into a Blueprint Scribble-Sketch wireframe
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py sketch --input screen.png --output docs/sketches/screen-sketch.png --title "DASHBOARD"

# Export docs/USER_MANUAL.md to standalone Blueprint HTML + PDF
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py export-manual --path . --pdf

# Check or bump Semantic Version (MAJOR.MINOR.PATCH) & sync README.md
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py release --check --path .
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py release --bump minor --summary "Describe milestone" --path .

# Audit architecture drift & hardcoded secret risks
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py audit --path .

# Run 6-pillar tier-filtered Production & AI Readiness Audit (with optional --tier 1|2|3 and --deps)
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py audit --path . --prod --deps

# Run a tech-lead onboarding tour
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py tour --path . --with-diagram
```

---

## 5. Configuration & Maintenance

- **Sync Global Plugin After Local Edits:**
  ```powershell
  powershell -ExecutionPolicy Bypass -File C:\Workspace\Roberta\scripts\install_global.ps1
  ```
- **Run Self-Verification Suite:**
  ```powershell
  C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\scripts\verify_roberta.py
  ```

---

## 6. Troubleshooting

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| `npm.ps1 cannot be loaded` on Windows | PowerShell ExecutionPolicy blocks `.ps1` wrappers | Use `npm.cmd install` inside `engine/` |
| `diagram` fails with `Cannot find package 'roughjs'` | Node dependencies not installed in `engine/` | Run `Set-Location engine; npm.cmd install` |
| `audit` returns `FAIL` | Potential hardcoded secret detected in a tracked file | Move the secret to `.env` (gitignored) and re-run `audit` |
| Plugin edits not reflected in other workspaces | Global copy in `~/.gemini/config/plugins/roberta/` is stale | Re-run `scripts/install_global.ps1` |
