# جرد المستودع والبيئة والأمان (`REPO_AND_ENV_INVENTORY.md`)

> المرجع الموحّد لكل ملفات المشروع، حزم Python، روابط الواجهة، خوادم MCP، وأسماء متغيرات البيئة (بدون طباعة أي أسرار أو مفاتيح).

---

## 1. هيكل المجلدات والملفات النشطة

| المسار | الدور والوظيفة | الحالة |
|---|---|---|
| `AGENTS.md` | غرفة التحكم المدمجة: الأجنحة الـ 3، الأوامر الـ 11، التوجيه الشرطي، خريطة المزامنة، بوابة الجودة | ✅ نشط |
| `README.md` | الواجهة التعريفية للمشروع وتشغيله السريع على Windows | ✅ نشط |
| `CHANGELOG.md` | سجل التغييرات والإصدارات | ✅ نشط |
| `requirements.txt` | حزم Python الأساسية لبيئة `.venv` | ✅ نشط |
| `start_dashboard.bat` | مشغّل محلي بضغطة واحدة للوحة Agent 1 (`127.0.0.1:8080`) | ✅ نشط |
| `start_pon_hub.bat` | مشغّل محلي بضغطة واحدة للوحة المؤسس `pon-hub` المستقلة (`127.0.0.1:8090`) | ✅ نشط |
| `start_pon_academy.bat` | مشغّل محلي بضغطة واحدة لأكاديمية المنظومة `pon-academy` المستقلة (`127.0.0.1:8091`) | ✅ نشط |
| `scripts/scrapers.py` | واجهة CLI الموحدة لأدوات السحب، الخرائط، الفيديو، الألوان، والـ `--url` | ✅ نشط |
| `scripts/deep_scraper_v5.py` | محرك السحب متعدد المنصات v5.0 (FB + IG + TikTok + Vision + Ads + Maps + Supabase) | ✅ نشط |
| `scripts/active_investigator.py` | محرك التقصي النشط `v1.5` (فتح الألبومات، البحث الموجّه عن المنيو/العروض، استخراج الإشارات الموحّد، تتبع ردود الصفحة، وسقف 12 صورة + وسم `archived_price`) | ✅ نشط |
| `scripts/ingest_screenshots.py` | محرك استقبال وتحليل سكرين شوتس المالك (`ADD SCREENSHOTS` — حتى 24 صورة على دفعات عبر `gemini_client.py` مع فلتر عزل البراندات `Brand Isolation` ودمج `offers_log` وتسجيل لقطة `auto_plus_screenshots` في `brand_snapshots`) | ✅ نشط |
| `scripts/gemini_client.py` | عميل Gemini REST موحد ومحصّن (ضغط JPEG، فاصل زمني `pacing`، إعادة محاولة `backoff`، وموديلات حيّة `gemini-flash-lite-latest` / `3.1-flash-lite-preview` / `3-flash-preview` مع تشخيص `HTTP status` كامل) | ✅ نشط |
| `scripts/video_analyzer.py` | محرك تحليل محتوى الفيديو والريلز (إطارات بصرية + تفريغ صوتي VAD مضاد للهلوسة + `view_to_follower_pct` + `why_it_worked` حقيقي عبر `gemini_client.py`) | ✅ نشط |
| `scripts/offer_tracker.py` | محرك استخراج وتتبع العروض والأسعار (`OFF-XXXXXXXX`) من FB/IG/Reels/**Meta Ads (OCR)**/**TikTok** وتحديث التفاعل غير المدمّر (`T21`) | ✅ نشط |
| `scripts/ops_validator.py` | مدقق التشغيل المغلق الصادق (حساب المدة، التوكنز والتكلفة، نسبة الاكتمال، فحص `vision_analyzed`/`reels_analyzed`/`comments_quality`، تحذير `PASS_WITH_WARNINGS` لو `posts_scraped=0` على FB نشط، `gemini_diagnostics` شاملة `marketing_synthesizer`، وحفظ `data/ops_telemetry.json`) | ✅ نشط |
| `scripts/marketing_synthesizer.py` | محرك التركيب التسويقي للجناح 3 (`product-marketing` / `power-of-now-marketing-rules`) لتوليد مسودة `Target Personas` و`Consumer Insights` بعقد استشهاد إلزامي (`Citation Contract`) وحالة `مبدئي للتأكيد مع العميل` عبر `gemini_client.py` | ✅ نشط |
| `scripts/agent_evaluator.py` | محرك التقييم المزدوج للوكلاء بصيغة `agent_id` (`Track A` التشغيل + `Track B` القدرات الـ 6 + `Hard Gates` + قاعدة `Ratchet` -> `data/agent_eval_log.json`) | ✅ نشط |
| `scripts/run_batch.py` | مشغّل السحب المتسلسل المعزول للأخطاء (`RUN BATCH`) بفترات راحة بشرية وتسجيل المهام تلقائياً في `data/batch_missions.json` (`T20`) | ✅ نشط |
| `scripts/sync_pon_hub.py` | محرك المزامنة التلقائي الذي يمسح المستودع ويبني `pon-hub/hub-data.js` (متضمن `batch_missions`) بدون تكرار يدوي | ✅ نشط |
| `scripts/serve_pon_hub.py` | خادم HTTP محلي ومزامن تلقائي يخدم مجلد `pon-hub/` فقط بشكل مستقل على `127.0.0.1:8090` | ✅ نشط |
| `scripts/sync_pon_academy.py` | محرك المزامنة المستقل للأكاديمية الذي يبني `pon-academy/academy-data.js` بدون أي اعتماد على `pon-hub/` | ✅ نشط |
| `scripts/serve_pon_academy.py` | خادم HTTP محلي ومزامن تلقائي يخدم مجلد `pon-academy/` فقط بشكل مستقل على `127.0.0.1:8091` | ✅ نشط |
| `scripts/watchlist_reminders.py` | ماسح إشارات المتابعة ومولّد أحداث تقويم Google وملفات `.ics` | ✅ نشط |
| `scripts/backup_supabase.py` | تصدير نسخة احتياطية فورية لجميع جداول Supabase الـ 8 إلى ملف JSON محلي مؤرخ (`backups/`) باستخدام `SUPABASE_SERVICE_ROLE_KEY` | ✅ نشط |
| `scripts/process_watchdog.py` | حارس التجميد المتوافق مع Windows (`CREATE_NEW_PROCESS_GROUP` + `taskkill /PID <pid> /T /F`) لإيقاف أي عملية `yt-dlp`/`ffmpeg`/Chrome معلّقة فوق الحد المسموح (`300s`/ريل، `1500s`/براند) بدون عمليات يتيمة | ✅ نشط |
| `scripts/serve_dashboard.py` | خادم HTTP محلي لفتح `dashboard/index.html` على `127.0.0.1:8080` | ✅ نشط |
| `dashboard/index.html` | لوحة Agent 1 التفاعلية (`v7.0`, RTL، ملف واحد Pure HTML/CSS/JS مع دعم deep-link `?brand=<id>`) + `dashboard/vercel.json` للنشر المعزول برؤوس خصوصية (`noindex, nofollow`) | ✅ نشط |
| `data/batch_missions.json` | سجل مهام الدفعات التشغيلية (`M01` فأعلى — شروط البحث والنتائج والتكلفة وروابط البراندات) | ✅ نشط |
| `data/agent_eval_log.json` | سجل التقييم المزدوج لكل وكيل (`agent_1`, `agent_2`) — المسارين مستقلين + سجل التشغيلات والدفعات | ✅ نشط |
| `docs/AGENT_EVAL_MATRIX.md` | مصفوفة قواعد التقييم المزدوج (`L1`/`L2`/`L3`، القدرات الـ 6، `Hard Gates`، قاعدة `Ratchet`) | ✅ نشط |
| `.agent/skills/` | مهارات الأجنحة الـ 3 (18 مهارة شاملة قواعد المشروع الموحّدة) | ✅ نشط |
| `.agent/workflows/run-agent-1.md` | تدفق تشغيل `RUN AGENT 1` | ✅ نشط |
| `docs/` | شجرة التوثيق الموحدة (`01-inventory/`, `02-architecture/`, `03-outputs-and-usage/`, التقدم، القرارات، الأفكار) | ✅ نشط |
| `pon-hub/` | لوحة المؤسس المستقلة (`pon-hub/index.html` + `hub-data.js` + `design-library.json` + `vercel.json` — 6 تبويبات تشمل `Batch Missions Log` والتقييم المزدوج ومكتبة التصاميم والألوان، ومربوطة تلقائياً بـ GitHub على Vercel مع `no-cache` و`noindex, nofollow`) | ✅ نشط |
| `pon-academy/` | أكاديمية المنظومة المستقلة تماماً (`index.html`, `academy.css`, `academy.js`, `academy-data.js` — صفر روابط متبادلة وصفر `../`) | ✅ نشط |

