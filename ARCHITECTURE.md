# Power of Now OS v3.0 — Architecture & Data Pipeline (`power-of-now-agent1`)

## 1. Platform Overview
**Power of Now OS v3.0** is an Egyptian market-intelligence and competitive research engine powered by **Agent 1 (`agent-1-collector`)** running **end-to-end inside Antigravity** on Windows (no external Perplexity split).

Agent 1 combines Antigravity's native search & multimodal Vision capabilities with `scripts/scrapers.py`, enforces a mandatory **Human Evidence Drop Gate** (for screenshots of content, audience comments, menus/prices, Meta ads, and field insights), normalizes market taxonomy (`category`, `sub_category`, `brand_scale`), synthesizes 4-part **Brand DNA Profiles**, and persists all 5 tables to Supabase (**`power of now - hermes`**, project ref `rgxpoeslvulyhrpztfwv`).

> **Note:** `Agent 2` (`agent-2-strategist`) is maintained in its independent repository: `power-of-now-agent2`.

---

## 2. Repository Structure

```text
power-of-now-os/
├── .gitignore                                        # Ignores .venv/, __pycache__/, .env, Playwright/log artifacts
├── ARCHITECTURE.md                                   # System architecture, v3.0 4-stage pipeline, 5-table schema
├── README.md                                         # Windows setup, v3.0 interactive workflow, verification guide
├── SKILL.md                                          # Agent 1 v3.0 unified intelligence engine & Brand DNA spec
├── references/
│   ├── research_checklist.md                         # Zero-hallucination, Human Evidence Drop, & taxonomy checklist
│   └── external_skills/
│       ├── anthropic_skill_standard.md               # Installed ref: anthropics/skills (skill-creator/SKILL.md)
│       ├── agency_brand_researcher_ref.md            # Installed ref: msitarzewski/agency-agents (Brand/Research)
│       ├── taste_ui_skill.md                         # Installed ref: Leonxlnx/taste-skill (Anti-AI-slop UI/UX)
│       ├── last30days_trend_skill.md                 # Installed ref: mvanhorn/last30days-skill (30-day trends)
│       └── humanizer_copy_skill.md                   # Installed ref: blader/humanizer (Natural human copywriting)
├── scripts/
│   ├── scrapers.py                                   # Native Windows scraping suite (Playwright, Crawl4AI, yt-dlp, MarkItDown)
│   └── watchlist_reminders.py                        # Watchlist scanner -> Google Calendar JSON payloads & .ics exporter
├── dashboard/
│   └── index.html                                    # Live Arabic RTL dark-mode dashboard connected to Supabase
└── .venv/                                            # Local Windows Python 3.12 virtual environment (git-ignored)
```

---

## 3. End-to-End 4-Stage Interactive Pipeline (v3.0)

```text
┌───────────────────────────┐     ┌──────────────────────────────┐     ┌───────────────────────────────┐     ┌─────────────────────────┐
│ 1. Auto-Discovery &       │ ──▶ │ 2. Human Evidence Drop       │ ──▶ │ 3. Taxonomy & Deep Brand DNA  │ ──▶ │ 4. Supabase & Live      │
│    Base Scrape            │     │    (Mandatory Pause Gate)    │     │    Synthesis                  │     │    Dashboard Sync       │
│                           │     │                              │     │                               │     │                         │
│ • Top 8 local competitors │     │ • Pause & prompt for:        │     │ • Standardized category       │     │ • Upsert 5 tables (RLS) │
│ • Bilingual AR/EN search  │     │   - Screenshots (Vision)     │     │ • sub_category & brand_scale  │     │ • Verify SQL counts     │
│ • scripts/scrapers.py     │     │   - Menus, comments, ads     │     │ • human_verified &            │     │ • Live Vercel dashboard │
│ • Present findings & gaps │     │   - Field insights (or skip) │     │   evidence_source provenance  │     │   (dashboard/index.html)│
└───────────────────────────┘     └──────────────────────────────┘     └───────────────────────────────┘     └─────────────────────────┘
```

