# Roberta — Architecture (`ARCHITECTURE.md`)

> **Last Updated:** 2026-12-23  
> **Managed by:** Roberta SE Toolkit

## 1. System Overview
Roberta is structured as a portable **Google Antigravity Plugin** backed by a lightweight **Python 3.11+ / Node.js 22** CLI engine. The source repository (`c:\Workspace\Roberta`) is synced globally into `~/.gemini/config/plugins/roberta/` so it activates across all workspaces.

## 2. Module Map & Boundaries
| Module | Responsibility | Entry Point / Key Files | Dependencies |
| :--- | :--- | :--- | :--- |
| **CLI Orchestrator** | Unified command router for context, plans, DNA, sketches, diagrams, and audits | `bin/roberta_cli.py` | Python stdlib + `engine.*` |
| **Context Manager** | Scaffolds & updates `.se-context/*.md` and `plans/PART-*.md` | `engine/context_manager.py`, `templates/*.tpl` | Python stdlib |
| **Pattern Learner** | Scans reference repos to extract stack, folder, and UI token DNA | `engine/pattern_learner.py` | Python stdlib |
| **Grid Generator** | Deterministically generates the `#0B192C` engineering grid canvas | `engine/grid_generator.py` | `pillow`, `numpy` |
| **Sketch Renderer** | Converts UI screenshots into blueprint ink wireframes | `engine/sketch_renderer.py` | `pillow`, `opencv-python-headless`, `numpy` |
| **Manual Builder** | Compiles Full Book (`USER_MANUAL.md`/`.html`/`.pdf`) + fenced `README.md` Abstract (`ROBERTA:ABSTRACT`) with AST/storyboard visuals | `engine/manual_builder.py`, `engine/manual_exporter.py`, `templates/blueprint-manual.html.tpl` | Playwright, local `roughjs` |
| **Screen Capturer / Storyboard** | Playwright Web flow capture (`mock_routes` + DOM boxes) & redacted CLI terminal captures | `engine/capture_engine.py`, `engine/screen_capturer.py` | `playwright`, `pillow` (+ local Chrome/Edge) |
| **Diagram Generator** | Extracts AST import/route graph (`ast_graph.py`) and emits `.excalidraw` JSON + Rough.js Blueprint SVGs | `engine/ast_graph.py`, `engine/diagram_generator.js` | Python `ast`, Node.js, `roughjs` |
| **Drift Auditor** | Detects undocumented routes, dep drift, and secret risks | `engine/drift_auditor.py` | Python stdlib |
| **Production Auditor** | 6-pillar tier-filtered (`[T1]`..`[T3]`) security, resilience, DB, testing, infra, AI & supply-chain scanner | `engine/production_auditor.py` | Python stdlib (+ optional `npm.cmd audit`) |
| **Version & Safety Watcher** | SemVer README sync, storyboard route watcher, cross-agent `sync-rules`, `Stop`/`PreToolUse` gates | `engine/version_manager.py`, `engine/rule_sync.py`, `hooks.json`, `hooks/roberta_hook.py` | Python stdlib + `git` |
| **Production Checklists** | 6-pillar tier-filtered (`[T1]`..`[T3]`) engineering, AI safety & supply-chain checklists | `checklists/01..06*.md` | Loaded on demand by `se-plan` / `audit --prod` |
| **Antigravity Plugin** | Global rules, modular planning gates, on-demand skills & installer | `plugin.json`, `rules/AGENTS.md`, `skills/*/SKILL.md`, `scripts/install_global.ps1` | Antigravity Plugin Loader |

## 3. Data & Execution Flow
1. User/Agent invokes `roberta_cli.py <subcommand>` (or an Antigravity skill triggers it).
2. `init` / `plan` / `track` / `decide` read `templates/*.tpl` and mutate `.se-context/` in the target workspace.
3. `learn` traverses approved reference repositories (skipping `.env*`/secret files) and writes `dna-profile.json`, `frontend-dna.md`, and `backend-dna.md`.
4. *(Part B)* `sketch` and `diagram` render visual assets on `assets/blueprint-grid.png` for `docs/USER_MANUAL.md`.
