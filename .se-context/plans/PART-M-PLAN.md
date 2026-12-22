# Roberta — Part M Implementation Plan: Sketchy Blueprint HTML/PDF Manual Compiler & `manual --sync`

> **Status:** Completed & Verified  
> **Created:** 2026-12-23  
> **Managed by:** Roberta SE Toolkit

## 1. Module Scope & Boundaries
### Owned by Part M
1. **Sketchy Blueprint HTML Template (`templates/blueprint-manual.html.tpl`):**
   - Dual themes via `--theme blueprint|paper`:
     - `blueprint` (default): `#0B192C` deep navy canvas, `#1E3A5F` engineering grid, `#F8FAFC` white + `#00F3FF` cyan ink.
     - `paper` (ink-saver physical printing): `#F8FAFC` drafting paper, `#CBD5E1` light grid, `#1E3A8A` cobalt blueprint ink.
   - **CAD Title Block Stamp:** Cover header displaying Project Name, Version (`SemVer`), Project Tier, Author, Date, and Generator stamp.
   - **Inline Local Rough.js Borders:** Embeds local `roughjs` (`engine/node_modules/roughjs/bundled/rough.js`) inline so HTML renders sketchy hand-drawn SVG borders around the CAD Title Block, figures, tables, blockquotes, and code blocks **100% offline**.
   - **Drafting-Desk Typography & Running Sheet Footers:** Clean font stack with offline fallbacks, `@page` `SHEET` page numbering (`counter(page) " / " counter(pages)`), and `break-inside: avoid` on diagrams/step cards.
2. **Unified Manual Compiler (`engine/manual_builder.py` + `manual_exporter.py` facade):**
   - Consolidates `manual_exporter.py` into `manual_builder.py` (turning `manual_exporter.py` into a thin backwards-compatible re-export facade so there is zero duplicate code).
   - Uses Playwright (`page.pdf(format="A4", print_background=True, prefer_css_page_size=True)`) on local Chrome/Edge so inline Rough.js JS executes completely before PDF rendering (with clean fallback if needed).
   - Implements **`sync_manual(project_root, theme="blueprint", export_pdf=False, run_capture=True, base_url=None)`**:
     1. Generates AST-traced connector map (`docs/diagrams/architecture.svg` + `.excalidraw`).
     2. Executes `.se-context/manual-storyboard.json` (when present & `run_capture=True`) to generate numbered `docs/manual-assets/step-XX.png` sketches.
     3. Builds/updates `docs/USER_MANUAL.md` with System Overview, Architecture Map, Illustrated Storyboard Flows (`step-XX.png` + captions), Env Vars, and Troubleshooting.
     4. Compiles `docs/USER_MANUAL.html` and optional `docs/USER_MANUAL.pdf`.
3. **CLI Integration (`bin/roberta_cli.py`):**
   - Add `roberta_cli.py manual --sync [--path .] [--pdf] [--theme blueprint|paper] [--base-url ...] [--skip-capture] [--json]`.
   - Extend `export-manual` with `--theme blueprint|paper`.

### Explicitly Deferred to Part N
- `sync-rules` (`AGENTS.md`, `.windsurfrules`, `CODEX.md` with Windows symlink fallback), `se-manual` & Definition-of-Done storyboard hook updates, **`v0.5.0`** release, global sync, and GitHub push.

## 2. Exact Files to Create / Modify
| Action | Path | Purpose |
| :--- | :--- | :--- |
| Create | `templates/blueprint-manual.html.tpl` | Sketchy Rough.js HTML/PDF manual template (`blueprint` + `paper` themes) |
| Create | `engine/manual_builder.py` | Markdown/storyboard compiler + inline Rough.js HTML + Playwright PDF exporter |
| Modify | `engine/manual_exporter.py` | Thin backwards-compatible facade delegating to `engine/manual_builder.py` |
| Modify | `bin/roberta_cli.py` | Add `manual --sync` and `--theme` option on `export-manual` |
| Modify | `scripts/verify_roberta.py` | Verify Check #15 (`manual --sync --pdf --theme paper` + Rough.js inline + CAD block) |

## 3. Production & Security Guardrails (Tier 2 + Checklist 06)
- **Offline Self-Contained Assets:** Inline local `roughjs` bundle (check `roughjs/bundled/` path before writing) rather than external CDNs.
- **XSS & Path-Jail Preserved:** Retains full `html.escape()` and `project_root` path jailing on all embedded images.
- **New Dependencies:** Zero (reuses installed `playwright` + `roughjs`).

## 4. Verification Criteria
- [ ] `roberta_cli.py manual --sync --pdf --theme blueprint` and `--theme paper` both emit self-contained `.html` with inline Rough.js SVG borders + CAD Title Block and valid `%PDF-` files.
- [ ] `scripts/verify_roberta.py` passes **15/15 checks**.