---

## 2. حزم Python الأساسية (`.venv`)

جميع الاعتماديات الأساسية مثبّتة وموثقة في [`requirements.txt`](../../requirements.txt):
- **المتصفح والأتمتة:** `playwright==1.66.0`, `playwright-stealth==2.0.3`, `patchright==1.64.4`, `Crawl4AI==0.9.6`
- **السوشيال والملفات:** `instaloader==4.16.1`, `beautifulsoup4==4.15.0`, `markitdown==0.1.10`, `requests==2.34.2`
- **الفيديو والصور:** `yt-dlp==2026.12.12`, `faster-whisper==1.2.1`, `av==19.1.0`, `pillow==13.0.0`
- **قاعدة البيانات والبيئة:** `supabase==2.34.1`, `python-dotenv==1.2.4`, `ruff==0.17.7`

---

## 3. روابط الواجهة الأمامية (CDNs في `dashboard/index.html`)

- **الخطوط:** `https://fonts.googleapis.com/css2?family=Cairo:wght@400;500;600;700;800&family=IBM+Plex+Mono:wght@400;500;600&display=swap`
- **الرسوم البيانية:** `https://cdn.jsdelivr.net/npm/chart.js@4.4.3/dist/chart.umd.min.js`

---

## 4. خوادم MCP المتصلة

