# Roberta — Part K Implementation Plan: AI Safety, Supply-Chain & Destructive-Action Guardrails

> **Status:** Completed & Verified  
> **Created:** 2026-12-22  
> **Managed by:** Roberta SE Toolkit

## 1. Module Scope & Boundaries
### Owned by Part K
1. **`checklists/06-ai-safety-guardrails.md`:**
   - Dedicated 6th domain checklist covering:
     1. **AI & LLM Runtime Safety:** Prompt injection separation (`<user_input>` delimiters), Zod/Pydantic structured output validation, no direct raw shell/SQL execution from LLM outputs, strict RAG/bot grounding fallback.
     2. **Token, Cost & Quota Circuit Breakers:** Hard `max_tokens` caps, request timeouts, per-user/IP rate limits, prompt caching, and environment kill-switches (`ENABLE_AI_CHAT`, `ENABLE_SMS_ALERTS`).
     3. **Software Supply-Chain & "Slopsquatting" Protection:** Package verification before install, committed lockfiles (`package-lock.json` / `uv.lock`), strict forbidding of `*` / `latest` ranges, and `npm audit` / `pip-audit`.
     4. **Autonomous Agent & Git Safety Rails:** Confirmation gate for destructive commands (`rm -rf`, `DROP TABLE`, `TRUNCATE`, `git push --force`, `git reset --hard`, `prisma migrate reset`) and clean checkpoint/branch before multi-file refactors.
     5. **Privacy, Offline Data & Log Redaction:** No plaintext sensitive tokens/PII in `localStorage`, encrypted local SQLite/IndexedDB caches, and automatic redaction of `Authorization`/cookies/keys/emails/phones from logs.
2. **Skill & Template Wiring:**
   - Update `skills/se-plan/SKILL.md` to pull `06-ai-safety-guardrails.md` whenever a Part touches LLM calls, package installs, external paid APIs, `localStorage`/offline PII, or destructive refactors.
   - Update `templates/PART_PLAN.md.tpl` to reference `checklists/01..06`.
3. **Runtime Enforcement (`hooks/roberta_hook.py` & `engine/production_auditor.py`):**
   - **`hooks/roberta_hook.py` (`PreToolUse` on `run_command`):** Emit `{"decision": "force_ask", "reason": "..."}` whenever `CommandLine` attempts destructive operations (`rm -rf`, `git push --force`/`-f`, `git reset --hard`, `DROP TABLE`, `TRUNCATE TABLE`, `prisma migrate reset`).
   - **`engine/production_auditor.py` (6th Pillar Static Checks):**
     - `SUPPLY-WILDCARD-DEP`: Flag `*` / `latest` version specs in `package.json` or `pyproject.toml`.
     - `SUPPLY-NO-LOCKFILE` (`[T2+]`): Flag `package.json` or `pyproject.toml` missing committed lockfiles.
     - `PRIVACY-LOCALSTORAGE-SENSITIVE`: Flag `localStorage.setItem` storing sensitive keys (`token`, `secret`, `password`, `apiKey`, `jwt`, `auth`).
     - `AI-NO-MAX-TOKENS` (`[T2+]`): Flag OpenAI/Anthropic completion calls missing `max_tokens` / `max_completion_tokens` / `max_output_tokens`.
4. **Verification, Docs & `v0.4.0` Release:**
   - Add Check #13 in `scripts/verify_roberta.py` covering `06-ai-safety-guardrails.md`, `PreToolUse` `force_ask` on destructive commands, and Pillar 6 static audit detections.
   - Update `.se-context/SPEC.md`, `.se-context/ARCHITECTURE.md`, `docs/USER_MANUAL.md` (and re-export `.html`/`.pdf`), bump to **`v0.4.0`**, sync globally via `scripts/install_global.ps1`, and push to GitHub.

### Explicitly Deferred
- Running external `pip-audit` or online npm registry slopsquatting API lookups inside the offline sandbox (the checklist documents pre-install verification, while `production_auditor.py` stays fast and offline-safe unless `--deps` is requested).

## 2. Exact Files to Create / Modify
| Action | Path | Purpose |
| :--- | :--- | :--- |
| Create | `checklists/06-ai-safety-guardrails.md` | AI runtime, supply-chain, destructive-action & privacy checklist |
| Modify | `skills/se-plan/SKILL.md`, `templates/PART_PLAN.md.tpl` | Wire `06-ai-safety-guardrails.md` into Part planning |
| Modify | `hooks/roberta_hook.py` | Enforce `force_ask` on destructive commands in `PreToolUse` |
| Modify | `engine/production_auditor.py` | Add Pillar 6 checks (`SUPPLY-*`, `PRIVACY-*`, `AI-NO-MAX-TOKENS`) |
| Modify | `scripts/verify_roberta.py` | Add Check #13 verifying Pillar 6 & destructive-command hook |
| Modify | `docs/USER_MANUAL.md`, `.se-context/SPEC.md`, `ARCHITECTURE.md`, `README.md` | Update docs & release **`v0.4.0`** |

## 3. Pre-Flight Security & Dependency Gate
- **New Dependencies:** Zero.
- **Token Budget:** `rules/AGENTS.md` remains untouched (~522 tokens).

## 4. Verification Criteria
- [ ] `scripts/verify_roberta.py` passes **13/13 checks**.
- [ ] `roberta_cli.py audit --path . --prod` scores **100/100** (`PASS`).
- [ ] Global plugin synced with `checklists/06-ai-safety-guardrails.md` and updated `hooks/` + `skills/`, and `v0.4.0` pushed to `origin/main`.
