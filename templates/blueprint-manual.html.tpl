<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{{TITLE}}</title>
  <style>
    :root {
      --bp-bg: #0B192C;
      --bp-panel: rgba(11, 25, 44, 0.93);
      --bp-surface: rgba(16, 37, 66, 0.78);
      --bp-code-bg: #071220;
      --bp-grid-minor: #162E4E;
      --bp-grid-major: #1E3A5F;
      --bp-ink: #F8FAFC;
      --bp-accent: #00F3FF;
      --bp-secondary: #70C4E8;
      --bp-soft: #94B8D8;
      --bp-border: #409CC8;
    }
    body.theme-paper {
      --bp-bg: #F8FAFC;
      --bp-panel: rgba(255, 255, 255, 0.96);
      --bp-surface: #F1F5F9;
      --bp-code-bg: #EFF6FF;
      --bp-grid-minor: #E2E8F0;
      --bp-grid-major: #CBD5E1;
      --bp-ink: #0F172A;
      --bp-accent: #1E3A8A;
      --bp-secondary: #1D4ED8;
      --bp-soft: #475569;
      --bp-border: #1E3A8A;
    }
    * { box-sizing: border-box; }
    html, body {
      margin: 0;
      padding: 0;
      background-color: var(--bp-bg);
      background-image:
        linear-gradient(to right, var(--bp-grid-minor) 1px, transparent 1px),
        linear-gradient(to bottom, var(--bp-grid-minor) 1px, transparent 1px),
        linear-gradient(to right, var(--bp-grid-major) 1px, transparent 1px),
        linear-gradient(to bottom, var(--bp-grid-major) 1px, transparent 1px);
      background-size: 24px 24px, 24px 24px, 120px 120px, 120px 120px;
      color: var(--bp-ink);
      font-family: "JetBrains Mono", "Consolas", "Courier New", monospace;
      line-height: 1.62;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .page-shell {
      position: relative;
      max-width: 1020px;
      margin: 28px auto;
      padding: 36px 42px;
      background: var(--bp-panel);
      border: 2px solid var(--bp-border);
      border-radius: 6px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.35);
    }
    .cad-title-block {
      position: relative;
      display: grid;
      grid-template-columns: 2fr 1fr 1fr;
      gap: 10px 18px;
      padding: 16px 20px;
      margin-bottom: 26px;
      background: var(--bp-surface);
      border: 1.5px solid var(--bp-border);
      break-inside: avoid;
      page-break-inside: avoid;
    }
    .cad-cell-label {
      display: block;
      font-size: 10px;
      letter-spacing: 1.4px;
      text-transform: uppercase;
      color: var(--bp-secondary);
    }
    .cad-cell-val {
      font-size: 14px;
      font-weight: 700;
      color: var(--bp-ink);
    }
    h1, h2, h3, h4 {
      font-family: "Architects Daughter", "Segoe Print", "Comic Sans MS", "Consolas", sans-serif;
      color: var(--bp-ink);
      letter-spacing: 0.4px;
      margin-top: 1.4em;
      margin-bottom: 0.5em;
    }
    h1 { font-size: 30px; color: var(--bp-accent); margin-top: 0.1em; }
    h2 {
      font-size: 21px;
      border-bottom: 1.5px dashed var(--bp-border);
      padding-bottom: 6px;
    }
    h3 { font-size: 17px; color: var(--bp-secondary); }
    p, li {
      font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
      font-size: 15px;
    }
    a { color: var(--bp-accent); text-decoration: none; border-bottom: 1px dashed var(--bp-border); }
    blockquote {
      position: relative;
      margin: 16px 0;
      padding: 12px 18px;
      background: var(--bp-surface);
      border-left: 3px solid var(--bp-accent);
      color: var(--bp-soft);
      break-inside: avoid;
      page-break-inside: avoid;
    }
    code {
      font-family: "JetBrains Mono", "Consolas", monospace;
      background: var(--bp-surface);
      color: var(--bp-accent);
      padding: 2px 6px;
      border-radius: 4px;
      font-size: 0.88em;
    }
    pre {
      position: relative;
      background: var(--bp-code-bg);
      border: 1px solid var(--bp-grid-major);
      padding: 14px 16px;
      border-radius: 4px;
      overflow-x: auto;
      break-inside: avoid;
      page-break-inside: avoid;
    }
    pre code {
      background: transparent;
      color: var(--bp-ink);
      padding: 0;
      font-size: 12.5px;
    }
    table {
      position: relative;
      width: 100%;
      border-collapse: collapse;
      margin: 16px 0;
      background: var(--bp-surface);
      break-inside: avoid;
      page-break-inside: avoid;
    }
    th, td {
      border: 1px solid var(--bp-grid-major);
      padding: 9px 12px;
      text-align: left;
      vertical-align: top;
      font-size: 13.5px;
    }
    th {
      background: var(--bp-grid-major);
      color: var(--bp-accent);
      font-family: "JetBrains Mono", "Consolas", monospace;
    }
    body.theme-paper th {
      color: #0F172A;
    }
    hr {
      border: none;
      border-top: 1.5px dashed var(--bp-grid-major);
      margin: 24px 0;
    }
    .blueprint-figure {
      position: relative;
      margin: 20px 0;
      padding: 12px;
      background: var(--bp-code-bg);
      border: 1.5px solid var(--bp-border);
      border-radius: 6px;
      text-align: center;
      break-inside: avoid;
      page-break-inside: avoid;
    }
    .blueprint-figure svg.inline-svg, .blueprint-figure img {
      max-width: 100%;
      height: auto;
      display: block;
      margin: 0 auto;
    }
    figcaption {
      margin-top: 8px;
      font-family: "JetBrains Mono", "Consolas", monospace;
      font-size: 12px;
      color: var(--bp-soft);
    }
    .asset-warn {
      padding: 10px 14px;
      margin: 12px 0;
      border: 1px dashed #D97706;
      color: #D97706;
      font-family: Consolas, monospace;
      font-size: 13px;
    }
    /* Rough.js overlaid hand-drawn borders replace static CSS borders once rendered */
    body.rough-ready .rough-target {
      border-color: transparent !important;
    }
    svg.rough-border-overlay {
      position: absolute;
      inset: -4px;
      width: calc(100% + 8px);
      height: calc(100% + 8px);
      pointer-events: none;
      overflow: visible;
      z-index: 2;
    }
    @page {
      size: A4;
      margin: 11mm;
      @bottom-right {
        content: "SHEET " counter(page) " / " counter(pages);
        font-family: "Consolas", monospace;
        font-size: 9pt;
        color: #70C4E8;
      }
      @bottom-left {
        content: "ROBERTA SE TOOLKIT // BLUEPRINT EDITION";
        font-family: "Consolas", monospace;
        font-size: 8.5pt;
        color: #70C4E8;
      }
    }
    @media print {
      .page-shell {
        margin: 0;
        box-shadow: none;
        max-width: none;
        border-width: 1px;
      }
    }
  </style>
