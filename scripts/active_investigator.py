"""Active Investigator Engine (v1.5) for Power of Now OS — Agent 1.

Closes the Auto-Only visual/archive intelligence gap via 5 targeted rules:
1. Carousel & Album Expansion (opens multi-photo `set=pcb.` posts & offer carousels at full resolution)
2. Targeted Discovery Pass (Pinned Post priority + in-page `/profile/<id>/search/?q=...` for menu/offers + `/photos`)
3. Cross-Signal Graphic Mining (unified single-pass Gemini Flash-Lite schema: offers, menu_items, phone_numbers, branches, delivery_platforms + auto `public` price_transparency)
4. Reply-Signal Check (inspects official brand replies under price/menu inquiries for numeric prices, menu links, or attached images)
5. Triage + Staleness Guardrail (hard cap <= 12 additional high-signal images [<= 14 total with header]; mandatory `published_at` extraction and `archived_price=True` flag when > 12 months old)
"""

from __future__ import annotations

import base64
import hashlib
import re
import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote

from gemini_client import call_gemini_json, compress_image_to_jpeg, load_gemini_api_key

MAX_INVESTIGATOR_IMAGES = 12  # + header/feed keeps total Vision images strictly within 12-15 cap
STALE_THRESHOLD_DAYS = 365

_AR_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")

_HIGH_SIGNAL_CAPTION_RE = re.compile(
    r"(?:عرض|عروض|منيو|قائمة|أسعار|اسعار|سعر|خصم|توصيل|دليفري|قنبلة|بوكس|وجبة|كومبو|menu|offer|offers|deals?|price|delivery)",
    re.IGNORECASE,
)

_NUMERIC_PRICE_IN_TEXT_RE = re.compile(
    r"(?:\d{2,5}\s*(?:جنيه|جنية|ج\.?م|ج(?![\u0600-\u06FF])|egp|le\b|l\.e))",
    re.IGNORECASE,
)

_INQUIRY_COMMENT_RE = re.compile(
    r"(?:بكام|السعر|سعره|سعرها|اسعار|أسعار|منيو|المنيو|قائمة|تفاصيل|عروض|دليفري|توصيل|menu|how much|price)",
    re.IGNORECASE,
)

_URL_IN_TEXT_RE = re.compile(r"https?://[^\s<>\"')]+", re.IGNORECASE)

_CREATION_TIME_RE = re.compile(
    r'"(?:creation_time|publish_time|created_time)"\s*:\s*(\d{9,11})'
)


def _norm_digits(text: str) -> str:
    return (text or "").translate(_AR_DIGITS)


def extract_fbid_from_url(url: str) -> str | None:
    if not url:
        return None
    m = re.search(r"(?:fbid=|/photos/[^/]+/)(\d{8,24})", url)
    return m.group(1) if m else None


def extract_pcb_set_from_url(url: str) -> str | None:
    if not url:
        return None
    m = re.search(r"set=(pcb\.\d{8,24})", url)
    return m.group(1) if m else None


def parse_timestamp_and_staleness(
    raw_ts: str | int | float | None,
    now_dt: datetime | None = None,
) -> tuple[str | None, bool]:
    """Normalize epoch/ISO/date text into (iso_timestamp, is_archived_over_12_months)."""
    ref = now_dt or datetime.now(timezone.utc)
    if raw_ts is None or raw_ts == "":
        return None, False

    dt: datetime | None = None
    if isinstance(raw_ts, (int, float)) and raw_ts > 900_000_000:
        try:
            dt = datetime.fromtimestamp(int(raw_ts), tz=timezone.utc)
        except (ValueError, OSError):
            dt = None
    elif isinstance(raw_ts, str):
        s = _norm_digits(raw_ts).strip()
        if re.fullmatch(r"\d{9,11}", s):
            try:
                dt = datetime.fromtimestamp(int(s), tz=timezone.utc)
            except (ValueError, OSError):
                dt = None
        else:
            try:
                iso_cand = s.replace("Z", "+00:00")
                parsed = datetime.fromisoformat(iso_cand)
                dt = parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)
            except ValueError:
                # Check explicit 4-digit year in string (e.g. "Dec 31, 2020" or "2021")
                ym = re.search(r"\b(20\d{2})\b", s)
                if ym:
                    yr = int(ym.group(1))
                    dt = datetime(yr, 6, 15, tzinfo=timezone.utc)

    if not dt:
        return None, False

    # Reject bogus future timestamps (> 7 days ahead of ref)
    if (dt - ref).days > 7:
        return None, False

    age_days = (ref - dt).total_seconds() / 86400.0
    is_archived = age_days > STALE_THRESHOLD_DAYS
    return dt.isoformat(), is_archived


