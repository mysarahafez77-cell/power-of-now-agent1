# دليل التشغيل والداشبورد والأوامر (`DASHBOARD_AND_COMMANDS.md`)

> دليل المالك اليومي لتشغيل **Agent 1** ولوحة المتابعة محلياً (مصممة وفق مرجع [`power-of-now-ui-rules.md`](../../.agent/skills/power-of-now-ui-rules.md): القواعد السبع لتصميم الداشبوردات العربية RTL وهوية **Soft Agency Neo-Brutalism** بقاعدة الألوان `60-30-10`، وتحكم `dashboard/` و`pon-hub/` و`pon-academy/` المعزولة).

---

## 1. تشغيل لوحة Agent 1 محلياً

1. اضغط مرتين على ملف [`start_dashboard.bat`](../../start_dashboard.bat) في المجلد الرئيسي للمشروع.
2. أو شغّل الأمر التالي في PowerShell:
   ```powershell
   .\.venv\Scripts\python.exe scripts\serve_dashboard.py
   ```
3. تفتح اللوحة مباشرة على المتصفح عبر `http://127.0.0.1:8080/` (محلي بالكامل على جهازك، متصل مباشرة بـ Supabase السحابية).

---

## 2. أوضاع لوحة Agent 1 (`dashboard/index.html` — `v7.5` · 5 Modes)

| الوضع | الاستخدام العملي |
|---|---|
| **1. `رادار السوق` (`Hunter Mode`)** | يبدأ بـ **شريط نبض السوق (`Market Pulse Strip`)** يقارن الإسماعيلية (`local_battlefield`) بمعمل الإلهام (`inspiration_lab`)، يليه رادار الأحداث الحية، جدول المنافسين مع الفلاتر، بنك الـ Hooks، ونافذة `Centered Full Client Brief` بثيمي `Power Mode` و`Obsidian Teal`. |
| **2. `حرب المنافسين` (`Competitive War Room`)** | اختيار **2 إلى 4 براندات** من نفس القطاع في الإسماعيلية لتشغيل محاكاة حرب دليلية من 5 جبهات (الوصول، الريلز، الإعلانات الممولة، ثقة الخرائط، شفافية السعر) + **نقطة ضعف القائد المكشوفة** + لوحة فصل **تحليل المنافسين** عن **تحليل التمايز** (`Table Stakes` / `Battleground` / `White Space` + مصفوفة **`ERRC`**). |
| **3. `صفحتنا` (`Own-Media Mode`)** | غرفة قيادة صفحاتنا الخاصة (أولها صفحة رمضان الإسماعيلية: قلبان، `Hidden Gems`، ألعاب، عروض) مع **تنبيه صدق الصور التخيّلية (`AI-Visual Truth Guardrail`)**، خارطة الـ 30 يوماً، وقود السوق الحي من `Agent 1`، زر نسخ بريف `Agent 2 v2.2`، ومنطقة عرض مخرجات `own_media_*`. |
| **4. `مركز Agent 2` (`Agent 2 Bridge`)** | تجهيز ونسخ حزمة البيانات الخالية من الفقد (`Evidence Package`)، إدارة تشغيلات `agent2_runs` / `agent2_deliverables`، وعرض جميع حقول **`v2.1.0`** المنظمة (`Swap Test`، `Strategy Options`، `Offer Scaffolding`، `Three-Part Hook`، `Beat Sheet`، `Carousel Slides`، وسكريبت إغلاق `Comment → WhatsApp`) مع أزرار نسخ مباشرة. |
| **5. `عرض العميل` (`Client Pitch Mode`)** | وضع عرض نظيف يخفي أدوات التحكم والإدارة ويعرض مؤشرات السوق، أقوى البراندات، وأنجح الـ Hooks أمام العميل. |

---

## 3. دليل الأوامر البشرية (المرجع الحي في [`AGENTS.md`](../../AGENTS.md))

