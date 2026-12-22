"""6-Pillar Tier-Filtered Production & AI Readiness Auditor for Roberta SE Toolkit.

Scans a repository across 6 engineering domains:
  1. Security & Auth
  2. Resilience & APIs
  3. Database & Data Integrity
  4. Testing & Observability
  5. Infrastructure, Scaling & Dependencies
  6. AI Safety, Supply-Chain & Privacy

Checks are filtered by Project Tier (1, 2, or 3) from `.se-context/SPEC.md`
so small Tier 1 portfolios are not overwhelmed by Tier 3 enterprise checks.
"""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
from typing import Any

from engine.context_manager import get_project_tier
from engine.drift_auditor import _scan_secrets, audit_project
from engine.pattern_learner import IGNORED_DIRS

CODE_EXTS = {".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs"}
SCHEMA_EXTS = {".sql", ".prisma"}
SKIP_SELF_FILES = {"production_auditor.py", "drift_auditor.py", "verify_roberta.py"}

# Static anti-pattern regexes: (rule_id, pillar, min_tier, severity, message, pattern)
STATIC_RULES: list[tuple[str, str, int, str, str, re.Pattern[str]]] = [
    (
        "SEC-WEAK-HASH",
        "1. Security & Auth",
        1,
        "HIGH",
        "Weak cryptographic hash (MD5/SHA1) detected; use Argon2id/bcrypt for passwords or SHA-256+ for checksums.",
        re.compile(r"""(?i)\b(?:hashlib\.(?:md5|sha1)|createHash\(\s*['"](?:md5|sha1)['"]\s*\))"""),
    ),
    (
        "SEC-CMD-INJECTION",
        "1. Security & Auth",
        1,
        "CRITICAL",
        "subprocess called with shell=True (command injection risk); pass argument list with shell=False.",
        re.compile(r"""subprocess\.\w+\([^)]*shell\s*=\s*True"""),
    ),
    (
        "SEC-EVAL",
        "1. Security & Auth",
        1,
        "HIGH",
        "Dynamic code execution (eval / new Function) detected; avoid evaluating untrusted strings.",
        re.compile(r"""(?<![.\w])(?:eval\s*\(|new\s+Function\s*\()"""),
    ),
    (
        "SEC-XSS-SINK",
        "1. Security & Auth",
        1,
        "HIGH",
        "Raw HTML injection sink (dangerouslySetInnerHTML / innerHTML); sanitize HTML before rendering.",
        re.compile(r"""dangerouslySetInnerHTML|\.innerHTML\s*="""),
    ),
    (
        "SEC-SQLI-CONCAT",
        "1. Security & Auth",
        1,
        "CRITICAL",
        "Potential SQL string interpolation detected; use parameterized queries or ORM bindings.",
        re.compile(
            r"""(?i)(?:f["']|`)\s*(?:SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM)\b[^"'`]*\{[^}]+\}"""
        ),
    ),
    (
        "RES-PY-NO-TIMEOUT",
        "2. Resilience & APIs",
        1,
        "MEDIUM",
        "Python requests call without explicit timeout=; set timeout=(connect, read) to prevent hung workers.",
        re.compile(r"""\brequests\.(?:get|post|put|patch|delete)\((?![^)]*\btimeout\s*=)[^)]*\)"""),
    ),
    (
        "RES-FETCH-NO-TIMEOUT",
        "2. Resilience & APIs",
        1,
        "MEDIUM",
        "fetch() call without AbortSignal/timeout detected; attach AbortSignal.timeout() or AbortController.",
        re.compile(r"""(?<![.\w])fetch\(\s*[^,)]+(?:\s*,\s*\{(?![^}]*\bsignal\b)[^}]*\})?\s*\)"""),
    ),
    (
        "PRIVACY-LOCALSTORAGE-SENSITIVE",
        "6. AI Safety & Privacy",
        1,
        "HIGH",
        "Sensitive key stored in plaintext localStorage; move tokens/PII to HttpOnly cookies or encrypted IndexedDB.",
        re.compile(
            r"""(?i)localStorage\.setItem\(\s*["'][^"']*(?:token|secret|password|passwd|apikey|api_key|jwt|session|auth)[^"']*["']"""
        ),
    ),
]

