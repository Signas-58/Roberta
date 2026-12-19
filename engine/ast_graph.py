"""AST-Level Import, Route & Dependency Graph Extractor for Roberta.

Scans Python (.py) via `ast` and JS/TS (.ts/.tsx/.js/.jsx/.mjs/.cjs) via
structured import/route/fetch extraction to emit a layered Rough.js / Excalidraw
graph specification (`--spec`) showing real module-to-module connections.
"""

from __future__ import annotations

import ast
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
from typing import Any

from engine.pattern_learner import IGNORED_DIRS, _is_secret_file

SKIP_SOURCE_DIRS = IGNORED_DIRS | {"docs", "assets", ".se-context", ".vscode", ".idea"}
PY_EXTS = {".py"}
JS_EXTS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"}
ALL_CODE_EXTS = PY_EXTS | JS_EXTS

STDLIB_NAMES = getattr(sys, "stdlib_module_names", frozenset())

JS_IMPORT_RE = re.compile(
    r"""(?:import\s+(?:[\s\S]*?\s+from\s+)?|export\s+[\s\S]*?\s+from\s+|require\s*\(\s*|import\s*\(\s*)["']([^"']+)["']"""
)
FETCH_API_RE = re.compile(r"""fetch\(\s*["'`](/(?:api|v\d+)/[^"'`?#\s]+)["'`]""")
EXT_URL_RE = re.compile(r"""https?://([a-zA-Z0-9.-]+\.[a-zA-Z]{2,})(?::\d+)?(?:/[^\s"'`)]*)?""")
PY_ROUTE_RE = re.compile(r"""@\w+\.(?:get|post|put|patch|delete|route)\(\s*["']([^"']+)["']""")

IGNORED_HOSTS = {
    "localhost",
    "127.0.0.1",
    "0.0.0.0",
    "example.com",
    "w3.org",
    "www.w3.org",
    "schemas.openxmlformats.org",
    "json-schema.org",
    "github.com",
    "nextjs.org",
    "react.dev",
    "nodejs.org",
}

NOTABLE_EXTERNAL_PACKAGES = {
    "next", "react", "framer-motion", "three", "roughjs",
    "prisma", "@prisma/client", "zod", "pydantic", "fastapi", "flask", "django",
    "sqlalchemy", "psycopg", "psycopg2", "pymongo", "redis", "httpx", "requests",
    "websockets", "opencv-python-headless", "cv2", "pillow", "PIL", "numpy",
    "pandas", "scikit-learn", "MetaTrader5", "openai", "anthropic", "fastmcp",
    "playwright", "@huggingface/transformers", "@mediapipe/tasks-vision", "stripe",
}


def _iter_code_files(project_root: Path) -> list[Path]:
    files: list[Path] = []
    for item in project_root.rglob("*"):
        if any(part in SKIP_SOURCE_DIRS for part in item.parts):
            continue
        if not item.is_file() or _is_secret_file(item):
            continue
        if item.suffix.lower() not in ALL_CODE_EXTS:
            continue
        if item.name.lower().endswith((".min.js", ".min.mjs", ".min.cjs")):
            continue
        files.append(item)
    return sorted(files)


def _node_id(rel_posix: str) -> str:
    return "mod_" + re.sub(r"[^a-zA-Z0-9_]", "_", rel_posix)


def _classify_layer(rel_posix: str, text: str) -> tuple[int, str]:
    """Return (layer_index, role_tag) where 0=Entry/UI/Route, 1=Core Module."""
    lower = rel_posix.lower()
    name = Path(lower).name

    if "/api/" in f"/{lower}" or lower.startswith("api/") or name in {"route.ts", "route.js"}:
        return 1, "API Route"
    if PY_ROUTE_RE.search(text):
        return 0, "API Handler"
    if name in {"page.tsx", "page.jsx", "page.ts", "page.js"}:
        return 0, "UI Page"
    if lower.startswith(("bin/", "cli/", "hooks/")) or name in {"main.py", "cli.py", "server.py", "app.py"}:
        return 0, "Entry / CLI"
    if lower.startswith(("engine/", "lib/", "services/", "core/", "utils/")):
        return 1, "Module"
    if 'if __name__ == "__main__"' in text or "if __name__ == '__main__'" in text:
        return 0, "Entry Script"
    if lower.startswith(("components/", "src/components/", "app/", "src/app/", "pages/")):
        return 0, "UI / App"
    return 1, "Module"


