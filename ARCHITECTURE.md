# Power of Now OS v2.2 — Architecture & Data Pipeline (`power-of-now-agent1`)

## 1. Platform Overview
**Power of Now OS** is an Egyptian market-intelligence and competitive research workspace powered by **Agent 1 (`agent-1-collector`)** running natively on **Windows + Antigravity**.

In **v2.2**, Agent 1 operates as a **2-Tool Pipeline**:
1. **Tool 1 — Perplexity Deep Research (`references/perplexity_prompt_template.md`):** Collects bilingual (Arabic + English) raw market intelligence and outputs a standardized `Perplexity Raw Intel JSON` payload.
2. **Tool 2 — Antigravity 4-Stage Processor & Brand DNA Synthesizer (`SKILL.md` + `scripts/scrapers.py`):** Receives the Perplexity JSON (or runs direct sector scraping), enforces strict zero-hallucination & Egypt validation gates, synthesizes a 4-part **Brand DNA Profile** (`public.brand_dna`), persists all 5 tables to Supabase (**`power of now - hermes`**, project ref `rgxpoeslvulyhrpztfwv`), and verifies live sync with `dashboard/index.html`.

> **Note:** `Agent 2` (`agent-2-strategist`) has been separated into its own dedicated repository: `power-of-now-agent2`.

---

## 2. Repository Structure

```text
power-of-now-os/
├── .gitignore                                        # Ignores .venv/, __pycache__/, .env, Playwright/log artifacts
├── ARCHITECTURE.md                                   # System architecture, 2-tool pipeline, 5-table schema, MCP setup
├── README.md                                         # Windows setup, 2-tool workflow, and verification guide
├── SKILL.md                                          # Agent 1 (4-Stage Processor & Brand DNA Synthesizer) spec
├── references/
│   ├── perplexity_prompt_template.md                 # Tool 1: Perplexity Master System Prompt & Raw Intel JSON Schema
│   ├── research_checklist.md                         # Zero-hallucination quality, Brand DNA, & Egypt checklist
│   └── external_skills/
│       ├── anthropic_skill_standard.md               # Installed ref: anthropics/skills (skill-creator/SKILL.md)
│       └── agency_brand_researcher_ref.md            # Installed ref: msitarzewski/agency-agents (Brand/Research)
├── scripts/
│   └── scrapers.py                                   # Native Windows scraping suite (Playwright, Crawl4AI, yt-dlp, MarkItDown)
├── dashboard/
│   └── index.html                                    # Live Arabic RTL dark-mode dashboard connected to Supabase
└── .venv/                                            # Local Windows Python 3.12 virtual environment (git-ignored)
```

### Role of Every File
| File / Directory | Role |
|---|---|
| `SKILL.md` | Defines Agent 1's mandatory 4-stage pipeline (`1. Receive` ➔ `2. Validate & Synthesize Brand DNA` ➔ `3. Update Database` ➔ `4. Update Dashboard`) and validation gates. |
| `references/perplexity_prompt_template.md` | Standardized Tool 1 Master System Prompt and Raw Intel JSON Schema (`meta`, `competitors`, `google_maps`, `social_media`, `meta_ads`, `raw_brand_cues`). |
| `references/research_checklist.md` | Operational checklist enforced during Stage 2 prior to every Supabase ingestion batch. |
| `references/external_skills/anthropic_skill_standard.md` | Local copy of `anthropics/skills` (`skill-creator/SKILL.md`) governing skill structure and progressive disclosure. |
| `references/external_skills/agency_brand_researcher_ref.md` | Local copy of `msitarzewski/agency-agents` (`design-brand-guardian.md`, `research-synthesist.md`, `design-ux-researcher.md`) governing Brand DNA synthesis. |
| `scripts/scrapers.py` | Native Windows Python scraper suite (`scrape_maps`, `fetch_website_contacts`, `scrape_web_crawl4ai`, `scrape_social_ytdlp`, `parse_document`, `compute_md5`) used for gap enrichment and delta hashing. |
| `dashboard/index.html` | Live Arabic RTL dark-mode market intelligence dashboard connected directly to Supabase (`rgxpoeslvulyhrpztfwv`) via REST + public `anon` key. |

---

## 3. End-to-End 2-Tool Data Pipeline

