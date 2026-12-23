# Roberta

**Version:** `v0.7.0`

<p align="center">
  <img src="assets/roberta.png" alt="Roberta" width="420" />
</p>

**Roberta** is a global Software Engineering (SE) Companion, Context Engine, and Blueprint Scribble-Sketch Toolkit packaged as a native **Google Antigravity Plugin**.

She replaces ad-hoc "vibe coding" with disciplined, spec-driven software engineering across every repository you open:

- **Modular Part-by-Part Planning (`Part A` → `Part N`):** Decomposes work into decoupled modules and pauses for your review and approval before writing code.
- **Coding & UI Design DNA Learner:** Scans your reference repos to extract recurring folder conventions, libraries, and color/CSS tokens (strictly ignoring `.env*` and secret files).
- **Living `.se-context/` Documentation:** Maintains `SPEC.md`, `ARCHITECTURE.md`, `PROGRESS.md`, `DECISIONS.md`, and `plans/PART-*.md`.
- **Blueprint Scribble-Sketch & Autonomous Manual Engine:** Traces Python AST & JS/TS imports/routes into Rough.js `.svg` + editable `.excalidraw` maps, executes `.se-context/manual-storyboard.json` across Playwright Web (`mock_routes` + DOM bounding boxes) and CLI Terminal captures, renders numbered `#0B192C` ink wireframes, and compiles dual-theme (`blueprint` | `paper`) Rough.js `.html` & vector `.pdf` manuals via `manual --sync`.
- **6-Pillar Production & AI Readiness + Cross-Agent Sync:** Audits tier-filtered (`[T1]`..`[T3]`) security, resilience, DB, testing, infra, AI safety, and supply-chain guardrails, gates destructive commands (`force_ask`), syncs rules across Antigravity/Codex/Windsurf (`sync-rules`), and enforces `README.md` + `MAJOR.MINOR.PATCH` versioning via lifecycle hooks.

<!-- ROBERTA:ABSTRACT:START -->
![Inspect Roberta unified CLI commands](./docs/manual-assets/step-01.png)

> Global Software Engineering Companion, 6-pillar production readiness auditor, cross-agent rule syncer, and Rough.js Blueprint Scribble-Sketch manual engine for Google Antigravity.
> [Read the Full Illustrated Manual (Markdown)](./docs/USER_MANUAL.md) · [Download Blueprint PDF](./docs/USER_MANUAL.pdf)

### System Architecture
![Roberta System Connector Map](./docs/diagrams/architecture.svg)

### Key Workflows
| ① Roberta CLI & 6-Pillar Production Audit (Step 02) | ② Roberta CLI & 6-Pillar Production Audit (Step 03) |
| :---: | :---: |
| ![Run Roberta 6-pillar Production & AI Readiness Audit](./docs/manual-assets/step-02.png) | ![Verify Semantic Version & README sync status](./docs/manual-assets/step-03.png) |
| *Run Roberta 6-pillar Production & AI Readiness Audit* | *Verify Semantic Version & README sync status* |
<!-- ROBERTA:ABSTRACT:END -->

## Quick Start

```powershell
# 1. Install Python & Node dependencies
uv sync
Set-Location engine; npm.cmd install; Set-Location ..

# 2. Install Roberta globally as an Antigravity Plugin
powershell -ExecutionPolicy Bypass -File scripts\install_global.ps1

# 3. Verify everything passes
.venv\Scripts\python.exe scripts\verify_roberta.py
```

Read the full **[User Manual](docs/USER_MANUAL.md)** for CLI commands, Antigravity skills (`se-init`, `se-plan`, `se-track`, `se-manual`, `se-tour`), and troubleshooting.

## Changelog









- **v0.7.0** (2026-12-23): Part P: readable Blueprint Duotone renderer (zero glyph erosion, median polarity, midtone lift), seeded anti-aliased doodle loops, and curved ink arrows (v0.7.0).
- **v0.6.0** (2026-12-23): Part O: GitHub README Abstract (ROBERTA:ABSTRACT fenced hybrid layout) vs. Full Book (docs/USER_MANUAL.*), featured_in_readme tags, and 3 edge-case safety guards.
- **v0.5.0** (2026-12-22): Parts L-N (v0.5.0): Playwright storyboard capture_engine (mock_routes, DOM boxes, cli_run), Rough.js dual-theme manual_builder (manual --sync --pdf), and cross-agent sync-rules with Windows symlink fallback.
- **v0.4.0** (2026-12-22): Part K: added 06-ai-safety-guardrails.md, PreToolUse destructive-command force_ask gate, and Pillar 6 supply-chain/AI/privacy auditor checks.
- **v0.3.1** (2026-12-20): Add 25s TimeoutExpired guard around npm audit in production_auditor.py.
- **v0.3.0** (2026-12-20): v0.3.0: AST-traced module/route connector maps (diagram --mode ast), standalone Blueprint HTML/PDF manual export (export-manual --pdf), and headless multi-route UI capture (capture --sketch).
- **v0.2.2** (2026-12-14): Ignore Maven/Rust target/ build output and *.min.js vendor bundles in auditor; added baseline coding & UI DNA from 7 repos.
- **v0.2.1** (2026-12-14): Ignore .vscode/ and .idea/ editor folders in repo watcher and .gitignore.
- **v0.2.0** (2026-12-14): Added 5-pillar tiered Production Readiness Engine, automatic MAJOR.MINOR.PATCH README sync, and Antigravity PreToolUse/Stop repo watcher hooks.
