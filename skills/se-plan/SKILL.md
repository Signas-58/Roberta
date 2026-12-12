---
name: se-plan
description: Decompose a feature or project into decoupled Part A to Part N modules using learned coding/UI DNA, generate .se-context/plans/PART-<ID>-PLAN.md, and pause for user discussion and approval before coding.
---

# Roberta Skill: `se-plan`

Use this skill before implementing any multi-file feature, architectural change, or new project module.

## Procedure

1. **Consult Context & Learned DNA:**
   - Read `.se-context/SPEC.md`, `.se-context/ARCHITECTURE.md`, and `.se-context/DECISIONS.md` if present.
   - Read `C:\Workspace\Roberta\dna\frontend-dna.md` and `C:\Workspace\Roberta\dna\backend-dna.md` if present so proposed folder structure, libraries, and UI tokens match learned patterns.

2. **Decompose into Decoupled Modules (Part A -> Part N):**
   - Separate the system into independent, testable parts (e.g., Part A: Data/Core Engine, Part B: API/Integration, Part C: UI/Verification).
   - Define strict ownership boundaries so each part works cleanly before the next attaches to it.

3. **Scaffold & Populate the Current Part Plan:**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py plan --part A --title "<Module Title>" --path .
   ```
   Fill in `.se-context/plans/PART-<ID>-PLAN.md` and present an Antigravity Implementation Plan artifact (`RequestFeedback: true`) containing:
   - Overall Part A..N roadmap
   - Scope & Boundaries (owned vs. deferred)
   - Exact files to create/modify & key interfaces
   - Applied DNA patterns & Pre-Flight Security/Dependency Gate
   - Verification criteria

4. **Hard Approval Gate:**
   **STOP** and ask the user to review, discuss, or approve the plan before writing implementation code.
