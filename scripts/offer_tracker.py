"""Offer & Price Tracker (T21) for Power of Now OS — 100% Evidence-Based."""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Any

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

_OFFER_KEYWORDS = (
    "عرض",
    "عروض",
    "خصم",
    "تخفيض",
    "تصفية",
    "تصفيات",
    "اوفر",
    "أوفر",
    "بوكس",
    "كومبو",
    "باقة",
    "وجبة",
    "مجاني",
    "مجاناً",
    "مجانا",
    "هدية",
    "توصيل مجاني",
    "1+1",
    "2+1",
    "offer",
    "discount",
    "sale",
    "deal",
    "combo",
    "bundle",
    "free delivery",
    "free shipping",
    "buy 1 get 1",
    "bogo",
)

_PRICE_RE = re.compile(
    r"(?:بـ?\s*(\d{2,5})(?=\s*(?:جنيه|جنية|ج\.?م|ج(?![\u0600-\u06FF])|egp|le\b|بس\b|فقط\b)))"
    r"|(?:(\d{2,5})\s*(?:جنيه|جنية|ج\.?م|ج(?![\u0600-\u06FF])|egp|le\b))"
    r"|(?:(?:\bسعر\b|\bالسعر\b|\bprice\b)\s*[:\-]?\s*(\d{2,5}))",
    re.IGNORECASE,
)

_COMMENT_NOISE_RE = re.compile(
    r"(?:\bReply\b\s*$|·\s*(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+\d+|\b\d+[wdhm]\b.*\bReply\b|\bرد\b\s*$)",
    re.IGNORECASE,
)

_PRICE_WITH_UNIT_BEFORE_B_RE = re.compile(
    r"(?:قطع|قطعة|ساندوتش|ساندوتشات|وجبة|وجبات|بوكس|كومبو|منتج|برجر|بيتزا).{0,24}?ب\s*(\d{2,5})",
    re.IGNORECASE,
)

_DISCOUNT_PCT_RE = re.compile(
    r"(?:خصم|تخفيض|off|sale|discount)\s*[:\-]?\s*(\d{1,2})\s*%|(\d{1,2})\s*%\s*(?:خصم|تخفيض|off|discount)",
    re.IGNORECASE,
)


def _normalize_digits(text: str) -> str:
    return (text or "").translate(_AR_DIGITS)


def _norm_key(text: str) -> str:
    return re.sub(r"[^\w\u0600-\u06FF]+", " ", _normalize_digits(text).lower()).strip()


def _clean_positive_int(val: Any) -> int | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        iv = int(val)
        return iv if iv > 0 else None
    return None


def _clean_non_negative_int(val: Any) -> int | None:
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        iv = int(val)
        return iv if iv >= 0 else None
    return None


def extract_prices_egp(text: str) -> list[int]:
    """Extract deduplicated EGP prices (10..99999) from Arabic/English text."""
    norm = _normalize_digits(text)
    found: list[int] = []
    seen: set[int] = set()
    for m in _PRICE_RE.finditer(norm):
        raw = m.group(1) or m.group(2) or m.group(3)
        if not raw:
            continue
        val = int(raw)
        if 10 <= val <= 99999 and val not in seen:
            seen.add(val)
            found.append(val)
    for m in _PRICE_WITH_UNIT_BEFORE_B_RE.finditer(norm):
        val = int(m.group(1))
        if 10 <= val <= 99999 and val not in seen:
            seen.add(val)
            found.append(val)
    return found


def extract_discount_pct(text: str) -> int | None:
    """Extract discount percentage (1..90%) when explicitly stated."""
    norm = _normalize_digits(text)
    m = _DISCOUNT_PCT_RE.search(norm)
    if not m:
        return None
    val = int(m.group(1) or m.group(2))
    return val if 1 <= val <= 90 else None


def classify_offer_type(text: str, prices: list[int], discount_pct: int | None) -> str:
    low = _normalize_digits(text).lower()
    if any(k in low for k in ("بوكس", "كومبو", "باقة", "combo", "bundle", "قطع", "قطعة", "1+1", "2+1", "bogo")):
        return "باقة / كومبو"
    if discount_pct is not None or any(k in low for k in ("خصم", "تخفيض", "discount", "sale", "%")):
        return "خصم نسبة"
    if any(k in low for k in ("توصيل مجاني", "شحن مجاني", "free delivery", "free shipping", "هدية", "مجاناً", "مجانا")):
        return "عرض توصيل / هدية"
    if prices:
        return "سعر مباشر"
    return "عرض ترويجي"


