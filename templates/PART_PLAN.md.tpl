# {{PROJECT_NAME}} — Part {{PART_ID}} Implementation Plan: {{PART_TITLE}}

> **Status:** Draft — Awaiting Approval  
> **Created:** {{DATE}}  
> **Managed by:** Roberta SE Toolkit

## 1. Module Scope & Boundaries
### Owned by Part {{PART_ID}}
{{PART_SCOPE}}

### Explicitly Deferred to Later Parts
- <!-- List responsibilities intentionally kept out of Part {{PART_ID}} -->

## 2. Applied Patterns & Prior Lessons
- <!-- Reference conventions from frontend-dna.md, backend-dna.md, or prior DECISIONS.md entries -->

## 3. Exact Files to Create / Modify
| Action | Path | Purpose / Interface |
| :--- | :--- | :--- |
| Create | `...` | ... |

## 4. Production & Security Guardrails (Tier-Filtered)
<!-- Pull only applicable items from C:\Workspace\Roberta\checklists\ (01..06) matching Project Tier in SPEC.md -->
- **Security & AI Guardrails:** <!-- e.g., Zod/Pydantic validation, prompt delimiters, max_tokens, no plaintext localStorage tokens -->
- **Resilience & Data:** <!-- e.g., explicit timeouts, kill-switch flags, accurate HTTP status codes, UTC timestamps, DB indexes -->
- **Testing, Supply-Chain & Ops:** <!-- e.g., lockfile pinning, unit/integration tests, structured logs with PII redaction, mobile/a11y check -->

## 5. Pre-Flight Security & Dependency Gate
- **New Dependencies:** <!-- None, or list + justification -->
- **Secret Handling:** <!-- Confirm zero hardcoded keys/tokens -->

## 6. Verification Criteria
- [ ] <!-- Concrete test / command to verify Part {{PART_ID}} before moving to the next part -->