def extract_best_timestamp_from_html(html: str, now_dt: datetime | None = None) -> str | None:
    """Extract the primary post creation_time from Facebook photo/post SSR HTML."""
    if not html:
        return None
    ref = now_dt or datetime.now(timezone.utc)
    min_valid_epoch = 1_200_000_000  # 2008+
    max_valid_epoch = int(ref.timestamp()) + 86400 * 3
    epochs: list[int] = []
    for m in _CREATION_TIME_RE.finditer(html):
        try:
            ep = int(m.group(1))
            if min_valid_epoch <= ep <= max_valid_epoch:
                epochs.append(ep)
        except ValueError:
            continue
    if not epochs:
        return None
    # The first creation_time in a Facebook photo viewer payload belongs to the viewed photo/post
    iso_str, _ = parse_timestamp_and_staleness(epochs[0], now_dt=ref)
    return iso_str


def discover_fb_profile_search_id(page: Any, html_hint: str = "") -> str | None:
    """Extract the numeric `1000...` / `615...` Facebook profile ID required by `/profile/<id>/search/`."""
    blobs = [html_hint]
    try:
        blobs.append(page.content() or "")
    except Exception:
        pass
    combined = "\n".join(b for b in blobs if b)
    patterns = (
        r"set=pb\.(\d{8,20})\.",
        r'"profile_id"\s*:\s*"?(\d{8,20})"?',
        r'"pageID"\s*:\s*"?(\d{8,20})"?',
        r"id=(\d{10,20})&(?:amp;)?sk=menu",
    )
    candidates: list[str] = []
    for pat in patterns:
        for m in re.finditer(pat, combined):
            cid = m.group(1)
            if cid not in candidates:
                candidates.append(cid)
    # Prefer 1000... / 615... profile IDs first because `/profile/<id>/search/` routes on profile_id
    preferred = [c for c in candidates if c.startswith(("1000", "615"))]
    return preferred[0] if preferred else (candidates[0] if candidates else None)


def inspect_reply_signals(
    comments: list[dict[str, Any]],
    brand_name: str,
    phone_extractor: Any,
) -> dict[str, Any]:
    """Rule 4: Inspect official brand replies near customer price/menu inquiries for prices & menu links."""
    inquiries_count = 0
    reply_prices_offers: list[dict[str, Any]] = []
    menu_links: list[str] = []
    reply_phones: list[str] = []

    for idx, c in enumerate(comments or []):
        if not isinstance(c, dict):
            continue
        txt = str(c.get("text") or "").strip()
        is_brand = bool(c.get("is_brand_reply"))
        if not is_brand and _INQUIRY_COMMENT_RE.search(_norm_digits(txt)):
            inquiries_count += 1

        if is_brand:
            norm_txt = _norm_digits(txt)
            # Extract phones in brand replies
            for ph in (phone_extractor(norm_txt) or []):
                if ph not in reply_phones:
                    reply_phones.append(ph)
            # Extract menu/order links in brand replies
            for u in _URL_IN_TEXT_RE.findall(txt):
                clean_u = u.rstrip(".,;)")
                if clean_u not in menu_links:
                    menu_links.append(clean_u)
            # Extract explicit prices in brand replies (attach preceding inquiry context if available)
            if _NUMERIC_PRICE_IN_TEXT_RE.search(norm_txt):
                prev_q = ""
                if idx > 0 and not comments[idx - 1].get("is_brand_reply"):
                    prev_q = str(comments[idx - 1].get("text") or "")[:80]
                reply_prices_offers.append({
                    "inquiry": prev_q or None,
                    "reply_text": txt[:240],
                    "timestamp": c.get("timestamp"),
                })

    return {
        "inquiries_detected": inquiries_count,
        "brand_replies_with_prices": reply_prices_offers,
        "menu_links_in_replies": menu_links,
        "phones_in_replies": reply_phones,
    }


