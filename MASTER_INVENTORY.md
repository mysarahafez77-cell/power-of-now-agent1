# Power of Now OS v4.5 — الدليل الشامل والمرجع الدائم (`MASTER_INVENTORY.md`)

> **المرجع الموحّد** لكل الـ Skills، السكربتات، أوامر الـ CLI، خوادم الـ MCP، والـ Prompts الجاهزة للاستخدام في **Power of Now OS v4.5** (بيئة Windows + Antigravity + Supabase).

---

## 1. الوكلاء الأساسيون والمهارات المرجعية (`Core Agents & External Reference Skills`)

| المكون / الملف | الدور والوظيفة (AR / EN) | متى يُستخدم؟ |
|---|---|---|
| [`SKILL.md`](SKILL.md) | **Agent 1 (`agent-1-collector` v4.5):** محرك جمع البيانات وبناء **Brand DNA** عبر 5 مراحل (`Auto-Discovery` ➔ `Human Evidence Drop` ➔ `Taxonomy & Brand DNA` ➔ `Supabase & Local Dashboard` ➔ `Signal-Driven Watchlist & Google Calendar`). يدعم وضعين: **`local_battlefield`** (الإسماعيلية) و **`inspiration_lab`** (القاهرة ومصر). | عند بدء أي بحث قطاعي جديد أو تحديث بيانات منافسين. |
| `power-of-now-agent2` *(مستودع مستقل)* | **Agent 2 (`agent-2-strategist`):** مدير التسويق والنمو الاستراتيجي (`Agentic RAG` فوق قاعدة بيانات Supabase الحية + `EGYPT_MARKET_KNOWLEDGE.md`). | لتحويل بيانات Supabase إلى خطط تسويق 30 يوم، سكريبتات إعلانات، أو عروض عملاء (Pitches). |
| [`references/external_skills/taste_ui_skill.md`](references/external_skills/taste_ui_skill.md) | معايير `Leonxlnx/taste-skill` لتصميم واجهات تنفيذية نظيفة خالية من الـ AI-slop. | مرجع تصميم [`dashboard/index.html`](dashboard/index.html). |
| [`references/external_skills/last30days_trend_skill.md`](references/external_skills/last30days_trend_skill.md) | معايير `mvanhorn/last30days-skill` لرصد الترندات والمحتوى الرائج خلال آخر 30 يوم. | في وضع `inspiration_lab` (القاهرة والجمهورية). |
| [`references/external_skills/humanizer_copy_skill.md`](references/external_skills/humanizer_copy_skill.md) | معايير `blader/humanizer` لتحرير التقارير ونسخ الإعلانات بأسلوب بشري طبيعي بدون مصطلحات آلية مكررة. | عند صياغة التقارير، الإشارات، ورسائل التسويق. |
| [`references/external_skills/agency_brand_researcher_ref.md`](references/external_skills/agency_brand_researcher_ref.md) | قوالب `msitarzewski/agency-agents` لتصنيف صوت الجمهور واستخلاص الهوية والألم. | في Stage 3 لبناء `public.brand_dna`. |
| [`references/external_skills/anthropic_skill_standard.md`](references/external_skills/anthropic_skill_standard.md) | معايير `anthropics/skills` لهيكلة المهارات وانضباط المخرجات. | مرجع حوكمة المهارات. |
| [`references/research_checklist.md`](references/research_checklist.md) | قائمة التحقق الصارمة (Zero-Hallucination، بوابة التحقق المصرية `+20`، عدم إدخال صفوف `0` متابعين). | أثناء Stage 1 و Stage 3. |

---

## 2. السكربتات، أوامر التشغيل، ومشغلات الداشبورد (`scripts/` & Launchers)

### أ. تشغيل الداشبورد المحلي (`Local-Only Dashboard v5.0` — `http://127.0.0.1:8080`)
- **تشغيل بضغطة واحدة (Windows):** اضغط مرتين على [`start_dashboard.bat`](start_dashboard.bat)
- **أو من التيرمينال:**
```powershell
.\.venv\Scripts\python.exe scripts\serve_dashboard.py
```
> يعمل محلياً فقط على `127.0.0.1:8080` بدون أي نشر عام، ويتصل مباشرة بقاعدة بيانات Supabase السحابية (`rgxpoeslvulyhrpztfwv`) مع وضع التحكم الكامل (**Admin Edit Mode**) والتصدير (**PDF / Markdown / CSV**).

### ب. أوامر `scripts/scrapers.py` (جميع الـ Flags مع أمثلة حية)

