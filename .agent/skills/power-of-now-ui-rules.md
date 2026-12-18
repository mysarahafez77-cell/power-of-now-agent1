---
name: power-of-now-ui-rules
description: Project UI/UX override rules for Power of Now OS (dashboard/index.html and pon-hub/index.html). Combines frontend-design and web-design-guidelines with Soft Agency Neo-Brutalism, single-file HTML/CSS/JS, Arabic RTL, and 100% data resilience.
---

# Power of Now OS — UI/UX Project Override Rules

These project-level rules govern **Wing 2** (`frontend-design` + `web-design-guidelines`) for `dashboard/index.html` and `pon-hub/index.html`:

1. **Architecture & Stack Constraint:**
   - Keep `dashboard/index.html` and `pon-hub/index.html` as **pure single-file HTML/CSS/JS** apps (zero React, Next.js, Tailwind, Vite, or build steps).
   - Maintain full Arabic RTL (`dir="rtl"`, `lang="ar"`), logical CSS properties (`inset-inline-*`, `margin-inline-*`, `padding-inline-*`), and crisp Arabic/Latin font pairing (`Cairo` + `IBM Plex Mono`).

2. **Soft Agency Neo-Brutalism Design System:**
   - **Canvas & Card Surfaces:** Warm off-white/cream page canvas (`#FAF7F2` / `#F6F1E7`), crisp clean white (`#FFFFFF`) data cards for maximum legibility of dense Arabic tables, comments, and logs — **NO loud neon full-card backgrounds**.
   - **Borders & Offset Shadows:** Crisp dark borders (`2px solid #111111`) and subtle hard offset shadows (`4px 4px 0 #111111` on cards; `2px 2px 0 #111111` on compact badges/buttons).
   - **Strict Accent Discipline:** Reserve Neo-Brutalist accents — Mint (`#A7F3D0` / `#34D399`), Warm Yellow (`#FDE68A` / `#FBBF24`), Soft Lavender (`#DDD6FE` / `#A78BFA`), Coral (`#FECACA` / `#FB7185`) — strictly for status badges (`⚔️ الإسماعيلية`, `✅ PASS`, `0 إعلانات`), key KPI highlights, and primary CTA buttons.

3. **Lightweight Pure-CSS Interaction:**
   - Use **ultra-lightweight pure CSS only**: subtle button-press offset (`transform: translate(2px, 2px)`) and clean tab focus transitions (`150ms`), respecting `@media (prefers-reduced-motion: reduce)`.
   - Zero heavy JavaScript animations or per-row staggered delays on dense tables.

4. **100% Data Volume Resilience:**
   - Handle missing/empty fields with clean explicit empty states (never broken or vanishing cards).
   - Wrap large arrays/long Arabic text in bounded internal scroll containers or expand-more toggles, and enforce `min-width: 0` + `overflow-wrap: anywhere` on flex/grid children.