</head>
<body class="{{THEME_CLASS}}">
  <main class="page-shell">
    <section class="cad-title-block rough-target">
      <div>
        <span class="cad-cell-label">System / Project</span>
        <span class="cad-cell-val">{{PROJECT_NAME}}</span>
      </div>
      <div>
        <span class="cad-cell-label">Revision</span>
        <span class="cad-cell-val">v{{VERSION}}</span>
      </div>
      <div>
        <span class="cad-cell-label">Tier</span>
        <span class="cad-cell-val">Tier {{TIER}}</span>
      </div>
      <div>
        <span class="cad-cell-label">Document Title</span>
        <span class="cad-cell-val">{{TITLE}}</span>
      </div>
      <div>
        <span class="cad-cell-label">Theme</span>
        <span class="cad-cell-val">{{THEME_LABEL}}</span>
      </div>
      <div>
        <span class="cad-cell-label">Synced On</span>
        <span class="cad-cell-val">{{DATE}}</span>
      </div>
    </section>

    {{BODY_HTML}}
  </main>

  <script>
{{ROUGH_JS_INLINE}}
  </script>
  <script>
    (function () {
      window.__ROBERTA_ROUGH_DONE = false;
      function drawRoughFrames() {
        if (typeof window.rough === "undefined") {
          window.__ROBERTA_ROUGH_DONE = true;
          return;
        }
        var styles = getComputedStyle(document.body);
        var accent = (styles.getPropertyValue("--bp-accent") || "#00F3FF").trim();
        var borderCol = (styles.getPropertyValue("--bp-border") || "#409CC8").trim();
        var targets = document.querySelectorAll(".cad-title-block, .blueprint-figure, pre, table, blockquote");

        targets.forEach(function (el, idx) {
          el.classList.add("rough-target");
          var rect = el.getBoundingClientRect();
          if (!rect.width || !rect.height) return;

          var prev = el.querySelector(":scope > svg.rough-border-overlay");
          if (prev) prev.remove();

          var svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
          svg.setAttribute("class", "rough-border-overlay");
          svg.setAttribute("viewBox", "0 0 " + (rect.width + 8) + " " + (rect.height + 8));

          var rc = window.rough.svg(svg);
          var stroke = el.classList.contains("cad-title-block") ? accent : borderCol;
          var node = rc.rectangle(4, 4, rect.width, rect.height, {
            stroke: stroke,
            strokeWidth: el.classList.contains("cad-title-block") ? 1.8 : 1.4,
            roughness: 1.35,
            seed: 40 + idx,
          });
          svg.appendChild(node);
          el.appendChild(svg);
        });

        document.body.classList.add("rough-ready");
        window.__ROBERTA_ROUGH_DONE = true;
      }
      if (document.readyState === "loading") {
        document.addEventListener("DOMContentLoaded", drawRoughFrames);
      } else {
        drawRoughFrames();
      }
    })();
  </script>
</body>
</html>
