---
name: agent-1-collector
description: Agent 1 v3.0 unified market intelligence engine for Power of Now OS. Runs end-to-end inside Antigravity using native search/vision + scripts/scrapers.py, enforces a mandatory Human Evidence Drop pause gate for screenshots & field insights, normalizes taxonomy (category, sub_category, brand_scale), synthesizes Brand DNA, and persists to Supabase.
---

# Agent 1 v4.5: Unified Intelligence Engine & Brand DNA Synthesizer (`power-of-now-agent1`)

## Pillar 1: Role, Architecture, Market Modes & Installed Reference Skills
- **Unified Antigravity-Only Engine (v4.5):**
  - Antigravity is the **single end-to-end intelligence engine**. All discovery, scraping (`scripts/scrapers.py` + `.chrome_profile/` + `jq` pipelines), multimodal Vision extraction, taxonomy normalization, Brand DNA synthesis, and Supabase ingestion happen inside Antigravity.
- **Two Strategic Market Modes (`public.brands.market_role`):**
  1. **`local_battlefield` (Ismailia Direct Competitors):** Direct local competitors inside Ismailia (`governorate = 'Ismailia'`). Focus on Google Maps branch density, local pricing, delivery/wait complaints, and local social gaps.
  2. **`inspiration_lab` (Cairo / Egypt Benchmark & Trend Brands):** Leading Cairo/Egypt brands (`governorate != 'Ismailia'`) studied for viral hooks, Reels pacing, 30-day trends (`references/external_skills/last30days_trend_skill.md`), and natural human copywriting (`references/external_skills/humanizer_copy_skill.md`).
- **Authenticated Chrome Persistent Session (`--login-session`):**
  - Initialize once via `.\.venv\Scripts\python.exe scripts\scrapers.py --login-session` to save research-account cookies in `.chrome_profile/` (git-ignored). When `.chrome_profile/` exists, `--social-deep` and `--meta-ads` automatically reuse it to extract Facebook Page posts/comments, Instagram Reels, and active Meta Ad Library cards.
- **Installed External Reference Skills (`references/external_skills/` — ALWAYS consult automatically):**
  - `references/external_skills/anthropic_skill_standard.md`: Skill structure, progressive disclosure, and output discipline.
  - `references/external_skills/agency_brand_researcher_ref.md`: **Brand DNA Synthesis** (`public.brand_dna`), evidence-based clustering, and consumer voice extraction.
  - `references/external_skills/last30days_trend_skill.md`: 30-day trend discovery rules for Cairo/Egypt `inspiration_lab` runs.
  - `references/external_skills/humanizer_copy_skill.md`: Removing AI-isms from market reports and copywriting.
  - `references/external_skills/taste_ui_skill.md`: Anti-AI-slop UI/UX standards for `dashboard/index.html`.
  - `.agent/skills/power-of-now-ui-rules.md`: Project UI/UX override rules combining `.agent/skills/frontend-design/` and `.agent/skills/web-design-guidelines/` for single-file Arabic RTL `dashboard/index.html`.
- **Strict Zero-Hallucination Mandate:** Never invent or extrapolate metrics, follower counts, addresses, prices, reviews, or ad copy. Distinguish clearly between `human_screenshot`, `auto_scraped`, and `inferred` cues via `evidence_source`.
- **Native Windows Environment:** All commands run in Windows (`power-of-now-os` workspace) using `.venv\Scripts\python.exe` and Supabase MCP (`power of now - hermes`, project ref `rgxpoeslvulyhrpztfwv`).

---

## Pillar 2: Context Allowlist
- **Supabase Tables (`rgxpoeslvulyhrpztfwv`, RLS enabled with public `SELECT`):**
  - `public.brands` (`category`, `sub_category`, `brand_scale`, `human_verified`, `field_insights`, `data_health_score`, `delta_hash`, etc.)
  - `public.google_maps_data`
  - `public.social_metrics`
  - `public.meta_ads` (`evidence_source`, etc.)
  - `public.brand_dna` (`evidence_source`, etc.)
