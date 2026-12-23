# مؤجل لـ `v2` — Product Management Backlog (`V2_PRODUCT_BACKLOG.md`)

> المرجع الرسمي للبنود المؤجلة من مراجعة المرجعين (`Agent 1 — 20 محور` و`Market Intelligence Dashboard — Phase 0–12`) لجلسة **Product Management** بعد إغلاق **`Agent 1 (v1)`**.

---

## البنود المعمارية والمنتجية الـ 6 (`v2` Backlog)

| # | البند | المرجع المرتبط | سبب التأجيل عن `v1` |
|---|---|---|---|
| 1 | **Backend / Worker مستقل (API + Job Queue)** | Dashboard Phase 1, 5, 6, 8 | الداشبورد الحالية Static HTML على Vercel والسكرابر Python/Playwright محلي — بدون Worker مستقل لا يمكن تشغيل `Agent 1 Run` أو `Live Observability` أو `Automatic Recovery` أو الجدولة التلقائية من الواجهة. |
| 2 | **Supabase Auth + عزل عملاء Multi-Tenant (`RLS` حقيقية)** | Agent 1 #15 + Dashboard Phase 12 | `v1` أزال `DELETE` والسياسات المكررة عن `anon` ويعتمد على Vercel Auth داخلياً؛ قبل أي مستخدم خارجي أو عميل، يلزم حسابات مستخدمين وصلاحيات `authenticated` معزولة لكل عميل. |
| 3 | **أرشيف Raw Data دائم (`Raw Data Archive`)** | Agent 1 #03 | حالياً صور إعلانات Meta فقط محفوظة بـ Storage دائم (`ad-creatives`). تخزين كامل payloads (`API/DOM`) بـ `Raw IDs` وRetrieval API وسياسة Retention يحتاج تصميم تخزين وحوكمة `v2`. |
| 4 | **Structured Evidence Architecture & Cross-Verification** | Agent 1 #04, #08, #12 | `v1` يحتوي `OFF-XXXXXXXX` و`Citation Contract`. بناء نموذج `Evidence ID` موحد لكل Claim مع `Confidence` وكشف التعارض (`Conflicting`) وتاريخ التحقق يؤجّل لـ `v2`. |
| 5 | **Hybrid Discovery + Alert System + Investigations Workspace** | Dashboard Phase 9, 10, 11 | اقتراح منافسين (`Accept/Reject/Exclude`)، نظام تنبيهات بقواعد مخصصة وإشعارات خارجية، ومساحة تحقيقات تفاعلية تمثل ميزات منتج `v2`. |
| 6 | **Integration Test Suite تلقائية للـ Core** | Agent 1 #13, #18 | اختبارات `False Pass/Fail` و`Benchmarking Fairness` و`Traceability` و`RLS Unauthorized Access` الآلية الشاملة تُبنى مع طبقة الـ Backend في `v2`. |

---

## مهام مؤجلة رسمياً لبداية `Agent 2 / v2`

- **`T34` — المرحلة 3: تطوير تاب خطة الحملة لتعدد الحملات (`public.brand_campaigns`):**
  - قرار المالك (2026-12-21): مؤجلة رسمياً لبداية بناء **`Agent 2`**، بحيث يُجمع تاب 4 في كارت حملة واحد متكامل يدعم أكثر من حملة لنفس البراند (مع قراءة تلقائية لأي بيانات قديمة من `client_briefs`).
- **نقل `scripts/marketing_synthesizer.py` إلى `Agent 2` (`D17`):**
  - تبقى في `v1` مؤقتاً كمسودة **`draft_for_client_confirmation`** داخل تاب 3، ثم تنتقل رسمياً إلى مسؤولية **`Agent 2`** عند بنائه لتثبيت **`Agent 1`** كـ Pure Intelligence Agent.

---

## نقاط تحسين تقنية صغيرة مرصودة من تشغيل `T32` و`T33`

1. **`G20` — استخراج `reviews_count` في وضع Headless Google Maps:**
   - التقييم النجمي (`rating`: `3.6`–`5.0`) يُسحب بنجاح، بينما يعود `reviews_count = null` في وضع المتصفح الخفي (ويُعرض بصدق كـ `غير متاح` في الواجهة). التحسين في `v2`: فتح بطاقة المكان الكاملة مع انتظار DOM مخصص لزر المراجعات أو ربط Google Places API الرسمي.
