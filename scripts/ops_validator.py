"""Operational Closed-Loop Validator & Telemetry Logger for Power of Now OS (Zero Extra LLM Tokens)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_ROOT_DIR = Path(__file__).resolve().parent.parent
DEFAULT_TELEMETRY_PATH = _ROOT_DIR / "data" / "ops_telemetry.json"

# Public per-1M token pricing estimates (USD)
_MODEL_RATES_PER_1M: dict[str, tuple[float, float]] = {
    "gemini-flash-lite-latest": (0.10, 0.40),
    "gemini-3.1-flash-lite-preview": (0.10, 0.40),
    "gemini-3-flash-preview": (0.30, 2.50),
    "gemini-2.5-flash-lite": (0.10, 0.40),
    "gemini-flash-latest": (0.30, 2.50),
}

_NOISY_COMMENT_MARKERS = ("see translation", "عرض الترجمة", "@المتابعين", "@followers", "likereply")


def _extract_comment_text(item: Any) -> str:
    if isinstance(item, dict):
        return str(item.get("text") or "").strip()
    return str(item or "").strip()


def estimate_gemini_cost_usd(token_entries: list[dict[str, Any]]) -> float:
    """Estimate Gemini API cost in USD from usageMetadata entries."""
    total_cost = 0.0
    for entry in token_entries or []:
        if not isinstance(entry, dict):
            continue
        model = str(entry.get("model") or "gemini-2.5-flash-lite").lower()
        in_rate, out_rate = (0.10, 0.40)
        for key, rates in _MODEL_RATES_PER_1M.items():
            if key in model:
                in_rate, out_rate = rates
                break
        prompt_t = int(entry.get("prompt_tokens") or 0)
        output_t = int(entry.get("output_tokens") or 0)
        total_cost += (prompt_t / 1_000_000.0) * in_rate + (output_t / 1_000_000.0) * out_rate
    return round(total_cost, 6)


def _diagnose_platform_gap(plat_data: dict[str, Any], discovered: bool) -> str:
    if not discovered and not plat_data:
        return "no_account_configured"
    status = str((plat_data or {}).get("status") or "").lower()
    err = str((plat_data or {}).get("error") or "").lower()
    if "session_expired" in status or "login" in status or "login" in err:
        return "Session Expired / Needs REFRESH LOGIN"
    if err or status == "error":
        return "scrape_gap"
    if not discovered:
        return "no_account_configured"
    return "scrape_gap"


def evaluate_scrape_run(scrape_result: dict[str, Any], command: str = "RUN AGENT 1") -> dict[str, Any]:
    """Compute Operational Validation Card metrics locally from a scrape result."""
    layers = scrape_result.get("three_layers") or {}
    bp = layers.get("business_profile") or {}
    me = layers.get("marketing_engine") or {}
    ap = layers.get("audience_proof") or {}

    ig_data = scrape_result.get("instagram") or {}
    tt_data = scrape_result.get("tiktok") or {}
    ads_data = scrape_result.get("meta_ads") or {}
    gmaps_data = scrape_result.get("gmaps_place") or {}
    discovered = scrape_result.get("discovered_handles") or {}

    colors = (me.get("visual_dna") or {}).get("primary_colors") or (scrape_result.get("local_colors") or {}).get("primary_colors") or []
    comments = ap.get("raw_comments_sample") or scrape_result.get("raw_comments_collected") or []
    posts_list = scrape_result.get("posts") or []
    reels_list = me.get("top_reels") or scrape_result.get("reels") or []

    ads_status = str(ads_data.get("status") or "").lower()
    ads_checked = ads_status in ("ok", "no_active_ads") or bool(ads_data.get("ads"))
    vision_data = scrape_result.get("vision") or {}
    vision_status_str = str(vision_data.get("vision_status") or "")
    vision_analyzed = vision_status_str.startswith("analyzed") and bool((me.get("visual_dna") or {}).get("style"))
    reels_analyzed = any(bool((rl or {}).get("why_it_worked")) for rl in reels_list if isinstance(rl, dict))

    core_checks: dict[str, bool] = {
        "fb_followers": bool((scrape_result.get("followers_count") or 0) > 0),
        "bio_clean": bool((bp.get("bio_cta_audit") or scrape_result.get("bio") or "").strip()),
        "posts_scraped": bool(posts_list),
        "reels_scraped": bool(reels_list),
        "comments": bool(comments),
        "brand_colors": bool(colors),
        "vision_analyzed": vision_analyzed,
        "meta_ads_checked": ads_checked,
        "google_maps": bool(gmaps_data.get("rating") is not None or gmaps_data.get("address")),
    }
    if reels_list:
        core_checks["reels_analyzed"] = reels_analyzed

    diagnoses: dict[str, str] = {}
    if scrape_result.get("rate_limit_triggered"):
        for k, ok in core_checks.items():
            if not ok:
                diagnoses[k] = "Session Expired / Needs REFRESH LOGIN"
    else:
        for k, ok in core_checks.items():
            if not ok:
                if k == "meta_ads_checked" and "login" in ads_status:
                    diagnoses[k] = "Session Expired / Needs REFRESH LOGIN"
                elif k == "reels_scraped":
                    diagnoses["reels"] = "No Reels Found / Scrape Gap"
                elif k in ("vision_analyzed", "reels_analyzed"):
                    diagnoses[k] = "Gemini Analysis Missing / Failed"
                else:
                    diagnoses[k] = "Scrape Error"

    # Comment cleanliness check (warn if UI chrome leaked)
    if comments:
        noisy_cnt = 0
        for c in comments:
            txt = _extract_comment_text(c).lower()
            if any(m in txt for m in _NOISY_COMMENT_MARKERS):
                noisy_cnt += 1
        if (noisy_cnt / len(comments)) > 0.20:
            diagnoses["comments_quality"] = f"Noisy UI Chrome Detected ({noisy_cnt}/{len(comments)})"

    # Optional cross-platform checks (count in completeness only when account discovered or scraped)
    ig_ok = bool((ig_data.get("followers_count") or 0) > 0)
    ig_disc = bool(discovered.get("instagram") or ig_data)
    if not ig_ok:
        diagnoses["instagram"] = _diagnose_platform_gap(ig_data, ig_disc)

    tt_ok = bool((tt_data.get("followers_count") or 0) > 0)
    tt_disc = bool(discovered.get("tiktok") or tt_data)
    if not tt_ok:
        diagnoses["tiktok"] = _diagnose_platform_gap(tt_data, tt_disc)

    applicable_total = len(core_checks) + (1 if ig_disc else 0) + (1 if tt_disc else 0)
    filled_count = sum(1 for v in core_checks.values() if v) + (1 if ig_ok else 0) + (1 if tt_ok else 0)
    completeness_pct = round((filled_count / applicable_total) * 100) if applicable_total else 0

    token_entries = list(scrape_result.get("token_usage_entries") or [])
    vis_tok = vision_data.get("token_usage")
    if isinstance(vis_tok, dict) and vis_tok and vis_tok not in token_entries:
        token_entries.append(vis_tok)

    prompt_tokens = sum(int(t.get("prompt_tokens") or 0) for t in token_entries if isinstance(t, dict))
    output_tokens = sum(int(t.get("output_tokens") or 0) for t in token_entries if isinstance(t, dict))
    total_tokens = sum(int(t.get("total_tokens") or 0) for t in token_entries if isinstance(t, dict)) or (prompt_tokens + output_tokens)
    est_cost_usd = estimate_gemini_cost_usd(token_entries)

    gemini_diagnostics: list[dict[str, Any]] = []
    if vision_data.get("gemini_attempts") or not vision_analyzed:
        gemini_diagnostics.append({
            "stage": "vision",
            "ok": vision_analyzed,
            "status": vision_status_str or None,
            "http_status": vision_data.get("http_status"),
            "attempts": (vision_data.get("gemini_attempts") or [])[:4],
        })
    for ad_diag in ads_data.get("gemini_diagnostics") or []:
        gemini_diagnostics.append(ad_diag)
    for rl in scrape_result.get("analyzed_top_reels") or []:
        if isinstance(rl, dict) and rl.get("gemini_diagnostic"):
            gemini_diagnostics.append(rl["gemini_diagnostic"])
    ms_diag = scrape_result.get("marketing_synthesis_diagnostic")
    if isinstance(ms_diag, dict) and ms_diag:
        gemini_diagnostics.append(ms_diag)

    analysis_missing = (total_tokens == 0) or (not vision_analyzed) or (bool(reels_list) and not reels_analyzed)
    if analysis_missing and "gemini_analysis" not in diagnoses:
        diagnoses["gemini_analysis"] = "Gemini Analysis Missing / Zero Tokens" if total_tokens == 0 else "Partial Gemini Analysis Missing"

    posts_warning = bool(core_checks["fb_followers"]) and not core_checks["posts_scraped"]
    if posts_warning:
        diagnoses["posts_scraped"] = "FB Posts Scrape Warning (0 posts captured)"

    has_login_wall = any("REFRESH LOGIN" in v for v in diagnoses.values())
    if scrape_result.get("rate_limit_triggered") or completeness_pct < 40 or (scrape_result.get("error") and filled_count == 0):
        verdict = "FAIL"
    elif completeness_pct >= 75 and not has_login_wall and not analysis_missing:
        verdict = "PASS_WITH_WARNINGS" if posts_warning else "PASS"
    else:
        verdict = "PARTIAL"

    timings = scrape_result.get("timings") or {}
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "command": command,
        "brand_name": scrape_result.get("brand_name") or "Target Brand",
        "governorate": scrape_result.get("detected_governorate") or "Egypt",
        "category": scrape_result.get("detected_category") or "uncategorized",
        "duration": {
            "total_s": float(timings.get("total_s") or 0.0),
            "per_platform": {
                k: v for k, v in timings.items() if k != "total_s"
            },
        },
        "api_tokens": {
            "prompt_tokens": prompt_tokens,
            "output_tokens": output_tokens,
            "total_tokens": total_tokens,
            "est_cost_usd": est_cost_usd,
            "calls": len(token_entries),
        },
        "gemini_diagnostics": gemini_diagnostics,
        "completeness_pct": completeness_pct,
        "filled_fields": filled_count,
        "applicable_fields": applicable_total,
        "empty_field_diagnoses": diagnoses,
        "skills_used": scrape_result.get("skills_used") or ["power-of-now-marketing-rules"],
        "skills_skipped": scrape_result.get("skills_skipped") or ["frontend-design", "web-design-guidelines", "brainstorming"],
        "modules_executed": scrape_result.get("modules_executed") or ["deep_scraper_v5"],
        "verdict": verdict,
        "error": scrape_result.get("error"),
    }


def format_validation_card(report: dict[str, Any]) -> str:
    """Format the Operational Validation Card cleanly in Arabic + metrics."""
    verdict_icon = {
        "PASS": "✅ PASS",
        "PASS_WITH_WARNINGS": "🟡 PASS_WITH_WARNINGS",
        "PARTIAL": "⚠️ PARTIAL",
        "FAIL": "❌ FAIL",
    }.get(report["verdict"], report["verdict"])
    dur = report.get("duration") or {}
    tok = report.get("api_tokens") or {}
    diags = report.get("empty_field_diagnoses") or {}
    diag_str = ", ".join(f"{k}: {v}" for k, v in diags.items()) if diags else "لا توجد حقول ناقصة"
    skills_str = ", ".join(report.get("skills_used") or [])
    skipped_str = ", ".join(report.get("skills_skipped") or [])

    lines = [
        f"=== بطاقة التحقق التشغيلي ({verdict_icon}) — {report.get('brand_name')} ===",
        f"1. المدة: {dur.get('total_s', 0)} ثانية | تفاصيل: {json.dumps(dur.get('per_platform') or {}, ensure_ascii=False)}",
        f"2. استهلاك التوكنز والتكلفة: {tok.get('total_tokens', 0):,} توكن (Prompt: {tok.get('prompt_tokens', 0):,}, Output: {tok.get('output_tokens', 0):,}) | تكلفة تقديرية: ${tok.get('est_cost_usd', 0.0):.5f}",
        f"3. اكتمال الأدلة: {report.get('completeness_pct', 0)}% ({report.get('filled_fields', 0)}/{report.get('applicable_fields', 0)}) | تشخيص النواقص: {diag_str}",
        f"4. المهارات المنفذة (Skills Used): [{skills_str}] | المتخطاة: [{skipped_str}]",
        f"5. الحكم النهائي: {verdict_icon}",
    ]
    return "\n".join(lines)


def append_telemetry(report: dict[str, Any], telemetry_path: Path | None = None) -> Path:
    """Append validation report to local JSON telemetry log (keeps latest 100 runs)."""
    target = telemetry_path or DEFAULT_TELEMETRY_PATH
    target.parent.mkdir(parents=True, exist_ok=True)
    history: list[dict[str, Any]] = []
    if target.exists():
        try:
            loaded = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(loaded, list):
                history = loaded
        except Exception:
            history = []
    history.append(report)
    history = history[-100:]
    target.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    return target
