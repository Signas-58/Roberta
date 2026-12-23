# Roberta — User Manual

> **Version:** `v0.7.0` | **Tier:** `Tier 2` | **Synced:** 2026-12-23  
> **Visual Standard:** Roberta Sketchy Blueprint Engine

## 1. System Overview
Global Software Engineering Companion, 6-pillar production readiness auditor, cross-agent rule syncer, and Rough.js Blueprint Scribble-Sketch manual engine for Google Antigravity.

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
