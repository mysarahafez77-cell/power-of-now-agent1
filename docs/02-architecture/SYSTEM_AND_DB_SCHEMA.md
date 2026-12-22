# معمارية النظام وقاعدة البيانات (`SYSTEM_AND_DB_SCHEMA.md`)

> المرجع المعماري المعتمد لـ **Power of Now OS — Agent 1 (`rgxpoeslvulyhrpztfwv`)**.

---

## 1. مخطط تدفق النظام (`System Blueprint`)

```text
[1. مدخلات المالك / الروابط]
  (RUN AGENT 1 / RUN BATCH / ADD SCREENSHOTS)
        │
        ▼
[2. محرك السحب والتحليل]
  scripts/scrapers.py + scripts/deep_scraper_v5.py
  • Facebook (GraphQL + DOM + About + Transparency + Reels)
  • Instagram & TikTok (Auto-Discovery + Deep Scrape)
  • Gemini Vision/OCR + Pillow Colors + yt-dlp / faster-whisper
  • Meta Ad Library (view_all_page_id) + Google Maps
        │
        ▼
[3. قاعدة بيانات Supabase السحابية (7 جداول — ON DELETE CASCADE)]
  brands ─┬─► social_metrics
          ├─► meta_ads
          ├─► google_maps_data
          ├─► brand_dna (3 طبقات JSONB)
          ├─► brand_snapshots
          └─► market_events
        │
        ├──► [4. لوحة Agent 1 المحلية: dashboard/index.html (127.0.0.1:8080)]
        │      (Hunter Mode + Agent 2 Bridge + Client Pitch Mode)
        │
        └──► [5. جسر Agent 2] ──► مستودع power-of-now-agent2

[مسار موازٍ للإدارة والمؤسس]
  scripts/sync_pon_hub.py ──► pon-hub/hub-data.js ──► pon-hub/index.html
```

---

## 2. قاعدة بيانات Supabase (9 جداول حية)

جميع الجداول الـ 8 التابعة مرتبطة بجدول `brands(id)` بخاصية **`ON DELETE CASCADE`**.

