# متابعة تقدم Agent 2 (`AGENT_2_PROGRESS.md`)

> المرجع الحي لمسار تدقيق وتطوير **Agent 2** عبر 3 محاور منفصلة (`Agent` | `Workflow` | `Skills + M1–M6`)، وبروتوكول استخراج النصوص الدقيقة (`Exact Fit Text Extraction`) بـ **⛔ بوابة موافقة المالك**، ومقارنة **قبل vs بعد** على **7 براندات** بطبقتي تقييم (`Layer A: Hygiene Guardrails` + `Layer B: 6 Marketing Agency Standards`).

---

## ملخص التقدم
- **الإنجاز الكلي:** `8 / 10` (`80%`)
- **المرحلة النشطة:** `المرحلة 4 — Iteration (Delta Loop)`
- **المهمة التالية:** `A2-09` — إعادة تشغيل `Agent 2 v2.1.0` على نفس الـ 7 براندات (جولة 2) وتحديث الداشبورد، بعد اعتماد رفع تعديلات `A2-08`
- **آخر تحديث:** `2026-12-27`
- **لوحة التتبع التفاعلية المستقلة:** `agent2-tracker/` (`http://127.0.0.1:8092/`)

---

## خطة التنفيذ (`A2-01` – `A2-10`)

| ID | المرحلة | المهمة | الحالة | بوابة | ملاحظات / دليل |
|---|---|---|---|---|---|
| `A2-01` | المرحلة 1 (Run — Baseline) | إنشاء ملف المتابعة الحي `docs/AGENT_2_PROGRESS.md` ولوحة التتبع التفاعلية `agent2-tracker/` وتحديثها بعد كل خطوة | ✅ DONE | — | Commit `b61adeb` على `origin/main` — لوحة معزولة بالكامل (`T29` + `T28`) بتاريخ `2026-12-27` |
| `A2-02` | المرحلة 1 (Run — Baseline) | سحب الـ 3 براندات الجدد بـ `Agent 1` (`Roots`, `Noi.eg`, `Antiguo`) بعد تأكيد روابطهم مع المالك (+ أي سكرين شوتس يدوية لو لزم) | ✅ DONE | تأكيد الروابط | `M06` (`68e8833`: `3/3 PASS`) + `M07` (`81f97f3`: `2/2 PASS 100%` — إضافة IG لـ `Roots` و`Noi.eg` وضبط تصنيف `Roots`؛ بدون سكرين شوتس) |
| `A2-03` | المرحلة 1 (Run — Baseline) | تشغيل `Agent 2` الكامل على الـ 7 براندات وتثبيت **جولة 1 (`Baseline`)** على الداشبورد | ✅ DONE | — | Commit `c192988` على `origin/main` — `7/7` براندات × `6` مخرجات = **`42` مخرجاً** في Supabase + إصلاح `evidence_package_adapter.py` |
| `A2-04` | المرحلة 2 (Audit) | فحص الـ 7 براندات بمسطرة الطبقتين (أ: منع الهبد + ب: معايير الوكالة الـ 6) وتسجيل درجات وملاحظات جولة 1 | ✅ DONE | — | Commit `2077d98` على `origin/main` — `Layer A`: **`0/7`** · `Layer B`: **`2.5/5`** (`106/210`) |
| `A2-05` | المرحلة 3 (Synthesis) | تشخيص الفجوات مقسّمة بالضبط لـ: **`Agent` \| `Workflow` \| `Skills`** (على المحطات `M1–M6`) | ✅ DONE | — | Commit `2b8950a` على `origin/main` — `3` فجوات `Agent` + `4` فجوات `Workflow` + `5` مهارات حرجة و`10` تحتاج تطوير |
| `A2-06` | المرحلة 3 (Synthesis) | البحث في `References v8/v12` و`GitHub` والاتفاق مع المالك على الـ Skills الخارجية التي ستُقرأ | ✅ DONE | موافقة المصادر | تم اعتماد قراءة جميع الـ `10` مستودعات (`17` ملفاً) بقرار المالك وتحميلها وقراءتها بالكامل |
| `A2-07` | المرحلة 3 (Synthesis) | قراءة ملفات الـ Skills المختارة سطر بسطر واستخراج النصوص الدقيقة (`Exact Fit Texts`) التي تحل الفجوات وعرضها في **⛔ بوابة الموافقة** | ✅ DONE | ⛔ بوابة موافقة المالك | Commit `f821c99` على `origin/main` — موافقة المالك (`Dn`) على الـ **`14` بنداً** (`EX-01`–`EX-13` مع فصل `EX-09a/b`) في [`AGENT_2_EXTRACTION_GATE.md`](AGENT_2_EXTRACTION_GATE.md) |
| `A2-08` | المرحلة 4 (Iteration — Delta Loop) | تطبيق النصوص والتعديلات المعتمدة على `Agent` / `Workflow` / `Skills` | ✅ DONE | — | طُبّقت `14/14` بنود على `Agent 2 v2.1.0` (`12` ملفاً داخل `power-of-now-agent2/` + `references/stage03-v2.1-schema.json` + `7/7` ملفات `learning_log.json` معزولة). التحقق: `verify_a208.py` = `0 failures` *(بانتظار موافقة المالك على الـ commit/push)* |
| `A2-09` | المرحلة 4 (Iteration — Delta Loop) | إعادة تشغيل `Agent 2` على نفس الـ 7 براندات (**جولة 2**) وتحديث الداشبورد | ⏳ PENDING | — | نفس الـ 7 براندات لضمان عدالة المقارنة |
| `A2-10` | المرحلة 4 (Iteration — Delta Loop) | إصدار جدول المقارنة النهائي (**قبل vs بعد** على الطبقتين أ + ب) وملخص التطور (`Changelog`) | ⏳ PENDING | — | يُستخرج من لوحة `agent2-tracker/` بعد اكتمال جولة 2 |

