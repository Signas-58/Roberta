# Roberta — Part H Implementation Plan: AST-Level Import, Route & Dependency Graph Mapper

> **Status:** Completed & Verified  
> **Created:** 2026-12-20  
> **Managed by:** Roberta SE Toolkit

## 1. Module Scope & Boundaries
### Overall `v0.3.0` Roadmap
- **Part H (This Plan):** AST-Level Import, Route & External Integration Graph Mapper (`engine/ast_graph.py` + `engine/diagram_generator.js` enhancements + `roberta_cli.py diagram --mode ast|folders|auto`)
- **Part I:** HTML & PDF Blueprint User Manual Exporter (`engine/manual_exporter.py` + `roberta_cli.py export-manual`)
- **Part J:** Multi-Route Headless Screen Capture Pipeline (`engine/screen_capturer.py` + `roberta_cli.py capture` + `se-manual` integration + `v0.3.0` verification & GitHub release)

### Owned by Part H
- **`engine/ast_graph.py`:** Pure-Python stdlib analyzer (`ast` for Python + structured import/route/fetch extraction for `.ts`/`.tsx`/`.js`/`.jsx`/`.mjs`) that scans a project and builds a real module-dependency graph:
  - **Layer 0 (Entry / UI / Routes):** CLI entry points (`bin/*.py`, `main.py` with `__main__`), Next.js App Router pages (`app/**/page.tsx`), React components importing APIs, and API routes (`app/api/**/route.ts`, FastAPI `@app.(get|post|...)` / Flask `@*.route`).
  - **Layer 1 (Core Modules / Services):** Internal Python/JS/TS modules with **real AST-verified import edges** (e.g., `roberta_cli.py -> context_manager.py`, `production_auditor.py -> drift_auditor.py`), not generic all-to-all layer wiring!
  - **Layer 2 (Storage, Assets & External APIs):** Detected databases/ORMs (`prisma`, `sqlalchemy`, `sqlite3`, `psycopg`), external HTTP endpoints/SDKs (e.g., `openai`, `anthropic`, `brevo`, `roughjs`, `opencv`, outbound `fetch()`/`requests` hosts), and templates/assets.
  - Exposes `build_ast_graph(project_root: Path, max_nodes: int = 18) -> dict` returning the exact JSON schema accepted by `diagram_generator.js --spec`, complete with `edges` carrying optional `label` (e.g., `"imports"`, `"calls /api/..."`, `"writes"`).
- **`engine/diagram_generator.js` Enhancements:**
  - Support dynamic `width` / `height` from `--spec`, multi-direction routing (vertical & same-row curved connectors), optional `edge.label` badges on connector paths, and clean truncation/node cap so dense repos stay crisp and legible.
- **CLI Integration (`bin/roberta_cli.py`):**
  - Extend `diagram` with `--mode {auto,ast,folders}` (default `auto`: uses AST graph when code files exist, falling back cleanly to `folders` on empty/non-code repos) and `--max-nodes` (default `18`).

### Explicitly Deferred to Parts I & J
- HTML/PDF compilation of `docs/USER_MANUAL.md` (**Part I**).
- Multi-route headless screenshot capture via Chrome/Edge (**Part J**).

## 2. Applied Patterns & Prior Lessons
- **Zero Heavy Parser Bloat:** Python's built-in `ast` handles Python files with 100% accuracy; structured ESM/CJS `import`/`require` + Next.js/FastAPI route pattern matching handles JS/TS without pulling Babel/TypeScript compiler packages into Roberta.
- **Legibility Cap (`max_nodes`):** Grouping/ranking by in-degree + out-degree prevents unreadable "spaghetti diagrams" on large repos like `Qualification-Verification-System`.
- **Reusing Existing `--spec` Contract:** `diagram_generator.js` already reads `--spec <json>`, keeping Python analysis decoupled from Rough.js rendering.

## 3. Exact Files to Create / Modify
| Action | Path | Purpose / Interface |
| :--- | :--- | :--- |
| Create | `engine/ast_graph.py` | `build_ast_graph(project_root: Path, max_nodes: int = 18) -> dict` |
| Modify | `engine/diagram_generator.js` | Support edge labels, dynamic node layout/spacing & `--spec` enhancements |
| Modify | `bin/roberta_cli.py` | Add `--mode {auto,ast,folders}` and `--max-nodes` to `diagram` |
| Modify | `scripts/verify_roberta.py` | Verify AST graph extraction & traced edges (e.g., `roberta_cli -> context_manager`) |

## 4. Production & Security Guardrails (Tier 2)
- **Secret & Path Safety (`01-security-hardening.md`):** Skip `.env*`, `*secret*`, `.git/`, `.venv/`, `node_modules/`, and `target/`; never embed env variable values or URL query tokens in node sublabels.
- **Subprocess Safety (`01-security-hardening.md`):** Invoke `node` with list arguments (`shell=False`) and explicit temp file cleanup (`tempfile.TemporaryDirectory`) when passing `--spec`.
- **Observability / Testing (`04-testing-observability.md`):** Add explicit assertions in `scripts/verify_roberta.py` verifying real AST-traced edges exist in both `.excalidraw` and `.svg`.

## 5. Pre-Flight Security & Dependency Gate
- **New Dependencies:** Zero (Python stdlib `ast` + existing `roughjs`).
- **Secret Handling:** AST extractor inspects `import` / `from` / decorator / host patterns only; zero secret literals extracted.

## 6. Verification Criteria
- [ ] `roberta_cli.py diagram --path . --mode ast --out <scratch>` traces real edges from `bin/roberta_cli.py` to `engine/context_manager.py`, `engine/production_auditor.py`, etc. (no fake all-to-all mesh).
- [ ] Works cleanly on both Python (`Roberta` / `aegisBTC`) and Next.js/TS (`portfolio`) repos with readable layout and valid `.excalidraw` + `.svg`.
- [ ] `scripts/verify_roberta.py` passes all checks.