| الجدول | المفتاح الأساسي | المفتاح الأجنبي | أهم الأعمدة | الدور |
|---|---|---|---|---|
| `public.brands` | `id` (`uuid`) | — | `brand_name`, `market_role`, `category`, `sub_category`, `brand_scale`, `governorate`, `city`, `website_url`, `whatsapp_number`, `price_tier`, `human_verified`, `field_insights`, `is_watched`, `signal_type`, `signal_evidence`, `recommended_task`, `next_review_at`, `data_health_score`, `delta_hash`, `last_updated` | السجل الرئيسي للبراند وقواعد التصنيف والمتابعة |
| `public.social_metrics` | `id` (`bigint`) | `brand_id -> brands.id` | `platform`, `handle_or_url`, `followers_count`, `engagement_rate`, `avg_likes`, `avg_comments`, `posting_frequency`, `content_pillars`, `bio_summary`, `top_posts`, `recent_posts`, `hook_patterns`, `media_mix`, `captured_at` | أرقام المنصات (Facebook, Instagram, TikTok, YouTube) — يمنع إدخال صفوف `0` متابع |
| `public.meta_ads` | `id` (`bigint`) | `brand_id -> brands.id` | `ad_id`, `ad_library_url`, `ad_image_url`, `headline`, `ad_text`, `media_type`, `cta`, `ad_angle`, `target_offer`, `offer_details` (`jsonb`), `is_active`, `started_at`, `evidence_source`, `captured_at` | الإعلانات النشطة المسحوبة فعلياً من مكتبة إعلانات ميتا مع صور دائمة على Storage bucket `ad-creatives` وتفاصيل عرض مستخرجة بـ OCR |
| `public.google_maps_data` | `id` (`bigint`) | `brand_id -> brands.id` | `branch_name`, `place_id`, `rating`, `reviews_count`, `address`, `phone`, `opening_hours` (`jsonb` — `days` + `late_night`), `google_maps_url`, `latitude`, `longitude`, `recent_reviews`, `captured_at` | تقييمات وفروع وإحداثيات وساعات عمل خرائط جوجل |
| `public.menu_items` | `id` (`uuid`) | `brand_id -> brands.id` | `item_name`, `section`, `price_egp`, `original_price_egp`, `is_combo`, `servings`, `published_at`, `archived_price`, `source_platform`, `evidence_url`, `captured_at` | جدول مستقل مهيّأ لفلاتر B2C (فردي vs كومبو، نشط vs أرشيفي، نطاق سعر) |
| `public.brand_dna` | `id` (`uuid`) | `brand_id -> brands.id` | `primary_colors`, `visual_style`, `tone_of_voice`, `brand_personality`, `value_proposition`, `core_strategy`, `target_audience`, `signature_products`, `customer_tone`, `strongest_channel`, `customer_behavior_summary`, `top_praises`, `top_pain_points`, `acquisition_channels`, `promotion_summary`, `evidence_source`, `business_profile` (`jsonb`), `marketing_engine` (`jsonb`), `audience_proof` (`jsonb`), `synthesized_at` | الهوية التسويقية والتجارية الكاملة من 3 طبقات JSONB |
| `public.brand_snapshots` | `id` (`uuid`) | `brand_id -> brands.id` | `snapshot_hash`, `followers_count`, `active_ads_count`, `latest_post_date`, `price_transparency`, `payload` (`run_number`, `evidence_mode`: `auto_only` / `auto_plus_screenshots`, `fb/ig/tt_followers`, `offers_count`, `menu_items_count`, `comments_count`, `completeness_pct`, `verdict`), `captured_at` | لقطات تاريخية متتابعة (`Append-Only`) لمقارنة التغيرات والفجوة بين السحب الآلي وسكرين شوتس المالك |
| `public.market_events` | `id` (`uuid`) | `brand_id -> brands.id` | `event_type`, `severity`, `title`, `details`, `detected_at` | تنبيهات الرادار التلقائية (إعلان جديد، توقف إعلانات، عرض جديد، ريل متفجر) |
| `public.client_briefs` | `id` (`uuid`) | `brand_id -> brands.id` (UNIQUE) | `brief_status`, `brief_data` (`jsonb`), `field_statuses` (`jsonb`), `updated_by`, `created_at`, `updated_at` | تعديلات العميل اليدوية وحالات التأكيد وبيانات الحملة منفصلة عن بيانات السحب التلقائية (`T24`) |

> **ملاحظة أمان RLS (محدّث المرحلة 1 — `T36` / `D21`):** الـ RLS مفعّل على الجداول الـ 8. تم حذف جميع سياسات `Local full CRUD (public)` المكررة وجميع سياسات `Allow anon DELETE` (`T30`)، **وتم أيضاً سحب صلاحيات `INSERT` و`UPDATE` عن `anon` في الـ 5 جداول التلقائية** (`social_metrics`, `meta_ads`, `google_maps_data`, `brand_snapshots`, `market_events`) — وتكتب سكربتات Python المحلية عبر `SUPABASE_SERVICE_ROLE_KEY` (`sb_secret_...` بهيدر `apikey`)، بينما تبقى `SELECT` للواجهة وتعديل `brands`/`brand_dna`/`client_briefs` تحت حماية Vercel Authentication حتى تفعيل `Single-Owner Supabase Auth` مستقبلاً. زر `Reset DB` مخفي ومعطّل خارج `localhost` / `127.0.0.1`، وbucket `ad-creatives` عام للقراءة ومحصور بـ `jpeg/png/webp` بحد أقصى `2MB`.

---

## 3. هيكل الـ 3 طبقات داخل `brand_dna` (35 مفتاح JSONB نشط)

1. **`business_profile` (14 مفتاح):**
   `page_id`, `business_model`, `branches`, `founded_date`, `page_age_months`, `operating_hours`, `address`, `price_tier`, `price_transparency`, `core_products_pricing`, `active_offer_mechanics`, `sales_channels`, `bio_cta_audit`, `official_page_check`.