SEVERITY_PENALTY = {
    "CRITICAL": 25,
    "HIGH": 12,
    "MEDIUM": 5,
    "LOW": 2,
    "INFO": 0,
}


def _iter_project_files(project_root: Path):
    for p in project_root.rglob("*"):
        if any(part in IGNORED_DIRS for part in p.parts):
            continue
        if p.is_file():
            yield p


def _check_security_headers(project_root: Path, tier: int, findings: list[dict[str, Any]]) -> None:
    """Check Next.js / Vercel config files (when present) for security headers."""
    candidates = [
        project_root / "next.config.js",
        project_root / "next.config.mjs",
        project_root / "next.config.ts",
        project_root / "vercel.json",
    ]
    existing = [c for c in candidates if c.exists()]
    if not existing:
        return
    combined = "\n".join(c.read_text(encoding="utf-8", errors="ignore") for c in existing)
    if "X-Frame-Options" not in combined and "Content-Security-Policy" not in combined:
        findings.append(
            {
                "rule": "SEC-HEADERS",
                "pillar": "1. Security & Auth",
                "tier": 1,
                "severity": "MEDIUM",
                "file": existing[0].relative_to(project_root).as_posix(),
                "line": 1,
                "message": "Web config found without X-Frame-Options or Content-Security-Policy headers.",
            }
        )


def _check_database_schemas(project_root: Path, tier: int, findings: list[dict[str, Any]]) -> None:
    if tier < 2:
        return
    for p in _iter_project_files(project_root):
        if p.suffix.lower() not in SCHEMA_EXTS and p.name != "models.py":
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        rel = p.relative_to(project_root).as_posix()
        if p.suffix.lower() == ".prisma" and "model " in text and "@@index" not in text:
            findings.append(
                {
                    "rule": "DB-NO-INDEX",
                    "pillar": "3. Database & Data",
                    "tier": 2,
                    "severity": "MEDIUM",
                    "file": rel,
                    "line": 1,
                    "message": "Prisma schema defines models without any @@index; index foreign keys & query columns.",
                }
            )
        if p.suffix.lower() == ".sql" and re.search(r"(?i)\bCREATE\s+TABLE\b", text) and not re.search(
            r"(?i)\bCREATE\s+(?:UNIQUE\s+)?INDEX\b", text
        ):
            findings.append(
                {
                    "rule": "DB-NO-INDEX",
                    "pillar": "3. Database & Data",
                    "tier": 2,
                    "severity": "MEDIUM",
                    "file": rel,
                    "line": 1,
                    "message": "SQL schema creates tables without explicit CREATE INDEX statements.",
                }
            )


def _check_testing_and_observability(
    project_root: Path, tier: int, findings: list[dict[str, Any]]
) -> None:
    if tier < 2:
        return
    has_tests = False
    has_api = False
    has_health = False

    for p in _iter_project_files(project_root):
        rel = p.relative_to(project_root).as_posix().lower()
        name = p.name.lower()
        if (
            "/tests/" in f"/{rel}"
            or rel.startswith("tests/")
            or ".test." in name
            or ".spec." in name
            or name.startswith("test_")
            or name.startswith("verify_")
        ):
            has_tests = True
        if "/api/" in f"/{rel}" or rel.startswith("api/"):
            has_api = True
            if "health" in rel:
                has_health = True

    if not has_tests:
        findings.append(
            {
                "rule": "OBS-NO-TESTS",
                "pillar": "4. Testing & Observability",
                "tier": 2,
                "severity": "MEDIUM",
                "file": ".",
                "line": 0,
                "message": "No automated test files detected (tests/, *.test.*, verify_*.py).",
            }
        )
    if has_api and not has_health:
        findings.append(
            {
                "rule": "OBS-NO-HEALTH",
                "pillar": "4. Testing & Observability",
                "tier": 2,
                "severity": "LOW",
                "file": ".",
                "line": 0,
                "message": "API routes detected without a dedicated /api/health or /health liveness endpoint.",
            }
        )


