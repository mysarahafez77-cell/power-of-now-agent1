"""Fully Self-Contained Data Sync Engine for pon-academy (pon-academy/academy-data.js).

Reads directly from repository docs/data with ZERO imports from sync_pon_hub.py
or any dependency on pon-hub/. Emits normalized keys tailored for academy.js.
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ROOT_DIR = Path(__file__).resolve().parent.parent
_OUTPUT_JS = _ROOT_DIR / "pon-academy" / "academy-data.js"

_SKILL_META: dict[str, tuple[str, str, str, str]] = {
    "using-superpowers": ("الجناح 1 — التخطيط والجودة", "بروتوكول تفعيل المهارات", "يتأكد من تفعيل المهارة المناسبة قبل أي مهمة.", "بداية أي محادثة أو طلب جديد."),
    "brainstorming": ("الجناح 1 — التخطيط والجودة", "العصف الذهني وتصميم الأفكار", "يوضح المتطلبات والبدائل قبل تعديل الكود.", "قبل أي ميزة أو شاشة جديدة."),
    "writing-plans": ("الجناح 1 — التخطيط والجودة", "كتابة خطط التنفيذ", "يقسّم الطلب لخطوات صغيرة واضحة ومرتبة.", "قبل تنفيذ أي مهمة متعددة الخطوات."),
    "executing-plans": ("الجناح 1 — التخطيط والجودة", "تنفيذ الخطط بانضباط", "ينفّذ الخطوات بالترتيب مع بوابات التحقق.", "أثناء تنفيذ خطة معتمدة."),
    "systematic-debugging": ("الجناح 1 — التخطيط والجودة", "تشخيص الأعطال من الجذور", "يبحث عن السبب الحقيقي بدلاً من حلول مؤقتة.", "عند ظهور أي خطأ أو فشل سحب."),
    "verification-before-completion": ("الجناح 1 — التخطيط والجودة", "التحقق بالإثبات قبل الإغلاق", "يمنع إغلاق أي مهمة بدون إثبات اختبار حقيقي.", "قبل أي commit أو إعلان اكتمال."),
    "requesting-code-review": ("الجناح 1 — التخطيط والجودة", "مراجعة الجودة قبل الاعتماد", "يتأكد من مطابقة التعديلات للمطلوب وخلوها من الزيادات.", "بعد المهام الكبيرة قبل الإغلاق."),
    "frontend-design": ("الجناح 2 — التصميم والواجهات", "تصميم الواجهات الاحترافية", "يرسم واجهات عربية مريحة بتباين واضح.", "عند بناء أو تطوير واجهة."),
    "web-design-guidelines": ("الجناح 2 — التصميم والواجهات", "مراجعة قابلية الاستخدام", "يتحقق من سهولة القراءة على الموبايل والكمبيوتر.", "عند مراجعة واجهة أو RTL."),
    "power-of-now-ui-rules": ("الجناح 2 — التصميم والواجهات", "قواعد تصميم الداشبوردات وNeo-Brutalism", "يفرض RTL F-Pattern وModular Grid و60-30-10.", "مع كل تعديل أو تصميم واجهة."),
    "product-marketing": ("الجناح 3 — التسويق بالدليل", "التموضع وفهم السوق", "يحدد موقع البراند ولغة عملائه الحقيقية.", "عند تحليل المنافسين أو Client Brief."),
    "copywriting": ("الجناح 3 — التسويق بالدليل", "تحليل نصوص البيع", "يقيّم وضوح الرسالة والـ Bio والوعود التسويقية.", "عند تحليل البايو أو رسائل العرض."),
    "ad-creative": ("الجناح 3 — التسويق بالدليل", "تفكيك الإعلانات والـ Hooks", "يستخرج زوايا الإقناع والعروض من الإعلانات والريلز.", "عند تحليل إعلانات ميتا والـ Hooks."),
    "content-strategy": ("الجناح 3 — التسويق بالدليل", "استراتيجية المحتوى العضوي", "يربط موضوعات المحتوى باحتياجات الجمهور الفعلية.", "خصوصاً مع البراندات بدون إعلانات."),
    "competitor-profiling": ("الجناح 3 — التسويق بالدليل", "بناء ملف المنافس بالدليل", "يجمع التسعير والشكاوى والتموضع في ملف مؤرخ.", "عند سحب منافس جديد."),
    "reverse-engineer-marketing": ("الجناح 3 — التسويق بالدليل", "الهندسة العكسية لنمو المنافس", "يكشف نقاط قوة وضعف المنافسين.", "عند مقارنة الأسواق المحلية بأسواق الإلهام."),
    "video": ("الجناح 3 — التسويق بالدليل", "تحليل الريلز والفيديو القصير", "يفحص افتتاحية الفيديو ونسبة وصوله للمتابعين.", "عند تحليل الريلز عالية المشاهدة."),
    "power-of-now-marketing-rules": ("الجناح 3 — التسويق بالدليل", "قانون الدليل 100%", "يمنع اختراع أي رقم أو استنتاج غير مسنود.", "فوق كل تحليل تسويقي."),
}

_SCRIPT_META: dict[str, tuple[str, str]] = {
    "deep_scraper_v5.py": ("محرك السحب متعدد المنصات", "يسحب فيسبوك وإنستجرام وتيك توك وإعلانات ميتا بأمان بدون مسح القديم."),
    "scrapers.py": ("واجهة التشغيل الموحدة", "يجمع أوامر السحب والخرائط والفيديو والألوان في CLI واحد."),
    "ingest_screenshots.py": ("محرك تحليل سكرين شوتس المالك", "يحلل صور المنيو والأسعار والتعليقات ويدمجها غير مدمّراً."),
    "video_analyzer.py": ("محلل الريلز والفيديو", "يفحص الإطارات والصوت ويحلل سبب نجاح الريل بالدليل."),
    "offer_tracker.py": ("سجل وتتبع العروض والأسعار", "يستخرج تفاصيل كل عرض وسعره والتفاعل عليه."),
    "ops_validator.py": ("مدقق التشغيل والتكلفة", "يصدر بطاقة تحقق بالمدة والتوكنز والاكتمال والحكم."),
    "agent_evaluator.py": ("محرك التقييم المزدوج للوكلاء", "يقيّم التشغيل Track A والقدرات الـ 6 Track B مع Hard Gates وRatchet."),
    "run_batch.py": ("مشغّل الدفعات المعزول", "يسحب قائمة براندات متتالية ويسجل مهمة مستقلة في batch_missions.json."),
    "backup_supabase.py": ("النسخ الاحتياطي المحلي", "يصدّر نسخة JSON مؤرخة من جداول Supabase محلياً."),
    "watchlist_reminders.py": ("منبّه إشارات المنافسين", "يحوّل إشارات السوق إلى تذكيرات تقويم."),
    "serve_dashboard.py": ("خادم لوحة Agent 1", "يخدم مجلد dashboard/ مستقلاً على المنفذ 8080."),
    "sync_pon_hub.py": ("محرك مزامنة pon-hub", "يولّد بيانات pon-hub/hub-data.js."),
    "serve_pon_hub.py": ("خادم pon-hub المستقل", "يخدم مجلد pon-hub/ مستقلاً على المنفذ 8090."),
    "sync_pon_academy.py": ("محرك مزامنة الأكاديمية المستقل", "يولّد بيانات pon-academy/academy-data.js مستقلاً بالكامل."),
    "serve_pon_academy.py": ("خادم pon-academy المستقل", "يخدم مجلد pon-academy/ مستقلاً على المنفذ 8091."),
}


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace") if path.exists() else ""


def _clean_cell(cell: str) -> str:
    s = cell.strip()
    if s.startswith("`") and s.endswith("`") and s.count("`") == 2:
        s = s[1:-1]
    return re.sub(r"\s+", " ", s.replace("\\|", "|")).strip()


def _extract_section(md: str, heading_sub: str) -> str:
    lines = md.splitlines()
    start = None
    for i, ln in enumerate(lines):
        if ln.startswith("## ") and heading_sub in ln:
            start = i + 1
            break
    if start is None:
        return ""
    out: list[str] = []
    for ln in lines[start:]:
        if ln.startswith("## "):
            break
        out.append(ln)
    return "\n".join(out)


def _parse_table(section: str) -> list[dict[str, str]]:
    table: list[str] = []
    for raw in section.splitlines():
        ln = raw.strip()
        if ln.startswith("|") and ln.endswith("|"):
            table.append(ln)
        elif table:
            break
    if len(table) < 3:
        return []
    headers = [_clean_cell(c) for c in table[0].strip("|").split("|")]
    rows: list[dict[str, str]] = []
    for ln in table[2:]:
        cells = [_clean_cell(c) for c in re.split(r"(?<!\\)\|", ln.strip("|"))]
        cells.extend([""] * max(0, len(headers) - len(cells)))
        rows.append(dict(zip(headers, cells[: len(headers)])))
    return rows


def _load_json(path: Path, fallback: Any) -> Any:
    if not path.exists():
        return fallback
    try:
        return json.loads(_read_text(path))
    except Exception:
        return fallback


def _scan_skills() -> list[dict[str, Any]]:
    skills_dir = _ROOT_DIR / ".agent" / "skills"
    items: list[dict[str, Any]] = []
    if not skills_dir.exists():
        return items
    for p in sorted(skills_dir.rglob("*.md")):
        if p.name == "SKILL.md":
            key = p.parent.name
            kind = "مهارة"
        elif p.parent == skills_dir:
            key = p.stem
            kind = "قاعدة مشروع"
        else:
            continue
        wing, title_ar, summary_ar, when_ar = _SKILL_META.get(
            key, ("مهارات إضافية", key, f"مهارة مساعدة ({key}).", "تعمل عند تطابق التخصص.")
        )
        items.append({
            "id": key,
            "name": key,
            "kind": kind,
            "wing": wing,
            "title_ar": title_ar,
            "summary_ar": summary_ar,
            "when_ar": when_ar,
            "path": p.relative_to(_ROOT_DIR).as_posix(),
        })
    order = {"الجناح 1 — التخطيط والجودة": 1, "الجناح 2 — التصميم والواجهات": 2, "الجناح 3 — التسويق بالدليل": 3}
    items.sort(key=lambda x: (order.get(x["wing"], 9), x["name"].lower()))
    return items


def _scan_scripts() -> list[dict[str, Any]]:
    scripts_dir = _ROOT_DIR / "scripts"
    out: list[dict[str, Any]] = []
    if not scripts_dir.exists():
        return out
    for py in sorted(scripts_dir.glob("*.py"), key=lambda x: x.name.lower()):
        title_ar, purpose_ar = _SCRIPT_META.get(py.name, (py.stem.replace("_", " "), "وحدة مساعدة في النظام."))
        out.append({
            "filename": py.name,
            "path": f"scripts/{py.name}",
            "title_ar": title_ar,
            "purpose_ar": purpose_ar,
            "status": "نشط",
            "lines": len(_read_text(py).splitlines()),
        })
    return out


def build_academy_payload() -> dict[str, Any]:
    agents_md = _read_text(_ROOT_DIR / "AGENTS.md")
    wings_raw = _parse_table(_extract_section(agents_md, "3-Wing Orchestration Team"))
    cmds_raw = _parse_table(_extract_section(agents_md, "Human Commands"))
    routing_raw = _parse_table(_extract_section(agents_md, "Conditional Routing"))
    doc_sync_raw = _parse_table(_extract_section(agents_md, "Doc-Sync Map"))

    wings = [
        {
            "wing": r.get("Wing", "").replace("**", "").strip(),
            "skills": r.get("Source & Core Skills (`.agent/skills/`)", ""),
            "mandate": r.get("Mandate", ""),
        }
        for r in wings_raw
        if r.get("Wing")
    ]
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
    routing = [
        {
            "scope": r.get("Scope / Command", ""),
            "active_wing": r.get("Active Wing & Skills", ""),
            "scripts": r.get("Scripts / Checks", ""),
            "skipped": r.get("Skipped Overhead", ""),
        }
        for r in routing_raw
        if r.get("Scope / Command")
    ]
    doc_sync = [
        {
            "change_type": r.get("Change Type", ""),
            "required_docs": r.get("Required Docs to Update (beyond `docs/AGENT_1_PROGRESS.md`)", ""),
        }
        for r in doc_sync_raw
        if r.get("Change Type")
    ]

    dec_md = _read_text(_ROOT_DIR / "docs" / "DECISIONS_AND_SOLUTIONS.md")
    gaps_raw = _parse_table(_extract_section(dec_md, "الفجوات والأعطال المكتشفة وحلولها"))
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
        for r in gaps_raw
        if r.get("ID")
    ]

    runs_raw = _load_json(_ROOT_DIR / "data" / "ops_telemetry.json", [])
    runs = runs_raw if isinstance(runs_raw, list) else []
    n = len(runs)
    ops_telemetry = {
        "summary": {
            "total_runs": n,
            "pass_count": sum(1 for r in runs if r.get("verdict") == "PASS"),
            "partial_count": sum(1 for r in runs if r.get("verdict") == "PARTIAL"),
            "fail_count": sum(1 for r in runs if r.get("verdict") == "FAIL"),
            "total_tokens": sum(int((r.get("api_tokens") or {}).get("total_tokens") or 0) for r in runs),
            "total_cost_usd": round(sum(float((r.get("api_tokens") or {}).get("est_cost_usd") or 0.0) for r in runs), 5),
            "avg_completeness_pct": round(sum(float(r.get("completeness_pct") or 0) for r in runs) / n) if n else 0,
        },
        "runs": list(reversed(runs[-30:])),
    }

    bm_doc = _load_json(_ROOT_DIR / "data" / "batch_missions.json", {"missions": []})
    missions = bm_doc.get("missions", []) if isinstance(bm_doc, dict) else []
    batch_missions = {
        "summary": {
            "total_missions": len(missions),
            "total_brands": sum(int((m.get("summary") or {}).get("total_brands") or len(m.get("brands") or [])) for m in missions),
            "total_cost_usd": round(sum(float((m.get("summary") or {}).get("total_cost_usd") or 0.0) for m in missions), 6),
        },
        "missions": list(reversed(missions)),
    }

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "project": {
            "name": "Power of Now OS — Standalone Academy",
            "target_release": "v1.2.0",
            "agents": [
                {"id": "agent-1", "name": "Agent 1 — جامع استخبارات السوق والمنافسين", "status": "نشط ومكتمل البناء", "status_tone": "mint", "business_role": "يسحب بيانات المنافسين ويبني Brand DNA بالدليل 100%."},
                {"id": "agent-2", "name": "Agent 2 — استراتيجي المحتوى والإعلانات", "status": "مخطط / جاهز للربط", "status_tone": "lavender", "business_role": "يستلم حزمة البيانات لصنع خطط الحملات والعروض."},
            ],
            "blueprint_steps": [
                {"step": "1", "title": "مدخلاتك وروابط المنافسين", "desc": "أمر بسيط مثل RUN AGENT 1 أو صور منيو وأسعار."},
                {"step": "2", "title": "السحب والتحليل بالدليل", "desc": "يسحب السوشيال والإعلانات والريلز والخرائط بدقة."},
                {"step": "3", "title": "حفظ آمن في 8 جداول", "desc": "تخزين غير مدمّر في Supabase مع فصل client_briefs."},
                {"step": "4", "title": "لوحة Agent 1 للعملاء", "desc": "الفرص والـ Hooks وشكاوى السوق وملف العميل."},
                {"step": "5", "title": "التسليم إلى Agent 2", "desc": "حزمة كاملة جاهزة للحملات والخطط التسويقية."},
            ],
        },
        "wings": wings,
        "commands": commands,
        "routing": routing,
        "doc_sync_map": doc_sync,
        "skills": _scan_skills(),
        "scripts": _scan_scripts(),
        "gaps_solutions": gaps,
        "ops_telemetry": ops_telemetry,
        "batch_missions": batch_missions,
    }


def sync_pon_academy(out_js: Path | None = None) -> dict[str, Any]:
    target = out_js or _OUTPUT_JS
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = build_academy_payload()
    target.write_text(
        "// Auto-generated by scripts/sync_pon_academy.py (self-contained) — DO NOT EDIT MANUALLY\n"
        "window.PON_ACADEMY_DATA = " + json.dumps(payload, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    return {
        "status": "synced",
        "generated_at": payload["generated_at"],
        "skills_count": len(payload["skills"]),
        "commands_count": len(payload["commands"]),
        "routing_count": len(payload["routing"]),
        "scripts_count": len(payload["scripts"]),
        "gaps_count": len(payload["gaps_solutions"]),
        "ops_runs": payload["ops_telemetry"]["summary"]["total_runs"],
        "missions_count": payload["batch_missions"]["summary"]["total_missions"],
        "output_file": str(target),
    }


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    print(json.dumps(sync_pon_academy(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