def _scan_feed_candidates_on_page(page: Any) -> dict[str, Any]:
    """Scan currently loaded feed DOM for Pinned posts, multi-photo Carousels, high-signal posts, and reply images."""
    try:
        return page.evaluate(
            """() => {
                const albums = [];
                const replyImages = [];
                const seenNodes = new Set();

                // 1. Reply-attached images (e.g. menu image posted inside a comment/reply)
                document.querySelectorAll(
                    "div[role='article'][aria-label*='Reply' i], div[role='article'][aria-label*='رد'], " +
                    "div[role='article'][aria-label*='Comment' i], div[role='article'][aria-label*='تعليق']"
                ).forEach(cn => {
                    const aria = (cn.getAttribute('aria-label') || '');
                    const txt = (cn.innerText || '').slice(0, 200);
                    const hasAuthor = /(?:^|\\n)\\s*(?:Author|المؤلف)\\s*(?:\\n|$)/i.test(txt) || /reply|رد/i.test(aria);
                    if (!hasAuthor) return;
                    cn.querySelectorAll("img[src*='scontent']").forEach(im => {
                        if ((im.naturalWidth >= 220 || im.width >= 150) && im.naturalHeight >= 150) {
                            replyImages.push({ src: im.src, context: txt.replace(/\\n+/g, ' ').slice(0, 120) });
                        }
                    });
                });

                // 2. Feed posts (Pinned + Carousels + High-signal single graphic posts)
                const postNodes = [];
                document.querySelectorAll("div[role='feed'] > div, div[aria-posinset], div[role='article']").forEach(n => {
                    const aria = (n.getAttribute('aria-label') || '').toLowerCase();
                    if (/comment|تعليق|reply|رد/.test(aria) || seenNodes.has(n)) return;
                    seenNodes.add(n);
                    postNodes.push(n);
                });

                postNodes.forEach((n, idx) => {
                    const rawText = (n.innerText || '').trim();
                    if (rawText.length < 15) return;
                    const isPinned = /(?:^|\\n|\\s)(?:Pinned|مثبت|منشور مثبت)(?:\\s|\\n|·|$)/i.test(rawText.slice(0, 260));
                    const plusMatch = rawText.match(/\\+(\\d{1,2})\\b/);
                    const extraCount = plusMatch ? parseInt(plusMatch[1], 10) : 0;
                    const photoAnchors = Array.from(n.querySelectorAll("a[href*='/photo']"))
                        .map(a => a.href)
                        .filter(h => h && !h.includes('/photos_'));
                    if (!photoAnchors.length) return;

                    const msgEls = Array.from(n.querySelectorAll("[data-ad-preview='message'], [data-ad-rendering-role='story_message'], div[dir='auto']"));
                    let caption = '';
                    for (const me of msgEls) {
                        if (me.closest("div[role='article'][aria-label*='Comment' i], div[role='article'][aria-label*='تعليق']")) continue;
                        const t = (me.innerText || '').trim();
                        if (t.length > caption.length && t.length < 1200) caption = t;
                    }
                    albums.push({
                        orderIdx: idx,
                        isPinned,
                        extraCount,
                        photoLinks: Array.from(new Set(photoAnchors)).slice(0, 8),
                        caption: caption.slice(0, 450),
                    });
                });

                return { albums: albums.slice(0, 12), replyImages: replyImages.slice(0, 3) };
            }"""
        ) or {"albums": [], "replyImages": []}
    except Exception:
        return {"albums": [], "replyImages": []}