| Flag | الوظيفة (AR / EN) | مثال تشغيل مباشر (`PowerShell`) |
|---|---|---|
| `--login-session` | فتح متصفح Chrome حقيقي لتسجيل الدخول مرة واحدة في فيسبوك وإنستجرام وحفظ الكوكيز في `.chrome_profile/`. | `.\.venv\Scripts\python.exe scripts\scrapers.py --login-session` |
| `--social-deep <url_or_handle>` | سحب عميق لصفحة فيسبوك (`facebook.com/...` — آخر 8 بوستات + تعليقات الجمهور + الهواتف) أو حساب إنستجرام (المتابعين، نسبة التفاعل، `media_mix`، `hook_patterns`، وآخر البوستات + تشغيل تلقائي لـ `--video-intel` على أهم 1–2 Reels). | `.\.venv\Scripts\python.exe scripts\scrapers.py --social-deep "https://www.facebook.com/karemhelmy.eg"`<br>`.\.venv\Scripts\python.exe scripts\scrapers.py --social-deep frio.eg` |
| `--meta-ads <brand_name>` | فحص مكتبة إعلانات ميتا في مصر (`country=EG`) باستخدام جلسة `.chrome_profile/` إن وُجدت لاستخراج `ad_id`، النص، الـ CTA، وتاريخ البدء. | `.\.venv\Scripts\python.exe scripts\scrapers.py --meta-ads "B.TECH"` |
| `--video-intel <video_url>` | استخراج بيانات أي Reel / TikTok / YouTube Short وتحميل الصوت وتفريغه محلياً عبر `faster-whisper` (`small`) لاستخراج الـ Hook والعرض المنطوق. | `.\.venv\Scripts\python.exe scripts\scrapers.py --video-intel "https://www.instagram.com/p/DgsFcGCOyVb/"` |
| `--colors <image_url>` | استخراج أهم 3 ألوان HEX سائدة من صورة/لوجو باستخدام `Pillow`. | `.\.venv\Scripts\python.exe scripts\scrapers.py --colors "https://example.com/logo.jpg"` |
| `--maps "<query>"` | البحث في خرائط جوجل واستخراج التقييمات، عدد المراجعات، وأحدث التعليقات (حد أقصى `--max-places 8`). | `.\.venv\Scripts\python.exe scripts\scrapers.py --maps "مشويات الاسماعيلية" --max-places 8` |
| `--web "<url>"` | استخراج الأرقام المصرية وروابط السوشيال من موقع البراند، وإنتاج `hash` للمقارنة (`delta_hash`). | `.\.venv\Scripts\python.exe scripts\scrapers.py --web "https://www.tantawy1.com/"` |
| `--crawl "<url>"` | سحب محتوى الصفحة بصيغة Markdown نظيفة عبر `Crawl4AI`. | `.\.venv\Scripts\python.exe scripts\scrapers.py --crawl "https://altarekdental.com/"` |
| `--social "<url>"` | استخراج ميتاداتا سريعة عبر `yt-dlp` بدون تحميل الفيديو. | `.\.venv\Scripts\python.exe scripts\scrapers.py --social "https://www.youtube.com/@channel"` |
| `--doc "<file_path>"` | تحليل ملفات PDF / Word / Excel محلياً عبر `MarkItDown`. | `.\.venv\Scripts\python.exe scripts\scrapers.py --doc "menu.pdf"` |
| `--check` | فحص جاهزية البيئة وترميز UTF-8 العربي على Windows. | `.\.venv\Scripts\python.exe scripts\scrapers.py --check` |

### ج. سكربت التذكيرات [`scripts/watchlist_reminders.py`](scripts/watchlist_reminders.py)
- فحص عدد مهام الإشارات النشطة (`Signal-Driven Watchlist`):
```powershell
.\.venv\Scripts\python.exe scripts\watchlist_reminders.py --check
```
- تصدير ملف تقويم `.ics` (أو `--due-only` للمستحق الآن فقط):
```powershell
.\.venv\Scripts\python.exe scripts\watchlist_reminders.py --ics "scratch\watchlist.ics"
```

---

## 3. خوادم الـ MCP المتصلة وأدوات الـ CLI المحلية (`MCP & CLI Tools`)

