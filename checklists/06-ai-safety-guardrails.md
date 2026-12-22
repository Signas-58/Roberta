# Checklist 06 — AI Safety, Supply-Chain & Destructive-Action Guardrails

> **Tier Legend:** `[T1]` Portfolio / Static / MVP · `[T2]` Full-Stack / SaaS · `[T3]` High-Scale / Critical  
> Applies to **all AI-powered projects (`FRIDAY`, `DzidzaAI`, AI chat widgets)** and **autonomous agent runs inside Google Antigravity**.

## 1. AI & LLM Runtime Safety
- `[T1]` **Prompt Injection Defense:** Never concatenate raw user input into system instructions. Wrap untrusted input in explicit delimiters (e.g., `<user_input>...</user_input>`) and treat all LLM output as untrusted data.
- `[T2]` **Structured Output Validation:** Validate every LLM response used by application logic against a strict schema (`Zod` / `Pydantic`) before parsing, storing, or rendering.
- `[T1]` **No Direct Execution:** Never allow an LLM to execute raw shell commands, SQL queries, or file-system mutations directly without a deterministic allowlist and explicit human confirmation.
- `[T1]` **Grounding & Fallback Rule:** For RAG or portfolio bots, enforce strict context boundaries (*"I don't have that information"*) to prevent hallucinated claims.

## 2. Token, Cost & Quota Circuit Breakers
- `[T1]` **Hard Limits:** Set explicit `max_tokens` caps, request timeouts, and per-user/IP rate limits on LLM, SMS, and email endpoints.
- `[T2]` **Response Caching:** Cache deterministic or repeated prompts (e.g., FAQ chips) instead of hitting paid APIs on every request.
- `[T2]` **Environment Kill-Switches:** Gate external paid integrations behind boolean env flags (e.g., `ENABLE_AI_CHAT=false`, `ENABLE_SMS_ALERTS=false`) so an abused feature can be disabled immediately without taking the whole app offline.

## 3. Software Supply-Chain & "Slopsquatting" Protection
- `[T1]` **Verify Before Installing:** Before running `npm install` or `pip install`, verify the package exists, has active maintenance/downloads, and is actually needed over built-in/existing stack libraries.
- `[T1]` **Strict Pinning & Lockfiles:** Always commit lockfiles (`package-lock.json`, `uv.lock`) and forbid unpinned `*` or `latest` version ranges.
- `[T1]` **Pre-Deploy Audits:** Run `npm audit` / `pip-audit` (`roberta_cli.py audit --prod --deps`) before shipping milestones.

## 4. Autonomous Agent & Git Safety Rails
- `[T1]` **Blocked Destructive Commands:** Never run `rm -rf`, `DROP TABLE`, `TRUNCATE`, `git push --force`, `git reset --hard`, or destructive database resets (`prisma migrate reset`) without explicit human confirmation.
- `[T2]` **Clean Checkpoint First:** Ensure `git status` is clean or create a dedicated feature branch (e.g., `feat/part-a-module`) before multi-file refactors so rollbacks are instant.

## 5. Privacy, Offline Data & Log Redaction
- `[T1]` **No Plaintext Sensitive Storage:** Never store auth tokens, passwords, or student/incident PII in plaintext `localStorage`. Encrypt sensitive local caches (`SQLite` / `IndexedDB`) in offline-first apps.
- `[T2]` **Automatic Log Redaction:** Strip `Authorization` headers, cookies, API keys, emails, and phone numbers from all server logs and error trackers before writing them.
