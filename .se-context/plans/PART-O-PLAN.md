# Roberta — Part O Implementation Plan: GitHub README Abstract vs. Full Illustrated Book (`manual --sync`)

> **Status:** Completed & Verified  
> **Created:** 2026-12-23  
> **Project Tier:** Tier 2 (Full-Stack / CLI + Antigravity Plugin)  
> **Managed by:** Roberta SE Toolkit

---

## 1. Module Scope & Boundaries

### Owned by Part O
1. **Storyboard Highlight Tagging (`engine/capture_engine.py` + `templates/manual-storyboard.json.tpl`):**
   - Propagate optional `"featured_in_readme"` (`"hero"` | `"highlight"` | `true` | `false`) from `.se-context/manual-storyboard.json` steps into each step entry in `docs/manual-assets/capture-manifest.json`.
   - Document `"featured_in_readme": "hero"` in `templates/manual-storyboard.json.tpl` so newly initialized storyboards inherit the convention.
2. **Non-Destructive Hybrid GitHub README Abstract (`engine/manual_builder.py` + `bin/roberta_cli.py`):**
   - Add pure helper functions inside `engine/manual_builder.py` to separate **The Abstract (`README.md`)** from **The Full Book (`docs/USER_MANUAL.md`, `.html`, `.pdf`)**:
     - `_merge_storyboard_featured_flags(steps, sb_path)`: overlays any `"featured_in_readme"` tags from `.se-context/manual-storyboard.json` onto manifest steps so `--skip-capture` still respects newly tagged highlights without re-running the browser.
     - `_select_readme_visuals(steps, project_root)`: selects **1 Hero step** (`"hero"`, or first truthy/`"highlight"` if `"hero"` omitted, or `steps[0]` fallback when none tagged) and up to **2 secondary Workflow Highlight steps** (`"highlight"` or `true`, excluding Hero), validating every path stays inside `project_root` via `_is_within_root()`.
     - `_render_readme_abstract_block(...)`: builds the fenced block between `<!-- ROBERTA:ABSTRACT:START -->` and `<!-- ROBERTA:ABSTRACT:END -->` using a **Hybrid GitHub Layout** with GitHub-safe relative `./` POSIX paths:
       1. Full-width Hero Blueprint Sketch (`./docs/manual-assets/step-XX.png`).
       2. Crisp 2-line project summary (sourced from `.se-context/SPEC.md`) + direct links to **[Read the Full Illustrated Manual (Markdown)](./docs/USER_MANUAL.md)** and **[Download Blueprint PDF](./docs/USER_MANUAL.pdf)** (omitting the PDF link cleanly if no PDF file exists yet).
       3. Full-width **System Connector Map** (`### System Architecture` + `./docs/diagrams/architecture.svg`) after verifying zero `<script>` tags exist inside the SVG.
       4. Side-by-side **2-column Workflow Highlights table** (`### Key Workflows`) for 1–2 secondary sketches with escaped `|` / newlines so Markdown rendering never breaks.
     - `sync_readme_abstract(...)`: replaces content strictly between `<!-- ROBERTA:ABSTRACT:START -->` and `<!-- ROBERTA:ABSTRACT:END -->` while preserving all manual README prose, shields/badges, portraits, Quick Start, and Changelog outside the markers. When markers are absent in an existing `README.md`, inserts the fenced block cleanly right after the top `# Title` + immediate `**Version:**` / badge preamble.
   - Invoke `sync_readme_abstract()` inside `sync_manual(..., sync_readme: bool = True)` by default, add `--no-readme` opt-out flag to `roberta_cli.py manual`, and expose `readme_updated` / `readme_path` in the CLI output and JSON payload.
3. **Watcher, Hook & Skill Integration (`engine/version_manager.py`, `hooks/roberta_hook.py`, `skills/se-manual/SKILL.md`, `rules/AGENTS.md`):**
   - Update `check_readme_sync()` to report `readme_has_abstract` and `abstract_needs_sync` (triggered only when `.se-context/manual-storyboard.json` + `docs/USER_MANUAL.md` exist yet `README.md` lacks the `ROBERTA:ABSTRACT` fence or storyboard/manual assets changed without `README.md` updating).
   - Update `hooks/roberta_hook.py` (`PreToolUse` and `Stop`) so sync reminders cover both `README.md` Abstract markers and `docs/USER_MANUAL.*` without affecting non-manual repos.
   - Update `skills/se-manual/SKILL.md` and `rules/AGENTS.md` (keeping `rules/AGENTS.md` strictly `< 700` tokens).
4. **Verification, Dogfooding & `v0.6.0` Release:**
   - Add Check #17 in `scripts/verify_roberta.py` covering backward-compatible `"hero"` / `"highlight"` / `true` / fallback selection, `--skip-capture` flag merging, pipe escaping in table captions, non-destructive preservation of custom README prose across both `manual --sync` and `release --bump patch`, and `check_readme_sync()` / `Stop` hook detection.
   - Dogfood `"featured_in_readme"` inside `Roberta`'s `.se-context/manual-storyboard.json` and fence `README.md`, run `manual --sync --pdf`, bump `v0.5.0 -> v0.6.0`, sync globally via `scripts/install_global.ps1`, and run full verification (`17/17` + `100/100` `audit --prod`).

