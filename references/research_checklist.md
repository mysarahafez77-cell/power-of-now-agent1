# Zero-Hallucination Market Intelligence & Brand DNA Checklist (v3.0)

Enforce this checklist across **Stages 1–4** of Agent 1 v3.0:

## 1. Stage 1: Auto-Discovery, Egypt Gate & Base Scrape
- Search both Arabic and English brand/sector keywords for the target Egyptian governorate.
- **Egypt Verification Gate:** Confirm `+20` / `010` / `011` / `012` / `015` / regional landline or explicit Egyptian address. Reject out-of-country lookalikes.
- **Source Discipline:** Use `scripts/scrapers.py` (Google Maps, Crawl4AI, yt-dlp, MarkItDown) and official brand pages. Reject `Qintar` (`qintar.app`) and `Evendo`, and exclude `LinkedIn` for local B2C sectors.
- Present findings + explicit evidence gaps before pausing for Stage 2.

## 2. Stage 2: Human Evidence Drop (Mandatory Pause Gate)
- Pause and prompt the user for **screenshots** (posts, comments, menus/prices, Meta ads) and **field insights** (or `"skip"`).
- When provided:
  - Extract exact hex colors, real menu prices, verbatim audience comments, and ad copy/offers via Vision.
  - Set `brands.human_verified = true`, save insights to `brands.field_insights`, and set `evidence_source = 'human_screenshot'` on `brand_dna` / `meta_ads`.
- When skipped:
  - Keep `brands.human_verified = false` and set `evidence_source = 'auto_scraped'` (or `'inferred'` where visual palettes are inferred).

## 3. Stage 3: Normalized Taxonomy & Deep Brand DNA
- **Standardized Parent `category`:** Use unified parent sectors (`Accessories & Jewelry`, `Pizza & Italian`, `Cafes & Specialty Coffee`, `Clothing & Fashion`, `Burgers & Fast Food`, `Dental & Medical Clinics`).
- **Granular `sub_category`:** Store the specific niche (e.g., `Specialty Cafe & Roastery`, `Microscope Endodontics`).
- **`brand_scale`:** Classify strictly as `Local Independent`, `Regional Chain`, or `National Franchise`.
- **Brand DNA (`public.brand_dna`):** Synthesize all 4 sections per `references/external_skills/agency_brand_researcher_ref.md` and compute `data_health_score` (`0–100`) + MD5 `delta_hash`.

## 4. Social Media, Meta Ads & Pricing Separation
- **No Placeholder Social Rows:** Only insert into `social_metrics` when `followers_count > 0` is verified.
- **Strict Ad vs. Menu Separation:** `public.meta_ads` holds verified active Meta Ad Library ads only (with `evidence_source`). Menu prices and in-store deals go in `google_maps_data.recent_reviews` / `brand_dna`.

## 5. Stage 4: Database Integrity & Live Sync
- Let PostgreSQL generate `public.brands.id` via `DEFAULT gen_random_uuid()` — never hardcode sequential UUIDs.
- Verify persisted rows across all 5 tables via Supabase SQL query and confirm live sync on `dashboard/index.html`.