2. **`G21` — بديل `yt-dlp` لحسابات TikTok التي تفشل في `secondary user ID`:**
   - ظهر في تيك توك `Brother's Men's Wear` (`[tiktok:user] brothers_mens_wear: Unable to extract secondary user ID` — اكتمال `92% PASS`). التحسين في `v2`: الاعتماد على استخراج فيديوهات البروفايل من DOM/Rehydration JSON في Playwright عند تعثر `yt-dlp`.
3. **`D19` — فتح ألبومات الصور المتعددة (`Carousel +8/+16`) وإرشاد رفع صور المنيو (`Onboarding UX`):**
   - نتائج بوابة `T33` أثبتت أن المطاعم تضع قائمة المنيو الكاملة وكروت العروض الجرافيكية المتعددة داخل ألبومات صور أو منشورات قديمة خارج آخر 7 بوستات. في `v2`: (أ) جعل `ADD SCREENSHOTS` لصفحات المنيو خطوة Onboarding أساسية للمطاعم مع اشتراط رفع كل صفحة منيو كصورة منفصلة بدقة كاملة (وليس Scroll Screenshot مضغوط عبر واتساب بعرض `114px`)، و(ب) توسيع السكرابر لفتح صور الألبوم المثبّت (`Pinned Carousel`) تلقائياً.
4. **منع تكرار التعليقات داخل `raw_comments_sample` (`dedupe raw_comments_sample`):**
   - رُصد أثناء الـ `Dry-Run` على `Burger House` تكرار نفس التعليق مرتين داخل `brand_dna.audience_proof.raw_comments_sample` (أحياناً بنسخة مقصوصة وأخرى كاملة مع/بدون `author`). التحسين اللاحق في `Agent 1`: إضافة تطبيع و`deduplication` حسب النص المطبّع قبل الحفظ. *(ملاحظة: أخطاء مثل `"deliouse"` في الغلاف أو `"Always open"` في ساعات الصفحة هي ملاحظات على حساب العميل نفسه تُعالَج ضمن توصيات `Agent 2` وليست Bugs في `Agent 1`).*
5. **تصنيف أصناف الملابس الفردية خطأً داخل `menu_items` كـ `باقة / كومبو` (`is_combo: true`):**
   - رُصد أثناء الـ `Dry-Run` على `Sun Men's Wear` تصنيف قطعة فردية (`جاكت جبردين بوكس فيت 999 ج`) تحت `section: "باقة / كومبو"` و`is_combo: true` (`servings: 1`). التحسين اللاحق في `Agent 1`: قصر قواعد `combo` على قطاع `F&B` أو وجود إشارات باقة/طقم صريحة في الملابس.
6. **دعم الأرقام العربية-الهندية (`٩٩٩` / `١٢٠٠`) في استخراج أسعار `offers_log`:**
   - رُصد في `Sun Men's Wear` (`OFF-9CCFDB41`) وجود سعر صريح `"٩٩٩ بس والخاص ١٢٠٠"` داخل عنوان العرض لكنه سُجّل `price_egp: null`. التحسين اللاحق في `Agent 1`: تحويل الأرقام العربية-الهندية (`٠–٩`) إلى أرقام إنجليزية (`0–9`) قبل regex السعر.
7. **مواءمة `active_ads_count` بين `meta_ads` و`latest_snapshot` وحماية `marketing_synthesis` من الهلوسة:**
   - رُصد في `Sun Men's Wear` تباين بين `meta_ads` (`1` إعلان نشط في `2026-12-20`) و`latest_snapshot` (`active_ads_count: 0` في `2026-12-21`)، كما ظهرت في مسودة `marketing_synthesis` القديمة قناة غير موجودة فعلياً (`TikTok`) وخطأ ترجمة/إملاء (`"warranty against epilepsy"` بدل `pilling`/الوبر). التحسين اللاحق: التحقق من تحديث `active_ads_count` وقت اللقطة + ربط `marketing_synthesis` بقائمة القنوات الفعلية فقط (إلغاء أي مسودة تذكر قناة بلا صف في `social_metrics`) قبل نقلها رسمياً إلى `Agent 2`.