---

## البراندات الـ 7 المستهدفة (`Ismailia Cohort`)

| البراند | القطاع | التصنيف الفرعي | حالة `Agent 1` | جولة 1 (`Baseline`) | جولة 2 (`Post-Upgrade`) |
|---|---|---|---|---|---|
| `Arabawy` | مطعم | `Food & Beverage` | ✅ مسحوب | رسوب أ (`3/4`) · **`2.7/5`** (`16/30`) | لم يُفحص بعد |
| `Gemo Burger` | مطعم | `Takeaway & Fast Food` | ✅ مسحوب | رسوب أ (`3/4`) · **`2.5/5`** (`15/30`) | لم يُفحص بعد |
| `Frio Coffee House` | كافيه | `Cafes & Specialty Coffee` | ✅ مسحوب (`6` إعلانات Meta + رابط IG `_u/` مكسور) | رسوب أ (`3/4`) · **`2.7/5`** (`16/30`) | لم يُفحص بعد |
| `Slava Clothing` | ملابس | `Men's Casual Wear` | ✅ مسحوب | رسوب أ (`3/4`) · **`2.8/5`** (`17/30`) | لم يُفحص بعد |
| `Roots` | كافيه | `Cafes & Specialty Coffee` | ✅ `M06+M07` — `PASS 100%` (FB `13K`, **IG `27.1K`**, `60` صنف منيو محفوظ, 3 ريلز, Maps `4.6`, `2` تعليق) | رسوب أ (`3/4`) · **`2.3/5`** (`14/30`) | لم يُفحص بعد |
| `Noi.eg` | كافيه | `Cafes & Specialty Coffee` | ✅ `M06+M07` — `PASS 100%` (FB `10K`, **IG `36.1K`**, 3 ريلز IG, `hidden_dm`, Maps `4.6`, **`5` تعليقات**) | رسوب أ (`3/4`) · **`2.2/5`** (`13/30`) | لم يُفحص بعد |
| `Antiguo` | ملابس | `Clothing & Fashion` | ✅ `M06` — `PASS 100%` (FB `3.5K`, **IG `46.1K`**, `hidden_dm`, Maps `5.0`, 3 ريلز, `1` تعليق) | رسوب أ (`3/4`) · **`2.5/5`** (`15/30`) | لم يُفحص بعد |

