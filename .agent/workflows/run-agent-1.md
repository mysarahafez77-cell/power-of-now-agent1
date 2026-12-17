---
description: Execute the full Multi-Platform Deep Scraper v5.0 pipeline (FB + IG + TikTok + Vision + Meta Ads + Google Maps + Supabase) when prompted with RUN AGENT 1.
---

# Workflow: `RUN AGENT 1`

**Trigger:** `RUN AGENT 1 <URL(s) or Brand Name>` *(optional: `| <Governorate> | <Category>`)*

## Steps

1. **Parse Input & Discover Cross-Platform URLs:**
   - Extract any Facebook, Instagram, and/or TikTok URLs from the prompt (or discover them via `search_web` / Facebook search if only a Brand Name is given).
   - If `Governorate` or `Category` is omitted, pass `auto` so `deep_scraper_v5.py` auto-detects them.

2. **Run Multi-Platform Deep Scraper v5.0:**
   ```powershell
   .\.venv\Scripts\python.exe scripts\scrapers.py --url "<COMMA_SEPARATED_URLS>" --name "<BRAND_NAME>" --governorate "<GOV_OR_AUTO>" --category "<CAT_OR_AUTO>" --save-db --dump-json
   ```
   - Automatically executes:
     - Facebook GraphQL + DOM (`/about_contact_and_basic_info`, `/about_profile_transparency`, `/reviews`, Posts, Reels, Raw Comments)
     - Instagram Deep Scrape (`followers_count`, bio, Posts & Reels)
     - TikTok Deep Scrape (`followers_count`, total likes, bio, Videos)
     - Gemini Vision/OCR (`01_header_cover.png` + up to 3 post screenshots -> `visual_dna`, `cover_hero_message`, `core_products_pricing`)
     - Meta Ad Library (`view_all_page_id` -> `active_ads_count`, `longest_running_ad_days`, cleaned `ad_text`, `cta`, `media_type`, `started_at`)
     - Google Maps lookup (`rating`, `reviews_count`, `address`, `phone`, `google_maps_url`)
     - Strict `market_role` rule: `Ismailia` -> `local_battlefield`, all others -> `inspiration_lab`
     - Supabase upsert across `brands`, `social_metrics`, `meta_ads`, `google_maps_data`, `brand_dna`, `brand_snapshots`, and `market_events`.

3. **Verify in Supabase & Return Compact 1-Table Summary:**
   - Query `public.brands`, `public.social_metrics`, `public.google_maps_data`, `public.brand_dna`, and `public.market_events`.
   - Output a single compact Markdown table:
     `Brand` | `FB Followers` | `IG Followers` | `TikTok Followers` | `Active Ads` | `Longest Ad Days` | `Google Rating` | `Top Video/Reel Views` | `Governorate / Role`