def _check_infra_and_hygiene(
    project_root: Path, tier: int, include_deps: bool, findings: list[dict[str, Any]]
) -> None:
    gitignore = project_root / ".gitignore"
    if not gitignore.exists():
        findings.append(
            {
                "rule": "INFRA-NO-GITIGNORE",
                "pillar": "5. Infra, Scale & UX",
                "tier": 1,
                "severity": "MEDIUM",
                "file": ".gitignore",
                "line": 0,
                "message": "Missing .gitignore; add one ignoring .env, node_modules/, and .venv/.",
            }
        )
    else:
        gi_text = gitignore.read_text(encoding="utf-8", errors="ignore")
        if ".env" not in gi_text:
            findings.append(
                {
                    "rule": "INFRA-GITIGNORE-ENV",
                    "pillar": "5. Infra, Scale & UX",
                    "tier": 1,
                    "severity": "HIGH",
                    "file": ".gitignore",
                    "line": 0,
                    "message": ".gitignore does not ignore .env files (high risk of leaking secrets).",
                }
            )

    dockerfile = project_root / "Dockerfile"
    if tier >= 2 and dockerfile.exists():
        df_text = dockerfile.read_text(encoding="utf-8", errors="ignore")
        if not re.search(r"^\s*USER\s+\S+", df_text, re.MULTILINE):
            findings.append(
                {
                    "rule": "INFRA-DOCKER-ROOT",
                    "pillar": "5. Infra, Scale & UX",
                    "tier": 2,
                    "severity": "MEDIUM",
                    "file": "Dockerfile",
                    "line": 1,
                    "message": "Dockerfile lacks a non-root USER instruction.",
                }
            )

    if include_deps:
        # Check package-lock.json in root or engine/
        for lock_dir in (project_root, project_root / "engine"):
            if (lock_dir / "package-lock.json").exists():
                try:
                    proc = subprocess.run(
                        ["npm.cmd", "audit", "--json"],
                        cwd=str(lock_dir),
                        capture_output=True,
                        text=True,
                        timeout=25,
                        check=False,
                    )
                except subprocess.TimeoutExpired:
                    findings.append(
                        {
                            "rule": "INFRA-NPM-AUDIT-TIMEOUT",
                            "pillar": "5. Infra, Scale & UX",
                            "tier": 1,
                            "severity": "INFO",
                            "file": (lock_dir / "package-lock.json").relative_to(project_root).as_posix(),
                            "line": 0,
                            "message": "npm audit timed out after 25s; re-run when registry access is responsive.",
                        }
                    )
                    continue
                try:
                    data = json.loads(proc.stdout or "{}")
                    vulns = data.get("metadata", {}).get("vulnerabilities", {})
                    high_crit = int(vulns.get("high", 0)) + int(vulns.get("critical", 0))
                    if high_crit > 0:
                        findings.append(
                            {
                                "rule": "INFRA-NPM-AUDIT",
                                "pillar": "5. Infra, Scale & UX",
                                "tier": 1,
                                "severity": "HIGH",
                                "file": (lock_dir / "package-lock.json").relative_to(project_root).as_posix(),
                                "line": 0,
                                "message": f"npm audit reported {high_crit} high/critical vulnerability(ies).",
                            }
                        )
                except json.JSONDecodeError:
                    pass


LLM_CALL_RE = re.compile(r"""\b(?:chat\.completions\.create|messages\.create|responses\.create)\(""")
MAX_TOKENS_RE = re.compile(r"""\b(?:max_tokens|max_completion_tokens|max_output_tokens)\b""")