---

## نتائج فحص جولة 1 (`A2-04` — الطبقتان أ + ب)

### 1) الطبقة (أ) — حواجز الأمان ومنع الهبد (`Pass / Fail` صارم)
| الحاجز | النتيجة عبر الـ 7 براندات | السبب / الدليل |
|---|---|---|
| توثيق الأدلة `100%` وفصل الحقيقة عن الاستنتاج | ✅ **`7 / 7`** | كل ملف يحتوي مصفوفة `fact_vs_inference` بمصادر `Agent 1` |
| صفر افتراضات أو أرقام مخترعة | ✅ **`7 / 7`** | `[Human Entry Required]` للميزانيات/الأسعار وحماية `archived_price=True` |
| صفر كليشيهات AI (`ai-tells.md`) | ❌ **`0 / 7`** | خرق **Rule 8** (`—` داخل `copy_caption` القصير)، **Rule 1** (`Not X — Y` في الرد على الاعتراضات مثل «مش بنبيع لك وصول — بنبدأ…» / «مش بنطلب ريتينر — بنبدأ…» / «مش هنلمس روح Noi — هنركّب بس…»)، و**Second-Gen Tell** (`Perfect Balance`: نفس القالب ذي 4 Sub-Campaigns و6 شرائح لكل الـ 7 براندات) |
| احترام النشاط (`Sector Guard`) و`VoC < 5` | ✅ **`7 / 7`** | `Slava` و`Antiguo` يتخطيان `fnb-menu-engineering`؛ `Frio`/`Roots`/`Antiguo` موسومة `provisional`؛ `Noi.eg` يحذّر من ضوضاء المجاملات |

### 2) الطبقة (ب) — معايير قوة وكالة التسويق (`1–5` بالأدلة)
| البراند | القطاع | زاوية الدخول | اختبار التبديل | اقتصاديات العرض | ترابط القمع | جاهزية التنفيذ | قوة البيع | المجموع | المتوسط |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `Arabawy` | مطعم | `4` | `2` | `2` | `2` | `3` | `3` | `16/30` | **`2.7`** |
| `Gemo Burger` | مطعم | `4` | `2` | `2` | `2` | `2` | `3` | `15/30` | **`2.5`** |
| `Frio Coffee House` | كافيه | `4` | `3` | `2` | `2` | `2` | `3` | `16/30` | **`2.7`** |
| `Slava Clothing` | ملابس | `4` | `3` | `2` | `2` | `3` | `3` | `17/30` | **`2.8`** |
| `Roots` | كافيه | `3` | `3` | `2` | `2` | `2` | `2` | `14/30` | **`2.3`** |
| `Noi.eg` | كافيه | `3` | `3` | `1` | `2` | `2` | `2` | `13/30` | **`2.2`** |
| `Antiguo` | ملابس | `4` | `2` | `2` | `2` | `2` | `3` | `15/30` | **`2.5`** |
| **متوسط الدفعة** | **7 براندات** | **`3.7`** | **`2.6`** | **`1.9`** | **`2.0`** | **`2.3`** | **`2.7`** | **`106/210`** | **`2.5 / 5`** |

