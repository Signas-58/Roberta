# Checklist 04 — Testing, Observability & Release Hygiene

> **Tier Legend:** `[T1]` Portfolio / Static / MVP · `[T2]` Full-Stack / SaaS · `[T3]` High-Scale / Critical

## Testing Pyramid & Part Gates
- `[T1]` Include concrete verification commands/tests before marking any Part complete.
- `[T2]` Maintain **Unit Tests** for core business logic and **Integration Tests** for API/DB contracts; do not advance from Part A to Part B with failing tests.
- `[T2]` Add **End-to-End (E2E)** smoke tests for critical user journeys (login, checkout, contact/submit flows).
- `[T3]` Run **Load / Stress Testing** before major launches to establish throughput ceilings and tail-latency (`p95`/`p99`) baselines.

## Observability, Health & Alerting
- `[T2]` Expose a lightweight `/api/health` (or `/health`) endpoint reporting service liveness (and DB readiness where applicable).
- `[T2]` Use **Structured JSON Logging** with request/correlation IDs rather than unstructured `console.log`/`print` spam.
- `[T2]` Wire centralized **Error Tracking** (e.g., Sentry / OpenTelemetry) with source maps and environment tags.
- `[T2]` Configure **Uptime Monitoring & Alerting** on health endpoints and elevated `5xx` error rates.

## Release & API Governance
- `[T2]` Use **Staging Environments** that mirror production config before promoting releases.
- `[T2]` Follow **Semantic Versioning** (`MAJOR.MINOR.PATCH`) and record milestones in `.se-context/PROGRESS.md`.
- `[T2]` Version public APIs (`/api/v1/...`) and keep OpenAPI/Swagger or contract docs synced with handlers.
- `[T3]` Gate risky or gradual rollouts behind **Feature Flags** with clean kill switches.
