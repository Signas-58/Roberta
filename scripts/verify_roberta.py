"""End-to-End Verification Suite for Roberta SE Toolkit."""

from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile

from PIL import Image, ImageDraw
import yaml

ROOT = Path(__file__).resolve().parent.parent
PYTHON = sys.executable
CLI = ROOT / "bin" / "roberta_cli.py"


def run_cli(*args: str, expect_ok: bool = True) -> subprocess.CompletedProcess[str]:
    proc = subprocess.run(
        [PYTHON, str(CLI), *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if expect_ok and proc.returncode != 0:
        raise AssertionError(
            f"CLI failed ({proc.returncode}): {' '.join(args)}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
        )
    return proc


def main() -> int:
    print("Running Roberta End-to-End Verification Suite (10 checks)...")

    with tempfile.TemporaryDirectory(prefix="roberta_verify_") as tmp:
        ws = Path(tmp) / "sample_app"
        ws.mkdir(parents=True)

        # Create a mock repo layout + a .env file that MUST be ignored by learn
        (ws / "src").mkdir()
        (ws / "src" / "app.ts").write_text("export const primary = '#00F3FF';\n", encoding="utf-8")
        (ws / "src" / "styles.css").write_text(":root { --bp-navy: #0B192C; }\n", encoding="utf-8")
        (ws / ".env").write_text("SUPER_SECRET=should_never_be_learned\n", encoding="utf-8")

        # 1. init
        run_cli("init", "--path", str(ws), "--name", "SampleApp")
        for fname in ("SPEC.md", "ARCHITECTURE.md", "PROGRESS.md", "DECISIONS.md"):
            assert (ws / ".se-context" / fname).exists(), f"Missing {fname}"
        print("  [1/8] PASS — init scaffolded .se-context/")

        # 2. plan
        run_cli("plan", "--path", str(ws), "--part", "A", "--title", "Core Domain")
        assert (ws / ".se-context" / "plans" / "PART-A-PLAN.md").exists()
        print("  [2/8] PASS — plan generated PART-A-PLAN.md")

        # 3. track & decide
        run_cli("track", "--path", str(ws), "--section", "Completed", "--entry", "Finished Part A")
        run_cli(
            "decide",
            "--path",
            str(ws),
            "--title",
            "Use TypeScript",
            "--decision",
            "Use strict TypeScript",
            "--rationale",
            "Type safety across modules",
        )
        assert "Finished Part A" in (ws / ".se-context" / "PROGRESS.md").read_text(encoding="utf-8")
        assert "ADR-002" in (ws / ".se-context" / "DECISIONS.md").read_text(encoding="utf-8")
        print("  [3/8] PASS — track and decide updated living docs")

        # 4. learn (and verify .env is ignored)
        dna_dir = Path(tmp) / "dna"
        run_cli("learn", "--repos", str(ws), "--out", str(dna_dir))
        profile_text = (dna_dir / "dna-profile.json").read_text(encoding="utf-8")
        assert "should_never_be_learned" not in profile_text
        assert (dna_dir / "frontend-dna.md").exists()
        assert (dna_dir / "backend-dna.md").exists()
        print("  [4/8] PASS — learn extracted DNA and ignored .env")

        # 5. diagram (.excalidraw + .svg)
        diag_dir = ws / "docs" / "diagrams"
        run_cli("diagram", "--path", str(ws), "--out", str(diag_dir), "--name", "architecture")
        exc = json.loads((diag_dir / "architecture.excalidraw").read_text(encoding="utf-8"))
        assert exc["type"] == "excalidraw" and len(exc["elements"]) > 0
        svg_text = (diag_dir / "architecture.svg").read_text(encoding="utf-8")
        assert "<svg" in svg_text and "<path" in svg_text
        print("  [5/8] PASS — diagram emitted valid .excalidraw + Rough.js .svg")

        # 6. sketch (UI PNG -> 1920x1080 blueprint sketch)
        mock_ui = Path(tmp) / "mock_ui.png"
        im = Image.new("RGB", (800, 500), (245, 248, 252))
        d = ImageDraw.Draw(im)
        d.rectangle([20, 20, 780, 100], outline=(30, 41, 59), width=3)
        d.rectangle([20, 130, 380, 460], outline=(59, 130, 246), width=3)
        im.save(mock_ui)

        callouts_file = Path(tmp) / "callouts.json"
        callouts_file.write_text(
            json.dumps([{"label": "HEADER BAR", "x": 0.03, "y": 0.04, "w": 0.94, "h": 0.16}]),
            encoding="utf-8",
        )
        sketch_out = ws / "docs" / "sketches" / "ui-sketch.png"
        run_cli(
            "sketch",
            "--input",
            str(mock_ui),
            "--output",
            str(sketch_out),
            "--title",
            "VERIFY UI",
            "--callouts",
            str(callouts_file),
        )
        with Image.open(sketch_out) as rendered:
            assert rendered.size == (1920, 1080), f"Unexpected sketch size: {rendered.size}"
        print("  [6/8] PASS — sketch rendered 1920x1080 Blueprint wireframe")

        # 7. audit (clean PASS + synthetic secret leak FAIL)
        clean_audit = run_cli("audit", "--path", str(ROOT), "--json")
        assert json.loads(clean_audit.stdout)["status"] == "PASS"

        leak_file = ws / "src" / "leak_test.ts"
        synthetic_token = "ghp_" + ("A" * 24)
        leak_file.write_text(f'export const leaked = "{synthetic_token}";\n', encoding="utf-8")
        leak_audit = run_cli("audit", "--path", str(ws), "--json", expect_ok=False)
        assert leak_audit.returncode == 1
        assert json.loads(leak_audit.stdout)["status"] == "FAIL"
        print("  [7/8] PASS — audit passed clean repo and caught synthetic secret leak")

        # 8. Antigravity plugin schema, token budget & skills frontmatter
        pj = json.loads((ROOT / "plugin.json").read_text(encoding="utf-8"))
        allowed = {
            "name", "displayName", "description", "version", "logo",
            "suggestedPrompts", "author", "repository", "homepage", "disabled",
        }
        assert set(pj.keys()).issubset(allowed)
        assert (ROOT / pj["logo"]).exists()
        agents = (ROOT / "rules" / "AGENTS.md").read_text(encoding="utf-8")
        est_tokens = int(len(agents.split()) * 1.35)
        assert est_tokens < 1500, f"AGENTS.md too large: {est_tokens} tokens"
        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        assert len(skills) == 5
        for s in skills:
            meta = yaml.safe_load(s.read_text(encoding="utf-8").split("---")[1])
            assert meta.get("name") and meta.get("description")
        print(f"  [8/9] PASS — plugin.json, 5 skills & AGENTS.md (~{est_tokens} tokens) valid")

        # 9. Production Readiness Auditor (--prod + Tier 1 vs Tier 3 filtering)
        roberta_prod = run_cli("audit", "--path", str(ROOT), "--prod", "--json")
        rp_data = json.loads(roberta_prod.stdout)
        assert rp_data["status"] == "PASS" and rp_data["score"] == 100, f"Unexpected Roberta prod audit: {rp_data}"

        vuln_ws = Path(tmp) / "vuln_app"
        (vuln_ws / "src").mkdir(parents=True)
        (vuln_ws / ".gitignore").write_text(".env\n", encoding="utf-8")
        (vuln_ws / "src" / "bad.py").write_text(
            "import hashlib, subprocess\n"
            "h = hashlib.md5(b'pw').hexdigest()\n"
            "subprocess.run('ls', shell=True)\n",
            encoding="utf-8",
        )
        (vuln_ws / "src" / "bad.tsx").write_text(
            "export async function load() { await fetch('https://example.com'); }\n"
            "export const view = { dangerouslySetInnerHTML: { __html: '<b>x</b>' } };\n",
            encoding="utf-8",
        )
        vuln_t1 = run_cli("audit", "--path", str(vuln_ws), "--prod", "--tier", "1", "--json", expect_ok=False)
        t1_rules = {f["rule"] for f in json.loads(vuln_t1.stdout)["findings"]}
        assert {"SEC-WEAK-HASH", "SEC-CMD-INJECTION", "SEC-XSS-SINK", "RES-FETCH-NO-TIMEOUT"}.issubset(t1_rules)
        assert "OBS-NO-TESTS" not in t1_rules, "Tier 1 should skip Tier 2+ OBS-NO-TESTS check"

        vuln_t3 = run_cli("audit", "--path", str(vuln_ws), "--prod", "--tier", "3", "--json", expect_ok=False)
        t3_rules = {f["rule"] for f in json.loads(vuln_t3.stdout)["findings"]}
        assert "OBS-NO-TESTS" in t3_rules, "Tier 3 should enforce OBS-NO-TESTS check"
        print("  [9/10] PASS — audit --prod caught anti-patterns and enforced Tier 1 vs Tier 3 filtering")

        # 10. SemVer README Sync & Antigravity Lifecycle Hooks (PreToolUse + Stop)
        hook_ws = Path(tmp) / "hook_repo"
        hook_ws.mkdir(parents=True)
        subprocess.run(["git", "init", "-b", "main"], cwd=str(hook_ws), capture_output=True, check=True)
        (hook_ws / "README.md").write_text("# HookRepo\n\nInitial readme.\n", encoding="utf-8")
        (hook_ws / "app.py").write_text("print('hello')\n", encoding="utf-8")

        # Stale README -> release --check --strict must fail (exit 1)
        chk = run_cli("release", "--path", str(hook_ws), "--check", "--strict", expect_ok=False)
        assert chk.returncode == 1

        # PreToolUse on `git push` -> must return decision == "deny"
        hook_script = ROOT / "hooks" / "roberta_hook.py"
        pre_payload = json.dumps({
            "hookEventName": "PreToolUse",
            "cwd": str(hook_ws),
            "toolCall": {"id": "t1", "name": "run_command", "args": {"CommandLine": "git push origin main"}},
        })
        pre_proc = subprocess.run([PYTHON, str(hook_script)], input=pre_payload, capture_output=True, text=True, check=True)
        assert json.loads(pre_proc.stdout).get("decision") == "deny"

        # Stop hook -> first fire returns "continue"; when continuationActive=True returns {}
        stop_payload_1 = json.dumps({
            "hookEventName": "Stop",
            "cwd": str(hook_ws),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
        })
        stop_1 = subprocess.run([PYTHON, str(hook_script)], input=stop_payload_1, capture_output=True, text=True, check=True)
        assert json.loads(stop_1.stdout).get("decision") == "continue"

        stop_payload_2 = json.dumps({
            "hookEventName": "Stop",
            "cwd": str(hook_ws),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": True,
        })
        stop_2 = subprocess.run([PYTHON, str(hook_script)], input=stop_payload_2, capture_output=True, text=True, check=True)
        assert json.loads(stop_2.stdout) == {}

        # Bump minor -> README updated to v0.2.0 + Changelog -> PreToolUse now allows push ({})
        run_cli("release", "--path", str(hook_ws), "--bump", "minor", "--summary", "Added initial app module")
        readme_after = (hook_ws / "README.md").read_text(encoding="utf-8")
        assert "v0.2.0" in readme_after and "## Changelog" in readme_after
        pre_proc_2 = subprocess.run([PYTHON, str(hook_script)], input=pre_payload, capture_output=True, text=True, check=True)
        assert json.loads(pre_proc_2.stdout) == {}
        print("  [10/10] PASS — SemVer README sync & Antigravity PreToolUse/Stop hooks verified")

    print("\nALL 10 ROBERTA VERIFICATION CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
