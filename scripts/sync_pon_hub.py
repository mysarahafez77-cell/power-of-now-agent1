"""Auto-Sync Tracker Engine for Power of Now OS Founder Dashboard (pon-hub/hub-data.js)."""

from __future__ import annotations

import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ROOT_DIR = Path(__file__).resolve().parent.parent
_PON_HUB_DIR = _ROOT_DIR / "pon-hub"
_OUTPUT_JS = _PON_HUB_DIR / "hub-data.js"

_SKILL_ARABIC_META: dict[str, dict[str, str]] = {
    "using-superpowers": {
        "wing": "الجناح 1 — التخطيط والجودة",
        "title_ar": "بروتوكول تفعيل المهارات",
        "summary_ar": "تتأكد من اختيار وتفعيل المهارة المناسبة قبل البدء في أي مهمة حتى لا يعمل النظام بعشوائية.",
        "when_ar": "تشتغل تلقائياً في بداية أي محادثة أو طلب جديد قبل تنفيذ أي خطوة.",
    },
    "brainstorming": {
        "wing": "الجناح 1 — التخطيط والجودة",
        "title_ar": "العصف الذهني وتصميم الأفكار",
        "summary_ar": "تفحص الفكرة وتوضح المتطلبات والبدائل قبل كتابة أي كود أو تصميم ميزة جديدة.",
        "when_ar": "تشتغل قبل إنشاء أي ميزة جديدة أو شاشة أو تغيير كبير في سلوك النظام.",
    },
    "writing-plans": {
        "wing": "الجناح 1 — التخطيط والجودة",
        "title_ar": "كتابة خطط التنفيذ",
        "summary_ar": "تقسم أي مشروع أو تعديل كبير إلى خطوات صغيرة واضحة ومرتبة مع شروط نجاح لكل خطوة.",
        "when_ar": "تشتغل عندما يكون هناك طلب متعدد الخطوات قبل البدء في تعديل الملفات.",
    },
    "executing-plans": {
        "wing": "الجناح 1 — التخطيط والجودة",
        "title_ar": "تنفيذ الخطط بانضباط",
        "summary_ar": "تتابع تنفيذ الخطة خطوة بخطوة مع التوقف عند نقاط المراجعة والتأكد من عدم القفز على أي مهمة.",
        "when_ar": "تشتغل أثناء تنفيذ مراحل الخطة المعتمدة مباشرة.",
    },
    "systematic-debugging": {
        "wing": "الجناح 1 — التخطيط والجودة",
        "title_ar": "تشخيص الأعطال من الجذور",
        "summary_ar": "تبحث عن السبب الحقيقي وراء أي عطل أو فشل سحب بدلاً من وضع حلول مؤقتة تخفي المشكلة.",
        "when_ar": "تشتغل عند ظهور أي خطأ في الكود أو فشل في سحب منصة أو تعطل اختبار.",
    },
    "verification-before-completion": {
        "wing": "الجناح 1 — التخطيط والجودة",
        "title_ar": "التحقق بالإثبات قبل الإغلاق",
        "summary_ar": "تمنع إعلان انتهاء أي مهمة إلا بعد تشغيل اختبارات حية والتأكد بالأرقام أن كل شيء يعمل.",
        "when_ar": "تشتغل قبل إغلاق أي مهمة أو اعتماد أي Commit أو تسليم النتيجة للمالك.",
    },
    "requesting-code-review": {
        "wing": "الجناح 1 — التخطيط والجودة",
        "title_ar": "مراجعة الجودة قبل الاعتماد",
        "summary_ar": "تراجع التعديلات للتأكد من مطابقتها للمطلوب وخلوها من الأخطاء أو الزيادات غير الضرورية.",
        "when_ar": "تشتغل بعد إتمام المهام الكبيرة أو قبل دمج التعديلات واعتمادها رسمياً.",
    },
    "frontend-design": {
        "wing": "الجناح 2 — التصميم والواجهات",
        "title_ar": "تصميم الواجهات الاحترافية",
        "summary_ar": "ترسم واجهات مرتبة ومريحة بصرياً بتباين واضح وتنسيق عربي مضبوط بدون أشكال مكررة رتيبة.",
        "when_ar": "تشتغل عند بناء أو تطوير واجهة لوحة Agent 1 أو لوحة المؤسس pon-hub.",
    },
    "web-design-guidelines": {
        "wing": "الجناح 2 — التصميم والواجهات",
        "title_ar": "مراجعة قابلية الاستخدام والوصول",
        "summary_ar": "تراجع الواجهات للتأكد من سهولة القراءة على الموبايل والكمبيوتر وسرعة التفاعل وسلامة التباين.",
        "when_ar": "تشتغل عند طلب مراجعة واجهة أو فحص تجربة المستخدم والـ RTL.",
    },
    "power-of-now-ui-rules": {
        "wing": "الجناح 2 — التصميم والواجهات",
        "title_ar": "قواعد تصميم الداشبوردات وهوية Soft Agency Neo-Brutalism",
        "summary_ar": "تفرض قواعد تصميم الداشبوردات العربية (RTL F-Pattern، Modular Grid، تشريح الـ Widget، اختيار الرسوم البيانية، وتوزيع الألوان 60-30-10 بهوية Soft Neo-Brutalism) مع فصل تام بين dashboard وpon-hub وpon-academy.",
        "when_ar": "تشتغل تلقائياً مع كل تعديل أو بناء لواجهات dashboard وpon-hub وpon-academy.",
    },
    "product-marketing": {
        "wing": "الجناح 3 — التسويق بالدليل",
        "title_ar": "التموضع وفهم السوق والعميل",
        "summary_ar": "تحدد موقع البراند في السوق ومميزاته التنافسية ولغة عملائه الحقيقية من الواقع.",
        "when_ar": "تشتغل عند تحليل تموضع المنافسين أو تجهيز ملف العميل لتسليمه إلى Agent 2.",
    },
    "copywriting": {
        "wing": "الجناح 3 — التسويق بالدليل",
        "title_ar": "كتابة وتحليل نصوص البيع",
        "summary_ar": "تقيّم العناوين والوعود التسويقية ووضوح الرسالة في البايو والصفحات بأسلوب بشري طبيعي.",
        "when_ar": "تشتغل عند تحليل Bio المنافسين أو صياغة رسائل العرض البيعي للعملاء.",
    },
    "ad-creative": {
        "wing": "الجناح 3 — التسويق بالدليل",
        "title_ar": "تفكيك الإعلانات والـ Hooks",
        "summary_ar": "تستخرج زوايا الإقناع والـ Hooks والعروض من إعلانات ميتا والريلز لمعرفة سبب جذبها للعملاء.",
        "when_ar": "تشتغل عند تحليل مكتبة إعلانات ميتا وبنك الـ Hooks والريلز عالية المشاهدة.",
    },
    "content-strategy": {
        "wing": "الجناح 3 — التسويق بالدليل",
        "title_ar": "استراتيجية المحتوى العضوي",
        "summary_ar": "تربط موضوعات المحتوى وتوزيع الريلز والبوستات باحتياجات العملاء الفعلية بدون حشو.",
        "when_ar": "تشتغل خصوصاً مع البراندات التي تعتمد على المحتوى العضوي بدون إعلانات ممولة.",
    },
    "competitor-profiling": {
        "wing": "الجناح 3 — التسويق بالدليل",
        "title_ar": "بناء ملف المنافس بالدليل",
        "summary_ar": "تجمع التسعير والمميزات والشكاوى والتموضع في ملف منافس مؤرخ يفصل الحقائق عن الاستنتاج.",
        "when_ar": "تشتغل عند سحب منافس جديد وبناء بطاقة Brand DNA في لوحة Agent 1.",
    },
    "reverse-engineer-marketing": {
        "wing": "الجناح 3 — التسويق بالدليل",
        "title_ar": "الهندسة العكسية لنمو المنافس",
        "summary_ar": "تتتبع كيف حقق المنافس نتائجه ونقاط ضعفه التي يمكن للعميل استغلالها والتفوق عليها.",
        "when_ar": "تشتغل عند مقارنة منافسي الإسماعيلية بأسواق القاهرة والإسكندرية لاقتناص الفرص.",
    },
    "video": {
        "wing": "الجناح 3 — التسويق بالدليل",
        "title_ar": "تحليل الريلز والفيديو القصير",
        "summary_ar": "تفحص افتتاحية الفيديو البصرية والصوتية ونسبة وصوله للمتابعين لاستخلاص سبب نجاحه.",
        "when_ar": "تشتغل أثناء تحليل الريلز عالية المشاهدة في خط السحب أو عند فحص فيديوهات المنافسين.",
    },
    "power-of-now-marketing-rules": {
        "wing": "الجناح 3 — التسويق بالدليل",
        "title_ar": "قانون الدليل 100% ومنع التخمين",
        "summary_ar": "تمنع اختراع أي سعر أو شكوى أو استنتاج تسويقي غير موجود في البيانات المسحوبة أو صور المالك.",
        "when_ar": "تشتغل دائماً كصمام أمان فوق كل تحليل تسويقي أو عرض في الداشبورد.",
    },
}