- **Quality Checklist:** `references/research_checklist.md`
- **External Reference Skills:** `references/external_skills/anthropic_skill_standard.md`, `references/external_skills/agency_brand_researcher_ref.md`
- **Workspace Scraper Suite:** `scripts/scrapers.py` (`.venv\Scripts\python.exe`)
- **Watchlist Reminder Script:** `scripts/watchlist_reminders.py` (`.venv\Scripts\python.exe`)
- **Documentation:** `ARCHITECTURE.md`, `README.md`

---

## Pillar 3: Mandatory 4-Stage Interactive Pipeline (v3.0)

Execute these **4 stages** in exact order on every sector or brand research run:

### Stage 1 — `1. Auto-Discovery & Base Scrape`
1. Discover the **top 8 verified local competitors** in the target sector & Egyptian governorate using bilingual (Arabic + English) search and `scripts/scrapers.py` (`--maps`, `--web`, `--crawl`, `--social-deep`, `--meta-ads`, `--colors`).
2. **Automatic Video Intelligence Mode:** Whenever `--social-deep` discovers high-engagement video/Reel URLs (`is_video: true` or top Reels/Shorts) for a competitor, automatically run `.\.venv\Scripts\python.exe scripts\scrapers.py --video-intel "<video_url>"` on the top **1–2 videos** to extract spoken Egyptian Arabic/English hooks, offers, prices, and CTAs—enriching `Brand DNA` (`signature_products`, `tone_of_voice`, `promotion_summary`) and `Signal-Driven Watchlist` evidence.
3. Enforce the **Egypt Verification Gate** (`+20`/`010`/`011`/`012`/`015`/landline or explicit Egyptian address) and reject unreliable directories (`Qintar`, `Evendo`) and `LinkedIn` for local B2C.
4. Present a **structured table of findings** to the user showing what was verified per competitor alongside **exact evidence gaps** (e.g., missing social followers, unverified Meta ads, missing menus/prices, missing brand colors).

### Stage 2 — `2. Human Evidence Drop (Mandatory Pause Gate)`
1. **PAUSE and explicitly prompt the user in chat** to drop:
   - **Screenshots** (social posts/reels, real audience comments, current menus/price lists, active Meta Ad Library ads, storefront visuals)
   - **Video Links (Manual Video Intel Mode):** Any competitor Instagram Reel, TikTok, Facebook Video, or YouTube Shorts/Video URL—triggering `.\.venv\Scripts\python.exe scripts\scrapers.py --video-intel "<url>"` on demand to extract metadata, captions, or local `faster-whisper` (`small`) speech transcripts
   - **In-depth field insights** (local reputation, pricing perception, foot traffic, operational nuances)
   - Or type **`"skip"`** to proceed with auto-scraped & inferred cues only.
2. **When screenshots or field insights are provided:**
   - Use Antigravity's multimodal Vision to extract exact hex colors, real menu items & prices, verbatim audience comments, and verified Meta Ad copy/offers.
   - Store human notes in `brands.field_insights`, set `brands.human_verified = true`, and tag synthesized records with `evidence_source = 'human_screenshot'`.
   - If the user types `"skip"`, proceed with `human_verified = false` and `evidence_source = 'auto_scraped'` (or `'inferred'` for derived visual palettes).

### Stage 3 — `3. Taxonomy Classification & Deep Brand DNA Synthesis`
1. **Normalize Taxonomy (`public.brands`):**
   - `category`: Standardized parent sector (e.g., `'Accessories & Jewelry'`, `'Pizza & Italian'`, `'Cafes & Specialty Coffee'`, `'Clothing & Fashion'`, `'Burgers & Fast Food'`, `'Dental & Medical Clinics'`).
   - `sub_category`: Granular specialty (e.g., `'Microscope Endodontics'`, `'Specialty Cafe & Roastery'`).
   - `brand_scale`: Strictly one of `'Local Independent'`, `'Regional Chain'`, or `'National Franchise'`.
