# Roberta — Part P Implementation Plan: Readable Blueprint Duotone Renderer, Doodle Circles & Curved Ink Arrows

> **Status:** Completed & Verified  
> **Created:** 2026-12-23  
> **Project Tier:** Tier 2 (Full-Stack / CLI + Antigravity Plugin)  
> **Managed by:** Roberta SE Toolkit

---

## 1. Module Scope & Boundaries

### Owned by Part P (`c:\Workspace\Roberta`)
1. **100% Readable Blueprint Duotone Renderer (`engine/sketch_renderer.py`):**
   - Replace destructive Canny + binary dilation over typography inside `_screenshot_to_blueprint_wireframe()` (which currently hollows out and blurs small 10px–14px UI text) with **high-clarity Blueprint Duotone Luminance Mapping** (`INTER_LANCZOS4` resampling + crisp unsharp mask + blueprint color-ramp mapping):
     - Detects screenshot polarity (`mean_lum > 140` light themes vs. `<= 140` dark themes).
     - Maps dark-surface themes directly (`#0D213D` blueprint navy background $\rightarrow$ `#5EC8F2` blueprint accent mid-tones $\rightarrow$ `#F4FAFF` razor-sharp white typography, preserving native anti-aliasing on both white text and dark-text-on-bright-pill buttons).
     - Inverts luminance smoothly on light-mode UI captures so white cards/modals render onto deep blueprint navy (`#0E2442`) with razor-sharp white/cyan typography (`#F4FAFF`).
     - Blends a subtle `24px` faint drafting grid (`#193860`) only into background areas (`t < 0.25`) so foreground text stays effortless to read.
2. **Hand-Drawn Doodle Circles & Curved Ink Arrows (`engine/sketch_renderer.py`):**
   - Add `_sketch_doodle_circle()`: draws organic overlapping marker/pen oval loops (`~410°` sweep with slight natural tilt and gentle multi-pass wobble) around points of interest, clamped safely inside the browser wireframe bounds (with loose rounded-corner sketch framing for huge full-panel containers `> 72%` width & `> 60%` height).
   - Add `_sketch_curved_arrow()`: replaces straight margin arrows with natural curved quadratic-Bézier hand-sketched ink arrows pointing cleanly from numbered margin callouts (`①`, `②`, `③`) to the circled highlight.
   - Make `"doodle"` the default annotation style in `render_ui_sketch()` (preserving `"style": "rect"` opt-in for explicit rectangular callout JSONs).
3. **Verification & Release (`scripts/verify_roberta.py`, global sync, `v0.7.0`):**
   - Add **Check #18** in `scripts/verify_roberta.py` creating both a light-mode and dark-mode screenshot containing sharp text inside a mock panel, rendering via `render_ui_sketch()`, and asserting high text-contrast legibility + cyan doodle circle/arrow ink presence + `1920x1080` canvas integrity.
   - Re-run `manual --sync --pdf` on `Roberta` (`v0.7.0`), verify generated `step-XX.png` readability visually, sync globally (`scripts/install_global.ps1`), and run `18/18` + `100/100` production audit.

### Deferred to Immediate Follow-Up (`C:\Workspace\portfolio` — Part G)
- Right after Part P lands and syncs globally, execute **Part G** on `C:\Workspace\portfolio`:
  - Fix Step 03's highlight selector inside the open CV modal, add `"abstract"` and `"featured_in_readme": "hero"` (`step-01`) + `"highlight"` system workflow screenshots (`step-03` or `Systems Matrix`, `step-09` mocked contact, `step-11` mobile) inside `.se-context/manual-storyboard.json`.
  - Run `roberta_cli.py manual --sync --pdf` so `C:\Workspace\portfolio\README.md` embeds readable Blueprint-styled doodle-annotated screenshots of Tsakane's systems alongside its AST Connector Map and Full Book links (`USER_MANUAL.md` / `USER_MANUAL.pdf`).

---

## 2. Exact Files to Create / Modify

| Action | Path | Purpose |
| :--- | :--- | :--- |
| Modify | `engine/sketch_renderer.py` | Replace Canny text erosion with crisp Blueprint Duotone luminance renderer, subtle background grid, `_sketch_doodle_circle()`, and `_sketch_curved_arrow()` |
| Modify | `scripts/verify_roberta.py` | Add Check #18 validating text-contrast preservation on light/dark renders and doodle circle/arrow output (`18/18`) |
| Modify | `README.md`, `plugin.json`, `pyproject.toml`, `.se-context/*`, `docs/USER_MANUAL.*` | Dogfood readable captures on `Roberta` and release **`v0.7.0`** |

---

## 3. Applied Patterns & Guardrails
- **Typography-First Blueprint Fidelity:** Never run thick morphological edge dilation across text glyphs; keep luminance anti-aliasing intact using `INTER_LANCZOS4` and mild unsharp filtering.
- **Clamped Coordinate Safety:** Clamp doodle oval points strictly inside the wireframe canvas so large or edge-aligned DOM targets never spill across browser chrome.
- **Zero New Dependencies:** Pure OpenCV/NumPy/Pillow math only.

---

## 4. Verification Criteria
- [ ] Visually inspect re-rendered `step-01.png`–`step-03.png` to confirm every small character is sharp and readable while doodle circles/arrows clearly call out points of interest.
- [ ] `scripts/verify_roberta.py` passes **18/18 checks**.
- [ ] `roberta_cli.py audit --path . --prod` scores **100/100** (`PASS`).
- [ ] Global plugin synced and **`v0.7.0`** ready before executing Part G on `C:\Workspace\portfolio`.