_SCRIPT_BUSINESS_META: dict[str, dict[str, str]] = {
    "deep_scraper_v5.py": {
        "title_ar": "محرك السحب متعدد المنصات",
        "purpose_ar": "يسحب صفحات فيسبوك وإنستجرام وتيك توك وإعلانات ميتا ويستخرج الألوان والتعليقات ويحفظها بأمان بدون مسح القديم.",
        "status": "نشط",
    },
    "active_investigator.py": {
        "title_ar": "محرك التقصي النشط (v1.5)",
        "purpose_ar": "يفتح الألبومات ويبحث في الصفحة عن المنيو والعروض وأعلى الريلز تاريخياً، ويفحص ردود الصفحة، ويوسم الأسعار الأقدم من 12 شهراً كـ archived_price بحد أقصى 12 صورة.",
        "status": "نشط",
    },
    "scrapers.py": {
        "title_ar": "واجهة التشغيل الموحدة للسحب والخرائط",
        "purpose_ar": "يجمع كل أوامر السحب وجوجل مابس وأداة تحليل الصوت والألوان في نقطة تشغيل واحدة.",
        "status": "نشط",
    },
    "ingest_screenshots.py": {
        "title_ar": "محرك تحليل سكرين شوتس المالك (ADD SCREENSHOTS)",
        "purpose_ar": "يقرأ حتى 24 سكرين شوت على دفعات عبر gemini_client مع عزل تلقائي لأي صور تخص براند مختلف، ويدمج المنيو والعروض والتعليقات ولقطة auto_plus_screenshots بدون حذف البيانات السابقة.",
        "status": "نشط",
    },
    "video_analyzer.py": {
        "title_ar": "محلل محتوى الريلز والفيديو",
        "purpose_ar": "يفحص إطارات الفيديو وصوته ويحسب نسبة المشاهدات للمتابعين ويشرح سبب نجاح الريل بالدليل.",
        "status": "نشط",
    },
    "ops_validator.py": {
        "title_ar": "مدقق جودة التشغيل والتكلفة",
        "purpose_ar": "يصدر بطاقة فحص بعد كل سحب توضح المدة، استهلاك التوكنز والتكلفة، نسبة اكتمال البيانات، والمهارات التي اشتغلت.",
        "status": "نشط",
    },
    "run_batch.py": {
        "title_ar": "مشغّل السحب المتسلسل للدفعات",
        "purpose_ar": "يسحب قائمة براندات متتالية بفترات راحة طبيعية مع عزل أي خطأ في براند واحد عن البقية.",
        "status": "نشط",
    },
    "offer_tracker.py": {
        "title_ar": "سجل وتتبع العروض والأسعار",
        "purpose_ar": "يستخرج تفاصيل كل عرض وسعره من البوستات والريلز ويربطه بمعرّف مستقل وتاريخ النشر والتفاعل الفعلي.",
        "status": "نشط",
    },
    "backup_supabase.py": {
        "title_ar": "نظام النسخ الاحتياطي المحلي",
        "purpose_ar": "يحفظ نسخة كاملة من جميع جداول قاعدة البيانات الـ 8 على جهازك بضغطة واحدة (يفضّل SUPABASE_SERVICE_ROLE_KEY).",
        "status": "نشط",
    },
    "process_watchdog.py": {
        "title_ar": "حارس منع التجميد لـ Windows",
        "purpose_ar": "يراقب عمليات السحب وتحليل الفيديو ويفصل شجرة العملية كاملةً عبر taskkill /T /F لو تجمّدت فوق الحد المسموح بدون ترك عمليات يتيمة.",
        "status": "نشط",
    },
    "watchlist_reminders.py": {
        "title_ar": "منبّه إشارات المنافسين والتقويم",
        "purpose_ar": "يحوّل إشارات السوق الحقيقية إلى تذكيرات مجدولة على تقويم Google أو ملفات تقويم.",
        "status": "نشط",
    },
    "serve_dashboard.py": {
        "title_ar": "مشغّل لوحة Agent 1 المحلية",
        "purpose_ar": "يفتح لوحة تحليل المنافسين والعملاء محلياً على جهازك بأمان بدون نشر عام.",
        "status": "نشط",
    },
    "sync_pon_hub.py": {
        "title_ar": "محرك التحديث التلقائي للوحة المؤسس",
        "purpose_ar": "يقرأ التقدم والقرارات والمهارات والأوامر وتقارير التشغيل ويحدث لوحة pon-hub أوتوماتيكياً.",
        "status": "نشط",
    },
    "serve_pon_hub.py": {
        "title_ar": "مشغّل لوحة المؤسس pon-hub",
        "purpose_ar": "يحدّث البيانات تلقائياً ويخدم مجلد pon-hub فقط بشكل مستقل على المنفذ 8090.",
        "status": "نشط",
    },
    "sync_pon_academy.py": {
        "title_ar": "محرك التحديث المستقل للأكاديمية",
        "purpose_ar": "يبني ملف البيانات المستقل pon-academy/academy-data.js دون أي اعتماد على pon-hub/hub-data.js.",
        "status": "نشط",
    },
    "serve_pon_academy.py": {
        "title_ar": "مشغّل أكاديمية المنظومة المستقل",
        "purpose_ar": "يحدّث بيانات الأكاديمية ويخدم مجلد pon-academy فقط بشكل مستقل على المنفذ 8091.",
        "status": "نشط",
    },
    "agent_evaluator.py": {
        "title_ar": "محرك التقييم المزدوج للوكلاء",
        "purpose_ar": "يقيّم كل أيجنت بمسارين مستقلين (التشغيل Track A والقدرات الـ 6 Track B) مع بوابات الأمان وقاعدة الرفع التدريجي.",
        "status": "نشط",
    },
}


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def _clean_md_cell(cell: str) -> str:
    s = cell.strip()
    if s.startswith("`") and s.endswith("`") and s.count("`") == 2:
        s = s[1:-1]
    return re.sub(r"\s+", " ", s.replace("\\|", "|")).strip()