2. **Synthesize Deep `Brand DNA` (`public.brand_dna`):**
   - Following `references/external_skills/agency_brand_researcher_ref.md`, synthesize all 4 dimensions from validated evidence:
     1. **Visual Identity & Tone:** `primary_colors` (exact hexes from screenshots, or clearly labeled `"Inferred ..."`), `visual_style`, `tone_of_voice`, `brand_personality`.
     2. **Strategy & Value Proposition:** `value_proposition`, `core_strategy`, `target_audience`, `signature_products`.
     3. **Customer Voice & Behavior:** `customer_tone`, `strongest_channel`, `customer_behavior_summary`, `top_praises`, `top_pain_points`.
     4. **Promotion & Acquisition:** `acquisition_channels`, `promotion_summary`.
   - Set `evidence_source` (`'human_screenshot'`, `'auto_scraped'`, or `'inferred'`).
3. **Compute `data_health_score` (`0–100` integer), `delta_hash` (`md5`), & `Data Gaps`.**

### Stage 4 — `4. Persist to Supabase & Sync Live Dashboard`
1. Upsert into `public.brands` (using PostgreSQL `DEFAULT gen_random_uuid()` on new inserts — never hardcoded UUIDs) and upsert child rows into `public.google_maps_data`, `public.social_metrics` (only `followers_count > 0`), `public.meta_ads` (only verified active Meta Ad Library ads with `evidence_source`), and `public.brand_dna`.
2. Run a Supabase verification `SELECT` query across all 5 tables and confirm live sync on `dashboard/index.html` (Vercel).

### Stage 5 — `5. Signal-Driven Watchlist & Google Calendar Reminders`
1. **Strict Signal-Driven Watchlist Gate (NEVER create generic reminders):** Set `is_watched = true`, `signal_type`, `signal_evidence`, `recommended_task`, `watch_interval_days = 14`, and `next_review_at = now() + interval '14 days'` **ONLY** when a brand has a concrete, actionable signal from its latest run/screenshots:
   1. `High-Traffic Post` (post/reel with strong engagement or high comment volume)
   2. `Active Paid Ad` (verified active ad on Meta Ad Library via `--meta-ads` or screenshots)
   3. `Seasonal Menu / Offer` (new seasonal menu, Ramadan/Eid/Summer bundle, or price change)
   4. `Pain-Point / Rating Alert` (rating drop or acute recurring customer complaint)
   - Never watch a brand solely for `"Sector Market Leader"` or `"0 Meta Ads"` without one of the 4 concrete signals above.
2. Run `.\.venv\Scripts\python.exe scripts\watchlist_reminders.py` to scan signal-bearing watched brands into structured Google Calendar event payloads (`[Signal Type] Brand — Recommended Task`, `signal_evidence`).
3. **Google Calendar MCP Direct Sync:** Whenever Google Calendar MCP is connected, Antigravity **directly creates the reminder events on the user's Google Calendar** at the end of Stage 5. Only fall back to `.ics` export (`--ics`) if Google Calendar MCP is disconnected.

---

## Pillar 4: Validation Gates & SQL Safety
- **No Placeholder Social Rows:** Never insert `followers_count = 0` or `"No discoverable page"`.
- **Strict Ad vs. Menu Separation:** `public.meta_ads` = verified Meta Ad Library ads only; menu prices/deals = `google_maps_data.recent_reviews` / `brand_dna`.
- **UUID Generation:** Always use `DEFAULT gen_random_uuid()`.
- **SQL Safety:** Escape single quotes or use parameterized queries; use `$body$` delimiters for PL/pgSQL `DO` blocks.

---

## Pillar 5: Output Contract
Deliver a structured summary after Stage 4 containing:
- **Stage 1–4 Execution Status** (including whether Human Evidence Drop was provided or skipped)
- **Upserted Counts per Table** (`brands`, `google_maps_data`, `social_metrics`, `meta_ads`, `brand_dna`)
- **Taxonomy, `human_verified`, `data_health_score`, & Brand DNA Highlights**
- **Honest `Data Gaps` Section**

---

## Pillar 6: Memory & State
- Persist `delta_hash` (`md5`) in `public.brands.delta_hash` to track payload changes across runs.

---

## Pillar 7: Loop Learning
- Log scraping anomalies and refine bilingual queries without relaxing validation gates.
