# Power of Now OS — Architecture & Data Pipeline (`power-of-now-agent1`)

## 1. Platform Overview
**Power of Now OS** is an Egyptian market-intelligence and competitive research workspace powered by **Agent 1 (`agent-1-collector`)** running natively on **Windows + Antigravity** (permanently migrated from Ubuntu/Hermes).

All discovery, scraping, validation, and database ingestion flows run locally on Windows and persist structured records in the Supabase PostgreSQL database (**`power of now - hermes`**, project ref `rgxpoeslvulyhrpztfwv`).

---

## 2. Repository Structure

```text
power-of-now-os/
├── .gitignore                        # Ignores .venv/, __pycache__/, .env, Playwright/log artifacts
├── ARCHITECTURE.md                   # System architecture, pipeline, schema, and MCP setup
├── README.md                         # Windows setup, usage, and verification guide
├── SKILL.md                          # Agent 1 (agent-1-collector) 7-pillar operational spec
├── agent-2-strategist/
│   └── SKILL.md                      # Agent 2 (agent-2-strategist) dashboard-bounded analyst spec
├── references/
│   └── research_checklist.md         # Zero-hallucination quality & Egypt verification checklist
├── scripts/
│   └── scrapers.py                   # Native Windows scraping suite (Playwright, Crawl4AI, yt-dlp, MarkItDown)
├── dashboard/
│   └── index.html                    # Live Arabic RTL dark-mode dashboard connected to Supabase
└── .venv/                            # Local Windows Python 3.12 virtual environment (git-ignored)
```

### Role of Every File
| File / Directory | Role |
|---|---|
| `SKILL.md` | Defines the 7-pillar Agent 1 protocol: zero-hallucination mandate, bilingual Arabic+English search rules, Egypt/Governorate verification, Supabase validation gates, and output contract. |
| `agent-2-strategist/SKILL.md` | Defines Agent 2 (`agent-2-strategist`): strictly dashboard-bounded strategic synthesis in Egyptian Arabic over the 4 Supabase tables. |
| `references/research_checklist.md` | Operational checklist enforced prior to every Supabase ingestion batch (identity, ratings, verbatim reviews, pricing placement, B2C social channels, Meta Ad Library rules, UUID generation). |
| `scripts/scrapers.py` | Native Windows Python scraper suite supporting UTF-8 percent-encoded Google Maps queries (`scrape_maps`), Egyptian phone & B2C social link extraction (`fetch_website_contacts`), Crawl4AI (`scrape_web_crawl4ai`), `yt-dlp` (`scrape_social_ytdlp`), MarkItDown (`parse_document`), and MD5 delta hashing (`compute_md5`). |
| `dashboard/index.html` | Live Arabic RTL dark-mode market intelligence dashboard connected directly to Supabase (`rgxpoeslvulyhrpztfwv`) via REST + public `anon` key, rendering all 40 brands, 5 sectors, ratings, social coverage, verified Meta Ads, and honest Data Gaps. |
| `.gitignore` | Prevents committing the Windows `.venv/`, caches, logs, and local `.env` secrets to GitHub. |
| `ARCHITECTURE.md` & `README.md` | Self-contained onboarding, architecture, database schema, and operational documentation. |

---

## 3. End-to-End Data Pipeline

```text
┌────────────────────────┐     ┌──────────────────────────────┐     ┌───────────────────────────────┐     ┌─────────────────────────┐
│  scripts/scrapers.py   │ ──▶ │  Agent 1 (agent-1-collector) │ ──▶ │   Supabase (PostgreSQL 17)    │ ──▶ │  dashboard/index.html   │
│                        │     │                              │     │   Project: rgxpoeslvulyhrpztfwv│     │  (via Supabase client)  │
│ • Playwright Maps      │     │ • Bilingual AR/EN queries    │     │ • public.brands               │     │                         │
│ • Requests + BS4       │     │ • Egypt phone/city gate      │     │ • public.google_maps_data     │     │ • Sector benchmarks     │
│ • Crawl4AI / yt-dlp    │     │ • Health score >= 0.70       │     │ • public.social_metrics       │     │ • Brand ratings/reviews │
│ • MarkItDown + MD5     │     │ • Zero-hallucination gates   │     │ • public.meta_ads             │     │ • Social & paid ads     │
└────────────────────────┘     └──────────────────────────────┘     └───────────────────────────────┘     └─────────────────────────┘
```

