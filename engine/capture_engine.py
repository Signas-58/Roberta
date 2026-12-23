"""Multi-Adapter Capture & Storyboard Engine for Roberta SE Toolkit.

Consolidates static route captures (`capture_routes`) and interactive
`.se-context/manual-storyboard.json` flows (`run_storyboard`):
  - Web Adapter: Playwright driving local Chrome/Edge with `mock_routes`
    interception, `scroll_into_view_if_needed()`, `device_scale_factor`
    accurate CSS bounding boxes, and Windows `taskkill /F /T /PID` cleanup.
  - CLI Adapter: Safe `shell=False` command execution (`cli_run`) with secret
    redaction rendered into a `#0B192C` terminal frame for Blueprint sketching.
"""

from __future__ import annotations

from datetime import date
import ipaddress
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import tempfile
import time
from typing import Any
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

from engine.manual_builder import find_headless_browser
from engine.sketch_renderer import render_ui_sketch

LOCAL_LOOPBACK_HOSTS = {"localhost", "127.0.0.1", "::1", "[::1]"}
VIEWPORT_PRESETS = {
    "desktop": (1440, 900),
    "mobile": (390, 844),
}

BLOCKED_CLI_RE = re.compile(
    r"(?i)(?:\brm\s+-[a-z]*r[a-z]*f\b|\bgit\s+push\b[^\n]*(?:--force|-f)\b|\bgit\s+reset\s+--hard\b|\bDROP\s+TABLE\b|\bTRUNCATE\s+TABLE\b)"
)

REDACT_SECRET_RE = [
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{12,}\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"), "[REDACTED_API_KEY]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{20,}\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"(?i)(Bearer\s+)[A-Za-z0-9._-]{12,}"), r"\1[REDACTED_TOKEN]"),
    (
        re.compile(r"""(?i)\b((?:api_key|secret_key|password|token|brevo_api_key)\s*[:=]\s*["']?)[^\s"']+"""),
        r"\1[REDACTED]",
    ),
]


def parse_viewport(viewport: str) -> tuple[int, int]:
    """Parse 'WIDTHxHEIGHT' or preset ('desktop' / 'mobile') into (width, height)."""
    key = viewport.strip().lower()
    if key in VIEWPORT_PRESETS:
        return VIEWPORT_PRESETS[key]
    match = re.fullmatch(r"(\d{3,4})x(\d{3,4})", key)
    if not match:
        raise ValueError(
            f"Invalid viewport '{viewport}'. Use 'desktop', 'mobile', or 'WIDTHxHEIGHT' (e.g., 1440x900)."
        )
    w, h = int(match.group(1)), int(match.group(2))
    if not (240 <= w <= 3840 and 240 <= h <= 2160):
        raise ValueError(f"Viewport dimensions out of supported range: {w}x{h}")
    return w, h


def validate_capture_url(raw_url: str, project_root: Path | None = None) -> str:
    """Validate URL to block SSRF against cloud metadata or arbitrary local files."""
    url = raw_url.strip()
    parsed = urlparse(url)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").lower()

    if scheme == "file":
        if project_root is None:
            raise ValueError(f"Blocked file:// URL without project root: {url}")
        target = Path(
            parsed.path.lstrip("/") if parsed.path.startswith("/") and ":" in parsed.path else parsed.path
        ).resolve()
        try:
            target.relative_to(Path(project_root).resolve())
        except ValueError as exc:
            raise ValueError(f"Blocked file:// URL outside project root: {url}") from exc
        return url

    if scheme == "http":
        if host not in LOCAL_LOOPBACK_HOSTS:
            raise ValueError(
                f"Plain http:// capture is restricted to localhost/127.0.0.1 for security; got '{host}'."
            )
        return url

    if scheme != "https" or not host:
        raise ValueError(f"Unsupported or missing URL scheme/host for capture: {url}")

    try:
        ip = ipaddress.ip_address(host.strip("[]"))
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved or ip.is_unspecified:
            raise ValueError(f"Blocked private/metadata IP URL: {url}")
    except ValueError as exc:
        if "Blocked private/metadata" in str(exc):
            raise

    return url


def _slug_for_url(url: str, index: int) -> str:
    parsed = urlparse(url)
    raw = (parsed.path or "home").strip("/")
    if not raw:
        raw = "home"
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", raw).strip("-").lower()
    return f"{index + 1:02d}-{slug or 'route'}"


def redact_secrets(text: str) -> str:
    cleaned = text
    for pattern, repl in REDACT_SECRET_RE:
        cleaned = pattern.sub(repl, cleaned)
    return cleaned