def parse_markdown_table(section_text: str) -> list[dict[str, str]]:
    """Parse the first Markdown pipe-table inside a section into a list of dicts."""
    lines = [ln.strip() for ln in section_text.splitlines()]
    table_lines: list[str] = []
    in_table = False
    for ln in lines:
        if ln.startswith("|") and ln.endswith("|"):
            table_lines.append(ln)
            in_table = True
        elif in_table:
            break
    if len(table_lines) < 3:
        return []

    headers = [_clean_md_cell(c) for c in table_lines[0].strip("|").split("|")]
    rows: list[dict[str, str]] = []
    for raw_row in table_lines[2:]:
        # Split on unescaped pipes
        raw_cells = re.split(r"(?<!\\)\|", raw_row.strip("|"))
        cells = [_clean_md_cell(c) for c in raw_cells]
        if len(cells) < len(headers):
            cells.extend([""] * (len(headers) - len(cells)))
        rows.append(dict(zip(headers, cells[: len(headers)])))
    return rows


def extract_markdown_section(md_text: str, heading: str) -> str:
    """Return text under a level-2 Markdown heading until the next level-2 heading."""
    pattern = re.compile(rf"^##\s+{re.escape(heading)}.*$", re.MULTILINE)
    m = pattern.search(md_text)
    if not m:
        return ""
    rest = md_text[m.end() :]
    next_h2 = re.search(r"^##\s+", rest, re.MULTILINE)
    return rest[: next_h2.start()] if next_h2 else rest


def parse_frontmatter(md_text: str) -> dict[str, str]:
    m = re.match(r"^---\s*\n(.*?)\n---", md_text, re.S)
    if not m:
        return {}
    out: dict[str, str] = {}
    for ln in m.group(1).splitlines():
        if ":" in ln:
            k, v = ln.split(":", 1)
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out


