# Checklist 05 — Infrastructure, Scaling, UX & Governance

> **Tier Legend:** `[T1]` Portfolio / Static / MVP · `[T2]` Full-Stack / SaaS · `[T3]` High-Scale / Critical

## Deployment, Edge & Container Hygiene
- `[T1]` Verify hosting/edge config (`vercel.json`, `next.config.*`, Cloudflare rules) enforces HTTPS/TLS and clean redirects.
- `[T2]` Use reproducible builds via **CI/CD** (lint, typecheck, tests, and `roberta audit --prod` on every PR/push).
- `[T2]` If containerized (`Dockerfile`), use multi-stage builds, pinned base images, and a non-root user.
- `[T3]` Verify edge **CDN**, **Reverse Proxy**, **Load Balancing**, **API Gateway**, and **DDoS Protection** settings at the infrastructure layer.

## Scaling & Statelessness
- `[T2]` Keep application servers **Stateless** — never store user sessions, rate-limit counters, or uploaded files only in local process memory/disk if scaling horizontally.
- `[T3]` Document **Horizontal vs. Vertical Scaling** bottlenecks and configure **Cost Monitoring / Billing Alerts** for cloud & AI API spend.

## Supply Chain & Technical Debt
- `[T1]` Run dependency vulnerability audits (`npm audit` / `pip-audit`) whenever adding or updating packages.
- `[T1]` Log intentional shortcuts, deferred refactors, and drift items in `.se-context/TECH_DEBT.md` so debt is tracked, not forgotten.

## Frontend UX, Accessibility & Performance
- `[T1]` Verify **Mobile Responsiveness** (e.g., `390x844` viewport) with no horizontal overflow or clipped controls.
- `[T1]` Verify core **Accessibility** (semantic landmarks, keyboard focus, button/link labels, image `alt` text, color contrast).
- `[T2]` Enforce **Performance Budgets** (optimize images, lazy-load heavy bundles, monitor Core Web Vitals).
