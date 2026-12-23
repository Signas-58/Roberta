"""End-to-End Verification Suite for Roberta SE Toolkit."""

from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

import numpy as np
from PIL import Image, ImageDraw, ImageFont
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
    print("Running Roberta End-to-End Verification Suite (18 checks)...")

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
        print("  [1/11] PASS — init scaffolded .se-context/")

        # 2. plan
        run_cli("plan", "--path", str(ws), "--part", "A", "--title", "Core Domain")
        assert (ws / ".se-context" / "plans" / "PART-A-PLAN.md").exists()
        print("  [2/11] PASS — plan generated PART-A-PLAN.md")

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
        print("  [3/11] PASS — track and decide updated living docs")

        # 4. learn (and verify .env is ignored)
        dna_dir = Path(tmp) / "dna"
        run_cli("learn", "--repos", str(ws), "--out", str(dna_dir))
        profile_text = (dna_dir / "dna-profile.json").read_text(encoding="utf-8")
        assert "should_never_be_learned" not in profile_text
        assert (dna_dir / "frontend-dna.md").exists()
        assert (dna_dir / "backend-dna.md").exists()
        print("  [4/11] PASS — learn extracted DNA and ignored .env")

        # 5. diagram (.excalidraw + .svg) — both AST mode on Roberta and folder mode on mock workspace
        diag_dir = ws / "docs" / "diagrams"
        run_cli("diagram", "--path", str(ws), "--out", str(diag_dir), "--name", "architecture", "--mode", "folders")
        exc = json.loads((diag_dir / "architecture.excalidraw").read_text(encoding="utf-8"))
        assert exc["type"] == "excalidraw" and len(exc["elements"]) > 0
        svg_text = (diag_dir / "architecture.svg").read_text(encoding="utf-8")
        assert "<svg" in svg_text and "<path" in svg_text

        ast_diag_dir = Path(tmp) / "ast_diagrams"
        run_cli("diagram", "--path", str(ROOT), "--out", str(ast_diag_dir), "--name", "roberta-ast", "--mode", "ast")
        ast_exc = json.loads((ast_diag_dir / "roberta-ast.excalidraw").read_text(encoding="utf-8"))
        ast_svg = (ast_diag_dir / "roberta-ast.svg").read_text(encoding="utf-8")
        assert "AST MODULE" in ast_svg and "context_manager.py" in ast_svg
        assert any(el.get("id") == "mod_bin_roberta_cli_py" for el in ast_exc["elements"])
        assert any(el.get("type") == "arrow" for el in ast_exc["elements"])
        print("  [5/11] PASS — diagram emitted AST-traced + folder Rough.js .excalidraw & .svg")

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
        print("  [6/11] PASS — sketch rendered 1920x1080 Blueprint wireframe")

        # 7. audit (clean PASS + synthetic secret leak FAIL)
        clean_audit = run_cli("audit", "--path", str(ROOT), "--json")
        assert json.loads(clean_audit.stdout)["status"] == "PASS"

        leak_file = ws / "src" / "leak_test.ts"
        synthetic_token = "ghp_" + ("A" * 24)
        leak_file.write_text(f'export const leaked = "{synthetic_token}";\n', encoding="utf-8")
        leak_audit = run_cli("audit", "--path", str(ws), "--json", expect_ok=False)
        assert leak_audit.returncode == 1
        assert json.loads(leak_audit.stdout)["status"] == "FAIL"
        print("  [7/11] PASS — audit passed clean repo and caught synthetic secret leak")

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
        print(f"  [8/11] PASS — plugin.json, 5 skills & AGENTS.md (~{est_tokens} tokens) valid")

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
        print("  [9/11] PASS — audit --prod caught anti-patterns and enforced Tier 1 vs Tier 3 filtering")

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
        print("  [10/11] PASS — SemVer README sync & Antigravity PreToolUse/Stop hooks verified")

        # 11. Standalone Blueprint HTML & PDF Manual Exporter + Path/XSS safety
        manual_md = ws / "docs" / "USER_MANUAL.md"
        manual_md.write_text(
            "# SampleApp User Manual\n\n"
            "Unsafe text: <script>alert(1)</script>\n\n"
            "![Architecture](diagrams/architecture.svg)\n\n"
            "![UI Sketch](sketches/ui-sketch.png)\n\n"
            "![Traversal](../../../outside.png)\n",
            encoding="utf-8",
        )
        exp_res = json.loads(
            run_cli("export-manual", "--path", str(ws), "--pdf", "--json").stdout
        )
        html_out = Path(exp_res["output_html"]).read_text(encoding="utf-8")
        assert "<svg" in html_out and "data:image/png;base64," in html_out
        assert "[Blocked image outside project root" in html_out
        assert "<script>alert(1)</script>" not in html_out
        assert exp_res["pdf_generated"], "PDF export failed when testing --pdf"
        pdf_bytes = Path(exp_res["output_pdf"]).read_bytes()
        assert pdf_bytes.startswith(b"%PDF-"), "Invalid PDF header"
        print("  [11/12] PASS — export-manual generated Blueprint HTML/PDF with asset & XSS safety")

        # 12. Multi-Route Headless Screen Capture + Sketch Pipeline + SSRF Guard
        ssrf_res = run_cli(
            "capture",
            "--urls",
            "https://169.254.169.254/latest/meta-data",
            "--out-dir",
            str(ws / "docs" / "sketches"),
            expect_ok=False,
        )
        assert ssrf_res.returncode != 0, "SSRF guard should reject metadata IP URLs"

        class _MockAppHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = (
                    b"<!doctype html><html><body style='background:#0f172a;color:#f8fafc;padding:40px;'>"
                    b"<header style='border:2px solid #00f3ff;padding:20px;'><h1>Dashboard</h1></header>"
                    b"<main style='margin-top:20px;border:2px solid #fff;padding:40px;'>Metrics Grid</main>"
                    b"</body></html>"
                )
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, format, *args):
                pass

        server = ThreadingHTTPServer(("127.0.0.1", 0), _MockAppHandler)
        port = server.server_address[1]
        t = threading.Thread(target=server.serve_forever, daemon=True)
        t.start()
        try:
            cap_dir = ws / "docs" / "captured"
            cap_out = run_cli(
                "capture",
                "--urls",
                f"http://127.0.0.1:{port}/dashboard",
                "--out-dir",
                str(cap_dir),
                "--viewport",
                "desktop",
                "--sketch",
                "--json",
            )
            items = json.loads(cap_out.stdout)
            assert len(items) == 1
            assert Path(items[0]["screenshot"]).exists()
            with Image.open(items[0]["sketch"]) as sk_im:
                assert sk_im.size == (1920, 1080)
        finally:
            server.shutdown()
            server.server_close()

        print("  [12/13] PASS — capture rendered live route -> Blueprint sketch with SSRF guard")

        # 13. Pillar 6 AI Safety, Supply-Chain & Destructive-Command Guardrails
        assert (ROOT / "checklists" / "06-ai-safety-guardrails.md").exists()
        assert "06-ai-safety-guardrails.md" in (ROOT / "skills" / "se-plan" / "SKILL.md").read_text(encoding="utf-8")

        for bad_cmd in ("git push --force origin main", "rm -rf ./src", "DROP TABLE users;"):
            dest_payload = json.dumps({
                "hookEventName": "PreToolUse",
                "cwd": str(hook_ws),
                "toolCall": {"id": "d1", "name": "run_command", "args": {"CommandLine": bad_cmd}},
            })
            dest_proc = subprocess.run([PYTHON, str(hook_script)], input=dest_payload, capture_output=True, text=True, check=True)
            assert json.loads(dest_proc.stdout).get("decision") == "force_ask", f"Expected force_ask for: {bad_cmd}"

        ai_ws = Path(tmp) / "ai_app"
        (ai_ws / "src").mkdir(parents=True)
        (ai_ws / ".gitignore").write_text(".env\n", encoding="utf-8")
        (ai_ws / "package.json").write_text(
            json.dumps({"name": "ai-app", "dependencies": {"openai": "*"}}),
            encoding="utf-8",
        )
        (ai_ws / "src" / "chat.ts").write_text(
            "localStorage.setItem('auth_token', token);\n"
            "await client.chat.completions.create({ model: 'gpt-4o-mini', messages });\n",
            encoding="utf-8",
        )
        ai_audit = run_cli("audit", "--path", str(ai_ws), "--prod", "--tier", "2", "--json")
        ai_rules = {f["rule"] for f in json.loads(ai_audit.stdout)["findings"]}
        assert {
            "SUPPLY-WILDCARD-DEP",
            "SUPPLY-NO-LOCKFILE",
            "PRIVACY-LOCALSTORAGE-SENSITIVE",
            "AI-NO-MAX-TOKENS",
        }.issubset(ai_rules), f"Missing Pillar 6 findings: {ai_rules}"
        print("  [13/14] PASS — 06-ai-safety-guardrails, force_ask hook & Pillar 6 audit verified")

        # 14. Interactive Storyboard Engine (Playwright + mock_routes + DOM boxes + cli_run redaction)
        sb_ws = Path(tmp) / "storyboard_app"
        (sb_ws / ".se-context").mkdir(parents=True)
        run_cli("init", "--path", str(sb_ws), "--name", "StoryboardDemo")
        assert (sb_ws / ".se-context" / "manual-storyboard.json").exists()

        class _InteractiveMockHandler(BaseHTTPRequestHandler):
            def do_GET(self):
                body = (
                    b"<!doctype html><html><body style='background:#0f172a;color:#f8fafc;padding:40px;font-family:sans-serif;'>"
                    b"<h1 id='title'>Contact Demo</h1>"
                    b"<input id='email-input' placeholder='Email' style='padding:8px;width:260px;' />"
                    b"<button id='send-btn' onclick=\"fetch('/api/contact',{method:'POST'}).then(r=>r.json()).then(d=>{document.getElementById('status').textContent=d.mocked?'MOCKED_OK':'LIVE';});\">Send</button>"
                    b"<div id='status' style='margin-top:20px;padding:12px;border:1px solid #00f3ff;'>IDLE</div>"
                    b"</body></html>"
                )
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_POST(self):
                raise AssertionError("mock_routes failed to intercept POST /api/contact!")

            def log_message(self, format, *args):
                pass

        sb_server = ThreadingHTTPServer(("127.0.0.1", 0), _InteractiveMockHandler)
        sb_port = sb_server.server_address[1]
        sb_thread = threading.Thread(target=sb_server.serve_forever, daemon=True)
        sb_thread.start()
        try:
            sb_file = sb_ws / ".se-context" / "manual-storyboard.json"
            sb_file.write_text(
                json.dumps(
                    {
                        "project": "StoryboardDemo",
                        "base_url": f"http://127.0.0.1:{sb_port}",
                        "mock_routes": [
                            {
                                "url_pattern": "**/api/contact",
                                "method": "POST",
                                "status": 200,
                                "body": {"success": True, "mocked": True},
                            }
                        ],
                        "flows": [
                            {
                                "name": "Interactive Form & CLI",
                                "viewport": "desktop",
                                "steps": [
                                    {
                                        "action": "goto",
                                        "target": "/",
                                        "caption": "Open form",
                                        "highlight": ["#email-input", "#send-btn"],
                                    },
                                    {
                                        "action": "fill",
                                        "target": "#email-input",
                                        "value": "hr@example.com",
                                        "caption": "Fill email field",
                                        "highlight": "#email-input",
                                    },
                                    {
                                        "action": "click",
                                        "target": "#send-btn",
                                        "caption": "Submit mocked form",
                                        "highlight": "#status",
                                    },
                                    {
                                        "action": "cli_run",
                                        "target": f'"{PYTHON}" -c "print(\'ghp_\' + \'FAKE123456\' * 3)"',
                                        "caption": "Capture redacted CLI output",
                                    },
                                ],
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )
            sb_out_dir = sb_ws / "docs" / "manual-assets"
            sb_res = json.loads(
                run_cli("capture", "--path", str(sb_ws), "--out-dir", str(sb_out_dir), "--json").stdout
            )
            assert sb_res["total_steps"] == 4
            assert len(sb_res["steps"][0]["callouts"]) == 2
            assert sb_res["steps"][0]["callouts"][0]["units"] == "css"
            assert Path(sb_ws / sb_res["steps"][3]["sketch_image"]).exists()
            with Image.open(sb_ws / sb_res["steps"][0]["sketch_image"]) as st_im:
                assert st_im.size == (1920, 1080)
        finally:
            sb_server.shutdown()
            sb_server.server_close()
        print("  [14/15] PASS — Playwright storyboard, mock_routes, DOM boxes & CLI redaction verified")

        # 15. Sketchy Rough.js Blueprint/Paper HTML & PDF Manual Compiler (manual --sync)
        man_paper = json.loads(
            run_cli(
                "manual",
                "--sync",
                "--path",
                str(sb_ws),
                "--theme",
                "paper",
                "--pdf",
                "--skip-capture",
                "--json",
            ).stdout
        )
        paper_html = Path(man_paper["output_html"]).read_text(encoding="utf-8")
        assert "theme-paper" in paper_html
        assert "cad-title-block" in paper_html
        assert "window.rough" in paper_html or "var rough=" in paper_html
        assert man_paper["capture_steps"] == 4
        assert man_paper["pdf_generated"] and Path(man_paper["output_pdf"]).read_bytes().startswith(b"%PDF-")

        man_bp = json.loads(
            run_cli(
                "manual",
                "--sync",
                "--path",
                str(sb_ws),
                "--theme",
                "blueprint",
                "--pdf",
                "--skip-capture",
                "--json",
            ).stdout
        )
        assert "theme-blueprint" in Path(man_bp["output_html"]).read_text(encoding="utf-8")
        assert man_bp["pdf_generated"] and Path(man_bp["output_pdf"]).read_bytes().startswith(b"%PDF-")
        print("  [15/18] PASS — manual --sync compiled Rough.js blueprint/paper HTML & vector PDF")

        # 16. Cross-Agent sync-rules (WinError 1314 symlink fallback + --check) & Storyboard Watcher
        sr_ws = Path(tmp) / "sync_repo"
        sr_ws.mkdir(parents=True)
        sr_res = json.loads(run_cli("sync-rules", "--path", str(sr_ws), "--json").stdout)
        assert len(sr_res["results"]) == 3
        for tgt in ("AGENTS.md", ".windsurfrules", "CODEX.md"):
            assert (sr_ws / tgt).exists()
        assert run_cli("sync-rules", "--path", str(sr_ws), "--check", "--strict").returncode == 0

        # Tamper .windsurfrules -> --check --strict must detect staleness (if copy mode)
        wind_file = sr_ws / ".windsurfrules"
        if not wind_file.is_symlink():
            wind_file.write_text("stale content\n", encoding="utf-8")
            stale_chk = run_cli("sync-rules", "--path", str(sr_ws), "--check", "--strict", expect_ok=False)
            assert stale_chk.returncode == 1

        # Verify Stop hook detects new route file without storyboard refresh
        subprocess.run(["git", "init", "-b", "main"], cwd=str(sb_ws), capture_output=True, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=str(sb_ws), capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(sb_ws), capture_output=True, check=True)
        (sb_ws / "README.md").write_text("# StoryboardDemo\n\n**Version:** `v0.1.0`\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=str(sb_ws), capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=str(sb_ws), capture_output=True, check=True)

        (sb_ws / "src" / "app" / "api" / "ping").mkdir(parents=True)
        (sb_ws / "src" / "app" / "api" / "ping" / "route.ts").write_text("export async function GET() {}\n", encoding="utf-8")
        sb_stop_payload = json.dumps({
            "hookEventName": "Stop",
            "cwd": str(sb_ws),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
        })
        sb_stop = subprocess.run([PYTHON, str(hook_script)], input=sb_stop_payload, capture_output=True, text=True, check=True)
        sb_stop_out = json.loads(sb_stop.stdout)
        assert sb_stop_out.get("decision") == "continue" and "manual-storyboard.json" in sb_stop_out.get("reason", "")
        print("  [16/18] PASS — cross-agent sync-rules & storyboard route watcher verified")

        # 17. Abstract vs. Full Book (README fenced block, hero/highlight modes & 3 edge guards)
        abs_ws = Path(tmp) / "abstract_repo"
        (abs_ws / "src").mkdir(parents=True)
        (abs_ws / "src" / "main.py").write_text("def run():\n    return True\n", encoding="utf-8")
        (abs_ws / ".se-context").mkdir(parents=True)
        (abs_ws / ".se-context" / "SPEC.md").write_text(
            "# AbstractRepo — SPEC\n\n"
            "> **Project Tier:** Tier 2 (Full-Stack App)\n"
            "> **Status:** Active\n\n"
            "Metadata Header: ignored.\n"
            "Real system summary sentence one. Real system summary sentence two. Extra third sentence.\n",
            encoding="utf-8",
        )
        raw_step_dir = abs_ws / "docs" / "manual-assets" / "raw"
        raw_step_dir.mkdir(parents=True)
        stub_steps = []
        for idx_s, (flw, cap) in enumerate(
            [
                ("Boot Flow", "Launch primary screen"),
                ("Flow | Pipe", "Run | piped inspection"),
                ("Admin Flow", "Open admin telemetry panel"),
                ("Mobile Flow", "Inspect compact mobile card"),
            ],
            start=1,
        ):
            rel_sk = f"docs/manual-assets/step-{idx_s:02d}.png"
            im.save(abs_ws / rel_sk)
            stub_steps.append(
                {
                    "step": idx_s,
                    "flow": flw,
                    "action": "goto",
                    "caption": cap,
                    "viewport": "1440x900",
                    "raw_image": f"docs/manual-assets/raw/step-{idx_s:02d}.png",
                    "sketch_image": rel_sk,
                    "callouts": [],
                }
            )
        (abs_ws / "docs" / "manual-assets" / "capture-manifest.json").write_text(
            json.dumps({"project": "abstract_repo", "steps": stub_steps}, indent=2),
            encoding="utf-8",
        )
        sb_file = abs_ws / ".se-context" / "manual-storyboard.json"
        sb_file.write_text(
            json.dumps(
                {
                    "project": "abstract_repo",
                    "flows": [
                        {
                            "name": s["flow"],
                            "steps": [{"action": "goto", "target": "/", "caption": s["caption"]}],
                        }
                        for s in stub_steps
                    ],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        custom_readme = (
            "# AbstractRepo\n\n"
            "**Version:** `v0.1.0`\n\n"
            "[![Status](https://img.shields.io/badge/status-ok-green)]()\n\n"
            "## Custom Overview\n"
            "Keep this user text intact.\n\n"
            "## Custom Footer\n"
            "Bottom section must survive.\n"
        )
        (abs_ws / "README.md").write_text(custom_readme, encoding="utf-8")

        # 17a: Default fallback (0 highlights -> no Key Workflows table, Step 1 Hero, SPEC metadata skipped)
        r0 = json.loads(run_cli("manual", "--sync", "--path", str(abs_ws), "--skip-capture", "--json").stdout)
        rd0 = (abs_ws / "README.md").read_text(encoding="utf-8")
        assert r0["readme_updated"] and r0["abstract_hero_step"] == 1 and r0["abstract_highlight_count"] == 0
        assert "./docs/manual-assets/step-01.png" in rd0
        assert "./docs/USER_MANUAL.md" in rd0 and "USER_MANUAL.pdf" not in rd0
        assert "### Key Workflow" not in rd0
        assert "Project Tier:" not in rd0 and "Real system summary sentence one." in rd0
        assert "## Custom Overview" in rd0 and "Bottom section must survive." in rd0

        # 17b: 1 secondary highlight + storyboard abstract override + PDF link (no empty 2-column table)
        sb_data = json.loads(sb_file.read_text(encoding="utf-8"))
        sb_data["abstract"] = "Custom abstract override from storyboard JSON."
        sb_data["flows"][1]["steps"][0]["featured_in_readme"] = True
        sb_file.write_text(json.dumps(sb_data, indent=2), encoding="utf-8")
        r1 = json.loads(run_cli("manual", "--sync", "--path", str(abs_ws), "--pdf", "--skip-capture", "--json").stdout)
        rd1 = (abs_ws / "README.md").read_text(encoding="utf-8")
        assert r1["abstract_hero_step"] == 2 or r1["abstract_hero_step"] == 1
        # Promote Step 3 as explicit "hero" and Steps 2 & 4 as highlights -> triggers 2-column table
        sb_data["flows"][2]["steps"][0]["featured_in_readme"] = "hero"
        sb_data["flows"][3]["steps"][0]["featured_in_readme"] = "highlight"
        sb_file.write_text(json.dumps(sb_data, indent=2), encoding="utf-8")
        r2 = json.loads(run_cli("manual", "--sync", "--path", str(abs_ws), "--pdf", "--skip-capture", "--json").stdout)
        rd2 = (abs_ws / "README.md").read_text(encoding="utf-8")
        assert r2["abstract_hero_step"] == 3 and r2["abstract_highlight_count"] == 2
        assert "./docs/manual-assets/step-03.png" in rd2
        assert "Custom abstract override from storyboard JSON." in rd2
        assert "[Download Blueprint PDF](./docs/USER_MANUAL.pdf)" in rd2
        assert "![abstract_repo System Connector Map](./docs/diagrams/architecture.svg)" in rd2
        assert "Flow \\| Pipe" in rd2 and "Run \\| piped inspection" in rd2

        # Verify 1-highlight single block layout cleanly (untag Step 4 & remove Hero on Step 3, keep Step 1 as auto-hero, Step 2 as single highlight)
        del sb_data["flows"][2]["steps"][0]["featured_in_readme"]
        del sb_data["flows"][3]["steps"][0]["featured_in_readme"]
        sb_data["flows"][0]["steps"][0]["featured_in_readme"] = "hero"
        sb_file.write_text(json.dumps(sb_data, indent=2), encoding="utf-8")
        r_single = json.loads(run_cli("manual", "--sync", "--path", str(abs_ws), "--skip-capture", "--json").stdout)
        rd_single = (abs_ws / "README.md").read_text(encoding="utf-8")
        assert r_single["abstract_hero_step"] == 1 and r_single["abstract_highlight_count"] == 1
        assert "### Key Workflow\n" in rd_single and "| ①" not in rd_single

        # Restore 2-column state for remaining checks
        sb_data["flows"][2]["steps"][0]["featured_in_readme"] = "highlight"
        sb_file.write_text(json.dumps(sb_data, indent=2), encoding="utf-8")
        run_cli("manual", "--sync", "--path", str(abs_ws), "--skip-capture")

        # 17c: --no-readme leaves README.md untouched, and release preserves abstract fence
        before_no_readme = (abs_ws / "README.md").read_text(encoding="utf-8")
        r_nr = json.loads(run_cli("manual", "--sync", "--path", str(abs_ws), "--skip-capture", "--no-readme", "--json").stdout)
        assert not r_nr["readme_updated"]
        assert (abs_ws / "README.md").read_text(encoding="utf-8") == before_no_readme

        run_cli("release", "--path", str(abs_ws), "--bump", "patch", "--summary", "Test abstract preservation")
        rd_rel = (abs_ws / "README.md").read_text(encoding="utf-8")
        assert "**Version:** `v0.1.1`" in rd_rel
        assert "<!-- ROBERTA:ABSTRACT:START -->" in rd_rel and "<!-- ROBERTA:ABSTRACT:END -->" in rd_rel
        assert "Bottom section must survive." in rd_rel

        # 17d: Unpaired & Reversed ROBERTA:ABSTRACT markers must abort safely without slicing README.md
        broken_unpaired = rd_rel.replace("<!-- ROBERTA:ABSTRACT:END -->", "SENTINEL_MUST_SURVIVE")
        (abs_ws / "README.md").write_text(broken_unpaired, encoding="utf-8")
        r_unp = json.loads(run_cli("manual", "--sync", "--path", str(abs_ws), "--skip-capture", "--json").stdout)
        assert not r_unp["readme_updated"] and "Unpaired" in r_unp["readme_warning"]
        assert "SENTINEL_MUST_SURVIVE" in (abs_ws / "README.md").read_text(encoding="utf-8")

        broken_rev = "<!-- ROBERTA:ABSTRACT:END -->\nBody\n<!-- ROBERTA:ABSTRACT:START -->\n"
        (abs_ws / "README.md").write_text(broken_rev, encoding="utf-8")
        r_rev = json.loads(run_cli("manual", "--sync", "--path", str(abs_ws), "--skip-capture", "--json").stdout)
        assert not r_rev["readme_updated"] and "Reversed" in r_rev["readme_warning"]
        assert (abs_ws / "README.md").read_text(encoding="utf-8") == broken_rev

        # 17e: check_readme_sync flags abstract_needs_sync when storyboard+manual exist without Abstract fence
        (abs_ws / "README.md").write_text("# AbstractRepo\n\n**Version:** `v0.1.1`\n", encoding="utf-8")
        subprocess.run(["git", "init", "-b", "main"], cwd=str(abs_ws), capture_output=True, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=str(abs_ws), capture_output=True, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=str(abs_ws), capture_output=True, check=True)
        subprocess.run(["git", "add", "."], cwd=str(abs_ws), capture_output=True, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=str(abs_ws), capture_output=True, check=True)
        rel_chk_abs = json.loads(run_cli("release", "--path", str(abs_ws), "--check", "--json").stdout)
        assert rel_chk_abs["abstract_needs_sync"] and not rel_chk_abs["readme_has_abstract"]
        abs_stop = subprocess.run([PYTHON, str(hook_script)], input=json.dumps({
            "hookEventName": "Stop",
            "cwd": str(abs_ws),
            "terminationReason": "NO_TOOL_CALL",
            "continuationActive": False,
        }), capture_output=True, text=True, check=True)
        assert json.loads(abs_stop.stdout).get("decision") == "continue"
        assert "ROBERTA:ABSTRACT" in json.loads(abs_stop.stdout).get("reason", "")

        print("  [17/18] PASS — README Abstract vs. Full Book split & 3 safety guards verified")

        # 18. Readable Blueprint Duotone Text Contrast, Seeded Doodle Loops & Mixed Polarity
        t18_dir = Path(tmp) / "readability_check"
        t18_dir.mkdir(parents=True)
        try:
            text_font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", size=14)
        except OSError:
            text_font = ImageFont.load_default()

        dark_ui = Image.new("RGB", (1440, 900), (8, 8, 8))
        dd = ImageDraw.Draw(dark_ui)
        dd.rectangle([760, 180, 1180, 520], fill=(241, 245, 249))  # Bright open modal (35% area -> median stays dark)
        dd.text((220, 260), "SYSTEM TELEMETRY STATUS: ONLINE", fill=(148, 163, 184), font=text_font)
        dd.text((220, 286), "DEPLOY PIPELINE READY", fill=(248, 250, 252), font=text_font)
        dd.rectangle([500, 380, 680, 424], fill=(29, 78, 216))
        dd.text((540, 395), "LAUNCH", fill=(255, 255, 255), font=text_font)
        dark_in = t18_dir / "dark_ui.png"
        dark_ui.save(dark_in)

        light_ui = Image.new("RGB", (1440, 900), (248, 250, 252))
        ld = ImageDraw.Draw(light_ui)
        ld.text((220, 260), "SECONDARY MUTED LABEL", fill=(100, 116, 139), font=text_font)
        ld.text((220, 286), "PRIMARY DARK TEXT", fill=(15, 23, 42), font=text_font)
        ld.rectangle([500, 380, 680, 424], fill=(37, 99, 235))
        light_in = t18_dir / "light_ui.png"
        light_ui.save(light_in)

        c18_file = t18_dir / "callouts.json"
        c18_file.write_text(
            json.dumps(
                [
                    {"label": "LAUNCH CTA", "x": 500, "y": 380, "w": 180, "h": 44, "units": "css"},
                    {"label": "TOP NAVBAR", "x": 80, "y": 20, "w": 1200, "h": 50, "units": "css"},
                ]
            ),
            encoding="utf-8",
        )
        out_d1 = t18_dir / "dark_sketch_1.png"
        out_d2 = t18_dir / "dark_sketch_2.png"
        out_l1 = t18_dir / "light_sketch.png"
        run_cli("sketch", "--input", str(dark_in), "--output", str(out_d1), "--title", "D18", "--callouts", str(c18_file))
        run_cli("sketch", "--input", str(dark_in), "--output", str(out_d2), "--title", "D18", "--callouts", str(c18_file))
        run_cli("sketch", "--input", str(light_in), "--output", str(out_l1), "--title", "L18", "--callouts", str(c18_file))

        # Deterministic pixel parity check (no random wobble drift across unchanged captures)
        assert out_d1.read_bytes() == out_d2.read_bytes(), "Sketch output should be deterministic across identical inputs"

        scale_18 = min(int(1920 * 0.72) / 1440, int(1080 * 0.68) / 900)
        fx_18 = (1920 - int(1440 * scale_18)) // 2
        fy_18 = 165
        for rendered_path, mode_lbl in ((out_d1, "dark"), (out_l1, "light")):
            arr_rgb = np.array(Image.open(rendered_path).convert("RGB"))
            assert arr_rgb.shape[:2] == (1080, 1920)
            tx1, ty1 = fx_18 + int(205 * scale_18), fy_18 + int(250 * scale_18)
            tx2, ty2 = fx_18 + int(560 * scale_18), fy_18 + int(315 * scale_18)
            text_patch = arr_rgb[ty1:ty2, tx1:tx2]
            lum_patch = 0.299 * text_patch[:, :, 0] + 0.587 * text_patch[:, :, 1] + 0.114 * text_patch[:, :, 2]
            local_contrast = float(np.percentile(lum_patch, 98) - np.percentile(lum_patch, 5))
            assert local_contrast >= 100.0, f"Low local text contrast on {mode_lbl} UI render: {local_contrast:.1f}"

        # Assert dark backdrop on mixed-polarity modal did NOT invert & cyan doodle ring wraps outside button box
        arr_dark = np.array(Image.open(out_d1).convert("RGB"))
        bg_sample_lum = float(np.mean(arr_dark[fy_18 + 30 : fy_18 + 80, fx_18 + 30 : fx_18 + 80]))
        assert bg_sample_lum < 75.0, f"Mixed-polarity modal flipped dark backdrop light: lum={bg_sample_lum:.1f}"
        btn_x1 = fx_18 + int(500 * scale_18)
        btn_y1 = fy_18 + int(380 * scale_18)
        btn_y2 = fy_18 + int(424 * scale_18)
        ring_strip = arr_dark[max(0, btn_y1 - 14) : btn_y2 + 14, max(0, btn_x1 - 18) : btn_x1]
        cyan_ring_pixels = int(np.sum((ring_strip[:, :, 0] < 60) & (ring_strip[:, :, 1] > 180) & (ring_strip[:, :, 2] > 200)))
        assert cyan_ring_pixels > 0, "Expected padded cyan doodle loop ink outside button bounding box"

        print("  [18/18] PASS — readable Blueprint Duotone contrast, seeded doodles & mixed polarity verified")

    print("\nALL 18 ROBERTA VERIFICATION CHECKS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
