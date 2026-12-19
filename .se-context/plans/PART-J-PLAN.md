# Roberta — Part J Implementation Plan: Multi-Route Headless Screen Capture & `v0.3.0` Release

> **Status:** Completed & Verified  
> **Created:** 2026-12-20  
> **Managed by:** Roberta SE Toolkit

## 1. Module Scope & Boundaries
### Owned by Part J
- **`engine/screen_capturer.py`:**
  - Captures live browser screenshots of one or more routes (`http://localhost:3000/`, `/dashboard`, or a local `.html` file) using locally installed Chromium (`chrome.exe` / `msedge.exe` `--headless=new --screenshot=...`), reusing `find_headless_browser()` from `engine/manual_exporter.py`.
  - Supports configurable viewport sizes (`desktop` `1440x900` or `mobile` `390x844` — also doubling as a visual mobile-responsiveness check from `checklists/05-infra-scale-ux.md`!).
  - Can automatically chain `render_ui_sketch()` on every captured screenshot so a single command turns live running routes into Blueprint Scribble-Sketch wireframes inside `docs/sketches/`.
- **CLI Integration (`bin/roberta_cli.py`):**
  - `roberta_cli.py capture --urls <url1> [<url2> ...] [--out-dir docs/sketches] [--viewport 1440x900] [--sketch] [--title "..."]`
- **Skill & Docs Updates:**
  - Update `skills/se-manual/SKILL.md` to document `--mode ast`, `capture --sketch`, and `export-manual --pdf`.
  - Update `docs/USER_MANUAL.md` (plus re-export `docs/USER_MANUAL.html` & `.pdf`) and `README.md` with `v0.3.0` documentation.
- **Verification & Release (`v0.3.0`):**
  - Add Check #12 to `scripts/verify_roberta.py` spinning up a tiny local stdlib `http.server` on an ephemeral port (`127.0.0.1:0`), capturing screenshots across routes via `capture --sketch`, and verifying both raw PNGs and `1920x1080` Blueprint UI Sketch renders.
  - Bump Roberta to **`v0.3.0`** via `roberta_cli.py release --bump minor`, re-sync global plugin via `scripts/install_global.ps1`, run `audit --prod`, and push to GitHub.

## 2. Production & Security Guardrails (Tier 2)
- **URL Validation (`01-security-hardening.md` SSRF defense):** `capture` restricts target URLs to `http://localhost`, `http://127.0.0.1`, `http://[::1]`, explicit `https://` URLs, or `file://` inside `project_root` (rejecting private cloud metadata IPs like `169.254.169.254`).
- **Safe Subprocess & Timeouts (`02-resilience-api.md`):** Explicit 30s timeout and temp `--user-data-dir` per capture; `shell=False` always.
- **New Dependencies:** Zero.

## 3. Exact Files to Create / Modify
| Action | Path | Purpose / Interface |
| :--- | :--- | :--- |
| Create | `engine/screen_capturer.py` | `capture_routes(urls, out_dir, viewport="1440x900", to_sketch=False) -> list[dict]` |
| Modify | `bin/roberta_cli.py` | Add `capture` subcommand |
| Modify | `skills/se-manual/SKILL.md` | Wire `diagram --mode ast`, `capture --sketch`, and `export-manual --pdf` |
| Modify | `scripts/verify_roberta.py` | Add Check #12 verifying local HTTP capture + Blueprint sketch pipeline |
| Modify | `docs/USER_MANUAL.md`, `README.md`, `.se-context/ARCHITECTURE.md` | Document `v0.3.0` capabilities and release changelog |

## 4. Verification Criteria
- [ ] `scripts/verify_roberta.py` passes **12/12 checks**.
- [ ] `roberta_cli.py audit --path . --prod` scores **100/100** (`PASS`).
- [ ] Roberta bumped to **`v0.3.0`**, synced to `~/.gemini/config/plugins/roberta/`, and pushed to `origin/main`.