| الخادم | الاستخدام | النطاق |
|---|---|---|
| `supabase` | إدارة وقراءة الجداول الـ 8 لمشروع `power of now - hermes` (بما فيها `client_briefs`) | Project Ref: `rgxpoeslvulyhrpztfwv` |
| `github` | تتبع المستودع وإدارة الكود | `main` |
| `google-calendar` | مزامنة تذكيرات Watchlist في Stage 5 | التقويم الشخصي (`Africa/Cairo`) |

---

## 5. أسماء متغيرات البيئة (`.env` — الأسماء فقط للأمان)

| اسم المتغير | الحالة في `.env` | الاستخدام |
|---|---|---|
| `GEMINI_API_KEY` | ✅ موجود في `.env` | تحليل الصور/الفيديو عبر Gemini Vision API |
| `SUPABASE_SERVICE_ROLE_KEY` | ✅ موجود في `.env` (`sb_secret_...`) | الكتابة والنسخ الاحتياطي ورفع Storage من سكربتات Python المحلية (محجوب عن الواجهة وGitHub) |
| `SUPABASE_URL` | اختياري (له قيمة افتراضية في الكود) | رابط مشروع Supabase |
| `SUPABASE_ANON_KEY` | اختياري (له قيمة افتراضية في الكود) | مفتاح القراءة العامة وتعديل `client_briefs` من المتصفح |

---

## 6. وضع الأمان و`.gitignore`

- **محمي حالياً:** `.venv/`, `.env`, `.env.*`, `*.key`, `*.pem`, `*credentials*.json`, `*secret*.json`, `.chrome_profile/`, `.playwright/`, `scratch/`, `*.mp3`/`*.mp4`/`*.m4a`/`*.webm`/`*.wav`.
- **تم تحصينه (`T02` ✅ + نشر Vercel):** حظر `backups/`, `tests/`, `.ruff_cache/`, `*.cookies`, `*cookies*.json`, `*.jfif`, `*.tmp`, `.vercel/` لمنع تسرب أي لقطات اختبار أو نسخ احتياطية أو كوكيز أو روابط CLI محلية إلى GitHub.
