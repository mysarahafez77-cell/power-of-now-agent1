# Zero-Hallucination Market Intelligence & Brand DNA Checklist (v2.2)

Enforce this checklist during **Stage 2 (`Validate & Synthesize Brand DNA`)** before any Supabase ingestion:

## 1. Perplexity Raw Intel JSON & Delta Hashing (Stage 1)
- Confirm incoming JSON includes `meta`, `competitors`, `google_maps`, `social_media`, `meta_ads`, and `raw_brand_cues`.
- Normalize `brand_name` (trim whitespace, match existing `public.brands` records).
- Compute deterministic `delta_hash` (`md5`) and store it in `public.brands.delta_hash`.

## 2. Egypt Identity & Exact Location
- Verify both Arabic and English brand variants for local Egyptian SMEs.
- **Egypt Verification Gate:** Confirm at least one of:
  - Egyptian phone number (`+20`, `010`, `011`, `012`, `015`, or regional landline such as `064` for Ismailia / `02` for Cairo).
  - Explicit Egyptian street, district, city, and `governorate` match on Google Maps or official brand site.
- Populate `brands` metadata when verified: `governorate`, `city`, `website_url`, `whatsapp_number`, `price_tier`, `short_description`.
- **Source Discipline:** Use Perplexity primary sources and `scripts/scrapers.py` (Google Maps, Crawl4AI, yt-dlp, MarkItDown). Reject unreliable directories (`Qintar`, `Evendo`).

## 3. Google Maps Depth & Verbatim Customer Quotes
- Capture `branch_name`, `place_id`, exact `rating`, exact `reviews_count`, `address`, `phone`, `opening_hours` (`jsonb`), `google_maps_url`, `latitude`, and `longitude`.
- Store 2–3+ verbatim customer review quotes (Arabic or English) in `public.google_maps_data.recent_reviews`.
- **Pricing & Menu Deals Placement:** Store verified menu items, product prices, or Talabat/in-store deals inside `public.google_maps_data.recent_reviews` (and summarize in `brand_dna.signature_products` / `promotion_summary`) — **NEVER** inside `public.meta_ads`.

## 4. Social Media Footprint (B2C Local Sectors)
- Focus exclusively on **Facebook**, **Instagram**, **TikTok**, and official **YouTube** for local B2C retail, F&B, cafes, clothing, and accessories/jewelry.
- **Exclude LinkedIn** for local B2C retail/food/accessories sectors.
- **No Placeholder Rows:** Only insert into `public.social_metrics` when a verified account and real `followers_count > 0` are observed. Populate `handle_or_url`, `engagement_rate`, `avg_likes`, `avg_comments`, `posting_frequency`, `content_pillars`, `bio_summary`, and `top_posts` when verified (`null` if unavailable, never `0` as a stub). Log missing accounts in `Data Gaps`.

## 5. Meta Ads Library Verification
- `public.meta_ads` is strictly reserved for **verified active paid ads** found on Meta Ad Library (`https://www.facebook.com/ads/library/`).
- Include `ad_id`, `ad_library_url`, `headline`, `ad_text`, `media_type`, `cta`, `ad_angle`, `target_offer`, `is_active`, and `started_at`.
- If 0 active ads are found, insert 0 rows and record `"No active paid Meta Ads"` in `Data Gaps`.

## 6. Brand DNA Synthesis (`public.brand_dna`) & Health Score
- Synthesize all 4 sections per `references/external_skills/agency_brand_researcher_ref.md`:
  1. **Visual Identity & Tone:** `primary_colors`, `visual_style`, `tone_of_voice`, `brand_personality`
  2. **Strategy & Value Proposition:** `value_proposition`, `core_strategy`, `target_audience`, `signature_products`
  3. **Customer Voice & Behavior:** `customer_tone`, `strongest_channel`, `customer_behavior_summary`, `top_praises`, `top_pain_points`
  4. **Promotion & Acquisition:** `acquisition_channels`, `promotion_summary`
- Compute `brands.data_health_score` (`0–100` integer) and log any missing evidence in `Data Gaps`.

## 7. Database Integrity & Live Sync
- Let PostgreSQL generate `public.brands.id` via `DEFAULT gen_random_uuid()` — never hardcode sequential UUIDs (`11111111-...`).
- After Stage 3 upserts, run Stage 4 verification queries on Supabase to confirm live sync with `dashboard/index.html`.
