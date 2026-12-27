/* Power of Now OS — Agent 2 Audit & Evolution Tracker Seed Data
 * Isolated standalone data file (T29). Zero fake scores or invented gaps (100% Evidence Rule).
 */
window.AGENT2_TRACKER_SEED = {
  meta: {
    schemaVersion: "1.0",
    title: "لوحة تتبع فحص وتطوير Agent 2",
    subtitle: "3 محاور فحص (Agent | Workflow | Skills × M1–M6) · استخراج النصوص الدقيقة وبوابة الموافقة · مقارنة قبل/بعد بطبقتين على 7 براندات",
    updatedAt: "2026-12-27",
    activePhase: "phase-2",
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
      evidenceNote: "7/7 براندات v2.0.0 × 6 مخرجات منظّمة = 42 مخرجاً مرفوعة في Supabase (agent2_runs / agent2_deliverables) + إصلاح evidence_package_adapter.py.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-04",
      phaseId: "phase-2",
      title: "فحص الـ 7 براندات بمسطرة الطبقتين (أ + ب) وتسجيل جولة 1",
      description: "تقييم كل براند بـ Layer A (نجاح/رسوب صارم) و Layer B (6 معايير وكالة من 1 إلى 5 بالأدلة).",
      status: "pending",
      gate: false,
      owner: "Orchestrator + Wing 3",
      evidenceNote: "",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-05",
      phaseId: "phase-3",
      title: "تشخيص الفجوات مقسّمة إلى: Agent | Workflow | Skills (M1–M6)",
      description: "فصل واضح بين مشاكل عقلية/حوكمة الأيجنت، وتسليم الـ Workflow، وفجوات الـ 20 مهارة على المحطات الـ 6.",
      status: "pending",
      gate: false,
      owner: "Orchestrator",
      evidenceNote: "",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-06",
      phaseId: "phase-3",
      title: "البحث في References v8 وGitHub والاتفاق على المصادر الخارجية",
      description: "حصر المهارات المرشحة لحل الفجوات المثبتة في A2-05 والاتفاق مع المالك على الملفات التي ستُفتح.",
      status: "pending",
      gate: false,
      owner: "Orchestrator + Founder",
      evidenceNote: "",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-07",
      phaseId: "phase-3",
      title: "قراءة الملفات المختارة واستخراج النصوص الدقيقة (Exact Fit Texts)",
      description: "استخراج الـ Framework / Checklist / القالب المناسب وتطويعه للسوق المصري، ثم عرضه في ⛔ بوابة موافقة المالك.",
      status: "pending",
      gate: true,
      owner: "Founder Approval Gate",
      evidenceNote: "ممنوع إدخال أي حرف في ملفات Agent 2 قبل موافقة المالك الصريحة على النص المستخرج.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-08",
      phaseId: "phase-4",
      title: "تطبيق النصوص والتعديلات المعتمدة على Agent / Workflow / Skills",
      description: "تطبيق البنود التي حصلت على حالة «معتمد» فقط داخل power-of-now-agent2/ وتوثيق كل تغيير.",
      status: "pending",
      gate: false,
      owner: "Orchestrator",
      evidenceNote: "",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-09",
      phaseId: "phase-4",
      title: "إعادة تشغيل Agent 2 على نفس الـ 7 براندات (جولة 2)",
      description: "تشغيل الجولة الثانية على نفس الـ 7 براندات وتحديث الداشبورد لقياس أثر التطوير بعدالة.",
      status: "pending",
      gate: false,
      owner: "Agent 2",
      evidenceNote: "",
      updatedAt: "2026-12-27"
    },
    {
      id: "A2-10",
      phaseId: "phase-4",
      title: "إصدار جدول المقارنة النهائي (قبل vs بعد) وملخص التطور (Changelog)",
      description: "تصدير جدول المقارنة على الطبقتين أ + ب، والرسوم البيانية، وقائمة التغييرات الفعلية.",
      status: "pending",
      gate: false,
      owner: "Orchestrator",
      evidenceNote: "",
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
      pipelineStage: "round1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (stage03-v2-dryrun · 6 مخرجات v2.0.0) — جاهز لفحص A2-04.",
      round1: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      }
    },
    {
      id: "gemo-burger",
      name: "Gemo Burger",
      sector: "مطعم",
      subSector: "Takeaway & Fast Food",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "round1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (gemo-burger-v2-run1 · 6 مخرجات v2.0.0) — جاهز لفحص A2-04.",
      round1: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      }
    },
    {
      id: "frio-coffee-house",
      name: "Frio Coffee House",
      sector: "كافيه",
      subSector: "Cafes & Specialty Coffee",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "round1_done",
      urls: { fb: "https://www.facebook.com/friocoffeehouse/", ig: "", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (frio-coffee-house-v2-run1 · 6 مخرجات v2.0.0 · 6 إعلانات Meta · رابط IG _u/ مكسور · VoC=0).",
      round1: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      }
    },
    {
      id: "slava-clothing",
      name: "Slava Clothing",
      sector: "ملابس",
      subSector: "Men's Casual Wear",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "round1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (slava-clothing-v2-run1 · 6 مخرجات v2.0.0) — جاهز لفحص A2-04.",
      round1: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      }
    },
    {
      id: "roots",
      name: "Roots",
      sector: "كافيه",
      subSector: "Cafes & Specialty Coffee",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "round1_done",
      urls: { fb: "https://www.facebook.com/rootsroastery", ig: "https://www.instagram.com/roots__roastery/", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (roots-v2-run1 · 6 مخرجات v2.0.0 · FB 13K / IG 27.1K · 60 صنف منيو مؤرشف · VoC=2).",
      round1: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      }
    },
    {
      id: "noi",
      name: "Noi.eg",
      sector: "كافيه",
      subSector: "Cafes & Specialty Coffee",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "round1_done",
      urls: { fb: "https://www.facebook.com/people/Noieg/100072495937766/", ig: "https://www.instagram.com/noi.eg/", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (noi-eg-v2-run1 · 6 مخرجات v2.0.0 · FB 10K / IG 36.1K · VoC=5 مجاملات).",
      round1: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      }
    },
    {
      id: "antiago",
      name: "Antiguo",
      sector: "ملابس",
      subSector: "Clothing & Fashion",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "round1_done",
      urls: { fb: "https://www.facebook.com/Antiguoo.eg", ig: "https://www.instagram.com/antiguo.eg/", tt: "" },
      notes: "جولة 1 مثبّتة في Supabase (antiguo-v2-run1 · 6 مخرجات v2.0.0 · FB 3.5K / IG 46.1K · Sector Guard: Apparel · VoC=1).",
      round1: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
      },
      round2: {
        layerA: { evidence_100: null, zero_assumptions: null, zero_ai_tells: null, sector_and_voc_guard: null },
        layerB: {
          entry_wedge: { score: null, note: "" },
          swap_test: { score: null, note: "" },
          offer_economics: { score: null, note: "" },
          funnel_closing: { score: null, note: "" },
          execution_readiness: { score: null, note: "" },
          pitch_convincingness: { score: null, note: "" }
        },
        deltaSummary: ""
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
          status: "unrated",
          note: ""
        },
        {
          id: "ag-governance-balance",
          label: "توازن الحوكمة مع الإبداع التسويقي",
          question: "هل قواعد الحوكمة (فصل الحقيقة عن الاستنتاج، منع الهبد، تعدد البدائل الاستراتيجية بالمقايضة) شغالة من غير ما تكتّف إبداعه التسويقي؟",
          status: "unrated",
          note: ""
        },
        {
          id: "ag-tradeoffs",
          label: "تعدد البدائل الاستراتيجية بالمقايضة",
          question: "هل بيطرح اتجاهين أو 3 متمايزين بوضوح (مكسب / مخاطرة / متطلب) قبل التوصية بواحد؟",
          status: "unrated",
          note: ""
        }
      ],
      gaps: []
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
          status: "unrated",
          note: ""
        },
        {
          id: "wf-conditional-sector",
          label: "توفير الوقت والـ Conditional Routing لكل قطاع",
          question: "هل الـ Conditional Routing بيشغّل المهارات الصح لكل قطاع (مطعم vs كافيه vs ملابس) وبيتخطى غير اللازم؟",
          status: "unrated",
          note: ""
        },
        {
          id: "wf-memory-delta",
          label: "ربط حلقة الذاكرة (learning_log.json) والمقارنة (Delta-loop)",
          question: "هل learning_log.json والمقارنة بين الجولات مربوطتان في المسار صح وتؤثران فعلاً في الجولة التالية؟",
          status: "unrated",
          note: ""
        }
      ],
      gaps: []
    },

    milestones: [
      {
        id: "M1",
        name: "M1 — تشخيص الحقيقة وتسريب المبيعات",
        nameEn: "Diagnosis & Market Truth",
        question: "هل لقطنا «فين الفلوس/الزباين بتضيع بالظبط» في الصفحة والخرائط والمنافسين، ولا طلعنا ملاحظات سطحية؟",
        sectorRatings: { restaurant: null, cafe: null, apparel: null },
        skills: [
          { name: "customer-research", role: "صوت الجمهور وJTBD وCounterevidence (VoC ≥ 5)", status: "unrated", note: "" },
          { name: "competitive-intelligence", role: "بدائل الشراء المحلية (local_battlefield) ومقارنة العروض", status: "unrated", note: "" },
          { name: "market-research", role: "موسمية مصر وتشبع السوق المحلي ومخاطر القوة الشرائية", status: "unrated", note: "" }
        ]
      },
      {
        id: "M2",
        name: "M2 — الشرائح والتموضع التنافسي",
        nameEn: "Segmentation & Positioning",
        question: "هل التموضع يخلّي الزبون يختار البراند ده تحديداً في الإسماعيلية؟ وهل ينجح في Swap Test (ماينفعش يركب على منافس لو شيلنا الاسم)؟",
        sectorRatings: { restaurant: null, cafe: null, apparel: null },
        skills: [
          { name: "consumer-segmentation", role: "شرائح B2C تغيّر القرار فعلاً (فرد/عائلة/شلة/حساسية سعر)", status: "unrated", note: "" },
          { name: "positioning", role: "منطق الاختيار وسلسلة So What? وTOWS", status: "unrated", note: "" },
          { name: "brand-management", role: "اتساق البراند عبر الفروع والقنوات وBrand Health", status: "unrated", note: "" }
        ]
      },
      {
        id: "M3",
        name: "M3 — هندسة العرض والمنطق التجاري للقطاع",
        nameEn: "Offer & Commercial Logic",
        question: "هل العرض مربح ومفصّل على اقتصاديات القطاع؟ (مطعم = كومبو/هامش؛ كافيه = مشروب+صنف/أوقات ركود وقعدة؛ ملابس = طقم/مقاسات/استبدال وشحن بدون حرق سعر)",
        sectorRatings: { restaurant: null, cafe: null, apparel: null },
        skills: [
          { name: "marketing-strategy", role: "الأولويات الاستراتيجية ومستوى البراند ونموذج التوزيع", status: "unrated", note: "" },
          { name: "opportunity-analysis", role: "تحويل إشارات الصيد إلى فرص مرتبة بـ Impact/Effort", status: "unrated", note: "" },
          { name: "fnb-menu-engineering", role: "هندسة منيو F&B فقط (Range role / كومبو / Dayparting)", status: "unrated", note: "" },
          { name: "retail-and-store-growth", role: "Footfall / NAP / POS / حماية الهامش والولاء الواقعي", status: "unrated", note: "" }
        ]
      },
      {
        id: "M4",
        name: "M4 — معمارية الحملة ومسار التحويل",
        nameEn: "Campaign & Funnel Architecture",
        question: "هل Master Campaign ← Sub-Campaigns ← 3-Phase Funnel مترابطة من أول لفت الانتباه (Trigger) لحد الثقة (Engagement) لحد الشراء (Conversion)؟",
        sectorRatings: { restaurant: null, cafe: null, apparel: null },
        skills: [
          { name: "marketing-plan", role: "خطة 90 يوماً (AARRR + Master Campaign + DRASCI)", status: "unrated", note: "" },
          { name: "content-calendar", role: "تقويم أسبوعي/شهري مصري وContent Atoms", status: "unrated", note: "" },
          { name: "production-brief", role: "موجز حملة موحد يمنع انجراف الرسالة/العرض", status: "unrated", note: "" }
        ]
      },
      {
        id: "M5",
        name: "M5 — الإبداع، الكوبي، وإغلاق البيعة",
        nameEn: "Creative, Copy & Conversion Closing",
        question: "هل الهوك يوقف السكرول فعلاً؟ وهل الكابشن بيسلّم لوجهة طلب واضحة + سكريبت رد في الكومنت/الواتساب يقفل الأوردر فوراً؟",
        sectorRatings: { restaurant: null, cafe: null, apparel: null },
        skills: [
          { name: "ad-creative", role: "هوكات ثلاثية وزوايا إعلانية مصرية (Thumbstop → CTR)", status: "unrated", note: "" },
          { name: "copywriting", role: "كابشن وإعلانات وردود DM/واتساب + Arabic AI-Tells Gate", status: "unrated", note: "" },
          { name: "video", role: "إخراج ومونتاج موبايل 15–30s وملكية Shot List الوحيدة", status: "unrated", note: "" }
        ]
      },
      {
        id: "M6",
        name: "M6 — إقناع العميل والقياس والتعلّم",
        nameEn: "Agency Pitch, Eval & Learning",
        question: "هل الـ Demo ورسالة Pitch-the-Fix والرد على الاعتراضات يخلو صاحب المحل يقتنع يبدأ معانا بـ Entry-Wedge Z؟",
        sectorRatings: { restaurant: null, cafe: null, apparel: null },
        skills: [
          { name: "sales-enablement", role: "Pitch-the-Fix + 5-Step Objection Table + Entry-Wedge Z", status: "unrated", note: "" },
          { name: "performance-analysis", role: "حساب دقيق ونوافذ مغلقة وفصل الملاحظة عن فرضية السبب", status: "unrated", note: "" },
          { name: "compound-learning", role: "تحديث learning_log.json وحلقة التحسين المستمر", status: "unrated", note: "" }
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

  extractions: []
};