_AGENT2_SKILL_ARABIC_META: dict[str, dict[str, str]] = {
    "customer-research": {
        "title_ar": "بحث صوت الجمهور والعملاء",
        "summary_ar": "يستخرج دوافع الشراء والشكاوى والاقتباسات الحرفية مع ضبط قلة التعليقات.",
        "when_ar": "في بداية تحليل أي براند أو حملة.",
    },
    "consumer-segmentation": {
        "title_ar": "تقسيم شرائح العملاء",
        "summary_ar": "يقسّم السوق لشرائح حقيقية تغيّر القرار (فردي، شلة، عائلة، حساس للسعر).",
        "when_ar": "بعد بحث صوت الجمهور مباشرة.",
    },
    "competitive-intelligence": {
        "title_ar": "تحليل المنافسين وحرب السوق",
        "summary_ar": "يرصد من يتفوق في كل جبهة محلية ويكشف نقطة ضعف القائد (دون تقليده).",
        "when_ar": "عند مقارنة المنافسين في نفس القطاع.",
    },
    "positioning": {
        "title_ar": "التموضع وتحليل التمايز (ERRC)",
        "summary_ar": "يحدد المساحة الفاضية ويختبر التميز (Swap Test) للخروج من حرب الأسعار.",
        "when_ar": "بعد تحليل المنافسين لبناء زاوية البراند.",
    },
    "marketing-strategy": {
        "title_ar": "الاستراتيجية التسويقية الأساسية",
        "summary_ar": "يحدد الأولويات التجارية وشريحة السعر وقنوات البيع وصوت البراند.",
        "when_ar": "بعد اعتماد التموضع.",
    },
    "opportunity-analysis": {
        "title_ar": "ترتيب الفرص التجارية",
        "summary_ar": "يحوّل فجوات السحب والإعلانات والشكاوى إلى فرص مرتبة بالأثر والسهولة.",
        "when_ar": "لتحديد زاوية الدخول الأولى (Entry-Wedge Z).",
    },
    "fnb-menu-engineering": {
        "title_ar": "هندسة منيو المطاعم والكافيهات",
        "summary_ar": "يبني الكومبو والإضافات وتوازن الأصناف بدون حرق هامش أو اختراع تكلفة.",
        "when_ar": "يعمل مع المطاعم والكافيهات فقط.",
    },
    "retail-and-store-growth": {
        "title_ar": "نمو متاجر الملابس والريتيل",
        "summary_ar": "يركز على زيارة الفرع والمقاسات والأطقم والاستبدال وحماية الهامش.",
        "when_ar": "يعمل مع الملابس والريتيل فقط.",
    },
    "marketing-plan": {
        "title_ar": "خطة الحملة الأم (90 يوماً)",
        "summary_ar": "يبني عقد الحملة الرئيسية والحملات الفرعية ومؤشرات القياس والمسؤوليات.",
        "when_ar": "عند إعداد خطة كاملة بعد الاستراتيجية.",
    },
    "content-calendar": {
        "title_ar": "تقويم المحتوى والسلاسل",
        "summary_ar": "يرتب المحتوى الأسبوعي والشهري (ريلز، كاروسيل، ستوري) بربط واضح للهدف.",
        "when_ar": "في مرحلة تخطيط النشر أو خطة رمضان.",
    },
    "production-brief": {
        "title_ar": "بريف الإنتاج والتنفيذ",
        "summary_ar": "يمنع تشتت الرسالة بين الفريق ويوحّد المطلوب من التصوير والتصميم.",
        "when_ar": "قبل بدء تنفيذ أي حملة أو محتوى.",
    },
    "ad-creative": {
        "title_ar": "الهوكات والزوايا الإعلانية",
        "summary_ar": "يبني هوكات ثلاثية (بصري، منطوق، نص) ومخطط شرائح الكاروسيل.",
        "when_ar": "عند إعداد الإعلانات أو البوستات الجذابة.",
    },
    "copywriting": {
        "title_ar": "الكوبي وسكريبتات الإغلاق",
        "summary_ar": "يكتب كابشن مصري طبيعي مع رد التعليق ومسار إغلاق الواتساب.",
        "when_ar": "مع كل بطاقة محتوى أو إعلان.",
    },
    "video": {
        "title_ar": "إخراج ريلز الموبايل (Beat Sheet)",
        "summary_ar": "يكتب خطة تصوير موبايل سريعة منفصلة للمطاعم عن الكافيهات والملابس.",
        "when_ar": "عند تجهيز بطاقة محتوى فيديو/ريل.",
    },
    "sales-enablement": {
        "title_ar": "حقيبة بيع العميل للوكالة",
        "summary_ar": "يجهّز رسالة التواصل الأولى والرد على الاعتراضات وعرض الـ 6 شرائح.",
        "when_ar": "لعملاء الوكالة فقط (يُتخطى في Own-Media).",
    },
    "performance-analysis": {
        "title_ar": "تحليل الأداء بدون تخمين",
        "summary_ar": "يقرأ النتائج ضمن نوافذ زمنية واضحة ويمنع ادعاء أرقام مبيعات غير متوفرة.",
        "when_ar": "بعد بدء النشر وتوفر أرقام فعلية.",
    },
    "compound-learning": {
        "title_ar": "التعلّم التراكمي وحلقة الذاكرة",
        "summary_ar": "يسجّل ما نجح وفشل لكل براند بشكل معزول لتحسين الجولات القادمة.",
        "when_ar": "في نهاية كل دورة أو حملة.",
    },
    "market-research": {
        "title_ar": "السياق والموسمية المصرية",
        "summary_ar": "يقرأ مواسم مصر (مثل رمضان والأعياد) وسلوك الشراء المحلي بدون أرقام وهمية.",
        "when_ar": "عند تخطيط حملة موسمية أو إطلاق.",
    },
    "brand-management": {
        "title_ar": "اتساق وهوية البراند",
        "summary_ar": "يحافظ على توحيد شكل وصوت البراند عبر كل القنوات والفروع.",
        "when_ar": "عند مراجعة هوية قائمة أو تعدد فروع.",
    },
    "market-sizing": {
        "title_ar": "تقدير فرص التوسع (عند الطلب)",
        "summary_ar": "يُستخدم فقط عند دراسة فتح فرع جديد أو دخول مدينة جديدة تماماً.",
        "when_ar": "مهارة اختيارية عند التوسع فقط.",
    },
}

_TEAM_B_CANDIDATES: list[dict[str, Any]] = [
    {
        "id": "instant-data-scraper",
        "name": "instant-data-scraper",
        "kind": "قناة إدخال (قيد التقييم)",
        "wing": "الجناح 1 — التخطيط والجودة",
        "agent_owner": "agent_1",
        "team_tag": "team_b_challenger",
        "title_ar": "Instant Data Scraper (إضافة متصفح)",
        "summary_ar": "قناة إدخال يدوية مساعدة لـ Agent 1 تصب في نفس قاعدة البيانات مع فلتر الحداثة وarchived_price.",
        "when_ar": "قيد التجربة والتقييم (Team B) قبل أي اعتماد.",
        "description_en": "",
        "path": "D24 / T29-v2",
    },
    {
        "id": "apify-gated-concepts",
        "name": "apify-gated-concepts",
        "kind": "مرشح بوابة Apify",
        "wing": "الجناح 3 — التسويق بالدليل",
        "agent_owner": "agent_1",
        "team_tag": "team_b_challenger",
        "title_ar": "مفاهيم Apify (خاضعة للبوابة)",
        "summary_ar": "أي فكرة أو مفهوم من Apify لا يدخل للعمل إلا إذا حل فجوة مسجّلة فعلاً في السوق المصري.",
        "when_ar": "تُفرز أولاً في صندوق أبحاث PON.",
        "description_en": "",
        "path": "D24 / Apify Gate",
    },
    {
        "id": "own-media-buzz-pack",
        "name": "own-media-buzz-pack",
        "kind": "قالب محتوى (قيد التجربة)",
        "wing": "الجناح 3 — التسويق بالدليل",
        "agent_owner": "agent_2",
        "team_tag": "team_b_challenger",
        "title_ar": "حزمة صفحة رمضان الإسماعيلية (Own-Media)",
        "summary_ar": "سلاسل القلبان وHidden Gems والألعاب وخارطة الـ 30 يوم بصور AI موثقة.",
        "when_ar": "قيد التجهيز لإطلاق صفحتنا الخاصة.",
        "description_en": "",
        "path": "power-of-now-agent2/SKILL.md",
    },
]


def _map_stage_ar(stage: str) -> str:
    s = (stage or "").strip().lower()
    if any(k in s for k in ("stage 0", "stage 1")):
        return "التأسيس وقاعدة البيانات"
    if any(k in s for k in ("stage 2", "stage 3", "wave 2", "v1.5")):
        return "محرك السحب والبيانات"
    if any(k in s for k in ("stage 4", "stage 5", "wave 1", "wave 3", "wave 4", "v1.2")):
        return "الواجهات والحوكمة"
    if any(k in s for k in ("ops", "v1-close", "maintenance", "pre-client")):
        return "التشغيل والجودة"
    if any(k in s for k in ("v2", "agent 2", "v7.5")):
        return "تطوير Agent 2 والداشبورد"
    if "المرحلة 1" in stage:
        return "تشغيل الجولة 1 (الأساس)"
    if "المرحلة 2" in stage:
        return "فحص الجودة والتدقيق"
    if "المرحلة 3" in stage:
        return "تحليل الفجوات والاستخراج"
    if "المرحلة 4" in stage:
        return "التطوير والجولة 2"
    return "عام"