### 3) أبرز الفجوات المنهجية المرصودة (تسلَّم مباشرةً إلى `A2-05`)
1. **اقتصاديات العرض (`1.9/5` — الأضعف):** غياب هيكلة عروض القطاع الفعلية (مطعم: كومبو/وجبة عائلية/add-ons؛ كافيه: مشروب+صنف/أوقات ركود/باقة بن تجزئة لمحمصة `Roots`؛ ملابس: طقم/استبدال/حد شحن مجاني بدون حرق سعر).
2. **ترابط القمع وإغلاق البيعة (`2.0/5` — الثاني ضعفاً):** كل الـ 7 مخرجات *تعد* بـ `Reply System` في الـ `Sub-Campaign` لكنها تُسلّم **`0` سكريبت رد كومنت أو واتساب جاهز للنسخ**.
3. **جاهزية التنفيذ الفوري (`2.3/5`):** خانة `creative_prompt` في كروت المحتوى الـ 3 تُكتب كبرومبت إنجليزي لمولّد صور AI بدل **Shot List / Beat Sheet مصري للموبايل** رغم استدعاء مهارة `video`.
4. **اختبار التبديل (`2.6/5`) وقالب `Perfect Balance`:** نفس هيكل الـ 4 `Sub-Campaigns` ونفس قوس الـ 6 شرائح والاعتراضات المكررة يظهر في كل البراندات، ما يضعف التمايز (`Swap Test`) ويُعد خرقاً لنبرة الإنسان الحقيقية (`ai-tells.md`).
5. **انحراف `ai-tells.md` (`0/7` نجاح صارم):** استخدام `—` في الكابشنز القصيرة وبناء الاعتراضات بصيغة `Not X — Y`.

---

## المحاور الـ 3 للفحص والتطوير (`Phase 3 — Synthesis`)

1. **محور `Agent` (`power-of-now-agent2/SKILL.md`):**
   - هل يفكر كـ `Senior Marketing Strategist` في وكالة يوازن بين المكسب التجاري وقدرة تشغيل المحل وسلوك المشتري المصري، أم يكتفي بتلخيص الداتا؟
   - هل قواعد الحوكمة (فصل الحقيقة عن الاستنتاج، منع الهبد، تعدد البدائل الاستراتيجية بالمقايضة) تعمل دون تكتيف إبداعه التسويقي؟
2. **محور `Workflow` (ترتيب التشغيل وتسليم الداتا):**
   - هل ترتيب تشغيل المهارات (`Routing`) منطقي بلا تكرار أو فجوات؟ (`التشخيص → التموضع → الحملة الأم → المحتوى والكرييتف → سكريبت الإغلاق وحقيبة البيع`).
   - هل `Conditional Routing` يوفّر الوقت ويشغّل المهارات المناسبة لكل قطاع (`مطعم` vs `كافيه` vs `ملابس`)؟
   - هل حلقة الذاكرة (`learning_log.json`) والمقارنة (`Delta-Loop`) مربوطتان في المسار بشكل صحيح؟
3. **محور `Skills` مربوطاً بـ 6 محطات شغل وكالة التسويق (`M1–M6`):**

| المحطة | المهارات المسؤولة | السؤال الذي يعلي القيمة |
|---|---|---|
| **M1 — تشخيص الحقيقة وتسريب المبيعات** | `customer-research`, `competitive-intelligence`, `market-research` *(+ `market-sizing` عند التوسّع فقط)* | هل لقطنا «فين الفلوس/الزباين بتضيع بالظبط» في الصفحة والخرائط والمنافسين، ولا طلعنا ملاحظات سطحية؟ |
| **M2 — الشرائح والتموضع التنافسي** | `consumer-segmentation`, `positioning`, `brand-management` | هل التموضع يخلّي الزبون يختار البراند ده تحديداً في الإسماعيلية؟ وهل ينجح في `Swap Test`؟ |
| **M3 — هندسة العرض والمنطق التجاري للقطاع** | `marketing-strategy`, `opportunity-analysis`, `fnb-menu-engineering`, `retail-and-store-growth` | هل العرض مربح ومفصّل على اقتصاديات القطاع بدون حرق سعر/هامش؟ |
| **M4 — معمارية الحملة ومسار التحويل** | `marketing-plan`, `content-calendar`, `production-brief` | هل `Master Campaign → Sub-Campaigns → 3-Phase Funnel` مترابطة من `Trigger` إلى `Engagement` إلى `Conversion`؟ |
| **M5 — الإبداع، الكوبي، وإغلاق البيعة** | `ad-creative`, `copywriting`, `video` | هل الهوك يوقف السكرول فعلاً؟ وهل الكابشن يسلّم لوجهة طلب واضحة + سكريبت رد في الكومنت/الواتساب يقفل الأوردر فوراً؟ |
| **M6 — إقناع العميل والقياس والتعلّم** | `sales-enablement`, `performance-analysis`, `compound-learning` | هل الـ `Demo` ورسالة `Pitch-the-Fix` والرد على الاعتراضات تقنع صاحب المحل يبدأ معنا بـ `Entry-Wedge Z`؟ |

