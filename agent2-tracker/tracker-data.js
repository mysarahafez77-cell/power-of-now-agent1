/* Power of Now OS — Agent 2 Audit & Evolution Tracker Seed Data
 * Isolated standalone data file (T29). Zero fake scores or invented gaps (100% Evidence Rule).
 */
window.AGENT2_TRACKER_SEED = {
  meta: {
    schemaVersion: "1.0",
    title: "لوحة تتبع فحص وتطوير Agent 2",
    subtitle: "3 محاور فحص (Agent | Workflow | Skills × M1–M6) · استخراج النصوص الدقيقة وبوابة الموافقة · مقارنة قبل/بعد بطبقتين على 7 براندات",
    updatedAt: "2026-12-27",
    activePhase: "phase-4",
    cohortName: "Ismailia 7-Brand Cohort",
    agentVersionBefore: "v2.0.0 (Baseline — الجولة 1)",
    agentVersionAfter: "v2.1.0 (Post-Upgrade — الجولة 2)"
  },

  phases: [
    {
      id: "phase-1",
      code: "Phase 1",
      name: "المرحلة 1 — Run / Baseline",
      goal: "إنشاء المرجع الحي، استكمال سحب الـ 3 براندات الجدد بـ Agent 1، وتشغيل Agent 2 لتثبيت جولة 1 على الـ 7 براندات."
    },
    {
      id: "phase-2",
      code: "Phase 2",
      name: "المرحلة 2 — Audit",
      goal: "فحص مخرجات الـ 7 براندات بمسطرة الطبقتين (أ: حواجز الأمان + ب: معايير الوكالة الـ 6) وتوثيق الدرجات بالأدلة."
    },
    {
      id: "phase-3",
      code: "Phase 3",
      name: "المرحلة 3 — Synthesis (Agent / Workflow / Skills)",
      goal: "تشخيص الفجوات منفصلة على المحاور الـ 3، البحث في المصادر الخارجية، استخراج النصوص الدقيقة وعرضها في ⛔ بوابة الموافقة."
    },
    {
      id: "phase-4",
      code: "Phase 4",
      name: "المرحلة 4 — Iteration (Delta Loop)",
      goal: "تطبيق التعديلات المعتمدة، إعادة تشغيل Agent 2 على نفس الـ 7 براندات (جولة 2)، وإصدار جدول المقارنة النهائي والـ Changelog."
    }
  ],

  tasks: [
    {
      id: "A2-01",
      phaseId: "phase-1",
      title: "إنشاء ملف المتابعة الحي docs/AGENT_2_PROGRESS.md",
      description: "إنشاء ملف المتابعة الحي وتحديثه بعد كل خطوة، مع لوحة التتبع التفاعلية المستقلة agent2-tracker/.",
      status: "done",
      gate: false,
      owner: "Orchestrator",
      evidenceNote: "Commit b61adeb على origin/main — docs/AGENT_2_PROGRESS.md ولوحة agent2-tracker/ المعزولة (T29 + T28) بتاريخ 2026-12-27.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-02",
      phaseId: "phase-1",
      title: "سحب الـ 3 براندات الجدد بـ Agent 1 (Roots, Noi.eg, Antiguo)",
      description: "بعد تأكيد الروابط الرسمية ونشاط كل براند مع المالك (+ أي سكرين شوتس يدوية لو لزم).",
      status: "done",
      gate: false,
      owner: "Agent 1 + Founder",
      evidenceNote: "M06 (68e8833: 3/3 PASS) + M07 (81f97f3: 2/2 PASS 100%): إضافة إنستجرام لـ Roots (27.1K) و Noi.eg (36.1K) وضبط تصنيف Roots إلى Cafes & Specialty Coffee؛ بدون سكرين شوتس.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-03",
      phaseId: "phase-1",
      title: "تشغيل Agent 2 الكامل على الـ 7 براندات وتثبيت جولة 1 (Baseline)",
      description: "تثبيت مخرجات جولة 1 لكل البراندات الـ 7 على الداشبورد قبل أي تعديل في Agent 2.",
      status: "done",
      gate: false,
      owner: "Agent 2",
      evidenceNote: "Commit c192988 على origin/main — 7/7 براندات v2.0.0 × 6 مخرجات منظّمة = 42 مخرجاً مرفوعة في Supabase + إصلاح evidence_package_adapter.py.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-04",
      phaseId: "phase-2",
      title: "فحص الـ 7 براندات بمسطرة الطبقتين (أ + ب) وتسجيل جولة 1",
      description: "تقييم كل براند بـ Layer A (نجاح/رسوب صارم) و Layer B (6 معايير وكالة من 1 إلى 5 بالأدلة).",
      status: "done",
      gate: false,
      owner: "Orchestrator + Wing 3",
      evidenceNote: "Commit 2077d98 على origin/main — Layer A: 0/7 نجاح صارم (ai-tells). Layer B: متوسط 2.5/5 (106/210).",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-05",
      phaseId: "phase-3",
      title: "تشخيص الفجوات مقسّمة إلى: Agent | Workflow | Skills (M1–M6)",
      description: "فصل واضح بين مشاكل عقلية/حوكمة الأيجنت، وتسليم الـ Workflow، وفجوات الـ 20 مهارة على المحطات الـ 6.",
      status: "done",
      gate: false,
      owner: "Orchestrator",
      evidenceNote: "Commit 2b8950a على origin/main — 3 فجوات Agent + 4 فجوات Workflow + 5 مهارات حرجة و10 مهارات تحتاج تطوير.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-06",
      phaseId: "phase-3",
      title: "البحث في References v8/v12 وGitHub والاتفاق على المصادر الخارجية",
      description: "حصر المهارات المرشحة لحل الفجوات المثبتة في A2-05 والاتفاق مع المالك على الملفات التي ستُفتح.",
      status: "done",
      gate: false,
      owner: "Orchestrator + Founder",
      evidenceNote: "تمت قراءة جميع الـ 10 مستودعات (17 ملفاً) من references-dashboard-v12.html وGitHub بموافقة المالك.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-07",
      phaseId: "phase-3",
      title: "قراءة الملفات المختارة واستخراج النصوص الدقيقة (Exact Fit Texts)",
      description: "استخراج الـ Framework / Checklist / القالب المناسب وتطويعه للسوق المصري، ثم عرضه في ⛔ بوابة موافقة المالك.",
      status: "done",
      gate: true,
      owner: "Founder Approval Gate",
      evidenceNote: "Commit f821c99 على origin/main — موافقة المالك (Dn) على جميع البنود الـ 14 (EX-01–EX-13 مع EX-09a/b) في docs/AGENT_2_EXTRACTION_GATE.md.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-08",
      phaseId: "phase-4",
      title: "تطبيق النصوص والتعديلات المعتمدة على Agent / Workflow / Skills",
      description: "تطبيق البنود التي حصلت على حالة «معتمد» فقط داخل power-of-now-agent2/ وتوثيق كل تغيير.",
      status: "done",
      gate: false,
      owner: "Orchestrator",
      evidenceNote: "Agent 2 v2.1.0: تطبيق 14/14 بنداً في 12 ملفاً + إنشاء references/stage03-v2.1-schema.json + تهيئة 7/7 learning_log.json معزولة (verify_a208.py: 0 failures). بانتظار موافقة المالك على الـ commit/push.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-09",
      phaseId: "phase-4",
      title: "إعادة تشغيل Agent 2 على نفس الـ 7 براندات (جولة 2)",
      description: "تشغيل الجولة الثانية على نفس الـ 7 براندات وتحديث الداشبورد لقياس أثر التطوير بعدالة.",
      status: "done",
      gate: false,
      owner: "Agent 2",
      evidenceNote: "7/7 براندات v2.1.0 × 6 مخرجات = 42 مخرجاً مرفوعة في Supabase (run_slug: *-v2-1-run2) بعد نجاح verify_a209.py (0 failures).",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-10",
      phaseId: "phase-4",
      title: "إصدار جدول المقارنة النهائي (قبل vs بعد) وملخص التطور (Changelog)",
      description: "تصدير جدول المقارنة على الطبقتين أ + ب، والرسوم البيانية، وقائمة التغييرات الفعلية.",
      status: "done",
      gate: false,
      owner: "Orchestrator",
      evidenceNote: "تدقيق مستقل لجولة 2: Layer A الصارم 0/7 ← 4/7 | Layer B 106/210 (2.5/5) ← 153/210 (3.6/5, +1.1) مع توثيق 4 فجوات صادقة لـ v2.2.",
      updatedAt: "2026-12-27"
    }
  ],

  layerACriteria: [
    {
      id: "evidence_100",
      title: "توثيق الأدلة 100% وفصل الحقيقة عن الاستنتاج",
      desc: "كل ادعاء أو رقم مرتبط بمصدر وتاريخ واقتباس فعلي، مع فصل بصري بين Observed Fact و Inference."
    },
    {
      id: "zero_assumptions",
      title: "صفر افتراضات أو أرقام مخترعة",
      desc: "لا توجد أسعار، هوامش ربح، أعمار، معدلات تحويل، أو نسب سوق غير مثبتة في بيانات Agent 1 أو مدخلات المالك."
    },
    {
      id: "zero_ai_tells",
      title: "صفر كليشيهات AI (ai-tells.md)",
      desc: "نص مصري طبيعي مباشر خالٍ من القوالب الإنشائية المعلبة (مثل: «مش مجرد X، ده Y» أو حشو الصفات)."
    },
    {
      id: "sector_and_voc_guard",
      title: "احترام النشاط (Sector Guard) وقلة التعليقات (VoC < 5)",
      desc: "لا تُستخدم مهارات/أمثلة قطاع خاطئ (مطعم vs كافيه vs ملابس)، ولا يُعمَّم حكم على الجمهور من أقل من 5 تعليقات."
    }
  ],

  layerBCriteria: [
    {
      id: "entry_wedge",
      title: "حدة التشخيص وزاوية الدخول (Entry-Wedge Z)",
      shortTitle: "زاوية الدخول",
      desc: "هل مسكنا وجع تجاري حقيقي ومحدد في الصفحة أو الخرائط أو المنافسين يحس بيه صاحب المحل فوراً؟"
    },
    {
      id: "swap_test",
      title: "قوة التموضع (Swap Test)",
      shortTitle: "اختبار التبديل",
      desc: "هل الرسالة متفصّلة على البراند ده تحديداً وماينفعش تركب على منافسه اللي جنبه لو شلنا الاسم؟"
    },
    {
      id: "offer_economics",
      title: "ذكاء العرض واقتصاديات القطاع",
      shortTitle: "اقتصاديات العرض",
      desc: "هل العرض مصمّم صح لطبيعة المطعم / الكافيه / محل الملابس بدون حرق سعر أو هامش؟"
    },
    {
      id: "funnel_closing",
      title: "ترابط القمع للنهاية (Hook → Copy → Reply)",
      shortTitle: "ترابط القمع",
      desc: "هل رحلة الزبون من أول ثانية في الريل لحد الكابشن والوجهة وسكريبت الرد في الكومنت/الواتساب مقفولة بلا تسريب؟"
    },
    {
      id: "execution_readiness",
      title: "جاهزية التنفيذ الفوري (Execution Readiness)",
      shortTitle: "جاهزية التنفيذ",
      desc: "هل فريق صغير بموبايل يقدر ينفّذ البريف والتصوير والكابشن بكرة الصبح بوضوح؟"
    },
    {
      id: "pitch_convincingness",
      title: "قوة البيع للوكالة (Pitch Convincingness)",
      shortTitle: "قوة البيع",
      desc: "هل الـ Demo ورسالة Pitch-the-Fix والرد على الاعتراضات يخلّوا صاحب البراند يرد ويطلب ميتنج؟"
    }
  ],

  brands: [
    {
      id: "arabawy",
      name: "Arabawy",
      sector: "مطعم",
      subSector: "Food & Beverage",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "round2_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (stage03-v2-dryrun · v2.0.0: 2.7/5) | جولة 2 (arabawy-v2-1-run2 · v2.1.0: 3.8/5, Layer A 4/4 PASS).",
      round1: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "6/9 تعليقات منيو (66.7%) ومعدل رد علني 11.1% فقط على ريلز 188K." },
          swap_test: { score: 2, note: "عنوان الحملة وشريحة 1 عامّة؛ تمييز ضعيف أمام منافسي البرجر والتيك أواي." },
          offer_economics: { score: 2, note: "يذكر عرض 150 ج ومنتصف الأسبوع مشروطاً بدون هيكلة كومبو/إضافات أو هامش." },
          funnel_closing: { score: 2, note: "SUB-01 يعد بنظام ردود علنية لكنه يُسلّم 0 سكريبت رد كومنت أو واتساب جاهز." },
          execution_readiness: { score: 3, note: "زاوية ريل الشيف ورابط المنيو واضحان، لكن creative_prompt نص إنجليزي لصورة AI بدل Shot List عربي." },
          pitch_convincingness: { score: 3, note: "هوك أرقام قوي (188K و6/9)، لكن 3 اعتراضات عامة و6 شرائح قالب مكرر." }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "pass", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "يرصد تضارب رقمين وساعات Maps ورابط IG المقطوع وحسم عرض 150 ج." },
          swap_test: { score: 3, note: "يتفوّق على Burger House بحقائق عرباوي، لكن قالب العرض والمتابعة مكرران." },
          offer_economics: { score: 4, note: "سلم Good-Better-Best محكم ومشروط بالتكلفة؛ ينقصه أسعار 2026 وFood Cost %." },
          funnel_closing: { score: 4, note: "3 كروت بإغلاق 3 رسائل كامل، لكن رابط ammenu والرقم الموحّد لم يُؤكدا." },
          execution_readiness: { score: 4, note: "Beat Sheet عربي واضح للبرجر تويستر وكاروسيل 5 شرائح؛ تنتظر تأكيد المكونات." },
          pitch_convincingness: { score: 4, note: "5 اعتراضات و6 شرائح بأرقام حقيقية؛ ينقصه سعر الوكالة وتنويع نص المتابعة." }
        },
        deltaSummary: "حذف الشرطات الطويلة وإسقاط اقتباس 11.1% غير الموثق وإضافة سلم Good-Better-Best وBeat Sheet عربي وإغلاق واتساب و5 اعتراضات، مع بقاء 5/6 أسعار مؤرشفة وغياب Food Cost % وحسم رقم الطلب."
      }
    },
    {
      id: "gemo-burger",
      name: "Gemo Burger",
      sector: "مطعم",
      subSector: "Takeaway & Fast Food",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "round2_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (gemo-burger-v2-run1 · v2.0.0: 2.5/5) | جولة 2 (gemo-burger-v2-1-run2 · v2.1.0: 3.8/5, Layer A 4/4 PASS).",
      round1: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "51 صنف منيو مؤرشف + تسريب 'تم الرد' بالخاص + تقييم 4.8/5 بدون ساعات Maps." },
          swap_test: { score: 2, note: "قالب حملة وشرائح شبه متطابق مع Arabawy — يفشل في Swap Test." },
          offer_economics: { score: 2, note: "يسمّي أبطال المنيو (Gemo/Smash/Bombo) لكن بلا هيكلة كومبو أو وجبة عائلية/upsell." },
          funnel_closing: { score: 2, note: "يعد بـ Zero-Leak Reply System بدون أي سكريبت رد كومنت أو واتساب للنسخ المباشر." },
          execution_readiness: { score: 2, note: "برومبتات صور إنجليزية ولا يوجد Beat Sheet / Shot List عربي للموبايل رغم تفعيل video." },
          pitch_convincingness: { score: 3, note: "يستشهد بـ 4.8/5 و'تم الرد' لكن باعتراضين عامين فقط وشرائح قالبية." }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "pass", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "ينقي إعلان البنك ومسابقة بورسعيد ويعالج تم الرد وغياب ساعات 4.8 نجمة." },
          swap_test: { score: 3, note: "ناشفيل بدون عظم وفصل بورسعيد يميزانه؛ هيكل الشرائح والـ Follow-up مطابق لـ Arabawy." },
          offer_economics: { score: 4, note: "سلم بروست وبرجر وبوكسات عائلي ذكي؛ لكن 47 صنفاً مؤرشفة وبلا Food Cost %." },
          funnel_closing: { score: 4, note: "4 كروت بإغلاق واتساب والرقم 01200005554؛ ينقصها حسم أسعار 2026 والموسمية." },
          execution_readiness: { score: 4, note: "2 ريل Beat Sheet عربي وكاروسيل 6 شرائح جاهزة؛ ينقصها تأكيد درجات السبايسي." },
          pitch_convincingness: { score: 4, note: "استشهاد حاد بـ 3.9M وتم الرد و4.8 نجمة؛ تسعير الوكالة ما زال معلقاً." }
        },
        deltaSummary: "تنظيف صارم للأدلة (استبعاد إعلان البنك و3000 ج بورسعيد وفلترة 17 تعليقاً) مع سلم بروست/برجر و4 كروت متكاملة وسكريبتات إغلاق، وتبقى أسعار يوليو 2025 مؤرشفة وساعات Maps وموسمية فتة البروست معلّقة."
      }
    },
    {
      id: "frio-coffee-house",
      name: "Frio Coffee House",
      sector: "كافيه",
      subSector: "Cafes & Specialty Coffee",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "round2_done",
      urls: { fb: "https://www.facebook.com/friocoffeehouse/", ig: "", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (frio-coffee-house-v2-run1 · v2.0.0: 2.7/5) | جولة 2 (frio-coffee-house-v2-1-run2 · v2.1.0: 3.5/5, Layer A 4/4 PASS).",
      round1: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "التقاط تجاري حاد: الكافيه الوحيد بـ 6 إعلانات Meta بدون سعر + رابط IG _u/ مكسور." },
          swap_test: { score: 3, note: "يوظّف فوارق حقيقية (EPISODE 11: Sea smoke Sandwich 52K + الإخوة الأربعة) رغم قالب الحملة المكرر." },
          offer_economics: { score: 2, note: "يسأل عن كومبو صباحي في Discovery فقط؛ صفر تصميم عرض كافيه (مشروب+صنف / ركود)." },
          funnel_closing: { score: 2, note: "لا يوجد سكريبت إغلاق من الإعلان إلى DM/واتساب أو رد كومنت؛ روابط tel: فقط." },
          execution_readiness: { score: 2, note: "برومبتات صور إنجليزية بدل سكريبت تصوير موبايل عربي للحلقة EPISODE 12." },
          pitch_convincingness: { score: 3, note: "زاوية هدر الإعلانات قوية لكن باعتراضين عامين وشرائح قالبية." }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "pass", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "يرصد 6 إعلانات نشطة بدون سعر وكسر رابط IG وتأخر تقييم 4.4/5." },
          swap_test: { score: 4, note: "مفصّل ضد Noi.eg بـ Sea smoke و6 إعلانات وقصة الإخوة الأربعة." },
          offer_economics: { score: 3, note: "ثنائي صباحي وباقة هدوء منطقيان؛ لكن المنيو صفر وبلا أسعار أو هامش." },
          funnel_closing: { score: 3, note: "السكريبتات مكتملة لكن كابشن C01 يخلو من (منيو) ثم DM تطلب (أيوة)." },
          execution_readiness: { score: 3, note: "غلط مطبعي (لو فهد صحي) في هوك C01 وخطأ 4 خطوات مقابل 5 شرائح." },
          pitch_convincingness: { score: 4, note: "زاوية حماية الإعلانات وإقناع الإخوة الأربعة قوية؛ يضعفها غياب VoC وسياستين لمتابعتين." }
        },
        deltaSummary: "إضافة هيكلة كافيه (Drink+Food وOff-Peak) وSwap Test ضد Noi.eg و4 كروت بـ Beat Sheet وسكريبتات إغلاق و5 اعتراضات، لكن بقي VoC=0 والمنيو صفر وغلطة مطبعية (لو فهد صحي) وتناقض عدد شرائح الكاروسيل."
      }
    },
    {
      id: "slava-clothing",
      name: "Slava Clothing",
      sector: "ملابس",
      subSector: "Men's Casual Wear",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "round2_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (slava-clothing-v2-run1 · v2.0.0: 2.8/5) | جولة 2 (slava-clothing-v2-1-run2 · v2.1.0: 4.0/5, Layer A 4/4 PASS).",
      round1: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "يلتقط تسريب البيع بدقة: سؤال 'المقاسات' رُدّ عليه '٧٥٠' فقط بدون مقاس أو رابط على 500K." },
          swap_test: { score: 3, note: "يربط slavaclothing.com و24 ش النيل و500K لكن الرسالة لا تزال قابلة للتركيب جزئياً على منافس." },
          offer_economics: { score: 2, note: "أسعار قطع مفردة فقط (670/850)؛ صفر اقتصاديات ملابس (طقم/ضمان استبدال/حد شحن مجاني)." },
          funnel_closing: { score: 2, note: "يعد بـ Size & Price Reply Flow بدون أي سكريبت رد كومنت أو مساعد مقاس واتساب جاهز." },
          execution_readiness: { score: 3, note: "يتضمن CTA طول/وزن على واتساب وأسعار حقيقية، لكن ينقصه Shot List عربي لفحص التلبيس." },
          pitch_convincingness: { score: 3, note: "يستشهد بدليل 'المقاسات → ٧٥٠' مباشرة، لكن اعتراضان فقط وشرائح قالبية." }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "pass", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "يلتقط فخ خصم 15% وأسئلة المقاس والاستك ويحذف 495/670/850 غير الموثقة." },
          swap_test: { score: 4, note: "يفرّق Slava عن Sun بـ 500K والموقع وBalloon Fit وتفصيل الاستك." },
          offer_economics: { score: 4, note: "3 هياكل ملابس وتشخيص ركود مقاسات؛ لكن سعر 750 ج وحيد وبلا هامش." },
          funnel_closing: { score: 4, note: "إغلاق مثالي بـ wa.me وطول/وزن وتفصيل الرجل؛ الأسعار والاستبدال والشحن معلقة." },
          execution_readiness: { score: 4, note: "ريل Balloon Fit بخمس نبضات يجيب الاستك بدقة وكاروسيل 6 شرائح مكتمل." },
          pitch_convincingness: { score: 4, note: "أقوى إقناع بدليل 7/8 تعليقات وفخ 15%؛ ينقصه سعر الوكالة وتنويع المتابعة." }
        },
        deltaSummary: "تصحيح VoC من 19 لـ 8 خام وإسقاط أسعار غير موثقة وكشف فخ خصم 15% وإضافة 3 هياكل ملابس وتشخيص ركود المقاسات وريل Balloon Fit وإغلاق wa.me، مع بقاء الهامش والمخزون وسياسة الشحن للتحقق."
      }
    },
    {
      id: "roots",
      name: "Roots",
      sector: "كافيه",
      subSector: "Cafes & Specialty Coffee",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "round2_done",
      urls: { fb: "https://www.facebook.com/rootsroastery", ig: "https://www.instagram.com/roots__roastery/", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (roots-v2-run1 · v2.0.0: 2.3/5) | جولة 2 (roots-v2-1-run2 · v2.1.0: 3.3/5, Layer A 3/4 FAIL ai-tells).",
      round1: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 3, note: "يرصد 224K وPlus Code و60 صنف بن، لكنه يكتفي بزاوية 'تثبيت العنوان والمنيو' دون استثمار ميزة المحمصة." },
          swap_test: { score: 3, note: "يوظّف 'إحنا مش بتوع أي حاجة' و5 توليفات بن، لكن هيكل SUB-R01..R04 مطابق لباقي الكافيهات." },
          offer_economics: { score: 2, note: "يغيب عنه اقتصاديات المحمصة (عبوات بن تجزئة/باقة تذوق + فطار + أوقات ركود)." },
          funnel_closing: { score: 2, note: "لا يوجد سكريبت رد جاهز لـ 'فين المكان' أو 'ممكن منيو الفطار' أو إغلاق طلب واتساب." },
          execution_readiness: { score: 2, note: "برومبتات صور إنجليزية بدل Beat Sheet عربي لريل POV بالموبايل." },
          pitch_convincingness: { score: 2, note: "اعتراضان ناعمان فقط؛ لا يترجم ضياع فرص 224K مشاهدة لخسارة تجارية تلزم صاحب المحل بمكالمة." }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "يشخّص تعارض الوصول 224K مع Plus Code وأرشيف 2021 وازدواج الهاتف." },
          swap_test: { score: 4, note: "فصل المحمصة وتوليفاتها الخمس يميّز روتس بوضوح عن Frio Coffee House." },
          offer_economics: { score: 3, note: "باقة تجربة البن منفصلة عن الفطار؛ لكن أرشيف 2021 يترك الأوزان والهامش مجهولين." },
          funnel_closing: { score: 3, note: "إغلاق المحمصة جيد، لكن كلمات التفعيل تتشتت وC02 يقول 4 شرائح من 5." },
          execution_readiness: { score: 3, note: "تضارب 4 شرائح مقابل 5 في C02، وجزم بالطحن المنزلي بلا تحفّظ بالكابشن." },
          pitch_convincingness: { score: 3, note: "قالب نفي مموّه (مش هنغيّرها؛ دورنا نبني) في OBJ4 وتهديد مالي ضعيف نسبياً." }
        },
        deltaSummary: "تحوّل كبير بفصل مسار المحمصة (باقة البن) عن الكافيه وإضافة Beat Sheets وسكريبت إغلاق التوليفات وSwap Test ضد Frio، لكن سقط في Layer A لنفي مموّه في OBJ4 مع خطأ 4/5 شرائح وبقاء أرشيف 2021 وVoC=2."
      }
    },
    {
      id: "noi",
      name: "Noi.eg",
      sector: "كافيه",
      subSector: "Cafes & Specialty Coffee",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "round2_done",
      urls: { fb: "https://www.facebook.com/people/Noieg/100072495937766/", ig: "https://www.instagram.com/noi.eg/", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (noi-eg-v2-run1 · v2.0.0: 2.2/5) | جولة 2 (noi-eg-v2-1-run2 · v2.1.0: 3.5/5, Layer A 3/4 FAIL ai-tells).",
      round1: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 3, note: "يرصد بصدق 36.1K و5 تعليقات مجاملات وhidden_dm، لكن زاوية الدخول عامة ('أضف CTA وثبّت المنيو')." },
          swap_test: { score: 3, note: "يحافظ على نبرة Noi المرحة وماتشا/هوت شوكليت، لكن معمارية الحملة مطابقة لـ Roots وFrio." },
          offer_economics: { score: 1, note: "صفر اقتصاديات كافيه: لا Pairing موسمي ولا عرض أوقات ركود ولا آلية رفع متوسط الفاتورة." },
          funnel_closing: { score: 2, note: "يطلب CTA في آخر ثانيتين بدون كتابة النص الفعلي أو سكريبت رد كومنت/واتساب." },
          execution_readiness: { score: 2, note: "برومبتات صور إنجليزية بدون سكريبت تصوير موبايل كوميدي يطابق فورمات Noi." },
          pitch_convincingness: { score: 2, note: "أضعف إقناع تجاري: يسهل على المالك القول 'هويتنا شغالة' لغياب وزن تجاري مقنع." }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "يفضح إيجابية VoC الكاذبة (0/5 موضوعي) ورابط FB الرقمي وحالة hidden_dm." },
          swap_test: { score: 3, note: "مميّز بـ 36.1K IG والكوميديا عن Roots، لكن منطق OBJ4 وتفاصيله قالبية." },
          offer_economics: { score: 3, note: "ثنائي الشتاء وقعدة الهدوء مناسبان؛ لكن المنيو صفر وبلا أصناف مرافقة مؤكدة." },
          funnel_closing: { score: 4, note: "تدفق (منيو/حجز) لواتساب واضح، لكنه يضع روابط tel: ويفتقر كلمة تفعيل بـ C02." },
          execution_readiness: { score: 4, note: "Beat Sheets كوميدية مطابقة لنبرة Noi وكاروسيل 4 شرائح متطابق؛ خلط إنجليزي خفيف." },
          pitch_convincingness: { score: 3, note: "خرق نفي مموّه في OBJ4 وغياب تعليقات IG يسهّل رفض المالك للعرض." }
        },
        deltaSummary: "تصحيح إيجابية VoC الكاذبة (0 موضوعي و5 ضوضاء) وتقليص الحملات لمسارين مركّزين وإضافة هيكلة كافيه و3 كروت وإغلاق واتساب، لكن بقي خرق AI-tell مموّه في OBJ4 وغياب المنيو وتعليقات IG الفعلية."
      }
    },
    {
      id: "antiago",
      name: "Antiguo",
      sector: "ملابس",
      subSector: "Clothing & Fashion",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "round2_done",
      urls: { fb: "https://www.facebook.com/Antiguoo.eg", ig: "https://www.instagram.com/antiguo.eg/", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (antiguo-v2-run1 · v2.0.0: 2.5/5) | جولة 2 (antiguo-v2-1-run2 · v2.1.0: 3.5/5, Layer A 3/4 FAIL ai-tells).",
      round1: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "رصد قوي: 46.1K IG (13× FB) + تقييم 5.0/5 بملاحظة خطأ '24 ساعة' + تسريب 'بكم'." },
          swap_test: { score: 2, note: "يذكر Smart×Casual والبراندات، لكن لا يميّز Antiguo بوضوح عن Slava وHEDMA وSun." },
          offer_economics: { score: 2, note: "يذكر تنسيق طقم بدون هيكلة Bundle أو ضمان مقاس/استبدال أو سياسة شحن واضحة." },
          funnel_closing: { score: 2, note: "يعد بـ Price+Size+Exchange Reply System بدون أي سكريبت رد كومنت أو واتساب فعلي." },
          execution_readiness: { score: 2, note: "برومبتات صور إنجليزية بدل Shot List عربي لتنسيق/تجربة اللبس بالموبايل." },
          pitch_convincingness: { score: 3, note: "افتتاحية 13× IG و24h Maps قوية، لكن الاعتراضات والشرائح قالبية." }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: "pass", zero_assumptions: "pass", zero_ai_tells: "fail", sector_and_voc_guard: "pass" },
        layerB: {
          entry_wedge: { score: 4, note: "يرصد فجوة IG×13.2 وخطأ 24 ساعة على Maps وhidden_dm وهليوبوليس." },
          swap_test: { score: 3, note: "يميّز Smart×Casual والأكياس الحمراء عن Slava، لكن قالب المتابعة والعرض متشابهان." },
          offer_economics: { score: 3, note: "الهياكل الثلاثة مكتملة رغم menu_items=0، لكن غياب الأسعار والمقاسات يشلّ التسعير." },
          funnel_closing: { score: 4, note: "روابط wa.me ومساعد المقاس واضحان؛ ينقص كلمة تفعيل بـ C03 والأسعار والسياسة." },
          execution_readiness: { score: 4, note: "3 بطاقات متنوعة (تنسيق، كاروسيل 5 شرائح، قصة فرع)؛ تنتظر توثيق هليوبوليس والعلامات." },
          pitch_convincingness: { score: 3, note: "OBJ0 يحمل صيغة AI (لا فيه X ولا Y) وضعف VoC=0 يقلل إلحاح المالك." }
        },
        deltaSummary: "توسيع كامل إلى 3 هياكل ملابس و3 كروت متمايزة وفصل 3 مسودات براند عن VoC=1 مع إغلاق wa.me وSwap Test ضد Slava، لكن سقط في Layer A بصيغة (لا فيه... ولا...) بـ OBJ0 وبقاء الأسعار وتعليقات IG وهليوبوليس غير موثّقة."
      }
    }
  ],

  pillars: {
    agent: {
      title: "محور الـ Agent (مخ الأيجنت وشخصيته — SKILL.md)",
      subtitle: "مراجعة عقلية Senior Marketing Strategist وتوازن قواعد الحوكمة مع الإبداع التسويقي.",
      checks: [
        {
          id: "ag-mindset",
          label: "عقلية Senior Marketing Strategist",
          question: "هل بيفكر كـ Senior Strategist بيوازن بين المكسب التجاري، قدرة تشغيل المحل، وسلوك المشتري المصري؟ ولا مجرد بيلخّص داتا؟",
          status: "gap",
          note: "يشتغل كـ Risk-Averse Data Auditor يكرّر «ثبّت المنيو + ساعات Maps» في الـ 7 براندات بدل بناء عرض تجاري مربح ومفصّل لكل قطاع."
        },
        {
          id: "ag-governance-balance",
          label: "توازن الحوكمة مع الإبداع التسويقي",
          question: "هل قواعد الحوكمة (فصل الحقيقة عن الاستنتاج، منع الهبد، تعدد البدائل الاستراتيجية بالمقايضة) شغالة من غير ما تكتّف إبداعه التسويقي؟",
          status: "gap",
          note: "بوابة No Assumptions / Food Cost % بلا قاعدة Commercial Scaffolding شلّت تصميم العروض (1.9/5)."
        },
        {
          id: "ag-tradeoffs",
          label: "تعدد البدائل الاستراتيجية بالمقايضة",
          question: "هل بيطرح اتجاهين أو 3 متمايزين بوضوح (مكسب / مخاطرة / متطلب) قبل التوصية بواحد؟",
          status: "gap",
          note: "القاعدة #5 في SKILL.md تطلب 2–3 بدائل بالمقايضة، لكن 0/7 مخرجات احتوت على بدائل استراتيجية متمايزة."
        }
      ],
      gaps: [
        {
          id: "G-AG-01",
          title: "غياب قاعدة Commercial Scaffolding with Placeholders",
          severity: "high",
          targetFile: "power-of-now-agent2/SKILL.md",
          evidence: "عند غياب Food Cost % أو أسعار 2026 يمتنع الأيجنت عن بناء هيكل العرض تماماً (Offer Economics = 1.9/5 عبر الـ 7 براندات).",
          resolved: false
        },
        {
          id: "G-AG-02",
          title: "غياب حقل إلزامي لبدائل الاستراتيجية بالمقايضة (strategy_options)",
          severity: "high",
          targetFile: "power-of-now-agent2/SKILL.md",
          evidence: "0/7 ملفات جولة 1 قدّمت 2–3 بدائل متمايزة بمكسب/مخاطرة/متطلب رغم وجود القاعدة #5.",
          resolved: false
        },
        {
          id: "G-AG-03",
          title: "غياب حظر صريح على Template Cloning / Perfect Balance",
          severity: "medium",
          targetFile: "power-of-now-agent2/SKILL.md",
          evidence: "تطابق هيكل الـ 4 Sub-Campaigns والـ 6 شرائح والاعتراضات المكررة عبر الـ 7 براندات (Swap Test = 2.6/5 وai-tells 0/7).",
          resolved: false
        }
      ]
    },

    workflow: {
      title: "محور الـ Workflow (ترتيب التشغيل وتسليم الداتا)",
      subtitle: "فحص منطق التسليم بين الخطوات والـ Conditional Routing وحلقة الذاكرة والمقارنة.",
      handoffChain: [
        { code: "Step 0", label: "Evidence Package" },
        { code: "M1", label: "التشخيص" },
        { code: "M2", label: "التموضع" },
        { code: "M3", label: "العرض والمنطق" },
        { code: "M4", label: "الحملة الأم" },
        { code: "M5", label: "المحتوى والإغلاق" },
        { code: "M6", label: "البيع والتعلّم" }
      ],
      checks: [
        {
          id: "wf-routing-order",
          label: "منطقية الترتيب وتسليم المخرجات (Zero Overlap / Zero Gap)",
          question: "هل التشخيص بيسلّم التموضع ← التموضع بيسلّم الحملة الأم ← الحملة بتسلّم المحتوى والكرييتف ← الكل بيسلّم سكريبت الإغلاق وحقيبة البيع بدون تكرار أو فجوة؟",
          status: "gap",
          note: "عنق زجاجة في عقد content_cards_3phase: يُسقط 3-Part Hook وArabic Mobile Shot List وComment/WhatsApp Closing Scripts رغم وجودها في المهارات."
        },
        {
          id: "wf-conditional-sector",
          label: "توفير الوقت والـ Conditional Routing لكل قطاع",
          question: "هل الـ Conditional Routing بيشغّل المهارات الصح لكل قطاع (مطعم vs كافيه vs ملابس) وبيتخطى غير اللازم؟",
          status: "partial",
          note: "فصل F&B عن Apparel ناجح (Slava/Antiguo تخطوا fnb-menu-engineering)، لكن الكافيهات/المحامص (Frio, Roots, Noi.eg) مدموجة داخل منطق مطاعم البرجر."
        },
        {
          id: "wf-memory-delta",
          label: "ربط حلقة الذاكرة (learning_log.json) والمقارنة (Delta-loop)",
          question: "هل learning_log.json والمقارنة بين الجولات مربوطتان في المسار صح وتؤثران فعلاً في الجولة التالية؟",
          status: "gap",
          note: "0/7 براندات لديها ملف learning_log.json تحت power-of-now-agent2/clients/*/."
        }
      ],
      gaps: [
        {
          id: "G-WF-01",
          title: "عنق زجاجة في عقد content_cards_3phase يُسقط أصول التحويل والتصوير",
          severity: "high",
          targetFile: "power-of-now-agent2/SKILL.md + stage03-v2 JSON schema",
          evidence: "يحتفظ بـ creative_prompt إنجليزي لصور AI ويُسقط 3-Part Hook وShot List العربي وسكريبت الرد (Funnel Closing = 2.0/5, Execution = 2.3/5).",
          resolved: false
        },
        {
          id: "G-WF-02",
          title: "غياب تفريع Conditional Routing لـ 3 قطاعات اقتصادية (مطعم vs كافيه/محمصة vs ملابس)",
          severity: "high",
          targetFile: "power-of-now-agent2/SKILL.md",
          evidence: "الكافيهات الثلاثة (Frio, Roots, Noi.eg) اتعالجت بنفس قالب المطاعم بدون اقتصاديات المشروب+الصنف أو المحمصة.",
          resolved: false
        },
        {
          id: "G-WF-03",
          title: "حلقة learning_log.json وDelta-Loop غير مفعّلة عملياً",
          severity: "medium",
          targetFile: "power-of-now-agent2/.agent/skills/compound-learning/SKILL.md",
          evidence: "0/7 براندات تمتلك ملف clients/<slug>/learning_log.json رغم وجود الهيكل داخل المهارة.",
          resolved: false
        },
        {
          id: "G-WF-04",
          title: "تكرار قديم لـ Mobile Shot Lists داخل production-brief وغياب Gate آلي لـ ai-tells",
          severity: "low",
          targetFile: "power-of-now-agent2/.agent/skills/production-brief/SKILL.md",
          evidence: "جداول Shot List لا تزال موجودة في production-brief رغم نقل الملكية الحصرية لـ video، و0/7 نجحوا في ai-tells.",
          resolved: false
        }
      ]
    },

    milestones: [
      {
        id: "M1",
        name: "M1 — تشخيص الحقيقة وتسريب المبيعات",
        nameEn: "Diagnosis & Market Truth",
        question: "هل لقطنا «فين الفلوس/الزباين بتضيع بالظبط» في الصفحة والخرائط والمنافسين، ولا طلعنا ملاحظات سطحية؟",
        sectorRatings: { restaurant: 4, cafe: 3, apparel: 4 },
        skills: [
          { name: "customer-research", role: "صوت الجمهور وJTBD وCounterevidence (VoC ≥ 5)", status: "needs_upgrade", note: "تحتاج قاعدة فرز جودة VoC (تفريق المجاملات كما في Noi.eg) واستخراج إشارات عند VoC < 5." },
          { name: "competitive-intelligence", role: "بدائل الشراء المحلية (local_battlefield) ومقارنة العروض", status: "strong", note: "مقارنة دقيقة بين منافسي الإسماعيلية بالأرقام (متابعين، إعلانات، Maps)." },
          { name: "market-research", role: "موسمية مصر وتشبع السوق المحلي ومخاطر القوة الشرائية", status: "needs_upgrade", note: "حضور محدود لموسمية الكافيهات والشتاء والملابس المحلية في جولة 1." }
        ]
      },
      {
        id: "M2",
        name: "M2 — الشرائح والتموضع التنافسي",
        nameEn: "Segmentation & Positioning",
        question: "هل التموضع يخلّي الزبون يختار البراند ده تحديداً في الإسماعيلية؟ وهل ينجح في Swap Test (ماينفعش يركب على منافس لو شيلنا الاسم)؟",
        sectorRatings: { restaurant: 2, cafe: 3, apparel: 2 },
        skills: [
          { name: "consumer-segmentation", role: "شرائح B2C تغيّر القرار فعلاً (فرد/عائلة/شلة/حساسية سعر)", status: "needs_upgrade", note: "الشرائح عامة ومتشابهة عبر البراندات بدل مواقف شراء تغيّر القرار." },
          { name: "positioning", role: "منطق الاختيار وسلسلة So What? وTOWS", status: "critical_gap", note: "Swap Test = 2.6/5 — لا تفرض اختبار رفض التبديل ضد منافسين محددين بالاسم في الإسماعيلية." },
          { name: "brand-management", role: "اتساق البراند عبر الفروع والقنوات وBrand Health", status: "unrated", note: "متخطّاة شرطياً في جولة 1 لعدم وجود طلب Rebrand أو Brand Extension." }
        ]
      },
      {
        id: "M3",
        name: "M3 — هندسة العرض والمنطق التجاري للقطاع",
        nameEn: "Offer & Commercial Logic",
        question: "هل العرض مربح ومفصّل على اقتصاديات القطاع؟ (مطعم = كومبو/هامش؛ كافيه = مشروب+صنف/أوقات ركود وقعدة؛ ملابس = طقم/مقاسات/استبدال وشحن بدون حرق سعر)",
        sectorRatings: { restaurant: 2, cafe: 1, apparel: 2 },
        skills: [
          { name: "marketing-strategy", role: "الأولويات الاستراتيجية ومستوى البراند ونموذج التوزيع", status: "needs_upgrade", note: "لم تُخرج 2–3 بدائل استراتيجية بالمقايضة في مخرجات جولة 1." },
          { name: "opportunity-analysis", role: "تحويل إشارات الصيد إلى فرص مرتبة بـ Impact/Effort", status: "strong", note: "أقوى مهارة حالياً (Entry-Wedge Z = 3.7/5)." },
          { name: "fnb-menu-engineering", role: "هندسة منيو F&B فقط (Range role / كومبو / Dayparting)", status: "critical_gap", note: "أضعف نقطة في الدفعة (Offer = 1.9/5، كافيهات = 1/5): غياب قالب الكافيه/المحمصة (Pairing + ركود + عبوات بن Roots) وشلل Food Cost %." },
          { name: "retail-and-store-growth", role: "Footfall / NAP / POS / حماية الهامش والولاء الواقعي", status: "critical_gap", note: "ضعيفة في عروض الملابس: غياب Outfit Bundle وكسر خوف المقاس/الاستبدال وحد الشحن المجاني." }
        ]
      },
      {
        id: "M4",
        name: "M4 — معمارية الحملة ومسار التحويل",
        nameEn: "Campaign & Funnel Architecture",
        question: "هل Master Campaign ← Sub-Campaigns ← 3-Phase Funnel مترابطة من أول لفت الانتباه (Trigger) لحد الثقة (Engagement) لحد الشراء (Conversion)؟",
        sectorRatings: { restaurant: 2, cafe: 2, apparel: 2 },
        skills: [
          { name: "marketing-plan", role: "خطة 90 يوماً (AARRR + Master Campaign + DRASCI)", status: "needs_upgrade", note: "نفس هيكل الـ 4 Sub-Campaigns متكرر في الـ 7 براندات." },
          { name: "content-calendar", role: "تقويم أسبوعي/شهري مصري وContent Atoms", status: "needs_upgrade", note: "3 كروت موحدة بلا تنويع فورمات فعلي أو ربط بأصول التحويل." },
          { name: "production-brief", role: "موجز حملة موحد يمنع انجراف الرسالة/العرض", status: "needs_upgrade", note: "غائب عن المخرج الفعلي + تكرار قديم لـ Mobile Shot Lists." }
        ]
      },
      {
        id: "M5",
        name: "M5 — الإبداع، الكوبي، وإغلاق البيعة",
        nameEn: "Creative, Copy & Conversion Closing",
        question: "هل الهوك يوقف السكرول فعلاً؟ وهل الكابشن بيسلّم لوجهة طلب واضحة + سكريبت رد في الكومنت/الواتساب يقفل الأوردر فوراً؟",
        sectorRatings: { restaurant: 2, cafe: 2, apparel: 2 },
        skills: [
          { name: "ad-creative", role: "هوكات ثلاثية وزوايا إعلانية مصرية (Thumbstop → CTR)", status: "needs_upgrade", note: "نظام 3-Part Hook موجود في الملف لكنه غائب عن الـ 7 مخرجات." },
          { name: "copywriting", role: "كابشن وإعلانات وردود DM/واتساب + Arabic AI-Tells Gate", status: "critical_gap", note: "خرق ai-tells.md في 7/7 (— وNot X—Y) + 0 سكريبت رد كومنت/واتساب فعلي (Funnel Closing = 2.0/5)." },
          { name: "video", role: "إخراج ومونتاج موبايل 15–30s وملكية Shot List الوحيدة", status: "critical_gap", note: "0/7 Beat Sheet / Shot List عربي للموبايل رغم تفعيل video — استُبدلت بـ creative_prompt إنجليزي (Execution = 2.3/5)." }
        ]
      },
      {
        id: "M6",
        name: "M6 — إقناع العميل والقياس والتعلّم",
        nameEn: "Agency Pitch, Eval & Learning",
        question: "هل الـ Demo ورسالة Pitch-the-Fix والرد على الاعتراضات يخلو صاحب المحل يقتنع يبدأ معانا بـ Entry-Wedge Z؟",
        sectorRatings: { restaurant: 3, cafe: 2, apparel: 3 },
        skills: [
          { name: "sales-enablement", role: "Pitch-the-Fix + 5-Step Objection Table + Entry-Wedge Z", status: "needs_upgrade", note: "Pitch = 2.7/5: 2–3 اعتراضات بدل 5، شرائح مكررة، وغياب لقطة قبل/بعد ملموسة للسوق المصري." },
          { name: "performance-analysis", role: "حساب دقيق ونوافذ مغلقة وفصل الملاحظة عن فرضية السبب", status: "unrated", note: "مؤجّلة شرطياً لحين توفر نافذة قياس/إنفاق فعلية." },
          { name: "compound-learning", role: "تحديث learning_log.json وحلقة التحسين المستمر", status: "needs_upgrade", note: "0/7 ملفات learning_log.json مُنشأة عملياً." }
        ]
      }
    ],

    onDemandSkills: [
      {
        name: "market-sizing",
        role: "On-Demand فقط عند دراسة افتتاح فرع جديد أو دخول محافظة/فئة جديدة — ممنوع تفعيلها في التحليل الشهري لمحل قائم.",
        status: "unrated",
        note: ""
      }
    ]
  },

  extractions: [
    {
      id: "EX-01",
      title: "هيكلة العرض التجاري + جدول strategy_options + منع نسخ القالب",
      pillar: "Agent",
      milestoneId: null,
      targetFile: "power-of-now-agent2/SKILL.md (§2.1)",
      gapEvidence: "G-AG-01/02/03: غياب Commercial Scaffolding (Offer 1.9/5)، 0/7 بدائل استراتيجية، وتكرار نفس القالب عبر البراندات.",
      sourceType: "GitHub",
      sourceUrl: "coreyhaines31/marketingskills/offers + sushpadhye6789/retail-marketing-skills/{strategy-consistency-check, first-principles}",
      extractedText: "6-slot Offer Scaffolding بوضع [سعر يُؤكَّد] / [هامش يُؤكَّد] / [Human Entry Required] للرقم الناقص فقط + جدول strategy_options إلزامي (A/B/C) + بوابة اتساق ومنع نسخ القوالب (إحالة إلى positioning §2.1 للـ Swap Test). التفاصيل الكاملة في docs/AGENT_2_EXTRACTION_GATE.md.",
      rationale: "معتمد من Chief Orchestrator بعد 4 تعديلات (توحيد source+captured_at وHuman Entry Required وإزالة الشرطات الطويلة وإحالة Swap Test).",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-02",
      title: "نموذج الكافيهات والمحامص + سلم كومبو المطاعم (Good-Better-Best)",
      pillar: "Skills",
      milestoneId: "M3",
      targetFile: "power-of-now-agent2/.agent/skills/fnb-menu-engineering/SKILL.md (§3.1)",
      gapEvidence: "أضعف نقطة في الدفعة: Offer Economics = 1.9/5 والكافيهات = 1/5 (Frio, Roots, Noi.eg).",
      sourceType: "GitHub",
      sourceUrl: "sushpadhye6789/retail-marketing-skills/{pricing, offers} + coreyhaines31/marketingskills/offers",
      extractedText: "مسار الكافيه والمحمصة (Drink+Food Pairing، Off-Peak Seating مشروط بساعات العمل و### 5 Dayparting، Bean Starter Pack للمحامص فقط) + سلم Good-Better-Best للمطاعم + No Discount-to-Acquire عند غياب Brand Tier المؤكد.",
      rationale: "معتمد من Chief Orchestrator بعد 4 تعديلات (إزالة افتراض الواي فاي والمطبوع وربط Brand Tier المفقود).",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-03",
      title: "باقات الملابس، عكس مخاطرة المقاس، عتبة الشحن، وتشخيص المقاسات البطيئة",
      pillar: "Skills",
      milestoneId: "M3",
      targetFile: "power-of-now-agent2/.agent/skills/retail-and-store-growth/SKILL.md (§3.1)",
      gapEvidence: "Slava وAntiguo عرضا أسعار قطع مفردة فقط بلا Outfit Bundle أو شحن/استبدال أو تشخيص ركود مقاسات.",
      sourceType: "GitHub",
      sourceUrl: "sushpadhye6789/retail-marketing-skills/{overstock, offers, pricing}",
      extractedText: "Outfit Bundle (Good/Better/Best) + Size/Exchange Risk-Reversal + Free-Shipping AOV Threshold + تشخيص 5 أسباب لركود المقاسات + قناة التصريف حسب Brand Tier (مع قيد غياب Brand Tier المؤكد).",
      rationale: "معتمد من Chief Orchestrator بعد تعديلين (لن يُعاد توفيرها بدل تصنيعها للبوتيكات + fail-safe لغياب Brand Tier).",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-04",
      title: "بوابة رفض Swap Test ضد منافس مسمّى (المالك الوحيد) + Claim Gate",
      pillar: "Skills",
      milestoneId: "M2",
      targetFile: "power-of-now-agent2/.agent/skills/positioning/SKILL.md (§2.1)",
      gapEvidence: "Swap Test = 2.6/5 بسبب غياب بوابة رفض بالاسم ضد منافسي الإسماعيلية.",
      sourceType: "GitHub",
      sourceUrl: "Fearofsnakes/pmm-skillset/positioning-audit + boringmarketer/positioning-angles",
      extractedText: "فرز Saturated/Contested/White Space (مع قيد < 3 منافسين) + Named-Competitor Swap Test كمالك وحيد داخل Agent 2 + Positioning Debt + قائمة علشان الكلام ده يبقى حقيقي.",
      rationale: "معتمد من Chief Orchestrator كمالك وحيد لقاعدة Swap Test لمنع التكرار عبر 4 ملفات.",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-05",
      title: "تقسيم لحظات الشراء ومولّدات الزوايا الـ 8 حسب تشبّع السوق",
      pillar: "Skills",
      milestoneId: "M2",
      targetFile: "power-of-now-agent2/.agent/skills/positioning/SKILL.md (§2.2)",
      gapEvidence: "تشابه زوايا التموضع بين براندات نفس القطاع في جولة 1.",
      sourceType: "GitHub",
      sourceUrl: "boringmarketer/boring-marketing-skills/positioning-angles",
      extractedText: "Moment Split (فورية/يومية/مخطّط لها للمطاعم والملابس) + 8 مولّدات زوايا مع حظر كتابة أرقام مراحل Schwartz في المخرج المسلّم للمالك.",
      rationale: "معتمد من Chief Orchestrator بعد إضافة حارس منع اختلاق النتائج والمدد في Transformation.",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-06",
      title: "المبادئ الأولى، فحص الميزة الدائمة (Local B2C Moat)، وتدقيق الأولويات",
      pillar: "Skills",
      milestoneId: "M3",
      targetFile: "power-of-now-agent2/.agent/skills/marketing-strategy/SKILL.md (§1.1)",
      gapEvidence: "أولويات عامة دون تحديد ميزة تراكمية واحدة يبنيها المالك.",
      sourceType: "GitHub",
      sourceUrl: "sushpadhye6789/retail-marketing-skills/{first-principles, moat-builder, consistency}",
      extractedText: "اختبار المبادئ الأولى (4 ركائز) + اختيار Local B2C Moat واحد (Owned Audience / Brand / Habit / Location) + إحالة مختصرة لتدقيق أولويات ### 1.",
      rationale: "معتمد من Chief Orchestrator بعد تقليص تكرار ### 1 وإضافة (بإذن العميل إن وُجد).",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-07",
      title: "بوابة فلترة الإشارة من الضوضاء قبل احتساب VoC >= 5",
      pillar: "Skills",
      milestoneId: "M1",
      targetFile: "power-of-now-agent2/.agent/skills/customer-research/SKILL.md (§2.1)",
      gapEvidence: "إيجابية كاذبة في Noi.eg: 5 تعليقات كلها مبروك/GIPHY/Follow.",
      sourceType: "GitHub",
      sourceUrl: "Fearofsnakes/pmm-skillset/voc-synthesis",
      extractedText: "جدول Noise vs Weak Interest vs Substantive Signal + حفظ Echo Language + توحيد التكرار High (Confirmed) / Medium (Emerging) / Low (Anecdotal) + Say-Do Gap + ما لا نعرفه بعد.",
      rationale: "معتمد من Chief Orchestrator بعد توحيد المصطلح مع customer-research §3.",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-08",
      title: "عقد content_cards_3phase المحدّث وتوجيه 3 قطاعات (+ قيد JSON schema)",
      pillar: "Workflow",
      milestoneId: "M4",
      targetFile: "power-of-now-agent2/SKILL.md (### ط) + stage03-v2 JSON schema",
      gapEvidence: "G-WF-01/02: عنق زجاجة يسقط 3-Part Hook وShot List وسكريبتات الإغلاق ويدمج الكافيه بالمطعم.",
      sourceType: "GitHub",
      sourceUrl: "msitarzewski/agency-agents/carousel + arnabbagxd/Brand-building-skills/whatsapp-marketing",
      extractedText: "إلزام حقول three_part_hook، arabic_mobile_shot_list، carousel_outline، comment_reply_script، whatsapp_closing_flow + جدول 3 قطاعات (مطعم | كافيه/محمصة مع فصل البن | ملابس). ملاحظة A2-08: يتطلب تحديث stage03-v2 JSON schema بالتوازي.",
      rationale: "معتمد من Chief Orchestrator بعد فصل خصائص المحمصة عن الكافيه وتنبيه اعتمادية JSON schema.",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-09a",
      title: "بروتوكول الخطوة 0 الإلزامي لـ learning_log.json وحلقة الـ Delta",
      pillar: "Workflow",
      milestoneId: "M4",
      targetFile: "power-of-now-agent2/.agent/skills/compound-learning/SKILL.md (بعد L34)",
      gapEvidence: "G-WF-03: 0/7 ملفات learning_log.json مُنشأة فعلياً.",
      sourceType: "GitHub",
      sourceUrl: "msitarzewski/agency-agents/carousel + boringmarketer/direct-response-copy",
      extractedText: "Read-or-Create إلزامي في الخطوة 0 (بـ Client Isolation) + تثبيت تعديلات المالك في checks[] + 3 سطور Delta-Loop في نهاية كل جولة (Applied Priors / Observed Delta / Next Brief Change).",
      rationale: "معتمد من Chief Orchestrator بعد تصحيح موضع الإدراج إلى ما بعد L34 خارج بلوك JSON.",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-09b",
      title: "تنظيف تكرار جداول Mobile Shot Lists داخل production-brief",
      pillar: "Workflow",
      milestoneId: "M4",
      targetFile: "power-of-now-agent2/.agent/skills/production-brief/SKILL.md (L24, L51–55, L59–77, L82)",
      gapEvidence: "G-WF-04: تكرار جداول Shot List رغم نقل ملكيتها الحصرية إلى video/SKILL.md.",
      sourceType: "Other",
      sourceUrl: "تدقيق داخلي مقابل video/SKILL.md",
      extractedText: "الإبقاء التام على L48 (بوابة الاتساق) وL56 (Fidelity Laddering)؛ وحذف التكرار فقط في L51–55 وL59–77 وتحديث إحالتي L24 وL82 إلى video/SKILL.md.",
      rationale: "معتمد من Chief Orchestrator بعد تصحيح خطأ خطير كان سيحذف بوابة الاتساق وFidelity Laddering.",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-10",
      title: "معادلة DR وقوالب إغلاق Comment → DM → WhatsApp لـ 4 مسارات",
      pillar: "Skills",
      milestoneId: "M5",
      targetFile: "power-of-now-agent2/.agent/skills/copywriting/SKILL.md (§3)",
      gapEvidence: "0 سكريبت رد كومنت/واتساب جاهز عبر الـ 7 براندات (Funnel Closing = 2.0/5).",
      sourceType: "GitHub",
      sourceUrl: "arnabbagxd/Brand-building-skills/whatsapp-marketing + boringmarketer/direct-response-copy",
      extractedText: "DR Micro-Formula (4 قطع) + 3-Turn Opt-in Closing Scripts مفصولة لـ: (1) مطعم (2) كافيه مشروب/جلسة (3) محمصة/بن عند ثبوته (4) ملابس/ريتيل، مع ملاحظة استبدال [...] قبل الإرسال الفعلي.",
      rationale: "معتمد من Chief Orchestrator بعد فصل الكافيه عن المحمصة وإزالة افتراض V60 و'المقاس المضمون'.",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-11",
      title: "فحص الإغلاق النهائي قبل الحفظ (Anti-Slop + RTL بصري)",
      pillar: "Skills",
      milestoneId: "M5",
      targetFile: "power-of-now-agent2/.agent/skills/copywriting/SKILL.md (§بوابة النظافة)",
      gapEvidence: "Layer A ai-tells = 0/7 (خرق — وNot X—Y وPerfect Balance).",
      sourceType: "GitHub",
      sourceUrl: "sushpadhye6789/retail-marketing-skills/no-ai-slop + heydamir/unslop (CC-BY-4.0)",
      extractedText: "بوابة صامتة من 7 بنود قبل الحفظ: Em-Dash Ban، No Contrast/Colon Reveals (تُدمج مع L59)، إحالة Swap Test لـ positioning §2.1، No Perfect Balance، Retail Copy Check، نظافة RTL البصرية (unslop)، Detect vs Edit.",
      rationale: "معتمد من Chief Orchestrator بعد 4 تعديلات وتوضيح حدود عدم إزالة تقارير الفحص الداخلية.",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-12",
      title: "قالب الكاروسيل المرن (4–6 شرائح) وتشخيص الهوك ومطابقة الوعد",
      pillar: "Skills",
      milestoneId: "M5",
      targetFile: "power-of-now-agent2/.agent/skills/ad-creative/SKILL.md (§5)",
      gapEvidence: "غياب هيكل الكاروسيل وتشخيص مستوى الوعي وPromise-Match.",
      sourceType: "GitHub",
      sourceUrl: "msitarzewski/agency-agents/carousel + boringmarketer/direct-response-copy",
      extractedText: "كاروسيل 4–6 شرائح مرنة (Hook → Pain → Proof → Option → Offer → CTA) بصيغة JPG/PNG ومنطقة آمنة ~26% (500px على 9:16 وفق short-form-video-specs.md) + تصنيفات وعي داخلية (واعي بالمشكلة) + Promise-Match.",
      rationale: "معتمد من Chief Orchestrator بعد تصحيح 'مشكلجي' → 'واعي بالمشكلة' وتصحيح 20% → ~26%.",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    },
    {
      id: "EX-13",
      title: "Tear-Down من سطرين + جدول 5 اعتراضات مكتمل + منع قوالب الشرائح",
      pillar: "Skills",
      milestoneId: "M6",
      targetFile: "power-of-now-agent2/.agent/skills/sales-enablement/SKILL.md (§1–3)",
      gapEvidence: "صفوف 2–5 في جدول الاعتراضات فارغة (...) + شرائح قالبية مكررة (Pitch = 2.7/5).",
      sourceType: "GitHub",
      sourceUrl: "boringmarketer/pitch-the-fix + coreyhaines31/sales-enablement",
      extractedText: "2-Line Before/After WhatsApp Tear-Down (بدون مدد مفترضة، بحد أقصى 3 لمسات بعد موافقة المؤسس) + جدول 7 أعمدة مكتمل لـ 5 اعتراضات + Anti-Boilerplate 6-Slide Rule (إحالة Swap Test).",
      rationale: "معتمد من Chief Orchestrator بعد 7 تعديلات (حذف أسبوعين/10 دقايق/دقيقة واحدة واستعادة عمود الفئة).",
      approvalStatus: "approved",
      appliedInA208: true,
      founderNote: "معتمد من المالك (Dn) ومطبّق في A2-08 (Agent 2 v2.1.0).",
      createdAt: "2026-12-27",
      decidedAt: "2026-12-27"
    }
  ]
};