def _split_command(cmd_str: str) -> list[str]:
    """Split a command string safely preserving Windows backslashes while stripping outer quotes."""
    parts = shlex.split(cmd_str, posix=False)
    cleaned: list[str] = []
    for tok in parts:
        if len(tok) >= 2 and tok[0] == tok[-1] and tok[0] in ('"', "'"):
            cleaned.append(tok[1:-1])
        else:
            cleaned.append(tok)
    return cleaned


def _is_url_reachable(url: str) -> bool:
    try:
        req = Request(url, method="GET")
        with urlopen(req, timeout=1.5) as resp:
            return 200 <= resp.status < 500
    except Exception:
        return False


def _kill_process_tree(proc: subprocess.Popen[Any] | None) -> None:
    if not proc or proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
            capture_output=True,
            check=False,
        )
    else:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()


def _load_mono_font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        "C:/Windows/Fonts/consolab.ttf" if bold else "C:/Windows/Fonts/consola.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for p in candidates:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _render_terminal_card(command: str, output_text: str, exit_code: int, out_png: Path) -> Path:
    """Render styled CLI command & redacted output to a crisp PNG for Blueprint sketching."""
    w, h = 1280, 720
    img = Image.new("RGB", (w, h), (10, 20, 36))
    draw = ImageDraw.Draw(img)

    # Terminal window header bar
    draw.rectangle([0, 0, w, 46], fill=(18, 38, 66))
    draw.line([(0, 46), (w, 46)], fill=(64, 156, 200), width=2)
    for idx, col in enumerate([(239, 68, 68), (245, 158, 11), (16, 185, 129)]):
        cx = 26 + idx * 24
        draw.ellipse([cx - 6, 17, cx + 6, 29], fill=col)

    hdr_font = _load_mono_font(18, bold=True)
    body_font = _load_mono_font(18, bold=False)

    draw.text((104, 13), f"ROBERTA TERMINAL CAPTURE (exit {exit_code})", fill=(186, 230, 253), font=hdr_font)
    draw.text((34, 70), f"$ {redact_secrets(command)}", fill=(0, 243, 255), font=hdr_font)
    draw.line([(34, 102), (w - 34, 102)], fill=(30, 58, 95), width=1)

    safe_lines = redact_secrets(output_text).splitlines()[:22]
    y = 118
    for line in safe_lines:
        trimmed = line[:98] + ("..." if len(line) > 98 else "")
        draw.text((34, y), trimmed, fill=(241, 245, 249), font=body_font)
        y += 26

    out_png.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_png, format="PNG")
    return out_png


