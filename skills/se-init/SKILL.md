---
name: se-init
description: Initialize Roberta's living .se-context/ documentation (SPEC.md, ARCHITECTURE.md, PROGRESS.md, DECISIONS.md) in the current project and optionally learn coding & UI/UX design DNA from reference repositories.
---

# Roberta Skill: `se-init`

Use this skill when starting a new project, onboarding an existing workspace into Roberta's SE workflow, or teaching Roberta your coding/design patterns from approved reference repos.

## CLI Runtime
Invoke Roberta's CLI using her dedicated Python environment:
```powershell
C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py <subcommand>
```

## Procedure

1. **Initialize Living Context:**
   Run in the active project root:
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py init --path . --name "<ProjectName>"
   ```
   This creates `.se-context/SPEC.md`, `ARCHITECTURE.md`, `PROGRESS.md`, `DECISIONS.md`, and `.se-context/plans/`.

2. **Populate Real Context (Never Leave Blank Placeholders):**
   Inspect the workspace (`package.json`, `pyproject.toml`, folder tree, `README.md`) and fill in `.se-context/SPEC.md` and `.se-context/ARCHITECTURE.md` with accurate system overview, module boundaries, and requirements.

3. **Learn Reference DNA (Optional / When Requested):**
   To extract reusable frontend and backend conventions from one or more reference repos:
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py learn --repos "<repo1>" "<repo2>"
   ```
   This updates `C:\Workspace\Roberta\dna\frontend-dna.md`, `backend-dna.md`, and `dna-profile.json` (automatically ignoring `.env*` and secret files).

4. **Confirm & Suggest Next Step:**
   Summarize what was initialized and offer to run `se-plan` to draft **Part A Implementation Plan**.
