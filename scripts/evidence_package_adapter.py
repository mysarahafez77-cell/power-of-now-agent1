"""Standalone Additive Evidence Package Adapter (Agent 1 -> Agent 2 Contract v1.0.0).

Read-only adapter that transforms Agent 1's 9 live Supabase tables into a unified
8-field Evidence Package WITHOUT modifying, renaming, or removing any existing
Agent 1 script, schema column, or dashboard bridge payload.

Every item in ``evidence_items`` strictly contains:
  - brand_id
  - source
  - captured_at
  - evidence
  - evidence_type  ("Metric" | "Observation" | "Customer Signal")
  - confidence     ("high" | "medium" | "low" | "unavailable")
  - limitations
  - related_competitor (None or {brand_id, brand_name, market_role, governorate})
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

try:
    from backup_supabase import (
        DEFAULT_SUPABASE_ANON_KEY,
        DEFAULT_SUPABASE_URL,
        _load_dotenv_if_present,
    )
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from backup_supabase import (
        DEFAULT_SUPABASE_ANON_KEY,
        DEFAULT_SUPABASE_URL,
        _load_dotenv_if_present,
    )

# Read-only Agent 1 tables accessible to anon SELECT (excludes RLS-protected agent2_runs / agent2_deliverables).
AGENT1_TABLES = (
    "brands",
    "social_metrics",
    "meta_ads",
    "google_maps_data",
    "brand_dna",
    "brand_snapshots",
    "market_events",
    "client_briefs",
    "menu_items",
)

CONTRACT_VERSION = "1.0.0"
VALID_EVIDENCE_TYPES = ("Metric", "Observation", "Customer Signal")
MACRO_SECTOR_MAP: dict[str, str] = {
    "Food & Beverage": "F&B",
    "Pizza & Italian": "F&B",
    "Takeaway & Fast Food": "F&B",
    "Cafes & Specialty Coffee": "F&B",
    "Men's Casual Wear": "Apparel / Retail",
    "Women's Casual Wear": "Apparel / Retail",
    "Clothing & Fashion": "Apparel / Retail",
}
REQUIRED_ITEM_KEYS = (
    "brand_id",
    "source",
    "captured_at",
    "evidence",
    "evidence_type",
    "confidence",
    "limitations",
    "related_competitor",
)


def resolve_macro_sector(category: str | None) -> tuple[str, bool]:
    """Map a fine-grained Supabase category to its macro sector without mutating DB values."""
    raw = str(category or "").strip()
    if raw in MACRO_SECTOR_MAP:
        return MACRO_SECTOR_MAP[raw], True
    return (raw or "unknown"), False


def _configure_utf8_stdio() -> None:
    """Ensure Windows console stdout/stderr handle Arabic cleanly."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def _make_item(
    *,
    brand_id: str,
    source: str,
    captured_at: str | None,
    evidence: Any,
    evidence_type: str,
    confidence: str,
    limitations: str,
    related_competitor: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if evidence_type not in VALID_EVIDENCE_TYPES:
        raise ValueError(f"Invalid evidence_type: {evidence_type}")
    return {
        "brand_id": brand_id,
        "source": source,
        "captured_at": str(captured_at).strip() if captured_at else "unavailable",
        "evidence": evidence,
        "evidence_type": evidence_type,
        "confidence": confidence,
        "limitations": limitations,
        "related_competitor": related_competitor,
    }


def fetch_all_tables_readonly(
    supabase_url: str = DEFAULT_SUPABASE_URL,
    anon_key: str = DEFAULT_SUPABASE_ANON_KEY,
    timeout: int = 20,
) -> dict[str, list[dict[str, Any]]]:
    """Read all 9 live Agent 1 Supabase tables (key loaded from .env if omitted)."""
    _load_dotenv_if_present()
    api_key = (anon_key or "").strip() or os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip() or os.getenv("SUPABASE_ANON_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Missing SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY in environment/.env")
    headers = (
        {"apikey": api_key}
        if api_key.startswith("sb_secret_")
        else {"apikey": api_key, "Authorization": f"Bearer {api_key}"}
    )
    base = os.getenv("SUPABASE_URL", supabase_url).rstrip("/")
    data: dict[str, list[dict[str, Any]]] = {}
    for table in AGENT1_TABLES:
        resp = requests.get(f"{base}/rest/v1/{table}?select=*", headers=headers, timeout=timeout)
        resp.raise_for_status()
        payload = resp.json()
        data[table] = payload if isinstance(payload, list) else []
    return data