def _build_python_module_index(project_root: Path, files: list[Path]) -> dict[str, str]:
    """Map Python dotted module names (e.g., 'engine.context_manager') -> rel_posix."""
    index: dict[str, str] = {}
    for f in files:
        if f.suffix.lower() not in PY_EXTS:
            continue
        rel = f.relative_to(project_root).as_posix()
        parts = list(f.relative_to(project_root).with_suffix("").parts)
        if parts and parts[-1] == "__init__":
            parts = parts[:-1]
        if parts:
            dotted = ".".join(parts)
            index[dotted] = rel
            # Also allow top-level stem lookup when unique
            if len(parts) == 1:
                index[parts[0]] = rel
    return index


def _resolve_relative_js(project_root: Path, src_file: Path, spec: str, known_set: set[str]) -> str | None:
    """Resolve a relative JS/TS import specifier or @/ alias to a tracked rel_posix file."""
    if spec.startswith("@/"):
        sub = spec[2:]
        candidates_base = [project_root / sub, project_root / "src" / sub]
    elif spec.startswith("."):
        candidates_base = [(src_file.parent / spec).resolve()]
    else:
        return None

    for base in candidates_base:
        probe_list = [base]
        if base.suffix == "":
            for ext in (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs"):
                probe_list.append(base.with_suffix(ext))
                probe_list.append(base / f"index{ext}")
        for cand in probe_list:
            try:
                rel = cand.relative_to(project_root).as_posix()
            except ValueError:
                continue
            if rel in known_set:
                return rel
    return None


def _external_pkg_root(spec: str) -> str:
    if spec.startswith("@"):
        parts = spec.split("/")
        return "/".join(parts[:2])
    return spec.split("/")[0]


def build_ast_graph(project_root: Path, max_nodes: int = 18) -> dict[str, Any]:
    """Build a layered AST/import architecture graph spec for diagram_generator.js."""
    project_root = Path(project_root).resolve()
    files = _iter_code_files(project_root)

    if not files:
        return {"fallback": True, "nodes": [], "edges": []}

    rel_by_path: dict[Path, str] = {f: f.relative_to(project_root).as_posix() for f in files}
    known_rel_set = set(rel_by_path.values())
    py_mod_index = _build_python_module_index(project_root, files)
    filename_to_rels: dict[str, list[str]] = defaultdict(list)
    for rel in known_rel_set:
        filename_to_rels[Path(rel).name].append(rel)

    module_info: dict[str, dict[str, Any]] = {}
    raw_edges: list[tuple[str, str, str]] = []  # (src_rel, dst_key, label)
    external_nodes: dict[str, dict[str, Any]] = {}

    def register_external(ext_key: str, label: str, sublabel: str, src_rel: str, edge_label: str) -> None:
        ext_id = "ext_" + re.sub(r"[^a-zA-Z0-9_]", "_", ext_key)
        if ext_id not in external_nodes:
            external_nodes[ext_id] = {
                "id": ext_id,
                "label": label,
                "sublabel": sublabel,
                "layer": 2,
                "accent": "#70C4E8",
            }
        raw_edges.append((src_rel, ext_id, edge_label))

    for file_path in files:
        rel = rel_by_path[file_path]
        try:
            text = file_path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

        # Skip __init__.py boilerplate and test/verify scripts from architecture maps
        if file_path.name == "__init__.py" and "def " not in text and "class " not in text:
            continue
        if file_path.name.startswith(("test_", "verify_")) or ".test." in file_path.name or ".spec." in file_path.name:
            continue

        layer, role_tag = _classify_layer(rel, text)
        route_match = PY_ROUTE_RE.search(text)
        sublabel = route_match.group(1) if route_match else role_tag

        module_info[rel] = {
            "id": _node_id(rel),
            "rel": rel,
            "label": Path(rel).name if layer == 1 else (
                "/".join(Path(rel).parts[-2:]) if len(Path(rel).parts) >= 2 else Path(rel).name
            ),
            "sublabel": sublabel,
            "layer": layer,
            "accent": "#00F3FF" if layer == 0 else "#F8FAFC",
        }

        ext = file_path.suffix.lower()
        if ext in PY_EXTS:
            try:
                tree = ast.parse(text)
            except SyntaxError:
                tree = None

            if tree is not None:
                pkg_parts = list(file_path.relative_to(project_root).parent.parts)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Import):
                        for alias in node.names:
                            top = alias.name.split(".")[0]
                            if alias.name in py_mod_index:
                                target = py_mod_index[alias.name]
                                if target != rel:
                                    raw_edges.append((rel, target, "imports"))
                            elif top in py_mod_index:
                                target = py_mod_index[top]
                                if target != rel:
                                    raw_edges.append((rel, target, "imports"))
                            elif top not in STDLIB_NAMES and (
                                top in NOTABLE_EXTERNAL_PACKAGES or alias.name in NOTABLE_EXTERNAL_PACKAGES
                            ):
                                register_external(top, top, "External Lib", rel, "uses")

                    elif isinstance(node, ast.ImportFrom):
                        mod = node.module or ""
                        resolved_target: str | None = None
                        if node.level > 0:
                            base_parts = pkg_parts[: max(0, len(pkg_parts) - (node.level - 1))]
                            cand = ".".join([*base_parts, mod]) if mod else ".".join(base_parts)
                            if cand in py_mod_index:
                                resolved_target = py_mod_index[cand]
                            else:
                                for alias in node.names:
                                    sub_cand = f"{cand}.{alias.name}" if cand else alias.name
                                    if sub_cand in py_mod_index:
                                        resolved_target = py_mod_index[sub_cand]
                                        break
                        else:
                            if mod in py_mod_index:
                                resolved_target = py_mod_index[mod]
                            elif mod:
                                for alias in node.names:
                                    sub_cand = f"{mod}.{alias.name}"
                                    if sub_cand in py_mod_index:
                                        resolved_target = py_mod_index[sub_cand]
                                        break

                        if resolved_target and resolved_target != rel:
                            raw_edges.append((rel, resolved_target, "imports"))
                        elif mod and node.level == 0:
                            top = mod.split(".")[0]
                            if top not in STDLIB_NAMES and top in NOTABLE_EXTERNAL_PACKAGES:
                                register_external(top, top, "External Lib", rel, "uses")

                    # Detect cross-language script references (e.g. Python invoking diagram_generator.js)
                    elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                        val = node.value.strip()
                        if val in filename_to_rels and len(filename_to_rels[val]) == 1:
                            target = filename_to_rels[val][0]
                            if target != rel:
                                raw_edges.append((rel, target, "runs"))

        elif ext in JS_EXTS:
            for spec in JS_IMPORT_RE.findall(text):
                target = _resolve_relative_js(project_root, file_path, spec, known_rel_set)
                if target and target != rel:
                    raw_edges.append((rel, target, "imports"))
                elif not spec.startswith(".") and not spec.startswith("@/"):
                    pkg = _external_pkg_root(spec)
                    if pkg in NOTABLE_EXTERNAL_PACKAGES:
                        register_external(pkg, pkg, "External Pkg", rel, "uses")

            # Wire frontend fetch("/api/...") calls to matching route handlers
            for api_path in FETCH_API_RE.findall(text):
                clean_api = api_path.strip("/")
                for cand_rel in known_rel_set:
                    if clean_api in cand_rel:
                        raw_edges.append((rel, cand_rel, f"calls /{clean_api}"))
                        break

        # Detect outbound external HTTP APIs only on lines making network/API requests
        for line in text.splitlines():
            low_line = line.lower()
            if not any(kw in low_line for kw in ("fetch(", "requests.", "httpx.", "axios", "api.")):
                continue
            for url_match in EXT_URL_RE.findall(line):
                host = url_match.lower().strip(".")
                if host and host not in IGNORED_HOSTS and not host.endswith(".local"):
                    if "." in host and len(host) <= 45:
                        register_external(f"host_{host}", host, "External API", rel, "HTTP")

    if not module_info:
        return {"fallback": True, "nodes": [], "edges": []}

    # Deduplicate raw edges
    unique_edges: list[tuple[str, str, str]] = []
    seen_edge_pairs: set[tuple[str, str]] = set()
    for src, dst, lbl in raw_edges:
        if (src, dst) not in seen_edge_pairs:
            seen_edge_pairs.add((src, dst))
            unique_edges.append((src, dst, lbl))

    # Rank modules by connectivity + entry priority to respect max_nodes
    degree: Counter[str] = Counter()
    for src, dst, _ in unique_edges:
        degree[src] += 1
        degree[dst] += 1

    ext_budget = min(5, len(external_nodes))
    code_budget = max(4, max_nodes - ext_budget)

    def _rank_key(r: str) -> tuple[int, int, int, int]:
        info = module_info[r]
        is_api = 2 if info["sublabel"] in ("API Route", "API Handler") else 0
        is_entry = 1 if info["layer"] == 0 else 0
        return (is_api, is_entry, degree[r], -len(r))

    ranked_modules = sorted(module_info.keys(), key=_rank_key, reverse=True)
    kept_rels = set(ranked_modules[:code_budget])

    # Keep external nodes connected to kept modules (ranked by degree)
    kept_ext_ids = sorted(
        {
            dst
            for src, dst, _ in unique_edges
            if src in kept_rels and dst in external_nodes
        },
        key=lambda eid: degree[eid],
        reverse=True,
    )[:ext_budget]
    kept_ext_set = set(kept_ext_ids)

    # Assemble layered nodes
    nodes_by_layer: dict[int, list[dict[str, Any]]] = {0: [], 1: [], 2: []}
    for rel in sorted(kept_rels):
        info = dict(module_info[rel])
        nodes_by_layer[info["layer"]].append(info)
    for eid in kept_ext_ids:
        nodes_by_layer[2].append(dict(external_nodes[eid]))

    # Ensure no empty Layer 0 when Layer 1 exists (promote highest-degree module)
    if not nodes_by_layer[0] and nodes_by_layer[1]:
        promoted = nodes_by_layer[1].pop(0)
        promoted["layer"] = 0
        promoted["accent"] = "#00F3FF"
        nodes_by_layer[0].append(promoted)

    # Layout nodes in sub-rows of up to 5 nodes per row for crisp readability
    box_w = 236
    box_h = 84
    gap_x = 40
    row_step_y = 148
    max_per_subrow = 5

    # Compute overall canvas width from widest sub-row
    max_cols = max(
        (min(len(items), max_per_subrow) for items in nodes_by_layer.values() if items),
        default=1,
    )
    canvas_w = max(1280, max_cols * box_w + max(0, max_cols - 1) * gap_x + 180)

    final_nodes: list[dict[str, Any]] = []
    current_y = 175
    for layer_idx in (0, 1, 2):
        items = nodes_by_layer[layer_idx]
        if not items:
            continue
        chunks = [items[i : i + max_per_subrow] for i in range(0, len(items), max_per_subrow)]
        for chunk in chunks:
            row_w = len(chunk) * box_w + max(0, len(chunk) - 1) * gap_x
            start_x = max(72, (canvas_w - row_w) // 2)
            for col_idx, item in enumerate(chunk):
                item["x"] = start_x + col_idx * (box_w + gap_x)
                item["y"] = current_y
                item["w"] = box_w
                item["h"] = box_h
                final_nodes.append(item)
            current_y += row_step_y
        current_y += 38  # extra breathing room between architectural layers

    canvas_h = max(720, current_y + 40)

    # Map kept edges to node IDs
    kept_node_ids = {n["id"] for n in final_nodes}
    final_edges: list[dict[str, Any]] = []
    for src, dst, lbl in unique_edges:
        src_id = module_info[src]["id"] if src in module_info else src
        dst_id = module_info[dst]["id"] if dst in module_info else dst
        if src_id in kept_node_ids and dst_id in kept_node_ids and src_id != dst_id:
            dst_layer = (
                module_info[dst]["layer"]
                if dst in module_info
                else external_nodes[dst]["layer"]
            )
            color = "#00F3FF" if dst_layer <= 1 else "#70C4E8"
            final_edges.append(
                {
                    "from": src_id,
                    "to": dst_id,
                    "color": color,
                    "label": lbl,
                }
            )

    return {
        "fallback": False,
        "title": f"{project_root.name.upper()} // AST MODULE & CONNECTOR MAP",
        "subtitle": f"ROBERTA AST GRAPH ({len(final_nodes)} NODES · {len(final_edges)} TRACED CONNECTIONS)",
        "width": canvas_w,
        "height": canvas_h,
        "nodes": final_nodes,
        "edges": final_edges,
    }
