---
name: se-plan
description: Decompose a feature or project into decoupled Part A to Part N modules using learned coding/UI DNA and tier-filtered production checklists, generate .se-context/plans/PART-<ID>-PLAN.md, and pause for user discussion and approval before coding.
---

# Roberta Skill: `se-plan`

Use this skill before implementing any multi-file feature, architectural change, or new project module.

## Procedure

1. **Consult Context, Project Tier & Learned DNA:**
   - Read `.se-context/SPEC.md` (noting **Project Tier**: `Tier 1`, `Tier 2`, or `Tier 3`), `.se-context/ARCHITECTURE.md`, and `.se-context/DECISIONS.md` if present.
   - Read `C:\Workspace\Roberta\dna\frontend-dna.md` and `C:\Workspace\Roberta\dna\backend-dna.md` if present so proposed folder structure, libraries, and UI tokens match learned patterns.

2. **Load Only Relevant Domain Checklists (Zero Context Bloat):**
   Based on what the current Part touches, read only the matching checklist(s) in `C:\Workspace\Roberta\checklists\` and filter items to the project's Tier (`[T1]`..`[T3]`):
   - Auth, APIs, uploads, or headers -> `01-security-hardening.md`
   - Outbound calls, rate limits, webhooks, or jobs -> `02-resilience-api.md`
   - Schemas, migrations, caching, or PII -> `03-database-data.md`
   - Tests, logging, health endpoints, or releases -> `04-testing-observability.md`
   - Deployment config, scaling, mobile/a11y, or deps -> `05-infra-scale-ux.md`
   - LLM calls, package installs, paid APIs, localStorage/offline PII, or destructive refactors -> `06-ai-safety-guardrails.md`

3. **Decompose into Decoupled Modules (Part A -> Part N):**
   - Separate the system into independent, testable parts with strict ownership boundaries.

4. **Scaffold & Populate the Current Part Plan:**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py plan --part A --title "<Module Title>" --path .
   ```
   Fill in `.se-context/plans/PART-<ID>-PLAN.md` and present an Antigravity Implementation Plan artifact (`RequestFeedback: true`) containing:
   - Overall Part A..N roadmap
   - Scope & Boundaries (owned vs. deferred)
   - Exact files to create/modify & key interfaces
   - **Production & Security Guardrails (Tier-Filtered)** pulled from applicable `checklists/`
   - Pre-Flight Security/Dependency Gate & Verification Criteria

5. **Hard Approval Gate:**
   **STOP** and ask the user to review, discuss, or approve the plan before writing implementation code.