def _fetch_image_bytes(ctx: Any, img_url: str) -> bytes | None:
    """Download full-resolution scontent JPEG/PNG bytes using authenticated browser context."""
    if not img_url or not img_url.startswith("http"):
        return None
    try:
        resp = ctx.request.get(img_url, timeout=15000)
        if not resp.ok:
            return None
        body = resp.body()
        if not body or len(body) < 10_000:
            return None
        return compress_image_to_jpeg(body, max_dim=1440, quality=84)
    except Exception:
        return None


def _expand_photo_viewer_album(
    ctx: Any,
    viewer_page: Any,
    first_photo_url: str,
    max_slides: int,
    source_kind: str,
    priority: int,
    caption_hint: str,
    seen_fbids: set[str],
    seen_hashes: set[str],
    now_dt: datetime,
) -> list[dict[str, Any]]:
    """Open Facebook's photo viewer on `first_photo_url` and step through `Next photo` to collect full-res cards + creation_time."""
    collected: list[dict[str, Any]] = []
    if not first_photo_url or max_slides <= 0:
        return collected

    is_carousel = "set=pcb." in first_photo_url or max_slides > 1
    try:
        viewer_page.goto(first_photo_url, wait_until="domcontentloaded", timeout=22000)
        viewer_page.wait_for_timeout(1900)
        html = ""
        try:
            html = viewer_page.content() or ""
        except Exception:
            html = ""
        published_at = extract_best_timestamp_from_html(html, now_dt=now_dt)
        _, is_archived = parse_timestamp_and_staleness(published_at, now_dt=now_dt)

        visited_urls_in_album: set[str] = set()
        for slide_idx in range(max_slides):
            cur_url = viewer_page.url or first_photo_url
            fbid = extract_fbid_from_url(cur_url) or f"{first_photo_url}#{slide_idx}"
            if slide_idx > 0 and cur_url in visited_urls_in_album:
                break
            visited_urls_in_album.add(cur_url)

            if fbid not in seen_fbids:
                best_src = viewer_page.evaluate(
                    """() => {
                        const imgs = Array.from(document.querySelectorAll("img[src*='scontent']"))
                            .filter(i => (i.naturalWidth >= 360 || i.width >= 300) && (i.naturalHeight >= 300 || i.height >= 260))
                            .sort((a, b) => (b.naturalWidth * b.naturalHeight) - (a.naturalWidth * a.naturalHeight));
                        return imgs.length ? imgs[0].src : null;
                    }"""
                )
                jpeg_bytes = _fetch_image_bytes(ctx, best_src) if best_src else None
                if jpeg_bytes:
                    digest = hashlib.sha256(jpeg_bytes).hexdigest()[:16]
                    if digest not in seen_hashes:
                        seen_hashes.add(digest)
                        seen_fbids.add(fbid)
                        collected.append({
                            "fbid": fbid,
                            "source_url": cur_url.split("&__cft__")[0],
                            "source_kind": source_kind,
                            "priority": priority,
                            "published_at": published_at,
                            "archived_price": is_archived,
                            "caption_hint": caption_hint[:200],
                            "jpeg_bytes": jpeg_bytes,
                        })

            if not is_carousel or slide_idx + 1 >= max_slides:
                break

            clicked_next = False
            for sel in ("[aria-label='Next photo']", "[aria-label*='Next photo' i]", "[aria-label*='الصورة التالية']", "[aria-label*='التالي']"):
                loc = viewer_page.locator(sel)
                if loc.count() > 0:
                    try:
                        loc.first.click(timeout=2000)
                        clicked_next = True
                        break
                    except Exception:
                        continue
            if not clicked_next:
                break
            viewer_page.wait_for_timeout(1100)
    except Exception:
        pass
    return collected