def _make_offer_id(brand_name: str, source_url: str, title: str, price_egp: int | None) -> str:
    seed = f"{_norm_key(brand_name)}|{(source_url or '').strip().lower()}|{_norm_key(title)[:80]}|{price_egp or ''}"
    digest = hashlib.md5(seed.encode("utf-8")).hexdigest()[:8].upper()
    return f"OFF-{digest}"


def _is_published_stale(published_at: str | None, max_age_days: int = 365) -> bool:
    if not published_at:
        return False
    try:
        dt = datetime.fromisoformat(str(published_at).replace("Z", "+00:00"))
        if not dt.tzinfo:
            dt = dt.replace(tzinfo=timezone.utc)
        return (datetime.now(timezone.utc) - dt).total_seconds() / 86400.0 > max_age_days
    except ValueError:
        ym = re.search(r"\b(20\d{2})\b", str(published_at))
        if ym:
            return (datetime.now(timezone.utc).year - int(ym.group(1))) > 1
        return False


def _build_offer_record(
    *,
    brand_name: str,
    text: str,
    source_platform: str,
    source_url: str,
    published_at: str | None = None,
    archived_price: bool | None = None,
    engagement: dict[str, Any] | None = None,
    now_iso: str,
) -> dict[str, Any] | None:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if len(cleaned) < 8:
        return None
    if _COMMENT_NOISE_RE.search(cleaned):
        return None

    low = _normalize_digits(cleaned).lower()
    low_no_tags = re.sub(r"#\S+", " ", low)
    prices = extract_prices_egp(cleaned)
    discount_pct = extract_discount_pct(low_no_tags)
    has_keyword = any(kw in low_no_tags for kw in _OFFER_KEYWORDS)

    # Strict evidence gate: must have an explicit offer keyword in BODY (not hashtag-only), discount %, or explicit EGP price
    if not has_keyword and not prices and discount_pct is None:
        return None

    # Build crisp title from first substantive line or sentence
    first_seg = re.split(r"[\n|.!؟]", cleaned)[0].strip()
    title = (first_seg if len(first_seg) >= 10 else cleaned)[:110].strip()
    price_egp = prices[0] if prices else None
    offer_type = classify_offer_type(cleaned, prices, discount_pct)
    eng = engagement or {}

    return {
        "offer_id": _make_offer_id(brand_name, source_url, title, price_egp),
        "title": title,
        "details_components": cleaned[:320],
        "price_egp": price_egp,
        "all_prices_egp": prices[:6],
        "discount_pct": discount_pct,
        "offer_type": offer_type,
        "published_at": published_at,
        "archived_price": bool(archived_price) if archived_price is not None else _is_published_stale(published_at),
        "source_platform": source_platform,
        "source_url": source_url or None,
        "engagement": {
            "likes": _clean_non_negative_int(eng.get("likes")),
            "comments": _clean_non_negative_int(eng.get("comments")),
            "shares": _clean_non_negative_int(eng.get("shares")),
            "views": _clean_positive_int(eng.get("views")),
        },
        "first_seen_at": now_iso,
        "last_tracked_at": now_iso,
    }


