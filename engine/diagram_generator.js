#!/usr/bin/env node
/**
 * Roberta SE Toolkit — Hand-Drawn System Connector Map Engine
 *
 * Uses Rough.js (pure JS generator, no native canvas required) to emit:
 *   1. Editable `.excalidraw` JSON (`<outDir>/<name>.excalidraw`)
 *   2. Blueprint-styled hand-drawn SVG (`<outDir>/<name>.svg`)
 *
 * Usage:
 *   node engine/diagram_generator.js --project <dir> --out-dir <dir> [--name architecture] [--title "System Architecture"]
 */

import fs from "node:fs";
import path from "node:path";
import rough from "roughjs";

const IGNORED_DIRS = new Set([
  ".git",
  ".venv",
  "venv",
  "node_modules",
  "__pycache__",
  ".next",
  "dist",
  "build",
  "out",
  ".se-context",
]);

function parseArgs(argv) {
  const args = {
    project: ".",
    outDir: "docs/diagrams",
    name: "architecture",
    title: "",
    spec: "",
  };
  for (let i = 0; i < argv.length; i++) {
    const flag = argv[i];
    if (flag === "--project" && argv[i + 1]) args.project = argv[++i];
    else if (flag === "--out-dir" && argv[i + 1]) args.outDir = argv[++i];
    else if (flag === "--name" && argv[i + 1]) args.name = argv[++i];
    else if (flag === "--title" && argv[i + 1]) args.title = argv[++i];
    else if (flag === "--spec" && argv[i + 1]) args.spec = argv[++i];
  }
  return args;
}

function escapeXml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&apos;");
}

/**
 * Inspect a repository and synthesize a layered architecture graph:
 *   Layer 0: Entry / UI / CLI
 *   Layer 1: Core Engine / Modules / API Routes
 *   Layer 2: Templates / Assets / Data / External Dependencies
 */