> إجمالي المهارات: `19` مهارة موزعة على `M1–M6` + `market-sizing` (`On-Demand` عند التوسّع فقط) = **`20` مهارة** في `power-of-now-agent2/.agent/skills/`.

---

## نتائج تشخيص المحاور الـ 3 (`A2-05` — `Agent` | `Workflow` | `Skills × M1–M6`)

### 1) محور `Agent` (`power-of-now-agent2/SKILL.md`)
| الكود | الخطورة | الفجوة | الدليل من جولة 1 |
|---|---|---|---|
| `G-AG-01` | عالية | غياب قاعدة `Commercial Scaffolding with Placeholders` | بوابة `No Assumptions` / `Food Cost %` شلّت تصميم العروض (`1.9/5`) بدل بناء الهيكل التجاري بـ `[سعر يُؤكَّد]` للأرقام فقط |
| `G-AG-02` | عالية | غياب حقل إلزامي لبدائل الاستراتيجية بالمقايضة (`strategy_options`) | `0/7` مخرجات قدّمت `2–3` بدائل بمكسب/مخاطرة/متطلب رغم وجود القاعدة #5 |
| `G-AG-03` | متوسطة | غياب حظر صريح على `Template Cloning / Perfect Balance` | تكرار نفس الـ `4 Sub-Campaigns` والـ `6 شرائح` عبر الـ 7 براندات (`Swap Test: 2.6/5` و`ai-tells: 0/7`) |

### 2) محور `Workflow` (ترتيب التشغيل وعقد المخرجات والذاكرة)
| الكود | الخطورة | الفجوة | الملف المستهدف |
|---|---|---|---|
| `G-WF-01` | عالية | عنق زجاجة في عقد `content_cards_3phase` يُسقط `3-Part Hook` و`Shot List` العربي وسكريبتات الرد ويكتفي بـ `creative_prompt` إنجليزي | `SKILL.md` + `stage03-v2 JSON schema` |
| `G-WF-02` | عالية | غياب تفريع `Conditional Routing` إلى 3 قطاعات اقتصادية (`مطعم` vs `كافيه/محمصة` vs `ملابس`) | `SKILL.md` |
| `G-WF-03` | متوسطة | `0/7` ملفات `learning_log.json` مُنشأة فعلياً — حلقة `Delta-Loop` غير مربوطة عملياً | `compound-learning/SKILL.md` |
| `G-WF-04` | بسيطة | تكرار قديم لجدول `Mobile Shot Lists` داخل `production-brief` رغم ملكية `video` الحصرية + غياب فحص `ai-tells` الإلزامي قبل الحفظ | `production-brief/SKILL.md` |

### 3) محور `Skills` على محطات الوكالة الست (`M1–M6` — `20` مهارة)
| المحطة | مطاعم | كافيهات | ملابس | المهارات الحرجة (`Critical Gap`) | تحتاج تطوير (`Needs Upgrade`) |
|---|---:|---:|---:|---|---|
| **M1** — تشخيص الحقيقة | `4` | `3` | `4` | — | `customer-research`, `market-research` *(قوية: `competitive-intelligence`)* |
| **M2** — الشرائح والتموضع | `2` | `3` | `2` | **`positioning`** | `consumer-segmentation` *(`brand-management`: متخطّاة)* |
| **M3** — هندسة العرض (الأضعف `1.9`) | `2` | **`1`** | `2` | **`fnb-menu-engineering`**, **`retail-and-store-growth`** | `marketing-strategy` *(قوية: `opportunity-analysis`)* |
| **M4** — معمارية الحملة | `2` | `2` | `2` | — | `marketing-plan`, `content-calendar`, `production-brief` |
| **M5** — الإبداع والكوبي والإغلاق (`2.0–2.3`) | `2` | `2` | `2` | **`copywriting`**, **`video`** | `ad-creative` |
| **M6** — البيع والقياس والتعلّم | `3` | `2` | `3` | — | `sales-enablement`, `compound-learning` *(`performance-analysis`: مؤجّلة)* |

