# Roberta — Architecture Decision Records (`DECISIONS.md`)

> **Last Updated:** 2026-12-10
> **Managed by:** Roberta SE Toolkit

Use this log to record *why* key tools, patterns, or architectural choices were made so future parts and projects inherit the reasoning.

---

## ADR-001: Adopt Roberta SE Toolkit Workflow
- **Date:** 2026-12-10
- **Status:** Accepted
- **Decision:** Track requirements, architecture, phased plans (`Part A` → `Part N`), and progress inside `.se-context/`.
- **Rationale:** Prevents vibe-coding drift, keeps module boundaries explicit, and builds reusable engineering DNA across projects.
- **Alternatives Considered:** Ad-hoc prompting without persistent specs or decision logs.

---

## ADR-002: Package Roberta as Native Antigravity Plugin
- **Date:** 2026-12-10
- **Status:** Accepted
- **Decision:** Develop Roberta as a native Antigravity plugin inside this Git repo and sync globally to ~/.gemini/config/plugins/roberta/.
- **Rationale:** Allows single-unit enable/disable in Customizations UI, native logo support, and strict 20k-token global rule budget compliance.
- **Alternatives Considered:** Splitting loose scripts into ~/.se-toolkit/ and global rules into ~/.gemini/AGENTS.md.