2. **`marketing_engine` (12 مفتاح):**
   `visual_dna`, `cover_hero_message`, `positioning_usp`, `tone`, `posting_frequency`, `ghosting_gap_days`, `media_mix_ratio`, `content_pillars_mix`, `top_video_hooks`, `top_reels`, `offers_log`, `paid_ads_summary`.
3. **`audience_proof` (12 مفتاح):**
   `followers_breakdown`, `fb_reviews`, `google_maps_proof`, `engagement_rate`, `reply_behavior`, `reply_metrics`, `operational_pain_points`, `marketing_ux_leaks`, `buying_objections`, `love_triggers`, `raw_comments_sample` (كائنات `{author, text, platform, is_brand_reply, timestamp}` منظفة)، `marketing_synthesis` (مسودة `persona_1` / `persona_2` / `consumer_insights` بعقد الاستشهاد الإلزامي وحالة `draft_for_client_confirmation`).

---

## 4. قواعد البيانات الإلزامية

- **تصنيف السوق المحلي (`market_role`):** يكون `local_battlefield` **فقط** عندما تكون `governorate == 'Ismailia'`، وجميع المحافظات الأخرى (`Cairo`, `Alexandria`, ...) = `inspiration_lab`.
- **التحديث غير المدمّر (`Non-Destructive Upsert` — ✅ مفعّل `T03`):** عبر `merge_non_destructive()` داخل `scripts/deep_scraper_v5.py`، يُمنع استبدال التعليقات الموجودة، أو ألوان الشعار، أو أفضل الريلز، أو بيانات `human_screenshot` بمصفوفات فارغة `[]` أو قيم `null` أو `"unknown"`.
- **منع التكرار (`✅ مفعّل T03`):** يبحث `find_existing_brand_id()` بالاسم المطابق، ثم `page_id`، ثم رابط/handle المنصة في `social_metrics`، ثم الاسم المطبّع + المحافظة، كما يمنع إدخال صفوف `social_metrics` بمتابعين `<= 0`.
- **جودة وتنظيف النصوص والتعليقات (`✅ مفعّل T04`):** يتم تنظيف `bio_cta_audit` عبر `clean_bio_cta_text()` (والواجهة `cleanBioAuditText()`)، ودمج تعليقات DOM + GraphQL + IG في `raw_comments_sample` بدون فقدان، وحجب روابط `/reel/` الفارغة بدون معرف فيديو عبر `_is_valid_reel_url()`.
- **استخراج الألوان ولقطات البوستات (`✅ مفعّل T05`):** تصفية بطاقات التعليقات الصغيرة واللقطات الأقل من 12 كيلوبايت في `capture_post_screenshots()`، واستخراج مضمون لألوان الشعار والغلاف محلياً عبر `extract_brand_colors_local()` (`Pillow`) مع حظر الأبيض والرمادي وأزرق فيسبوك `#1877F2`، وتعبئة `brand_dna.primary_colors` و`visual_dna.logo_colors`.
- **تحليل الفيديو العميق (`✅ مفعّل T07` + محدث `T17`–`T18`):** يضيف `scripts/video_analyzer.py` إلى عناصر `marketing_engine.top_reels` حقول `view_to_follower_pct`، و`visual_hook`، و`spoken_hook`، و`angle_tag`، و`why_it_worked` مبنية على المحتوى الفعلي (بدون قالب مكرر وبدون هلوسة موسيقى/لغات غريبة)، مع تطبيع مشاهدات `0` إلى `None`.
- **التحقق من الصفحة الرسمية وتتبع العروض (`✅ مفعّل T16` + `T21`):** يضيف `business_profile.official_page_check` (توثيق التبديل الآمن للصفحة الرسمية الأكبر بنفس المحافظة فقط)، ويحفظ `scripts/offer_tracker.py` سجل `marketing_engine.offers_log` بمعرف مستقل `OFF-XXXXXXXX` وتفاصيل/أسعار العرض وتاريخ النشر وتتبع التفاعل (`likes`, `comments`, `shares`, `views`) بدمج غير مدمّر.