- **أولوية البحث في `A2-06` (`References v8` و`GitHub`):** (1) `M3` اقتصاديات الكافيه/المحامص والملابس، (2) `M5` سكريبتات إغلاق الكومنت/الواتساب و`Beat Sheet` موبايل عربي وفحص `ai-tells`، (3) `M2` اختبار `Swap Test` ومواقف الشراء، (4) `M6` تطوير اعتراضات ومقترح الوكالة المصري.

---

## بروتوكول استخراج النصوص الدقيقة (`Exact Fit Text Extraction`)
1. تحديد الفجوة بالدليل من تجربة الـ 7 براندات.
2. البحث وعرض المهارات المرشحة من `references-dashboard-v8` و`GitHub` والاتفاق مع المالك على الملفات.
3. قراءة ملفات الـ Skills الفعلية سطر بسطر واستخراج النص المناسب (`Framework` / `Checklist` / `Template`) وتطويعه للسوق المصري وحوكمتنا.
4. **⛔ بوابة موافقة المالك:** عرض `(المشكلة ← المصدر ← النص المستخرج بالضبط وسبب اختياره)` — ولا يُعدَّل أي حرف في `Agent 2` بدون موافقة صريحة.

---

### قائمة المصادر المرشّحة (`A2-06` — `C1–C10` بانتظار موافقتك قبل القراءة في `A2-07`)
> تم التحقق من وجود `references-dashboard-v12.html` (`140.5 KB` — أحدث من `v8`) على Google Drive والتحقق من مسارات الملفات الفعلية عبر GitHub API.

| الكود | المحور / الفجوة | المصدر (`Repo`) | الملفات المرشحة للقراءة في `A2-07` | لماذا تحل الفجوة؟ |
|---|---|---|---|---|
| `C1` | `Agent` (`G-AG-01/02/03`) | `sushpadhye6789/retail-marketing-skills` | `skills/marketing-first-principles/SKILL.md` + `skills/strategy-consistency-check/SKILL.md` | عقلية استراتيجي تجاري ومنع تضارب/نسخ القالب عبر البراندات |
| `C2` | **`M3` (`1.9/5` — الأضعف)** | `coreyhaines31/marketingskills` | `skills/offers/SKILL.md` | صياغة القيمة، التجميع (`Bundling`)، وتقليل مخاطرة العميل بدون حرق سعر |
| `C3` | **`M3` (كافيه/محمصة + ملابس)** | `sushpadhye6789/retail-marketing-skills` | `skills/offers/SKILL.md` + `skills/pricing/SKILL.md` + `skills/overstock/SKILL.md` | اقتصاديات التجزئة والملابس (`Outfit Bundle`, شحن/استبدال) وعروض أوقات الركود |
| `C4` | **`M2` (`Swap Test: 2.6/5`)** | `boringmarketer/boring-marketing-skills` | `skills/positioning-angles/SKILL.md` | زوايا تميّز محلية غير قابلة للتبديل مع المنافس |
| `C5` | **`M2` (تموضع ضد منافس بالاسم)** | `Fearofsnakes/pmm-skillset` + `sushpadhye6789/retail-marketing-skills` | `skills/tier-1/positioning-audit/SKILL.md` + `skills/moat-builder/SKILL.md` | بوابة رفض التموضع العام وبناء ميزة محلية ضد منافس محدد في الإسماعيلية |
| `C6` | **`M5` (إغلاق واتساب/`DM`: `2.0/5`)** | `arnabbagxd/Brand-building-skills` | `skills/whatsapp-marketing/SKILL.md` | قوالب إغلاق `Comment → DM → WhatsApp` في 3 رسائل قصيرة |
| `C7` | **`M5` (هوك + كاروسيل + كوبي)** | `boringmarketer/boring-marketing-skills` + `msitarzewski/agency-agents` | `skills/direct-response-copy/SKILL.md` + `marketing/marketing-carousel-growth-engine.md` | هوكات توقف السكرول وبنية كاروسيل بيعية مباشرة |
| `C8` | **`Layer A` (`ai-tells: 0/7`) + `G-WF-04`** | `sushpadhye6789/retail-marketing-skills` + `heydamir/unslop` | `skills/no-ai-slop/SKILL.md` + `heydamir/unslop` | بوابة إلزامية قبل الحفظ لمنع `—` و`Not X—Y` و`Perfect Balance` |
| `C9` | **`M6` (`Pitch: 2.7/5` + اعتراضات)** | `boringmarketer/boring-marketing-skills` + `coreyhaines31/marketingskills` | `skills/pitch-the-fix/SKILL.md` + `skills/sales-enablement/SKILL.md` | تطوير عرض قبل/بعد ملموس و5 اعتراضات سوق مصري كاملة |
| `C10` | **`M1` (جودة `VoC` — `Noi.eg`)** | `Fearofsnakes/pmm-skillset` | `skills/tier-2/voc-synthesis/SKILL.md` | فصل إشارات الشراء والألم عن المجاملات قبل احتساب `VoC >= 5` |

