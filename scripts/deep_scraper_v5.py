"""
Deep Scraper v5.0 Engine for Power of Now OS (Agent 1).

5 Core Extraction Upgrades:
1. Network / GraphQL Interception (page.on("response")) with DOM fallback
2. Deep Tab Crawling (About, Page Transparency, Reels) + Auto-Expand ("See more" / "عرض المزيد")
3. Targeted Gemini Vision Multimodal Extraction (Cover Hero + up to 3 Offer/Menu/Pinned images)
4. Human Pacing & Account Safety (randomized 2-5s pauses, random scroll increments, rate-limit guards)
5. Cross-Source Verification + Snapshot Diff Engine (public.brand_snapshots -> public.market_events)
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import random
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

import requests

DEFAULT_SUPABASE_URL = "https://rgxpoeslvulyhrpztfwv.supabase.co"
DEFAULT_SUPABASE_ANON_KEY = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJneHBvZXNsdnVseWhycHp0Znd2Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY4MjQ3NzEsImV4cCI6MjExMjQwMDc3MX0."
    "7zyyIWUvTfbv-QL104c7kMbFvqiCMYuKAd_mTpGT4Y0"
)

_ROOT_DIR = Path(__file__).resolve().parent.parent
_SCREENSHOT_DIR = _ROOT_DIR / "tests" / "screenshots"


def _load_dotenv_if_present() -> None:
    """Load key=value pairs from .env into os.environ without overwriting existing env vars."""
    env_path = _ROOT_DIR / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        k = k.strip()
        v = v.strip().strip('"').strip("'")
        if k and k not in os.environ:
            os.environ[k] = v


# ---------------------------------------------------------------------------
# 4. Human Pacing & Account Safety
# ---------------------------------------------------------------------------

def human_pause(page: Any = None, min_s: float = 2.0, max_s: float = 5.0) -> None:
    """Sleep for a randomized human-like duration (2-5s default)."""
    delay = random.uniform(min_s, max_s)
    if page is not None:
        page.wait_for_timeout(int(delay * 1000))
    else:
        time.sleep(delay)


def human_scroll(page: Any, steps: int = 3) -> None:
    """Scroll down in randomized increments with human pauses."""
    for _ in range(steps):
        delta = random.randint(750, 1450)
        page.mouse.wheel(0, delta)
        human_pause(page, 1.8, 3.6)


def check_rate_limit_guard(page: Any) -> str | None:
    """Detect login walls, checkpoints, or temporary rate-limit blocks."""
    try:
        url = (page.url or "").lower()
        if "checkpoint" in url or "login" in url and "facebook.com/login" in url:
            return f"Checkpoint or login wall detected at {page.url}"
        body = (page.inner_text("body") or "")[:2000].lower()
        for marker in (
            "you're temporarily blocked",
            "temporarily restricted",
            "we suspended your account",
            "confirm your identity",
            "please wait a few minutes before you try again",
        ):
            if marker in body:
                return f"Rate-limit / account safety guard triggered: {marker}"
    except Exception:
        pass
    return None


# ---------------------------------------------------------------------------
# 1. Network / GraphQL Interception
# ---------------------------------------------------------------------------

class GraphQLInterceptor:
    """Captures and parses Meta/Instagram JSON & GraphQL responses."""

    def __init__(self) -> None:
        self.raw_payloads: list[dict[str, Any]] = []
        self.followers_candidates: list[int] = []
        self.posts: list[dict[str, Any]] = []
        self.reels: list[dict[str, Any]] = []

    def attach(self, page: Any) -> None:
        page.on("response", self._on_response)

    def detach(self, page: Any) -> None:
        try:
            page.remove_listener("response", self._on_response)
        except Exception:
            pass

    def clear(self) -> None:
        self.raw_payloads.clear()
        self.followers_candidates.clear()
        self.posts.clear()
        self.reels.clear()

    def _on_response(self, response: Any) -> None:
        try:
            url = (response.url or "").lower()
            if response.status != 200:
                return
            if not any(
                tok in url
                for tok in ("graphql", "graphql/query", "/api/v1/", "web_profile_info", "bulk-route-definitions")
            ):
                return
            ct = (response.headers.get("content-type") or "").lower()
            if "json" not in ct and "javascript" not in ct and "text/plain" not in ct:
                return
            text = response.text()
            if not text:
                return
            if text.startswith("for (;;);"):
                text = text[9:]
            for line in text.splitlines():
                line = line.strip()
                if not line.startswith("{"):
                    continue
                try:
                    obj = json.loads(line)
                    if isinstance(obj, dict):
                        self.raw_payloads.append(obj)
                        self._walk(obj)
                except json.JSONDecodeError:
                    continue
        except Exception:
            pass

    def _walk(self, node: Any, depth: int = 0) -> None:
        if depth > 14:
            return
        if isinstance(node, list):
            for item in node[:40]:
                self._walk(item, depth + 1)
            return
        if not isinstance(node, dict):
            return

        # Follower count signals (IG + FB)
        for key in ("follower_count", "followers_count"):
            val = node.get(key)
            if isinstance(val, int) and val > 0:
                self.followers_candidates.append(val)
        edge_foll = node.get("edge_followed_by")
        if isinstance(edge_foll, dict) and isinstance(edge_foll.get("count"), int):
            self.followers_candidates.append(edge_foll["count"])

        # IG Media / Reel node
        shortcode = node.get("shortcode") or node.get("code")
        if isinstance(shortcode, str) and len(shortcode) >= 6:
            caption = ""
            cap_obj = node.get("caption")
            if isinstance(cap_obj, dict):
                caption = str(cap_obj.get("text") or "")
            elif isinstance(node.get("edge_media_to_caption"), dict):
                edges = node["edge_media_to_caption"].get("edges") or []
                if edges and isinstance(edges[0], dict):
                    caption = str((edges[0].get("node") or {}).get("text") or "")
            likes = (
                (node.get("edge_liked_by") or {}).get("count")
                or (node.get("edge_media_preview_like") or {}).get("count")
                or node.get("like_count")
            )
            comments = (
                (node.get("edge_media_to_comment") or {}).get("count")
                or node.get("comment_count")
            )
            raw_views = (
                node.get("video_play_count")
                or node.get("play_count")
                or node.get("ig_play_count")
                or node.get("video_view_count")
                or node.get("view_count")
                or ((node.get("clips_metadata") or {}).get("play_count") if isinstance(node.get("clips_metadata"), dict) else None)
            )
            views = int(raw_views) if isinstance(raw_views, (int, float)) and int(raw_views) > 0 else None
            ts = node.get("taken_at_timestamp") or node.get("taken_at")
            iso_ts = (
                datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
                if isinstance(ts, (int, float)) and ts > 1_000_000_000
                else None
            )
            is_video = bool(node.get("is_video") or node.get("media_type") == 2 or views)
            entry = {
                "url": f"https://www.instagram.com/p/{shortcode}/",
                "type": "reel" if is_video else "post",
                "caption": caption[:600],
                "likes": int(likes) if isinstance(likes, int) else None,
                "comments_count": int(comments) if isinstance(comments, int) else None,
                "views": views,
                "timestamp": iso_ts,
                "source": "graphql",
            }
            if is_video:
                self.reels.append(entry)
            self.posts.append(entry)

        # FB Post / Story node
        fb_msg = (node.get("message") or {}).get("text") if isinstance(node.get("message"), dict) else None
        fb_id = node.get("post_id") or node.get("story_id")
        if fb_msg or (fb_id and node.get("creation_time")):
            ts = node.get("creation_time")
            iso_ts = (
                datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
                if isinstance(ts, (int, float)) and ts > 1_000_000_000
                else None
            )
            fb_feedback = node.get("feedback") or {}
            reactions = ((fb_feedback.get("reaction_count") or {}).get("count")) if isinstance(fb_feedback, dict) else None
            comments = ((fb_feedback.get("comment_count") or {}).get("total_count")) if isinstance(fb_feedback, dict) else None
            shares = ((fb_feedback.get("share_count") or {}).get("count")) if isinstance(fb_feedback, dict) else None
            fb_raw_views = node.get("video_view_count") or node.get("play_count")
            fb_views = int(fb_raw_views) if isinstance(fb_raw_views, (int, float)) and int(fb_raw_views) > 0 else None
            gql_comments: list[dict[str, Any]] = []
            if isinstance(fb_feedback, dict):
                for c_key in ("display_comments", "comments", "top_comments"):
                    c_block = fb_feedback.get(c_key)
                    if isinstance(c_block, dict):
                        for edge in (c_block.get("edges") or [])[:8]:
                            c_node = (edge or {}).get("node") or {}
                            c_author = str(((c_node.get("author") or {}).get("name")) or "").strip()[:80]
                            c_raw_body = ((c_node.get("body") or {}).get("text")) if isinstance(c_node.get("body"), dict) else None
                            c_body = clean_comment_text(c_raw_body)
                            if c_body and _is_valid_comment_line(c_body):
                                gql_comments.append({
                                    "author": c_author or None,
                                    "text": c_body[:240],
                                    "platform": "Facebook",
                                    "is_brand_reply": False,
                                    "timestamp": None,
                                })
                            c_fb = c_node.get("feedback") if isinstance(c_node.get("feedback"), dict) else {}
                            replies_block = c_fb.get("replies") if isinstance(c_fb.get("replies"), dict) else {}
                            for r_edge in (replies_block.get("edges") or [])[:4]:
                                r_node = (r_edge or {}).get("node") or {}
                                r_author = str(((r_node.get("author") or {}).get("name")) or "").strip()[:80]
                                r_raw = ((r_node.get("body") or {}).get("text")) if isinstance(r_node.get("body"), dict) else None
                                r_body = clean_comment_text(r_raw)
                                if r_body and _is_valid_comment_line(r_body):
                                    gql_comments.append({
                                        "author": r_author or None,
                                        "text": r_body[:240],
                                        "platform": "Facebook",
                                        "is_brand_reply": False,
                                        "timestamp": None,
                                    })
            permalink = node.get("permalink_url") or node.get("url")
            self.posts.append({
                "url": permalink,
                "type": "reel" if node.get("is_video") else "post",
                "caption": (fb_msg or "")[:600],
                "likes": int(reactions) if isinstance(reactions, int) else None,
                "comments_count": int(comments) if isinstance(comments, int) else None,
                "shares": int(shares) if isinstance(shares, int) else None,
                "views": fb_views,
                "sample_comments": gql_comments,
                "timestamp": iso_ts,
                "source": "graphql",
            })

        for v in node.values():
            if isinstance(v, (dict, list)):
                self._walk(v, depth + 1)

    def deduplicated_posts(self, limit: int = 10) -> list[dict[str, Any]]:
        seen: set[str] = set()
        out: list[dict[str, Any]] = []
        for p in self.posts:
            key = (p.get("url") or "") + "|" + (p.get("caption") or "")[:60]
            if not key.strip("|") or key in seen:
                continue
            seen.add(key)
            out.append(p)
            if len(out) >= limit:
                break
        return out


# ---------------------------------------------------------------------------
# 2. Deep Tab Crawling + Auto-Expand
# ---------------------------------------------------------------------------

def expand_captions_and_comments(page: Any, max_clicks: int = 10) -> int:
    """Click 'See more' / 'عرض المزيد' and comment expanders before scraping text."""
    clicked = 0
    selectors = [
        "div[role='button']:has-text('See more')",
        "div[role='button']:has-text('عرض المزيد')",
        "span[role='button']:has-text('See more')",
        "span[role='button']:has-text('عرض المزيد')",
        "div[role='button']:has-text('View more comments')",
        "div[role='button']:has-text('عرض المزيد من التعليقات')",
        "div[role='button']:has-text('replied')",
        "div[role='button']:has-text('replies')",
        "div[role='button']:has-text('1 reply')",
        "div[role='button']:has-text('رد')",
        "div[role='button']:has-text('ردود')",
    ]
    for sel in selectors:
        try:
            loc = page.locator(sel)
            count = min(loc.count(), max_clicks - clicked)
            for i in range(count):
                try:
                    loc.nth(i).click(timeout=1500)
                    clicked += 1
                    page.wait_for_timeout(350)
                except Exception:
                    continue
                if clicked >= max_clicks:
                    return clicked
        except Exception:
            continue
    return clicked


_ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def _normalize_digits(text: str) -> str:
    return (text or "").translate(_ARABIC_DIGITS)


def _parse_compact_count(text: str) -> int | None:
    """Parse compact reel play counts like '12.4K', '1.2M', '5,320', or '١٢ ألف'."""
    norm = _normalize_digits(text or "")
    m = re.search(r"([\d.,]+)\s*([KkMm]|ألف|مليون)?", norm)
    if not m:
        return None
    raw = m.group(1).replace(",", "")
    unit = (m.group(2) or "").upper()
    mult = 1_000_000 if unit in ("M", "مليون") else (1_000 if unit in ("K", "ألف") else 1)
    try:
        val = int(float(raw) * mult)
        return val if val > 0 else None
    except ValueError:
        return None


def _parse_followers_count(text: str) -> int | None:
    """Parse English & Arabic follower counts (126K, 1.2M, ١٢٦ ألف متابع)."""
    norm = _normalize_digits(text)
    patterns = (
        r"([\d.,]+)\s*([KkMm]?)\s+(?:followers|likes|متابع|إعجاب)",
        r"([\d.,]+)\s*(ألف|مليون)\s+(?:متابع|إعجاب)",
    )
    for pat in patterns:
        m = re.search(pat, norm, re.IGNORECASE)
        if not m:
            continue
        raw = m.group(1).replace(",", "")
        unit = m.group(2).upper()
        mult = 1
        if unit in ("M", "مليون"):
            mult = 1_000_000
        elif unit in ("K", "ألف"):
            mult = 1_000
        try:
            return int(float(raw) * mult)
        except ValueError:
            continue
    return None


def _parse_creation_age_and_founded(text: str) -> tuple[str | None, int | None]:
    """Parse Page Transparency creation date or bio founding text into (founded_date, age_months)."""
    norm = _normalize_digits(text)
    patterns = [
        r"(?:Creation date|Page created|تم إنشاء الصفحة)[\s\S]{0,60}?([A-Za-z]+\s+\d{1,2},?\s+\d{4}|\d{1,2}\s+[A-Za-z\u0600-\u06FF]+\s+\d{4})",
        r"(?:started in|founded in|since|est\.?|تأسست(?:\s+عام|\s+في)?|منذ)\s+((?:[A-Za-z]+\s+)?(?:19|20)\d{2})",
    ]
    for pat in patterns:
        m = re.search(pat, norm, re.IGNORECASE)
        if m:
            founded = m.group(1).strip()
            yr_m = re.search(r"((?:19|20)\d{2})", founded)
            if yr_m:
                yr = int(yr_m.group(1))
                months = max(1, (datetime.now(timezone.utc).year - yr) * 12)
                return founded, months
    year_m = re.search(r"(?:created|تم إنشاء)[^\n]{0,35}?((?:19|20)\d{2})", norm, re.IGNORECASE)
    if year_m:
        yr = int(year_m.group(1))
        return str(yr), max(1, (datetime.now(timezone.utc).year - yr) * 12)
    return None, None


def _extract_fb_reviews(text: str) -> dict[str, Any] | None:
    """Extract Facebook recommendation % and review count (e.g. '94% recommend (271 reviews)')."""
    norm = _normalize_digits(text)
    m = re.search(r"(\d{1,3})%\s*recommend[^\n(]{0,20}\((\d[\d,]*)\s*(?:reviews|تقييم)", norm, re.IGNORECASE)
    if m:
        return {
            "recommend_pct": int(m.group(1)),
            "reviews_count": int(m.group(2).replace(",", "")),
            "raw": m.group(0).strip(),
        }
    m2 = re.search(r"(\d[\d,]*)\s*(?:reviews|تقييم)", norm, re.IGNORECASE)
    if m2:
        return {"recommend_pct": None, "reviews_count": int(m2.group(1).replace(",", "")), "raw": m2.group(0).strip()}
    return None


def _extract_address(text: str) -> str | None:
    """Extract physical street/city address line from Facebook Intro or About."""
    for ln in (text or "").splitlines():
        s = ln.strip()
        if 12 <= len(s) <= 160 and re.search(
            r"(?:street|st\.|ismailia|cairo|giza|alexandria|egypt|شارع|مصر|الإسماعيلية|القاهرة|الجيزة)",
            s,
            re.IGNORECASE,
        ) and not re.search(r"(?:followers|following|started in|Page ·)", s, re.IGNORECASE):
            return s
    return None


_IG_NON_PROFILE_SEGMENTS = {
    "p",
    "reel",
    "reels",
    "explore",
    "accounts",
    "stories",
    "tv",
    "direct",
    "about",
    "legal",
}


def _unwrap_facebook_redirect(url: str) -> str:
    """Decode Facebook outbound redirect links (l.facebook.com/l.php?u=...) to real target URLs."""
    raw = (url or "").strip()
    if not raw:
        return ""
    parsed = urlparse(raw)
    if parsed.netloc.lower().endswith("facebook.com") and parsed.path.rstrip("/") == "/l.php":
        qs = parse_qs(parsed.query)
        target = (qs.get("u") or [None])[0]
        if target:
            return unquote(target).strip()
    return raw


def _extract_social_handles(text: str, hrefs: list[str] | None = None) -> dict[str, list[str]]:
    """Extract Instagram, TikTok, X/Twitter, and YouTube links/handles (unwrapping FB l.php links)."""
    unwrapped_hrefs = [_unwrap_facebook_redirect(h) for h in (hrefs or []) if h]
    blob = (text or "") + "\n" + "\n".join(unwrapped_hrefs)
    handles: dict[str, list[str]] = {}
    for plat, pat in (
        ("instagram", r"https?://(?:www\.)?instagram\.com/([A-Za-z0-9_.-]+)/?"),
        ("tiktok", r"https?://(?:www\.|vm\.)?tiktok\.com/@([A-Za-z0-9_.-]+)/?"),
        ("x", r"https?://(?:www\.)?(?:twitter\.com|x\.com)/([A-Za-z0-9_]+)/?"),
        ("youtube", r"https?://(?:www\.)?(?:youtube\.com|youtu\.be)/(?:@|channel/|c/)?([A-Za-z0-9_.-]+)"),
    ):
        found: list[str] = []
        for m in re.finditer(pat, blob, re.IGNORECASE):
            full_u = m.group(0).rstrip(".,;:\"'/)\\")
            if plat in ("instagram", "tiktok"):
                full_u = full_u + "/"
            seg = m.group(1).strip().lower()
            if plat == "instagram" and seg in _IG_NON_PROFILE_SEGMENTS:
                continue
            if full_u not in found:
                found.append(full_u)
        if plat == "instagram":
            for bm in re.finditer(
                r"(?:instagram|insta|ig|انستجرام|إنستجرام)\s*[:\-]?\s*@([A-Za-z0-9_.-]{2,30})",
                blob,
                re.IGNORECASE,
            ):
                ig_cand = f"https://www.instagram.com/{bm.group(1)}/"
                if bm.group(1).lower() not in _IG_NON_PROFILE_SEGMENTS and ig_cand not in found:
                    found.append(ig_cand)
        if found:
            handles[plat] = found[:3]
    return handles


def _merge_social_handles(*dicts: dict[str, list[str]] | None) -> dict[str, list[str]]:
    """Merge non-empty social handle lists without letting empty dicts wipe earlier hits."""
    merged: dict[str, list[str]] = {}
    for d in dicts:
        if not isinstance(d, dict):
            continue
        for plat, vals in d.items():
            if not vals:
                continue
            bucket = merged.setdefault(plat, [])
            for v in vals:
                if not v:
                    continue
                norm_v = str(v).strip()
                if norm_v and norm_v not in bucket:
                    bucket.append(norm_v)
            merged[plat] = bucket[:3]
    return merged


_BIO_HUB_RE = re.compile(
    r"https?://(?:www\.)?(?:linktr\.ee|bio\.link|beacons\.ai|campsite\.bio)/[A-Za-z0-9_.\-]+",
    re.IGNORECASE,
)


def _extract_bio_hub_urls(text: str, hrefs: list[str] | None = None) -> list[str]:
    """Find bio-link hub URLs (e.g. linktr.ee/<slug>) in text or unwrapped FB links."""
    blob = (text or "") + "\n" + "\n".join(_unwrap_facebook_redirect(h) for h in (hrefs or []) if h)
    urls: list[str] = []
    for m in _BIO_HUB_RE.finditer(blob):
        u = m.group(0).rstrip(".,;:\"'/)\\")
        if u not in urls:
            urls.append(u)
    for m in re.finditer(r"(?<![A-Za-z0-9/])((?:linktr\.ee|bio\.link|beacons\.ai|campsite\.bio)/[A-Za-z0-9_.\-]+)", blob, re.IGNORECASE):
        u = "https://" + m.group(1).rstrip(".,;:\"'/)\\")
        if u not in urls:
            urls.append(u)
    return urls[:3]


def _resolve_linktree_handles(urls: list[str], timeout: int = 8) -> dict[str, list[str]]:
    """Fetch bio-link hub pages (e.g. Linktree) lightweight via requests and extract social handles."""
    import requests as _req
    collected: list[dict[str, list[str]]] = []
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    for u in urls or []:
        try:
            resp = _req.get(u, headers=headers, timeout=timeout, allow_redirects=True)
            if resp.status_code == 200 and resp.text:
                low_t = resp.text.lower()
                if "cf-turnstile" in low_t or "just a moment..." in low_t:
                    continue
                found = _extract_social_handles(resp.text)
                if found:
                    collected.append(found)
        except Exception:
            continue
    return _merge_social_handles(*collected)


def _extract_facebook_page_id(page: Any, target_url: str, interceptor: GraphQLInterceptor) -> str | None:
    """Extract numeric Facebook Page ID from URL, HTML, or intercepted GraphQL payloads."""
    m_url = re.search(r"profile\.php\?id=(\d+)", target_url or "")
    if m_url:
        return m_url.group(1)
    try:
        html = page.content() or ""
        for pat in (
            r'"pageID"\s*:\s*"(\d{6,20})"',
            r'"page_id"\s*:\s*"(\d{6,20})"',
            r'"associated_page_id"\s*:\s*"(\d{6,20})"',
            r'"delegate_page_id"\s*:\s*"(\d{6,20})"',
            r'"userID"\s*:\s*"(\d{6,20})"',
        ):
            m = re.search(pat, html)
            if m:
                return m.group(1)
    except Exception:
        pass
    for obj in interceptor.raw_payloads[:20]:
        txt = json.dumps(obj)
        m = re.search(r'"(?:page_id|pageID|associated_page_id)"\s*:\s*"?(\d{6,20})"?', txt)
        if m:
            return m.group(1)
    return None


def crawl_about_and_transparency(page: Any, base_url: str, phone_extractor: Any) -> dict[str, Any]:
    """Visit About, Contact & Basic Info, Page Transparency, and Reviews tabs on Facebook."""
    info: dict[str, Any] = {
        "founded_date": None,
        "page_age_months": None,
        "phones": [],
        "websites": [],
        "address": None,
        "social_handles": {},
        "operating_hours": None,
        "branches_mentioned": [],
        "fb_reviews": None,
        "about_snippet": "",
    }
    if "profile.php?id=" in base_url:
        base_id = base_url.split("&")[0]
        tabs = [
            f"{base_id}&sk=about_contact_and_basic_info",
            f"{base_id}&sk=about_profile_transparency",
            f"{base_id}&sk=reviews",
        ]
    else:
        clean = base_url.rstrip("/").split("?")[0]
        tabs = [
            f"{clean}/about_contact_and_basic_info",
            f"{clean}/about_profile_transparency",
            f"{clean}/reviews",
        ]

    for tab_url in tabs:
        try:
            page.goto(tab_url, wait_until="domcontentloaded", timeout=25000)
            human_pause(page, 1.8, 3.0)
            txt = page.inner_text("body") or ""
            hrefs = []
            try:
                hrefs = [
                    a.get_attribute("href") or ""
                    for a in page.locator("a[href]").all()[:80]
                ]
            except Exception:
                pass
            if "about_profile_transparency" in tab_url:
                founded, age = _parse_creation_age_and_founded(txt)
                if founded:
                    info["founded_date"] = founded
                if age is not None:
                    info["page_age_months"] = age
            elif "reviews" in tab_url:
                rev = _extract_fb_reviews(txt)
                if rev:
                    info["fb_reviews"] = rev
            else:
                info["phones"] = list(dict.fromkeys(info["phones"] + phone_extractor(txt)))
                if not info["address"]:
                    info["address"] = _extract_address(txt)
                handles = _extract_social_handles(txt, hrefs)
                for k, v in handles.items():
                    info["social_handles"].setdefault(k, [])
                    info["social_handles"][k] = list(dict.fromkeys(info["social_handles"][k] + v))
                urls = re.findall(r"https?://[^\s\"'<>]+", txt)
                info["websites"] = [
                    u for u in urls
                    if not any(d in u.lower() for d in ("facebook.com", "fb.com", "instagram.com", "meta.com", "tiktok.com"))
                ][:5]
                hours_m = re.search(r"(?:Hours|ساعات العمل|Always open|مفتوح دائماً|Open now)[^\n]{0,80}", txt, re.IGNORECASE)
                if hours_m:
                    info["operating_hours"] = hours_m.group(0).strip()[:120]
                info["about_snippet"] = " | ".join(
                    [ln.strip() for ln in txt.splitlines() if 8 < len(ln.strip()) < 140][:12]
                )[:500]
        except Exception:
            continue
    return info


_FB_CHROME_SUBSTRINGS = (
    "find friends",
    "number of unread notifications",
    "new notification in settings",
    "active status indicator",
    "search facebook",
    "create new account",
    "forgot account",
    "see more on facebook",
    "البحث في فيسبوك",
    "البحث عن أصدقاء",
    "مؤشر حالة النشاط",
    "إشعار جديد في الإعدادات",
    "عدد الإشعارات غير المقروءة",
)

_FB_CHROME_EXACT = {
    "notifications",
    "messenger",
    "menu",
    "home",
    "watch",
    "video",
    "marketplace",
    "groups",
    "gaming",
    "account",
    "log in",
    "sign up",
    "الإشعارات",
    "الصفحة الرئيسية",
    "القائمة",
}

_COMMENT_NOISE_EXACT = {
    "like",
    "reply",
    "share",
    "most relevant",
    "all comments",
    "newest",
    "top fan",
    "author",
    "see more",
    "view more comments",
    "write a comment...",
    "write a comment",
    "أعجبني",
    "رد",
    "مشاركة",
    "عرض المزيد",
    "عرض المزيد من التعليقات",
    "اكتب تعليقاً",
    "اكتب تعليقا",
    "المعجب الأبرز",
}


def clean_bio_cta_text(raw: str | None, max_len: int = 400) -> str:
    """Strip logged-in Facebook/social UI chrome noise from extracted bio/CTA text."""
    if not raw:
        return ""
    parts = re.split(r"[\r\n|]+", str(raw))
    cleaned: list[str] = []
    seen: set[str] = set()
    for part in parts:
        seg = re.sub(r"\s+", " ", part).strip(" ·•|-")
        if len(seg) <= 2:
            continue
        low = seg.lower()
        if low in _FB_CHROME_EXACT:
            continue
        if any(marker in low for marker in _FB_CHROME_SUBSTRINGS):
            continue
        if low not in seen:
            seen.add(low)
            cleaned.append(seg)
    return " | ".join(cleaned)[:max_len]


_COMMENT_UI_STRIP_RE = re.compile(
    r"(?:see\s*translation|see\s*original|عرض\s*الترجمة|عرض\s*الأصل|عرض\s*المزيد|"
    r"like\s*·?\s*reply\s*·?\s*see\s*translation|like\s*·?\s*reply|likereply|"
    r"أعجبني\s*·?\s*رد|top\s*fan|المعجب\s*الأبرز|"
    r"edited|تم\s*التعديل|@\s*المتابعين|@\s*followers|@\s*highlight|"
    r"·?\s*(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)?\s*\d{0,2}\s*"
    r"(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+"
    r"\d{4}\s+at\s+\d{1,2}:\d{2}(?:\s*[ap]m)?(?:\d+[smhdwy])?|"
    r"(?:^|\s)(?:author|المؤلف)(?:\s|$)|"
    r"(?:…|\.\.\.)\s*see\s*more\s*$|"
    r"(?:^|\s)(?:like|reply|share|أعجبني|رد|مشاركة)\s*$)",
    re.IGNORECASE,
)

_COMMENT_TRAILING_TS_RE = re.compile(
    r"(?:\s*[·•|]\s*|\s+)(?:\d+\s*(?:s|m|h|d|w|y|min|hrs?|days?|wks?|yrs?|س|د|ي|أ|ش)|منذ\s+\S+(?:\s+\S+)?)\s*$",
    re.IGNORECASE,
)

_STANDALONE_DATE_RE = re.compile(
    r"^(?:(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+)?\d{1,2}\s+"
    r"(?:january|february|march|april|may|june|july|august|september|october|november|december)"
    r"(?:\s+\d{4})?(?:\s+at\s+\d{1,2}:\d{2}(?:\s*[ap]m)?)?$",
    re.IGNORECASE,
)


def clean_comment_text(raw: str | None) -> str:
    """Strip inline, glued, and trailing Facebook/IG/TikTok UI chrome noise while keeping authentic comment text."""
    if not raw:
        return ""
    s = str(raw).replace("\u200b", " ").replace("\u200e", " ").replace("\u200f", " ")
    # Separate glued English UI suffixes like 'NasrLikeReplySee translation'
    s = re.sub(r"([a-z\u0600-\u06FF])(LikeReply|See translation|See original|Reply|Share)", r"\1 \2", s)
    s = re.sub(r"\s+", " ", s).strip()
    for _ in range(4):
        s = _COMMENT_UI_STRIP_RE.sub(" ", s)
        s = _COMMENT_TRAILING_TS_RE.sub(" ", s)
        s = re.sub(r"\s+", " ", s).strip(" ·•|-:")
    return s[:260]


def _is_valid_comment_line(text: str | None) -> bool:
    """Return True if a scraped line looks like a real audience comment rather than UI chrome or dates."""
    if not text:
        return False
    s = clean_comment_text(text)
    if len(s) < 3:
        return False
    low = s.lower()
    if low in _COMMENT_NOISE_EXACT:
        return False
    if _STANDALONE_DATE_RE.fullmatch(s):
        return False
    if any(marker in low for marker in _FB_CHROME_SUBSTRINGS):
        return False
    if any(tok in low for tok in ("likereply", "seetranslation", "see translation", "عرض الترجمة")):
        return False
    if re.fullmatch(r"[\d\s,.:/+-]+[smhdwyأيدس]?", low):
        return False
    if re.fullmatch(r"(?:@\S+\s*)+", s):
        return False
    return True


def _is_author_brand_match(author: str | None, brand_name: str) -> bool:
    if not author or not brand_name:
        return False
    a_tokens = _tokenize_brand_name(author)
    b_tokens = _tokenize_brand_name(brand_name)
    if not a_tokens or not b_tokens:
        return False
    overlap = len(a_tokens & b_tokens)
    return overlap >= 1 and (overlap / min(len(a_tokens), len(b_tokens))) >= 0.6


def _normalize_comment_entry(item: Any, default_platform: str = "Facebook", brand_name: str = "") -> dict[str, Any] | None:
    """Normalize a legacy string or structured comment dict into {author, text, platform, is_brand_reply, timestamp}."""
    if isinstance(item, dict):
        raw_text = item.get("text") or item.get("comment") or item.get("body") or ""
        cleaned = clean_comment_text(raw_text)
        if not _is_valid_comment_line(cleaned):
            return None
        author = str(item.get("author") or "").strip()[:80] or None
        is_br = bool(item.get("is_brand_reply")) or _is_author_brand_match(author, brand_name)
        return {
            "author": author,
            "text": cleaned,
            "platform": str(item.get("platform") or default_platform),
            "is_brand_reply": is_br,
            "timestamp": item.get("timestamp") or None,
        }
    cleaned = clean_comment_text(item)
    if not _is_valid_comment_line(cleaned):
        return None
    return {
        "author": None,
        "text": cleaned,
        "platform": default_platform,
        "is_brand_reply": False,
        "timestamp": None,
    }


def _extract_fb_dom_posts(page: Any, base_url: str, max_posts: int = 8) -> list[dict[str, Any]]:
    """Resiliently extract recent Facebook feed posts across role='feed', aria-posinset, story_message, and articles."""
    posts_out: list[dict[str, Any]] = []
    seen_keys: set[str] = set()
    try:
        raw_posts = page.evaluate(
            """(lim) => {
                const candidates = [];
                const seenEls = new Set();
                const pushNode = (el) => {
                    if (!el || seenEls.has(el)) return;
                    const aria = (el.getAttribute('aria-label') || '').toLowerCase();
                    if (/comment|تعليق|reply|رد/.test(aria)) return;
                    seenEls.add(el);
                    candidates.push(el);
                };
                document.querySelectorAll("div[role='feed'] > div").forEach(pushNode);
                document.querySelectorAll("div[aria-posinset]").forEach(pushNode);
                document.querySelectorAll("div[role='article'], article").forEach(pushNode);
                document.querySelectorAll("[data-ad-preview='message'], [data-ad-rendering-role='story_message']").forEach(el => {
                    pushNode(el.closest("div[role='article']") || el.closest("div[aria-posinset]") || el.parentElement || el);
                });

                const out = [];
                const noiseRe = /^(like|comment|share|send|reply|see more|view more|all comments|most relevant|sponsored|أعجبني|تعليق|مشاركة|عرض المزيد|مُموّل)$/i;
                for (const node of candidates) {
                    const msgEls = Array.from(node.querySelectorAll("[data-ad-preview='message'], [data-ad-rendering-role='story_message'], div[dir='auto']"));
                    const textParts = [];
                    const seenT = new Set();
                    for (const me of msgEls) {
                        if (me.closest("div[role='article'][aria-label*='Comment' i], div[role='article'][aria-label*='تعليق'], div[role='article'][aria-label*='Reply' i], div[role='article'][aria-label*='رد']")) continue;
                        const t = (me.innerText || '').trim();
                        if (t.length < 12 || noiseRe.test(t) || seenT.has(t)) continue;
                        seenT.add(t);
                        textParts.push(t);
                    }
                    const caption = textParts.sort((a, b) => b.length - a.length)[0] || '';
                    if (caption.length < 15) continue;
                    const linkEl = node.querySelector("a[href*='/posts/'], a[href*='/videos/'], a[href*='/reel/'], a[href*='/photo'], a[href*='permalink.php']");
                    const href = linkEl ? (linkEl.href || '').split('?')[0] : '';
                    const isReel = /\\/reel\\/|\\/videos\\//.test(href) || /\\breel\\b/i.test(caption);
                    out.push({ url: href, caption: caption.slice(0, 600), type: isReel ? 'reel' : 'post' });
                    if (out.length >= lim * 2) break;
                }
                return out;
            }""",
            max_posts,
        )
        for rp in raw_posts or []:
            cap = clean_bio_cta_text(rp.get("caption"), max_len=500)
            if len(cap) < 12:
                continue
            url = str(rp.get("url") or base_url).strip()
            dedup_key = f"{url}|{cap[:55].lower()}" if url != base_url else cap[:70].lower()
            if dedup_key in seen_keys:
                continue
            seen_keys.add(dedup_key)
            posts_out.append({
                "url": url,
                "type": rp.get("type") or "post",
                "caption": cap,
                "likes": None,
                "comments_count": None,
                "sample_comments": [],
                "source": "dom_feed_v2",
            })
            if len(posts_out) >= max_posts:
                break
    except Exception:
        pass
    return posts_out


def _extract_fb_dom_comments(page: Any, brand_name: str, limit: int = 20) -> list[dict[str, Any]]:
    """Extract structured Facebook comments/replies separating account author name from comment text."""
    results: list[dict[str, Any]] = []
    seen: set[str] = set()
    try:
        raw_items = page.evaluate(
            """(lim) => {
                const nodes = Array.from(document.querySelectorAll(
                    "div[role='article'][aria-label*='Comment' i], div[role='article'][aria-label*='تعليق'], " +
                    "div[role='article'][aria-label*='Reply' i], div[role='article'][aria-label*='رد']"
                ));
                const out = [];
                for (const n of nodes.slice(0, lim * 3)) {
                    const aria = (n.getAttribute('aria-label') || '').trim();
                    const isReply = /reply|رد/i.test(aria);
                    let author = '';
                    for (const sel of ["a[role='link'] span[dir='auto']", "a[role='link'] span", "a[role='link']", "strong", "h3"]) {
                        const aEl = n.querySelector(sel);
                        const cand = aEl ? (aEl.innerText || '').trim().split('\\n')[0].trim() : '';
                        if (cand && cand.length >= 2 && cand.length <= 65 && !/^(like|reply|share|author|المؤلف|top fan|المعجب الأبرز|see translation|عرض الترجمة)$/i.test(cand)) {
                            author = cand;
                            break;
                        }
                    }
                    const badgeTxt = (n.innerText || '').slice(0, 140);
                    const hasAuthorBadge = /(?:^|\\n)\\s*(?:Author|المؤلف)\\s*(?:\\n|$)/i.test(badgeTxt);
                    const textBlocks = Array.from(n.querySelectorAll("div[dir='auto'], span[dir='auto']"))
                        .map(el => (el.innerText || '').trim())
                        .filter(t => t && t !== author && t.length >= 2 && !/^(like|reply|share|see translation|عرض الترجمة|أعجبني|رد|مشاركة|author|المؤلف|top fan|المعجب الأبرز)$/i.test(t));
                    let body = textBlocks.sort((a, b) => b.length - a.length)[0] || '';
                    if (author && body.startsWith(author)) body = body.slice(author.length).trim();
                    if (body) {
                        out.push({ author, body, isReply, hasAuthorBadge });
                    }
                    if (out.length >= lim * 2) break;
                }
                return out;
            }""",
            limit,
        )
        for row in raw_items or []:
            cleaned = clean_comment_text(row.get("body"))
            if not _is_valid_comment_line(cleaned):
                continue
            key = cleaned.lower()
            if key in seen:
                continue
            seen.add(key)
            author = str(row.get("author") or "").strip()[:80] or None
            is_br = bool(row.get("hasAuthorBadge")) or _is_author_brand_match(author, brand_name)
            results.append({
                "author": author,
                "text": cleaned,
                "platform": "Facebook",
                "is_brand_reply": is_br,
                "timestamp": None,
            })
    except Exception:
        pass
    return results[:limit]


def compute_reply_behavior(comments: list[Any], brand_name: str = "") -> dict[str, Any]:
    """Compute evidence-based reply_behavior from structured comments & brand replies."""
    brand_replies: list[str] = []
    audience_count = 0
    for c in comments or []:
        norm = _normalize_comment_entry(c, brand_name=brand_name)
        if not norm:
            continue
        if norm.get("is_brand_reply"):
            brand_replies.append(norm["text"].lower())
        else:
            audience_count += 1

    dm_phrases = ("خاص", "رسالة", "رسائل", "إنبوكس", "انبوكس", "inbox", "dm", "تم الرد", "بعتنالك", "ارسلنا")
    if brand_replies:
        dm_hits = sum(1 for t in brand_replies if any(p in t for p in dm_phrases))
        rate = round((len(brand_replies) / max(1, audience_count)) * 100.0, 1)
        behavior = "dm_deflection" if dm_hits >= max(1, len(brand_replies) / 2.0) else "active_public_replies"
        return {
            "reply_behavior": behavior,
            "reply_rate_pct": min(100.0, rate),
            "brand_replies_count": len(brand_replies),
            "audience_comments_count": audience_count,
        }

    if audience_count >= 5:
        return {
            "reply_behavior": "no_visible_replies",
            "reply_rate_pct": 0.0,
            "brand_replies_count": 0,
            "audience_comments_count": audience_count,
        }

    return {
        "reply_behavior": "insufficient_data",
        "reply_rate_pct": None,
        "brand_replies_count": 0,
        "audience_comments_count": audience_count,
    }


def _is_valid_reel_url(url: str | None) -> bool:
    """Verify URL points to an actual Reel/Video ID rather than a generic /reel/ tab link."""
    if not url:
        return False
    s = str(url).strip()
    return bool(
        re.search(r"/(?:reel|reels|videos?|p)/[A-Za-z0-9_-]{5,}", s, re.IGNORECASE)
        or re.search(r"/video/\d{5,}", s, re.IGNORECASE)
    )


def crawl_reels_tab(page: Any, base_url: str, interceptor: GraphQLInterceptor) -> list[dict[str, Any]]:
    """Visit /reels tab to capture both recent Reels AND top 3-5 historical highest-viewed Reels."""
    clean = base_url.rstrip("/").split("?")[0]
    reels_url = f"{clean}/reels"
    reels: list[dict[str, Any]] = []
    recent_dom_reels: list[dict[str, Any]] = []
    try:
        page.goto(reels_url, wait_until="domcontentloaded", timeout=25000)
        human_pause(page, 2.0, 3.5)
        human_scroll(page, steps=6)

        # Merge GraphQL-captured reels first
        for gr in interceptor.reels[:20]:
            if _is_valid_reel_url(gr.get("url")):
                reels.append(gr)

        # Deep DOM scan across up to 60 Reel tiles to capture historical viral ceiling (e.g. 174K / 86K outliers)
        anchors = page.locator("a[href*='/reel/']")
        seen_urls = {r.get("url") for r in reels if r.get("url")}
        for i in range(min(anchors.count(), 60)):
            try:
                href = anchors.nth(i).get_attribute("href") or ""
                if href.startswith("/"):
                    parsed = urlparse(base_url)
                    href = f"{parsed.scheme}://{parsed.netloc}{href}"
                href = href.split("?")[0]
                if not _is_valid_reel_url(href) or href in seen_urls:
                    continue
                seen_urls.add(href)
                txt = (anchors.nth(i).inner_text() or "").strip()
                views = None
                vm = re.search(r"([\d.,]+)\s*([KkMm]?)", txt)
                if vm:
                    raw = vm.group(1).replace(",", "")
                    mult = 1_000_000 if vm.group(2).upper() == "M" else (1_000 if vm.group(2).upper() == "K" else 1)
                    try:
                        views = int(float(raw) * mult)
                    except ValueError:
                        pass
                item = {"url": href, "views": views, "label": txt[:80], "source": "dom_reels_tab", "grid_rank": i}
                reels.append(item)
                if len(recent_dom_reels) < 4:
                    recent_dom_reels.append(item)
            except Exception:
                continue
    except Exception:
        pass

    top_historical = sorted(reels, key=lambda x: x.get("views") or 0, reverse=True)[:5]
    combined: list[dict[str, Any]] = []
    seen_comb: set[str] = set()
    for r in top_historical + recent_dom_reels + sorted(reels, key=lambda x: x.get("views") or 0, reverse=True):
        u = str(r.get("url") or "")
        if u and u not in seen_comb:
            seen_comb.add(u)
            combined.append(r)
        if len(combined) >= 10:
            break
    return sorted(combined, key=lambda x: x.get("views") or 0, reverse=True)


# ---------------------------------------------------------------------------
# 3. Targeted Gemini Vision Multimodal Extraction
# ---------------------------------------------------------------------------

def capture_header_screenshot(page: Any, slug: str) -> str | None:
    """Immediately capture 01_header_cover.png at scroll(0,0) before any feed scrolling."""
    _SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", slug)[:40] or "brand"
    try:
        page.evaluate("window.scrollTo(0, 0)")
        page.evaluate(
            "() => Promise.all(Array.from(document.images).slice(0, 12).map(img => "
            "img.complete ? Promise.resolve() : new Promise(r => { img.onload = r; img.onerror = r; setTimeout(r, 2500); })))"
        )
        human_pause(page, 1.0, 1.6)
        header_path = _SCREENSHOT_DIR / f"{safe_slug}_01_header_cover.png"
        page.screenshot(path=str(header_path), full_page=False)
        return str(header_path)
    except Exception:
        return None


def _is_noise_or_fb_ui_color(r: int, g: int, b: int) -> bool:
    """Filter near-white, FB UI grays, and Facebook signature UI blues."""
    if r > 232 and g > 232 and b > 232:
        return True
    if max(r, g, b) > 45 and (max(r, g, b) - min(r, g, b)) < 16:
        return True
    fb_blues = ((24, 119, 242), (8, 102, 255), (27, 116, 228))
    for br, bg, bb in fb_blues:
        if ((r - br) ** 2 + (g - bg) ** 2 + (b - bb) ** 2) ** 0.5 < 40:
            return True
    return False


def _hex_to_rgb(hx: str) -> tuple[int, int, int] | None:
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", (hx or "").strip())
    if not m:
        return None
    s = m.group(1)
    return int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16)


def _filter_and_dedupe_hex_colors(hex_list: list[str], limit: int = 4) -> list[str]:
    """Drop UI noise / FB blue hexes and keep visually distinct colors (min RGB distance >= 32)."""
    accepted: list[tuple[int, int, int, str]] = []
    for raw in hex_list or []:
        rgb = _hex_to_rgb(raw)
        if not rgb:
            continue
        r, g, b = rgb
        if _is_noise_or_fb_ui_color(r, g, b):
            continue
        hx = f"#{r:02X}{g:02X}{b:02X}"
        if any(((r - ar) ** 2 + (g - ag) ** 2 + (b - ab) ** 2) ** 0.5 < 32 for ar, ag, ab, _ in accepted):
            continue
        accepted.append((r, g, b, hx))
        if len(accepted) >= limit:
            break
    return [item[3] for item in accepted]


def _quantize_pil_image(img: Any, num_colors: int = 4) -> list[str]:
    """Quantize a PIL Image to filtered dominant brand hex colors."""
    from PIL import Image

    work = img.convert("RGB")
    work.thumbnail((220, 220))
    quantized = work.quantize(colors=16, method=Image.Quantize.MEDIANCUT).convert("RGB")
    counts = quantized.getcolors(maxcolors=220 * 220) or []
    counts.sort(key=lambda x: x[0], reverse=True)

    candidates: list[str] = []
    for _, (r, g, b) in counts:
        if r < 14 and g < 14 and b < 14:
            continue
        candidates.append(f"#{r:02X}{g:02X}{b:02X}")
    filtered = _filter_and_dedupe_hex_colors(candidates, limit=num_colors)
    if not filtered:
        # Fallback for strictly monochrome/dark brands (still excluding white/UI gray/FB blue)
        mono = [f"#{r:02X}{g:02X}{b:02X}" for _, (r, g, b) in counts]
        filtered = _filter_and_dedupe_hex_colors(mono, limit=num_colors)
    return filtered


def extract_brand_colors_local(
    header_shot_path: str | None,
    avatar_url: str | None = None,
    num_colors: int = 4,
) -> dict[str, Any]:
    """Extract guaranteed local brand colors via Pillow from avatar URL & cropped header/cover screenshot."""
    try:
        from io import BytesIO
        from PIL import Image
    except ImportError:
        return {"logo_colors": [], "primary_colors": [], "source": "pillow_missing"}

    logo_colors: list[str] = []
    cover_colors: list[str] = []

    if avatar_url:
        try:
            resp = requests.get(avatar_url, timeout=12, headers={"User-Agent": "Mozilla/5.0"})
            if resp.ok and resp.content:
                av_img = Image.open(BytesIO(resp.content))
                logo_colors = _quantize_pil_image(av_img, num_colors=num_colors)
        except Exception:
            pass

    if header_shot_path and Path(header_shot_path).exists():
        try:
            with Image.open(header_shot_path) as full_img:
                w, h = full_img.size
                top_y = min(60, max(0, h // 10))
                bot_y = min(h, max(top_y + 100, 520))
                cropped = full_img.crop((0, top_y, w, bot_y))
                cover_colors = _quantize_pil_image(cropped, num_colors=num_colors)
        except Exception:
            pass

    merged_primary = _filter_and_dedupe_hex_colors(logo_colors + cover_colors, limit=num_colors)
    if not logo_colors:
        logo_colors = merged_primary[:3]
    return {
        "logo_colors": logo_colors[:num_colors],
        "primary_colors": merged_primary[:num_colors],
        "source": "pillow_local",
    }


def capture_post_screenshots(page: Any, slug: str, max_posts: int = 3) -> list[str]:
    """Capture up to 3 substantial post/offer media screenshots (skipping comment cards & tiny crops)."""
    _SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", slug)[:40] or "brand"
    paths: list[str] = []
    try:
        articles = page.locator("div[role='article'], article")
        captured = 0
        for i in range(min(articles.count(), 14)):
            if captured >= max_posts:
                break
            try:
                el = articles.nth(i)
                aria = (el.get_attribute("aria-label") or "").lower()
                if "comment" in aria or "تعليق" in aria:
                    continue
                box = el.bounding_box()
                if not box or box.get("width", 0) < 280 or box.get("height", 0) < 200:
                    continue
                has_media_img = el.evaluate(
                    """node => Array.from(node.querySelectorAll('img')).some(img => {
                        const r = img.getBoundingClientRect();
                        return (img.naturalWidth >= 180) || (r.width >= 180 && r.height >= 120);
                    })"""
                )
                if not has_media_img:
                    continue
                el.scroll_into_view_if_needed(timeout=2000)
                page.wait_for_timeout(450)
                shot_path = _SCREENSHOT_DIR / f"{safe_slug}_{captured + 2:02d}_post.png"
                el.screenshot(path=str(shot_path))
                if shot_path.stat().st_size < 12_000:
                    shot_path.unlink(missing_ok=True)
                    continue
                paths.append(str(shot_path))
                captured += 1
            except Exception:
                continue
    except Exception:
        pass
    return paths


def analyze_screenshots_with_gemini(image_paths: list[str], brand_name: str) -> dict[str, Any]:
    """Send compressed JPEG header + post screenshots to Gemini Vision with retry/backoff & full diagnostics."""
    from gemini_client import call_gemini_json, compress_image_to_jpeg, load_gemini_api_key

    if not load_gemini_api_key():
        return {
            "vision_status": "skipped_no_api_key",
            "http_status": None,
            "gemini_attempts": [],
            "screenshots": image_paths,
            "cover_hero_message": None,
            "visual_dna": {"logo_colors": [], "primary_colors": [], "style": None},
            "core_products_pricing": [],
            "price_transparency": "unknown",
            "active_offer_mechanics": [],
        }

    parts: list[dict[str, Any]] = [
        {
            "text": (
                f"You are analyzing screenshots for Egyptian brand '{brand_name}'.\n"
                "Return ONLY valid JSON with these exact keys:\n"
                "1. cover_hero_message: exact verbatim text printed on the cover banner in Image 1 (if any; null only if truly no text is printed on the cover).\n"
                "2. visual_dna: { logo_colors: [hex], primary_colors: [hex], photography_quality: 'high'|'medium'|'low', style: crisp Arabic description (4-10 words) of the real visual/content style visible in these images (e.g. 'تصوير منتجات شهي بألوان دافئة وتصميمات عروض واضحة') }. "
                "CRITICAL: logo_colors MUST be the exact hex colors from the circular/square brand logo/avatar itself in Image 1 — explicitly IGNORE white (#FFFFFF), off-white, and gray page UI backgrounds.\n"
                "3. core_products_pricing: array of every product, current price, and crossed-out/original price printed inside the post images (e.g. [{\"item\": \"...\", \"price\": \"495 EGP\", \"original_price\": \"580 EGP\"}]). Return [] only if zero prices are printed in any image or caption.\n"
                "4. active_offer_mechanics: array of discount/promo/campaign text extracted from the cover or post images (e.g. ['خصم 20%', 'Free Shipping']).\n"
                "5. price_transparency: 'public' | 'mixed' | 'hidden_dm' based on whether prices are visible in the screenshots.\n"
                "Never invent prices not visible in the screenshots."
            )
        }
    ]
    loaded_count = 0
    for idx, p in enumerate(image_paths[:4]):
        jpeg_bytes = compress_image_to_jpeg(p, max_dim=1024, quality=82)
        if not jpeg_bytes:
            continue
        label = (
            "Image 1 = Page Header / Cover Banner / Brand Logo & Bio:"
            if idx == 0
            else f"Image {idx + 1} = Recent Product / Offer Post:"
        )
        parts.append({"text": label})
        parts.append({
            "inline_data": {
                "mime_type": "image/jpeg",
                "data": base64.b64encode(jpeg_bytes).decode("ascii"),
            }
        })
        loaded_count += 1

    if loaded_count == 0:
        return {
            "vision_status": "no_readable_images",
            "http_status": None,
            "gemini_attempts": [],
            "screenshots": image_paths,
        }

    res = call_gemini_json(parts, timeout=(10, 45), max_retries_per_model=2, min_interval_s=1.5, task_type="vision")
    if res.get("ok") and isinstance(res.get("parsed"), dict):
        parsed = dict(res["parsed"])
        parsed["vision_status"] = f"analyzed ({res.get('model')})"
        parsed["http_status"] = 200
        parsed["gemini_attempts"] = res.get("attempts") or []
        parsed["screenshots"] = image_paths
        if res.get("token_usage"):
            parsed["token_usage"] = res["token_usage"]
        return parsed

    return {
        "vision_status": f"error: {res.get('error')}",
        "http_status": res.get("http_status"),
        "gemini_attempts": res.get("attempts") or [],
        "screenshots": image_paths,
        "cover_hero_message": None,
        "visual_dna": {"logo_colors": [], "primary_colors": [], "style": None},
        "core_products_pricing": [],
        "price_transparency": "unknown",
        "active_offer_mechanics": [],
    }


def _infer_local_visual_style(
    colors: list[str],
    reels_pct: int,
    total_posts: int,
    reels_count: int,
) -> str | None:
    """Deterministic evidence-based Arabic visual style fallback when Gemini returns empty style."""
    if not colors and total_posts == 0 and reels_count == 0:
        return None
    bits: list[str] = []
    if reels_pct >= 55:
        bits.append("محتوى مرئي يعتمد على الفيديو والريلز")
    elif reels_pct >= 25:
        bits.append("مزيج متوازن بين الريلز والصور الثابتة")
    elif total_posts > 0:
        bits.append("محتوى يغلب عليه التصميم والصور الثابتة")
    if colors:
        bits.append(f"بهوية لونية مهيمنة ({', '.join(colors[:3])})")
    return " ".join(bits) if bits else None


def compute_smart_price_transparency(
    vision: dict[str, Any],
    posts: list[dict[str, Any]],
    investigator: dict[str, Any] | None = None,
    offers_log: list[dict[str, Any]] | None = None,
) -> str:
    """Rule 3: Combine Vision/album/menu prices + caption prices + comment inquiries into public | mixed | hidden_dm | unknown."""
    vision_prices = vision.get("core_products_pricing") or []
    inv = investigator or {}
    inv_has_prices = bool(inv.get("has_any_clear_prices") or inv.get("menu_items") or any(o.get("price_egp") for o in (inv.get("offers") or [])))
    offers_have_prices = any(isinstance(o, dict) and o.get("price_egp") for o in (offers_log or []))
    price_re = re.compile(r"(?:\d{2,5}\s*(?:جنيه|جنية|ج\.?م|جم|ج(?![\u0600-\u06FF])|egp|le|l\.e)|\b(?:egp|le)\s*\d{2,5})", re.IGNORECASE)
    inquiry_re = re.compile(r"(?:بكام|السعر|سعره|سعرها|how much|what is the price|price\?)", re.IGNORECASE)

    caption_has_price = any(price_re.search(_normalize_digits(p.get("caption") or "")) for p in posts)
    # Rule 3: If clear prices exist inside album graphics or menu sheets, upgrade automatically to 'public'
    if inv_has_prices or bool(vision_prices) or offers_have_prices:
        return "public"

    has_prices = caption_has_price
    inquiry_hits = 0
    for p in posts:
        c_texts = [c.get("text") if isinstance(c, dict) else str(c) for c in (p.get("sample_comments") or [])]
        text_blob = (p.get("caption") or "") + " " + " ".join(t for t in c_texts if t)
        if inquiry_re.search(text_blob):
            inquiry_hits += 1

    if has_prices and inquiry_hits >= 1:
        return "mixed"
    if has_prices and inquiry_hits == 0:
        return "public"
    if not has_prices and inquiry_hits >= 1:
        return "hidden_dm"
    return vision.get("price_transparency") or "unknown"


# ---------------------------------------------------------------------------
# 5. Cross-Source Verification + Snapshot Diff Engine
# ---------------------------------------------------------------------------

def cross_verify_brand_sources(
    social_data: dict[str, Any],
    maps_places: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Cross-check phone/website/city between social and Google Maps; log top 2 candidates if ambiguous."""
    maps_places = maps_places or []
    social_phones = set(social_data.get("phones") or [])
    social_web = (social_data.get("websites") or [None])[0]
    verified_match = None
    candidates: list[dict[str, Any]] = []

    for place in maps_places:
        score = 0
        p_phones = set(place.get("phones") or [])
        if social_phones and p_phones and (social_phones & p_phones):
            score += 3
        if social_web and place.get("website") and urlparse(social_web).netloc == urlparse(place["website"]).netloc:
            score += 2
        if place.get("egypt_verified"):
            score += 1
        candidates.append({"name": place.get("name"), "maps_url": place.get("maps_url"), "match_score": score})

    candidates.sort(key=lambda c: c["match_score"], reverse=True)
    if candidates and candidates[0]["match_score"] >= 2:
        verified_match = candidates[0]

    return {
        "verified": verified_match is not None,
        "locked_match": verified_match,
        "candidate_urls": candidates[:2] if not verified_match else [],
    }