---

## 4. Supabase Database Schema (`rgxpoeslvulyhrpztfwv`)

Row Level Security (`RLS`) is **enabled on all 5 tables** with `FOR SELECT USING (true)` public read policies.

| Table | Primary Key | Foreign Key | Key Columns | Data Rules |
|---|---|---|---|---|
| `public.brands` | `id` (`uuid`, `DEFAULT gen_random_uuid()`) | — | `brand_name` (`text`, unique), `market_role` (`local_battlefield` / `inspiration_lab`), `category` (standardized parent), `sub_category`, `brand_scale` (`Local Independent` / `Regional Chain` / `National Franchise`), `governorate`, `city`, `website_url`, `whatsapp_number`, `price_tier`, `short_description`, `human_verified` (`bool`), `field_insights` (`text`), `is_watched` (`bool`), `signal_type`, `signal_evidence`, `recommended_task`, `watch_interval_days` (`int4`), `next_review_at` (`timestamptz`), `watch_triggers` (`jsonb`), `data_health_score` (`int4`), `delta_hash` (`text`), `last_updated` | Never hardcode sequential UUIDs; query existing `brand_name` before inserting. |
| `public.google_maps_data` | `id` (`bigint`, sequence) | `brand_id -> brands.id` | `branch_name`, `place_id`, `rating`, `reviews_count`, `address`, `phone`, `opening_hours` (`jsonb`), `google_maps_url`, `latitude`, `longitude`, `recent_reviews` (`jsonb`), `captured_at` | Supports multi-branch records; stores verbatim quotes and menu prices in `recent_reviews`. |
| `public.social_metrics` | `id` (`bigint`, sequence) | `brand_id -> brands.id` | `platform`, `handle_or_url`, `followers_count` (`int4`), `engagement_rate`, `avg_likes`, `avg_comments`, `posting_frequency`, `content_pillars` (`jsonb`), `bio_summary`, `top_posts` (`jsonb`), `recent_posts` (`jsonb`), `hook_patterns` (`jsonb`), `media_mix` (`jsonb`), `captured_at` | B2C focus (`Facebook`, `Instagram`, `TikTok`, `YouTube`). No `followers_count = 0` placeholders. No `LinkedIn` for local B2C. |
| `public.meta_ads` | `id` (`bigint`, sequence) | `brand_id -> brands.id` | `ad_id` (`text`, unique), `ad_library_url`, `headline`, `ad_text`, `media_type`, `cta`, `ad_angle`, `target_offer`, `is_active`, `started_at`, `evidence_source`, `captured_at` | Strictly verified active ads from Meta Ad Library or human screenshots. Zero rows if no active ads exist. |
| `public.brand_dna` | `id` (`uuid`, `DEFAULT gen_random_uuid()`) | `brand_id -> brands.id` (`UNIQUE`, `ON DELETE CASCADE`) | `primary_colors` (`jsonb`), `visual_style`, `tone_of_voice`, `brand_personality`, `value_proposition`, `core_strategy`, `target_audience`, `signature_products` (`jsonb`), `customer_tone`, `strongest_channel`, `customer_behavior_summary`, `top_praises` (`jsonb`), `top_pain_points` (`jsonb`), `acquisition_channels` (`jsonb`), `promotion_summary`, `evidence_source`, `synthesized_at` | Synthesized in Stage 3 following `references/external_skills/agency_brand_researcher_ref.md`. |

---

## 5. Required MCP Servers & Windows Dependencies

- **Supabase MCP (`supabase`):** Connected to `power of now - hermes` (`rgxpoeslvulyhrpztfwv`).
- **GitHub MCP (`github`):** Connected for `power-of-now-agent1`, `power-of-now-agent2`, and `power-of-now-dashboard`.
- **Native Windows Runtime:** Python `3.12.10` in `.venv` (`playwright`, `beautifulsoup4`, `requests`, `crawl4ai`, `yt-dlp`, `markitdown`, `supabase` + Chromium).
