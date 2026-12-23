"""Roberta SE Toolkit — Unified Command Line Interface."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile

# Ensure toolkit root is importable regardless of current working directory
TOOLKIT_ROOT = Path(__file__).resolve().parent.parent
if str(TOOLKIT_ROOT) not in sys.path:
    sys.path.insert(0, str(TOOLKIT_ROOT))

from engine.ast_graph import build_ast_graph
from engine.capture_engine import capture_routes, run_storyboard
from engine.context_manager import (
    append_progress,
    create_part_plan,
    init_context,
    log_decision,
)
from engine.drift_auditor import audit_project, format_audit_report
from engine.grid_generator import generate_blueprint_grid
from engine.manual_builder import export_manual, sync_manual
from engine.pattern_learner import compile_dna_markdown, scan_repository
from engine.production_auditor import format_production_report, run_production_audit
from engine.rule_sync import DEFAULT_TARGETS, sync_rules
from engine.sketch_renderer import load_callouts_file, render_ui_sketch
from engine.version_manager import (
    bump_and_sync_readme,
    check_readme_sync,
    install_git_pre_push_hook,
)


def cmd_init(args: argparse.Namespace) -> int:
    written = init_context(Path(args.path), project_name=args.name, force=args.force)
    if written:
        print("Initialized .se-context files:")
        for p in written:
            print(f"  + {p}")
    else:
        print("All .se-context files already exist (use --force to overwrite).")
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    plan_path = create_part_plan(
        project_root=Path(args.path),
        part_id=args.part,
        title=args.title,
        scope=args.scope or "",
        project_name=args.name,
        force=args.force,
    )
    print(f"Created modular implementation plan: {plan_path}")
    return 0


def cmd_track(args: argparse.Namespace) -> int:
    progress_path = append_progress(
        project_root=Path(args.path),
        section=args.section,
        entry=args.entry,
    )
    print(f"Updated progress log: {progress_path}")
    return 0


def cmd_decide(args: argparse.Namespace) -> int:
    decisions_path = log_decision(
        project_root=Path(args.path),
        title=args.title,
        decision=args.decision,
        rationale=args.rationale,
        alternatives=args.alternatives or "None documented.",
    )
    print(f"Logged ADR in: {decisions_path}")
    return 0


def cmd_learn(args: argparse.Namespace) -> int:
    profiles = [scan_repository(Path(repo)) for repo in args.repos]
    out_dir = Path(args.out) if args.out else (TOOLKIT_ROOT / "dna")
    outputs = compile_dna_markdown(profiles, out_dir)
    print(f"Learned engineering DNA from {len(profiles)} repo(s):")
    for p in outputs:
        print(f"  + {p}")
    return 0


def cmd_grid(args: argparse.Namespace) -> int:
    out_path = Path(args.out) if args.out else (TOOLKIT_ROOT / "assets" / "blueprint-grid.png")
    generated = generate_blueprint_grid(out_path, width=args.width, height=args.height)
    print(f"Generated blueprint grid: {generated}")
    return 0


def cmd_sketch(args: argparse.Namespace) -> int:
    callouts = load_callouts_file(Path(args.callouts)) if args.callouts else None
    out_path = render_ui_sketch(
        input_image=Path(args.input),
        output_path=Path(args.output),
        title=args.title,
        subtitle=args.subtitle,
        callouts=callouts,
        grid_path=Path(args.grid) if args.grid else None,
    )
    print(f"Rendered Blueprint UI Sketch: {out_path}")
    return 0


def cmd_diagram(args: argparse.Namespace) -> int:
    script = TOOLKIT_ROOT / "engine" / "diagram_generator.js"
    project_root = Path(args.path).resolve()
    out_dir = Path(args.out).resolve()
    mode = getattr(args, "mode", "auto")
    max_nodes = getattr(args, "max_nodes", 18)

    def _invoke_node(spec_path: str | None) -> int:
        cmd = [
            "node",
            str(script),
            "--project",
            str(project_root),
            "--out-dir",
            str(out_dir),
            "--name",
            args.name,
        ]
        if args.title:
            cmd.extend(["--title", args.title])
        if spec_path:
            cmd.extend(["--spec", spec_path])

        proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if proc.stdout:
            print(proc.stdout.strip())
        if proc.returncode != 0:
            if proc.stderr:
                print(proc.stderr.strip(), file=sys.stderr)
            return proc.returncode
        return 0

    if args.spec:
        return _invoke_node(str(Path(args.spec).resolve()))

    if mode in ("auto", "ast"):
        graph = build_ast_graph(project_root, max_nodes=max_nodes)
        if not graph.get("fallback"):
            with tempfile.TemporaryDirectory(prefix="roberta_ast_") as tmp_dir:
                spec_file = Path(tmp_dir) / "ast_spec.json"
                spec_file.write_text(json.dumps(graph, indent=2), encoding="utf-8")
                return _invoke_node(str(spec_file))
        if mode == "ast":
            print("No AST code files discovered; falling back to folder discovery.")

    return _invoke_node(None)


def cmd_audit(args: argparse.Namespace) -> int:
    if args.prod:
        result = run_production_audit(
            Path(args.path),
            tier_override=args.tier,
            include_deps=args.deps,
        )
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print(format_production_report(result))
        return 1 if result["status"] == "FAIL" else 0

    result = audit_project(Path(args.path))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(format_audit_report(result))
    return 1 if result["status"] == "FAIL" else 0


def cmd_tour(args: argparse.Namespace) -> int:
    project_root = Path(args.path).resolve()
    se_dir = project_root / ".se-context"
    print(f"=== Roberta Tech-Lead Onboarding Tour: {project_root.name} ===")

    if not se_dir.exists():
        print("No .se-context/ found yet. Run `roberta_cli.py init` first.")
        return 1

    # Summarize SPEC, PROGRESS pending items, and existing plans
    spec_file = se_dir / "SPEC.md"
    if spec_file.exists():
        spec_lines = [
            ln.strip()
            for ln in spec_file.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.startswith("#") and not ln.startswith(">")
        ]
        if spec_lines:
            print(f"\nVision: {spec_lines[0]}")

    arch_file = se_dir / "ARCHITECTURE.md"
    if arch_file.exists():
        modules = re.findall(r"^\|\s*\*\*([^*]+)\*\*\s*\|([^|]+)\|", arch_file.read_text(encoding="utf-8"), re.MULTILINE)
        if modules:
            print("\nTop Critical Modules:")
            for mod_name, resp in modules[:3]:
                print(f"  - {mod_name.strip()}: {resp.strip()}")

    progress_file = se_dir / "PROGRESS.md"
    if progress_file.exists():
        pending = re.findall(r"^- \[ \] .+$", progress_file.read_text(encoding="utf-8"), re.MULTILINE)
        print(f"\nNext Active / Pending Tasks ({len(pending)} found):")
        for item in pending[:5]:
            print(f"  {item}")

    plans_dir = se_dir / "plans"
    if plans_dir.exists():
        plan_files = sorted(p.name for p in plans_dir.glob("PART-*.md"))
        if plan_files:
            print(f"\nTracked Part Plans: {', '.join(plan_files)}")

    if args.with_diagram:
        out_dir = project_root / "docs" / "diagrams"
        diag_args = argparse.Namespace(
            path=str(project_root),
            out=str(out_dir),
            name="architecture",
            title="",
            spec="",
        )
        print("")
        return cmd_diagram(diag_args)

    return 0


def cmd_release(args: argparse.Namespace) -> int:
    project_root = Path(args.path).resolve()
    if args.check:
        status = check_readme_sync(project_root, include_unpushed=True)
        if args.json:
            print(json.dumps(status, indent=2))
        else:
            state = "NEEDS UPDATE" if status["needs_update"] else "OK"
            print(f"=== Roberta README & SemVer Check: {project_root.name} ===")
            print(f"Status: {state} | Current Version: v{status['current_version']} | Suggested Bump: {status['suggested_bump']}")
            print(f"Details: {status['reason']}")
        return 1 if (args.strict and status["needs_update"]) else 0

    if not args.bump or not args.summary:
        print("Error: --bump (patch|minor|major) and --summary are required unless --check is set.", file=sys.stderr)
        return 2

    res = bump_and_sync_readme(
        project_root=project_root,
        bump=args.bump,
        summary=args.summary,
        sync_manifests=not args.no_manifests,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"Bumped version: v{res['old_version']} -> v{res['new_version']}")
        print(f"Updated README: {res['readme']}")
        if res["synced_manifests"]:
            print(f"Synced manifests: {', '.join(res['synced_manifests'])}")
    return 0


def cmd_install_hooks(args: argparse.Namespace) -> int:
    hook_path = install_git_pre_push_hook(
        project_root=Path(args.path),
        python_exe=sys.executable,
        cli_path=Path(__file__),
    )
    print(f"Installed Roberta Git pre-push hook: {hook_path}")
    return 0


def cmd_export_manual(args: argparse.Namespace) -> int:
    res = export_manual(
        project_root=Path(args.path),
        input_md=Path(args.input) if args.input else None,
        output_html=Path(args.out) if args.out else None,
        export_pdf=args.pdf,
        theme=args.theme,
    )
    if args.json:
        print(json.dumps(res, indent=2))
        return 0
    print(f"Exported Blueprint HTML Manual ({res['theme']}): {res['output_html']}")
    if res["pdf_requested"]:
        if res["pdf_generated"]:
            print(f"Exported Blueprint PDF Manual:  {res['output_pdf']}")
        else:
            print("Warning: --pdf requested but Chrome/Edge headless binary was not found or failed.")
    return 0


def cmd_manual(args: argparse.Namespace) -> int:
    res = sync_manual(
        project_root=Path(args.path),
        theme=args.theme,
        export_pdf=args.pdf,
        run_capture=not args.skip_capture,
        base_url=args.base_url or None,
        sync_readme=not args.no_readme,
    )
    if args.json:
        print(json.dumps(res, indent=2))
        return 0
    print(f"Synced User Manual ({res['theme']}): {res['manual_md']}")
    print(f"  + HTML: {res['output_html']}")
    if res["output_pdf"]:
        print(f"  + PDF:  {res['output_pdf']}")
    if res["capture_skipped_reason"]:
        print(f"  ! Capture skipped: {res['capture_skipped_reason']}")
    else:
        print(f"  + Storyboard steps embedded: {res['capture_steps']}")
    if res.get("readme_warning"):
        print(f"  ! README Warning: {res['readme_warning']}")
    elif res.get("readme_updated"):
        hero_lbl = f"step-{res['abstract_hero_step']:02d}" if res.get("abstract_hero_step") else "none"
        print(f"  + README Abstract: {res['readme_path']} (hero={hero_lbl}, highlights={res['abstract_highlight_count']})")
    return 0


def cmd_sync_rules(args: argparse.Namespace) -> int:
    targets = args.targets if args.targets else list(DEFAULT_TARGETS)
    res = sync_rules(
        project_root=Path(args.path),
        targets=targets,
        check_only=args.check,
    )
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        action = "Check" if args.check else "Synced"
        print(f"=== Roberta Cross-Agent Rule {action}: {res['project']} (sha256:{res['sha256']}) ===")
        for item in res["results"]:
            print(f"  [{item['status']}] {item['target']} ({item['mode']})")
    return 1 if (args.check and args.strict and not res["in_sync"]) else 0


def cmd_capture(args: argparse.Namespace) -> int:
    project_root = Path(args.path).resolve()
    if args.storyboard or not args.urls:
        out_dir = Path(args.out_dir) if args.out_dir != "docs/sketches" else (project_root / "docs" / "manual-assets")
        res = run_storyboard(
            project_root=project_root,
            storyboard_path=Path(args.storyboard) if args.storyboard else None,
            out_dir=out_dir,
            base_url=args.base_url or None,
        )
        if args.json:
            print(json.dumps(res, indent=2))
            return 0
        print(f"Executed storyboard ({res['total_steps']} step(s)): {res['manifest_path']}")
        for s in res["steps"]:
            print(f"  [{s['step']:02d}] {s['caption']} -> {s['sketch_image']}")
        return 0

    results = capture_routes(
        urls=args.urls,
        out_dir=Path(args.out_dir),
        viewport=args.viewport,
        to_sketch=args.sketch,
        title=args.title,
        project_root=project_root,
    )
    if args.json:
        print(json.dumps(results, indent=2))
        return 0
    for item in results:
        print(f"Captured route ({item['viewport']}): {item['url']} -> {item['screenshot']}")
        if item["sketch"]:
            print(f"  + Blueprint Sketch: {item['sketch']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="roberta",
        description="Roberta — Global Software Engineering Companion & Blueprint Sketch Toolkit",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # init
    p_init = sub.add_parser("init", help="Initialize .se-context/ living docs in a project")
    p_init.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_init.add_argument("--name", default=None, help="Project display name")
    p_init.add_argument("--force", action="store_true", help="Overwrite existing .se-context files")
    p_init.set_defaults(func=cmd_init)

    # plan
    p_plan = sub.add_parser("plan", help="Create a Part A..N modular implementation plan")
    p_plan.add_argument("--part", required=True, help="Part identifier (e.g., A, B, C)")
    p_plan.add_argument("--title", required=True, help="Short module title")
    p_plan.add_argument("--scope", default="", help="Optional bullet scope summary")
    p_plan.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_plan.add_argument("--name", default=None, help="Project display name")
    p_plan.add_argument("--force", action="store_true", help="Overwrite existing plan file")
    p_plan.set_defaults(func=cmd_plan)

    # track
    p_track = sub.add_parser("track", help="Append an entry to .se-context/PROGRESS.md")
    p_track.add_argument("--section", default="Completed", help="Section name")
    p_track.add_argument("--entry", required=True, help="Progress entry text")
    p_track.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_track.set_defaults(func=cmd_track)

    # decide
    p_decide = sub.add_parser("decide", help="Log an Architecture Decision Record (ADR)")
    p_decide.add_argument("--title", required=True, help="ADR title")
    p_decide.add_argument("--decision", required=True, help="What was decided")
    p_decide.add_argument("--rationale", required=True, help="Why this choice was made")
    p_decide.add_argument("--alternatives", default="", help="Alternatives considered")
    p_decide.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_decide.set_defaults(func=cmd_decide)

    # learn
    p_learn = sub.add_parser("learn", help="Scan reference repos and compile coding/UI DNA")
    p_learn.add_argument("--repos", nargs="+", required=True, help="One or more repository paths to scan")
    p_learn.add_argument("--out", default=None, help="Output directory for DNA files (default: <roberta>/dna)")
    p_learn.set_defaults(func=cmd_learn)

    # grid
    p_grid = sub.add_parser("grid", help="Generate the #0B192C blueprint engineering grid canvas")
    p_grid.add_argument("--out", default=None, help="Output PNG path")
    p_grid.add_argument("--width", type=int, default=1920, help="Canvas width in px")
    p_grid.add_argument("--height", type=int, default=1080, help="Canvas height in px")
    p_grid.set_defaults(func=cmd_grid)

    # sketch
    p_sketch = sub.add_parser("sketch", help="Convert UI screenshot into a Blueprint Ink Sketch")
    p_sketch.add_argument("--input", required=True, help="Input screenshot PNG/JPG path")
    p_sketch.add_argument("--output", required=True, help="Output Blueprint Sketch PNG path")
    p_sketch.add_argument("--title", default="UI BLUEPRINT WIREFRAME", help="Header title")
    p_sketch.add_argument("--subtitle", default="ROBERTA SCRIBBLE-SKETCH RENDER", help="Header subtitle")
    p_sketch.add_argument("--callouts", default=None, help="Optional JSON file with [{label, x, y, w, h}] callouts")
    p_sketch.add_argument("--grid", default=None, help="Optional custom blueprint grid PNG path")
    p_sketch.set_defaults(func=cmd_sketch)

    # diagram
    p_diagram = sub.add_parser("diagram", help="Generate Rough.js / Excalidraw system connector map")
    p_diagram.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_diagram.add_argument("--out", default="docs/diagrams", help="Output directory for .excalidraw + .svg")
    p_diagram.add_argument("--name", default="architecture", help="Base filename without extension")
    p_diagram.add_argument("--title", default="", help="Optional custom diagram title")
    p_diagram.add_argument("--spec", default="", help="Optional custom JSON graph spec file")
    p_diagram.add_argument(
        "--mode",
        choices=["auto", "ast", "folders"],
        default="auto",
        help="Graph extraction mode: ast (code imports/routes), folders, or auto (default: auto)",
    )
    p_diagram.add_argument("--max-nodes", type=int, default=18, help="Max nodes in AST diagram (default: 18)")
    p_diagram.set_defaults(func=cmd_diagram)

    # audit
    p_audit = sub.add_parser("audit", help="Audit codebase & dependencies against ARCHITECTURE.md (or --prod 5-pillar check)")
    p_audit.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_audit.add_argument("--prod", action="store_true", help="Run 5-pillar tier-filtered Production Readiness Audit")
    p_audit.add_argument("--tier", type=int, choices=[1, 2, 3], default=None, help="Override Project Tier (1, 2, or 3)")
    p_audit.add_argument("--deps", action="store_true", help="Include live dependency vulnerability scan (npm audit)")
    p_audit.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_audit.set_defaults(func=cmd_audit)

    # tour
    p_tour = sub.add_parser("tour", help="Generate tech-lead onboarding summary for a project")
    p_tour.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_tour.add_argument("--with-diagram", action="store_true", help="Also regenerate docs/diagrams/architecture.svg")
    p_tour.set_defaults(func=cmd_tour)

    # release
    p_rel = sub.add_parser("release", help="Check or bump SemVer (MAJOR.MINOR.PATCH) and sync README.md")
    p_rel.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_rel.add_argument("--check", action="store_true", help="Check whether README.md & SemVer need an update")
    p_rel.add_argument("--strict", action="store_true", help="With --check, exit 1 if an update is needed")
    p_rel.add_argument("--bump", choices=["patch", "minor", "major"], default=None, help="SemVer bump level")
    p_rel.add_argument("--summary", default="", help="Changelog summary for this release")
    p_rel.add_argument("--no-manifests", action="store_true", help="Do not update version in package.json/pyproject.toml/plugin.json")
    p_rel.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_rel.set_defaults(func=cmd_release)

    # install-hooks
    p_hooks = sub.add_parser("install-hooks", help="Install Roberta's local Git pre-push README/SemVer hook")
    p_hooks.add_argument("--path", default=".", help="Target Git repository directory (default: .)")
    p_hooks.set_defaults(func=cmd_install_hooks)

    # export-manual
    p_exp = sub.add_parser("export-manual", help="Export docs/USER_MANUAL.md to standalone Blueprint HTML/PDF")
    p_exp.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_exp.add_argument("--input", default=None, help="Input Markdown path (default: docs/USER_MANUAL.md)")
    p_exp.add_argument("--out", default=None, help="Output HTML path (default: docs/USER_MANUAL.html)")
    p_exp.add_argument("--theme", choices=["blueprint", "paper"], default="blueprint", help="Visual manual theme")
    p_exp.add_argument("--pdf", action="store_true", help="Also compile PDF via Playwright / local Chrome/Edge")
    p_exp.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_exp.set_defaults(func=cmd_export_manual)

    # manual (--sync)
    p_man = sub.add_parser("manual", help="Run full manual sync pipeline (AST diagram + storyboard capture + HTML/PDF)")
    p_man.add_argument("--sync", action="store_true", default=True, help="Sync manual assets and build docs")
    p_man.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_man.add_argument("--theme", choices=["blueprint", "paper"], default="blueprint", help="Visual manual theme")
    p_man.add_argument("--pdf", action="store_true", help="Also compile vector PDF")
    p_man.add_argument("--skip-capture", action="store_true", help="Skip live storyboard execution")
    p_man.add_argument("--no-readme", action="store_true", help="Do not inject/update ROBERTA:ABSTRACT block in README.md")
    p_man.add_argument("--base-url", default="", help="Override storyboard base_url")
    p_man.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_man.set_defaults(func=cmd_manual)

    # sync-rules
    p_sr = sub.add_parser("sync-rules", help="Mirror Roberta AGENTS.md into AGENTS.md, .windsurfrules & CODEX.md")
    p_sr.add_argument("--path", default=".", help="Target project directory (default: .)")
    p_sr.add_argument("--targets", nargs="*", default=None, help="Target rule filenames")
    p_sr.add_argument("--check", action="store_true", help="Check whether synced rule files are up to date")
    p_sr.add_argument("--strict", action="store_true", help="With --check, exit 1 if any target is stale or missing")
    p_sr.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_sr.set_defaults(func=cmd_sync_rules)

    # capture
    p_cap = sub.add_parser("capture", help="Capture live routes or run .se-context/manual-storyboard.json")
    p_cap.add_argument("--urls", nargs="*", default=[], help="One or more route URLs to capture (omit to run storyboard)")
    p_cap.add_argument("--storyboard", default=None, help="Path to manual-storyboard.json")
    p_cap.add_argument("--base-url", default="", help="Override storyboard base_url (e.g. http://127.0.0.1:3000)")
    p_cap.add_argument("--out-dir", default="docs/sketches", help="Output directory")
    p_cap.add_argument("--viewport", default="1440x900", help="Viewport ('desktop', 'mobile', or 'WxH')")
    p_cap.add_argument("--sketch", action="store_true", help="Also render Blueprint UI Sketch wireframes")
    p_cap.add_argument("--title", default="", help="Optional custom header title for sketches")
    p_cap.add_argument("--path", default=".", help="Project root (default: .)")
    p_cap.add_argument("--json", action="store_true", help="Output machine-readable JSON")
    p_cap.set_defaults(func=cmd_capture)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