def get_supabase_key(require_service_role: bool = False) -> tuple[str, str]:
    """Return ``(api_key, role)`` preferring ``SUPABASE_SERVICE_ROLE_KEY`` from env/.env."""
    _load_dotenv_if_present()
    srv = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if srv:
        return srv, "service_role"
    if require_service_role:
        raise RuntimeError("SUPABASE_SERVICE_ROLE_KEY is missing in environment/.env")
    return os.getenv("SUPABASE_ANON_KEY", DEFAULT_SUPABASE_ANON_KEY), "anon"


def _supabase_auth_headers(key: str) -> dict[str, str]:
    """Build auth headers supporting both Legacy JWT service_role/anon and new ``sb_secret_...`` keys."""
    if key.startswith("sb_secret_"):
        return {"apikey": key}
    return {"apikey": key, "Authorization": f"Bearer {key}"}


def _supa_request(method: str, path: str, payload: Any = None, extra_headers: dict[str, str] | None = None) -> Any:
    url = os.getenv("SUPABASE_URL", DEFAULT_SUPABASE_URL).rstrip("/")
    key, _ = get_supabase_key()
    headers = {
        **_supabase_auth_headers(key),
        "Content-Type": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)
    last_exc: Exception | None = None
    for attempt in range(3):
        try:
            resp = requests.request(method, f"{url}/rest/v1/{path}", headers=headers, json=payload, timeout=30)
            if not resp.ok:
                raise RuntimeError(f"Supabase {method} {path} failed ({resp.status_code}): {resp.text}")
            if resp.status_code == 204 or not resp.text:
                return None
            return resp.json()
        except requests.RequestException as exc:
            last_exc = exc
            time.sleep(2.0 * (attempt + 1))
    raise RuntimeError(f"Supabase {method} {path} failed after 3 retries: {last_exc}")