| الأمر | ماذا تفعل عند استخدامه؟ |
|---|---|
| `HELP` / `الأوامر` | عرض جميع الأوامر المتاحة والخطوة القادمة بلغة بسيطة |
| `STATUS` / `الحالة` | معرفة نسبة الإنجاز الحالية والمهمة القادمة من سجل التقدم |
| `RESUME` / `كمّل` | استئناف الشغل في أي محادثة جديدة من آخر نقطة توقفنا عندها |
| `UNDO` / `ارجع خطوة` | التراجع الآمن عن آخر خطوة معتمدة مع تحديث التوثيق |
| `RUN AGENT 1 <رابط أو اسم>` | سحب بيانات براند كامل (FB/IG/TikTok + صور + إعلانات + خرائط) وإخراج بطاقة تحقق التشغيل |
| `RUN BATCH <روابط>` | سحب عدة براندات بالتسلسل مع راحة بشرية وعزل الأخطاء |
| `ADD SCREENSHOTS <براند>` | إرسال سكرين شوتس (منيو، أسعار، تعليقات) لقراءتها ودمجها بدون حذف البيانات الحالية عبر `.\.venv\Scripts\python.exe scripts\ingest_screenshots.py --brand "<NAME>" --path "<PATH>" --save-db` (أو `--add-screenshots` في `scrapers.py`) |
| `FIX UI <وصف>` | تعديل أو تحسين في شكل أو تجربة اللوحة |
| `QUICK FIX <وصف>` | إصلاح عطل محدد بسرعة بدون إجراءات ثقيلة غير لازمة |
| `REFRESH LOGIN` | فتح متصفح Chrome لتجديد تسجيل الدخول في فيسبوك وإنستجرام |
| `BACKUP` | حفظ نسخة احتياطية كاملة من الجداول الـ **11** (`9` جداول `Agent 1` + `agent2_runs` + `agent2_deliverables`) على جهازك عبر `.\.venv\Scripts\python.exe scripts\backup_supabase.py` في مجلد `backups/` (غير مرفوع لـ GitHub) |

> **التقرير الموحّد (`AGENTS.md`):** كل مهمة نهائية تُسلَّم بصيغة الـ **6 بنود** (نتيجة المهمة %، موقف الخطة، مراجعة الـ KPIs، ملخص التنفيذ والـ Workflow، المهارات المستخدمة، المفيد مقابل غير المفيد + `القرار المطلوب` عند اللزوم).
> **أمان مسح القاعدة (`Reset DB`):** زر تصفير قاعدة البيانات داخل لوحة `Agent 1` محمي بتأكيد مزدوج (نافذة تحذير تسأل عن أخذ `BACKUP` أولاً + مطالبة صريحة بكتابة كلمة `DELETE` بالإنجليزية).

---

## 4. التحقق التشغيلي (`Ops Validator` و`RUN BATCH` — ✅ مفعّل `T09`)

كل تشغيل لأمر `RUN AGENT 1` (`--url`) أو `RUN BATCH` (`scripts/run_batch.py` أو `--batch`) ينتهي أوتوماتيكياً ببطاقة تحقق تُسجل في `data/ops_telemetry.json` وتظهر في `pon-hub` وتوضح:
1. مدة التشغيل الكلية ولكل منصة.
2. استهلاك التوكنز (`usageMetadata`) والتكلفة التقديرية بالدولار.
3. نسبة اكتمال الأدلة مع تشخيص أي حقل فارغ (`No Account` / `Session Expired / Needs REFRESH LOGIN` / `Scrape Error`).
4. المهارات والوحدات التي اشتغلت فعلياً (`Skills Used`) مقابل المتخطاة.
5. الحكم النهائي: `✅ PASS` / `⚠️ PARTIAL` / `❌ FAIL`.

---

## 5. التحديث التلقائي للوحة المؤسس (`scripts/sync_pon_hub.py` — ✅ مفعّل `T12`)

عند إتمام أي مهمة أو تشغيل، يتم تنفيذ:
```powershell
.\.venv\Scripts\python.exe scripts\sync_pon_hub.py
```
لتحديث `pon-hub/hub-data.js` تلقائياً بآخر الأوامر، والمهارات، ونسبة الإنجاز، والقرارات، والمشاكل وحلولها، وسجلات التشغيل (بدون أي مفاتيح سرية).

