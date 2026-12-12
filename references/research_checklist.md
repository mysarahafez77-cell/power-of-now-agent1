# Zero-Hallucination Market Intelligence Checklist

## 1. Egypt Identity & Exact Location
- Exact business name as registered/listed (**search both Arabic and English variants** for local Egyptian SMEs).
- Full physical Egyptian address (Street, District, City/Governorate) or verified official website URL.
- **Egypt Verification Gate:** Confirm at least one of:
  - Egyptian phone number (`+20`, `010`, `011`, `012`, `015`, or local Egyptian landline such as `064` for Ismailia / `02` for Cairo).
  - Explicit city/governorate match on Google Maps or official brand page.
- Zero estimation: Never guess zip codes, branch names, or out-of-country lookalikes.
- **Source Discipline:** Rely on `scripts/scrapers.py` (Google Maps, Crawl4AI, yt-dlp, MarkItDown) and official brand pages. Avoid unreliable third-party directories such as `Qintar` or `Evendo`.

## 2. Exact Rating & Review Count
- Precise star rating (e.g., `4.7` out of `5`) and exact total review count.
- Source citation (Google Maps, official storefront, etc.).

## 3. Verbatim Customer Quotes & Menu Pricing
- At least 2-3 direct, unmodified customer review quotes (Arabic or English) highlighting pain points or praise, with author/timestamp if available.
- **Pricing & Menu Deals Placement:** Store verified menu items, product prices, or Talabat/in-store deals inside `public.google_maps_data.recent_reviews` — NEVER inside `public.meta_ads`.
- No placeholder or assumed pricing.

## 4. Social Media Footprint (B2C Local Sectors)
- Focus exclusively on **Facebook**, **Instagram**, and **TikTok** (plus YouTube if official) for local B2C retail, food, cafes, clothing, and accessories/jewelry brands.
- **Exclude LinkedIn** for local B2C retail/food/accessories sectors.
- **No Placeholder Rows:** Only insert into `public.social_metrics` when a verified account and real `followers_count > 0` are observed. Never insert `followers_count = 0` or `"No discoverable page"`; log missing accounts in `Data Gaps`.

## 5. Meta Ads Library Verification
- `public.meta_ads` is strictly reserved for **verified active paid ads** found on Meta Ad Library (`https://www.facebook.com/ads/library/`).
- If 0 active ads are found, insert 0 rows and record `"No active paid Meta Ads"` in `Data Gaps`.

## 6. Database Integrity
- Let PostgreSQL generate `public.brands.id` via `DEFAULT gen_random_uuid()` — never hardcode sequential UUIDs (`11111111-...`).
