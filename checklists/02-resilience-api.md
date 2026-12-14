# Checklist 02 — Resilience, APIs, Webhooks & Async Processing

> **Tier Legend:** `[T1]` Portfolio / Static / MVP · `[T2]` Full-Stack / SaaS · `[T3]` High-Scale / Critical

## API Contracts & Error Handling
- `[T1]` Return accurate HTTP status codes (`200/201`, `400`, `401`, `403`, `404`, `409`, `429`, `500`) — never `200 OK` with an error string.
- `[T1]` Return structured JSON error envelopes (`{ error: { code, message } }`) without leaking stack traces or internal paths in production.
- `[T2]` Apply rate limiting on public, auth, and expensive API routes (return `429 Too Many Requests` + `Retry-After`).

## Network Resilience & Timeouts
- `[T1]` Set explicit timeouts on every outbound HTTP call (`AbortController` / `AbortSignal.timeout()` in JS, `timeout=` in Python `requests`/`httpx`).
- `[T2]` Wrap transient external API calls with exponential backoff + jitter retries (only on retryable `429`/`5xx`/network errors).
- `[T2]` Use **Idempotency Keys** on mutating `POST` / payment / order-creation endpoints so retries never duplicate side effects.
- `[T3]` Implement **Circuit Breakers** around flaky upstream dependencies to fail fast and prevent cascading outages.

## Concurrency, Async & Shutdown
- `[T2]` Handle async/await rejections cleanly; prevent race conditions on shared state using DB transactions/locks rather than in-memory flags.
- `[T2]` Guard against memory leaks (clean up event listeners, timers, streams, and DB cursors).
- `[T2]` Implement **Graceful Shutdown** (`SIGTERM`/`SIGINT` handlers) to drain in-flight requests and close DB/queue connections cleanly.

## Webhooks, Background Jobs & Message Queues
- `[T2]` Verify **HMAC signatures** (using constant-time comparison) and replay timestamps on all incoming webhooks before processing.
- `[T2]` Offload slow operations (> ~2 seconds, e.g., PDF generation, bulk emails, AI pipelines) to **Background Jobs / Cron Jobs / Message Queues**.
- `[T3]` Design queue consumers to be **idempotent** with dead-letter queues (DLQ) for poison messages.