def scan_skills() -> list[dict[str, Any]]:
    """Scan root (.agent/skills) + Agent 2 (power-of-now-agent2/.agent/skills) + Team B candidates."""
    items: list[dict[str, Any]] = []

    skills_dir = _ROOT_DIR / ".agent" / "skills"
    if skills_dir.exists():
        for entry in sorted(skills_dir.iterdir(), key=lambda p: p.name.lower()):
            if entry.is_dir():
                skill_md = entry / "SKILL.md"
                if not skill_md.exists():
                    continue
                raw = _read_text(skill_md)
                fm = parse_frontmatter(raw)
                key = entry.name
                kind = "مهارة"
                rel_path = f".agent/skills/{entry.name}/SKILL.md"
            elif entry.is_file() and entry.suffix.lower() == ".md":
                raw = _read_text(entry)
                fm = parse_frontmatter(raw)
                key = entry.stem
                kind = "قواعد مشروع"
                rel_path = f".agent/skills/{entry.name}"
            else:
                continue

            meta = _SKILL_ARABIC_META.get(key)
            if meta:
                wing = meta["wing"]
                title_ar = meta["title_ar"]
                summary_ar = meta["summary_ar"]
                when_ar = meta["when_ar"]
            else:
                wing = "الجناح 1 — التخطيط والجودة"
                title_ar = fm.get("name") or key
                summary_ar = f"مهارة مساعدة ({title_ar}) تدعم تنفيذ مهام متخصصة داخل النظام."
                when_ar = "تشتغل تلقائياً عندما يطابق الطلب نطاق تخصصها."

            owner = "agent_1" if "الجناح 3" in wing else "shared"
            items.append({
                "id": key,
                "name": fm.get("name") or key,
                "kind": kind,
                "wing": wing,
                "agent_owner": owner,
                "team_tag": "team_a_baseline",
                "title_ar": title_ar,
                "summary_ar": summary_ar,
                "when_ar": when_ar,
                "description_en": (fm.get("description") or "")[:200],
                "path": rel_path,
            })

    a2_skills_dir = _ROOT_DIR / "power-of-now-agent2" / ".agent" / "skills"
    if a2_skills_dir.exists():
        for entry in sorted(a2_skills_dir.iterdir(), key=lambda p: p.name.lower()):
            if not entry.is_dir():
                continue
            skill_md = entry / "SKILL.md"
            if not skill_md.exists():
                continue
            raw = _read_text(skill_md)
            fm = parse_frontmatter(raw)
            key = entry.name
            meta = _AGENT2_SKILL_ARABIC_META.get(key, {})
            items.append({
                "id": f"a2-{key}",
                "name": fm.get("name") or key,
                "kind": "مهارة استراتيجية",
                "wing": "الجناح 3 — التسويق بالدليل",
                "agent_owner": "agent_2",
                "team_tag": "team_a_baseline",
                "title_ar": meta.get("title_ar") or key,
                "summary_ar": meta.get("summary_ar") or "مهارة متخصصة ضمن فريق Agent 2 الاستراتيجي.",
                "when_ar": meta.get("when_ar") or "تشتغل حسب نوع القطاع والطلب.",
                "description_en": (fm.get("description") or "")[:200],
                "path": f"power-of-now-agent2/.agent/skills/{key}/SKILL.md",
            })

    items.extend(_TEAM_B_CANDIDATES)

    wing_order = {
        "الجناح 1 — التخطيط والجودة": 1,
        "الجناح 2 — التصميم والواجهات": 2,
        "الجناح 3 — التسويق بالدليل": 3,
    }
    team_order = {"team_a_baseline": 0, "team_b_challenger": 1}
    owner_order = {"shared": 0, "agent_1": 1, "agent_2": 2}
    items.sort(key=lambda x: (team_order.get(x["team_tag"], 9), owner_order.get(x["agent_owner"], 9), wing_order.get(x["wing"], 9), x["name"].lower()))
    return items


def scan_scripts() -> list[dict[str, Any]]:
    """Scan scripts/*.py and pair with Founder-friendly Arabic capability explanations."""
    scripts_dir = _ROOT_DIR / "scripts"
    out: list[dict[str, Any]] = []
    if not scripts_dir.exists():
        return out
    for py_file in sorted(scripts_dir.glob("*.py"), key=lambda p: p.name.lower()):
        meta = _SCRIPT_BUSINESS_META.get(py_file.name, {})
        raw = _read_text(py_file)
        doc_m = re.match(r'^\s*"""(.*?)"""', raw, re.S)
        doc_line = doc_m.group(1).strip().splitlines()[0] if doc_m else ""
        out.append({
            "filename": py_file.name,
            "path": f"scripts/{py_file.name}",
            "title_ar": meta.get("title_ar") or py_file.stem.replace("_", " "),
            "purpose_ar": meta.get("purpose_ar") or doc_line or "وحدة تشغيل مساعدة في النظام.",
            "status": meta.get("status") or "نشط",
            "lines": len(raw.splitlines()),
        })
    return out


def parse_agents_md() -> dict[str, Any]:
    raw = _read_text(_ROOT_DIR / "AGENTS.md")
    wings_raw = parse_markdown_table(extract_markdown_section(raw, "3-Wing Orchestration Team"))
    cmds_raw = parse_markdown_table(extract_markdown_section(raw, "Human Commands"))
    routing_raw = parse_markdown_table(extract_markdown_section(raw, "Conditional Routing"))
    doc_sync_raw = parse_markdown_table(extract_markdown_section(raw, "Doc-Sync Map"))

    commands = [
        {
            "command": r.get("Command", ""),
            "alias": r.get("Alias", "—"),
            "action_ar": r.get("Plain-Arabic Action", ""),
            "example": r.get("Example", ""),
        }
        for r in cmds_raw
        if r.get("Command")
    ]
    return {
        "wings": wings_raw,
        "commands": commands,
        "routing": routing_raw,
        "doc_sync_map": doc_sync_raw,
    }


