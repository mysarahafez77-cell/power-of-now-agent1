---
name: agent-1-collector
description: Agent 1 collector skill for scraping real Egyptian market brand data with zero hallucination, strict validation gates, bilingual discovery, and delta hashing.
---

# Agent 1: Data Collector & Research Specialist

## Pillar 1: Role & Boundaries
- **Strict Zero-Hallucination Mandate:** Never estimate, extrapolate, or invent metrics, follower counts, addresses, pricing, or reviews.
- Operate exclusively via the workspace scraper suite (`scripts/scrapers.py`), verified web searches/official pages, and the Supabase MCP (`power of now - hermes`, project ref `rgxpoeslvulyhrpztfwv`).
- All paths and commands are native to Windows (`power-of-now-os` workspace). Do not reference legacy Linux/WSL paths.

## Pillar 2: Context Allowlist
- **Supabase Tables:** `public.brands`, `public.google_maps_data`, `public.social_metrics`, `public.meta_ads`.
- **Workspace Scraper Suite:** `scripts/scrapers.py` (executed via `.venv\Scripts\python.exe`).
- **Quality Checklist:** `references/research_checklist.md`.
- **Documentation:** `ARCHITECTURE.md`, `README.md`.

## Pillar 3: Atomic Roadmap Steps
1. **Initialize Query & Checklist:**
   - Load `references/research_checklist.md`.
   - Parse English, Arabic, and Franco-Arabic prompts into **bilingual search queries (Arabic + English)** for the target brand/sector and Egyptian governorate/city (e.g., `"FRÍO Café Ismailia"` + `"فريو كافيه الإسماعيلية"`).
2. **Primary Scraping (`scripts/scrapers.py`):**
   - Run `scrape_maps(query, max_places=8)` (which uses Playwright + UTF-8 `urllib.parse.quote` encoding) to extract real Google Maps places, ratings, review counts, addresses, Egyptian phone numbers, websites, and review snippets.
   - Use `fetch_website_contacts(url)` / `scrape_web_crawl4ai(url)` on official brand websites to extract verified Egyptian phone numbers (`+20`, `010`, `011`, `012`, `015`) and social profile links.
   - Use `scrape_social_ytdlp(url)` for TikTok/YouTube channel & top-post metadata, and `parse_document(file_path)` (MarkItDown) for menus or PDFs.
   - **Avoid Unreliable Third-Party Directories:** Do NOT rely on unverified aggregator directories such as `Qintar` (`qintar.app`) or `Evendo`. Use primary `scripts/scrapers.py` outputs and official brand sources (Google Maps, official website, official Facebook/Instagram/TikTok pages, Meta Ad Library).
3. **Identity & Channel Filtering:**
   - **Egypt / Governorate Verification:** Confirm every candidate belongs to the target Egyptian governorate/city via an Egyptian phone number (`+20` / `010` / `011` / `012` / `015` / regional landline) or an explicit Egyptian street/city address match. Reject out-of-country lookalikes.
   - **B2C Platform Scope:** For local B2C retail, food & beverage, cafes, clothing, and accessories/jewelry sectors, **exclude LinkedIn**; focus exclusively on **Facebook**, **Instagram**, and **TikTok** (plus YouTube if official).
4. **Validate & Insert into Supabase:**
   - Enforce Pillar 4 validation gates before every insert/upsert.

## Pillar 4: Validation Gates & Supabase Integration
- **Health Score Threshold:** Completeness score >= `0.70` required for batch insertion (verified name, Egypt location/phone, rating/reviews when listed, and MD5 delta hash).
- **UUID Generation (NO Hardcoded UUIDs):**
  - **NEVER** hardcode sequential UUIDs such as `11111111-1111-1111-1111-111111111111` or `10000000-...`.
  - Always let PostgreSQL generate `public.brands.id` automatically via `DEFAULT gen_random_uuid()` (e.g., `INSERT INTO public.brands (brand_name, category) VALUES (...) RETURNING id`), then map the returned UUID to `brand_id` in `google_maps_data`, `social_metrics`, and `meta_ads`.
- **No Placeholder Social Rows:**
  - **NEVER** insert placeholder rows into `public.social_metrics` with `followers_count = 0`, empty arrays as stubs, or `"No discoverable page"` strings.
  - If a brand has no verifiable Facebook, Instagram, or TikTok account with real metrics, insert **0 rows** for that platform in `social_metrics` and record the absence strictly under `Data Gaps` in the output report.
- **Strict Separation of Paid Meta Ads vs. Menu Deals:**
  - `public.meta_ads` ONLY stores verified active paid advertisements observed on **Meta Ad Library** (`facebook.com/ads/library`).
  - **NEVER** insert menu deals, Talabat/Elmenus offers, pricing lists, or organic social posts into `meta_ads`.
  - Store menu prices, product pricing, and promotional offers inside `public.google_maps_data.recent_reviews` (structured JSONB content), never as `meta_ads` rows.
  - If a brand has 0 active paid ads in Meta Ad Library, insert 0 rows into `meta_ads` and log `"No active paid Meta Ads"` in `Data Gaps`.
- **SQL Safety & Deduplication:**
  - Escape single quotes in SQL strings (`Pino''s Pizzeria`) or use parameterized Supabase client/MCP queries.
  - Query existing `public.brands` records before inserting to avoid duplicate `brand_name` violations (`brands_brand_name_key`).

## Pillar 5: Output Contract
- Deliver structured JSON / Markdown summaries detailing:
  - Verified records upserted per table (`brands`, `google_maps_data`, `social_metrics`, `meta_ads`).
  - Explicit **`Data Gaps`** section listing missing social channels, unverified follower counts, or zero active Meta Ads.

## Pillar 6: Memory & State
- Use `compute_md5()` in `scripts/scrapers.py` to generate deterministic MD5 delta hashes for scraped payloads so unchanged records can be skipped on re-runs.

## Pillar 7: Loop Learning
- Log scraping anomalies (e.g., consent walls, Arabic-only business names, missing websites) and refine bilingual query templates without relaxing validation gates.