function discoverProjectGraph(projectRoot) {
  const absRoot = path.resolve(projectRoot);
  const projectName = path.basename(absRoot);

  const entries = fs.readdirSync(absRoot, { withFileTypes: true });
  const topDirs = entries
    .filter((e) => e.isDirectory() && !IGNORED_DIRS.has(e.name) && !e.name.startsWith("."))
    .map((e) => e.name)
    .sort();

  const nodes = [];
  const edges = [];

  // Central hub / entry node
  const entryCandidates = ["app", "src", "pages", "bin", "cli", "frontend", "web"];
  const engineCandidates = ["engine", "lib", "server", "api", "services", "core", "components"];
  const assetCandidates = ["templates", "assets", "docs", "data", "db", "prisma", "dna", "skills", "rules"];

  const layer0 = [];
  const layer1 = [];
  const layer2 = [];

  for (const dir of topDirs) {
    const lower = dir.toLowerCase();
    const files = fs
      .readdirSync(path.join(absRoot, dir), { withFileTypes: true })
      .filter((f) => f.isFile() && !f.name.startsWith("."))
      .map((f) => f.name)
      .slice(0, 4);

    const item = {
      id: `dir_${dir}`,
      label: `${dir}/`,
      sublabel: files.length ? files.slice(0, 2).join(", ") : "module",
    };

    if (entryCandidates.includes(lower)) layer0.push(item);
    else if (engineCandidates.includes(lower)) layer1.push(item);
    else if (assetCandidates.includes(lower)) layer2.push(item);
    else layer1.push(item);
  }

  // Always include a top-level User / Orchestrator node if layer0 is empty
  if (layer0.length === 0) {
    layer0.push({
      id: "entry_user",
      label: `${projectName} Entry`,
      sublabel: "CLI / App Interface",
    });
  }

  // Detect external dependencies from package.json / pyproject.toml
  const externalDeps = [];
  const pkgPath = path.join(absRoot, "package.json");
  if (fs.existsSync(pkgPath)) {
    try {
      const pkg = JSON.parse(fs.readFileSync(pkgPath, "utf-8"));
      externalDeps.push(...Object.keys(pkg.dependencies || {}).slice(0, 4));
    } catch {
      // ignore malformed package.json
    }
  }
  const pyPath = path.join(absRoot, "pyproject.toml");
  if (fs.existsSync(pyPath)) {
    const text = fs.readFileSync(pyPath, "utf-8");
    const matches = [...text.matchAll(/"([a-zA-Z0-9_-]+)[><=!~]/g)].map((m) => m[1]);
    externalDeps.push(...matches.slice(0, 4));
  }
  if (externalDeps.length > 0) {
    layer2.push({
      id: "external_deps",
      label: "Dependencies",
      sublabel: [...new Set(externalDeps)].slice(0, 3).join(", "),
    });
  }

  if (layer1.length === 0) {
    layer1.push({
      id: "core_logic",
      label: "Core Modules",
      sublabel: "Application Logic",
    });
  }
  if (layer2.length === 0) {
    layer2.push({
      id: "living_context",
      label: ".se-context/",
      sublabel: "SPEC, ARCH, PROGRESS",
    });
  }

  const layers = [
    { name: "INTERFACE / ENTRY", items: layer0, accent: "#00F3FF" },
    { name: "CORE ENGINE / LOGIC", items: layer1, accent: "#F8FAFC" },
    { name: "DATA / ASSETS / DEPS", items: layer2, accent: "#70C4E8" },
  ];

  // Layout nodes in 3 horizontal rows
  const canvasW = 1440;
  const boxW = 240;
  const boxH = 88;
  const rowYs = [190, 400, 610];

  layers.forEach((layer, rowIdx) => {
    const count = layer.items.length;
    const totalW = count * boxW + Math.max(0, count - 1) * 44;
    const startX = Math.max(80, Math.round((canvasW - totalW) / 2));
    layer.items.forEach((item, colIdx) => {
      nodes.push({
        ...item,
        layer: rowIdx,
        accent: layer.accent,
        x: startX + colIdx * (boxW + 44),
        y: rowYs[rowIdx],
        w: boxW,
        h: boxH,
      });
    });
  });

  // Connect Layer 0 -> Layer 1 and Layer 1 -> Layer 2
  const l0 = nodes.filter((n) => n.layer === 0);
  const l1 = nodes.filter((n) => n.layer === 1);
  const l2 = nodes.filter((n) => n.layer === 2);

  for (const a of l0) {
    for (const b of l1) {
      edges.push({ from: a.id, to: b.id, color: "#00F3FF" });
    }
  }
  for (const b of l1) {
    for (const c of l2) {
      edges.push({ from: b.id, to: c.id, color: "#70C4E8" });
    }
  }

  return {
    title: `${projectName.toUpperCase()} // SYSTEM CONNECTOR MAP`,
    subtitle: "ROBERTA ROUGH.JS + EXCALIDRAW BLUEPRINT ENGINE",
    width: canvasW,
    height: 820,
    nodes,
    edges,
  };
}

/**
 * Convert Rough.js generator drawable sets into SVG <path> elements.
 */
function drawableToSvgPaths(generator, drawable) {
  const pathsInfo = generator.toPaths(drawable);
  return pathsInfo
    .map((p) => {
      const fill = p.fill && p.fill !== "none" ? p.fill : "none";
      const stroke = p.stroke && p.stroke !== "none" ? p.stroke : "none";
      const sw = p.strokeWidth ?? 1.5;
      return `<path d="${p.d}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" stroke-linecap="round" stroke-linejoin="round" />`;
    })
    .join("\n");
}

function truncateText(str, maxLen = 22) {
  const s = String(str || "");
  return s.length > maxLen ? `${s.slice(0, maxLen - 1)}…` : s;
}

function computeEdgeGeometry(src, dst, idx) {
  let points;
  let angle;
  let labelPos;

  if (dst.y > src.y + src.h + 10) {
    // Top-down edge
    const x1 = src.x + src.w / 2;
    const y1 = src.y + src.h;
    const x2 = dst.x + dst.w / 2;
    const y2 = dst.y - 6;
    const midY = (y1 + y2) / 2 + ((idx % 3) - 1) * 8;
    points = [
      [x1, y1],
      [x1, midY],
      [x2, midY],
      [x2, y2],
    ];
    angle = Math.PI / 2;
    labelPos = [(x1 + x2) / 2, midY];
  } else if (Math.abs(dst.y - src.y) <= 40) {
    // Same-row edge
    if (dst.x > src.x && dst.x - (src.x + src.w) < 90) {
      const x1 = src.x + src.w;
      const y1 = src.y + src.h / 2;
      const x2 = dst.x - 6;
      const y2 = dst.y + dst.h / 2;
      points = [
        [x1, y1],
        [(x1 + x2) / 2, y1],
        [x2, y2],
      ];
      angle = 0;
      labelPos = [(x1 + x2) / 2, y1 - 12];
    } else if (src.x > dst.x && src.x - (dst.x + dst.w) < 90) {
      const x1 = src.x;
      const y1 = src.y + src.h / 2;
      const x2 = dst.x + dst.w + 6;
      const y2 = dst.y + dst.h / 2;
      points = [
        [x1, y1],
        [(x1 + x2) / 2, y1],
        [x2, y2],
      ];
      angle = Math.PI;
      labelPos = [(x1 + x2) / 2, y1 - 12];
    } else {
      const x1 = src.x + src.w / 2;
      const y1 = src.y;
      const x2 = dst.x + dst.w / 2;
      const y2 = dst.y - 6;
      const arcY = src.y - 32 - (idx % 3) * 10;
      points = [
        [x1, y1],
        [x1, arcY],
        [x2, arcY],
        [x2, y2],
      ];
      angle = Math.PI / 2;
      labelPos = [(x1 + x2) / 2, arcY];
    }
  } else {
    // Upward edge
    const x1 = src.x + src.w / 2;
    const y1 = src.y;
    const x2 = dst.x + dst.w / 2;
    const y2 = dst.y + dst.h + 6;
    const midY = (y1 + y2) / 2;
    points = [
      [x1, y1],
      [x1, midY],
      [x2, midY],
      [x2, y2],
    ];
    angle = -Math.PI / 2;
    labelPos = [(x1 + x2) / 2, midY];
  }

  return { points, angle, labelPos };
}

function buildBlueprintSvg(graph) {
  const gen = rough.generator();
  const { width, height, title, subtitle, nodes, edges } = graph;
  const nodeMap = new Map(nodes.map((n) => [n.id, n]));

  const svgParts = [
    `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}" viewBox="0 0 ${width} ${height}">`,
    `  <defs>`,
    `    <radialGradient id="bpGrad" cx="50%" cy="50%" r="70%">`,
    `      <stop offset="0%" stop-color="#102542" />`,
    `      <stop offset="100%" stop-color="#0B192C" />`,
    `    </radialGradient>`,
    `    <pattern id="minorGrid" width="24" height="24" patternUnits="userSpaceOnUse">`,
    `      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#162E4E" stroke-width="1" />`,
    `    </pattern>`,
    `    <pattern id="majorGrid" width="120" height="120" patternUnits="userSpaceOnUse">`,
    `      <rect width="120" height="120" fill="url(#minorGrid)" />`,
    `      <path d="M 120 0 L 0 0 0 120" fill="none" stroke="#1E3A5F" stroke-width="1.2" />`,
    `    </pattern>`,
    `  </defs>`,
    `  <rect width="100%" height="100%" fill="url(#bpGrad)" />`,
    `  <rect width="100%" height="100%" fill="url(#majorGrid)" />`,
  ];

  // Outer blueprint frame (hand-drawn)
  svgParts.push(
    drawableToSvgPaths(
      gen,
      gen.rectangle(24, 24, width - 48, height - 48, {
        stroke: "#409CC8",
        strokeWidth: 1.8,
        roughness: 1.2,
        seed: 7,
      })
    )
  );

  // Header
  svgParts.push(
    `  <text x="56" y="74" fill="#F8FAFC" font-family="Consolas, 'Courier New', monospace" font-size="28" font-weight="bold" letter-spacing="1.5">${escapeXml(title)}</text>`,
    `  <text x="56" y="102" fill="#00F3FF" font-family="Consolas, 'Courier New', monospace" font-size="14" letter-spacing="1">${escapeXml(subtitle)}</text>`
  );
  svgParts.push(
    drawableToSvgPaths(
      gen,
      gen.line(56, 122, width - 56, 122, {
        stroke: "#70C4E8",
        strokeWidth: 1.5,
        roughness: 1.3,
        seed: 11,
      })
    )
  );

  // Connector arrows
  const showEdgeLabels = edges.length <= 24;
  const edgeLabelOverlays = [];

  edges.forEach((edge, idx) => {
    const src = nodeMap.get(edge.from);
    const dst = nodeMap.get(edge.to);
    if (!src || !dst) return;

    const { points, angle, labelPos } = computeEdgeGeometry(src, dst, idx);
    const [x2, y2] = points[points.length - 1];
    const color = edge.color || "#00F3FF";

    const curve = gen.curve(points, {
      stroke: color,
      strokeWidth: 1.6,
      roughness: 1.3,
      seed: 100 + idx,
    });
    svgParts.push(drawableToSvgPaths(gen, curve));

    const headLen = 11;
    const left = [
      x2 - headLen * Math.cos(angle - 0.55),
      y2 - headLen * Math.sin(angle - 0.55),
    ];
    const right = [
      x2 - headLen * Math.cos(angle + 0.55),
      y2 - headLen * Math.sin(angle + 0.55),
    ];
    svgParts.push(
      drawableToSvgPaths(
        gen,
        gen.linearPath([left, [x2, y2], right], {
          stroke: color,
          strokeWidth: 1.6,
          roughness: 0.9,
          seed: 300 + idx,
        })
      )
    );

    if (showEdgeLabels && edge.label) {
      const lbl = truncateText(edge.label, 16);
      const pillW = Math.max(46, lbl.length * 7 + 12);
      const [lx, ly] = labelPos;
      edgeLabelOverlays.push(
        `  <rect x="${lx - pillW / 2}" y="${ly - 9}" width="${pillW}" height="18" rx="4" fill="#0B192C" fill-opacity="0.92" stroke="#1E3A5F" stroke-width="1" />`,
        `  <text x="${lx}" y="${ly + 3}" text-anchor="middle" fill="${color}" font-family="Consolas, 'Courier New', monospace" font-size="10">${escapeXml(lbl)}</text>`
      );
    }
  });

  // Module boxes
  nodes.forEach((node, idx) => {
    const rect = gen.rectangle(node.x, node.y, node.w, node.h, {
      fill: "rgba(14, 34, 60, 0.90)",
      fillStyle: "solid",
      stroke: node.accent || "#F8FAFC",
      strokeWidth: 2.0,
      roughness: 1.6,
      seed: 500 + idx,
    });
    svgParts.push(drawableToSvgPaths(gen, rect));

    svgParts.push(
      `  <text x="${node.x + node.w / 2}" y="${node.y + 38}" text-anchor="middle" fill="#F8FAFC" font-family="Consolas, 'Courier New', monospace" font-size="15" font-weight="bold">${escapeXml(truncateText(node.label, 22))}</text>`,
      `  <text x="${node.x + node.w / 2}" y="${node.y + 62}" text-anchor="middle" fill="#70C4E8" font-family="Consolas, 'Courier New', monospace" font-size="12">${escapeXml(truncateText(node.sublabel || "", 26))}</text>`
    );
  });

  svgParts.push(...edgeLabelOverlays);

  svgParts.push(
    `  <text x="56" y="${height - 42}" fill="#70C4E8" font-family="Consolas, 'Courier New', monospace" font-size="12">EDITABLE SOURCE: ${escapeXml(path.basename(graph.excalidrawName || "architecture.excalidraw"))}</text>`,
    `</svg>`
  );

  return svgParts.join("\n");
}

function buildExcalidrawJson(graph) {
  const elements = [];
  const nodeMap = new Map(graph.nodes.map((n) => [n.id, n]));
  let seed = 1000;

  // Title text
  elements.push({
    id: "title_text",
    type: "text",
    x: 60,
    y: 44,
    width: 720,
    height: 36,
    angle: 0,
    strokeColor: "#f8fafc",
    backgroundColor: "transparent",
    fillStyle: "solid",
    strokeWidth: 2,
    strokeStyle: "solid",
    roughness: 1,
    opacity: 100,
    text: graph.title,
    fontSize: 24,
    fontFamily: 3,
    textAlign: "left",
    verticalAlign: "top",
    seed: seed++,
    version: 1,
    versionNonce: seed++,
    isDeleted: false,
  });

  // Node rectangles + labels
  for (const node of graph.nodes) {
    elements.push({
      id: node.id,
      type: "rectangle",
      x: node.x,
      y: node.y,
      width: node.w,
      height: node.h,
      angle: 0,
      strokeColor: node.accent || "#f8fafc",
      backgroundColor: "#0e223c",
      fillStyle: "solid",
      strokeWidth: 2,
      strokeStyle: "solid",
      roughness: 2,
      opacity: 100,
      roundness: { type: 3 },
      seed: seed++,
      version: 1,
      versionNonce: seed++,
      isDeleted: false,
    });

    elements.push({
      id: `${node.id}_label`,
      type: "text",
      x: node.x + 12,
      y: node.y + 22,
      width: node.w - 24,
      height: 44,
      angle: 0,
      strokeColor: "#f8fafc",
      backgroundColor: "transparent",
      fillStyle: "solid",
      strokeWidth: 1,
      strokeStyle: "solid",
      roughness: 1,
      opacity: 100,
      text: `${node.label}\n${node.sublabel || ""}`.trim(),
      fontSize: 15,
      fontFamily: 3,
      textAlign: "center",
      verticalAlign: "middle",
      containerId: node.id,
      seed: seed++,
      version: 1,
      versionNonce: seed++,
      isDeleted: false,
    });
  }

  // Arrows
  graph.edges.forEach((edge, idx) => {
    const src = nodeMap.get(edge.from);
    const dst = nodeMap.get(edge.to);
    if (!src || !dst) return;

    const { points } = computeEdgeGeometry(src, dst, idx);
    const [startX, startY] = points[0];
    const [endX, endY] = points[points.length - 1];
    const relPoints = points.map(([px, py]) => [px - startX, py - startY]);
    const dx = endX - startX;
    const dy = endY - startY;

    elements.push({
      id: `edge_${idx}`,
      type: "arrow",
      x: startX,
      y: startY,
      width: Math.abs(dx) || 1,
      height: Math.abs(dy) || 1,
      angle: 0,
      strokeColor: edge.color || "#00f3ff",
      backgroundColor: "transparent",
      fillStyle: "solid",
      strokeWidth: 2,
      strokeStyle: "solid",
      roughness: 2,
      opacity: 100,
      points: relPoints,
      endArrowhead: "arrow",
      startArrowhead: null,
      seed: seed++,
      version: 1,
      versionNonce: seed++,
      isDeleted: false,
    });
  });

  return {
    type: "excalidraw",
    version: 2,
    source: "roberta-se-toolkit",
    elements,
    appState: {
      viewBackgroundColor: "#0B192C",
      gridSize: 24,
    },
    files: {},
  };
}

function main() {
  const args = parseArgs(process.argv.slice(2));
  let graph;

  if (args.spec) {
    graph = JSON.parse(fs.readFileSync(path.resolve(args.spec), "utf-8"));
  } else {
    graph = discoverProjectGraph(args.project);
  }

  if (args.title) {
    graph.title = args.title.toUpperCase();
  }

  const outDir = path.resolve(args.outDir);
  fs.mkdirSync(outDir, { recursive: true });

  const excalidrawPath = path.join(outDir, `${args.name}.excalidraw`);
  const svgPath = path.join(outDir, `${args.name}.svg`);
  graph.excalidrawName = path.basename(excalidrawPath);

  fs.writeFileSync(excalidrawPath, JSON.stringify(buildExcalidrawJson(graph), null, 2), "utf-8");
  fs.writeFileSync(svgPath, buildBlueprintSvg(graph), "utf-8");

  console.log(`Generated Excalidraw source: ${excalidrawPath}`);
  console.log(`Generated Blueprint SVG:     ${svgPath}`);
}

main();
