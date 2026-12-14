---
name: se-track
description: Update .se-context/PROGRESS.md and TECH_DEBT.md, log Architecture Decision Records (ADRs) in DECISIONS.md, and run Roberta's Architecture Drift & Production Readiness Auditor.
---

# Roberta Skill: `se-track`

Use this skill after finishing an approved implementation part, making a key library/architecture choice, logging technical debt, or auditing a repository for drift, secret leaks, and production readiness.

## Procedure

1. **Update Progress Log:**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py track --path . --section Completed --entry "<Concise milestone summary>"
   ```

2. **Log Major Architecture Decisions (When Applicable):**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py decide --path . --title "<ADR Title>" --decision "<What was chosen>" --rationale "<Why>" --alternatives "<What else was considered>"
   ```

3. **Record Intentional Shortcuts in `.se-context/TECH_DEBT.md`:**
   If a non-critical hardening item was intentionally deferred, log it in `.se-context/TECH_DEBT.md` with severity and target milestone.

4. **Run Architecture Drift & Production Readiness Audit:**
   ```powershell
   # Standard drift + secret scan:
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py audit --path .

   # Full 5-pillar tier-filtered production readiness audit (Part F+):
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py audit --path . --prod
   ```
   - If `FAIL` (hardcoded secret or critical security flaw): fix immediately and re-audit.
   - If `WARN` (undocumented dirs/routes or missing tier guardrails): update `.se-context/ARCHITECTURE.md` or log remediation in `TECH_DEBT.md`.