def upload_ad_creative_to_storage(jpeg_bytes: bytes, brand_name: str, ad_id: str) -> str | None:
    """Upload compressed Meta Ad creative JPEG to permanent Supabase Storage bucket 'ad-creatives'."""
    if not jpeg_bytes or not ad_id:
        return None
    base_url = os.getenv("SUPABASE_URL", DEFAULT_SUPABASE_URL).rstrip("/")
    key, _ = get_supabase_key()
    safe_brand = re.sub(r"[^a-zA-Z0-9_-]+", "_", _normalize_brand_key(brand_name))[:40] or "brand"
    safe_ad = re.sub(r"[^a-zA-Z0-9_-]+", "", str(ad_id))[:32] or "ad"
    obj_path = f"{safe_brand}/{safe_ad}.jpg"
    try:
        resp = requests.post(
            f"{base_url}/storage/v1/object/ad-creatives/{obj_path}",
            headers={
                **_supabase_auth_headers(key),
                "Content-Type": "image/jpeg",
                "x-upsert": "true",
            },
            data=jpeg_bytes,
            timeout=20,
        )
        if resp.status_code in (200, 201):
            return f"{base_url}/storage/v1/object/public/ad-creatives/{obj_path}"
    except Exception:
        pass
    return None


def _ocr_meta_ad_creative(jpeg_bytes: bytes, brand_name: str, ad_id: str) -> tuple[dict[str, Any] | None, dict[str, Any] | None, dict[str, Any]]:
    """Run lightweight Gemini Vision OCR on an ad creative JPEG to extract offer title, components, price & conditions."""
    from gemini_client import call_gemini_json

    parts = [
        {
            "text": (
                f"Read this active Meta Ad creative image for Egyptian brand '{brand_name}'.\n"
                "STRICT 100% EVIDENCE RULE: Extract ONLY what is visibly printed in the image. Never invent prices or offers.\n"
                "Return ONLY valid JSON with these exact keys:\n"
                "{\n"
                '  "offer_title": string or null,\n'
                '  "items_components": string or null,\n'
                '  "price_egp": integer or null,\n'
                '  "discount_pct": integer or null,\n'
                '  "conditions": string or null,\n'
                '  "printed_text": string or null\n'
                "}"
            )
        },
        {
            "inline_data": {
                "mime_type": "image/jpeg",
                "data": base64.b64encode(jpeg_bytes).decode("ascii"),
            }
        },
    ]
    res = call_gemini_json(parts, timeout=(10, 40), max_retries_per_model=1, min_interval_s=1.5, task_type="light")
    diag = {
        "stage": f"meta_ad_ocr:{ad_id}",
        "ok": bool(res.get("ok")),
        "model": res.get("model"),
        "http_status": res.get("http_status"),
        "error": res.get("error"),
        "attempts": res.get("attempts") or [],
    }
    if res.get("ok") and isinstance(res.get("parsed"), dict):
        return res["parsed"], res.get("token_usage"), diag
    return None, None, diag


