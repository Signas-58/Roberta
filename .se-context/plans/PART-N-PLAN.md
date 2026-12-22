# Roberta — Part N Implementation Plan: Cross-Agent `sync-rules`, Storyboard Watcher & `v0.5.0` Release

> **Status:** Completed & Verified  
> **Created:** 2026-12-23  
> **Managed by:** Roberta SE Toolkit

## 1. Module Scope & Boundaries
### Owned by Part N
1. **Cross-Agent Rule Sync (`engine/rule_sync.py` + `roberta_cli.py sync-rules`):**
   - Syncs Roberta's lean constitution (`rules/AGENTS.md`) to target workspace files (`AGENTS.md`, `.windsurfrules`, `CODEX.md`) so Antigravity, Codex, Windsurf, and Cursor enforce identical workflow rules.
   - **Windows Symlink Fallback (`WinError 1314`):** Attempts `os.symlink()` first; if Windows raises `OSError` (unprivileged / Developer Mode off), falls back automatically to a managed copy stamped with `<!-- AUTO-SYNCED BY ROBERTA | sha256:<16chars> -->`, and verifies freshness via `--check`.
2. **Skill, Rule & Storyboard Watcher Integration:**
   - Update `skills/se-manual/SKILL.md` to orchestrate `.se-context/manual-storyboard.json` + `roberta_cli.py manual --sync --pdf --theme blueprint|paper`.
   - Add 1 concise Definition-of-Done bullet in `rules/AGENTS.md` (keeping total under **650 tokens**).
   - Enhance `engine/version_manager.py` / `hooks/roberta_hook.py` so when new UI pages, API routes, or CLI files are added alongside `.se-context/manual-storyboard.json`, the watcher also reminds Antigravity to refresh `manual-storyboard.json` + `manual --sync`.
3. **Verification, Dogfooding & `v0.5.0` Release:**
   - Add Check #16 in `scripts/verify_roberta.py` verifying `sync-rules` (`AGENTS.md`, `.windsurfrules`, `CODEX.md`, `--check`) and storyboard route watcher warning.
   - Populate Roberta's own `.se-context/manual-storyboard.json` with `cli_run` flows and run `roberta_cli.py manual --sync --pdf` so Roberta's own `docs/USER_MANUAL.html` / `.pdf` showcase the Rough.js CAD Title Block and `step-XX.png` terminal sketches!
   - Bump Roberta to **`v0.5.0`**, re-sync `~/.gemini/config/plugins/roberta/`, run `audit --path . --prod`, and push to GitHub.

## 2. Exact Files to Create / Modify
| Action | Path | Purpose |
| :--- | :--- | :--- |
| Create | `engine/rule_sync.py` | Symlink + Windows managed-copy (`sha256`) rule sync engine |
| Modify | `bin/roberta_cli.py` | Add `sync-rules` subcommand (`--path`, `--targets`, `--check`, `--json`) |
| Modify | `skills/se-manual/SKILL.md`, `rules/AGENTS.md` | Wire `manual-storyboard.json` + `manual --sync` Definition of Done |
| Modify | `engine/version_manager.py`, `hooks/roberta_hook.py` | Include storyboard freshness hint when new UI/API/CLI files are added |
| Modify | `scripts/verify_roberta.py` | Add Check #16 testing `sync-rules` & storyboard watcher |
| Create / Modify | `.se-context/manual-storyboard.json`, `docs/USER_MANUAL.*`, `README.md`, `.se-context/*` | Dogfood `manual --sync --pdf` and release **`v0.5.0`** |

## 3. Production & Security Guardrails
- **Token Budget:** `rules/AGENTS.md` strictly `< 700` tokens (under half the 1,500-token ceiling).
- **Windows Symlink Resilience:** Never fails on `WinError 1314`; degrades cleanly to hash-stamped managed copies.
- **New Dependencies:** Zero.

## 4. Verification Criteria
- [ ] `scripts/verify_roberta.py` passes **16/16 checks**.
- [ ] `roberta_cli.py audit --path . --prod` scores **100/100** (`PASS`).
- [ ] Global plugin synced and **`v0.5.0`** pushed to `origin/main`.