def _check_ai_and_supply_chain(
    project_root: Path, tier: int, findings: list[dict[str, Any]]
) -> None:
    """Check Pillar 6: wildcard dependencies, missing lockfiles, and unbounded LLM calls."""
    pkg_json = project_root / "package.json"
    if pkg_json.exists():
        try:
            data = json.loads(pkg_json.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            data = {}
        all_deps = {
            **(data.get("dependencies") or {}),
            **(data.get("devDependencies") or {}),
        }
        for dep_name, ver_spec in all_deps.items():
            if str(ver_spec).strip().lower() in {"*", "latest", "x"}:
                findings.append(
                    {
                        "rule": "SUPPLY-WILDCARD-DEP",
                        "pillar": "6. AI Safety & Privacy",
                        "tier": 1,
                        "severity": "HIGH",
                        "file": "package.json",
                        "line": 1,
                        "message": f"Unpinned wildcard/latest dependency '{dep_name}': '{ver_spec}'; pin an explicit SemVer range.",
                    }
                )
        if tier >= 2 and all_deps:
            has_node_lock = any(
                (project_root / lock).exists()
                for lock in ("package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lockb", "bun.lock")
            )
            if not has_node_lock:
                findings.append(
                    {
                        "rule": "SUPPLY-NO-LOCKFILE",
                        "pillar": "6. AI Safety & Privacy",
                        "tier": 2,
                        "severity": "MEDIUM",
                        "file": "package.json",
                        "line": 1,
                        "message": "No Node lockfile found (package-lock.json / pnpm-lock.yaml / yarn.lock); commit a lockfile to prevent supply-chain drift.",
                    }
                )

    pyproject = project_root / "pyproject.toml"
    if pyproject.exists():
        py_text = pyproject.read_text(encoding="utf-8", errors="ignore")
        if re.search(r"""["'][a-zA-Z0-9_-]+\s*(?:==\s*\*|@\s*\*)\s*["']""", py_text):
            findings.append(
                {
                    "rule": "SUPPLY-WILDCARD-DEP",
                    "pillar": "6. AI Safety & Privacy",
                    "tier": 1,
                    "severity": "HIGH",
                    "file": "pyproject.toml",
                    "line": 1,
                    "message": "Unpinned wildcard dependency detected in pyproject.toml; pin explicit version bounds.",
                }
            )
        if tier >= 2 and "dependencies" in py_text:
            has_py_lock = any(
                (project_root / lock).exists()
                for lock in ("uv.lock", "poetry.lock", "pdm.lock", "requirements.lock")
            )
            if not has_py_lock:
                findings.append(
                    {
                        "rule": "SUPPLY-NO-LOCKFILE",
                        "pillar": "6. AI Safety & Privacy",
                        "tier": 2,
                        "severity": "MEDIUM",
                        "file": "pyproject.toml",
                        "line": 1,
                        "message": "No Python lockfile found (uv.lock / poetry.lock / pdm.lock); commit a lockfile for reproducible installs.",
                    }
                )

    if tier >= 2:
        for path in _iter_project_files(project_root):
            if path.suffix.lower() not in CODE_EXTS or path.name in SKIP_SELF_FILES:
                continue
            if path.name.lower().endswith((".min.js", ".min.mjs", ".min.cjs")):
                continue
            try:
                lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
            except OSError:
                continue
            rel = path.relative_to(project_root).as_posix()
            for idx, line in enumerate(lines):
                stripped = line.strip()
                if stripped.startswith(("#", "//", "*")):
                    continue
                if LLM_CALL_RE.search(line):
                    window = "\n".join(lines[idx : min(len(lines), idx + 12)])
                    if not MAX_TOKENS_RE.search(window):
                        findings.append(
                            {
                                "rule": "AI-NO-MAX-TOKENS",
                                "pillar": "6. AI Safety & Privacy",
                                "tier": 2,
                                "severity": "MEDIUM",
                                "file": rel,
                                "line": idx + 1,
                                "message": "LLM completion call lacks explicit max_tokens / max_output_tokens cap (cost circuit-breaker risk).",
                            }
                        )


def run_production_audit(
    project_root: Path,
    tier_override: int | None = None,
    include_deps: bool = False,
) -> dict[str, Any]:
    """Run the 5-pillar tier-filtered production readiness audit."""
    project_root = Path(project_root).resolve()
    tier = tier_override if tier_override in (1, 2, 3) else get_project_tier(project_root, default=2)

    drift = audit_project(project_root)
    findings: list[dict[str, Any]] = []

    # 1. Secret findings from drift auditor
    for sec in _scan_secrets(project_root):
        findings.append(
            {
                "rule": "SEC-HARDCODED-SECRET",
                "pillar": "1. Security & Auth",
                "tier": 1,
                "severity": "CRITICAL",
                "file": sec["file"],
                "line": sec["line"],
                "message": f"Potential hardcoded secret detected ({sec['rule']}).",
            }
        )

    # 2. Static source rules
    for path in _iter_project_files(project_root):
        if path.suffix.lower() not in CODE_EXTS or path.name in SKIP_SELF_FILES:
            continue
        if path.name.lower().endswith((".min.js", ".min.mjs", ".min.cjs")):
            continue
        try:
            lines = path.read_text(encoding="utf-8", errors="ignore").splitlines()
        except OSError:
            continue
        rel = path.relative_to(project_root).as_posix()
        for line_no, line in enumerate(lines, start=1):
            stripped = line.strip()
            if stripped.startswith(("#", "//", "*")):
                continue
            for rule_id, pillar, min_tier, severity, msg, pattern in STATIC_RULES:
                if min_tier > tier:
                    continue
                if pattern.search(line):
                    findings.append(
                        {
                            "rule": rule_id,
                            "pillar": pillar,
                            "tier": min_tier,
                            "severity": severity,
                            "file": rel,
                            "line": line_no,
                            "message": msg,
                        }
                    )

    # 3. Domain config & structural checks
    _check_security_headers(project_root, tier, findings)
    _check_database_schemas(project_root, tier, findings)
    _check_testing_and_observability(project_root, tier, findings)
    _check_infra_and_hygiene(project_root, tier, include_deps, findings)
    _check_ai_and_supply_chain(project_root, tier, findings)

    # Score calculation (0..100)
    penalty = sum(SEVERITY_PENALTY.get(f["severity"], 0) for f in findings)
    score = max(0, 100 - penalty)

    has_critical = any(f["severity"] == "CRITICAL" for f in findings)
    has_high = any(f["severity"] == "HIGH" for f in findings)
    if has_critical:
        status = "FAIL"
    elif has_high or findings or drift["status"] == "WARN":
        status = "WARN"
    else:
        status = "PASS"

    return {
        "project": project_root.name,
        "tier": tier,
        "status": status,
        "score": score,
        "drift_status": drift["status"],
        "undocumented_dirs": drift["undocumented_dirs"],
        "undocumented_routes": drift["undocumented_routes"],
        "findings": findings,
    }


def format_production_report(result: dict[str, Any]) -> str:
    lines = [
        f"=== Roberta 6-Pillar Production & AI Readiness Audit: {result['project']} ===",
        f"Project Tier: Tier {result['tier']} | Status: {result['status']} | Readiness Score: {result['score']}/100",
        f"Architecture Drift: {result['drift_status']}",
    ]
    if result["undocumented_dirs"]:
        lines.append(f"Undocumented dirs: {', '.join(result['undocumented_dirs'])}")
    if not result["findings"]:
        lines.append("Production findings: 0 issues detected across active Tier checks!")
    else:
        lines.append(f"Production findings ({len(result['findings'])}):")
        for f in result["findings"]:
            loc = f"{f['file']}:{f['line']}" if f["line"] else f["file"]
            lines.append(f"  [{f['severity']}] ({f['rule']} | {f['pillar']}) {loc} -> {f['message']}")
    return "\n".join(lines)
