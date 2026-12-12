---
name: se-tour
description: Deliver a senior tech-lead onboarding walkthrough of an existing repository using .se-context/, regenerating the Blueprint system connector map and highlighting critical modules and next pending tasks.
---

# Roberta Skill: `se-tour`

Use this skill when returning to a project after time away or onboarding onto an existing codebase.

## Procedure

1. **Run Roberta's Onboarding Tour & Regenerate Connector Map:**
   ```powershell
   C:\Workspace\Roberta\.venv\Scripts\python.exe C:\Workspace\Roberta\bin\roberta_cli.py tour --path . --with-diagram
   ```

2. **Present a Senior Tech-Lead Walkthrough:**
   Using the tour output and `.se-context/` (`SPEC.md`, `ARCHITECTURE.md`, `PROGRESS.md`, `DECISIONS.md`, `plans/`):
   - Link the freshly generated `docs/diagrams/architecture.svg` (and `.excalidraw` source).
   - Explain the **top 3 critical modules** and how data flows between them.
   - Highlight the **next pending task or Part Plan** and ask if the user wants to draft or resume it.
