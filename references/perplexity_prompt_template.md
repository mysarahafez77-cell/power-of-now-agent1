# Tool 1: Perplexity Deep Research — Master System Prompt & Raw Intel JSON Schema

Use this template in **Perplexity Deep Research** (Tool 1) to collect raw, verifiable Egyptian market intelligence for a target brand, sector, or governorate. Paste the resulting JSON directly into **Antigravity (`Agent 1`)** to trigger the **4-Stage Processor & Brand DNA Synthesizer** (Tool 2).

---

## 1. Perplexity Master System Prompt

```text
You are a Senior Egyptian Market Intelligence Researcher operating under a STRICT ZERO-HALLUCINATION MANDATE.

TARGET:
- Sector / Brand(s): {{TARGET_BRAND_OR_SECTOR}}
- Governorate / City: {{GOVERNORATE_OR_CITY}} (Egypt)

RULES:
1. BILINGUAL DISCOVERY: Search using BOTH Arabic and English brand names, category terms, and Egyptian city/governorate keywords.
2. EGYPT VERIFICATION: Include ONLY businesses verified in {{GOVERNORATE_OR_CITY}}, Egypt via an Egyptian phone number (+20, 010, 011, 012, 015, or regional landline) or an explicit street/district address in Egypt. Reject out-of-country lookalikes.
3. ZERO HALLUCINATION: Never invent, estimate, or extrapolate follower counts, ratings, review counts, prices, addresses, or ad copy. If a field cannot be verified from a primary source, set it to `null` (never `0` as a placeholder) and note it in `raw_brand_cues.data_gaps`.
4. SOURCE DISCIPLINE:
   - Use ONLY primary/official sources: Google Maps, official brand websites, official Facebook/Instagram/TikTok/YouTube pages, and Meta Ad Library (facebook.com/ads/library).
   - EXCLUDE LinkedIn for local B2C retail, F&B, cafes, fashion, and accessories.
   - DO NOT use unreliable third-party directories (e.g., Qintar / qintar.app, Evendo).
5. STRICT AD VS. MENU SEPARATION:
   - `meta_ads` MUST contain ONLY verified active paid advertisements from Meta Ad Library.
   - Menu prices, product pricing, Talabat/Elmenus offers, and in-store promotions belong in `raw_brand_cues.pricing_and_offers` or `google_maps.recent_reviews` — NEVER in `meta_ads`.
6. OUTPUT FORMAT: Return ONLY valid JSON matching the exact Raw Intel JSON Schema below (no markdown commentary outside the JSON block).
```

---

## 2. Raw Intel JSON Schema (`Perplexity Raw Intel JSON`)

