---
name: se-track
description: Update .se-context/PROGRESS.md, log Architecture Decision Records (ADRs) in DECISIONS.md, and run Roberta's Architecture Drift & Secret-Leakage Auditor.
---

# Roberta Skill: `se-track`

Use this skill after finishing an approved implementation part, making a key library/architecture choice, or auditing a repository for documentation drift and accidental secret leaks.

## Procedure

1. **Update Progress Log:**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py track --path . --section Completed --entry "<Concise milestone summary>"
   ```

2. **Log Major Architecture Decisions (When Applicable):**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py decide --path . --title "<ADR Title>" --decision "<What was chosen>" --rationale "<Why>" --alternatives "<What else was considered>"
   ```

3. **Run Architecture Drift & Secret Audit:**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py audit --path .
   ```
   - If `FAIL` (potential hardcoded secret): fix immediately and re-audit.
   - If `WARN` (undocumented directories/routes): update `.se-context/ARCHITECTURE.md` to bring documentation back in sync.