def parse_progress_md() -> dict[str, Any]:
    raw = _read_text(_ROOT_DIR / "docs" / "AGENT_1_PROGRESS.md")
    rows = parse_markdown_table(extract_markdown_section(raw, "جدول المهام الكامل"))
    tasks: list[dict[str, Any]] = []
    for r in rows:
        status_raw = r.get("الحالة", "")
        is_done = "DONE" in status_raw or "✅" in status_raw
        is_deferred = ("DEFERRED" in status_raw.upper() or "📦" in status_raw) and not is_done
        stage_raw = r.get("Stage", "")
        tasks.append({
            "id": r.get("ID", ""),
            "stage": stage_raw,
            "stage_ar": _map_stage_ar(stage_raw),
            "agent_owner": "agent_2" if "agent 2" in stage_raw.lower() or r.get("ID") in ("T44", "T45") else "agent_1",
            "title": r.get("المهمة", ""),
            "tag": r.get("التصنيف", ""),
            "priority": r.get("الأولوية", ""),
            "wing": r.get("الجناح", ""),
            "status_raw": status_raw,
            "done": is_done,
            "deferred": is_deferred,
            "commit": r.get("Commit", "—"),
        })
    active_tasks = [t for t in tasks if not t["deferred"]]
    deferred_tasks = [t for t in tasks if t["deferred"]]
    done_cnt = sum(1 for t in active_tasks if t["done"])
    total_cnt = len(active_tasks)
    pct = round((done_cnt / total_cnt) * 100) if total_cnt else 0
    next_pending = next((t for t in active_tasks if not t["done"]), None)
    return {
        "completed": done_cnt,
        "total": total_cnt,
        "deferred_count": len(deferred_tasks),
        "pct": pct,
        "active_stage": _map_stage_ar(next_pending["stage"]) if next_pending else "مكتمل ومستقر (v1.5.1)",
        "next_task": (
            f"{next_pending['id']} — {next_pending['title']}"
            if next_pending
            else "اكتملت جميع المهام النشطة"
        ),
        "next_task_short": (
            f"مراجعة واعتماد {next_pending['id']} ثم الرفع"
            if next_pending
            else "جاهز للمرحلة التالية"
        ),
        "tasks": tasks,
    }


def parse_agent2_progress_md() -> dict[str, Any]:
    raw = _read_text(_ROOT_DIR / "docs" / "AGENT_2_PROGRESS.md")
    rows = parse_markdown_table(extract_markdown_section(raw, "خطة التنفيذ"))
    tasks: list[dict[str, Any]] = []
    for r in rows:
        tid = r.get("ID", "").strip()
        if not tid.startswith("A2-"):
            continue
        status_raw = r.get("الحالة", "")
        is_done = "DONE" in status_raw or "✅" in status_raw
        stage_raw = r.get("المرحلة", "")
        tasks.append({
            "id": tid,
            "stage": stage_raw,
            "stage_ar": _map_stage_ar(stage_raw),
            "agent_owner": "agent_2",
            "title": r.get("المهمة", ""),
            "tag": "Agent 2 Upgrade",
            "priority": "P0" if r.get("بوابة", "") not in ("", "—") else "P1",
            "wing": "Wing 3",
            "status_raw": status_raw,
            "done": is_done,
            "deferred": False,
            "commit": "—",
        })
    done_cnt = sum(1 for t in tasks if t["done"])
    total_cnt = len(tasks)
    pct = round((done_cnt / total_cnt) * 100) if total_cnt else 0
    return {
        "completed": done_cnt,
        "total": total_cnt,
        "pct": pct,
        "active_stage": "v2.2.0 — Own-Media وتحليل التمايز",
        "next_task_short": "تطبيق فاحص الكليشيهات لرفع نظافة الأسلوب إلى 7/7",
        "tasks": tasks,
    }


def parse_decisions_and_solutions() -> dict[str, Any]:
    raw = _read_text(_ROOT_DIR / "docs" / "DECISIONS_AND_SOLUTIONS.md")
    dec_rows = parse_markdown_table(extract_markdown_section(raw, "القرارات المعمارية وقرارات المنتج"))
    gap_rows = parse_markdown_table(extract_markdown_section(raw, "الفجوات والأعطال المكتشفة وحلولها"))

    decisions = [
        {
            "id": r.get("ID", ""),
            "date": r.get("التاريخ", ""),
            "decision": r.get("القرار", ""),
            "reason": r.get("السبب (بلغة البيزنس)", ""),
            "impact": r.get("الأثر", ""),
        }
        for r in dec_rows
    ]
    gaps = [
        {
            "id": r.get("ID", ""),
            "problem": r.get("المشكلة / الفجوة", ""),
            "root_cause": r.get("السبب الجذري", ""),
            "solution": r.get("الحل المعتمد", ""),
            "task_id": r.get("المهمة", ""),
            "status": r.get("الحالة", ""),
            "fixed": "Fixed" in r.get("الحالة", "") or "✅" in r.get("الحالة", ""),
        }
        for r in gap_rows
    ]
    return {"decisions": decisions, "gaps_solutions": gaps}


def parse_backlog() -> list[dict[str, str]]:
    raw = _read_text(_ROOT_DIR / "docs" / "BACKLOG_IDEAS.md")
    rows = parse_markdown_table(raw)
    out: list[dict[str, str]] = []
    for r in rows:
        area = r.get("القسم / الوكيل", "")
        al = area.lower()
        if "agent 2" in al and "agent 1" not in al:
            owner = "agent_2"
        elif "agent 1" in al and "agent 2" not in al:
            owner = "agent_1"
        else:
            owner = "shared"
        out.append({
            "id": r.get("ID", ""),
            "idea": r.get("الفكرة", ""),
            "area": area,
            "agent_owner": owner,
            "value": r.get("القيمة للبيزنس", ""),
            "priority": r.get("الأولوية المستقبلية", ""),
        })
    return out


def parse_changelog() -> list[dict[str, Any]]:
    raw = _read_text(_ROOT_DIR / "CHANGELOG.md")
    sections: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for ln in raw.splitlines():
        s = ln.strip()
        if s.startswith("## "):
            if current:
                sections.append(current)
            current = {"heading": s[3:].strip(), "items": []}
        elif s.startswith("- ") and current is not None:
            current["items"].append(s[2:].strip())
    if current:
        sections.append(current)
    return sections