def scrape_meta_ads_v5(
    page: Any,
    brand_name: str,
    country: str = "EG",
    max_ads: int = 8,
    page_id: str | None = None,
) -> dict[str, Any]:
    """Query Meta Ad Library (Egypt), capture permanent Supabase Storage ad creatives + Vision OCR offer details."""
    from urllib.parse import quote
    from gemini_client import compress_image_to_jpeg

    if page_id:
        ad_url = (
            f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all"
            f"&country={country}&view_all_page_id={page_id}&search_type=page"
        )
    else:
        ad_url = (
            f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all"
            f"&country={country}&q={quote(brand_name.strip())}"
        )
    ads: list[dict[str, Any]] = []
    status_note = "ok"
    longest_days = 0
    reported_total = 0
    token_entries: list[dict[str, Any]] = []
    gemini_diagnostics: list[dict[str, Any]] = []
    try:
        page.goto(ad_url, wait_until="domcontentloaded", timeout=30000)
        try:
            page.wait_for_function(
                "() => /Library ID:|~?\\d+\\s+results|نتيجة|0 results|no results match/i.test(document.body.innerText || '')",
                timeout=12000,
            )
        except Exception:
            pass
        human_pause(page, 2.0, 3.2)
        body_text = page.inner_text("body") or ""
        m_res = re.search(r"~?([\d,]+)\s+(?:results|نتيجة)", _normalize_digits(body_text), re.IGNORECASE)
        if m_res:
            try:
                reported_total = int(m_res.group(1).replace(",", ""))
            except ValueError:
                reported_total = 0

        if "login" in (page.url or "").lower() or "you must log in" in body_text.lower():
            status_note = "blocked_by_login_wall"
        elif reported_total == 0 and ("0 results" in body_text.lower() or "no results match" in body_text.lower()):
            status_note = "no_active_ads"
        else:
            # Parse ad blocks directly from body_text split by 'Library ID:' (resilient to React class changes)
            blocks = re.split(r"(?=Library ID:\s*\d+)", body_text)
            seen_texts: set[str] = set()
            for blk in blocks:
                if len(ads) >= max_ads:
                    break
                ad_id_m = re.match(r"Library ID:\s*(\d+)", blk.strip())
                if not ad_id_m:
                    continue
                ad_id = ad_id_m.group(1)
                lines = [ln.replace("\u200b", "").strip() for ln in blk.splitlines()]
                lines = [ln for ln in lines if ln]
                started_raw = next((ln.replace("Started running on", "").strip() for ln in lines if "Started running on" in ln), None)
                started_iso = None
                if started_raw:
                    for fmt in ("%b %d, %Y", "%B %d, %Y", "%d %b %Y"):
                        try:
                            dt = datetime.strptime(started_raw, fmt).replace(tzinfo=timezone.utc)
                            started_iso = dt.isoformat()
                            longest_days = max(longest_days, max(0, (datetime.now(timezone.utc) - dt).days))
                            break
                        except ValueError:
                            continue
                copy_lines = [
                    ln for ln in lines
                    if not ln.startswith("Library ID:")
                    and not ln.startswith("Started running on")
                    and ln not in {"Active", "Sponsored", "See ad details", "See summary details", "Platforms", "This ad has multiple versions", "Open Drop-down"}
                    and not re.fullmatch(r"[\d,]+", ln)
                ]
                headline = copy_lines[0][:140] if copy_lines else None
                ad_copy = "\n".join(copy_lines)[:500]
                if not page_id and brand_name.lower() not in blk.lower():
                    continue
                if ad_copy and ad_copy not in seen_texts:
                    seen_texts.add(ad_copy)
                    cta = next((c for c in ["Shop Now", "Learn More", "Send Message", "Order Now", "Sign Up", "Get Offer"] if c.lower() in blk.lower()), None)
                    low_blk = blk.lower()
                    media_type = "carousel" if "multiple versions" in low_blk else ("video" if ("0:0" in low_blk or "video" in low_blk) else "image")
                    ads.append({
                        "ad_id": ad_id,
                        "headline": headline,
                        "ad_text": ad_copy,
                        "cta": cta,
                        "media_type": media_type,
                        "started_at": started_iso,
                        "ad_library_url": ad_url,
                        "ad_image_url": None,
                        "target_offer": None,
                        "offer_details": None,
                    })

            # Capture high-res creative JPEG -> upload to permanent Supabase Storage -> run Vision OCR (up to 3 ads)
            for ad in ads[:3]:
                ad_id = ad.get("ad_id")
                if not ad_id:
                    continue
                raw_img_bytes: bytes | None = None
                try:
                    # Try finding the card containing Library ID and screenshot/fetch its creative image
                    card_info = page.evaluate(
                        """(aid) => {
                            const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
                            let targetNode = null;
                            while (walker.nextNode()) {
                                if ((walker.currentNode.nodeValue || '').includes(aid)) {
                                    targetNode = walker.currentNode.parentElement;
                                    break;
                                }
                            }
                            if (!targetNode) return null;
                            let card = targetNode;
                            for (let i = 0; i < 12 && card && card.parentElement; i++) {
                                const imgs = Array.from(card.querySelectorAll('img')).filter(im => im.naturalWidth >= 180 && im.naturalHeight >= 140);
                                if (imgs.length > 0 && card.getBoundingClientRect().height >= 200) {
                                    imgs.sort((a, b) => (b.naturalWidth * b.naturalHeight) - (a.naturalWidth * a.naturalHeight));
                                    return { imgSrc: imgs[0].currentSrc || imgs[0].src || '', width: imgs[0].naturalWidth, height: imgs[0].naturalHeight };
                                }
                                card = card.parentElement;
                            }
                            return null;
                        }""",
                        str(ad_id),
                    )
                    if card_info and card_info.get("imgSrc") and card_info["imgSrc"].startswith("http"):
                        try:
                            ir = requests.get(card_info["imgSrc"], timeout=12)
                            if ir.ok and len(ir.content) >= 5000:
                                raw_img_bytes = ir.content
                        except Exception:
                            pass
                    if raw_img_bytes is None:
                        # Fallback element screenshot of the ad card
                        loc = page.locator(f"div:has-text('Library ID: {ad_id}')").last
                        if loc.count():
                            card_box = loc.locator("xpath=ancestor::div[.//img][1]")
                            target_el = card_box.first if card_box.count() else loc
                            target_el.scroll_into_view_if_needed(timeout=2000)
                            page.wait_for_timeout(300)
                            raw_img_bytes = target_el.screenshot(type="png")
                except Exception:
                    raw_img_bytes = None

                if raw_img_bytes:
                    jpeg_bytes = compress_image_to_jpeg(raw_img_bytes, max_dim=1024, quality=82)
                    if jpeg_bytes:
                        perm_url = upload_ad_creative_to_storage(jpeg_bytes, brand_name, str(ad_id))
                        if perm_url:
                            ad["ad_image_url"] = perm_url
                        od, tok, diag = _ocr_meta_ad_creative(jpeg_bytes, brand_name, str(ad_id))
                        gemini_diagnostics.append(diag)
                        if tok:
                            token_entries.append(tok)
                        if od:
                            ad["offer_details"] = od
                            if od.get("offer_title"):
                                ad["target_offer"] = str(od["offer_title"])[:160]
    except Exception as exc:
        status_note = f"error: {exc}"
    active_count = max(reported_total, len(ads))
    return {
        "status": status_note,
        "page_id": page_id,
        "ad_library_url": ad_url,
        "active_ads_count": active_count,
        "longest_running_ad_days": longest_days,
        "ads": ads,
        "token_usage_entries": token_entries,
        "gemini_diagnostics": gemini_diagnostics,
    }


_COMBO_MARKER_RE = re.compile(
    r"(?:عائلي|صحاب|للعيلة|كومبو|بوكس|باقة|باكت|ثلاثي|الثلاثي|الماكس|الباشا|السيطرة|الدراويش|الكبير|الدوبامين|دويتو|الدويتو|"
    r"\bcombo\b|\bbundle\b|\bbox\b|\bbucket\b|\bfamily\b|\bsharing\b|(?:ال|(?<!\d))[2-6]\s*x\b|"
    r"[2-6]\s*(?:برجر|بيتزا|حواوشي|كرسبي|ساندوتش|زنجر|سوبر|ريزو|مكرونة|تشيكن|توك|تويستر))",
    re.IGNORECASE,
)

_MAIN_ITEM_COUNT_RE = re.compile(
    r"([2-6])\s*(?:برجر|بيتزا|حواوشي|زنجر|كرسبي|سوبر\s*كرانشي|ساندوتش|ماك\s*اند\s*تشيز|مكرونة|ريزو|بطاطس\s*تويستر|كفتة\s*فرنساوي|كفتة\s*مشوية)",
    re.IGNORECASE,
)

_SINGLE_MAIN_WORD_RE = re.compile(
    r"(?:برجر\s*جامبو|برجر\s*شيدر|حواوشي|زنجر\s*تويست|كرسبي\s*تويستر|كرسبي\s*فرنساوي|سوبر\s*كرانشي|تويستر|ريزو\s*كفتة|ريزو\s*فراخ|(?<!قطع\s)ريزو|بيتزا|ساندوتش)",
    re.IGNORECASE,
)

_FASHION_CAT_RE = re.compile(
    r"(?:wear|fashion|clothing|apparel|accessor|boutique|ملابس|لبس|إكسسوارات|اكسسوارات|أزياء|عناية|ميك\s*اب)",
    re.IGNORECASE,
)


def _extract_numeric_egp_price(raw: Any) -> float | None:
    if isinstance(raw, bool) or raw is None:
        return None
    if isinstance(raw, (int, float)):
        v = float(raw)
        return v if 10.0 <= v <= 50000.0 else None
    norm = _normalize_digits(str(raw))
    m = re.search(r"(\d{2,5}(?:\.\d{1,2})?)", norm)
    if not m:
        return None
    v = float(m.group(1))
    return v if 10.0 <= v <= 50000.0 else None


def _is_multi_main_combo_text(text: str) -> tuple[bool, int]:
    """Detect combos like '1 برجر جامبو + 1 كرسبي تويستر' -> (True, 2) even without '2' or 'كومبو'."""
    norm = _normalize_digits(text or "")
    if "+" not in norm:
        return False, 1
    plus_mains = 0
    for part in norm.split("+"):
        if _SINGLE_MAIN_WORD_RE.search(part):
            plus_mains += 1
    if plus_mains >= 2:
        return True, min(6, plus_mains)
    return False, 1


def _estimate_combo_servings(text: str) -> int:
    """Estimate number of main servings (1..6) inside a combo/group offer description."""
    norm = _normalize_digits(text or "")
    # Single-meal plate heuristic: "4 قطع كفتة + ارز" or "3 قطع كرسبي + ارز" is 1 person
    is_single_plate = bool(re.search(r"\b[2-5]\s*قطع[ة]?\s*(?:كفتة|كرسبي|ستريبس|ستربس|فراخ|بانيه)", norm))
    counted = 0
    for m in _MAIN_ITEM_COUNT_RE.finditer(norm):
        matched_seg = m.group(0)
        # Skip single-piece counts attached to a rice plate
        if "كفتة" in matched_seg and re.search(r"\bقطع\s*كفتة", norm):
            continue
        counted += int(m.group(1))
    if counted >= 2:
        return min(6, counted)
    # Detect explicit multiplier like "4X Bucket" / "ال4X Bucket" / "2x Meal"
    xm = re.search(r"(?:ال|(?<!\d))([2-6])\s*x\b", norm, re.IGNORECASE)
    if xm:
        return int(xm.group(1))
    if is_single_plate:
        return 1
    # Check distinct single-word mains joined with '+' (e.g. "ريزو كفتة + برجر جامبو")
    if "+" in norm:
        plus_mains = 0
        for part in norm.split("+"):
            if _SINGLE_MAIN_WORD_RE.search(part):
                plus_mains += 1
        if plus_mains >= 2:
            return min(6, plus_mains)
    if re.search(r"(?:ثلاثي|الثلاثي|3\s*أفراد|ثلاثة)", norm):
        return 3
    if re.search(r"(?:دويتو|الدويتو|لشخصين|2\s*أفراد|صحاب)", norm):
        return 2
    if re.search(r"(?:عائلي|للعيلة|family)", norm, re.IGNORECASE):
        return 4
    return 1


def compute_price_tier(
    offers_log: list[dict[str, Any]] | None,
    core_products_pricing: list[dict[str, Any]] | None,
    category: str = "",
) -> dict[str, Any]:
    """Compute EGP ``price_tier`` (``$`` / ``$$`` / ``$$$`` / ``None``) excluding archived prices and separating combos."""
    individual_prices: list[float] = []
    combo_normalized_prices: list[float] = []
    excluded_archived = 0

    for item in core_products_pricing or []:
        if not isinstance(item, dict):
            continue
        if item.get("archived_price"):
            excluded_archived += 1
            continue
        val = _extract_numeric_egp_price(item.get("price_egp") if item.get("price_egp") is not None else item.get("price"))
        if val is None:
            continue
        blob = f"{item.get('item') or ''} {item.get('note') or ''} {item.get('section') or ''}"
        if _COMBO_MARKER_RE.search(_normalize_digits(blob)):
            servings = _estimate_combo_servings(blob)
            combo_normalized_prices.append(round(val / servings, 2))
        else:
            individual_prices.append(val)

    _DEDUP_STOPWORDS = {
        "عرض", "عروض", "خاص", "لفترة", "محدودة", "جنيه", "جنية", "egp", "le", "only", "the", "for", "and",
        "بس", "بدل", "فقط", "دلوقت", "ال", "في", "من", "على", "جدا", "جد", "مع", "يا", "بـ", "اليوم",
        "برجر", "هاوس", "house", "burger", "order", "orders", "online", "link", "bio", "see", "less",
        "more", "instead", "welcome", "i'm", "im", "الحق", "قبل", "ما", "يخلص",
    }

    def _offer_tokens(raw_txt: str) -> set[str]:
        norm_t = re.sub(r"[\u064b-\u0652]", "", _normalize_digits(raw_txt)).lower()
        raw_words = re.findall(r"[a-z\u0600-\u06ff][a-z0-9\u0600-\u06ff]{1,}", norm_t)
        out: set[str] = set()
        for w in raw_words:
            if w in _DEDUP_STOPWORDS:
                continue
            if w.startswith("ال") and len(w) > 3 and w[2:] not in _DEDUP_STOPWORDS:
                out.add(w[2:])
            out.add(w)
        return out

    seen_offer_buckets: dict[tuple[bool, int, int], list[tuple[set[str], str]]] = {}
    for off in offers_log or []:
        if not isinstance(off, dict):
            continue
        if off.get("archived_price"):
            excluded_archived += 1
            continue
        val = _extract_numeric_egp_price(off.get("price_egp"))
        if val is None:
            continue
        blob = f"{off.get('title') or ''} {off.get('details_components') or ''}"
        norm_blob = _normalize_digits(blob)
        multi_main_combo, multi_servings = _is_multi_main_combo_text(norm_blob)
        is_combo = (off.get("offer_type") == "باقة / كومبو") or bool(_COMBO_MARKER_RE.search(norm_blob)) or multi_main_combo
        servings = max(_estimate_combo_servings(norm_blob), multi_servings) if is_combo else 1
        plat = str(off.get("source_platform") or "").strip().lower()
        toks = _offer_tokens(str(off.get("title") or "") + " " + str(off.get("details_components") or "")[:120])
        bkey = (is_combo, int(round(val)), servings)
        bucket = seen_offer_buckets.setdefault(bkey, [])
        is_dup = False
        for prev_toks, prev_plat in bucket:
            if toks and prev_toks and (toks & prev_toks):
                is_dup = True
                break
            if is_combo and servings >= 2 and plat and prev_plat and plat != prev_plat:
                is_dup = True
                break
        if is_dup:
            continue
        bucket.append((toks, plat))
        if is_combo:
            combo_normalized_prices.append(round(val / servings, 2))
        else:
            individual_prices.append(val)

    if len(individual_prices) >= 2:
        pool = sorted(individual_prices)
        basis = "individual_items"
    elif combo_normalized_prices and (len(combo_normalized_prices) + len(individual_prices)) >= 2:
        pool = sorted(combo_normalized_prices + individual_prices)
        basis = "combo_per_person_normalized"
    elif individual_prices or combo_normalized_prices:
        pool = sorted(individual_prices + combo_normalized_prices)
        return {
            "price_tier": None,
            "basis": "insufficient_samples",
            "effective_median_egp": round(pool[0], 1),
            "samples_used": len(pool),
            "excluded_archived": excluded_archived,
        }
    else:
        return {
            "price_tier": None,
            "basis": "no_current_prices",
            "effective_median_egp": None,
            "samples_used": 0,
            "excluded_archived": excluded_archived,
        }

    mid = len(pool) // 2
    median_val = pool[mid] if len(pool) % 2 == 1 else (pool[mid - 1] + pool[mid]) / 2.0
    median_val = round(median_val, 1)

    if _FASHION_CAT_RE.search(category or ""):
        tier = "$" if median_val < 350 else ("$$" if median_val <= 900 else "$$$")
    else:
        tier = "$" if median_val < 120 else ("$$" if median_val <= 250 else "$$$")

    return {
        "price_tier": tier,
        "basis": basis,
        "effective_median_egp": median_val,
        "samples_used": len(pool),
        "excluded_archived": excluded_archived,
    }


