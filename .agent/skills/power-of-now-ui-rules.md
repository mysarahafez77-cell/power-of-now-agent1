---
name: power-of-now-ui-rules
description: Unified Dashboard UI/UX and RTL design override rules for Power of Now OS (dashboard/, pon-hub/, and pon-academy/). Enforces Soft Agency Neo-Brutalism under the 60-30-10 color rule, Modular Grid, Widget anatomy, RTL-mirrored F-Pattern, purpose-driven chart selection, strict folder isolation, and 100% data resilience.
---

# Power of Now OS — Unified Dashboard UI/UX & RTL Rules

These project-level rules govern **Wing 2** (`frontend-design` + `web-design-guidelines`) across all three isolated web interfaces: **`dashboard/`**, **`pon-hub/`**, and **`pon-academy/`**.

## 1. Architecture & Strict Folder Isolation
- **Three Fully Isolated Apps (Zero Cross-Coupling):**
  - `dashboard/` — Agent 1 Market Intelligence Dashboard (pure single-file HTML/CSS/JS).
  - `pon-hub/` — Founder's Master Project Hub (pure single-file HTML/CSS/JS + `hub-data.js`).
  - `pon-academy/` — Interactive Core Academy (standalone folder with separate HTML, CSS, and JS files reading dynamically from its own local `./academy-data.js` with zero cross-coupling).
- **Lightweight Stack Constraint:** Pure HTML/CSS/JS only (zero React, Next.js, Tailwind, Vite, or build steps).
- **Full Arabic RTL:** Always use `dir="rtl"`, `lang="ar"`, logical CSS properties (`inset-inline-*`, `margin-inline-*`, `padding-inline-*`), and crisp Arabic/Latin font pairing (`Cairo` + `IBM Plex Mono`).

## 2. Dashboard Engineering Principles (The 7 Core Rules)

1. **Dashboard Goal (Decision-First KPI Glance):**
   - Present a fast visual glance of the highest-signal KPIs and insights to drive quick decisions — never dump walls of text where a scannable metric, badge, or summary works better.

2. **Common Structure:**
   - **Side Navigation (`Navigation + Primary CTA`):** Clear section links plus one prominent primary action button (placed on the right side in RTL).
   - **Top Bar:** `Breadcrumbs` showing hierarchy + lightweight status/notifications/settings controls.
   - **Widgets Grid:** Main content canvas composed of modular, scannable data widgets.

3. **Modular Grid:**
   - Partition screens into balanced, responsive modular cards/boxes adapting smoothly across desktop (`1366px+`) and mobile (`390px`) with zero horizontal overflow (`scrollWidth <= innerWidth`).

4. **Widget Anatomy:**
   - Every data widget should follow a consistent 4-part structure:
     1. **Title + Icon** (clear Arabic label).
     2. **Filter or Customization control** (when applicable to the dataset).
     3. **Simplified visual/KPI summary** (the headline answer at a glance).
     4. **Clear action link/button** to open full details (`Centered Modal`, expanded drawer, or sub-view).

5. **Visual Hierarchy — RTL-Mirrored F-Pattern:**
   - Anchor top-priority KPIs, headlines, and primary decisions at the **top-right**, flow horizontally toward the left, then scan vertically down the **right edge**.

6. **Purpose-Driven Chart Selection:**
   - **Comparison:** `Column` / `Bar` / `Line` / `Circular Area`.
   - **Composition:** `Pie` / `Stacked Column` / `Tree Map` / `Heat Map` / `Waterfall`.
   - **Relationship:** `Scatter` / `Bubble` / `Network Diagram`.
   - **Distribution:** `Histogram` / `Scatter` / `Bell Curve`.
   - Always choose the chart matching the analytical question (zero decorative charts without evidence).

7. **60-30-10 Color Discipline:**
   - **Adopted Active Palette (`Soft Agency Neo-Brutalism` — Owner Approved `v1.1`):**
     - **60% Quiet Primary Canvas & Surfaces:** Warm off-white/cream page canvas (`#FAF7F2` / `#F6F1E7`) + clean crisp white data cards (`#FFFFFF`) for dense Arabic tables, comments, and logs — **NO loud neon full-card backgrounds**.
     - **30% Secondary Structure & Identity:** Ink (`#111111`) typography, crisp dark borders (`2px solid #111111`), and subtle hard offset shadows (`4px 4px 0 #111111` on cards; `2px 2px 0 #111111` on compact badges/buttons).
     - **10% Strict Accent Discipline:** Neo-Brutalist accents — Mint (`#A7F3D0` / `#34D399`), Warm Yellow (`#FDE68A` / `#FBBF24`), Soft Lavender (`#DDD6FE` / `#A78BFA`), Coral (`#FECACA` / `#FB7185`) — reserved strictly for status badges (`⚔️ الإسماعيلية`, `✅ PASS`, `0 إعلانات`), key KPI highlights, and primary CTA buttons.
   - **Documented Reference Palettes (available if the owner ever requests a theme switch):**
     - `Fog Grey` (60%) + `Ocean Teal` (30%) + `Coral #FF6A4D` (10%)
     - `Butter Cream` (60%) + `Plum` (30%) + `Spring Green #22C55E` (10%)
     - `Ink Navy` (60%) + `Mint` (30%) + `Hot Pink #FF3D8B` (10%)

## 3. Lightweight Pure-CSS Interaction
- Use **ultra-lightweight pure CSS only**: subtle button-press offset (`transform: translate(2px, 2px)`) and smooth focus/tab/modal transitions (`150ms`), respecting `@media (prefers-reduced-motion: reduce)`.
- Zero heavy JavaScript animations or per-row staggered delays on dense tables.

## 4. 100% Data Volume Resilience & Arabic Clarity
- Handle missing/empty fields with clean explicit Arabic empty states (never raw English tokens like `unknown` or vanishing cards).
- Wrap large arrays/long Arabic text in bounded internal scroll containers or expand-more toggles, and enforce `min-width: 0` + `overflow-wrap: anywhere` on flex/grid children.

## 5. Design & Palette Library & Anti-Repetition Rule (`T28`)
- **Central Catalog:** `pon-hub/design-library.json` holds the curated agency library (`7` Design Presets, `13` WCAG-verified `60-30-10` Palettes across `Light`/`Warm`/`Dark`, and `6` Arabic RTL + EN Font Bundles), browsable inside `pon-hub/` Tab 6.
- **Anti-Repetition Mandate:** Before designing any new client dashboard, website, or landing page, inspect `used_in` and `last_used_at` inside `pon-hub/design-library.json`. **NEVER repeat the same Preset or Palette across two consecutive projects** unless the owner explicitly requests it.
- **Usage Tracking:** After shipping any new project, record its name in `used_in` and update `last_used_at` inside `pon-hub/design-library.json` so future runs rotate styles cleanly.