def read_git_log(limit: int = 25, repo_dir: Path | None = None) -> list[dict[str, str]]:
    target_dir = repo_dir or _ROOT_DIR
    if not target_dir.exists():
        return []
    try:
        proc = subprocess.run(
            ["git", "log", f"-n{limit}", "--pretty=format:%h|%ad|%s", "--date=short"],
            cwd=str(target_dir),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        if proc.returncode != 0:
            return []
        commits: list[dict[str, str]] = []
        for ln in proc.stdout.splitlines():
            parts = ln.split("|", 2)
            if len(parts) == 3:
                commits.append({"sha": parts[0], "date": parts[1], "message": parts[2]})
        return commits
    except Exception:
        return []


def read_agent2_status() -> tuple[list[dict[str, str]], dict[str, Any]]:
    a2_dir = _ROOT_DIR / "power-of-now-agent2"
    a2_commits = read_git_log(limit=10, repo_dir=a2_dir)
    skills_dir = a2_dir / ".agent" / "skills"
    skills_count = len(list(skills_dir.glob("*/SKILL.md"))) if skills_dir.exists() else 0
    latest_sha = a2_commits[0]["sha"] if a2_commits else "unavailable"
    latest_date = a2_commits[0]["date"] if a2_commits else "unavailable"
    a2_skill_md = a2_dir / "SKILL.md"
    a2_fm = parse_frontmatter(_read_text(a2_skill_md)) if a2_skill_md.exists() else {}
    a2_ver = a2_fm.get("version") or "2.2.0"
    if not str(a2_ver).startswith("v"):
        a2_ver = f"v{a2_ver}"
    status_obj = {
        "active": bool(a2_dir.exists()),
        "version": a2_ver,
        "latest_commit": latest_sha,
        "latest_date": latest_date,
        "skills_count": skills_count,
    }
    return a2_commits, status_obj


def collect_technical_inventory() -> dict[str, Any]:
    """Collect package names, .env KEY NAMES ONLY (never values), and repo files for collapsed view."""
    req_lines = [
        ln.strip()
        for ln in _read_text(_ROOT_DIR / "requirements.txt").splitlines()
        if ln.strip() and not ln.strip().startswith("#")
    ]
    env_keys: list[str] = []
    env_path = _ROOT_DIR / ".env"
    if env_path.exists():
        for raw_ln in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            m = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", raw_ln)
            if m:
                env_keys.append(m.group(1))

    exclude_roots = {".git", ".venv", ".chrome_profile", "backups", "tests", "__pycache__", ".ruff_cache", ".playwright"}
    repo_files: list[str] = []
    for p in sorted(_ROOT_DIR.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(_ROOT_DIR)
        if any(part in exclude_roots for part in rel.parts):
            continue
        repo_files.append(rel.as_posix())

    return {
        "python_packages": req_lines,
        "env_key_names": env_keys,
        "repo_files_count": len(repo_files),
        "repo_files": repo_files[:200],
    }


def load_ops_telemetry() -> dict[str, Any]:
    tele_path = _ROOT_DIR / "data" / "ops_telemetry.json"
    runs: list[dict[str, Any]] = []
    if tele_path.exists():
        try:
            loaded = json.loads(_read_text(tele_path))
            if isinstance(loaded, list):
                runs = loaded
        except Exception:
            runs = []

    total_runs = len(runs)
    pass_cnt = sum(1 for r in runs if r.get("verdict") == "PASS")
    partial_cnt = sum(1 for r in runs if r.get("verdict") == "PARTIAL")
    fail_cnt = sum(1 for r in runs if r.get("verdict") == "FAIL")
    total_tokens = sum(int((r.get("api_tokens") or {}).get("total_tokens") or 0) for r in runs)
    total_cost = round(sum(float((r.get("api_tokens") or {}).get("est_cost_usd") or 0.0) for r in runs), 5)
    avg_comp = round(sum(float(r.get("completeness_pct") or 0) for r in runs) / total_runs) if total_runs else 0

    return {
        "summary": {
            "total_runs": total_runs,
            "pass_count": pass_cnt,
            "partial_count": partial_cnt,
            "fail_count": fail_cnt,
            "total_tokens": total_tokens,
            "total_cost_usd": total_cost,
            "avg_completeness_pct": avg_comp,
        },
        "runs": list(reversed(runs[-30:])),
    }


def load_batch_missions() -> dict[str, Any]:
    missions_path = _ROOT_DIR / "data" / "batch_missions.json"
    missions: list[dict[str, Any]] = []
    if missions_path.exists():
        try:
            loaded = json.loads(_read_text(missions_path))
            if isinstance(loaded, dict) and isinstance(loaded.get("missions"), list):
                missions = loaded["missions"]
            elif isinstance(loaded, list):
                missions = loaded
        except Exception:
            missions = []

    total_brands = sum(int((m.get("summary") or {}).get("total_brands") or len(m.get("brands") or [])) for m in missions)
    total_cost = round(sum(float((m.get("summary") or {}).get("total_cost_usd") or 0.0) for m in missions), 6)
    return {
        "schema_version": "1.0",
        "summary": {
            "total_missions": len(missions),
            "total_brands": total_brands,
            "total_cost_usd": total_cost,
        },
        "missions": list(reversed(missions)),
    }


def load_agent_eval_log() -> dict[str, Any]:
    eval_path = _ROOT_DIR / "data" / "agent_eval_log.json"
    doc: dict[str, Any] = {}
    if eval_path.exists():
        try:
            loaded = json.loads(_read_text(eval_path))
            if isinstance(loaded, dict):
                doc = loaded
        except Exception:
            doc = {}
    agents_map = doc.get("agents") if isinstance(doc.get("agents"), dict) else {}
    batches = doc.get("batch_evaluations") if isinstance(doc.get("batch_evaluations"), list) else []
    run_events = doc.get("run_events") if isinstance(doc.get("run_events"), list) else []
    return {
        "schema_version": doc.get("schema_version", "1.0"),
        "updated_at": doc.get("updated_at"),
        "agents": agents_map,
        "recent_batches": list(reversed(batches[-10:])),
        "summary": {
            "agents_count": len(agents_map),
            "batch_evaluations_count": len(batches),
            "run_events_count": len(run_events),
        },
    }


def load_design_library() -> dict[str, Any]:
    lib_path = _PON_HUB_DIR / "design-library.json"
    if lib_path.exists():
        try:
            loaded = json.loads(_read_text(lib_path))
            if isinstance(loaded, dict):
                return loaded
        except Exception:
            pass
    return {"schema_version": "1.0", "presets": [], "palettes": [], "font_bundles": []}


def collect_docs_bundle() -> list[dict[str, str]]:
    doc_paths = [
        (_ROOT_DIR / "AGENTS.md", "غرفة التحكم والأوامر (AGENTS.md)"),
        (_ROOT_DIR / "README.md", "واجهة المشروع (README.md)"),
        (_ROOT_DIR / "docs" / "AGENT_1_PROGRESS.md", "متابعة التقدم والمهام"),
        (_ROOT_DIR / "docs" / "AGENT_EVAL_MATRIX.md", "مصفوفة التقييم المزدوج للوكلاء"),
        (_ROOT_DIR / "docs" / "DECISIONS_AND_SOLUTIONS.md", "سجل القرارات والمشاكل وحلولها"),
        (_ROOT_DIR / "docs" / "BACKLOG_IDEAS.md", "الأفكار المستقبلية (Parking Lot)"),
        (_ROOT_DIR / "docs" / "03-outputs-and-usage" / "DASHBOARD_AND_COMMANDS.md", "دليل التشغيل والداشبورد والأوامر"),
        (_ROOT_DIR / "docs" / "02-architecture" / "SYSTEM_AND_DB_SCHEMA.md", "معمارية النظام وقاعدة البيانات"),
        (_ROOT_DIR / "docs" / "01-inventory" / "REPO_AND_ENV_INVENTORY.md", "جرد المستودع والبيئة والأمان"),
    ]
    bundle: list[dict[str, str]] = []
    for p, title_ar in doc_paths:
        if p.exists():
            bundle.append({
                "path": p.relative_to(_ROOT_DIR).as_posix(),
                "title_ar": title_ar,
                "content": _read_text(p),
            })
    return bundle


def build_hub_payload() -> dict[str, Any]:
    agents_cfg = parse_agents_md()
    skills = scan_skills()
    scripts_list = scan_scripts()
    progress = parse_progress_md()
    progress_agent2 = parse_agent2_progress_md()
    dec_sol = parse_decisions_and_solutions()
    backlog = parse_backlog()
    changelog = parse_changelog()
    git_commits = read_git_log(limit=25)
    agent2_commits, agent2_status = read_agent2_status()
    tech = collect_technical_inventory()
    ops = load_ops_telemetry()
    batch_missions = load_batch_missions()
    agent_eval = load_agent_eval_log()
    design_library = load_design_library()
    docs_bundle = collect_docs_bundle()

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project": {
            "name": "Power of Now OS",
            "subtitle": "منظومة ذكاء السوق المصري وتحليل المنافسين — لوحة قيادة المؤسس",
            "target_release": "v2.2 / v7.5",
            "supabase_ref": "rgxpoeslvulyhrpztfwv",
            "agents": [
                {
                    "id": "agent-1",
                    "name": "Agent 1 — جامع استخبارات السوق والمنافسين",
                    "status": "نشط ومكتمل البناء",
                    "status_tone": "mint",
                    "business_role": "يسحب بيانات المنافسين في الإسماعيلية وأسواق القاهرة والإسكندرية، ويستخرج الأسعار والـ Hooks وآراء العملاء ويبني ملف Brand DNA بالدليل 100%.",
                    "highlights": [
                        "التمييز الصارم بين السوق المحلي (الإسماعيلية فقط) وأسواق الإلهام (القاهرة والإسكندرية)",
                        "دمج آمن لا يمسح التعليقات أو الألوان أو صور المالك السابقة",
                        "تحليل محتوى الريلز والصور والإعلانات وربطها بلوحة العملاء",
                    ],
                },
                {
                    "id": "agent-2",
                    "name": "Agent 2 — استراتيجي المحتوى والإعلانات (مستودع مستقل)",
                    "status": f"نشط — {agent2_status['version']} (مربوط بـ Supabase والداشبورد)",
                    "status_tone": "mint",
                    "version": agent2_status["version"],
                    "latest_commit": agent2_status["latest_commit"],
                    "skills_count": agent2_status["skills_count"],
                    "business_role": "يستلم حزمة Evidence Package الموحدة من Agent 1 ليصنع Master Campaign Card و3-Phase Funnel Cards وحقيبة البيع (sales-enablement).",
                    "highlights": [
                        f"آخر commit لمستودع Agent 2: {agent2_status['latest_commit']} ({agent2_status['latest_date']})",
                        f"عدد المهارات النشطة: {agent2_status['skills_count']} مهارة (Conditional Routing + VoC < 5 + Fact vs. Inference)",
                        "مربوط مباشرةً بـ Supabase (agent2_runs / agent2_deliverables) والداشبورد بثيمي Power Mode وObsidian Teal",
                    ],
                },
            ],
            "blueprint_steps": [
                {"step": "1", "title": "اختيار السوق والمنافسين", "desc": "تحدد البراندات في الإسماعيلية (منافس مباشر) ومراجع القاهرة (إلهام). القيمة: تركيز 100% على سوقك الحقيقي."},
                {"step": "2", "title": "Agent 1 يكشف السوق", "desc": "يسحب الأسعار والإعلانات والريلز وشكاوى الزباين تلقائياً. القيمة: توفير أيام بحث يدوي بأرقام حقيقية."},
                {"step": "3", "title": "خريطة حرب المنافسين", "desc": "يقارن مين بيكسب في كل جبهة ويكشف نقطة ضعف القائد. القيمة: تعرف تضرب فين من غير تخمين."},
                {"step": "4", "title": "Agent 2 يصنع الخطة والمحتوى", "desc": "يبني زاوية التمايز (ERRC)، العرض، سكريبت الريل وإغلاق الواتساب. القيمة: جاهزية تنفيذ وبيع فورية."},
                {"step": "5", "title": "قرار سريع: عميل أو صفحتنا", "desc": "تستخدم النتيجة لإقناع عميل وكالة أو لنشر محتوى قلبان في صفحتنا (Own-Media). القيمة: عائد مباشر."},
            ],
        },
        "overview_readme": _read_text(_ROOT_DIR / "README.md"),
        "wings": agents_cfg["wings"],
        "commands": agents_cfg["commands"],
        "routing": agents_cfg["routing"],
        "doc_sync_map": agents_cfg["doc_sync_map"],
        "skills": skills,
        "scripts": scripts_list,
        "progress": progress,
        "progress_agent2": progress_agent2,
        "decisions": dec_sol["decisions"],
        "gaps_solutions": dec_sol["gaps_solutions"],
        "backlog": backlog,
        "changelog": changelog,
        "git_log": git_commits,
        "agent2_git_log": agent2_commits,
        "agent2_head": agent2_commits[0] if agent2_commits else None,
        "agent2_status": agent2_status,
        "ops_telemetry": ops,
        "batch_missions": batch_missions,
        "agent_eval": agent_eval,
        "design_library": design_library,
        "technical_inventory": tech,
        "docs_bundle": docs_bundle,
    }