def extract_offers_from_scrape(scrape_result: dict[str, Any], brand_name: str = "") -> list[dict[str, Any]]:
    """Scan scraped posts, reels, transcripts, and Vision items to build structured Offer Tracker records."""
    now_iso = datetime.now(timezone.utc).isoformat()
    b_name = brand_name or str(scrape_result.get("brand_name") or "")
    candidates: list[dict[str, Any]] = []

    def _add(rec: dict[str, Any] | None) -> None:
        if rec:
            candidates.append(rec)

    # 1. Posts (FB GraphQL / DOM fallback)
    for post in (scrape_result.get("posts") or []) + (scrape_result.get("dom_posts") or []):
        if not isinstance(post, dict):
            continue
        _add(_build_offer_record(
            brand_name=b_name,
            text=str(post.get("caption") or ""),
            source_platform=str(post.get("platform") or scrape_result.get("platform") or "Facebook"),
            source_url=str(post.get("url") or ""),
            published_at=post.get("timestamp"),
            engagement={
                "likes": post.get("likes"),
                "comments": post.get("comments_count"),
                "shares": post.get("shares"),
                "views": post.get("views"),
            },
            now_iso=now_iso,
        ))

    # 2. Instagram posts & reels
    ig = scrape_result.get("instagram") or {}
    for item in (ig.get("posts") or []) + (ig.get("reels") or []):
        if not isinstance(item, dict):
            continue
        _add(_build_offer_record(
            brand_name=b_name,
            text=str(item.get("caption") or item.get("label") or ""),
            source_platform="Instagram",
            source_url=str(item.get("url") or ""),
            published_at=item.get("timestamp"),
            engagement={
                "likes": item.get("likes"),
                "comments": item.get("comments_count"),
                "shares": item.get("shares"),
                "views": item.get("views"),
            },
            now_iso=now_iso,
        ))

    # 3. Facebook reels + analyzed top reels (include transcript / spoken_hook)
    for item in (scrape_result.get("reels") or []) + (scrape_result.get("analyzed_top_reels") or []):
        if not isinstance(item, dict):
            continue
        text_blob = " | ".join(
            p for p in (
                str(item.get("caption") or ""),
                str(item.get("spoken_hook") or ""),
                str(item.get("label") or ""),
            ) if p.strip()
        )
        _add(_build_offer_record(
            brand_name=b_name,
            text=text_blob,
            source_platform=str(item.get("platform") or "Facebook"),
            source_url=str(item.get("url") or ""),
            published_at=item.get("timestamp"),
            engagement={
                "likes": item.get("likes"),
                "comments": item.get("comments_count"),
                "shares": item.get("shares"),
                "views": item.get("views"),
            },
            now_iso=now_iso,
        ))

    # 4. Vision extracted offer mechanics & pricing
    vision = scrape_result.get("vision") or {}
    for mech in vision.get("active_offer_mechanics") or []:
        if isinstance(mech, str) and mech.strip():
            _add(_build_offer_record(
                brand_name=b_name,
                text=mech,
                source_platform="Vision",
                source_url=str(scrape_result.get("url") or ""),
                published_at=None,
                engagement={},
                now_iso=now_iso,
            ))
    for pr in vision.get("core_products_pricing") or []:
        if isinstance(pr, dict):
            p_txt = " — ".join(str(v) for v in (pr.get("item"), pr.get("price")) if v)
        else:
            p_txt = str(pr or "")
        if p_txt.strip():
            _add(_build_offer_record(
                brand_name=b_name,
                text=p_txt,
                source_platform="Vision",
                source_url=str(scrape_result.get("url") or ""),
                published_at=None,
                engagement={},
                now_iso=now_iso,
            ))

    # 5. Meta Ads (including Vision OCR offer_details)
    meta_ads = (scrape_result.get("meta_ads") or {}).get("ads") or []
    for ad in meta_ads:
        if not isinstance(ad, dict):
            continue
        od = ad.get("offer_details") if isinstance(ad.get("offer_details"), dict) else {}
        parts = [
            str(od.get("offer_title") or ""),
            str(od.get("items_components") or ""),
            f"{od['price_egp']} جنيه" if od.get("price_egp") else "",
            f"خصم {od['discount_pct']}%" if od.get("discount_pct") else "",
            str(od.get("conditions") or ""),
            str(od.get("printed_text") or ""),
            str(ad.get("target_offer") or ""),
            str(ad.get("headline") or ""),
            str(ad.get("ad_text") or ""),
        ]
        ad_blob = " | ".join(p.strip() for p in parts if p and p.strip())
        if ad_blob:
            _add(_build_offer_record(
                brand_name=b_name,
                text=ad_blob,
                source_platform="Meta Ad",
                source_url=str(ad.get("ad_library_url") or ""),
                published_at=ad.get("started_at"),
                engagement={},
                now_iso=now_iso,
            ))

    # 6. TikTok Videos (full stats & captions)
    tt_videos = (scrape_result.get("tiktok") or {}).get("videos") or []
    for vid in tt_videos:
        if not isinstance(vid, dict):
            continue
        tt_blob = " | ".join(p for p in (str(vid.get("caption") or ""), str(vid.get("label") or "")) if p.strip())
        if tt_blob:
            _add(_build_offer_record(
                brand_name=b_name,
                text=tt_blob,
                source_platform="TikTok",
                source_url=str(vid.get("url") or ""),
                published_at=vid.get("timestamp"),
                engagement={
                    "likes": vid.get("likes"),
                    "comments": vid.get("comments_count"),
                    "shares": vid.get("shares"),
                    "views": vid.get("views"),
                },
                now_iso=now_iso,
            ))

    # 7. Active Investigator v1.5 — Carousel / Album / Menu Graphic Mining
    inv = scrape_result.get("active_investigator") or {}
    for g_idx, g_off in enumerate(inv.get("offers") or [], start=1):
        if not isinstance(g_off, dict):
            continue
        otitle = str(g_off.get("title") or "").strip()
        ocomp = str(g_off.get("components") or "").strip()
        oprice = g_off.get("price_egp")
        orig_p = g_off.get("original_price_egp")
        cond = str(g_off.get("conditions") or "").strip()
        price_seg = f"{int(oprice)} جنيه" if isinstance(oprice, (int, float)) and int(oprice) > 0 else ""
        orig_seg = f"بدل {int(orig_p)} جنيه" if isinstance(orig_p, (int, float)) and int(orig_p) > 0 else ""
        blob = " | ".join(s for s in (otitle, ocomp, price_seg, orig_seg, cond) if s)
        norm_slug = re.sub(r"[^\w\u0600-\u06FF]+", "_", (otitle or blob[:36]).lower()).strip("_")
        src_u = str(g_off.get("source_url") or f"{scrape_result.get('url') or ''}#graphic_{norm_slug}_{oprice or g_idx}")
        rec = _build_offer_record(
            brand_name=b_name,
            text=blob,
            source_platform="Album Vision",
            source_url=f"{src_u}#{norm_slug}_{oprice or 0}",
            published_at=g_off.get("published_at"),
            archived_price=bool(g_off.get("archived_price")),
            engagement={},
            now_iso=now_iso,
        )
        if rec:
            if otitle:
                rec["title"] = otitle[:110]
            _add(rec)

    # 8. Active Investigator v1.5 — Official Brand Reply Price Signals
    rep_sig = scrape_result.get("reply_signals") or {}
    for r_idx, r_off in enumerate(rep_sig.get("brand_replies_with_prices") or [], start=1):
        if not isinstance(r_off, dict):
            continue
        inq = str(r_off.get("inquiry") or "").strip()
        rep_txt = str(r_off.get("reply_text") or "").strip()
        blob = f"{inq} — {rep_txt}" if inq else rep_txt
        _add(_build_offer_record(
            brand_name=b_name,
            text=blob,
            source_platform="Brand Reply",
            source_url=f"{scrape_result.get('url') or ''}#reply_{r_idx}",
            published_at=r_off.get("timestamp"),
            engagement={},
            now_iso=now_iso,
        ))

    # Deduplicate by offer_id using non-destructive merge
    return merge_offers_log([], candidates)