```text
┌────────────────────────────┐     ┌──────────────────────────────────────┐     ┌───────────────────────────────┐     ┌─────────────────────────┐
│ Tool 1: Perplexity         │ ──▶ │ Tool 2: Antigravity Agent 1          │ ──▶ │ Supabase (PostgreSQL 17 + RLS)│ ──▶ │ dashboard/index.html    │
│ Deep Research              │     │ 4-Stage Processor & Brand DNA        │     │ Project: rgxpoeslvulyhrpztfwv │     │ (Public SELECT via RLS) │
│                            │     │                                      │     │                               │     │                         │
│ • Bilingual AR/EN search   │     │ 1. Receive & md5 delta_hash          │     │ • public.brands               │     │ • Sector benchmarks     │
│ • Raw Intel JSON Schema    │     │ 2. Validate + scripts/scrapers.py    │     │ • public.google_maps_data     │     │ • Brand ratings/reviews │
│ • Maps/Social/Ads/Cues     │     │    + Synthesize Brand DNA (0-100)    │     │ • public.social_metrics       │     │ • Social & paid ads     │
│                            │     │ 3. Update Database (Upsert 5 tables) │     │ • public.meta_ads             │     │ • Honest Data Gaps      │
│                            │     │ 4. Update Dashboard (Live Sync)      │     │ • public.brand_dna            │     │                         │
└────────────────────────────┘     └──────────────────────────────────────┘     └───────────────────────────────┘     └─────────────────────────┘
```

---

## 4. Supabase Database Schema (`rgxpoeslvulyhrpztfwv`)

Row Level Security (`RLS`) is **enabled on all 5 tables** with `FOR SELECT USING (true)` public read policies (`anon` read-only; unauthorized public writes blocked).

| Table | Primary Key | Foreign Key | Key Columns | Data Rules |
|---|---|---|---|---|
| `public.brands` | `id` (`uuid`, `DEFAULT gen_random_uuid()`) | — | `brand_name` (`text`, unique), `category`, `governorate`, `city`, `website_url`, `whatsapp_number`, `price_tier`, `short_description`, `data_health_score` (`int4`), `delta_hash` (`text`), `last_updated` | Never hardcode sequential UUIDs; query existing `brand_name` before inserting. |
| `public.google_maps_data` | `id` (`bigint`, sequence) | `brand_id -> brands.id` | `branch_name`, `place_id`, `rating`, `reviews_count`, `address`, `phone`, `opening_hours` (`jsonb`), `google_maps_url`, `latitude`, `longitude`, `recent_reviews` (`jsonb`), `captured_at` | Stores exact rating, review count, location/contact details, verbatim customer quotes, and menu pricing/deals inside `recent_reviews`. |
| `public.social_metrics` | `id` (`bigint`, sequence) | `brand_id -> brands.id` | `platform`, `handle_or_url`, `followers_count` (`int4`), `engagement_rate`, `avg_likes`, `avg_comments`, `posting_frequency`, `content_pillars` (`jsonb`), `bio_summary`, `top_posts` (`jsonb`), `captured_at` | B2C focus (`Facebook`, `Instagram`, `TikTok`, `YouTube`). No `followers_count = 0` placeholders. No `LinkedIn` for local B2C retail/food/accessories. |
| `public.meta_ads` | `id` (`bigint`, sequence) | `brand_id -> brands.id` | `ad_id` (`text`, unique), `ad_library_url`, `headline`, `ad_text`, `media_type`, `cta`, `ad_angle`, `target_offer`, `is_active`, `started_at`, `captured_at` | Strictly verified active ads from `facebook.com/ads/library`. Zero rows if no active ads exist. |
| `public.brand_dna` | `id` (`uuid`, `DEFAULT gen_random_uuid()`) | `brand_id -> brands.id` (`UNIQUE`, `ON DELETE CASCADE`) | `primary_colors` (`jsonb`), `visual_style`, `tone_of_voice`, `brand_personality`, `value_proposition`, `core_strategy`, `target_audience`, `signature_products` (`jsonb`), `customer_tone`, `strongest_channel`, `customer_behavior_summary`, `top_praises` (`jsonb`), `top_pain_points` (`jsonb`), `acquisition_channels` (`jsonb`), `promotion_summary`, `synthesized_at` | Synthesized in Stage 2 following `references/external_skills/agency_brand_researcher_ref.md`. Grounded strictly in verified evidence. |

---

## 5. Required MCP Servers & Windows Dependencies

### Antigravity MCP Servers (`C:\Users\gaad\.gemini\config\mcp_config.json`)
- **Supabase MCP (`supabase`):** Connected to project **`power of now - hermes`** (ref: `rgxpoeslvulyhrpztfwv`, region `eu-west-1`). Used for schema inspection, SQL queries, and Agent 1 data ingestion.
- **GitHub MCP (`github`):** Configured via `npx -y @modelcontextprotocol/server-github` with `GITHUB_PERSONAL_ACCESS_TOKEN` (`repo` scope) for `power-of-now-agent1` and `power-of-now-agent2`.

### Native Windows Runtime & Python Dependencies
- **OS:** Windows 10/11 (PowerShell 5.1+ / Git for Windows)
- **Python:** Python `3.12.10` in native `.venv` (`.venv\Scripts\python.exe`)
- **Packages:** `playwright`, `beautifulsoup4`, `requests`, `crawl4ai`, `yt-dlp`, `markitdown`, `supabase`
- **Browser Binary:** Chromium installed via `playwright install chromium`