| الأداة / الخادم | الحالة والإعدادات | الاستخدام الأساسي |
|---|---|---|
| **Supabase MCP (`supabase`)** | متصل بمشروع `power of now - hermes` (`rgxpoeslvulyhrpztfwv`) مع RLS CRUD محلي كامل على الجداول الـ 5. | قراءة وتحديث `brands`, `google_maps_data`, `social_metrics`, `meta_ads`, `brand_dna`. |
| **Google Calendar MCP (`google-calendar`)** | `@cocal/google-calendar-mcp` — الحساب المتصل: `personal` (`mysarahafez77@gmail.com` • توقيت `Africa/Cairo` • ملف الاعتماد `C:\Users\gaad\.gemini\antigravity\google_calendar_credentials.json`). | مزامنة مهام الإشارات (`Signal-Driven Watchlist`) مباشرة إلى تقويم Google في Stage 5. |
| **GitHub MCP (`github`)** | متصل بمستودع `power-of-now-agent1` (والمستودع المستقل `power-of-now-agent2`). | حفظ التحديثات ومراجعة الكود. |
| **`jq` CLI (`.venv\Scripts\jq.exe`)** | `jq-1.7.1` مثبّت محلياً داخل `.venv\Scripts\jq.exe`. | تصفية مخرجات JSON الكبيرة من `scrapers.py` في التيرمينال. |

**مثال فلترة JSON سريع عبر `jq`:**
```powershell
.\.venv\Scripts\python.exe scripts\scrapers.py --social-deep frio.eg | .\.venv\Scripts\jq.exe "{followers: .followers_count, er: .engagement_rate, hooks: .hook_patterns}"
```

---

## 4. قوالب أوامر جاهزة للنسخ واللصق (`Copy-Paste Prompts`)

### 1️⃣ بدء قطاع جديد في ملعب الإسماعيلية (`local_battlefield`)
> **بالعربية:**
> `شغّل Agent 1 v4.5 في وضع local_battlefield على قطاع [اسم القطاع] في الإسماعيلية. نفّذ Stage 1 باستخدام scripts/scrapers.py وجلسة .chrome_profile/ وتوقّف عند Stage 2 لاستلام السكرين شوتس والملاحظات الميدانية.`
>
> **In English:**
> `Run Agent 1 v4.5 in local_battlefield mode on the [Sector Name] sector in Ismailia. Execute Stage 1 using scripts/scrapers.py and .chrome_profile/, then pause at Stage 2 for my Human Evidence Drop.`

### 2️⃣ تشغيل مختبر إلهام القاهرة والجمهورية (`inspiration_lab`)
> **بالعربية:**
> `شغّل Agent 1 v4.5 في وضع inspiration_lab على أفضل 3–5 براندات في [اسم القطاع] بالقاهرة/مصر. استخدم last30days_trend_skill.md و--social-deep و--video-intel لاستخراج الـ Hooks ونسب الـ Reels وتوقّف عند Stage 2 قبل الحفظ في Supabase.`
>
> **In English:**
> `Run Agent 1 v4.5 in inspiration_lab mode on top 3–5 [Sector Name] benchmark brands in Cairo/Egypt. Use last30days_trend_skill.md, --social-deep, and --video-intel to extract winning hooks and Reels mix, then pause at Stage 2.`

### 3️⃣ تجديد جلسة تسجيل الدخول في Chrome (`--login-session`)
> **بالعربية / English:**
> `شغّل .\.venv\Scripts\python.exe scripts\scrapers.py --login-session عشان أجدد تسجيل الدخول لفيسبوك وإنستجرام في .chrome_profile/.`

### 4️⃣ مزامنة مهام الإشارات مع Google Calendar (`Stage 5`)
> **بالعربية:**
> `شغّل Stage 5: اقرأ البراندات التي لها إشارات حقيقية (is_watched = true وsignal_type غير فارغ) عبر scripts/watchlist_reminders.py وأنشئ أحداث التذكير مباشرة على تقويم Google (personal / Africa/Cairo) وتجنب تكرار أي حدث موجود بالفعل.`
>
> **In English:**
> `Run Stage 5: read signal-driven watched brands via scripts/watchlist_reminders.py and create reminder events directly on my personal Google Calendar (Africa/Cairo), skipping any already-scheduled duplicates.`

### 5️⃣ تشغيل `Agent 2` لبناء خطة تسويق أو إعلانات أو Pitch من بيانات Supabase الحية
> **بالعربية:**
> `بصفتك Agent 2 (power-of-now-agent2)، اقرأ بيانات قطاع [اسم القطاع] من Supabase (بما فيها local_battlefield في الإسماعيلية وinspiration_lab في القاهرة)، واستخرج فجوات المنافسين والـ Hooks الناجحة لبناء: [خطة محتوى 30 يوم / 3 سكريبتات إعلانات Meta Ads / عرض بيعي Pitch لعميل] بأسلوب humanizer_copy_skill.md.`
>
> **In English:**
> `As Agent 2 (power-of-now-agent2), query live Supabase data for [Sector Name] (comparing Ismailia local_battlefield vs. Cairo inspiration_lab), and synthesize [a 30-day content plan / 3 Meta Ads scripts / a client pitch] using humanizer_copy_skill.md.`
