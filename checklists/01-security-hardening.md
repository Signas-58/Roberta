# Checklist 01 — Application Security, Auth Lifecycle & File Uploads

> **Tier Legend:** `[T1]` Portfolio / Static / MVP · `[T2]` Full-Stack / SaaS · `[T3]` High-Scale / Critical  
> Load only items matching the active project's Tier in `.se-context/SPEC.md`.

## Secrets & Configuration
- `[T1]` Zero hardcoded API keys, tokens, passwords, or private keys in code, `.se-context/`, or diagrams.
- `[T1]` Validate required environment variables at startup (fail fast with clear error, never log values).
- `[T2]` Plan secret rotation cadence and separate staging vs. production credentials.

## Input Validation & Injection Defense
- `[T1]` Validate and sanitize all external inputs server-side using strict schemas (e.g., Zod, Pydantic).
- `[T1]` Never build SQL queries via string concatenation/f-strings; use parameterized queries or ORM bindings (SQLi defense).
- `[T1]` Avoid `eval()`, `exec()`, `new Function()`, and `subprocess(..., shell=True)` with untrusted input (Command Injection defense).
- `[T1]` Sanitize HTML/rich text and avoid raw `dangerouslySetInnerHTML` / `innerHTML` (XSS defense).
- `[T2]` Normalize and jail file paths against a base directory before reading/writing (Path Traversal defense).
- `[T2]` Allowlist fields explicitly on update endpoints rather than spreading raw request bodies into DB models (Mass Assignment defense).
- `[T2]` Validate outbound URLs against private IP/metadata ranges (`127.0.0.1`, `169.254.169.254`) when fetching user-supplied URLs (SSRF defense).
- `[T2]` Validate redirect targets against an allowlist of internal paths/domains (Open Redirect defense).

## Browser & Transport Security Headers
- `[T1]` Enforce HTTPS/TLS everywhere; set `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY` (clickjacking), and `Referrer-Policy`.
- `[T2]` Configure Content Security Policy (`CSP`) and strict CORS allowlists (never `*` with credentials).
- `[T2]` Protect state-changing cookie-based routes with CSRF tokens or `SameSite=Lax/Strict`.

## Auth, Session & Account Lifecycle
- `[T2]` Hash passwords with Argon2id or bcrypt (never `MD5`, `SHA1`, or unsalted SHA-256).
- `[T2]` Set auth cookies with `HttpOnly`, `Secure`, and `SameSite=Lax|Strict`.
- `[T2]` Enforce authorization (RBAC / Row-Level Security / ownership checks) on every resource fetch/mutation (IDOR defense).
- `[T2]` Implement brute-force protection & progressive account lockout on login/OTP endpoints.
- `[T2]` Password reset & magic links must be cryptographically random, single-use, hashed in storage, and short-lived (< 10–15 min).
- `[T2]` Implement short-lived access tokens with refresh-token rotation & revocation on logout/compromise.
- `[T3]` Support Passkeys (WebAuthn) and/or Single Sign-On (OIDC/SAML) where enterprise/multi-org auth is required.

## File Upload Security
- `[T2]` Verify file type via magic bytes / MIME sniffing (never trust filename extension alone).
- `[T2]` Enforce strict per-file size limits and randomize stored filenames (strip path separators).
- `[T2]` Store uploaded files outside executable web roots (e.g., private object storage / signed URLs, never execute uploads).

## Governance & Pre-Release Security
- `[T3]` Maintain immutable **Audit Logs** (who did what, when, to which resource, from where) for sensitive mutations.
- `[T3]` Run automated DAST / Penetration checks (e.g., OWASP ZAP / security probes) before major production releases.
