---
name: power-of-now-marketing-rules
description: Project marketing override rules binding Wing 3 (coreyhaines31/marketingskills) to the strict 100% Evidence Rule for Power of Now OS.
---

# Power of Now OS — Marketing & Evidence Rules

These project-level rules govern **Wing 3** (`product-marketing`, `copywriting`, `ad-creative`, `content-strategy`, `competitor-profiling`, `reverse-engineer-marketing`, `video`) across `scripts/`, `dashboard/index.html`, and all marketing outputs:

1. **100% Evidence Rule (Zero Fabrication):**
   - Every marketing insight, winning hook, ad angle, price, offer, or customer pain rendered on `dashboard/index.html` MUST originate strictly from **100% scraped evidence** (`auto_scraped`, `video_intel`, `meta_ads`, `google_maps_data`) OR **100% owner-provided input** (`human_screenshot`, `field_insights`).
   - **Never invent** missing claims, assumed offers, unverified prices, or speculative audience pains. If data is missing (e.g. 0 active ads, no IG/TikTok, empty comments, hidden prices), display an explicit honest empty state (`"لا توجد بيانات متاحة"` + exact gap reason).

2. **Provenance & Attribution:**
   - Preserve `evidence_source` (`auto_scraped` vs `human_screenshot`) on every synthesized record and UI badge.
   - Distinguish **Organic Hooks / Top Reels** clearly from **Paid Meta Ads** (`0` ads brands rely strictly on verified organic posts/reels/bio/reviews).

3. **Egyptian Market Mode & Voice Discipline:**
   - Enforce `local_battlefield` (`governorate == 'Ismailia'` only) vs `inspiration_lab` (`Cairo`, `Alexandria`, other governorates).
   - Write Arabic insights in natural, crisp agency language — zero AI filler clichés or generic marketing fluff.
