# Power of Now OS — Permanent Agent Rules (`AGENTS.md`)

## Mandatory Trigger: `RUN AGENT 1 <URL(s) or Brand Name>`

Whenever the user types:
`RUN AGENT 1 <URL(s) or Brand Name>` *(optionally followed by `| <Governorate> | <Category>`)*

Supporting **Facebook**, **Instagram**, and/or **TikTok** links (single URL, comma-separated URLs, or just a Brand Name), you **MUST** automatically execute the full **Multi-Platform Deep Scraper v5.0** pipeline (`scripts/deep_scraper_v5.py` via `scripts/scrapers.py`) with **ALL** capabilities enabled — never skip any step:

1. **Cross-Platform Discovery & Classification:**
   - Accept any Facebook, Instagram, or TikTok URL (or multiple comma-separated URLs, or a Brand Name).
   - If only one platform URL is provided, automatically discover the brand's official **Facebook**, **Instagram**, and **TikTok** handles from Bio/About/Website/search before scraping.
   - Auto-detect `governorate` and `category` if not specified, and strictly set `market_role = 'local_battlefield'` **ONLY** when `governorate == 'Ismailia'`, otherwise `'inspiration_lab'`.

2. **Facebook Deep Scrape:**
   - GraphQL + DOM scrape (`/about_contact_and_basic_info`, `/about_profile_transparency`, `/reviews`, Posts, Reels with real views, Raw Comments sample).

3. **Instagram Deep Scrape:**
   - Capture handle, `followers_count`, bio/CTA, external links, recent Posts & Reels (views, likes, comments, captions/hooks), and store in `brand_dna.audience_proof.followers_breakdown.Instagram` + `brand_dna.marketing_engine`.

4. **TikTok Deep Scrape:**
   - Capture handle, `followers_count`, total likes, bio/CTA, recent Videos (views, likes, comments, captions/hooks), and store in `brand_dna.audience_proof.followers_breakdown.TikTok` + `brand_dna.marketing_engine`.

5. **Vision/OCR + Meta Ad Library + Google Maps:**
   - Run Gemini Vision/OCR on header/cover + post screenshots (`visual_dna` + `cover_hero_message`).
   - Extract exact Facebook `page_id` and query Meta Ad Library via `view_all_page_id` (`active_ads_count`, `longest_running_ad_days`, cleaned `ad_text`, `cta`, `media_type`, `started_at`).
   - Run Google Maps lookup (`rating`, `reviews_count`, `address`, `phone`, `google_maps_url`).

6. **Supabase Upsert & Dashboard Sync:**
   - Run `.\.venv\Scripts\python.exe scripts\scrapers.py --url "<URLS>" --name "<BRAND_NAME>" --governorate "<GOV_OR_AUTO>" --category "<CAT_OR_AUTO>" --save-db --dump-json`.
   - Upsert cleanly into all Supabase tables (`brands`, `social_metrics`, `meta_ads`, `google_maps_data`, `brand_dna`, `brand_snapshots`, `market_events`).

7. **Verification Summary:**
   - Query Supabase to confirm persistence and return a compact 1-table summary with:
     `FB Followers` | `IG Followers` | `TikTok Followers` | `Active Ads` | `Longest Ad Days` | `Google Rating` | `Top Video/Reel Views` | `Governorate / Role`
     confirming the brand is live on `dashboard/index.html`.