def merge_offers_log(
    existing: list[dict[str, Any]],
    incoming: list[dict[str, Any]],
    cap: int = 35,
) -> list[dict[str, Any]]:
    """Merge Offer Tracker entries by offer_id without losing history or higher observed engagement."""
    by_id: dict[str, dict[str, Any]] = {}
    order: list[str] = []

    for row in existing or []:
        if not isinstance(row, dict) or not row.get("offer_id"):
            continue
        oid = str(row["offer_id"])
        by_id[oid] = dict(row)
        by_id[oid]["engagement"] = dict(row.get("engagement") or {})
        if oid not in order:
            order.append(oid)

    for row in incoming or []:
        if not isinstance(row, dict) or not row.get("offer_id"):
            continue
        oid = str(row["offer_id"])
        if oid not in by_id:
            copied = dict(row)
            copied["engagement"] = dict(row.get("engagement") or {})
            by_id[oid] = copied
            order.append(oid)
            continue

        cur = by_id[oid]
        # Preserve original first_seen_at; always update last_tracked_at
        if row.get("last_tracked_at"):
            cur["last_tracked_at"] = row["last_tracked_at"]
        # Fill missing descriptive fields non-destructively
        for k in ("price_egp", "discount_pct", "published_at", "source_url", "details_components", "offer_type"):
            if cur.get(k) in (None, "", []) and row.get(k) not in (None, "", []):
                cur[k] = row[k]
        if row.get("archived_price"):
            cur["archived_price"] = True
        if row.get("all_prices_egp"):
            merged_p = list(dict.fromkeys(list(cur.get("all_prices_egp") or []) + list(row.get("all_prices_egp") or [])))
            cur["all_prices_egp"] = merged_p[:6]
        # Update engagement metrics keeping higher/latest non-null observed value
        cur_eng = cur.setdefault("engagement", {})
        new_eng = row.get("engagement") or {}
        for mk in ("likes", "comments", "shares", "views"):
            nv = new_eng.get(mk)
            cv = cur_eng.get(mk)
            if isinstance(nv, (int, float)):
                if mk == "views" and nv <= 0:
                    continue
                if cv is None or int(nv) >= int(cv):
                    cur_eng[mk] = int(nv)

    merged = [by_id[oid] for oid in order]
    # Sort newest published/tracked first, then highest views/likes
    merged.sort(
        key=lambda o: (
            str(o.get("published_at") or o.get("last_tracked_at") or ""),
            int((o.get("engagement") or {}).get("views") or 0),
            int((o.get("engagement") or {}).get("likes") or 0),
        ),
        reverse=True,
    )
    return merged[:cap]