def sync_pon_hub(out_js: Path | None = None) -> dict[str, Any]:
    target = out_js or _OUTPUT_JS
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = build_hub_payload()
    js_content = "// Auto-generated by scripts/sync_pon_hub.py — DO NOT EDIT MANUALLY\nwindow.PON_HUB_DATA = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n"
    target.write_text(js_content, encoding="utf-8")
    return {
        "status": "synced",
        "generated_at": payload["generated_at"],
        "skills_count": len(payload["skills"]),
        "commands_count": len(payload["commands"]),
        "scripts_count": len(payload["scripts"]),
        "tasks_done": payload["progress"]["completed"],
        "tasks_total": payload["progress"]["total"],
        "decisions_count": len(payload["decisions"]),
        "gaps_count": len(payload["gaps_solutions"]),
        "ops_runs": payload["ops_telemetry"]["summary"]["total_runs"],
        "missions_count": payload["batch_missions"]["summary"]["total_missions"],
        "eval_agents": payload["agent_eval"]["summary"]["agents_count"],
        "design_presets": len(payload["design_library"].get("presets") or []),
        "design_palettes": len(payload["design_library"].get("palettes") or []),
        "output_file": str(target),
    }


def main() -> int:
    _configure_utf8_stdio()
    summary = sync_pon_hub()
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