def _resolve_brand_row(brands: list[dict[str, Any]], query: str) -> dict[str, Any]:
    q = query.strip().lower()
    if not q:
        raise ValueError("Brand query must be non-empty.")
    # Exact UUID match first
    for row in brands:
        if str(row.get("id") or "").strip().lower() == q:
            return row
    # Exact name match
    for row in brands:
        if str(row.get("brand_name") or "").strip().lower() == q:
            return row
    # Substring match
    matches = [row for row in brands if q in str(row.get("brand_name") or "").lower()]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        names = ", ".join(str(m.get("brand_name")) for m in matches)
        raise ValueError(f"Ambiguous brand query '{query}'. Matches: {names}")
    available = ", ".join(str(b.get("brand_name")) for b in brands)
    raise ValueError(f"Brand '{query}' not found. Available: {available}")


def _index_social_totals(social_rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    by_brand: dict[str, dict[str, Any]] = {}
    for row in social_rows:
        bid = str(row.get("brand_id") or "")
        if not bid:
            continue
        entry = by_brand.setdefault(bid, {"total_followers": 0, "platforms": {}, "latest_captured_at": None})
        plat = str(row.get("platform") or "unknown")
        fc = row.get("followers_count")
        if isinstance(fc, (int, float)) and fc > 0:
            entry["total_followers"] += int(fc)
            entry["platforms"][plat] = int(fc)
        cap = row.get("captured_at")
        if cap and (not entry["latest_captured_at"] or str(cap) > str(entry["latest_captured_at"])):
            entry["latest_captured_at"] = cap
    return by_brand


def build_evidence_package(
    brand_row: dict[str, Any],
    tables_data: dict[str, list[dict[str, Any]]],
) -> dict[str, Any]:
    """Convert one brand's rows across all 9 tables into the unified 8-field Evidence Package."""
    brand_id = str(brand_row.get("id") or "")
    brand_cat = brand_row.get("category")
    brand_macro_sector, brand_macro_mapped = resolve_macro_sector(brand_cat)
    brand_gov = brand_row.get("governorate")
    brand_role = brand_row.get("market_role") or (
        "local_battlefield" if str(brand_gov or "").strip().lower() == "ismailia" else "inspiration_lab"
    )

    items: list[dict[str, Any]] = []
    missing_flags: list[str] = []

    def _for_brand(table_name: str) -> list[dict[str, Any]]:
        return [r for r in (tables_data.get(table_name) or []) if str(r.get("brand_id") or "") == brand_id]

    social_rows = _for_brand("social_metrics")
    ad_rows = _for_brand("meta_ads")
    gmaps_rows = _for_brand("google_maps_data")
    menu_rows = _for_brand("menu_items")
    dna_rows = _for_brand("brand_dna")
    snap_rows = _for_brand("brand_snapshots")
    event_rows = _for_brand("market_events")
    brief_rows = _for_brand("client_briefs")

    # 1. social_metrics
    if not social_rows:
        missing_flags.append("social_metrics: unavailable (0 rows)")
    for row in social_rows:
        plat = str(row.get("platform") or "unknown")
        lims: list[str] = []
        if row.get("engagement_rate") is None:
            lims.append("engagement_rate=unavailable")
        if not row.get("posting_frequency"):
            lims.append("posting_frequency=unavailable")
        if not row.get("avg_likes") and not row.get("avg_comments"):
            lims.append("avg_engagement_metrics=unavailable")
        items.append(
            _make_item(
                brand_id=brand_id,
                source=f"social_metrics:{plat}",
                captured_at=row.get("captured_at"),
                evidence={
                    "platform": plat,
                    "handle_or_url": row.get("handle_or_url"),
                    "followers_count": row.get("followers_count"),
                    "engagement_rate": row.get("engagement_rate"),
                    "posting_frequency": row.get("posting_frequency"),
                },
                evidence_type="Metric",
                confidence="high" if row.get("followers_count") else "unavailable",
                limitations="; ".join(lims) if lims else "none_detected_on_platform_snapshot",
                related_competitor=None,
            )
        )

    # 2. meta_ads
    if not ad_rows:
        missing_flags.append("meta_ads: 0 active ads observed")
    for row in ad_rows:
        ev_src = str(row.get("evidence_source") or "auto_scraped")
        offer_details = row.get("offer_details")
        has_ocr = isinstance(offer_details, dict) and bool(offer_details)
        lims = []
        if not has_ocr:
            lims.append("offer_details=unavailable (no OCR extracted)")
        if not row.get("started_at"):
            lims.append("started_at=unavailable")
        items.append(
            _make_item(
                brand_id=brand_id,
                source=f"meta_ads:{ev_src}",
                captured_at=row.get("captured_at"),
                evidence={
                    "ad_id": row.get("ad_id"),
                    "is_active": row.get("is_active"),
                    "headline": row.get("headline"),
                    "target_offer": row.get("target_offer"),
                    "offer_details": offer_details,
                    "ad_angle": row.get("ad_angle"),
                    "cta": row.get("cta"),
                    "ad_image_url": row.get("ad_image_url"),
                },
                evidence_type="Observation",
                confidence="high" if row.get("is_active") and has_ocr else "medium",
                limitations="; ".join(lims) if lims else "paid_ad_library_snapshot_only_no_spend_or_roas",
                related_competitor=None,
            )
        )

    # 3. google_maps_data
    if not gmaps_rows:
        missing_flags.append("google_maps_data: unavailable (0 rows)")
    for row in gmaps_rows:
        lims = []
        if row.get("reviews_count") is None:
            lims.append("reviews_count=null (G20 headless Maps)")
            missing_flags.append("google_maps_data.reviews_count: unavailable (G20 headless Maps)")
        if not row.get("opening_hours"):
            lims.append("opening_hours=null (pending next Maps re-scrape)")
            missing_flags.append("google_maps_data.opening_hours: unavailable")
        if row.get("latitude") is None or row.get("longitude") is None:
            lims.append("coordinates=unavailable")
        items.append(
            _make_item(
                brand_id=brand_id,
                source="google_maps_data",
                captured_at=row.get("captured_at"),
                evidence={
                    "branch_name": row.get("branch_name"),
                    "rating": row.get("rating"),
                    "reviews_count": row.get("reviews_count"),
                    "address": row.get("address"),
                    "phone": row.get("phone"),
                    "opening_hours": row.get("opening_hours"),
                },
                evidence_type="Metric",
                confidence="high" if row.get("rating") is not None else "medium",
                limitations="; ".join(lims) if lims else "maps_snapshot_only",
                related_competitor=None,
            )
        )
        for rv in row.get("recent_reviews") or []:
            rv_text = rv.get("text") or rv.get("snippet") if isinstance(rv, dict) else str(rv or "")
            rv_text = str(rv_text or "").strip()
            if not rv_text:
                continue
            items.append(
                _make_item(
                    brand_id=brand_id,
                    source="google_maps_data.recent_reviews",
                    captured_at=(rv.get("date") if isinstance(rv, dict) else None) or row.get("captured_at"),
                    evidence={"text": rv_text, "rating": rv.get("rating") if isinstance(rv, dict) else None},
                    evidence_type="Customer Signal",
                    confidence="low",
                    limitations="single_maps_review_not_generalizable",
                    related_competitor=None,
                )
            )

    # 4. menu_items
    if not menu_rows:
        missing_flags.append("menu_items: unavailable (0 rows)")
    for row in menu_rows:
        plat = str(row.get("source_platform") or "unknown")
        is_archived = bool(row.get("archived_price"))
        pub_at = row.get("published_at")
        lims = []
        if is_archived:
            lims.append("archived_price=True (>12m old, excluded from current pricing)")
        if not pub_at:
            lims.append("published_at=unavailable (fallback to captured_at)")
        items.append(
            _make_item(
                brand_id=brand_id,
                source=f"menu_items:{plat}",
                captured_at=pub_at or row.get("captured_at"),
                evidence={
                    "item_name": row.get("item_name"),
                    "section": row.get("section"),
                    "price_egp": row.get("price_egp"),
                    "original_price_egp": row.get("original_price_egp"),
                    "is_combo": row.get("is_combo"),
                    "servings": row.get("servings"),
                    "archived_price": is_archived,
                    "evidence_url": row.get("evidence_url"),
                },
                evidence_type="Observation",
                confidence="low" if is_archived else "medium",
                limitations="; ".join(lims) if lims else "extracted_from_public_post_or_vision_ocr",
                related_competitor=None,
            )
        )

    # 5. brand_dna (offers_log, top_reels, raw_comments_sample, marketing_synthesis, profile/tone)
    if not dna_rows:
        missing_flags.append("brand_dna: unavailable (0 rows)")
    else:
        dna = dna_rows[0]
        dna_src = str(dna.get("evidence_source") or "auto_scraped")
        dna_at = dna.get("synthesized_at")
        bp = dna.get("business_profile") if isinstance(dna.get("business_profile"), dict) else {}
        me = dna.get("marketing_engine") if isinstance(dna.get("marketing_engine"), dict) else {}
        ap = dna.get("audience_proof") if isinstance(dna.get("audience_proof"), dict) else {}

        # Pricing / transparency summary observation
        items.append(
            _make_item(
                brand_id=brand_id,
                source=f"brand_dna.business_profile:{dna_src}",
                captured_at=dna_at,
                evidence={
                    "business_model": bp.get("business_model"),
                    "price_tier": bp.get("price_tier"),
                    "price_tier_meta": bp.get("price_tier_meta"),
                    "price_transparency": bp.get("price_transparency"),
                    "sales_channels": bp.get("sales_channels"),
                },
                evidence_type="Observation",
                confidence="medium",
                limitations="derived_from_public_bio_posts_and_ocr_only",
                related_competitor=None,
            )
        )

        # Offers log
        for off in me.get("offers_log") or []:
            if not isinstance(off, dict):
                continue
            plat = str(off.get("source_platform") or dna_src)
            lims = []
            if not off.get("published_at"):
                lims.append("published_at=unavailable")
            if off.get("price_egp") is None:
                lims.append("price_egp=unavailable")
            if off.get("archived_price"):
                lims.append("archived_price=True (>12m)")
            items.append(
                _make_item(
                    brand_id=brand_id,
                    source=f"brand_dna.offers_log:{plat}",
                    captured_at=off.get("published_at") or off.get("last_tracked_at") or off.get("first_seen_at") or dna_at,
                    evidence={
                        "offer_id": off.get("offer_id"),
                        "title": off.get("title"),
                        "offer_type": off.get("offer_type"),
                        "price_egp": off.get("price_egp"),
                        "details_components": off.get("details_components"),
                        "engagement": off.get("engagement"),
                        "source_url": off.get("source_url"),
                    },
                    evidence_type="Observation",
                    confidence="low" if off.get("archived_price") else "medium",
                    limitations="; ".join(lims) if lims else "public_offer_snapshot_no_conversion_data",
                    related_competitor=None,
                )
            )

        # Top Reels
        for rl in me.get("top_reels") or []:
            if not isinstance(rl, dict):
                continue
            plat = str(rl.get("platform") or "unknown")
            views = rl.get("views")
            lims = []
            if views is None or views == 0:
                lims.append("views=unavailable")
            if rl.get("gemini_diagnostic") and isinstance(rl.get("gemini_diagnostic"), dict) and not rl["gemini_diagnostic"].get("ok", True):
                lims.append("gemini_analysis_incomplete")
            items.append(
                _make_item(
                    brand_id=brand_id,
                    source=f"brand_dna.top_reels:{plat}",
                    captured_at=dna_at,
                    evidence={
                        "url": rl.get("url"),
                        "views": views,
                        "view_to_follower_pct": rl.get("view_to_follower_pct"),
                        "angle_tag": rl.get("angle_tag"),
                        "spoken_hook": rl.get("spoken_hook"),
                        "visual_hook": rl.get("visual_hook"),
                        "why_it_worked": rl.get("why_it_worked"),
                    },
                    evidence_type="Metric" if isinstance(views, (int, float)) and views > 0 else "Observation",
                    confidence="medium" if isinstance(views, (int, float)) and views > 0 else "low",
                    limitations="; ".join(lims) if lims else "reel_level_snapshot_no_retention_or_ctr_curve",
                    related_competitor=None,
                )
            )

        # Raw audience comments (exclude brand replies)
        for cm in ap.get("raw_comments_sample") or []:
            if isinstance(cm, dict):
                if cm.get("is_brand_reply"):
                    continue
                txt = str(cm.get("text") or "").strip()
                plat = str(cm.get("platform") or "unknown")
                ts = cm.get("timestamp")
                author = cm.get("author")
            else:
                txt = str(cm or "").strip()
                plat = "unknown"
                ts = None
                author = None
            if not txt:
                continue
            lims = ["single_comment_sample_not_generalizable"]
            if not author:
                lims.append("author_unavailable")
            if not ts:
                lims.append("timestamp=unavailable (fallback to synthesized_at)")
            items.append(
                _make_item(
                    brand_id=brand_id,
                    source=f"brand_dna.raw_comments_sample:{plat}",
                    captured_at=ts or dna_at,
                    evidence={"text": txt, "author": author, "platform": plat},
                    evidence_type="Customer Signal",
                    confidence="low",
                    limitations="; ".join(lims),
                    related_competitor=None,
                )
            )

        # Draft marketing_synthesis.consumer_insights (kept clearly labeled as unverified draft)
        syn = ap.get("marketing_synthesis") if isinstance(ap.get("marketing_synthesis"), dict) else {}
        syn_at = syn.get("synthesized_at") or dna_at
        for ci in syn.get("consumer_insights") or []:
            if not isinstance(ci, dict):
                continue
            items.append(
                _make_item(
                    brand_id=brand_id,
                    source=f"brand_dna.marketing_synthesis:{ci.get('source') or 'draft'}",
                    captured_at=syn_at,
                    evidence={
                        "insight": ci.get("insight"),
                        "evidence_quote": ci.get("evidence_quote"),
                        "status": syn.get("status") or "draft_for_client_confirmation",
                    },
                    evidence_type="Customer Signal",
                    confidence="low",
                    limitations="draft_for_client_confirmation (unverified by client)",
                    related_competitor=None,
                )
            )

    # 6. brand_snapshots (latest snapshot summary only to avoid duplicating historical logs)
    if not snap_rows:
        missing_flags.append("brand_snapshots: unavailable (0 rows)")
    else:
        latest_snap = sorted(snap_rows, key=lambda r: str(r.get("captured_at") or ""))[-1]
        pl = latest_snap.get("payload") if isinstance(latest_snap.get("payload"), dict) else {}
        items.append(
            _make_item(
                brand_id=brand_id,
                source="brand_snapshots:latest",
                captured_at=latest_snap.get("captured_at"),
                evidence={
                    "run_number": pl.get("run_number"),
                    "evidence_mode": pl.get("evidence_mode"),
                    "completeness_pct": pl.get("completeness_pct"),
                    "verdict": pl.get("verdict"),
                    "followers_count": latest_snap.get("followers_count"),
                    "active_ads_count": latest_snap.get("active_ads_count"),
                },
                evidence_type="Metric",
                confidence="high",
                limitations=f"snapshot_count={len(snap_rows)}; represents_latest_run_only",
                related_competitor=None,
            )
        )

    # 7. market_events
    if not event_rows:
        missing_flags.append("market_events: 0 events recorded")
    for ev in event_rows:
        items.append(
            _make_item(
                brand_id=brand_id,
                source="market_events",
                captured_at=ev.get("detected_at"),
                evidence={
                    "event_type": ev.get("event_type"),
                    "severity": ev.get("severity"),
                    "title": ev.get("title"),
                    "details": ev.get("details"),
                },
                evidence_type="Observation",
                confidence="high",
                limitations="automated_radar_event_requires_context_review",
                related_competitor=None,
            )
        )

    # 8. client_briefs
    if not brief_rows:
        missing_flags.append("client_briefs: unavailable (no saved brief yet)")
    for br in brief_rows:
        status = str(br.get("brief_status") or "draft_agent1")
        items.append(
            _make_item(
                brand_id=brand_id,
                source="client_briefs",
                captured_at=br.get("updated_at"),
                evidence={
                    "brief_status": status,
                    "brief_data": br.get("brief_data"),
                    "field_statuses": br.get("field_statuses"),
                },
                evidence_type="Observation",
                confidence="high" if status == "confirmed_agent2" else "medium",
                limitations="client_input_unconfirmed" if status != "confirmed_agent2" else "confirmed_with_client",
                related_competitor=None,
            )
        )

    # 9. Same-macro-sector peer benchmarks (separates exact_category vs same_macro_sector and local_battlefield vs inspiration_lab)
    social_totals = _index_social_totals(tables_data.get("social_metrics") or [])
    ads_count_by_brand: dict[str, int] = {}
    for ad in tables_data.get("meta_ads") or []:
        if ad.get("is_active"):
            bid = str(ad.get("brand_id") or "")
            ads_count_by_brand[bid] = ads_count_by_brand.get(bid, 0) + 1
    maps_rating_by_brand: dict[str, float | None] = {}
    for gm in tables_data.get("google_maps_data") or []:
        bid = str(gm.get("brand_id") or "")
        if bid not in maps_rating_by_brand:
            maps_rating_by_brand[bid] = gm.get("rating")

    peer_rows: list[tuple[dict[str, Any], str, bool, str]] = []
    for b in tables_data.get("brands") or []:
        if str(b.get("id") or "") == brand_id:
            continue
        p_macro, p_mapped = resolve_macro_sector(b.get("category"))
        if p_macro != brand_macro_sector:
            continue
        match_type = "exact_category" if b.get("category") == brand_cat else "same_macro_sector"
        peer_rows.append((b, p_macro, p_mapped, match_type))

    for peer, p_macro, p_mapped, match_type in peer_rows:
        pid = str(peer.get("id") or "")
        pcat = peer.get("category")
        pgov = peer.get("governorate")
        prole = peer.get("market_role") or (
            "local_battlefield" if str(pgov or "").strip().lower() == "ismailia" else "inspiration_lab"
        )
        st = social_totals.get(pid) or {"total_followers": 0, "platforms": {}, "latest_captured_at": None}
        lim_parts = [
            "inspiration_lab_reference_not_local_competitor"
            if prole != "local_battlefield"
            else "public_benchmark_only_no_revenue_or_footfall_data"
        ]
        if match_type == "same_macro_sector":
            lim_parts.append("same_macro_sector_not_exact_category (verify buying-situation overlap)")
        if not p_mapped:
            lim_parts.append("macro_sector_fallback_to_original_category")
        items.append(
            _make_item(
                brand_id=brand_id,
                source=f"peer_benchmark:{prole}",
                captured_at=st.get("latest_captured_at") or peer.get("last_updated"),
                evidence={
                    "total_followers": st.get("total_followers"),
                    "platforms": st.get("platforms"),
                    "active_ads_count": ads_count_by_brand.get(pid, 0),
                    "google_rating": maps_rating_by_brand.get(pid),
                    "price_tier": peer.get("price_tier"),
                },
                evidence_type="Metric",
                confidence="high" if st.get("total_followers", 0) > 0 else "low",
                limitations="; ".join(lim_parts),
                related_competitor={
                    "brand_id": pid,
                    "brand_name": peer.get("brand_name"),
                    "market_role": prole,
                    "governorate": pgov,
                    "category": pcat,
                    "macro_sector": p_macro,
                    "peer_match_type": match_type,
                },
            )
        )

    counts = {et: 0 for et in VALID_EVIDENCE_TYPES}
    for it in items:
        counts[it["evidence_type"]] += 1

    # Break down Customer Signal by source so raw VoC is never conflated with drafts or brand content
    raw_comments_total = 0
    raw_comment_texts_norm: set[str] = set()
    maps_reviews_total = 0
    syn_drafts_total = 0
    syn_from_audience = 0
    syn_from_brand_content = 0
    syn_other = 0

    _audience_markers = ("تعليقات", "مراجعات", "خرائط", "comment", "review")
    _brand_content_markers = ("إعلان", "عروض", "ريلز", "بوست", "منشورات", "منشور", "meta", "tiktok", "reel")

    for it in items:
        if it["evidence_type"] != "Customer Signal":
            continue
        src = str(it.get("source") or "")
        if src.startswith("brand_dna.raw_comments_sample:"):
            raw_comments_total += 1
            norm_txt = " ".join(str((it.get("evidence") or {}).get("text") or "").lower().split())
            if norm_txt:
                raw_comment_texts_norm.add(norm_txt)
        elif src == "google_maps_data.recent_reviews":
            maps_reviews_total += 1
        elif src.startswith("brand_dna.marketing_synthesis:"):
            syn_drafts_total += 1
            src_detail = src.split(":", 1)[1].lower()
            is_aud = any(k in src_detail for k in _audience_markers)
            is_brand = any(k in src_detail for k in _brand_content_markers)
            if is_aud and not is_brand:
                syn_from_audience += 1
            elif is_brand and not is_aud:
                syn_from_brand_content += 1
            else:
                syn_other += 1

    raw_comments_unique = len(raw_comment_texts_norm)
    effective_raw_voc_unique = raw_comments_unique + maps_reviews_total

    customer_signal_breakdown = {
        "raw_comments_total": raw_comments_total,
        "raw_comments_unique": raw_comments_unique,
        "maps_reviews_total": maps_reviews_total,
        "effective_raw_voc_unique": effective_raw_voc_unique,
        "marketing_synthesis_drafts_total": syn_drafts_total,
        "marketing_synthesis_from_audience": syn_from_audience,
        "marketing_synthesis_from_brand_content": syn_from_brand_content,
        "marketing_synthesis_other": syn_other,
        "meets_min_5_voc_threshold": effective_raw_voc_unique >= 5,
    }

    # Deduplicate missing flags while preserving order
    dedup_missing = list(dict.fromkeys(missing_flags))

    return {
        "contract_version": CONTRACT_VERSION,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "legacy_bridge_preserved": True,
        "brand": {
            "brand_id": brand_id,
            "brand_name": brand_row.get("brand_name"),
            "category": brand_cat,
            "macro_sector": brand_macro_sector,
            "macro_sector_mapped": brand_macro_mapped,
            "sub_category": brand_row.get("sub_category"),
            "governorate": brand_gov,
            "market_role": brand_role,
            "price_tier": brand_row.get("price_tier"),
            "human_verified": brand_row.get("human_verified"),
        },
        "tables_queried": list(AGENT1_TABLES),
        "missing_data_flags": dedup_missing,
        "summary": {
            "total_items": len(items),
            "by_evidence_type": counts,
            "customer_signal_breakdown": customer_signal_breakdown,
            "peer_competitors_count": len(peer_rows),
            "local_battlefield_peers": sum(
                1 for p, _, _, _ in peer_rows if (p.get("market_role") or "") == "local_battlefield"
            ),
            "inspiration_lab_peers": sum(
                1 for p, _, _, _ in peer_rows if (p.get("market_role") or "") != "local_battlefield"
            ),
            "exact_category_peers": sum(1 for _, _, _, mt in peer_rows if mt == "exact_category"),
            "same_macro_sector_peers": sum(1 for _, _, _, mt in peer_rows if mt == "same_macro_sector"),
        },
        "evidence_items": items,
    }


def _select_diverse_sample(items: list[dict[str, Any]], limit: int) -> list[dict[str, Any]]:
    """Pick a representative sample covering Metric, Observation, Customer Signal, and related_competitor."""
    picked: list[dict[str, Any]] = []
    seen_ids: set[int] = set()

    def _add_first(predicate) -> None:
        for idx, it in enumerate(items):
            if idx not in seen_ids and predicate(it):
                picked.append(it)
                seen_ids.add(idx)
                return

    _add_first(lambda x: x["evidence_type"] == "Metric" and x["related_competitor"] is None)
    _add_first(lambda x: x["source"].startswith("meta_ads"))
    _add_first(lambda x: x["source"].startswith("menu_items"))
    _add_first(lambda x: x["evidence_type"] == "Customer Signal" and x["source"].startswith("brand_dna.raw_comments"))
    _add_first(lambda x: x["related_competitor"] is not None and x["related_competitor"].get("market_role") == "local_battlefield")
    _add_first(lambda x: x["related_competitor"] is not None and x["related_competitor"].get("market_role") != "local_battlefield")

    for idx, it in enumerate(items):
        if len(picked) >= limit:
            break
        if idx not in seen_ids:
            picked.append(it)
            seen_ids.add(idx)
    return picked[:limit]


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Read-only Agent 1 -> Agent 2 Evidence Package adapter (v1.0.0)")
    parser.add_argument("--brand", required=True, help="Brand name substring or UUID")
    parser.add_argument("--sample", type=int, default=0, help="If > 0, return a diverse sample of N evidence items")
    parser.add_argument("--out", default="", help="Optional path to write JSON output")
    args = parser.parse_args()

    tables_data = fetch_all_tables_readonly()
    brand_row = _resolve_brand_row(tables_data.get("brands") or [], args.brand)
    pkg = build_evidence_package(brand_row, tables_data)

    # Validate exact 8-key schema invariant on EVERY item
    for idx, item in enumerate(pkg["evidence_items"]):
        if tuple(item.keys()) != REQUIRED_ITEM_KEYS:
            raise AssertionError(f"Item {idx} violates 8-field contract: {list(item.keys())}")

    if args.sample and args.sample > 0:
        pkg["sample_only"] = True
        pkg["evidence_items"] = _select_diverse_sample(pkg["evidence_items"], args.sample)

    rendered = json.dumps(pkg, ensure_ascii=False, indent=2)
    if args.out:
        Path(args.out).write_text(rendered, encoding="utf-8")
    else:
        print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