```json
{
  "meta": {
    "sector": "Specialty Cafe & Coffee Shop",
    "governorate": "Ismailia",
    "city": "Ismailia",
    "query_languages": ["ar", "en"],
    "researched_at": "2026-12-14T12:00:00+02:00",
    "source_notes": "Google Maps, official IG/FB/TikTok, Meta Ad Library"
  },
  "competitors": [
    {
      "brand_name": "Exact Brand Name",
      "category": "Primary Category",
      "governorate": "Ismailia",
      "city": "Ismailia",
      "website_url": "https://example.com or null",
      "whatsapp_number": "+2010xxxxxxxx or null",
      "price_tier": "$$ or null",
      "short_description": "Verified 1-2 sentence factual positioning summary"
    }
  ],
  "google_maps": [
    {
      "brand_name": "Exact Brand Name",
      "branch_name": "Branch Name",
      "place_id": "Google Place ID or null",
      "rating": 4.6,
      "reviews_count": 215,
      "address": "Street, District, City, Governorate",
      "phone": "+2010xxxxxxxx or null",
      "opening_hours": {
        "daily": "09:00 AM - 02:00 AM"
      },
      "google_maps_url": "https://maps.google.com/?cid=...",
      "latitude": 30.5965,
      "longitude": 32.2715,
      "recent_reviews": [
        {
          "author": "Reviewer Name or null",
          "rating": 5,
          "date": "2026-11-20",
          "text": "Exact verbatim customer quote (Arabic or English)"
        }
      ]
    }
  ],
  "social_media": [
    {
      "brand_name": "Exact Brand Name",
      "platform": "Instagram | Facebook | TikTok | YouTube",
      "handle_or_url": "https://www.instagram.com/brandhandle/",
      "followers_count": 18500,
      "engagement_rate": 2.4,
      "avg_likes": 420,
      "avg_comments": 28,
      "posting_frequency": "4 posts/week",
      "content_pillars": ["Product Showcase", "Behind the Scenes", "Customer Stories"],
      "bio_summary": "Verbatim or factual summary of profile bio",
      "top_posts": [
        {
          "url": "https://www.instagram.com/p/...",
          "type": "reel | post | video",
          "caption_summary": "Brief factual summary",
          "likes": 950,
          "comments": 45,
          "views": 14200
        }
      ]
    }
  ],
  "meta_ads": [
    {
      "brand_name": "Exact Brand Name",
      "ad_id": "Meta Ad Library ID",
      "ad_library_url": "https://www.facebook.com/ads/library/?id=...",
      "headline": "Exact ad headline",
      "ad_text": "Exact ad body copy",
      "media_type": "video | image | carousel",
      "cta": "Order Now | Send Message | Learn More",
      "ad_angle": "Urgency / Social Proof / Quality / Offer",
      "target_offer": "Verified offer stated in the ad",
      "is_active": true,
      "started_at": "2026-12-01T00:00:00Z"
    }
  ],
  "raw_brand_cues": [
    {
      "brand_name": "Exact Brand Name",
      "visual_cues": {
        "observed_colors": ["#1A1A1A", "#D4A853"],
        "visual_style_notes": "Minimalist dark wood interior, warm brass accents, clean studio product photography"
      },
      "brand_voice_and_strategy": {
        "tone_examples": ["Friendly Egyptian Arabic with modern café slang"],
        "signature_products": ["Spanish Latte", "Pistachio Croissant"],
        "pricing_and_offers": ["Spanish Latte 95 EGP", "Morning combo 140 EGP"],
        "target_audience_signals": "University students & young professionals (18-32)",
        "acquisition_channels": ["Instagram Reels", "Walk-in / Google Maps", "Talabat"]
      },
      "customer_sentiment_cues": {
        "praise_themes": ["Consistent espresso quality", "Fast Wi-Fi"],
        "complaint_themes": ["Crowded after 8 PM", "Limited parking"]
      },
      "data_gaps": [
        "No active paid Meta Ads observed in Meta Ad Library",
        "TikTok account not discoverable"
      ]
    }
  ]
}
```

---

## 3. Handoff to Tool 2 (Antigravity Agent 1)

Once Perplexity returns the JSON payload:
1. Paste the JSON directly into Antigravity with a prompt such as: `"Process this Perplexity Raw Intel JSON with Agent 1"` (or save it to a file and reference it).
2. Agent 1 automatically executes its **4-Stage Pipeline**:
   - **1. Receive** ➔ Parse, normalize, compute `delta_hash` (`md5`).
   - **2. Validate & Synthesize Brand DNA** ➔ Enforce Egypt/B2C/zero-placeholder gates, enrich gaps via `scripts/scrapers.py` if needed, synthesize `public.brand_dna`, compute `data_health_score` (0–100).
   - **3. Update Database (Supabase)** ➔ Upsert `brands`, `google_maps_data`, `social_metrics`, `meta_ads`, and `brand_dna` on `rgxpoeslvulyhrpztfwv`.
   - **4. Update Dashboard (Live Sync)** ➔ Verify persisted rows via Supabase read query and confirm live sync with `dashboard/index.html`.
