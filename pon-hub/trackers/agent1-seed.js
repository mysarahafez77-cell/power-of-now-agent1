/* Power of Now OS — Agent 1 Audit & Evolution Tracker Seed Data (T29-v2 / D24)
 * Strictly isolated namespace: agent_1 | Local Storage key: pon_hub_tracker:v1:agent_1
 * Zero fabricated scores (100% Evidence Rule — sourced from docs/AGENT_1_PROGRESS.md & docs/DECISIONS_AND_SOLUTIONS.md).
 */
window.AGENT1_TRACKER_SEED = {
  meta: {
    schemaVersion: "v1",
    agentId: "agent_1",
    title: "لوحة تتبع فحص وتطوير Agent 1",
    subtitle: "محرك سحب السوق والأدلة · Team A (Baseline) مقابل Team B (Challenger) · قناة Instant Data Scraper وبوابة Apify",
    updatedAt: "2026-12-29",
    activePhase: "phase-3",
    cohortName: "Ismailia Market Cohort (7 Brands)",
    agentVersionBefore: "v1.5.1 (Team A — Baseline)",
    agentVersionAfter: "v1.6 Challenger (Team B)"
  },

  phases: [
    {
      id: "phase-1",
      code: "Phase 1",
      name: "المرحلة 1 — Core Scraper & Active Investigator (Team A)",
      goal: "تثبيت محرك السحب v1.5، حارس التجميد Watchdog، جدول menu_items، وتأمين Supabase قبل أي تجارب جديدة."
    },
    {
      id: "phase-2",
      code: "Phase 2",
      name: "المرحلة 2 — Quality Audit (G20 / G21 / Freshness)",
      goal: "رصد الفجوات الحقيقية من تشغيلات Agent 1 الحية وتوثيقها بدون إخفاء أي نقص بيانات."
    },
    {
      id: "phase-3",
      code: "Phase 3",
      name: "المرحلة 3 — Team B Challengers & Manual Input",
      goal: "تقييم بدائل وقنوات إدخال إضافية (مثل Instant Data Scraper كـ Chrome Extension) ومفاهيم Apify عبر البوابة الإلزامية."
    },
    {
      id: "phase-4",
      code: "Phase 4",
      name: "المرحلة 4 — Verified Promotion to Team A",
      goal: "ترقية التحسينات التي تثبت تفوقها بالأدلة وبعد موافقة المؤسس فقط (بواسطة قيد DB الصارم)."
    }
  ],

  tasks: [
    {
      id: "A1-01",
      phaseId: "phase-1",
      title: "ترقية Active Investigator v1.5 (الألبومات، البحث الموجّه، ردود السعر)",
      description: "تفعيل القواعد الـ 5 في scripts/active_investigator.py مع سقف <= 12 صورة ووسم archived_price.",
      status: "done",
      gate: false,
      owner: "Agent 1",
      evidenceNote: "T35 / D20 (7b8117b) — Burger House 100% PASS، Lemo's 60 صنف منيو أرشيفي موسوم بوضوح.",
      updatedAt: "2026-12-21"
    },
    {
      id: "A1-02",
      phaseId: "phase-1",
      title: "تفعيل Windows Watchdog + menu_items + compute_price_tier()",
      description: "حارس تجميد taskkill /T /F، فصل الكومبو/4X Bucket، واستبعاد الأسعار الأرشيفية من الشريحة.",
      status: "done",
      gate: false,
      owner: "Wing 1",
      evidenceNote: "T36 / D21 — Hot Pizza نزل من 20,089s إلى 464s، وتم ربط 144+ صفاً في public.menu_items.",
      updatedAt: "2026-12-22"
    },
    {
      id: "A1-03",
      phaseId: "phase-1",
      title: "تحصين evidence_package_adapter.py وتوحيد 9 جداول آمنة",
      description: "ضمان تسليم حزمة أدلة 8 حقول خالية من الفقد لـ Agent 2 وتوسيع MACRO_SECTOR_MAP.",
      status: "done",
      gate: false,
      owner: "Wing 1",
      evidenceNote: "تمت معالجة T39 في adapter وإبعاد جدولي agent2 المحميين بـ RLS عن قائمة القراءة العامة.",
      updatedAt: "2026-12-27"
    },
    {
      id: "A1-04",
      phaseId: "phase-2",
      title: "توثيق فجوة G20: reviews_count = null في Headless Google Maps",
      description: "عرض 'غير متاح' بصدق بدلاً من 0، ودراسة فتح تبويب المراجعات أو بديل رسمي.",
      status: "review",
      gate: false,
      owner: "Wing 1",
      evidenceNote: "D20 / G20 — مسجلة في docs/DECISIONS_AND_SOLUTIONS.md كـ Open Minor.",
      updatedAt: "2026-12-22"
    },
    {
      id: "A1-05",
      phaseId: "phase-2",
      title: "توثيق فجوة G21: fallback لـ yt-dlp في بعض حسابات TikTok",
      description: "دعم قراءة بطاقات الفيديو من DOM/JSON المتصفح عند فشل استخراج secUid.",
      status: "pending",
      gate: false,
      owner: "Wing 1",
      evidenceNote: "G21 — Brother's Men's Wear TikTok أعاد خطأ secondary user ID مع عزل المنصة.",
      updatedAt: "2026-12-22"
    },
    {
      id: "A1-06",
      phaseId: "phase-3",
      title: "تصميم قناة الإدخال الإضافية Instant Data Scraper (Chrome Extension)",
      description: "قناة إدخال يدوية اختيارية تصب في قالب Agent 1 الموحد مع احترام archived_price وفلتر الحداثة (ليست بديلاً كاملاً لمحرك السحب).",
      status: "pending",
      gate: true,
      owner: "Agent 1 + Founder",
      evidenceNote: "معتمدة معمارياً في D24 (T29-v2) بتاريخ 2026-12-29.",
      updatedAt: "2026-12-29"
    },
    {
      id: "A1-07",
      phaseId: "phase-3",
      title: "فرز مفاهيم Apify عبر بوابة القبول الإلزامية",
      description: "لا يدخل أي مفهوم إلى agent_improvements إلا بعد الإجابة على: هل يحل فجوة مسجّلة فعلاً في A1 ويضيف قيمة في السوق المصري؟",
      status: "pending",
      gate: true,
      owner: "Founder",
      evidenceNote: "قيد الترقية chk_agent_improvements_promotion_gate مفعّل ومختبر حياً في Supabase.",
      updatedAt: "2026-12-29"
    },
    {
      id: "A1-08",
      phaseId: "phase-4",
      title: "ترقية أول Challenger ناجح من Team B إلى Team A",
      description: "مقارنة قبل/بعد على نفس عينة البراندات وموافقة المؤسس قبل الترقية النهائية.",
      status: "pending",
      gate: true,
      owner: "Founder + Orchestrator",
      evidenceNote: "لم تبدأ بعد — بانتظار تسجيل تجارب Team B في DB التحسينات.",
      updatedAt: "2026-12-29"
    }
  ],

  layerACriteria: [
    {
      id: "non_destructive_upsert",
      name: "عدم مسح البيانات السابقة (Non-Destructive Upsert)",
      desc: "عدم استبدال تعليقات أو ألوان أو سكرين شوتس المالك بمصفوفة فارغة."
    },
    {
      id: "archived_price_freshness",
      name: "حارس الحداثة (archived_price)",
      desc: "وسم الأسعار الأقدم من 12 شهراً واستبعادها من حساب price_tier الحالي."
    },
    {
      id: "strict_market_role_ismailia",
      name: "عزل السوق (Ismailia Only)",
      desc: "تعيين local_battlefield للإسماعيلية فقط وباقي المحافظات inspiration_lab."
    },
    {
      id: "zero_secret_leak",
      name: "حماية الأسرار والأمان",
      desc: "صفر مفاتيح سرية أو كوكيز في المخرجات أو السجلات."
    }
  ],

  layerBCriteria: [
    {
      id: "platform_coverage",
      name: "تغطية المنصات الرسمية (FB/IG/TT/Maps)",
      desc: "الوصول للحساب الرسمي الأكبر والأكثر نشاطاً بدون خلط الصفحات الفرعية."
    },
    {
      id: "price_menu_extraction",
      name: "استخراج المنيو والأسعار والعروض",
      desc: "تفكيك الألبومات والصور وفصل الأصناف الفردية عن الكومبو."
    },
    {
      id: "reels_video_depth",
      name: "عمق تحليل الريلز والمشاهدات",
      desc: "جلب المشاهدات الحقيقية والتفريغ الصوتي المنظّف بدون هلوسة موسيقية."
    },
    {
      id: "comments_reply_hygiene",
      name: "نظافة التعليقات وسلوك الرد",
      desc: "إزالة شوائب فيسبوك ورصد ردود الصفحة الرسمية على أسئلة الأسعار."
    },
    {
      id: "speed_cost_watchdog",
      name: "السرعة وحماية الكوتا (Watchdog)",
      desc: "إنهاء التشغيل بدون تجميد وبأقل استهلاك توكنز ممكن."
    },
    {
      id: "evidence_adapter_handoff",
      name: "جودة التسليم لـ Agent 2",
      desc: "حزمة Evidence Package موحدة من 8 حقول مع تقييد المنصات المسحوبة فعلياً."
    }
  ],

  brands: [
    {
      id: "burger-house",
      name: "Burger House برجر هاوس",
      sector: "مطاعم",
      subSector: "Burger & Fast Food",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "agent1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "100% PASS على v1.5 — لم تُسجل درجات المسطرة الجديدة (Layer A/B) لهذا التراكر بعد.",
      round1: { layerA: {}, layerB: {}, deltaSummary: "" },
      round2: { layerA: {}, layerB: {}, deltaSummary: "" }
    },
    {
      id: "gemo-burger",
      name: "Gemo Burger",
      sector: "مطاعم",
      subSector: "Burger & Broast",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "agent1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "89% PASS على v1.5 — 17 عرض مسعّر و34 صنف أرشيفي وريلز حتى 3.9M.",
      round1: { layerA: {}, layerB: {}, deltaSummary: "" },
      round2: { layerA: {}, layerB: {}, deltaSummary: "" }
    },
    {
      id: "hot-pizza",
      name: "Hot Pizza",
      sector: "مطاعم",
      subSector: "Pizza",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "agent1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "100% PASS بعد تفعيل Watchdog (464s بدلاً من 20,089s).",
      round1: { layerA: {}, layerB: {}, deltaSummary: "" },
      round2: { layerA: {}, layerB: {}, deltaSummary: "" }
    },
    {
      id: "lemos",
      name: "Lemo's",
      sector: "مطاعم",
      subSector: "Pizza & Italian",
      governorate: "Ismailia",
      isNew: false,
      pipelineStage: "agent1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "100% PASS — 60 صنف منيو أرشيفي موسوم archived_price=true.",
      round1: { layerA: {}, layerB: {}, deltaSummary: "" },
      round2: { layerA: {}, layerB: {}, deltaSummary: "" }
    },
    {
      id: "roots",
      name: "Roots Roastery",
      sector: "كافيهات ومحامص",
      subSector: "Specialty Coffee",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "agent1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "تم سحبه ضمن M06 وM07 (إنستجرام 27.1K).",
      round1: { layerA: {}, layerB: {}, deltaSummary: "" },
      round2: { layerA: {}, layerB: {}, deltaSummary: "" }
    },
    {
      id: "noi-eg",
      name: "Noi.eg",
      sector: "كافيهات ومحامص",
      subSector: "Cafe",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "agent1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "تم سحبه ضمن M06 وM07 (إنستجرام 36.1K).",
      round1: { layerA: {}, layerB: {}, deltaSummary: "" },
      round2: { layerA: {}, layerB: {}, deltaSummary: "" }
    },
    {
      id: "antiguo",
      name: "Antiguo",
      sector: "ملابس",
      subSector: "Fashion / Retail",
      governorate: "Ismailia",
      isNew: true,
      pipelineStage: "agent1_done",
      urls: { fb: "", ig: "", tt: "" },
      notes: "تم سحبه ضمن M06 بدون سكرين شوتس.",
      round1: { layerA: {}, layerB: {}, deltaSummary: "" },
      round2: { layerA: {}, layerB: {}, deltaSummary: "" }
    }
  ],

  pillars: {
    agent: {
      title: "محور الـ Agent (مخ Agent 1 — جمع الأدلة والتحقق)",
      subtitle: "مدى دقة التحقق من الحساب الرسمي، نظافة الإشارات، وعدم الهلوسة أو خلط الأسواق.",
      checks: [
        { id: "a1-c1", label: "اختيار الصفحة الرسمية الأكبر قبل السحب", status: "ok", note: "T16 مفعّل" },
        { id: "a1-c2", label: "حارس الحداثة archived_price (> 12 شهر)", status: "ok", note: "T35 / D20 مفعّل" },
        { id: "a1-c3", label: "عزل السوق (Ismailia = local_battlefield فقط)", status: "ok", note: "قاعدة دستورية" },
        { id: "a1-c4", label: "التصريح الصريح عند غياب عدد مراجعات Maps (G20)", status: "partial", note: "يعرض غير متاح بصدق، الحل الجذري قيد الدراسة" }
      ],
      gaps: [
        { id: "G20", title: "reviews_count = null في Headless Google Maps", severity: "medium", status: "open" },
        { id: "G21", title: "فشل yt-dlp في استخراج secondary user ID لبعض حسابات TikTok", severity: "low", status: "open" }
      ]
    },
    workflow: {
      title: "محور الـ Workflow (مسار التشغيل والقنوات)",
      subtitle: "ترتيب السحب الآلي، القنوات اليدوية الإضافية، وحارس التجميد والتسليم إلى Agent 2.",
      handoffChain: [
        "URL Discovery / Verification",
        "FB / IG / TT / Maps Scrapers",
        "Active Investigator + Vision OCR",
        "Non-Destructive Upsert (Supabase)",
        "Evidence Package Adapter (8 Fields)"
      ],
      checks: [
        { id: "a1-w1", label: "عزل أخطاء كل براند في RUN BATCH", status: "ok", note: "T09 مفعّل" },
        { id: "a1-w2", label: "إنهاء العمليات المعلّقة عبر Windows Watchdog", status: "ok", note: "T36 مفعّل" },
        { id: "a1-w3", label: "تكامل قناة Instant Data Scraper كإدخال إضافي", status: "gap", note: "مصممة على الورق في D24 ولم تُبنَ بعد" }
      ],
      gaps: []
    },
    milestones: [
      {
        id: "M1",
        name: "اكتشاف والتحقق من الحساب الرسمي",
        nameEn: "Discovery & Verification",
        question: "هل نسحب الحساب الرسمي الأكبر والأنشط بدون خلط الصفحات الفرعية؟",
        sectorRatings: { restaurants: "unrated", cafes: "unrated", apparel: "unrated" },
        skills: [
          { name: "score_official_page_candidate", role: "Team A (Baseline)", status: "strong", note: "مفعّل في deep_scraper_v5.py" }
        ]
      },
      {
        id: "M2",
        name: "السحب متعدد المنصات (FB / IG / TT / Maps)",
        nameEn: "Multi-Platform Extraction",
        question: "هل القنوات الـ 4 بتتسحب بموثوقية مع تشخيص سبب أي فجوة؟",
        sectorRatings: { restaurants: "unrated", cafes: "unrated", apparel: "unrated" },
        skills: [
          { name: "scrapers.py (Maps / IG / TT)", role: "Team A (Baseline)", status: "needs_upgrade", note: "مفتوح: G20 و G21" },
          { name: "Instant Data Scraper (Extension)", role: "Team B (Challenger)", status: "unrated", note: "قناة إدخال يدوية إضافية قيد التقييم" }
        ]
      },
      {
        id: "M3",
        name: "تحليل الصور والألبومات والأسعار",
        nameEn: "Vision OCR & Price Mining",
        question: "هل بنلتقط العروض والمنيو من الصور مع وسم archived_price؟",
        sectorRatings: { restaurants: "unrated", cafes: "unrated", apparel: "unrated" },
        skills: [
          { name: "active_investigator.py", role: "Team A (Baseline)", status: "strong", note: "سقف <= 12 صورة + حارس الحداثة" },
          { name: "offer_tracker.py", role: "Team A (Baseline)", status: "strong", note: "فصل الكومبو عن الأصناف الفردية" }
        ]
      },
      {
        id: "M4",
        name: "تحليل الريلز والفيديو والصوت المصري",
        nameEn: "Video & Audio Depth",
        question: "هل بنستخرج مشاهدات حقيقية وتفريغ صوتي بدون هلوسة؟",
        sectorRatings: { restaurants: "unrated", cafes: "unrated", apparel: "unrated" },
        skills: [
          { name: "video_analyzer.py", role: "Team A (Baseline)", status: "strong", note: "VAD + Whisper + Watchdog 300s" }
        ]
      },
      {
        id: "M5",
        name: "الحفظ الآمن والنسخ الاحتياطي",
        nameEn: "Non-Destructive Sync & Watchdog",
        question: "هل الداتا بتتحفظ بأمان بدون مسح تعديلات المالك أو تعليق؟",
        sectorRatings: { restaurants: "unrated", cafes: "unrated", apparel: "unrated" },
        skills: [
          { name: "process_watchdog.py", role: "Team A (Baseline)", status: "strong", note: "taskkill /T /F على Windows" },
          { name: "backup_supabase.py", role: "Team A (Baseline)", status: "strong", note: "11 جدولاً حالياً" }
        ]
      },
      {
        id: "M6",
        name: "بوابة الأدلة والتسليم لـ Agent 2",
        nameEn: "Evidence Package Handoff",
        question: "هل حزمة 8 حقول دقيقة ومفحوصة بـ ops_validator؟",
        sectorRatings: { restaurants: "unrated", cafes: "unrated", apparel: "unrated" },
        skills: [
          { name: "evidence_package_adapter.py", role: "Team A (Baseline)", status: "strong", note: "9 جداول آمنة" },
          { name: "ops_validator.py", role: "Team A (Baseline)", status: "strong", note: "بطاقة تحقق بعد كل تشغيل" }
        ]
      }
    ],
    onDemandSkills: [
      { name: "ADD SCREENSHOTS (ingest_screenshots.py)", trigger: "منيو مصوّر أو ألبومات عروض مفقودة أو سكرين شوتس المالك", status: "Active On-Demand" },
      { name: "Instant Data Scraper (Chrome Extension)", trigger: "سحب قوائم يدوية سريعة من المتصفح بفلتر الحداثة وarchived_price", status: "Team B Planned" }
    ]
  },

  extractions: []
};
