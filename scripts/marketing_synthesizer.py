"""Wing 3 Marketing Synthesizer — Draft Target Personas & Consumer Insights with strict Citation Contract."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

UNOBSERVED_LABEL = "غير مرصود في الداتا — يُستكمل مع العميل"
DRAFT_STATUS = "draft_for_client_confirmation"
DRAFT_STATUS_AR = "مبدئي للتأكيد مع العميل"


def _comment_text(item: Any) -> str:
    if isinstance(item, dict):
        return str(item.get("text") or "").strip()
    return str(item or "").strip()


def build_evidence_packet(
    brand_name: str,
    category: str,
    governorate: str,
    three_layers: dict[str, Any],
    scrape_result: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, int]]:
    """Assemble strictly verified, cleaned evidence ONLY (zero speculation)."""
    sr = scrape_result or {}
    bp = three_layers.get("business_profile") or {}
    me = three_layers.get("marketing_engine") or {}
    ap = three_layers.get("audience_proof") or {}

    # 1. Clean audience comments (exclude brand replies for voice-of-customer)
    comments_clean: list[str] = []
    for c in ap.get("raw_comments_sample") or []:
        if isinstance(c, dict) and c.get("is_brand_reply"):
            continue
        t = _comment_text(c)
        if len(t) >= 4:
            comments_clean.append(t[:180])
    comments_clean = comments_clean[:15]

    # 2. Google Maps reviews & summary
    gm = sr.get("gmaps_place") or {}
    gmaps_reviews = []
    for rv in (gm.get("recent_reviews") or [])[:6]:
        if isinstance(rv, dict):
            rt = str(rv.get("text") or rv.get("snippet") or "").strip()
        else:
            rt = str(rv or "").strip()
        if len(rt) >= 4:
            gmaps_reviews.append(rt[:180])

    # 3. Offers log (including Meta Ads & TikTok)
    offers = []
    for o in (me.get("offers_log") or [])[:8]:
        if not isinstance(o, dict):
            continue
        offers.append({
            "platform": o.get("source_platform"),
            "title": str(o.get("title") or "")[:120],
            "price_egp": o.get("price_egp"),
            "discount_pct": o.get("discount_pct"),
            "components": str(o.get("details_components") or "")[:140],
        })

    # 4. Top Reels / Videos (with hooks & why_it_worked)
    reels = []
    for rl in (me.get("top_reels") or [])[:5]:
        if not isinstance(rl, dict):
            continue
        if not any(rl.get(k) for k in ("why_it_worked", "spoken_hook", "visual_hook", "caption")):
            continue
        reels.append({
            "platform": rl.get("platform"),
            "views": rl.get("views"),
            "angle": rl.get("angle_tag"),
            "spoken_hook": str(rl.get("spoken_hook") or "")[:120] or None,
            "visual_hook": str(rl.get("visual_hook") or "")[:120] or None,
            "why_it_worked": str(rl.get("why_it_worked") or "")[:180] or None,
        })

    # 5. Active Meta Ads OCR details
    meta_ads = []
    for ad in ((sr.get("meta_ads") or {}).get("ads") or [])[:4]:
        if not isinstance(ad, dict):
            continue
        od = ad.get("offer_details") if isinstance(ad.get("offer_details"), dict) else {}
        meta_ads.append({
            "headline": str(ad.get("headline") or "")[:100],
            "offer_title": od.get("offer_title") or ad.get("target_offer"),
            "price_egp": od.get("price_egp"),
            "items": od.get("items_components"),
        })

    # 6. Post captions
    captions = []
    for p in (sr.get("posts") or [])[:6]:
        if isinstance(p, dict) and p.get("caption"):
            c_txt = str(p["caption"]).strip()
            if len(c_txt) >= 10:
                captions.append(c_txt[:160])

    packet = {
        "brand_name": brand_name,
        "category": category,
        "governorate": governorate,
        "price_transparency": bp.get("price_transparency"),
        "bio_cta_audit": str(bp.get("bio_cta_audit") or "")[:240],
        "reply_behavior": ap.get("reply_behavior"),
        "reply_metrics": ap.get("reply_metrics"),
        "google_maps": {
            "rating": gm.get("rating"),
            "reviews_count": gm.get("reviews_count"),
            "address": gm.get("address"),
            "reviews_sample": gmaps_reviews,
        },
        "audience_comments": comments_clean,
        "offers_log": offers,
        "meta_ads": meta_ads,
        "top_reels": reels,
        "posts_captions": captions,
    }
    counts = {
        "comments": len(comments_clean),
        "gmaps_reviews": len(gmaps_reviews),
        "offers": len(offers),
        "reels": len(reels),
        "meta_ads": len(meta_ads),
        "captions": len(captions),
    }
    return packet, counts


def _enforce_persona_contract(raw_p: Any, fallback_title: str) -> dict[str, Any]:
    p = raw_p if isinstance(raw_p, dict) else {}
    quotes = [str(q).strip()[:200] for q in (p.get("evidence_quotes") or []) if str(q or "").strip()]

    def _clean_field(val: Any) -> str:
        s = str(val or "").strip()
        if not s or s.lower() in ("null", "none", "unknown", "n/a", "—", "-"):
            return UNOBSERVED_LABEL
        # Without any supporting quote in this persona, forbid speculative demographic claims
        return s

    title = str(p.get("title") or "").strip() or fallback_title
    if not quotes:
        return {
            "title": title,
            "demographics": UNOBSERVED_LABEL,
            "psychographics": UNOBSERVED_LABEL,
            "buying_behaviour": UNOBSERVED_LABEL,
            "day_in_life": UNOBSERVED_LABEL,
            "evidence_quotes": [],
        }

    return {
        "title": title[:90],
        "demographics": _clean_field(p.get("demographics"))[:220],
        "psychographics": _clean_field(p.get("psychographics"))[:240],
        "buying_behaviour": _clean_field(p.get("buying_behaviour"))[:240],
        "day_in_life": _clean_field(p.get("day_in_life"))[:260],
        "evidence_quotes": quotes[:5],
    }


def _build_allowed_sources(counts: dict[str, int]) -> list[str]:
    """Derive allowed source labels strictly from platforms/tables with real scraped signals."""
    sources: list[str] = []
    if counts.get("comments", 0) > 0:
        sources.append("تعليقات السوشيال")
    if counts.get("gmaps_reviews", 0) > 0:
        sources.append("خرائط جوجل")
    if counts.get("offers", 0) > 0:
        sources.append("سجل العروض")
    if counts.get("reels", 0) > 0:
        sources.append("الريلز المرصودة")
    if counts.get("meta_ads", 0) > 0:
        sources.append("إعلانات Meta")
    if counts.get("captions", 0) > 0:
        sources.append("بوستات وكابشن الصفحة")
    return sources or ["البيانات المسحوبة"]


def _enforce_insights_contract(
    raw_insights: Any,
    allowed_sources: list[str] | None = None,
    voc_count: int = 0,
) -> list[dict[str, str]]:
    out: list[dict[str, str]] = []
    if not isinstance(raw_insights, list):
        return out
    allowed = [s for s in (allowed_sources or []) if s]
    default_src = allowed[0] if allowed else "البيانات المسحوبة"
    small_sample = voc_count < 5
    for item in raw_insights[:5]:
        if not isinstance(item, dict):
            continue
        insight = str(item.get("insight") or "").strip()
        quote = str(item.get("evidence_quote") or "").strip()
        source = str(item.get("source") or default_src).strip()
        if allowed and not any(a in source or source in a for a in allowed):
            source = default_src
        if not insight or not quote or quote.lower() in ("null", "none"):
            continue
        if small_sample and "عينة محدودة" not in insight and "tentative" not in insight.lower():
            insight = f"[عينة محدودة < 5 — غير قابلة للتعميم] {insight}"
        out.append({
            "insight": insight[:260],
            "evidence_quote": quote[:220],
            "source": source[:60],
        })
    return out


def synthesize_personas_and_insights(
    brand_name: str,
    category: str,
    governorate: str,
    three_layers: dict[str, Any],
    scrape_result: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None, dict[str, Any]]:
    """Generate draft Target Personas & Consumer Insights under the strict 100% Evidence Citation Contract."""
    import json
    from gemini_client import call_gemini_json, load_gemini_api_key

    now_iso = datetime.now(timezone.utc).isoformat()
    packet, counts = build_evidence_packet(brand_name, category, governorate, three_layers, scrape_result)

    total_signals = counts["comments"] + counts["gmaps_reviews"] + counts["offers"] + counts["reels"] + counts["meta_ads"] + counts["captions"]
    empty_draft = {
        "status": DRAFT_STATUS,
        "status_label_ar": DRAFT_STATUS_AR,
        "synthesized_at": now_iso,
        "model": None,
        "evidence_counts": counts,
        "persona_1": _enforce_persona_contract({}, "الشريحة الأساسية (Persona 1)"),
        "persona_2": _enforce_persona_contract({}, "الشريحة الثانوية (Persona 2)"),
        "consumer_insights": [],
    }

    if total_signals == 0:
        diag = {
            "stage": "marketing_synthesizer",
            "ok": False,
            "model": None,
            "http_status": None,
            "error": "insufficient_evidence",
            "attempts": [],
        }
        return empty_draft, None, diag

    if not load_gemini_api_key():
        diag = {
            "stage": "marketing_synthesizer",
            "ok": False,
            "model": None,
            "http_status": None,
            "error": "missing_api_key",
            "attempts": [],
        }
        return empty_draft, None, diag

    allowed_sources = _build_allowed_sources(counts)
    voc_count = int(counts.get("comments", 0))
    small_voc_rule = (
        f"6. تنبيه عينة صغيرة: عدد التعليقات المرصودة ({voc_count}) أقل من 5 — ممنوع تعميم حكم عام على جمهور البراند أو المدينة، وأي رؤية يجب وسمها كـ 'مؤشر أولي (tentative)'.\n"
        if voc_count < 5
        else ""
    )
    prompt = (
        f"أنت خبير استراتيجية تسويق (Wing 3 — product-marketing / ICP / Jobs-to-be-Done) تحلل براند '{brand_name}' "
        f"(التصنيف: {category}، المحافظة: {governorate}).\n"
        "قواعد صارمة لا تقبل التنازل (100% Evidence Citation Contract):\n"
        "1. اعتمد **حصرياً** على البيانات الحقيقية المرفقة أدناه. ممنوع منعاً باتاً اختراع سن محدد أو دخل أو عادات يومية أو ادعاءات غير مدعومة.\n"
        f"2. أي خانة (demographics / psychographics / buying_behaviour / day_in_life) ليس لها دليل مباشر في البيانات، اكتب فيها حرفياً: \"{UNOBSERVED_LABEL}\".\n"
        "3. كل Persona لازم تتضمن مصفوفة `evidence_quotes` فيها اقتباسات حرفية أو أرقام/عروض مرصودة من البيانات المرفقة فقط.\n"
        f"4. كل عنصر في `consumer_insights` (من 3 إلى 5 رؤى حادة بصياغة وكالة تسويق مصرية طبيعية) لازم يربط الرؤية باقتباس حرفي أو حقيقة مرصودة في `evidence_quote` واسم المصدر في `source` مأخوذ حصرياً من المصادر الفعلية التالية فقط: {', '.join(allowed_sources)}.\n"
        "5. إذا لم تتوفر أدلة كافية لشريحة ثانية (`persona_2`) اترك `evidence_quotes` فارغة واكتب القيمة غير المرصودة حرفياً.\n"
        f"{small_voc_rule}\n"
        "أرجع JSON فقط بهذا الهيكل الدقيق:\n"
        "{\n"
        '  "persona_1": {"title": "...", "demographics": "...", "psychographics": "...", "buying_behaviour": "...", "day_in_life": "...", "evidence_quotes": ["..."]},\n'
        '  "persona_2": {"title": "...", "demographics": "...", "psychographics": "...", "buying_behaviour": "...", "day_in_life": "...", "evidence_quotes": ["..."]},\n'
        '  "consumer_insights": [{"insight": "...", "evidence_quote": "...", "source": "..."}]\n'
        "}\n\n"
        f"البيانات الحقيقية المنقاة:\n{json.dumps(packet, ensure_ascii=False)}"
    )

    res = call_gemini_json([{"text": prompt}], timeout=(10, 45), max_retries_per_model=2, min_interval_s=1.5, task_type="synthesis")
    diag = {
        "stage": "marketing_synthesizer",
        "ok": bool(res.get("ok")),
        "model": res.get("model"),
        "http_status": res.get("http_status"),
        "error": res.get("error"),
        "attempts": res.get("attempts") or [],
    }
    if not res.get("ok") or not isinstance(res.get("parsed"), dict):
        return empty_draft, None, diag

    parsed = res["parsed"]
    synthesis = {
        "status": DRAFT_STATUS,
        "status_label_ar": DRAFT_STATUS_AR,
        "synthesized_at": now_iso,
        "model": res.get("model"),
        "evidence_counts": counts,
        "allowed_sources": allowed_sources,
        "voc_sample_warning": voc_count < 5,
        "confidence": "tentative" if voc_count < 5 else "evidence_backed",
        "persona_1": _enforce_persona_contract(parsed.get("persona_1"), "الشريحة الأساسية (Persona 1)"),
        "persona_2": _enforce_persona_contract(parsed.get("persona_2"), "الشريحة الثانوية (Persona 2)"),
        "consumer_insights": _enforce_insights_contract(
            parsed.get("consumer_insights"),
            allowed_sources=allowed_sources,
            voc_count=voc_count,
        ),
    }
    return synthesis, res.get("token_usage"), diag