---

## بطاقة المقارنة المطوّرة (`Before vs. After` — طبقتان)

### الطبقة (أ) — حواجز الأمان ومنع الهبد (`Hygiene Guardrails` — نجاح/رسوب صارم)
1. توثيق الأدلة `100%` وفصل الحقيقة عن الاستنتاج.
2. صفر افتراضات أو أرقام مخترعة.
3. صفر كليشيهات AI (`ai-tells.md`).
4. احترام النشاط (`Sector Guard`) واحترام قلة التعليقات (`VoC < 5`).

### الطبقة (ب) — معايير قوة وكالة التسويق (`1–5` بالأدلة)
1. **حدة التشخيص وزاوية الدخول (`Entry-Wedge Z`)**
2. **قوة التموضع (`Swap Test`)**
3. **ذكاء العرض واقتصاديات القطاع (`Offer & Sector Economics`)**
4. **ترابط القمع للنهاية (`Hook → Copy → Destination → Reply Closing`)**
5. **جاهزية التنفيذ الفوري (`Execution Readiness`)**
6. **قوة البيع للوكالة (`Pitch Convincingness`)**
- **+ سطر الخلاصة (`Delta Summary`):** ما الذي تغيّر فعلياً في مخرج البراند على الداشبورد بين جولة 1 وجولة 2؟

---

## سجل التطور والنصوص المعتمدة (`Changelog` — `Agent 2 v2.0.0 → v2.1.0`)

