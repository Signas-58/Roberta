# Roberta — Specification (`SPEC.md`)

> **Initialized:** 2026-12-10  
> **Project Tier:** Tier 2 (Full-Stack / SaaS)  
> **Managed by:** Roberta SE Toolkit

## 1. Problem Statement & Vision
Roberta is a global Software Engineering (SE) Companion and Antigravity Plugin that replaces ad-hoc "vibe coding" with spec-driven, modular software engineering. She learns coding and UI/UX design DNA across projects, enforces Part A → Part N implementation plan approval gates, tracks living `.se-context/` documentation, audits architecture drift, and generates Blueprint Scribble-Sketch UI wireframes and Rough.js/Excalidraw system connector diagrams.

## 2. Core Functional Requirements
- [x] **REQ-01 (Part A):** Initialize and update `.se-context/` (`SPEC.md`, `ARCHITECTURE.md`, `PROGRESS.md`, `DECISIONS.md`, `plans/PART-*.md`).
- [x] **REQ-02 (Part A):** Scan reference repositories to extract recurring stack, directory, and UI color/CSS DNA while ignoring secrets.
- [x] **REQ-03 (Part B):** Convert UI screenshots into `#0B192C` Blueprint Scribble-Sketch wireframes with hand-drawn callout boxes.
- [x] **REQ-04 (Part B):** Generate editable `.excalidraw` JSON and Rough.js Blueprint SVGs/PNGs mapping modules, routes, and external integrations.
- [x] **REQ-05 (Part B):** Audit codebase & dependencies against `.se-context/ARCHITECTURE.md` for drift and secret leakage.
- [x] **REQ-06 (Part C):** Package as a global Antigravity Plugin (`plugin.json`, lean `rules/AGENTS.md`, skills `se-init`, `se-plan`, `se-track`, `se-manual`, `se-tour`).
- [x] **REQ-07 (Part H):** AST-level Python & JS/TS import, route, and API connector graph extraction (`engine/ast_graph.py`).
- [x] **REQ-08 (Part I):** Export `docs/USER_MANUAL.md` into self-contained Blueprint `.html` and headless `.pdf` handouts (`engine/manual_exporter.py`).
- [x] **REQ-09 (Part J):** Capture live multi-route screenshots via headless Chrome/Edge and pipe straight into Blueprint wireframes (`engine/screen_capturer.py`).
- [x] **REQ-10 (Part K):** Enforce AI safety, supply-chain pinning, destructive-command confirmation (`force_ask`), and offline privacy guardrails (`checklists/06-ai-safety-guardrails.md`).
- [x] **REQ-11 (Part L–N):** Execute `.se-context/manual-storyboard.json` flows (`capture_engine.py`), compile dual-theme Rough.js Blueprint/Paper HTML & PDF manuals (`manual --sync`), and sync cross-agent rules (`sync-rules`).

## 3. Non-Functional Requirements
- **Security:** Zero hardcoded secrets or env values in code, DNA profiles, or generated diagrams.
- **Token Discipline:** Global plugin `rules/AGENTS.md` strictly under 1,500 tokens.
- **Modularity:** Decoupled Part A → Part D architecture with verification gates between every part.