1. **Extraction (`scripts/scrapers.py`):** Collects raw Google Maps listings (UTF-8 `urllib.parse.quote`, `max_places <= 8`), official website contacts (`+20`/`010`/`011`/`012`/`015`), social metadata (`Facebook`, `Instagram`, `TikTok`, `YouTube`), and document text. Computes MD5 delta hashes to detect changes.
2. **Validation (`Agent 1` / `SKILL.md` + `references/research_checklist.md`):**
   - Verifies Egyptian identity via phone prefix or explicit city/governorate match.
   - Excludes `LinkedIn` for local B2C retail/food/accessories sectors and rejects unreliable third-party directories (`Qintar`, `Evendo`).
   - Enforces zero placeholder rows (`followers_count = 0` or `"No discoverable page"` are never inserted; missing channels go to `Data Gaps`).
   - Separates paid Meta Ad Library ads (`public.meta_ads`) from menu pricing/deals (`public.google_maps_data.recent_reviews`).
3. **Persistence (`Supabase`):** Inserts brands using PostgreSQL `DEFAULT gen_random_uuid()` (never hardcoded sequential UUIDs) and maps child rows via `brand_id`.
4. **Presentation (`dashboard/index.html`):** Reads normalized sector intelligence from Supabase tables for competitive analysis.

---

## 4. Supabase Database Schema (`rgxpoeslvulyhrpztfwv`)

| Table | Primary Key | Foreign Key | Key Columns | Data Rules |
|---|---|---|---|---|
| `public.brands` | `id` (`uuid`, `DEFAULT gen_random_uuid()`) | — | `brand_name` (`text`, unique), `category` (`text`), `last_updated` (`timestamptz`) | Never hardcode sequential UUIDs; query existing `brand_name` before inserting. |
| `public.google_maps_data` | `id` (`bigint`, sequence) | `brand_id -> brands.id` | `branch_name` (`text`), `rating` (`numeric`), `reviews_count` (`int4`), `recent_reviews` (`jsonb`), `captured_at` (`timestamptz`) | Stores exact rating, review count, verbatim customer quotes, and menu pricing/deals inside `recent_reviews`. |
| `public.social_metrics` | `id` (`bigint`, sequence) | `brand_id -> brands.id` | `platform` (`text`), `followers_count` (`int4`), `top_posts` (`jsonb`), `captured_at` (`timestamptz`) | B2C focus (`Facebook`, `Instagram`, `TikTok`, `YouTube`). No `followers_count = 0` placeholders. No `LinkedIn` for local B2C retail/food/accessories. |
| `public.meta_ads` | `id` (`bigint`, sequence) | `brand_id -> brands.id` | `ad_id` (`text`, unique), `ad_text` (`text`), `headline` (`text`), `media_type` (`text`), `cta` (`text`), `is_active` (`bool`), `captured_at` (`timestamptz`) | Strictly verified active ads from `facebook.com/ads/library`. Zero rows if no active ads exist. |

---

## 5. Required MCP Servers & Windows Dependencies

### Antigravity MCP Servers (`C:\Users\gaad\.gemini\config\mcp_config.json`)
- **Supabase MCP (`supabase`):** Connected to project **`power of now - hermes`** (ref: `rgxpoeslvulyhrpztfwv`, region `eu-west-1`). Used for schema inspection, SQL queries, and Agent 1 data ingestion.
- **GitHub MCP (`github`):** Configured via `npx -y @modelcontextprotocol/server-github` with `GITHUB_PERSONAL_ACCESS_TOKEN` (`repo` scope) for repository `power-of-now-agent1`.

### Native Windows Runtime & Python Dependencies
- **OS:** Windows 10/11 (PowerShell 5.1+ / Git for Windows)
- **Python:** Python `3.12.10` in native `.venv` (`.venv\Scripts\python.exe`)
- **Packages:** `playwright`, `beautifulsoup4`, `requests`, `crawl4ai`, `yt-dlp`, `markitdown`, `supabase`
- **Browser Binary:** Chromium installed via `playwright install chromium`