- **`2026-12-27` — `A2-07` ✅ DONE (`f821c99` على `origin/main`):** اعتماد المالك (`Dn`) للـ `14` بنداً (`EX-01`–`EX-13` مع `EX-09a`/`EX-09b`) في [`AGENT_2_EXTRACTION_GATE.md`](AGENT_2_EXTRACTION_GATE.md) بعد مراجعة الـ Chief Orchestrator المستقلة.
- **`2026-12-27` — `A2-08` ✅ DONE (محلياً — بانتظار موافقة المالك على الـ commit/push):** ترقية **`power-of-now-agent2`** من `v2.0.0` إلى **`v2.1.0`** (`12` ملفاً معدلاً + `1` ملف Schema جديد + `7` ملفات `learning_log.json` محلية git-ignored):
  1. `power-of-now-agent2/SKILL.md` (`2.0.0 → 2.1.0`): إضافة `EX-01` (`§2.1`: `Offer Scaffolding`، جدول `strategy_options`، منع نسخ القوالب)، `EX-08` (`### ط)`: عقد `content_cards_3phase` وتوجيه 3 قطاعات)، وتحديث صف `production-brief` للإحالة إلى `video`.
  2. `power-of-now-agent2/references/stage03-v2.1-schema.json` (جديد): عقد JSON متوافق إضافياً بالكامل مع `scripts/sync_agent2_to_supabase.py` و`dashboard/index.html` ويُلزم بكل الحقول الجديدة (`strategy_options`, `offer_scaffolding`, `three_part_hook`, `arabic_mobile_shot_list`, `carousel_outline`, `comment_reply_script`, `whatsapp_closing_flow`, `two_line_before_after_teardown`, `delta_loop_closeout`, `anti_slop_gate_audit`).
  3. `.agent/skills/fnb-menu-engineering/SKILL.md` (`1.0.0 → 1.1.0`): `EX-02` (`§3.1` مسار الكافيه والمحمصة + سلم `Good-Better-Best` للمطاعم + `No Discount-to-Acquire`).
  4. `.agent/skills/retail-and-store-growth/SKILL.md` (`1.0.0 → 1.1.0`): `EX-03` (`§3.1` `Outfit Bundle`, `Size/Exchange Risk-Reversal`, `Free-Shipping AOV Threshold`, تشخيص 5 أسباب ركود المقاسات).
  5. `.agent/skills/positioning/SKILL.md` (`1.0.0 → 1.1.0`): `EX-04` (`§2.1` **المالك الوحيد لـ `Named-Competitor Swap Test`** + `Claim Gate`) + `EX-05` (`§2.2` `Moment Split` + مولّدات الزوايا الـ 8).
  6. `.agent/skills/marketing-strategy/SKILL.md` (`1.0.0 → 1.1.0`): `EX-06` (`§1.1` المبادئ الأولى + `Local B2C Moat Check` + تدقيق الأولويات).
  7. `.agent/skills/customer-research/SKILL.md` (`1.0.0 → 1.1.0`): `EX-07` (`§2.1` فلترة `Noise / Weak Interest / Substantive Signal` قبل `VoC >= 5`).
  8. `.agent/skills/compound-learning/SKILL.md` (`1.0.0 → 1.1.0`): `EX-09a` (بروتوكول الخطوة 0 `Read-or-Create` وحلقة `Delta-Loop` مُدرجاً خارج بلوك JSON بعد `L34`).
  9. `.agent/skills/production-brief/SKILL.md` (`1.0.0 → 1.1.0`): `EX-09b` (حذف جدولي `Mobile Shot Lists` المكررين والإحالة إلى `video/SKILL.md` مع **الإبقاء التام على `بوابة الاتساق` و`Fidelity Laddering`**).
  10. `.agent/skills/copywriting/SKILL.md` (`1.0.0 → 1.1.0`): `EX-10` (`DR Micro-Formula` + قوالب إغلاق 3 رسائل مفصولة لـ 4 مسارات) + `EX-11` (`Final Pre-Save Anti-Slop Gate` مندمجاً مع حظر النفي/التناقض في البند 3 بدون تكرار).
  11. `.agent/skills/ad-creative/SKILL.md` (`1.0.0 → 1.1.0`): `EX-12` (`§5` قالب كاروسيل `4–6` شرائح بمنطقة آمنة `~26%` + تشخيص الهوك بـ `واعي بالمشكلة` و`Promise-Match`).
  12. `.agent/skills/content-calendar/SKILL.md` (`1.0.0 → 1.0.1`): إحالة سطر واحد إلى `ad-creative §5`.
  13. `.agent/skills/sales-enablement/SKILL.md` (`1.0.0 → 1.1.0`): `EX-13` (`2-Line Before/After Tear-Down` + جدول 7 أعمدة مكتمل لـ 5 اعتراضات + `Anti-Boilerplate 6-Slide Rule`).
  14. `clients/<slug>/learning_log.json` (جديد، git-ignored تحت `clients/`): تهيئة `7/7` ملفات ذاكرة معزولة تماماً للبراندات السبعة (`arabawy`, `gemo-burger`, `frio-coffee-house`, `slava-clothing`, `roots`, `noi-eg`, `antiguo`) برصيد جولة 1 (`LRN-*-001`) و3 فحوص `checks[]`.