def collect_active_investigator_images(
    ctx: Any,
    main_page: Any,
    primary_url: str,
    max_total_images: int = MAX_INVESTIGATOR_IMAGES,
) -> dict[str, Any]:
    """Execute Rules 1, 2, 4 (image part), and 5 (triage + timestamps) on Facebook."""
    now_dt = datetime.now(timezone.utc)
    seen_fbids: set[str] = set()
    seen_pcb_sets: set[str] = set()
    seen_hashes: set[str] = set()
    candidates: list[dict[str, Any]] = []
    discovery_stats: dict[str, Any] = {
        "pinned_found": False,
        "carousels_expanded": 0,
        "targeted_searches_run": [],
        "menu_post_found": False,
        "reply_images_found": 0,
        "images_collected": 0,
        "archived_images_count": 0,
    }

    # Scan main feed while main_page is still loaded with feed articles
    feed_scan = _scan_feed_candidates_on_page(main_page)
    feed_albums = feed_scan.get("albums") or []
    reply_imgs = feed_scan.get("replyImages") or []

    # Rule 4 (image part): Collect any official brand reply images (e.g. menu in comment reply)
    for r_idx, r_im in enumerate(reply_imgs[:2]):
        jb = _fetch_image_bytes(ctx, r_im.get("src") or "")
        if jb:
            dg = hashlib.sha256(jb).hexdigest()[:16]
            if dg not in seen_hashes:
                seen_hashes.add(dg)
                discovery_stats["reply_images_found"] += 1
                candidates.append({
                    "fbid": f"reply_img_{r_idx}",
                    "source_url": primary_url,
                    "source_kind": "brand_reply_image",
                    "priority": 92,
                    "published_at": now_dt.isoformat(),
                    "archived_price": False,
                    "caption_hint": r_im.get("context") or "Brand reply attachment",
                    "jpeg_bytes": jb,
                })

    # Queue scored feed tasks (Pinned Post + Carousels + Caption-triggered graphic posts)
    album_tasks: list[dict[str, Any]] = []
    for alb in feed_albums:
        links = alb.get("photoLinks") or []
        if not links:
            continue
        first_link = links[0]
        pcb = extract_pcb_set_from_url(first_link)
        if pcb and pcb in seen_pcb_sets:
            continue
        cap = str(alb.get("caption") or "")
        norm_cap = _norm_digits(cap)
        is_pinned = bool(alb.get("isPinned")) or int(alb.get("orderIdx") or 99) == 0
        is_multi = len(links) >= 2 or bool(pcb) or int(alb.get("extraCount") or 0) > 0
        has_signal_kw = bool(_HIGH_SIGNAL_CAPTION_RE.search(norm_cap))
        lacks_numeric_price = not bool(_NUMERIC_PRICE_IN_TEXT_RE.search(norm_cap))

        if not (is_pinned or is_multi or (has_signal_kw and lacks_numeric_price)):
            continue

        if alb.get("isPinned"):
            discovery_stats["pinned_found"] = True

        if pcb:
            seen_pcb_sets.add(pcb)

        prio = 100 if alb.get("isPinned") else (94 if (is_multi and has_signal_kw) else (88 if is_multi else 78))
        slides_wanted = 5 if (is_multi and (alb.get("isPinned") or has_signal_kw)) else (3 if is_multi else 1)
        album_tasks.append({
            "url": first_link,
            "max_slides": slides_wanted,
            "source_kind": "pinned_carousel" if alb.get("isPinned") else ("feed_carousel" if is_multi else "high_signal_post"),
            "priority": prio,
            "caption": cap,
        })

    album_tasks.sort(key=lambda x: x["priority"], reverse=True)

    viewer_page = ctx.new_page()
    try:
        # Execute top feed Pinned/Carousel expansions (reserve at least 5 slots for Targeted Menu Discovery!)
        feed_budget = max(6, max_total_images - 5)
        for task in album_tasks[:3]:
            rem = feed_budget - len(candidates)
            if rem <= 0:
                break
            got = _expand_photo_viewer_album(
                ctx=ctx,
                viewer_page=viewer_page,
                first_photo_url=task["url"],
                max_slides=min(task["max_slides"], rem),
                source_kind=task["source_kind"],
                priority=task["priority"],
                caption_hint=task["caption"],
                seen_fbids=seen_fbids,
                seen_hashes=seen_hashes,
                now_dt=now_dt,
            )
            if got and len(got) > 1:
                discovery_stats["carousels_expanded"] += 1
            candidates.extend(got)

        # Rule 2: Targeted Discovery Pass (`/photos` -> discover `profile_id` -> `/profile/<id>/search/?q=menu|منيو|عروض`)
        clean_base = primary_url.rstrip("/").split("?")[0]
        photos_html = ""
        try:
            viewer_page.goto(f"{clean_base}/photos", wait_until="domcontentloaded", timeout=20000)
            viewer_page.wait_for_timeout(1800)
            photos_html = viewer_page.content() or ""
        except Exception:
            photos_html = ""

        search_profile_id = discover_fb_profile_search_id(main_page, html_hint=photos_html)
        discovery_stats["search_profile_id"] = search_profile_id

        if search_profile_id and len(candidates) < max_total_images:
            # Always search for Menu ("menu" then "منيو"); also search "عروض" if we haven't found >= 4 images yet
            search_queries = ["menu", "منيو"]
            if len(candidates) < 4:
                search_queries.append("عروض")

            for q_kw in search_queries:
                if len(candidates) >= max_total_images:
                    break
                if q_kw in ("منيو",) and discovery_stats["menu_post_found"]:
                    continue
                search_url = f"https://www.facebook.com/profile/{search_profile_id}/search/?q={quote(q_kw)}"
                discovery_stats["targeted_searches_run"].append(q_kw)
                try:
                    viewer_page.goto(search_url, wait_until="domcontentloaded", timeout=22000)
                    viewer_page.wait_for_timeout(2200)
                    viewer_page.mouse.wheel(0, 700)
                    viewer_page.wait_for_timeout(800)
                    found_links = viewer_page.evaluate(
                        """() => {
                            const out = [];
                            const seen = new Set();
                            document.querySelectorAll("a[href*='/photo']").forEach(a => {
                                const h = a.href || '';
                                if (!h || h.includes('/photos_') || seen.has(h)) return;
                                seen.add(h);
                                const isPcb = h.includes('set=pcb.');
                                out.push({ href: h, isPcb });
                            });
                            return out.slice(0, 8);
                        }"""
                    ) or []
                except Exception:
                    found_links = []

                if not found_links:
                    continue

                # Prefer multi-page menu/offer albums (`set=pcb.`) first!
                pcb_links = [x["href"] for x in found_links if x.get("isPcb")]
                single_links = [x["href"] for x in found_links if not x.get("isPcb")]
                ordered_targets: list[tuple[str, int]] = []
                seen_local_sets: set[str] = set()
                for pl in pcb_links:
                    pset = extract_pcb_set_from_url(pl)
                    if pset and (pset in seen_pcb_sets or pset in seen_local_sets):
                        continue
                    if pset:
                        seen_local_sets.add(pset)
                    ordered_targets.append((pl, 5 if q_kw in ("menu", "منيو") else 4))
                for sl in single_links[:2]:
                    fb = extract_fbid_from_url(sl)
                    if fb and fb in seen_fbids:
                        continue
                    ordered_targets.append((sl, 1))

                for t_url, slides_lim in ordered_targets[:2]:
                    rem = max_total_images - len(candidates)
                    if rem <= 0:
                        break
                    pset = extract_pcb_set_from_url(t_url)
                    if pset:
                        seen_pcb_sets.add(pset)
                    got = _expand_photo_viewer_album(
                        ctx=ctx,
                        viewer_page=viewer_page,
                        first_photo_url=t_url,
                        max_slides=min(slides_lim, rem),
                        source_kind=f"targeted_search_{q_kw}",
                        priority=96 if q_kw in ("menu", "منيو") else 86,
                        caption_hint=f"Targeted discovery query: {q_kw}",
                        seen_fbids=seen_fbids,
                        seen_hashes=seen_hashes,
                        now_dt=now_dt,
                    )
                    if got:
                        if q_kw in ("menu", "منيو"):
                            discovery_stats["menu_post_found"] = True
                        if len(got) > 1:
                            discovery_stats["carousels_expanded"] += 1
                        candidates.extend(got)
                    if discovery_stats["menu_post_found"] and q_kw in ("menu", "منيو"):
                        break
    finally:
        try:
            viewer_page.close()
        except Exception:
            pass

    candidates.sort(key=lambda c: c["priority"], reverse=True)
    final_items = candidates[:max_total_images]
    discovery_stats["images_collected"] = len(final_items)
    discovery_stats["archived_images_count"] = sum(1 for c in final_items if c.get("archived_price"))
    return {
        "items": final_items,
        "stats": discovery_stats,
    }


