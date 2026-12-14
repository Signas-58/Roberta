# Checklist 03 — Database Engineering, Data Integrity & Privacy

> **Tier Legend:** `[T1]` Portfolio / Static / MVP · `[T2]` Full-Stack / SaaS · `[T3]` High-Scale / Critical

## Schema Design & Indexing
- `[T2]` Add explicit database indexes on foreign keys, unique identifiers, and frequently filtered/sorted columns.
- `[T2]` Use proper normalization by default; document any intentional denormalization in `.se-context/DECISIONS.md`.
- `[T2]` Enforce constraints at the database level (`NOT NULL`, `UNIQUE`, foreign keys, check constraints) — not only in application code.

## Migrations, Connections & Encoding
- `[T2]` Manage all schema changes via versioned, reversible migration scripts (never ad-hoc manual production edits).
- `[T2]` Use connection pooling (e.g., PgBouncer, Prisma/SQLAlchemy pools) to avoid exhausting DB connections under load.
- `[T1]` Store all timestamps in **UTC** (ISO-8601 / `TIMESTAMPTZ`) and convert to local time zones only at the presentation layer.
- `[T1]` Enforce **UTF-8** (`utf8mb4` on MySQL) across database, API responses, and file I/O.

## Deletion, Caching & Scaling
- `[T2]` Prefer **Soft Deletes** (`deleted_at` timestamp) on core business tables over irreversible hard `DELETE` (except when fulfilling GDPR erasure).
- `[T2]` Define explicit **Cache Invalidation** strategy (TTL + write-through/tag invalidation) so stale data never persists silently.
- `[T3]` Prepare read-heavy workloads for **Read Replicas** (separate read vs. write DB clients and tolerate replication lag).

## Backups, Disaster Recovery & Privacy (GDPR)
- `[T2]` Automate encrypted database backups with retention policy.
- `[T2]` Redact **PII** (emails, phone numbers, tokens, addresses) from application logs and support user data export/deletion workflows (GDPR/Privacy).
- `[T3]` Perform **Disaster Recovery (DR)** restore drills periodically — an untested backup is not a backup.
