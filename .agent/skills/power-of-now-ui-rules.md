---
name: power-of-now-ui-rules
description: Project UI/UX override rules for Power of Now OS (dashboard/index.html). Combines frontend-design and web-design-guidelines with strict single-file, Arabic RTL, and performance constraints.
---

# Power of Now OS — UI/UX Project Override Rules

These project-level rules override generic frontend defaults for `Power of Now OS` (`dashboard/index.html`):

1. **Skill Composition:**
   - Use **`frontend-design`** (`.agent/skills/frontend-design/SKILL.md`) for visual hierarchy, typography, spacing, polish, and subtle staggered reveals.
   - Use **`web-design-guidelines`** (`.agent/skills/web-design-guidelines/SKILL.md`) for GPU-composited transitions only (`transform` / `opacity`, `150ms–250ms` duration) and strict `@media (prefers-reduced-motion: reduce)` support.

2. **Architecture & Stack Constraint:**
   - Strictly keep `dashboard/index.html` as a **pure single-file HTML/CSS/JS** application.
   - **Zero** React, Next.js, Tailwind, Vite, or external JS/CSS build steps.

3. **Arabic RTL & Typography:**
   - Maintain full Arabic RTL (`dir="rtl"`, `lang="ar"`) layout, logical CSS properties (`inset-inline-*`, `margin-inline-*`, `padding-inline-*`), and crisp Arabic/Latin font pairing.

4. **Performance & Motion Discipline:**
   - **Zero heavy animations on large data tables** (no per-row staggered delays, no layout-thrashing `width`/`height`/`top`/`left` transitions on table rows).
   - Use subtle **KPI count-up** and **Live Pulse** effects specifically for **Hunter Mode** and **Client Pitch Mode**, respecting `prefers-reduced-motion: reduce`.