def capture_routes(
    urls: list[str],
    out_dir: Path,
    viewport: str = "1440x900",
    to_sketch: bool = False,
    title: str = "",
    project_root: Path | None = None,
) -> list[dict[str, Any]]:
    """Capture screenshots of one or more URLs via local Chrome/Edge and optional Blueprint sketches."""
    if not urls:
        raise ValueError("At least one URL is required.")

    browser = find_headless_browser()
    if not browser:
        raise RuntimeError(
            "Headless Chrome/Edge binary not found. Install Chrome/Edge or set ROBERTA_BROWSER_BIN."
        )

    w, h = parse_viewport(viewport)
    out_dir = Path(out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    results: list[dict[str, Any]] = []
    for idx, raw_url in enumerate(urls):
        safe_url = validate_capture_url(raw_url, project_root=project_root)
        slug = _slug_for_url(safe_url, idx)
        raw_png = out_dir / f"{slug}.png"

        with tempfile.TemporaryDirectory(prefix="roberta_cap_") as profile_dir:
            cmd = [
                browser,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                "--virtual-time-budget=2500",
                f"--window-size={w},{h}",
                f"--user-data-dir={profile_dir}",
                f"--screenshot={raw_png}",
                safe_url,
            ]
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
            if proc.returncode != 0 or not raw_png.exists() or raw_png.stat().st_size == 0:
                raise RuntimeError(
                    f"Failed to capture {safe_url} (exit {proc.returncode}): {proc.stderr.strip()}"
                )

        item: dict[str, Any] = {
            "url": safe_url,
            "viewport": f"{w}x{h}",
            "screenshot": str(raw_png),
            "sketch": None,
        }

        if to_sketch:
            sketch_png = out_dir / f"{slug}-sketch.png"
            route_label = urlparse(safe_url).path or "/"
            sketch_title = title.strip() or f"ROUTE WIREFRAME // {route_label}"
            render_ui_sketch(
                input_image=raw_png,
                output_path=sketch_png,
                title=sketch_title,
                subtitle=f"ROBERTA AUTO-CAPTURE ({w}x{h})",
            )
            item["sketch"] = str(sketch_png)

        results.append(item)

    return results


def _register_mock_routes(page: Any, mock_routes: list[dict[str, Any]]) -> None:
    """Register Playwright route interceptors so captures never trigger real APIs."""
    for rule in mock_routes:
        pattern = str(rule.get("url_pattern", "**/api/**"))
        expected_method = str(rule.get("method", "")).upper().strip()
        status = int(rule.get("status", 200))
        body = rule.get("body", {"ok": True, "mocked": True})

        def _make_handler(exp_method: str, resp_status: int, resp_body: Any):
            def _handler(route: Any) -> None:
                if exp_method and route.request.method.upper() != exp_method:
                    route.continue_()
                    return
                route.fulfill(
                    status=resp_status,
                    content_type="application/json",
                    body=json.dumps(resp_body),
                )

            return _handler

        page.route(pattern, _make_handler(expected_method, status, body))


def run_storyboard(
    project_root: Path,
    storyboard_path: Path | None = None,
    out_dir: Path | None = None,
    base_url: str | None = None,
) -> dict[str, Any]:
    """Execute `.se-context/manual-storyboard.json` across Web (Playwright) & CLI steps."""
    project_root = Path(project_root).resolve()
    sb_path = (
        Path(storyboard_path)
        if storyboard_path
        else (project_root / ".se-context" / "manual-storyboard.json")
    ).resolve()
    if not sb_path.exists():
        raise FileNotFoundError(f"Storyboard file not found: {sb_path}")

    spec = json.loads(sb_path.read_text(encoding="utf-8"))
    flows = spec.get("flows") or []
    resolved_base_url = (base_url or spec.get("base_url") or "http://127.0.0.1:3000").strip()
    start_cmd = str(spec.get("start_command", "")).strip()
    mock_routes = spec.get("mock_routes") or []
    dsf = float(spec.get("device_scale_factor", 1.0))

    assets_dir = (Path(out_dir) if out_dir else (project_root / "docs" / "manual-assets")).resolve()
    raw_dir = assets_dir / "raw"
    assets_dir.mkdir(parents=True, exist_ok=True)
    raw_dir.mkdir(parents=True, exist_ok=True)

    has_web_steps = any(
        step.get("action", "goto") != "cli_run"
        for flow in flows
        for step in (flow.get("steps") or [])
    )

    server_proc: subprocess.Popen[Any] | None = None
    captured_steps: list[dict[str, Any]] = []
    step_counter = 0

    try:
        if has_web_steps:
            validate_capture_url(resolved_base_url, project_root=project_root)
            if not _is_url_reachable(resolved_base_url) and start_cmd:
                if BLOCKED_CLI_RE.search(start_cmd):
                    raise ValueError(f"Blocked unsafe start_command in storyboard: {start_cmd}")
                cmd_parts = _split_command(start_cmd)
                server_proc = subprocess.Popen(cmd_parts, cwd=str(project_root), shell=False)
                for _ in range(30):
                    if _is_url_reachable(resolved_base_url):
                        break
                    time.sleep(0.5)
                if not _is_url_reachable(resolved_base_url):
                    raise RuntimeError(f"Started server did not become reachable at {resolved_base_url}")

        # Open Playwright browser only if Web steps exist
        pw_cm = None
        browser = None
        if has_web_steps:
            browser_exe = find_headless_browser()
            if not browser_exe:
                raise RuntimeError("Chrome/Edge binary required for Playwright Web storyboard capture.")
            from playwright.sync_api import sync_playwright

            pw_cm = sync_playwright().start()
            browser = pw_cm.chromium.launch(
                executable_path=browser_exe,
                headless=True,
                args=["--no-first-run", "--no-default-browser-check"],
            )

        try:
            for flow in flows:
                flow_name = str(flow.get("name", "Flow"))
                flow_vp = str(flow.get("viewport", "desktop"))
                w, h = parse_viewport(flow_vp)

                context = None
                page = None
                if has_web_steps and browser is not None:
                    context = browser.new_context(
                        viewport={"width": w, "height": h},
                        device_scale_factor=dsf,
                    )
                    page = context.new_page()
                    if mock_routes:
                        _register_mock_routes(page, mock_routes)

                try:
                    for step in (flow.get("steps") or []):
                        step_counter += 1
                        action = str(step.get("action", "goto")).strip().lower()
                        target = str(step.get("target", "")).strip()
                        value = str(step.get("value", ""))
                        caption = str(step.get("caption", f"Step {step_counter}"))
                        highlight = step.get("highlight")

                        raw_png = raw_dir / f"step-{step_counter:02d}.png"
                        sketch_png = assets_dir / f"step-{step_counter:02d}.png"
                        callouts: list[dict[str, Any]] = []

                        if action == "cli_run":
                            if not target:
                                raise ValueError(f"cli_run step {step_counter} requires a command 'target'.")
                            if BLOCKED_CLI_RE.search(target):
                                raise ValueError(f"Blocked destructive cli_run command: {target}")
                            cmd_parts = _split_command(target)
                            cli_timeout = max(5, int(step.get("timeout", 60)))
                            proc = subprocess.run(
                                cmd_parts,
                                cwd=str(project_root),
                                capture_output=True,
                                text=True,
                                timeout=cli_timeout,
                                shell=False,
                                check=False,
                            )
                            combined_out = "\n".join(p for p in (proc.stdout, proc.stderr) if p).strip() or "(no output)"
                            _render_terminal_card(target, combined_out, proc.returncode, raw_png)
                            callouts.append(
                                {
                                    "number": 1,
                                    "label": step.get("highlight_label") or caption,
                                    "x": 0.02,
                                    "y": 0.08,
                                    "w": 0.94,
                                    "h": 0.84,
                                    "units": "norm",
                                }
                            )
                        else:
                            assert page is not None
                            if action == "goto":
                                dest = (
                                    target
                                    if target.startswith(("http://", "https://", "file://"))
                                    else urljoin(resolved_base_url.rstrip("/") + "/", target.lstrip("/"))
                                )
                                validate_capture_url(dest, project_root=project_root)
                                page.goto(dest, wait_until="networkidle", timeout=20000)
                            elif action == "click":
                                page.locator(target).first.click(timeout=10000)
                            elif action == "fill":
                                page.locator(target).first.fill(value, timeout=10000)
                            elif action == "hover":
                                page.locator(target).first.hover(timeout=10000)
                            elif action == "toggle":
                                page.locator(target).first.click(timeout=10000)
                            elif action == "wait":
                                if target.isdigit():
                                    page.wait_for_timeout(int(target))
                                elif target:
                                    page.locator(target).first.wait_for(state="visible", timeout=10000)
                            elif action == "viewport":
                                nw, nh = parse_viewport(target)
                                page.set_viewport_size({"width": nw, "height": nh})
                                w, h = nw, nh

                            # Scroll highlighted element into view BEFORE screenshot so coordinates align
                            selectors: list[str] = []
                            if isinstance(highlight, str) and highlight.strip():
                                selectors = [highlight.strip()]
                            elif isinstance(highlight, list):
                                selectors = [str(s).strip() for s in highlight if str(s).strip()]

                            if selectors:
                                try:
                                    page.locator(selectors[0]).first.scroll_into_view_if_needed(timeout=5000)
                                except Exception:
                                    pass

                            page.screenshot(path=str(raw_png), full_page=False)

                            for sel_idx, sel in enumerate(selectors, start=1):
                                try:
                                    loc = page.locator(sel).first
                                    box = loc.bounding_box()
                                    if box and box["width"] > 0 and box["height"] > 0:
                                        lbl = (
                                            step.get("highlight_label")
                                            if len(selectors) == 1 and step.get("highlight_label")
                                            else caption if len(selectors) == 1 else f"{sel}"
                                        )
                                        callouts.append(
                                            {
                                                "number": sel_idx,
                                                "label": lbl,
                                                "x": box["x"],
                                                "y": box["y"],
                                                "w": box["width"],
                                                "h": box["height"],
                                                "units": "css",
                                                "device_scale_factor": dsf,
                                            }
                                        )
                                except Exception:
                                    continue

                        render_ui_sketch(
                            input_image=raw_png,
                            output_path=sketch_png,
                            title=f"{flow_name.upper()} // STEP {step_counter:02d}",
                            subtitle=caption,
                            callouts=callouts,
                        )

                        step_record: dict[str, Any] = {
                            "step": step_counter,
                            "flow": flow_name,
                            "action": action,
                            "caption": caption,
                            "viewport": f"{w}x{h}" if action != "cli_run" else "terminal",
                            "raw_image": raw_png.relative_to(project_root).as_posix(),
                            "sketch_image": sketch_png.relative_to(project_root).as_posix(),
                            "callouts": callouts,
                        }
                        if "featured_in_readme" in step:
                            step_record["featured_in_readme"] = step["featured_in_readme"]
                        captured_steps.append(step_record)
                finally:
                    if context is not None:
                        context.close()
        finally:
            if browser is not None:
                browser.close()
            if pw_cm is not None:
                pw_cm.stop()
    finally:
        _kill_process_tree(server_proc)

    manifest = {
        "project": spec.get("project") or project_root.name,
        "generated_on": date.today().isoformat(),
        "total_steps": len(captured_steps),
        "steps": captured_steps,
    }
    manifest_path = assets_dir / "capture-manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return {
        "manifest_path": str(manifest_path),
        "total_steps": len(captured_steps),
        "steps": captured_steps,
    }