def build_3layer_payload(scrape_result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Structure raw scrape + Vision + Active Investigator v1.5 output into the 3 Raw Intelligence Layers."""
    about = scrape_result.get("about") or {}
    vision = scrape_result.get("vision") or {}
    inv = scrape_result.get("active_investigator") or {}
    rep_sig = scrape_result.get("reply_signals") or {}
    posts = scrape_result.get("posts") or []
    reels = scrape_result.get("reels") or []
    ads = scrape_result.get("meta_ads") or {}

    from offer_tracker import extract_offers_from_scrape

    offers_log = extract_offers_from_scrape(scrape_result, brand_name=str(scrape_result.get("brand_name") or ""))
    smart_transparency = compute_smart_price_transparency(vision, posts, investigator=inv, offers_log=offers_log)

    merged_mechanics = list(vision.get("active_offer_mechanics") or [])
    for off in offers_log[:12]:
        t = off.get("title")
        if t and t not in merged_mechanics:
            merged_mechanics.append(t)

    # Merge Vision + Active Investigator menu_items (preserving published_at & archived_price)
    combined_menu: list[dict[str, Any]] = []
    seen_menu_keys: dict[tuple[str, str], int] = {}
    for src_item in list(inv.get("menu_items") or []) + list(vision.get("core_products_pricing") or []):
        if not isinstance(src_item, dict):
            continue
        iname = str(src_item.get("item") or "").strip()
        iprice = str(src_item.get("price") or "").strip()
        if not iname or not iprice:
            continue
        num_m = re.search(r"\d+", _normalize_digits(iprice))
        p_norm = num_m.group(0) if num_m else iprice.lower()
        mk = (iname.lower(), p_norm)
        if mk not in seen_menu_keys:
            seen_menu_keys[mk] = len(combined_menu)
            combined_menu.append(dict(src_item))
        else:
            ex_it = combined_menu[seen_menu_keys[mk]]
            if src_item.get("published_at") and not ex_it.get("published_at"):
                ex_it["published_at"] = src_item["published_at"]
            if src_item.get("archived_price"):
                ex_it["archived_price"] = True

    merged_branches = list(dict.fromkeys(list(about.get("branches_mentioned") or []) + list(inv.get("branches") or [])))
    merged_websites = list(dict.fromkeys(list(about.get("websites") or []) + list(rep_sig.get("menu_links_in_replies") or [])))
    merged_phones = list(dict.fromkeys(
        list(scrape_result.get("phones") or [])
        + list(inv.get("phone_numbers") or [])
        + list(rep_sig.get("phones_in_replies") or [])
    ))

    tier_meta = compute_price_tier(
        offers_log=offers_log,
        core_products_pricing=combined_menu[:60],
        category=str(scrape_result.get("detected_category") or scrape_result.get("category") or ""),
    )
    resolved_price_tier = scrape_result.get("price_tier") or tier_meta["price_tier"]

    business_profile = {
        "page_id": scrape_result.get("page_id"),
        "business_model": scrape_result.get("business_model") or "B2C",
        "branches": merged_branches,
        "founded_date": about.get("founded_date") or scrape_result.get("founded_date"),
        "page_age_months": about.get("page_age_months") or scrape_result.get("page_age_months"),
        "operating_hours": about.get("operating_hours"),
        "address": about.get("address") or scrape_result.get("address"),
        "price_tier": resolved_price_tier,
        "price_tier_meta": tier_meta,
        "price_transparency": smart_transparency,
        "core_products_pricing": combined_menu[:60],
        "active_offer_mechanics": merged_mechanics[:25],
        "sales_channels": {
            "phones": merged_phones,
            "websites": merged_websites,
            "delivery_platforms": list(inv.get("delivery_platforms") or []),
            "social_url": scrape_result.get("url"),
            "social_handles": about.get("social_handles") or scrape_result.get("social_handles") or {},
        },
        "bio_cta_audit": clean_bio_cta_text(scrape_result.get("bio")),
        "official_page_check": scrape_result.get("official_page_check") or None,
    }

    total_posts = len(posts)
    reels_count = len(reels) + sum(1 for p in posts if p.get("type") == "reel")
    total_media = total_posts + len(reels)
    local_colors = scrape_result.get("local_colors") or {}
    raw_vdna = dict(vision.get("visual_dna") or {})
    merged_logo_colors = _filter_and_dedupe_hex_colors(
        list(local_colors.get("logo_colors") or []) + list(raw_vdna.get("logo_colors") or []),
        limit=4,
    )
    merged_primary_colors = _filter_and_dedupe_hex_colors(
        merged_logo_colors
        + list(local_colors.get("primary_colors") or [])
        + list(raw_vdna.get("primary_colors") or []),
        limit=4,
    )
    raw_vdna["logo_colors"] = merged_logo_colors
    raw_vdna["primary_colors"] = merged_primary_colors
    if local_colors.get("source"):
        raw_vdna["color_source"] = local_colors["source"]
    reels_pct = round((reels_count / total_media) * 100) if total_media else 0
    if not str(raw_vdna.get("style") or "").strip():
        inferred_style = _infer_local_visual_style(merged_primary_colors, reels_pct, total_posts, reels_count)
        if inferred_style:
            raw_vdna["style"] = inferred_style

    marketing_engine = {
        "visual_dna": raw_vdna,
        "cover_hero_message": vision.get("cover_hero_message"),
        "positioning_usp": about.get("about_snippet") or "",
        "tone": scrape_result.get("tone") or "Egyptian Arabic / Mixed",
        "posting_frequency": f"{total_posts} recent posts, {len(reels)} reels",
        "ghosting_gap_days": scrape_result.get("ghosting_gap_days"),
        "media_mix_ratio": {
            "reels_pct": round((reels_count / total_media) * 100) if total_media else 0,
            "static_pct": round(((total_media - reels_count) / total_media) * 100) if total_media else 0,
        },
        "content_pillars_mix": scrape_result.get("content_pillars_mix") or [],
        "top_video_hooks": [p.get("caption", "")[:100] for p in posts if p.get("caption")][:5],
        "top_reels": reels[:5],
        "offers_log": offers_log,
        "paid_ads_summary": {
            "status": ads.get("status", "not_checked"),
            "active_ads_count": ads.get("active_ads_count", 0),
            "longest_running_ad_days": ads.get("longest_running_ad_days", 0),
            "ad_library_url": ads.get("ad_library_url"),
            "ads_summary": [a.get("headline") or (a.get("ad_text") or "")[:90] for a in (ads.get("ads") or [])[:3]],
        },
    }

    # Multi-platform followers breakdown & merged reels/videos
    fb_foll = scrape_result.get("followers_count") or 0
    ig_data = scrape_result.get("instagram") or {}
    tt_data = scrape_result.get("tiktok") or {}
    followers_breakdown = {}
    if fb_foll or scrape_result.get("platform") == "Facebook":
        followers_breakdown["Facebook"] = fb_foll
    if ig_data:
        followers_breakdown["Instagram"] = ig_data.get("followers_count") or 0
    if tt_data:
        followers_breakdown["TikTok"] = tt_data.get("followers_count") or 0
    if not followers_breakdown:
        followers_breakdown[scrape_result.get("platform", "Social")] = fb_foll

    merged_reels = [
        dict(r, platform=r.get("platform") or "Facebook")
        for r in reels
        if _is_valid_reel_url(r.get("url"))
    ]
    for r_ig in ig_data.get("reels") or []:
        if _is_valid_reel_url(r_ig.get("url")):
            merged_reels.append(dict(r_ig, platform="Instagram"))
    for v_tt in tt_data.get("videos") or []:
        if _is_valid_reel_url(v_tt.get("url")):
            merged_reels.append(dict(v_tt, platform="TikTok"))
    merged_reels.sort(key=lambda x: x.get("views") or 0, reverse=True)
    if scrape_result.get("analyzed_top_reels"):
        marketing_engine["top_reels"] = scrape_result["analyzed_top_reels"][:8]
    else:
        marketing_engine["top_reels"] = merged_reels[:8]

    extra_hooks = []
    for p_ig in ig_data.get("posts") or []:
        if p_ig.get("caption"):
            extra_hooks.append(f"[IG] {p_ig['caption'][:90]}")
    for v_tt in tt_data.get("videos") or []:
        if v_tt.get("caption"):
            extra_hooks.append(f"[TT] {v_tt['caption'][:90]}")
    if extra_hooks:
        marketing_engine["top_video_hooks"] = (marketing_engine["top_video_hooks"] + extra_hooks)[:10]

    followers = sum(v for v in followers_breakdown.values() if isinstance(v, (int, float)))
    avg_likes = round(sum(p.get("likes") or 0 for p in posts) / total_posts, 1) if total_posts else 0
    avg_comments = round(sum(p.get("comments_count") or 0 for p in posts) / total_posts, 1) if total_posts else 0
    eng_rate = round(((avg_likes + avg_comments) / followers) * 100, 2) if followers > 0 and total_posts else 0.0

    raw_comments: list[dict[str, Any]] = []
    seen_comments: set[str] = set()
    brand_name_for_c = str(scrape_result.get("brand_name") or "")
    comment_sources: list[Any] = list(scrape_result.get("raw_comments_collected") or [])
    for p in posts + (ig_data.get("posts") or []) + (scrape_result.get("dom_posts") or []):
        comment_sources.extend(p.get("sample_comments") or [])
    comment_sources.extend(tt_data.get("comments") or [])
    for c in comment_sources:
        norm_c = _normalize_comment_entry(c, brand_name=brand_name_for_c)
        if not norm_c:
            continue
        key = norm_c["text"].lower()
        if key in seen_comments:
            # Upgrade existing entry if incoming has an author and existing doesn't
            for ex in raw_comments:
                if ex["text"].lower() == key and not ex.get("author") and norm_c.get("author"):
                    ex["author"] = norm_c["author"]
                    ex["is_brand_reply"] = ex.get("is_brand_reply") or norm_c.get("is_brand_reply")
                    break
            continue
        seen_comments.add(key)
        raw_comments.append(norm_c)

    reply_stats = compute_reply_behavior(raw_comments, brand_name=brand_name_for_c)

    audience_proof = {
        "followers_breakdown": followers_breakdown,
        "fb_reviews": scrape_result.get("fb_reviews"),
        "google_maps_proof": scrape_result.get("cross_verification") or {},
        "engagement_rate": eng_rate,
        "reply_behavior": reply_stats["reply_behavior"],
        "reply_metrics": {
            "reply_rate_pct": reply_stats["reply_rate_pct"],
            "brand_replies_count": reply_stats["brand_replies_count"],
            "audience_comments_count": reply_stats["audience_comments_count"],
        },
        "operational_pain_points": [],
        "marketing_ux_leaks": [],
        "buying_objections": [],
        "love_triggers": [],
        "reply_signals": rep_sig or {},
        "raw_comments_sample": raw_comments[:25],
    }
    if isinstance(scrape_result.get("marketing_synthesis"), dict) and scrape_result["marketing_synthesis"]:
        audience_proof["marketing_synthesis"] = scrape_result["marketing_synthesis"]

    return {
        "business_profile": business_profile,
        "marketing_engine": marketing_engine,
        "audience_proof": audience_proof,
    }


def detect_snapshot_events(
    prev_snapshot: dict[str, Any] | None,
    curr: dict[str, Any],
) -> list[dict[str, Any]]:
    """Compare current scrape against previous brand_snapshots row and emit market_events."""
    events: list[dict[str, Any]] = []
    curr_ads = curr.get("active_ads_count") or 0
    curr_reels = curr.get("reels") or []
    curr_offers = (curr.get("vision") or {}).get("active_offer_mechanics") or []

    if prev_snapshot:
        prev_ads = prev_snapshot.get("active_ads_count") or 0
        if curr_ads > prev_ads:
            events.append({
                "event_type": "new_ad_launched",
                "severity": "high",
                "title": f"إطلاق حملة إعلانية جديدة ({curr_ads} إعلانات نشطة)",
                "details": {"previous_ads": prev_ads, "current_ads": curr_ads},
            })
        elif prev_ads > 0 and curr_ads == 0:
            events.append({
                "event_type": "ad_stopped",
                "severity": "medium",
                "title": "توقف جميع الإعلانات الممولة النشطة",
                "details": {"previous_ads": prev_ads, "current_ads": 0},
            })

        prev_offers = (prev_snapshot.get("payload") or {}).get("active_offer_mechanics") or []
        if curr_offers and set(curr_offers) != set(prev_offers):
            events.append({
                "event_type": "new_offer_detected",
                "severity": "high",
                "title": f"رصد عرض ترويجي جديد: {curr_offers[0][:60]}",
                "details": {"offers": curr_offers},
            })

    # Viral reel outlier check (> 20k views or > 3x median)
    views_list = [r.get("views") or 0 for r in curr_reels if r.get("views")]
    if views_list:
        top_v = max(views_list)
        avg_v = sum(views_list) / len(views_list)
        if top_v >= 20000 or (len(views_list) >= 3 and top_v >= avg_v * 2.5):
            events.append({
                "event_type": "viral_reel_outlier",
                "severity": "high",
                "title": f"فيديو Reels متفجر المشاهدات ({top_v:,} مشاهدة)",
                "details": {"top_views": top_v, "top_reel_url": curr_reels[0].get("url")},
            })

    return events


_ARABIC_NORM_TABLE = str.maketrans({
    "أ": "ا",
    "إ": "ا",
    "آ": "ا",
    "ة": "ه",
    "ى": "ي",
})


def _normalize_brand_key(name: str) -> str:
    """Normalize Arabic/English brand names for deduplication across punctuation and alef/taa variants."""
    text = (name or "").strip().lower().translate(_ARABIC_NORM_TABLE)
    text = re.sub(r"['’`\".,\-_|/\\()]+", "", text)
    return re.sub(r"\s+", " ", text).strip()


def _extract_social_slug(url: str | None) -> str | None:
    """Extract normalized social handle or profile.php?id=<digits> from FB/IG/TikTok URLs."""
    if not url:
        return None
    raw = str(url).strip()
    m_id = re.search(r"profile\.php\?id=(\d+)", raw, re.IGNORECASE)
    if m_id:
        return f"id:{m_id.group(1)}"
    parsed = urlparse(raw if "://" in raw else f"https://{raw}")
    path = parsed.path.strip("/")
    if not path:
        return None
    first = path.split("/")[0].lstrip("@").lower()
    if first in {"reel", "reels", "watch", "groups", "pages", "share", "p", "ads"}:
        return None
    return first or None


def find_existing_brand_id(
    brand_name: str,
    governorate: str,
    page_id: str | None = None,
    social_urls: list[str] | None = None,
) -> dict[str, Any] | None:
    """Locate an existing brand row by exact name, Facebook page_id, social slug, or normalized name+governorate."""
    # 1. Exact brand_name match
    exact = _supa_request(
        "GET",
        f"brands?brand_name=eq.{requests.utils.quote(brand_name)}&select=*",
    )
    if exact:
        return exact[0]

    # 2. Match by page_id inside brand_dna.business_profile->>page_id
    if page_id:
        dna_hits = _supa_request(
            "GET",
            f"brand_dna?business_profile->>page_id=eq.{requests.utils.quote(str(page_id))}&select=brand_id",
        )
        if dna_hits:
            bid = dna_hits[0]["brand_id"]
            b_rows = _supa_request("GET", f"brands?id=eq.{bid}&select=*")
            if b_rows:
                return b_rows[0]

    # 3. Match by normalized social slug or page_id inside social_metrics
    target_slugs: set[str] = set()
    if page_id:
        target_slugs.add(f"id:{page_id}")
    for u in social_urls or []:
        slug = _extract_social_slug(u)
        if slug:
            target_slugs.add(slug)

    if target_slugs:
        sm_rows = _supa_request("GET", "social_metrics?select=brand_id,handle_or_url") or []
        for row in sm_rows:
            row_slug = _extract_social_slug(row.get("handle_or_url"))
            if row_slug and row_slug in target_slugs:
                b_rows = _supa_request("GET", f"brands?id=eq.{row['brand_id']}&select=*")
                if b_rows:
                    return b_rows[0]

    # 4. Match by normalized brand name + compatible governorate
    norm_target = _normalize_brand_key(brand_name)
    gov_norm = (governorate or "").strip().lower()
    if norm_target:
        all_brands = _supa_request("GET", "brands?select=*") or []
        for row in all_brands:
            if _normalize_brand_key(row.get("brand_name") or "") != norm_target:
                continue
            row_gov = (row.get("governorate") or "").strip().lower()
            if (
                not gov_norm
                or gov_norm in ("auto", "egypt")
                or not row_gov
                or row_gov in ("auto", "egypt")
                or row_gov == gov_norm
            ):
                return row

    return None


def _is_empty_value(val: Any) -> bool:
    if val is None:
        return True
    if isinstance(val, str):
        return val.strip() == ""
    if isinstance(val, (list, dict, set, tuple)):
        return len(val) == 0
    return False


def _merge_lists_non_destructive(existing: list[Any], incoming: list[Any], key_name: str = "") -> list[Any]:
    """Merge non-empty list values without losing historical entries."""
    if not incoming:
        return list(existing)
    if not existing:
        return list(incoming)

    if key_name == "top_reels":
        by_url: dict[str, dict[str, Any]] = {}
        for item in existing + incoming:
            if not isinstance(item, dict):
                continue
            u = str(item.get("url") or "").strip()
            if not u:
                continue
            prev = by_url.get(u)
            if prev is None or (item.get("views") or 0) >= (prev.get("views") or 0):
                merged_item = dict(prev or {})
                for k, v in item.items():
                    if not _is_empty_value(v) or k not in merged_item:
                        merged_item[k] = v
                by_url[u] = merged_item
        merged = sorted(by_url.values(), key=lambda x: x.get("views") or 0, reverse=True)
        return merged[:10]

    if key_name == "core_products_pricing":
        seen_keys: dict[tuple[str, str], dict[str, Any]] = {}
        for item in existing + incoming:
            if isinstance(item, dict):
                raw_name = str(item.get("item") or "").strip().lower()
                raw_p = str(item.get("price") or "").strip().lower()
                num_m = re.search(r"\d+", _normalize_digits(raw_p))
                norm_p = num_m.group(0) if num_m else raw_p
                k = (raw_name, norm_p)
                if k not in seen_keys:
                    seen_keys[k] = dict(item)
                else:
                    cur_it = seen_keys[k]
                    for fld in ("published_at", "section", "note", "price_egp"):
                        if cur_it.get(fld) in (None, "") and item.get(fld) not in (None, ""):
                            cur_it[fld] = item[fld]
                    if item.get("archived_price"):
                        cur_it["archived_price"] = True
        return list(seen_keys.values())[:60]

    if key_name == "raw_comments_sample":
        by_text: dict[str, dict[str, Any]] = {}
        order: list[str] = []
        for item in existing + incoming:
            norm = _normalize_comment_entry(item)
            if not norm:
                continue
            tk = norm["text"].lower()
            if tk not in by_text:
                by_text[tk] = norm
                order.append(tk)
            else:
                if not by_text[tk].get("author") and norm.get("author"):
                    by_text[tk]["author"] = norm["author"]
                if norm.get("is_brand_reply"):
                    by_text[tk]["is_brand_reply"] = True
        return [by_text[k] for k in order][:25]

    out: list[Any] = []
    seen_repr: set[str] = set()
    for item in existing + incoming:
        if _is_empty_value(item):
            continue
        marker = json.dumps(item, sort_keys=True, ensure_ascii=False) if isinstance(item, (dict, list)) else str(item).strip()
        if marker in seen_repr:
            continue
        seen_repr.add(marker)
        out.append(item)

    return out[:30]


def merge_non_destructive(existing: Any, incoming: Any, key_name: str = "") -> Any:
    """Recursively merge incoming scrape/Vision data onto existing brand_dna without overwriting real data with empty values."""
    if _is_empty_value(incoming):
        return existing
    if isinstance(incoming, str) and incoming.strip().lower() == "unknown" and not _is_empty_value(existing):
        return existing
    if _is_empty_value(existing):
        return incoming

    if isinstance(existing, dict) and isinstance(incoming, dict):
        merged = dict(existing)
        for k, v in incoming.items():
            if k == "followers_breakdown" and isinstance(existing.get(k), dict) and isinstance(v, dict):
                fb_merged = dict(existing[k])
                for plat, cnt in v.items():
                    if isinstance(cnt, (int, float)) and cnt > 0:
                        fb_merged[plat] = cnt
                merged[k] = fb_merged
            else:
                merged[k] = merge_non_destructive(existing.get(k), v, key_name=k)
        return merged

    if isinstance(existing, list) and isinstance(incoming, list):
        if key_name == "offers_log":
            from offer_tracker import merge_offers_log
            return merge_offers_log(existing, incoming)
        return _merge_lists_non_destructive(existing, incoming, key_name=key_name)

    return incoming


def _load_saved_social_urls_for_brand(
    brand_name: str,
    governorate: str,
    social_urls: list[str],
) -> dict[str, str]:
    """Fallback lookup of saved FB/IG/TikTok URLs from Supabase ``social_metrics`` by matched ``brand_id``."""
    saved: dict[str, str] = {}
    try:
        ex = find_existing_brand_id(brand_name=brand_name, governorate=governorate, social_urls=social_urls)
        if not ex or not ex.get("id"):
            return saved
        rows = _supa_request("GET", f"social_metrics?brand_id=eq.{ex['id']}&select=platform,handle_or_url") or []
        for r in rows:
            plat = str(r.get("platform") or "").strip().lower()
            u = str(r.get("handle_or_url") or "").strip()
            if plat in ("facebook", "instagram", "tiktok") and u.startswith("http") and plat not in saved:
                saved[plat] = u
    except Exception:
        pass
    return saved


def sync_menu_items_table(
    brand_id: str,
    core_products_pricing: list[dict[str, Any]] | None,
    offers_log: list[dict[str, Any]] | None,
) -> int:
    """Non-destructively sync priced menu items and offers into ``public.menu_items``."""
    existing_rows = _supa_request("GET", f"menu_items?brand_id=eq.{brand_id}&select=item_name,price_egp,is_combo") or []
    existing_keys = {
        (str(r.get("item_name") or "").strip().lower(), round(float(r["price_egp"]), 2) if r.get("price_egp") is not None else -1.0, bool(r.get("is_combo")))
        for r in existing_rows
    }
    to_insert: list[dict[str, Any]] = []
    seen_batch: set[tuple[str, float, bool]] = set()

    for it in core_products_pricing or []:
        if not isinstance(it, dict):
            continue
        name = str(it.get("item") or "").strip()[:180]
        if not name:
            continue
        p_val = _extract_numeric_egp_price(it.get("price_egp") if it.get("price_egp") is not None else it.get("price"))
        orig_val = _extract_numeric_egp_price(it.get("original_price_egp") if it.get("original_price_egp") is not None else it.get("original_price"))
        blob = f"{name} {it.get('note') or ''} {it.get('section') or ''}"
        mm, ms = _is_multi_main_combo_text(blob)
        is_combo = bool(_COMBO_MARKER_RE.search(_normalize_digits(blob))) or mm
        servings = max(_estimate_combo_servings(blob), ms) if is_combo else 1
        k = (name.lower(), round(p_val, 2) if p_val is not None else -1.0, is_combo)
        if k in existing_keys or k in seen_batch:
            continue
        seen_batch.add(k)
        to_insert.append({
            "brand_id": brand_id,
            "item_name": name,
            "section": str(it.get("section") or "").strip()[:80] or None,
            "price_egp": p_val,
            "original_price_egp": orig_val,
            "is_combo": is_combo,
            "servings": servings,
            "published_at": it.get("published_at") or None,
            "archived_price": bool(it.get("archived_price")),
            "source_platform": "menu_vision",
            "evidence_url": it.get("source_url") or None,
        })

    for off in offers_log or []:
        if not isinstance(off, dict):
            continue
        name = str(off.get("title") or "").strip()[:180]
        p_val = _extract_numeric_egp_price(off.get("price_egp"))
        if not name or p_val is None:
            continue
        blob = f"{name} {off.get('details_components') or ''}"
        mm, ms = _is_multi_main_combo_text(blob)
        is_combo = (off.get("offer_type") == "باقة / كومبو") or bool(_COMBO_MARKER_RE.search(_normalize_digits(blob))) or mm
        servings = max(_estimate_combo_servings(blob), ms) if is_combo else 1
        k = (name.lower(), round(p_val, 2), is_combo)
        if k in existing_keys or k in seen_batch:
            continue
        seen_batch.add(k)
        to_insert.append({
            "brand_id": brand_id,
            "item_name": name,
            "section": str(off.get("offer_type") or "عرض").strip()[:80],
            "price_egp": p_val,
            "original_price_egp": None,
            "is_combo": is_combo,
            "servings": servings,
            "published_at": off.get("published_at") or None,
            "archived_price": bool(off.get("archived_price")),
            "source_platform": str(off.get("source_platform") or "offer_tracker")[:60],
            "evidence_url": off.get("source_url") or None,
        })

    if to_insert:
        _supa_request("POST", "menu_items", payload=to_insert)
    return len(to_insert)


def persist_v5_to_supabase(
    brand_name: str,
    scrape_result: dict[str, Any],
    category: str = "uncategorized",
    governorate: str = "Egypt",
    market_role: str = "local_battlefield",
) -> dict[str, Any]:
    """Non-destructively upsert brand, social_metrics (>0 followers), 3-layer brand_dna, snapshots, and events."""
    layers = build_3layer_payload(scrape_result)
    social_urls = [
        u for u in (
            scrape_result.get("url"),
            (scrape_result.get("instagram") or {}).get("url"),
            (scrape_result.get("tiktok") or {}).get("url"),
        ) if u
    ]
    existing_brand = find_existing_brand_id(
        brand_name=brand_name,
        governorate=governorate,
        page_id=scrape_result.get("page_id"),
        social_urls=social_urls,
    )

    resolved_gov = governorate
    if existing_brand and existing_brand.get("governorate") and (not governorate or governorate.lower() in ("auto", "egypt")):
        resolved_gov = existing_brand["governorate"]
    resolved_cat = category
    if existing_brand and existing_brand.get("category") and (not category or category.lower() in ("auto", "uncategorized")):
        resolved_cat = existing_brand["category"]

    # Enforce strict local market rule: Ismailia ONLY -> local_battlefield
    enforced_role = "local_battlefield" if (resolved_gov or "").strip().lower() == "ismailia" else "inspiration_lab"
    incoming_phone = (scrape_result.get("phones") or [None])[0]
    incoming_web = ((scrape_result.get("about") or {}).get("websites") or [None])[0]
    brand_payload: dict[str, Any] = {
        "brand_name": existing_brand["brand_name"] if existing_brand else brand_name,
        "category": resolved_cat,
        "governorate": resolved_gov,
        "market_role": enforced_role,
        "whatsapp_number": incoming_phone or (existing_brand.get("whatsapp_number") if existing_brand else None),
        "website_url": incoming_web or (existing_brand.get("website_url") if existing_brand else None),
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }
    computed_tier = (layers.get("business_profile") or {}).get("price_tier")
    if computed_tier in ("$", "$$", "$$$", "$$$$"):
        brand_payload["price_tier"] = computed_tier
    if existing_brand and existing_brand.get("human_verified") is True:
        brand_payload["human_verified"] = True

    if existing_brand:
        brand_id = existing_brand["id"]
        _supa_request("PATCH", f"brands?id=eq.{brand_id}", payload=brand_payload)
    else:
        inserted = _supa_request(
            "POST",
            "brands",
            payload=brand_payload,
            extra_headers={"Prefer": "return=representation"},
        )
        brand_id = inserted[0]["id"]

    # Upsert social_metrics ONLY when followers_count > 0 (never insert 0 placeholders or overwrite positive counts)
    platform_rows = [
        {
            "platform": scrape_result.get("platform") or "Facebook",
            "followers_count": scrape_result.get("followers_count"),
            "handle_or_url": scrape_result.get("url"),
            "recent_posts": (scrape_result.get("posts") or [])[:6],
            "bio_summary": (scrape_result.get("bio") or "")[:350],
        }
    ]
    if scrape_result.get("instagram"):
        ig = scrape_result["instagram"]
        platform_rows.append({
            "platform": "Instagram",
            "followers_count": ig.get("followers_count"),
            "handle_or_url": ig.get("url"),
            "recent_posts": (ig.get("posts") or [])[:6],
            "bio_summary": (ig.get("bio") or "")[:350],
        })
    if scrape_result.get("tiktok"):
        tt = scrape_result["tiktok"]
        platform_rows.append({
            "platform": "TikTok",
            "followers_count": tt.get("followers_count"),
            "handle_or_url": tt.get("url"),
            "recent_posts": (tt.get("videos") or [])[:6],
            "bio_summary": (tt.get("bio") or "")[:350],
        })

    for pr in platform_rows:
        f_cnt = pr.get("followers_count")
        if not pr.get("handle_or_url") or not isinstance(f_cnt, (int, float)) or f_cnt <= 0:
            continue
        plat = pr["platform"]
        existing_sm = _supa_request(
            "GET",
            f"social_metrics?brand_id=eq.{brand_id}&platform=eq.{requests.utils.quote(plat)}&select=*",
        )
        sm_payload = {
            "brand_id": brand_id,
            "platform": plat,
            "followers_count": int(f_cnt),
            "handle_or_url": pr["handle_or_url"],
            "engagement_rate": layers["audience_proof"]["engagement_rate"],
            "posting_frequency": layers["marketing_engine"]["posting_frequency"],
            "media_mix": layers["marketing_engine"]["media_mix_ratio"],
            "hook_patterns": layers["marketing_engine"]["top_video_hooks"] or (existing_sm[0].get("hook_patterns") if existing_sm else []),
            "recent_posts": pr["recent_posts"] or (existing_sm[0].get("recent_posts") if existing_sm else []),
            "bio_summary": pr["bio_summary"] or (existing_sm[0].get("bio_summary") if existing_sm else ""),
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        if existing_sm:
            _supa_request("PATCH", f"social_metrics?id=eq.{existing_sm[0]['id']}", payload=sm_payload)
        else:
            _supa_request("POST", "social_metrics", payload=sm_payload)

    # Upsert meta_ads (including permanent ad_image_url & OCR offer_details)
    for ad in (scrape_result.get("meta_ads") or {}).get("ads") or []:
        ad_row = {
            "brand_id": brand_id,
            "ad_id": ad.get("ad_id"),
            "headline": ad.get("headline"),
            "ad_text": ad.get("ad_text"),
            "cta": ad.get("cta"),
            "media_type": ad.get("media_type"),
            "started_at": ad.get("started_at"),
            "is_active": True,
            "ad_library_url": ad.get("ad_library_url"),
            "ad_image_url": ad.get("ad_image_url"),
            "target_offer": ad.get("target_offer"),
            "offer_details": ad.get("offer_details"),
            "evidence_source": "auto_scraped",
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        if ad.get("ad_id"):
            _supa_request(
                "POST",
                "meta_ads?on_conflict=ad_id",
                payload=ad_row,
                extra_headers={"Prefer": "resolution=merge-duplicates"},
            )
        else:
            _supa_request("POST", "meta_ads", payload=ad_row)

    # Upsert google_maps_data if Maps match found
    gmaps_place = scrape_result.get("gmaps_place")
    if isinstance(gmaps_place, dict) and (gmaps_place.get("rating") is not None or gmaps_place.get("address")):
        existing_gm = _supa_request(
            "GET",
            f"google_maps_data?brand_id=eq.{brand_id}&select=id,opening_hours,latitude,longitude",
        )
        prev_gm = existing_gm[0] if existing_gm else {}
        gm_payload = {
            "brand_id": brand_id,
            "branch_name": gmaps_place.get("name") or brand_name,
            "rating": gmaps_place.get("rating"),
            "reviews_count": gmaps_place.get("reviews_count"),
            "address": gmaps_place.get("address"),
            "phone": (gmaps_place.get("phones") or [None])[0],
            "google_maps_url": gmaps_place.get("place_url"),
            "opening_hours": gmaps_place.get("opening_hours") or prev_gm.get("opening_hours"),
            "latitude": gmaps_place.get("latitude") if gmaps_place.get("latitude") is not None else prev_gm.get("latitude"),
            "longitude": gmaps_place.get("longitude") if gmaps_place.get("longitude") is not None else prev_gm.get("longitude"),
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        if existing_gm:
            _supa_request("PATCH", f"google_maps_data?id=eq.{existing_gm[0]['id']}", payload=gm_payload)
        else:
            _supa_request("POST", "google_maps_data", payload=gm_payload)

    # Non-destructive upsert of brand_dna with 3 raw intelligence layers
    existing_dna_rows = _supa_request(
        "GET",
        f"brand_dna?brand_id=eq.{brand_id}&select=*",
    )
    existing_dna = existing_dna_rows[0] if existing_dna_rows else {}
    merged_bp = merge_non_destructive(existing_dna.get("business_profile") or {}, layers["business_profile"])
    merged_me = merge_non_destructive(existing_dna.get("marketing_engine") or {}, layers["marketing_engine"])
    merged_ap = merge_non_destructive(existing_dna.get("audience_proof") or {}, layers["audience_proof"])
    merged_top_colors = _filter_and_dedupe_hex_colors(
        list(existing_dna.get("primary_colors") or [])
        + list((merged_me.get("visual_dna") or {}).get("logo_colors") or [])
        + list((merged_me.get("visual_dna") or {}).get("primary_colors") or []),
        limit=4,
    )
    existing_ev_src = existing_dna.get("evidence_source")
    resolved_ev_src = "human_screenshot" if existing_ev_src == "human_screenshot" else (existing_ev_src or "auto_scraped")

    _supa_request(
        "POST",
        "brand_dna?on_conflict=brand_id",
        payload={
            "brand_id": brand_id,
            "primary_colors": merged_top_colors,
            "business_profile": merged_bp,
            "marketing_engine": merged_me,
            "audience_proof": merged_ap,
            "evidence_source": resolved_ev_src,
            "synthesized_at": datetime.now(timezone.utc).isoformat(),
        },
        extra_headers={"Prefer": "resolution=merge-duplicates"},
    )

    # Append-only enriched Snapshot Diff (versioned snapshots inside payload JSONB)
    existing_snaps = _supa_request(
        "GET",
        f"brand_snapshots?brand_id=eq.{brand_id}&order=captured_at.desc&select=id,captured_at,followers_count,active_ads_count,price_transparency,payload",
    ) or []
    prev_snap = existing_snaps[0] if existing_snaps else None
    run_number = len(existing_snaps) + 1
    ops_sum = scrape_result.get("ops_summary") or {}
    snap_payload = {
        "run_number": run_number,
        "evidence_mode": "auto_only",
        "fb_followers": scrape_result.get("followers_count"),
        "ig_followers": (scrape_result.get("instagram") or {}).get("followers_count"),
        "tt_followers": (scrape_result.get("tiktok") or {}).get("followers_count"),
        "posts_count": len(scrape_result.get("posts") or []),
        "reels_count": len(layers["marketing_engine"].get("top_reels") or []),
        "offers_count": len(merged_me.get("offers_log") or []),
        "comments_count": len(merged_ap.get("raw_comments_sample") or []),
        "active_offer_mechanics": layers["business_profile"]["active_offer_mechanics"],
        "completeness_pct": ops_sum.get("completeness_pct"),
        "verdict": ops_sum.get("verdict"),
    }
    snap_hash = hashlib.md5(json.dumps(snap_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    events = detect_snapshot_events(prev_snap, scrape_result)

    _supa_request(
        "POST",
        "brand_snapshots",
        payload={
            "brand_id": brand_id,
            "snapshot_hash": snap_hash,
            "followers_count": scrape_result.get("followers_count"),
            "active_ads_count": scrape_result.get("active_ads_count") or 0,
            "price_transparency": layers["business_profile"]["price_transparency"],
            "payload": snap_payload,
        },
    )
    for ev in events:
        _supa_request(
            "POST",
            "market_events",
            payload={"brand_id": brand_id, **ev},
        )

    menu_items_added = 0
    try:
        menu_items_added = sync_menu_items_table(
            brand_id=brand_id,
            core_products_pricing=merged_bp.get("core_products_pricing") or [],
            offers_log=merged_me.get("offers_log") or [],
        )
    except Exception:
        menu_items_added = 0

    return {"brand_id": brand_id, "events_created": len(events), "events": events, "menu_items_added": menu_items_added}


# ---------------------------------------------------------------------------
# Single-URL Deep Orchestrator
# ---------------------------------------------------------------------------

def _parse_compact_number(raw: str) -> int | None:
    norm = _normalize_digits(raw).replace(",", "").strip().upper()
    m = re.match(r"^([\d.]+)\s*([KM]?)$", norm)
    if not m:
        return None
    mult = 1_000_000 if m.group(2) == "M" else (1_000 if m.group(2) == "K" else 1)
    try:
        return int(float(m.group(1)) * mult)
    except ValueError:
        return None


def _parse_ig_meta_description(html: str) -> dict[str, Any]:
    """Extract follower counts from Instagram og:description / meta description tags."""
    out: dict[str, Any] = {"followers_count": None}
    if not html:
        return out
    m_meta = re.search(
        r'<meta[^>]+(?:property=["\']og:description["\']|name=["\']description["\'])[^>]+content=["\']([^"\']+)["\']',
        html,
        re.IGNORECASE,
    )
    if not m_meta:
        m_meta = re.search(
            r'<meta[^>]+content=["\']([^"\']+)["\'][^>]+(?:property=["\']og:description["\']|name=["\']description["\'])',
            html,
            re.IGNORECASE,
        )
    if not m_meta:
        return out
    desc = _normalize_digits(m_meta.group(1))
    m_foll = re.search(r"([\d.,]+)\s*([KkMm]?)\s*(?:Followers|متابع)", desc, re.IGNORECASE)
    if m_foll:
        raw = m_foll.group(1).replace(",", "")
        unit = m_foll.group(2).upper()
        mult = 1_000_000 if unit == "M" else (1_000 if unit == "K" else 1)
        try:
            out["followers_count"] = int(float(raw) * mult)
        except ValueError:
            pass
    return out


def _extract_ig_embedded_json(html: str, interceptor: GraphQLInterceptor) -> None:
    """Walk embedded <script type='application/json'> payloads inside Instagram HTML."""
    if not html:
        return
    for block in re.findall(r'<script[^>]+type=["\']application/json["\'][^>]*>(.*?)</script>', html, re.S | re.I)[:20]:
        raw = block.strip()
        if not raw.startswith("{"):
            continue
        if not any(k in raw for k in ("follower", "edge_followed_by", "shortcode", "media_type")):
            continue
        try:
            obj = json.loads(raw)
            if isinstance(obj, dict):
                interceptor._walk(obj)
        except Exception:
            continue


def _scrape_instagram_v5(page: Any, ig_url: str, max_posts: int = 8) -> dict[str, Any]:
    """Deep-scrape Instagram profile using an isolated tab + GraphQL/meta/embedded-JSON/instaloader fallbacks."""
    ig_interceptor = GraphQLInterceptor()
    handle = ig_url.rstrip("/").split("/")[-1].lstrip("@")
    out: dict[str, Any] = {
        "platform": "Instagram",
        "url": ig_url,
        "handle": handle,
        "followers_count": None,
        "bio": "",
        "posts": [],
        "reels": [],
        "status": "ok",
    }
    ig_page = None
    owns_page = False
    try:
        try:
            ig_page = page.context.new_page()
            owns_page = True
        except Exception:
            ig_page = page
        ig_interceptor.attach(ig_page)
        ig_page.goto(ig_url, wait_until="domcontentloaded", timeout=30000)
        human_pause(ig_page, 2.5, 4.0)
        cur_url = (ig_page.url or "").lower()
        body = ig_page.inner_text("body") or ""
        html = ig_page.content() or ""
        if (
            "/accounts/login" in cur_url
            or "log in to instagram" in body.lower()
            or "login • instagram" in body.lower()
        ):
            out["status"] = "session_expired_needs_refresh_login"
            out["error"] = "Instagram login wall detected; run REFRESH LOGIN"
            return out

        human_scroll(ig_page, steps=2)
        body = ig_page.inner_text("body") or body
        html = ig_page.content() or html
        _extract_ig_embedded_json(html, ig_interceptor)
        out["bio"] = clean_bio_cta_text(" | ".join([ln.strip() for ln in body.splitlines()[:12] if len(ln.strip()) > 6]), max_len=350)

        if ig_interceptor.followers_candidates:
            out["followers_count"] = max(ig_interceptor.followers_candidates)
        else:
            meta_info = _parse_ig_meta_description(html)
            out["followers_count"] = meta_info.get("followers_count") or _parse_followers_count(body)

        posts = ig_interceptor.deduplicated_posts(limit=max_posts)
        out["posts"] = posts
        out["reels"] = ig_interceptor.reels[:8]

        # T18: Lightweight IG /reels/ DOM play-count sweep when reels have missing/0 views
        if handle and any(not (isinstance(r.get("views"), (int, float)) and r["views"] > 0) for r in out["reels"]):
            try:
                reels_url = f"https://www.instagram.com/{handle}/reels/"
                ig_page.goto(reels_url, wait_until="domcontentloaded", timeout=18000)
                human_pause(ig_page, 1.5, 2.5)
                dom_counts = ig_page.evaluate(
                    """() => {
                        const map = {};
                        for (const a of Array.from(document.querySelectorAll('a[href*="/reel/"], a[href*="/p/"]'))) {
                            const href = a.getAttribute('href') || '';
                            const m = href.match(/\\/(?:reel|p)\\/([A-Za-z0-9_-]+)/);
                            if (!m) continue;
                            const txt = (a.innerText || '').trim();
                            if (txt) map[m[1]] = txt.slice(0, 60);
                        }
                        return map;
                    }"""
                ) or {}
                for r_item in out["reels"]:
                    if isinstance(r_item.get("views"), (int, float)) and r_item["views"] > 0:
                        continue
                    sc_m = re.search(r"/(?:reel|p)/([A-Za-z0-9_-]+)", str(r_item.get("url") or ""))
                    if sc_m and sc_m.group(1) in dom_counts:
                        parsed_v = _parse_compact_count(dom_counts[sc_m.group(1)])
                        if parsed_v and parsed_v > 0:
                            r_item["views"] = parsed_v
                # Mirror backfilled views into posts list
                views_by_url = {r.get("url"): r.get("views") for r in out["reels"] if r.get("url") and r.get("views")}
                for p_item in out["posts"]:
                    if not p_item.get("views") and p_item.get("url") in views_by_url:
                        p_item["views"] = views_by_url[p_item["url"]]
            except Exception:
                pass

        # Guarded Instaloader fallback when Playwright missed followers or posts without login wall
        if (not out["followers_count"] or not out["posts"]) and handle:
            try:
                import instaloader

                loader = instaloader.Instaloader(
                    download_pictures=False,
                    download_videos=False,
                    download_video_thumbnails=False,
                    save_metadata=False,
                    compress_json=False,
                    quiet=True,
                )
                prof = instaloader.Profile.from_username(loader.context, handle)
                if not out["followers_count"] and getattr(prof, "followers", 0):
                    out["followers_count"] = int(prof.followers)
                if not out["bio"] and getattr(prof, "biography", ""):
                    out["bio"] = clean_bio_cta_text(prof.biography, max_len=350)
                if not out["posts"]:
                    il_posts: list[dict[str, Any]] = []
                    for idx, post in enumerate(prof.get_posts()):
                        if idx >= min(max_posts, 6):
                            break
                        entry = {
                            "url": f"https://www.instagram.com/p/{post.shortcode}/",
                            "type": "reel" if post.is_video else "post",
                            "caption": (post.caption or "")[:600],
                            "likes": getattr(post, "likes", None),
                            "comments_count": getattr(post, "comments", None),
                            "views": (
                                int(getattr(post, "video_view_count"))
                                if isinstance(getattr(post, "video_view_count", None), (int, float)) and int(getattr(post, "video_view_count")) > 0
                                else None
                            ),
                            "timestamp": post.date_utc.isoformat() if getattr(post, "date_utc", None) else None,
                            "source": "instaloader_fallback",
                        }
                        il_posts.append(entry)
                        if post.is_video:
                            out["reels"].append(entry)
                    out["posts"] = il_posts
            except Exception:
                pass

        if out["followers_count"] and not out["posts"]:
            out["status"] = "partial_meta_only"
        elif not out["followers_count"] and not out["posts"]:
            out["status"] = "error"
    except Exception as exc:
        out["status"] = "error"
        out["error"] = str(exc)
    finally:
        if ig_page is not None:
            ig_interceptor.detach(ig_page)
            if owns_page:
                try:
                    ig_page.close()
                except Exception:
                    pass
    return out


def _parse_tiktok_rehydration_json(html: str, tt_url: str, max_videos: int = 8) -> dict[str, Any]:
    """Extract TikTok profile stats and video metadata from __UNIVERSAL_DATA_FOR_REHYDRATION__ script JSON."""
    parsed_info: dict[str, Any] = {"followers_count": None, "total_likes": None, "bio": "", "videos": []}
    m = re.search(
        r'<script[^>]+id="__UNIVERSAL_DATA_FOR_REHYDRATION__"[^>]*>(.*?)</script>',
        html or "",
        re.DOTALL | re.IGNORECASE,
    )
    if not m:
        return parsed_info
    try:
        blob = json.loads(m.group(1))
    except Exception:
        return parsed_info

    default_scope = blob.get("__DEFAULT_SCOPE__") or {}
    user_detail = (default_scope.get("webapp.user-detail") or {}).get("userInfo") or {}
    user = user_detail.get("user") or {}
    stats = user_detail.get("stats") or {}
    if stats.get("followerCount") is not None:
        parsed_info["followers_count"] = int(stats["followerCount"])
    if stats.get("heartCount") is not None:
        parsed_info["total_likes"] = int(stats["heartCount"])
    if user.get("signature"):
        parsed_info["bio"] = str(user["signature"])[:350]
    unique_id = user.get("uniqueId") or tt_url.rstrip("/").split("/")[-1].lstrip("@")

    # Collect video items from ItemModule or nested webapp structures
    item_module = blob.get("ItemModule") or default_scope.get("ItemModule") or {}
    vids: list[dict[str, Any]] = []
    if isinstance(item_module, dict):
        for vid_id, node in list(item_module.items())[:max_videos]:
            if not isinstance(node, dict):
                continue
            st = node.get("stats") or {}
            ts = node.get("createTime")
            iso_ts = (
                datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()
                if isinstance(ts, (int, float, str)) and str(ts).isdigit() and int(ts) > 1_000_000_000
                else None
            )
            vids.append({
                "url": f"https://www.tiktok.com/@{unique_id}/video/{vid_id}",
                "views": int(st["playCount"]) if st.get("playCount") else None,
                "likes": int(st["diggCount"]) if st.get("diggCount") is not None else None,
                "comments_count": int(st["commentCount"]) if st.get("commentCount") is not None else None,
                "shares": int(st["shareCount"]) if st.get("shareCount") is not None else None,
                "caption": str(node.get("desc") or "")[:400],
                "timestamp": iso_ts,
                "platform": "TikTok",
                "source": "tiktok_rehydration_json",
            })
    parsed_info["videos"] = vids
    return parsed_info


def _scrape_tiktok_via_ytdlp(tt_url: str, max_videos: int = 8) -> list[dict[str, Any]]:
    """Fallback TikTok video metadata extraction via yt-dlp flat playlist."""
    vids: list[dict[str, Any]] = []
    try:
        import yt_dlp

        opts = {
            "quiet": True,
            "no_warnings": True,
            "extract_flat": "in_playlist",
            "playlistend": max_videos,
            "socket_timeout": 15,
        }
        with yt_dlp.YoutubeDL(opts) as ydl:
            info = ydl.extract_info(tt_url, download=False)
        for entry in (info or {}).get("entries") or []:
            if not isinstance(entry, dict):
                continue
            vurl = entry.get("url") or entry.get("webpage_url")
            if not vurl or not _is_valid_reel_url(str(vurl)):
                continue
            ud = entry.get("upload_date")
            iso_ts = None
            if ud and re.fullmatch(r"\d{8}", str(ud)):
                try:
                    iso_ts = datetime.strptime(str(ud), "%Y%m%d").replace(tzinfo=timezone.utc).isoformat()
                except ValueError:
                    pass
            vids.append({
                "url": str(vurl),
                "views": int(entry["view_count"]) if entry.get("view_count") else None,
                "likes": int(entry["like_count"]) if entry.get("like_count") is not None else None,
                "comments_count": int(entry["comment_count"]) if entry.get("comment_count") is not None else None,
                "shares": int(entry["repost_count"]) if entry.get("repost_count") is not None else None,
                "caption": str(entry.get("title") or entry.get("description") or "")[:400],
                "timestamp": iso_ts,
                "platform": "TikTok",
                "source": "tiktok_ytdlp",
            })
            if len(vids) >= max_videos:
                break
    except Exception:
        pass
    return vids


def _scrape_tiktok_v5(page: Any, tt_url: str, max_videos: int = 8, brand_name: str = "") -> dict[str, Any]:
    """Deep-scrape TikTok profile: rehydration JSON -> DOM -> yt-dlp fallback + top 2 video comments."""
    out: dict[str, Any] = {
        "platform": "TikTok",
        "status": "ok",
        "url": tt_url,
        "handle": tt_url.rstrip("/").split("/")[-1],
        "followers_count": None,
        "total_likes": None,
        "bio": "",
        "videos": [],
        "comments": [],
    }
    try:
        page.goto(tt_url, wait_until="domcontentloaded", timeout=30000)
        human_pause(page, 2.5, 4.0)
        human_scroll(page, steps=2)
        html = page.content() or ""
        body = page.inner_text("body") or ""
        if "captcha" in body.lower() or "verify to continue" in body.lower():
            out["status"] = "bot_wall"

        rehyd = _parse_tiktok_rehydration_json(html, tt_url, max_videos=max_videos)
        out["followers_count"] = rehyd.get("followers_count")
        out["total_likes"] = rehyd.get("total_likes")
        out["bio"] = clean_bio_cta_text(rehyd.get("bio") or " | ".join([ln.strip() for ln in body.splitlines()[:12] if len(ln.strip()) > 6]), max_len=350)
        vids: list[dict[str, Any]] = list(rehyd.get("videos") or [])

        for sel, key in (("[data-e2e='followers-count']", "followers_count"), ("[data-e2e='likes-count']", "total_likes")):
            if out.get(key) is not None:
                continue
            try:
                loc = page.locator(sel).first
                if loc.count():
                    val = _parse_compact_number(loc.inner_text() or "")
                    if val is not None:
                        out[key] = val
            except Exception:
                continue
        if out["followers_count"] is None:
            out["followers_count"] = _parse_followers_count(body)

        if not vids:
            items = page.locator("[data-e2e='user-post-item']")
            for i in range(min(items.count(), max_videos)):
                try:
                    el = items.nth(i)
                    a = el.locator("a").first
                    href = a.get_attribute("href") or ""
                    if not _is_valid_reel_url(href):
                        continue
                    img_alt = ""
                    try:
                        img_el = el.locator("img").first
                        if img_el.count():
                            img_alt = (img_el.get_attribute("alt") or "").strip()
                    except Exception:
                        pass
                    txt = (el.inner_text() or "").strip()
                    views = _parse_compact_number(txt.splitlines()[-1]) if txt.splitlines() else None
                    vids.append({
                        "url": href,
                        "views": views,
                        "likes": None,
                        "comments_count": None,
                        "shares": None,
                        "caption": (img_alt or txt)[:400],
                        "timestamp": None,
                        "platform": "TikTok",
                        "source": "tiktok_dom",
                    })
                except Exception:
                    continue

        if not vids:
            ytdlp_vids = _scrape_tiktok_via_ytdlp(tt_url, max_videos=max_videos)
            if ytdlp_vids:
                vids = ytdlp_vids
                if out["status"] == "bot_wall":
                    out["status"] = "partial"

        # Extract comments from top 2 TikTok videos if not blocked by bot wall
        if vids and out["status"] != "bot_wall":
            top_vids = sorted(vids, key=lambda v: v.get("views") or 0, reverse=True)[:2]
            seen_c: set[str] = set()
            for tv in top_vids:
                try:
                    page.goto(tv["url"], wait_until="domcontentloaded", timeout=22000)
                    human_pause(page, 1.8, 2.8)
                    c_items = page.evaluate(
                        """() => {
                            const out = [];
                            const blocks = Array.from(document.querySelectorAll("[data-e2e='comment-item'], div[class*='DivCommentItemContainer']"));
                            for (const b of blocks.slice(0, 6)) {
                                const authorEl = b.querySelector("[data-e2e='comment-username-1'], a[href*='/@']");
                                const txtEl = b.querySelector("[data-e2e='comment-level-1'], p[data-e2e*='comment']");
                                const author = authorEl ? (authorEl.innerText || '').trim() : '';
                                const body = txtEl ? (txtEl.innerText || '').trim() : '';
                                if (body) out.push({ author, body });
                            }
                            return out;
                        }"""
                    )
                    for row in c_items or []:
                        cleaned = clean_comment_text(row.get("body"))
                        if not _is_valid_comment_line(cleaned) or cleaned.lower() in seen_c:
                            continue
                        seen_c.add(cleaned.lower())
                        author = str(row.get("author") or "").strip()[:80] or None
                        out["comments"].append({
                            "author": author,
                            "text": cleaned,
                            "platform": "TikTok",
                            "is_brand_reply": _is_author_brand_match(author, brand_name),
                            "timestamp": None,
                        })
                except Exception:
                    continue

        out["videos"] = vids
        if not vids and out["status"] == "ok":
            out["status"] = "partial"
    except Exception as exc:
        out["error"] = str(exc)
        out["status"] = "error"
        if not out["videos"]:
            fallback_vids = _scrape_tiktok_via_ytdlp(tt_url, max_videos=max_videos)
            if fallback_vids:
                out["videos"] = fallback_vids
                out["status"] = "partial"
    return out


def _auto_detect_gov_and_cat(result: dict[str, Any], governorate: str, category: str) -> tuple[str, str]:
    """Auto-detect governorate and category when caller leaves them as auto/default."""
    blob = " ".join([
        result.get("address") or "",
        (result.get("about") or {}).get("address") or "",
        result.get("bio") or "",
        (result.get("about") or {}).get("about_snippet") or "",
        (result.get("gmaps_place") or {}).get("address") or "",
    ]).lower()
    gov = governorate
    if not gov or gov.lower() in ("auto", "egypt"):
        for g_name, keys in (
            ("Ismailia", ("ismailia", "ismaillia", "الإسماعيلية", "الاسماعيلية")),
            ("Alexandria", ("alexandria", "الإسكندرية", "الاسكندرية")),
            ("Cairo", ("cairo", "القاهرة", "nasr city", "مدينة نصر", "maadi", "المعادي", "heliopolis")),
            ("Giza", ("giza", "الجيزة", "dokki", "mohandessin", "6th of october")),
        ):
            if any(k in blob for k in keys):
                gov = g_name
                break
        else:
            gov = governorate or "Egypt"

    cat = category
    if not cat or cat.lower() in ("auto", "uncategorized"):
        if any(k in blob for k in ("pizza", "italian", "بيتزا", "باستا")):
            cat = "Pizza & Italian"
        elif any(k in blob for k in ("burger", "fast food", "برجر")):
            cat = "Burgers & Fast Food"
        elif any(k in blob for k in ("cafe", "coffee", "كافيه", "قهوة")):
            cat = "Cafes & Specialty Coffee"
        elif any(k in blob for k in ("men's", "menswear", "بدل", "رجالي")):
            cat = "Men's Clothing"
        elif any(k in blob for k in ("clothing", "fashion", "ملابس", "أزياء")):
            cat = "Clothing & Fashion"
        elif any(k in blob for k in ("dental", "clinic", "أسنان", "عيادة")):
            cat = "Dental & Medical Clinics"
        else:
            cat = category or "uncategorized"
    return gov, cat


_GOV_SYNONYMS: dict[str, tuple[str, ...]] = {
    "ismailia": ("ismailia", "ismaillia", "ismailieh", "الإسماعيلية", "الاسماعيلية", "اسماعيلية", "الاسماعيليه"),
    "cairo": ("cairo", "القاهرة", "القاهره", "nasr city", "مدينة نصر", "maadi", "المعادي", "heliopolis", "مصر الجديدة"),
    "alexandria": ("alexandria", "الإسكندرية", "الاسكندرية", "اسكندرية", "سموحة"),
    "giza": ("giza", "الجيزة", "الجيزه", "dokki", "الدقي", "mohandessin", "المهندسين", "6th of october"),
    "suez": ("suez", "السويس"),
    "port said": ("port said", "بورسعيد"),
    "gharbia": ("gharbia", "الغربية", "الغربيه", "tanta", "طنطا", "qutur", "قطور"),
    "sharqia": ("sharqia", "الشرقية", "الشرقيه", "zagazig", "الزقازيق"),
    "dakahlia": ("dakahlia", "الدقهلية", "الدقهليه", "mansoura", "المنصورة"),
    "beheira": ("beheira", "البحيرة", "البحيره", "damanhour", "دمنهور"),
    "qalyubia": ("qalyubia", "القليوبية", "القليوبيه", "banha", "بنها"),
    "menofia": ("menofia", "المنوفية", "المنوفيه", "shebeen el kom", "شبين الكوم"),
}

_BRAND_STOP_TOKENS = {
    "eg", "egypt", "official", "page", "store", "shop", "restaurant",
    "cafe", "café", "ismailia", "cairo", "alexandria", "the", "and",
    "مطعم", "كافيه", "متجر", "محل", "صفحة", "الاسماعيلية", "الإسماعيلية", "مصر",
}


def _tokenize_brand_name(text: str) -> set[str]:
    norm = re.sub(r"[^\w\u0600-\u06FF]+", " ", (text or "").lower()).strip()
    return {tok for tok in norm.split() if len(tok) >= 2 and tok not in _BRAND_STOP_TOKENS}


def _detect_conflicting_governorates(text: str, target_gov: str) -> tuple[bool, bool]:
    """Return (matches_target_gov, mentions_different_gov)."""
    low = (text or "").lower()
    t_norm = (target_gov or "").strip().lower()
    if not t_norm or t_norm in ("auto", "egypt"):
        return False, False
    target_keys = _GOV_SYNONYMS.get(t_norm, (t_norm,))
    matches_target = any(k in low for k in target_keys)
    mentions_other = False
    for gov_name, keys in _GOV_SYNONYMS.items():
        if gov_name == t_norm:
            continue
        if any(k in low for k in keys):
            mentions_other = True
            break
    return matches_target, mentions_other


def score_official_page_candidate(
    candidate: dict[str, Any],
    brand_name: str,
    governorate: str = "",
) -> float:
    """Score a Facebook Page search candidate for official-brand match (0.0 if rejected)."""
    cand_text = str(candidate.get("text") or "")
    cand_url = str(candidate.get("url") or "").lower()
    if not cand_url or any(bad in cand_url for bad in ("/search/", "/groups/", "/hashtag/", "/events/")):
        return 0.0
    if "not available" in cand_text.lower():
        return 0.0

    brand_tokens = _tokenize_brand_name(brand_name)
    cand_tokens = _tokenize_brand_name(cand_text)
    if brand_tokens:
        overlap = len(brand_tokens & cand_tokens)
        if overlap == 0 or (len(brand_tokens) >= 2 and overlap / len(brand_tokens) < 0.5):
            return 0.0
    else:
        overlap = 1

    matches_gov, other_gov = _detect_conflicting_governorates(cand_text, governorate)
    if other_gov and not matches_gov:
        return 0.0

    followers = int(candidate.get("followers_count") or 0)
    score = (overlap / max(1, len(brand_tokens))) * 50.0
    if matches_gov:
        score += 35.0
    if followers > 0:
        import math
        score += min(45.0, math.log10(max(10, followers)) * 10.0)
    return round(score, 2)


def select_stronger_official_page(
    current_url: str,
    current_followers: int | None,
    candidates: list[dict[str, Any]],
    brand_name: str,
    governorate: str = "",
    page_unavailable: bool = False,
) -> dict[str, Any] | None:
    """Pick a verified larger/more active official Facebook page if strictly better than current."""
    cur_slug = _extract_social_slug(current_url)
    cur_f = int(current_followers or 0)
    best_cand: dict[str, Any] | None = None
    best_score = 0.0

    for cand in candidates or []:
        c_url = str(cand.get("url") or "").strip()
        if not c_url:
            continue
        if cur_slug and _extract_social_slug(c_url) == cur_slug:
            continue
        c_f = int(cand.get("followers_count") or 0)
        if page_unavailable:
            if c_f < 300:
                continue
        else:
            min_required = max(cur_f * 3, cur_f + 2000)
            if c_f < min_required:
                continue
        sc = score_official_page_candidate(cand, brand_name=brand_name, governorate=governorate)
        if sc > best_score:
            best_score = sc
            best_cand = dict(cand, match_score=sc)

    return best_cand if best_score >= 40.0 else None


def verify_official_facebook_page(
    page: Any,
    fb_url: str,
    brand_name: str,
    governorate: str,
    current_followers: int | None,
    body_text: str,
) -> dict[str, Any]:
    """Check FB Page search when the target page looks small/inactive/unavailable and switch only if verified."""
    low = (body_text or "").lower()
    page_unavailable = (
        "this content isn't available" in low
        or "no posts available" in low
        or "page isn't available" in low
    )
    check: dict[str, Any] = {
        "status": "skipped",
        "original_url": fb_url,
        "resolved_url": fb_url,
        "original_followers": current_followers,
        "resolved_followers": current_followers,
        "reason": "Current page already has strong audience signal (>= 3000 followers)",
    }
    if not page_unavailable and isinstance(current_followers, (int, float)) and current_followers >= 3000:
        return check

    search_page = None
    try:
        from urllib.parse import quote

        gov_hint = "" if (not governorate or governorate.lower() in ("auto", "egypt")) else governorate
        query = f"{brand_name} {gov_hint}".strip()
        search_url = f"https://www.facebook.com/search/pages/?q={quote(query)}"
        search_page = page.context.new_page()
        search_page.goto(search_url, wait_until="domcontentloaded", timeout=18000)
        human_pause(search_page, 1.8, 2.8)
        raw_items = search_page.evaluate(
            """() => Array.from(document.querySelectorAll('[role="article"]')).slice(0, 8).map(art => {
                const a = art.querySelector('a[href*="facebook.com/"]');
                if (!a) return null;
                let href = a.href || '';
                if (href.includes('profile.php?id=')) {
                    const m = href.match(/https:\\/\\/[^/]+\\/profile\\.php\\?id=\\d+/);
                    href = m ? m[0] : href;
                } else {
                    href = href.split('?')[0];
                }
                return { url: href, text: (art.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 320) };
            }).filter(Boolean)"""
        )
        candidates: list[dict[str, Any]] = []
        for it in raw_items or []:
            c = dict(it)
            c["followers_count"] = _parse_followers_count(c.get("text") or "")
            candidates.append(c)

        better = select_stronger_official_page(
            current_url=fb_url,
            current_followers=current_followers,
            candidates=candidates,
            brand_name=brand_name,
            governorate=governorate,
            page_unavailable=page_unavailable,
        )
        if better:
            check.update({
                "status": "switched",
                "resolved_url": better["url"],
                "resolved_followers": better.get("followers_count"),
                "match_score": better.get("match_score"),
                "reason": (
                    f"Switched from unavailable/small page ({current_followers or 0} followers) "
                    f"to verified larger official page ({better.get('followers_count') or 0} followers)"
                ),
            })
        else:
            check.update({
                "status": "verified",
                "candidates_checked": len(candidates),
                "reason": "No strictly larger same-governorate official page found",
            })
    except Exception as exc:
        check.update({"status": "error", "reason": f"Official page verification skipped: {exc}"})
    finally:
        if search_page is not None:
            try:
                search_page.close()
            except Exception:
                pass
    return check


def scrape_single_url_v5(
    target_url: str,
    brand_name: str,
    open_context_fn: Any,
    phone_extractor: Any,
    max_posts: int = 8,
    save_db: bool = False,
    category: str = "uncategorized",
    governorate: str = "Egypt",
    market_role: str = "local_battlefield",
) -> dict[str, Any]:
    """Run Multi-Platform Deep Scraper v5.0 (FB + IG + TikTok + Vision + Ads + Maps)."""
    from playwright.sync_api import sync_playwright

    t_run_start = time.perf_counter()
    timings: dict[str, float] = {}
    modules_executed: list[str] = ["deep_scraper_v5"]

    raw_urls = [u.strip() for u in (target_url or "").split(",") if u.strip()]
    fb_url = next((u for u in raw_urls if "facebook.com" in u.lower() or "fb.com" in u.lower()), None)
    ig_url = next((u for u in raw_urls if "instagram.com" in u.lower()), None)
    tt_url = next((u for u in raw_urls if "tiktok.com" in u.lower()), None)

    # Fallback: read saved FB/IG/TikTok URLs from Supabase social_metrics by matched brand_id
    social_fallback_used: list[str] = []
    if not (fb_url and ig_url and tt_url):
        saved_urls = _load_saved_social_urls_for_brand(brand_name=brand_name, governorate=governorate, social_urls=raw_urls)
        if not fb_url and saved_urls.get("facebook"):
            fb_url = saved_urls["facebook"]
            social_fallback_used.append("facebook")
        if not ig_url and saved_urls.get("instagram"):
            ig_url = saved_urls["instagram"]
            social_fallback_used.append("instagram")
        if not tt_url and saved_urls.get("tiktok"):
            tt_url = saved_urls["tiktok"]
            social_fallback_used.append("tiktok")

    primary_url = fb_url or ig_url or tt_url or target_url

    is_ig = primary_url == ig_url and not fb_url
    platform = "Instagram" if is_ig else ("TikTok" if (primary_url == tt_url and not fb_url) else "Facebook")
    result: dict[str, Any] = {
        "version": "5.0",
        "brand_name": brand_name,
        "platform": platform,
        "url": primary_url,
        "followers_count": None,
        "phones": [],
        "bio": "",
        "posts": [],
        "reels": [],
        "about": {},
        "vision": {},
        "active_ads_count": 0,
        "rate_limit_triggered": False,
        "timings": timings,
    }

    with sync_playwright() as p:
        browser_or_ctx, ctx = open_context_fn(p, headless=True)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        interceptor = GraphQLInterceptor()
        interceptor.attach(page)
        try:
            t_fb = time.perf_counter()
            page.goto(primary_url, wait_until="domcontentloaded", timeout=35000)
            try:
                page.wait_for_selector("h1", timeout=12000)
            except Exception:
                pass
            human_pause(page, 2.5, 4.0)

            guard_msg = check_rate_limit_guard(page)
            if guard_msg:
                result["rate_limit_triggered"] = True
                result["error"] = guard_msg
                timings["facebook_s"] = round(time.perf_counter() - t_fb, 2)
                timings["total_s"] = round(time.perf_counter() - t_run_start, 2)
                return result

            # 0. T16 Official Facebook Page Check (switch if supplied page is unavailable or much smaller than official)
            if platform == "Facebook":
                pre_body = ""
                try:
                    pre_body = page.inner_text("body") or ""
                except Exception:
                    pre_body = ""
                pre_followers = (
                    max(interceptor.followers_candidates)
                    if interceptor.followers_candidates
                    else _parse_followers_count(pre_body)
                )
                page_check = verify_official_facebook_page(
                    page=page,
                    fb_url=primary_url,
                    brand_name=brand_name,
                    governorate=governorate,
                    current_followers=pre_followers,
                    body_text=pre_body,
                )
                result["official_page_check"] = page_check
                if page_check.get("status") == "switched" and page_check.get("resolved_url") != primary_url:
                    primary_url = page_check["resolved_url"]
                    result["url"] = primary_url
                    interceptor.clear()
                    page.goto(primary_url, wait_until="domcontentloaded", timeout=35000)
                    try:
                        page.wait_for_selector("h1", timeout=12000)
                    except Exception:
                        pass
                    human_pause(page, 2.0, 3.2)
                    modules_executed.append("official_page_verifier")

            # 1. Capture clean header/cover/logo screenshot BEFORE any scrolling
            header_shot = capture_header_screenshot(page, brand_name)
            avatar_url = None
            try:
                avatar_url = page.evaluate(
                    """() => {
                        const imgs = Array.from(document.querySelectorAll('image, img'));
                        for (const el of imgs) {
                            const src = el.getAttribute('xlink:href') || el.getAttribute('src') || '';
                            const r = el.getBoundingClientRect();
                            if (src.startsWith('http') && r.width >= 72 && r.width <= 260 && r.height >= 72 && r.height <= 260 && r.top >= 40 && r.top <= 480) {
                                return src;
                            }
                        }
                        return null;
                    }"""
                )
            except Exception:
                avatar_url = None
            result["local_colors"] = extract_brand_colors_local(header_shot, avatar_url=avatar_url)
            modules_executed.append("pillow_colors")

            human_scroll(page, steps=5)
            page.wait_for_timeout(1200)
            expanded_clicks = expand_captions_and_comments(page, max_clicks=12)
            result["expanded_clicks"] = expanded_clicks

            body_text = page.inner_text("body") or ""
            try:
                intro_hrefs = page.eval_on_selector_all("a[href]", "els => els.slice(0, 140).map(e => e.href)")
            except Exception:
                intro_hrefs = []
            result["phones"] = phone_extractor(body_text)
            result["bio"] = clean_bio_cta_text(" | ".join([ln.strip() for ln in body_text.splitlines()[:15] if len(ln.strip()) > 10]), max_len=400)
            result["fb_reviews"] = _extract_fb_reviews(body_text)
            result["address"] = _extract_address(body_text)
            result["social_handles"] = _extract_social_handles(body_text, intro_hrefs)
            bio_founded, bio_age = _parse_creation_age_and_founded(body_text)
            if bio_founded:
                result["founded_date"] = bio_founded
            if bio_age is not None:
                result["page_age_months"] = bio_age

            if interceptor.followers_candidates:
                result["followers_count"] = max(interceptor.followers_candidates)
            else:
                result["followers_count"] = _parse_followers_count(body_text)

            # 1-time safe retry if FB main page loaded transiently without followers count
            if platform == "Facebook" and not result.get("followers_count"):
                try:
                    page.wait_for_timeout(2000)
                    page.reload(wait_until="domcontentloaded", timeout=25000)
                    page.wait_for_timeout(2500)
                    retry_body = page.inner_text("body") or ""
                    if len(retry_body) > len(body_text):
                        body_text = retry_body
                    if interceptor.followers_candidates:
                        result["followers_count"] = max(interceptor.followers_candidates)
                    else:
                        result["followers_count"] = _parse_followers_count(body_text)
                except Exception:
                    pass

            # 2. Capture DOM posts (resilient multi-selector) + structured comments while still on the main feed page
            dom_posts = _extract_fb_dom_posts(page, base_url=target_url, max_posts=max_posts) if platform == "Facebook" else []
            fb_dom_comments = _extract_fb_dom_comments(page, brand_name=brand_name, limit=20) if platform == "Facebook" else []

            # 3. Capture up to 2 post/offer screenshots & run Gemini Vision (+ v1.5 Active Investigator <= 12 high-signal images)
            t_vis = time.perf_counter()
            post_shots = capture_post_screenshots(page, brand_name, max_posts=2)
            all_shots = ([header_shot] if header_shot else []) + post_shots
            result["vision"] = analyze_screenshots_with_gemini(all_shots, brand_name)
            modules_executed.append("gemini_vision")

            if platform == "Facebook":
                try:
                    from active_investigator import (
                        MAX_INVESTIGATOR_IMAGES,
                        analyze_investigator_graphics_with_gemini,
                        collect_active_investigator_images,
                    )

                    inv_bundle = collect_active_investigator_images(
                        ctx=ctx,
                        main_page=page,
                        primary_url=primary_url,
                        max_total_images=MAX_INVESTIGATOR_IMAGES,
                    )
                    inv_mining = analyze_investigator_graphics_with_gemini(
                        items=inv_bundle.get("items") or [],
                        brand_name=brand_name,
                        phone_extractor=phone_extractor,
                    )
                    result["active_investigator"] = {
                        "stats": inv_bundle.get("stats") or {},
                        **inv_mining,
                    }
                    if inv_mining.get("phone_numbers"):
                        result["phones"] = list(dict.fromkeys(result["phones"] + inv_mining["phone_numbers"]))
                    modules_executed.append("active_investigator_v1_5")
                except Exception as inv_exc:
                    result["active_investigator"] = {"ok": False, "error": str(inv_exc)[:180], "offers": [], "menu_items": []}
            timings["vision_s"] = round(time.perf_counter() - t_vis, 2)

            # 4. Extract Page ID & Deep Tab Crawling (FB About + Transparency + Reviews + Reels)
            page_id = _extract_facebook_page_id(page, primary_url, interceptor) if platform == "Facebook" else None
            result["page_id"] = page_id
            if platform == "Facebook":
                result["about"] = crawl_about_and_transparency(page, primary_url, phone_extractor)
                result["phones"] = list(dict.fromkeys(result["phones"] + (result["about"].get("phones") or [])))
                if not result.get("fb_reviews") and result["about"].get("fb_reviews"):
                    result["fb_reviews"] = result["about"]["fb_reviews"]
                # Auto-discover IG / TikTok handles by merging Main Intro + About + Linktree bio hubs
                bio_hub_urls = _extract_bio_hub_urls(
                    body_text + "\n" + "\n".join(result["about"].get("websites") or []),
                    intro_hrefs,
                )
                linktree_handles = _resolve_linktree_handles(bio_hub_urls) if bio_hub_urls else {}
                all_handles = _merge_social_handles(
                    result.get("social_handles"),
                    result["about"].get("social_handles"),
                    linktree_handles,
                )
                result["social_handles"] = all_handles
                if not ig_url and all_handles.get("instagram"):
                    ig_url = all_handles["instagram"][0]
                if not tt_url and all_handles.get("tiktok"):
                    tt_url = all_handles["tiktok"][0]
            if platform in ("Facebook", "Instagram"):
                result["reels"] = crawl_reels_tab(page, primary_url, interceptor)
            timings["facebook_s"] = round(time.perf_counter() - t_fb, 2)
            result["discovered_handles"] = {
                "instagram": bool(ig_url),
                "tiktok": bool(tt_url),
                "configured_or_fallback": social_fallback_used,
            }

            # 4b. Cross-Platform Instagram & TikTok Deep Scrape
            if ig_url and platform != "Instagram":
                t_ig = time.perf_counter()
                result["instagram"] = _scrape_instagram_v5(page, ig_url, max_posts=max_posts)
                timings["instagram_s"] = round(time.perf_counter() - t_ig, 2)
                modules_executed.append("instagram_scraper")
            if tt_url and platform != "TikTok":
                t_tt = time.perf_counter()
                result["tiktok"] = _scrape_tiktok_v5(page, tt_url, max_videos=max_posts, brand_name=brand_name)
                timings["tiktok_s"] = round(time.perf_counter() - t_tt, 2)
                modules_executed.append("tiktok_scraper")

            # 5. Meta Ad Library (EG) check using exact view_all_page_id when available
            t_ads = time.perf_counter()
            meta_ads_res = scrape_meta_ads_v5(page, brand_name, country="EG", max_ads=8, page_id=page_id)
            result["meta_ads"] = meta_ads_res
            result["active_ads_count"] = meta_ads_res.get("active_ads_count", 0)
            timings["meta_ads_s"] = round(time.perf_counter() - t_ads, 2)
            modules_executed.append("meta_ad_library")

            gql_posts = interceptor.deduplicated_posts(limit=max_posts)
            result["dom_posts"] = dom_posts
            result["posts"] = gql_posts if gql_posts else dom_posts
            # Always preserve structured GraphQL, FB DOM, IG, and TikTok comments
            collected_comments: list[dict[str, Any]] = []
            seen_c_keys: set[str] = set()
            all_raw_comments: list[Any] = list(fb_dom_comments)
            for p_item in (gql_posts or []) + (dom_posts or []) + ((result.get("instagram") or {}).get("posts") or []):
                all_raw_comments.extend(p_item.get("sample_comments") or [])
            all_raw_comments.extend((result.get("tiktok") or {}).get("comments") or [])
            for c in all_raw_comments:
                norm_c = _normalize_comment_entry(c, brand_name=brand_name)
                if not norm_c:
                    continue
                ck = norm_c["text"].lower()
                if ck in seen_c_keys:
                    for ex in collected_comments:
                        if ex["text"].lower() == ck and not ex.get("author") and norm_c.get("author"):
                            ex["author"] = norm_c["author"]
                            ex["is_brand_reply"] = ex.get("is_brand_reply") or norm_c.get("is_brand_reply")
                            break
                    continue
                seen_c_keys.add(ck)
                collected_comments.append(norm_c)
            result["raw_comments_collected"] = collected_comments[:25]
            try:
                from active_investigator import inspect_reply_signals

                rep_signals = inspect_reply_signals(
                    comments=result["raw_comments_collected"],
                    brand_name=brand_name,
                    phone_extractor=phone_extractor,
                )
                result["reply_signals"] = rep_signals
                if rep_signals.get("phones_in_replies"):
                    result["phones"] = list(dict.fromkeys(result["phones"] + rep_signals["phones_in_replies"]))
            except Exception:
                result["reply_signals"] = {}
        except Exception as exc:
            result["error"] = str(exc)
        finally:
            try:
                browser_or_ctx.close()
            except Exception:
                pass

    # 6. Google Maps lookup + Auto-detect governorate & category
    det_gov, det_cat = _auto_detect_gov_and_cat(result, governorate, category)
    maps_places: list[dict[str, Any]] = []
    if not result.get("rate_limit_triggered"):
        t_maps = time.perf_counter()
        try:
            from scrapers import scrape_maps

            maps_query = f"{brand_name} {det_gov}" if det_gov not in ("Egypt", "auto") else f"{brand_name} Egypt"
            maps_places = scrape_maps(maps_query, max_places=3) or []
            if maps_places:
                result["gmaps_place"] = maps_places[0]
                det_gov, det_cat = _auto_detect_gov_and_cat(result, det_gov, det_cat)
            modules_executed.append("google_maps")
        except Exception:
            maps_places = []
        timings["maps_s"] = round(time.perf_counter() - t_maps, 2)

    result["detected_governorate"] = det_gov
    result["detected_category"] = det_cat
    result["cross_verification"] = cross_verify_brand_sources(result, maps_places=maps_places)

    # 7. Deep Video/Reel Content Analysis (top 2 valid Reels across platforms)
    t_vid = time.perf_counter()
    try:
        from video_analyzer import analyze_top_reels

        candidate_reels: list[dict[str, Any]] = []
        for r_item in result.get("reels") or []:
            if _is_valid_reel_url(r_item.get("url")):
                candidate_reels.append(dict(r_item, platform=r_item.get("platform") or "Facebook"))
        for r_ig in (result.get("instagram") or {}).get("reels") or []:
            if _is_valid_reel_url(r_ig.get("url")):
                candidate_reels.append(dict(r_ig, platform="Instagram"))
        for v_tt in (result.get("tiktok") or {}).get("videos") or []:
            if _is_valid_reel_url(v_tt.get("url")):
                candidate_reels.append(dict(v_tt, platform="TikTok"))
        candidate_reels.sort(key=lambda x: x.get("views") or 0, reverse=True)
        # Guarantee up to 1 top TikTok video slot among top analyzed reels when TikTok videos exist
        tt_cands = [c for c in candidate_reels if c.get("platform") == "TikTok"]
        non_tt_cands = [c for c in candidate_reels if c.get("platform") != "TikTok"]
        if tt_cands:
            prioritized = non_tt_cands[:2] + tt_cands[:1] + non_tt_cands[2:] + tt_cands[1:]
        else:
            prioritized = candidate_reels
        total_foll = sum(
            v for v in (
                result.get("followers_count") or 0,
                (result.get("instagram") or {}).get("followers_count") or 0,
                (result.get("tiktok") or {}).get("followers_count") or 0,
            ) if isinstance(v, (int, float)) and v > 0
        ) or result.get("followers_count")
        analyzed_reels, video_tokens = analyze_top_reels(
            prioritized[:8],
            brand_name=brand_name,
            followers_count=total_foll,
            max_analyze=3,
        )
        result["analyzed_top_reels"] = analyzed_reels
        result["video_token_usage"] = video_tokens
        if analyzed_reels:
            modules_executed.append("video_analyzer")
    except Exception:
        result["analyzed_top_reels"] = []
        result["video_token_usage"] = []
    timings["video_s"] = round(time.perf_counter() - t_vid, 2)

    token_entries: list[dict[str, Any]] = []
    vis_tok = (result.get("vision") or {}).get("token_usage")
    if isinstance(vis_tok, dict) and vis_tok:
        token_entries.append(vis_tok)
    token_entries.extend((result.get("active_investigator") or {}).get("token_usage_entries") or [])
    token_entries.extend((result.get("meta_ads") or {}).get("token_usage_entries") or [])
    token_entries.extend(result.get("video_token_usage") or [])
    result["token_usage_entries"] = token_entries

    skills_used = ["power-of-now-marketing-rules"]
    if result.get("analyzed_top_reels"):
        skills_used.append("video")
    result["skills_used"] = skills_used
    result["skills_skipped"] = ["frontend-design", "web-design-guidelines", "brainstorming"]
    result["modules_executed"] = modules_executed

    result["three_layers"] = build_3layer_payload(result)
    if ((result["three_layers"].get("marketing_engine") or {}).get("offers_log")):
        modules_executed.append("offer_tracker")

    # 8. Wing 3 Marketing Synthesizer (Draft Target Personas & Consumer Insights under Citation Contract)
    t_syn = time.perf_counter()
    try:
        from marketing_synthesizer import synthesize_personas_and_insights

        synthesis, syn_tok, syn_diag = synthesize_personas_and_insights(
            brand_name=brand_name,
            category=det_cat,
            governorate=det_gov,
            three_layers=result["three_layers"],
            scrape_result=result,
        )
        result["marketing_synthesis"] = synthesis
        result["three_layers"].setdefault("audience_proof", {})["marketing_synthesis"] = synthesis
        result["marketing_synthesis_diagnostic"] = syn_diag
        if isinstance(syn_tok, dict) and syn_tok:
            token_entries.append(syn_tok)
            result["token_usage_entries"] = token_entries
        if syn_diag.get("ok"):
            modules_executed.append("marketing_synthesizer")
            if "product-marketing" not in skills_used:
                skills_used.append("product-marketing")
            result["skills_used"] = skills_used
    except Exception as exc:
        result["marketing_synthesis_diagnostic"] = {
            "stage": "marketing_synthesizer",
            "ok": False,
            "model": None,
            "http_status": None,
            "error": str(exc)[:180],
            "attempts": [],
        }
    timings["synthesis_s"] = round(time.perf_counter() - t_syn, 2)

    try:
        from ops_validator import evaluate_scrape_run

        pre_card = evaluate_scrape_run(result)
        result["ops_summary"] = {
            "completeness_pct": pre_card.get("completeness_pct"),
            "verdict": pre_card.get("verdict"),
        }
    except Exception:
        result["ops_summary"] = {}

    if save_db and not result.get("rate_limit_triggered"):
        result["supabase_sync"] = persist_v5_to_supabase(
            brand_name=brand_name,
            scrape_result=result,
            category=det_cat,
            governorate=det_gov,
            market_role=market_role,
        )
        modules_executed.append("supabase_upsert")

    timings["total_s"] = round(time.perf_counter() - t_run_start, 2)
    return result


def scrape_single_url_v5_default(
    target_url: str,
    brand_name: str,
    max_posts: int = 8,
    save_db: bool = False,
    category: str = "uncategorized",
    governorate: str = "Egypt",
    market_role: str = "local_battlefield",
) -> dict[str, Any]:
    """Subprocess-safe wrapper for ``scrape_single_url_v5`` using default Playwright & phone extractor."""
    from scrapers import _open_browser_context, extract_egyptian_phones

    return scrape_single_url_v5(
        target_url=target_url,
        brand_name=brand_name,
        open_context_fn=_open_browser_context,
        phone_extractor=extract_egyptian_phones,
        max_posts=max_posts,
        save_db=save_db,
        category=category,
        governorate=governorate,
        market_role=market_role,
    )
