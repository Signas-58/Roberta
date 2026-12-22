# Roberta — Part L Implementation Plan: Storyboard Protocol, Multi-Adapter Capture & Numbered Callout Sketches

> **Status:** Completed & Verified  
> **Created:** 2026-12-23  
> **Managed by:** Roberta SE Toolkit

## 1. Module Scope & Boundaries
### `v0.5.0` Reconciliation Roadmap
- **Part L (This Plan):** Agent-agnostic `.se-context/manual-storyboard.json` schema + template, multi-adapter `engine/capture_engine.py` (Playwright Web interaction + DOM bounding-box extraction using local Chrome/Edge, plus Terminal-to-Image CLI adapter), and numbered `① ② ③` callout upgrades in `engine/sketch_renderer.py`.
- **Part M:** Sketchy Blueprint HTML/PDF Manual Compiler (`templates/blueprint-manual.html.tpl`, inline Rough.js borders, CAD Title Block, `SHEET` print footers, `--theme blueprint|paper`) + unified `roberta_cli.py manual --sync`.
- **Part N:** Agent-agnostic `sync-rules` (`AGENTS.md`, `.windsurfrules`, `CODEX.md`), `se-manual` skill & Definition-of-Done integration, extended verification suite, dogfooding, and **`v0.5.0`** release.

### Owned by Part L
1. **Dependency Check (`pyproject.toml` + `uv`):**
   - Add `playwright` (reusing already-installed `chrome.exe` / `msedge.exe` via `executable_path=` — avoiding a 150MB browser download!) so Roberta can execute real interactive multi-step flows (`goto`, `click`, `fill`, `hover`, `toggle`, `wait`, `viewport`) and measure exact DOM bounding boxes (`locator.bounding_box()`).
   - *(CLI terminal capture uses existing `Pillow` + `subprocess` with `shell=False` — zero extra dependencies required; desktop `mss` kept optional so headless/CI environments never fail.)*
2. **Storyboard Template (`templates/manual-storyboard.json.tpl`):**
   - Standardized declarative schema supporting multiple flows, viewports (`desktop`/`mobile`), and step actions (`goto`, `click`, `fill`, `hover`, `wait`, `cli_run`) with `caption` and `highlight` selector.
   - Update `engine/context_manager.py` (`init_context`) to optionally/cleanly scaffold `manual-storyboard.json` when missing without touching existing `.se-context/` files.
3. **Multi-Adapter Capture Engine (`engine/capture_engine.py`):**
   - **`run_storyboard(project_root, storyboard_path=None, out_dir=None, base_url=None)`:**
     - **Web Adapter (Playwright + Local Chrome/Edge):** Auto-launches dev/start server if configured in `storyboard.json` and `base_url` is not yet reachable (or connects to `base_url`), executes each step (`goto`, `click`, `fill`, `hover`, `wait`), captures raw PNG, extracts pixel bounding boxes `{label, x, y, w, h}` for every `highlight` selector, and cleans up the server process on exit.
     - **CLI Adapter (`cli_run`):** Runs approved project CLI commands in `project_root` (`shell=False`, timeout 20s, SSRF/secret-redacted output) and renders a crisp `#0B192C` terminal frame PNG showing command + output ready for Blueprint Sketching.
   - Writes captured step manifests (`docs/manual-assets/capture-manifest.json`) mapping each flow/step to raw PNG, callout boxes, and final Blueprint Sketch PNG (`docs/manual-assets/step-XX.png`).
4. **Numbered Callout Upgrade (`engine/sketch_renderer.py`):**
   - Upgrade `render_ui_sketch()` to draw clean circled step/component callout numbers (`(1)`, `(2)`, `(3)` / `① ② ③`-style circular ink badges) on both the cyan highlight box and the annotation label, with non-overlapping margin placement when multiple highlights exist on one screen.

### Explicitly Deferred to Parts M & N
- Sketchy Rough.js HTML/PDF manual template (`--theme blueprint | paper`), CAD cover stamp, and `roberta_cli.py manual --sync` (**Part M**).
- `sync-rules` (`AGENTS.md`, `.windsurfrules`, `CODEX.md`), `skills/se-manual/SKILL.md` updates, and **`v0.5.0`** release (**Part N**).

## 2. Exact Files to Create / Modify
| Action | Path | Purpose |
| :--- | :--- | :--- |
| Modify | `pyproject.toml` | Add `playwright` (uses local Chrome/Edge executable) |
| Create | `templates/manual-storyboard.json.tpl` | Declarative storyboard template for Web + CLI flows |
| Modify | `engine/context_manager.py` | Scaffold `.se-context/manual-storyboard.json` on `init` if absent |
| Create | `engine/capture_engine.py` | Multi-adapter storyboard executor (Playwright Web + CLI terminal renderer) |
| Modify | `engine/sketch_renderer.py` | Numbered circular ink callout badges + collision-safe margin layout |
| Modify | `bin/roberta_cli.py` | Add `storyboard` / extend `capture --storyboard` option |

## 3. Production & Security Guardrails (Tier 2 + Checklist 06 + Windows Edge Cases)
- **Mock API Interception:** Optional `mock_routes` in `manual-storyboard.json` registers Playwright `page.route()` interceptors so interactive captures never spam live external APIs (e.g., Brevo/SMS).
- **Coordinate Accuracy:** Uses `full_page=False`, calls `scroll_into_view_if_needed()`, and passes `device_scale_factor` alongside CSS DOM bounding boxes so `sketch_renderer.py` aligns numbered badges accurately.
- **Windows Server & Process Safety:** Reuses an already-reachable `base_url` when live; if `capture_engine.py` starts a local server, kills the full process tree in `finally` via `taskkill /F /T /PID` (no zombie Node/Python processes).
- **No Duplicate Dead Modules:** `capture_engine.py` owns both static `capture_routes()` and storyboard `run_storyboard()`; `screen_capturer.py` delegates directly to `capture_engine.py` as a clean backwards-compatible facade.
- **SSRF, Shell & Secret Redaction (`01`/`06`):** Validates all URLs via `validate_capture_url()`, runs `cli_run` via `shlex.split()` + `shell=False` (blocking destructive commands), and redacts API keys/tokens before rendering CLI PNGs.

## 4. Verification Criteria
- [ ] `uv sync` installs `playwright` cleanly in `.venv/`.
- [ ] Running `capture_engine.run_storyboard()` against a local mock HTML app with `goto`, `fill`, `click`, `wait`, `highlight` + a `cli_run` step captures multiple interactive screenshots, extracts real DOM bounding boxes, and renders numbered Blueprint Sketches (`step-01.png`, `step-02.png`, ...).
- [ ] Existing 13/13 checks in `scripts/verify_roberta.py` continue to pass cleanly.