### Deferred (Out of Scope for Part O)
- Rolling out `"featured_in_readme"` tags and re-syncing `README.md` in `C:\Workspace\portfolio` (`tsakane.co.zw`) — will be proposed as a small follow-up once Roberta `v0.6.0` is verified and installed globally.

---

## 2. Exact Files to Create / Modify & Key Interfaces

| Action | Path | Purpose |
| :--- | :--- | :--- |
| Modify | `engine/capture_engine.py` | Propagate optional `featured_in_readme` onto manifest step records in `run_storyboard()` |
| Modify | `templates/manual-storyboard.json.tpl` | Add `"featured_in_readme": "hero"` example on starter step |
| Modify | `engine/manual_builder.py` | Add `_merge_storyboard_featured_flags()`, `_select_readme_visuals()`, `sync_readme_abstract()`, and wire `sync_readme` into `sync_manual()` |
| Modify | `bin/roberta_cli.py` | Add `--no-readme` flag to `manual` subcommand and surface README sync status in `cmd_manual()` |
| Modify | `engine/version_manager.py`, `hooks/roberta_hook.py` | Add `readme_has_abstract` & `abstract_needs_sync` checks and concise `Stop`/`PreToolUse` guidance |
| Modify | `skills/se-manual/SKILL.md`, `rules/AGENTS.md` | Document Abstract vs. Full Book split and `featured_in_readme` (`< 700` tokens in `AGENTS.md`) |
| Modify | `scripts/verify_roberta.py` | Add Check #17 verifying full Abstract vs. Full Book pipeline and non-destructive markers |
| Modify | `.se-context/manual-storyboard.json`, `README.md`, `docs/USER_MANUAL.*`, `.se-context/*` | Dogfood Abstract vs. Full Book on `Roberta` itself and release **`v0.6.0`** |

### Key Interfaces (`engine/manual_builder.py`)
```python
README_ABSTRACT_START = "<!-- ROBERTA:ABSTRACT:START -->"
README_ABSTRACT_END = "<!-- ROBERTA:ABSTRACT:END -->"

def sync_readme_abstract(
    project_root: Path,
    steps: list[dict[str, Any]],
    overview: str = "",
    has_diagram: bool = False,
) -> dict[str, Any]: ...
```
Updated `sync_manual()` signature:
```python
def sync_manual(
    project_root: Path,
    theme: str = "blueprint",
    export_pdf: bool = False,
    run_capture: bool = True,
    base_url: str | None = None,
    sync_readme: bool = True,
) -> dict[str, Any]: ...
```

---

## 3. Applied Patterns & Prior Lessons
- **Backward-Compatible Mixed Typing:** Accepting `"hero"`, `"highlight"`, or boolean `true` for `featured_in_readme` avoids forcing rigid schemas onto existing storyboards and falls back cleanly to `steps[0]` when untagged.
- **Deterministic Marker Fencing (`version_manager.py` lesson):** Just as `README_VERSION_LINE_RE` only edits the header version line and `## Changelog`, `sync_readme_abstract()` only touches content strictly inside `<!-- ROBERTA:ABSTRACT:START --> ... <!-- ROBERTA:ABSTRACT:END -->` (supporting user-placed markers or clean insertion below the top badge preamble).
- **GitHub-Safe Static Visuals:** Reuses `diagram_generator.js` pure-path SVG output (verified free of `<script>`) and relative `./docs/...` POSIX paths so images render on both GitHub Light and Dark themes.
- **Token Discipline:** Global `rules/AGENTS.md` stays well below `700` tokens (Antigravity limit `1,500`).

---

## 4. Production & Security Guardrails (Tier 2)
- **Path Traversal Guard:** Every resolved image/manual/diagram path referenced in the README Abstract is verified inside `project_root` via `_is_within_root()` before Markdown emission.
- **SVG Script Guard:** Rejects/strips `<script>` blocks when validating `docs/diagrams/architecture.svg` for README embedding.
- **Non-Destructive Guarantee & Fail-Open Hooks:** Custom `README.md` content outside markers is preserved byte-for-byte; `hooks/roberta_hook.py` continues failing open (`print("{}")`) on unexpected errors.
- **Zero New Dependencies:** Uses Python stdlib only (`re`, `json`, `pathlib`).

---

## 5. Concrete Verification Criteria
- [ ] `c:\Workspace\Roberta\.venv\Scripts\python.exe c:\Workspace\Roberta\scripts\verify_roberta.py` passes **17/17 checks** cleanly.
- [ ] `roberta_cli.py manual --sync --path c:\Workspace\Roberta --pdf --theme blueprint` updates **both** `README.md` (inside `<!-- ROBERTA:ABSTRACT:START/END -->`) and `docs/USER_MANUAL.*` (`%PDF-1.4` verified).
- [ ] Visual inspection confirms `README.md` preserves custom intro/portrait/Quick Start/Changelog blocks and `USER_MANUAL.pdf` cover displays `v0.6.0`.
- [ ] `roberta_cli.py audit --path c:\Workspace\Roberta --prod` passes with **`100/100`** (`0` findings, `Architecture Drift: PASS`).
- [ ] `rules/AGENTS.md` verified under **`700` tokens** and `scripts\install_global.ps1` synced globally.