def analyze_investigator_graphics_with_gemini(
    items: list[dict[str, Any]],
    brand_name: str,
    phone_extractor: Any,
    chunk_size: int = 4,
) -> dict[str, Any]:
    """Rule 3 & Rule 5: Unified Cross-Signal Graphic Mining in Flash-Lite batches with date/staleness tagging."""
    empty_out: dict[str, Any] = {
        "ok": False,
        "offers": [],
        "menu_items": [],
        "phone_numbers": [],
        "branches": [],
        "delivery_platforms": [],
        "has_clear_current_prices": False,
        "has_any_clear_prices": False,
        "token_usage_entries": [],
        "diagnostics": [],
    }
    if not items or not load_gemini_api_key():
        return empty_out

    offers_out: list[dict[str, Any]] = []
    menu_out: list[dict[str, Any]] = []
    phones_out: list[str] = []
    branches_out: list[str] = []
    platforms_out: list[str] = []
    token_entries: list[dict[str, Any]] = []
    diagnostics: list[dict[str, Any]] = []

    for start in range(0, len(items), max(1, chunk_size)):
        chunk = items[start : start + max(1, chunk_size)]
        parts: list[dict[str, Any]] = [
            {
                "text": (
                    f"You are performing Cross-Signal Graphic Mining (100% Evidence Rule) on official social/menu graphics for Egyptian brand '{brand_name}'.\n"
                    "Extract ONLY legible printed facts. NEVER guess or invent.\n"
                    "Each image below has an integer `image_index` (1..N). Tag every extracted offer and menu item with its exact `image_index`.\n"
                    "Return ONLY valid JSON with these exact keys:\n"
                    "1. offers: array of promotional offers/combos printed on the graphics:\n"
                    "   [{\"image_index\": 1, \"title\": \"عرض الباشا\", \"price_egp\": 220, \"original_price_egp\": null, \"components\": \"2 برجر جامبو بصوص الشيدر + 2 حواوشي + 2 طحينة + 2 مخلل\", \"conditions\": null}]\n"
                    "2. menu_items: array of individual menu table dishes & prices (if a menu sheet/list is shown; extract up to 40 clear items per batch):\n"
                    "   [{\"image_index\": 1, \"item\": \"Chicken Fajita / تشيكن فاهيتا\", \"price_egp\": 80, \"section\": \"Main Course\"}]\n"
                    "3. phone_numbers: array of ALL mobile and landline phone numbers printed on the designs (e.g. [\"01020052010\", \"0643210954\"]).\n"
                    "4. branches: array of printed branch addresses or locations ([] if none).\n"
                    "5. delivery_platforms: array of delivery channels/apps explicitly mentioned or badged (e.g. [\"Talabat\", \"Elmenus\", \"Direct Delivery\"]) ([] if none)."
                )
            }
        ]
        for idx, it in enumerate(chunk, start=1):
            parts.append({
                "text": (
                    f"Image image_index={idx} | source={it.get('source_kind')} "
                    f"| published_at={it.get('published_at') or 'unknown'}:"
                )
            })
            parts.append({
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": base64.b64encode(it["jpeg_bytes"]).decode("ascii"),
                }
            })

        res = call_gemini_json(parts, task_type="vision", timeout=(10, 60))
        diagnostics.append({
            "stage": "active_investigator_vision",
            "ok": bool(res.get("ok")),
            "model": res.get("model"),
            "http_status": res.get("http_status"),
            "error": res.get("error"),
        })
        if res.get("token_usage"):
            token_entries.append(res["token_usage"])
        if not res.get("ok") or not isinstance(res.get("parsed"), dict):
            continue

        parsed = res["parsed"]

        def _meta_for(raw_idx: Any) -> dict[str, Any]:
            try:
                pos = int(raw_idx) - 1
                if 0 <= pos < len(chunk):
                    return chunk[pos]
            except (TypeError, ValueError):
                pass
            return chunk[0]

        for off in parsed.get("offers") or []:
            if not isinstance(off, dict):
                continue
            title = str(off.get("title") or "").strip()
            comp = str(off.get("components") or "").strip()
            raw_p = off.get("price_egp")
            price_val = int(raw_p) if isinstance(raw_p, (int, float)) and 10 <= int(raw_p) <= 99999 else None
            if not title and not comp:
                continue
            meta = _meta_for(off.get("image_index"))
            offers_out.append({
                "title": title or comp[:60],
                "components": comp,
                "price_egp": price_val,
                "original_price_egp": int(off["original_price_egp"]) if isinstance(off.get("original_price_egp"), (int, float)) else None,
                "conditions": str(off.get("conditions") or "").strip() or None,
                "published_at": meta.get("published_at"),
                "archived_price": bool(meta.get("archived_price")),
                "source_url": meta.get("source_url"),
                "source_kind": meta.get("source_kind"),
            })

        for mi in parsed.get("menu_items") or []:
            if not isinstance(mi, dict):
                continue
            iname = str(mi.get("item") or "").strip()
            raw_p = mi.get("price_egp")
            price_val = int(raw_p) if isinstance(raw_p, (int, float)) and 5 <= int(raw_p) <= 99999 else None
            if not iname or price_val is None:
                continue
            meta = _meta_for(mi.get("image_index"))
            menu_out.append({
                "item": iname[:120],
                "price": f"{price_val} EGP",
                "price_egp": price_val,
                "original_price": None,
                "section": str(mi.get("section") or "").strip()[:60] or None,
                "published_at": meta.get("published_at"),
                "archived_price": bool(meta.get("archived_price")),
            })

        for raw_ph in parsed.get("phone_numbers") or []:
            s_ph = _norm_digits(str(raw_ph or "")).strip()
            if not s_ph:
                continue
            normed = phone_extractor(s_ph) if callable(phone_extractor) else []
            if normed:
                for np in normed:
                    if np not in phones_out:
                        phones_out.append(np)
            else:
                digits = re.sub(r"\D", "", s_ph)
                if 8 <= len(digits) <= 13 and digits not in phones_out:
                    phones_out.append(digits)

        for br in parsed.get("branches") or []:
            s_br = str(br or "").strip()
            if len(s_br) >= 4 and s_br not in branches_out:
                branches_out.append(s_br[:180])

        for dp in parsed.get("delivery_platforms") or []:
            s_dp = str(dp or "").strip()
            if len(s_dp) >= 2 and s_dp not in platforms_out:
                platforms_out.append(s_dp[:60])

    # Deduplicate menu_items & offers cleanly
    dedup_menu: list[dict[str, Any]] = []
    seen_m: set[tuple[str, int]] = set()
    for m_it in menu_out:
        mk = (m_it["item"].lower(), int(m_it["price_egp"]))
        if mk not in seen_m:
            seen_m.add(mk)
            dedup_menu.append(m_it)

    dedup_offers: list[dict[str, Any]] = []
    seen_o: set[tuple[str, int | None]] = set()
    for o_it in offers_out:
        ok = (re.sub(r"\s+", " ", o_it["title"].lower()), o_it["price_egp"])
        if ok not in seen_o:
            seen_o.add(ok)
            dedup_offers.append(o_it)

    has_any_prices = any(o.get("price_egp") for o in dedup_offers) or bool(dedup_menu)
    has_current_prices = (
        any(o.get("price_egp") and not o.get("archived_price") for o in dedup_offers)
        or any(not m.get("archived_price") for m in dedup_menu)
    )

    return {
        "ok": any(d.get("ok") for d in diagnostics),
        "offers": dedup_offers,
        "menu_items": dedup_menu[:60],
        "phone_numbers": phones_out,
        "branches": branches_out,
        "delivery_platforms": platforms_out,
        "has_clear_current_prices": has_current_prices,
        "has_any_clear_prices": has_any_prices,
        "token_usage_entries": token_entries,
        "diagnostics": diagnostics,
    }
