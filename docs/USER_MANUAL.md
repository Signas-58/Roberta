# Roberta — User Manual

> **Version:** `v0.5.0` | **Tier:** `Tier 2` | **Synced:** 2026-12-22  
> **Visual Standard:** Roberta Sketchy Blueprint Engine

## 1. System Overview
Roberta is a global Software Engineering (SE) Companion and Antigravity Plugin that replaces ad-hoc "vibe coding" with spec-driven, modular software engineering. She learns coding and UI/UX design DNA across projects, enforces Part A → Part N implementation plan approval gates, tracks living `.se-context/` documentation, audits architecture drift, and generates Blueprint Scribble-Sketch UI wireframes and Rough.js/Excalidraw system connector diagrams.

## 2. System Architecture Map

![Roberta System Connector Map](diagrams/architecture.svg)

*Editable Excalidraw source:* [docs/diagrams/architecture.excalidraw](diagrams/architecture.excalidraw)

## 3. Illustrated User Flows

### Roberta CLI & 6-Pillar Production Audit
**Step 01 (`cli_run` · `terminal`):** Inspect Roberta unified CLI commands

![Step 01: Inspect Roberta unified CLI commands](manual-assets/step-01.png)

**Step 02 (`cli_run` · `terminal`):** Run Roberta 6-pillar Production & AI Readiness Audit

![Step 02: Run Roberta 6-pillar Production & AI Readiness Audit](manual-assets/step-02.png)

**Step 03 (`cli_run` · `terminal`):** Verify Semantic Version & README sync status

![Step 03: Verify Semantic Version & README sync status](manual-assets/step-03.png)

## 4. Configuration & Environment

- No `.env.example` variables declared.

## 5. Troubleshooting

| Symptom | Likely Cause | Fix |
| :--- | :--- | :--- |
| Storyboard capture skipped | Local app server offline & no `start_command` | Start dev server or pass `--base-url` |
| PDF missing `--theme` colors | Browser print background disabled | Compile via `roberta_cli.py manual --sync --pdf` |