### تشغيل الأنظمة الأربعة المستقلة (صفر روابط متبادلة — `T29`)
كل نظام يعمل في مجلد مستقل وبياناته ومنفذه الخاص:
1. **لوحة `Agent 1` (`dashboard/`):** عبر `start_dashboard.bat` أو `scripts/serve_dashboard.py` على `http://127.0.0.1:8080/`.
2. **لوحة المؤسس `pon-hub` (`pon-hub/`):** عبر `start_pon_hub.bat` أو `scripts/serve_pon_hub.py` على `http://127.0.0.1:8090/` (تخدم `pon-hub/` فقط وتقرأ `hub-data.js` فقط). داخل التبويب **5** يظهر **سجل ومهام الدفعات (`Batch Missions Log`)** بالأسماء والمعرّفات النصية فقط بدون روابط للداشبورد، وداخل التبويب **6** تظهر **مكتبة التصاميم والألوان (`design-library.json`)** بـ 7 أنماط، 13 باليت `60-30-10` مفحوصة بتباين `WCAG`، 6 حِزم خطوط RTL/EN، معاينات حيّة، أزرار نسخ `CSS/JSON/وصف للأيجنت`، وتتبع `used_in` مع قاعدة منع التكرار المتتالي في `power-of-now-ui-rules.md`.
3. **الأكاديمية التفاعلية `pon-academy` (`pon-academy/`):** عبر `start_pon_academy.bat` أو `scripts/serve_pon_academy.py` على `http://127.0.0.1:8091/` (تخدم `pon-academy/` فقط وتحدّث وتقرأ ملفها المستقل `academy-data.js` فقط عبر `scripts/sync_pon_academy.py`) بـ 3 أوضاع:
   - **خريطة حية للـ Workflow** (الأجنحة، المهارات، الأوامر، التوجيه الشرطي، السكربتات، و`Doc-Sync Map`).
   - **لعبة "أنت الـ Orchestrator"** (سيناريوهات حقيقية لاختيار الأمر والجناح وما يتم تخطيه مع نقاط فورية).
   - **لعبة "اقفش الغلطة"** (تشخيص حالات حقيقية مسحوبة من `ops_telemetry.json` وسجل الأعطال الفعلي).
4. **لوحة تتبع فحص وتطوير `Agent 2` (`agent2-tracker/`):** عبر `start_agent2_tracker.bat` أو `scripts/serve_agent2_tracker.py` على `http://127.0.0.1:8092/` (معزولة تماماً، بدون أي روابط متبادلة، وتصدر `docs/AGENT_2_PROGRESS.md` ونسخ JSON احتياطية؛ وتضم `agent2-tracker/vercel.json` للنشر المستقل الاختياري على Vercel).

---

## 6. النشر السحابي الآمن على Vercel (للوصول من الموبايل)

لفتح لوحة `Agent 1` ولوحة المؤسس `pon-hub` من الموبايل بأمان مع الحفاظ على **الفصل الكامل (`T29`)**، يُنشر كل مجلد كمشروع Vercel مستقل من نفس مستودع GitHub (`mysarahafez77-cell/power-of-now-agent1`) بدون أي `vercel.json` مشترك في الجذر:

1. **مشروع 1 — `pon-dashboard`:**
   - **Root Directory:** `dashboard`
   - **Framework Preset:** `Other`
   - **Build Command:** فارغ | **Output Directory:** `.`
   - يستخدم [`dashboard/vercel.json`](../../dashboard/vercel.json) لإضافة رؤوس الخصوصية والأمان (`X-Robots-Tag: noindex, nofollow`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `X-Content-Type-Options: nosniff`).
2. **مشروع 2 — `pon-hub`:**
   - **Root Directory:** `pon-hub`
   - **Framework Preset:** `Other`
   - **Build Command:** فارغ | **Output Directory:** `.`
   - يستخدم [`pon-hub/vercel.json`](../../pon-hub/vercel.json) لنفس رؤوس الخصوصية بالإضافة إلى `Cache-Control: no-cache, must-revalidate` لملفي `hub-data.js` و`design-library.json` لتحديث البيانات فوراً على الموبايل.
3. **تفعيل الحماية (مجاني على خطة Hobby):**
   - في كل مشروع: **Settings → Deployment Protection → Vercel Authentication → `All Deployments` → Save** (يحمي روابط Production وPreview معاً بتسجيل دخول حساب Vercel الخاص بالمالك).
4. **التحديث التلقائي على الموبايل:**
   - بعد كل تشغيل لـ `scripts/sync_pon_hub.py` و`git push origin main` (قاعدة `T23`)، يُعاد نشر `pon-hub` تلقائياً خلال ثوانٍ، بينما تقرأ `dashboard` البيانات الحيّة من Supabase مباشرة.
