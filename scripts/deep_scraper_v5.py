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
from urllib.parse import urlparse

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

    def _on_response(self, response: Any) -> None:
        try:
            url = (response.url or "").lower()
            if response.status != 200:
                return
            if not any(
                tok in url
                for tok in ("graphql", "/api/v1/", "web_profile_info", "bulk-route-definitions")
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
            views = node.get("video_view_count") or node.get("play_count")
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
                "views": int(views) if isinstance(views, int) else None,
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
            permalink = node.get("permalink_url") or node.get("url")
            self.posts.append({
                "url": permalink,
                "type": "reel" if node.get("is_video") else "post",
                "caption": (fb_msg or "")[:600],
                "likes": int(reactions) if isinstance(reactions, int) else None,
                "comments_count": int(comments) if isinstance(comments, int) else None,
                "views": node.get("video_view_count"),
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


def _extract_social_handles(text: str, hrefs: list[str] | None = None) -> dict[str, list[str]]:
    """Extract Instagram, TikTok, X/Twitter, and YouTube links/handles."""
    blob = (text or "") + "\n" + "\n".join(hrefs or [])
    handles: dict[str, list[str]] = {}
    for plat, pat in (
        ("instagram", r"https?://(?:www\.)?instagram\.com/[A-Za-z0-9_.-]+/?"),
        ("tiktok", r"https?://(?:www\.|vm\.)?tiktok\.com/@[A-Za-z0-9_.-]+/?"),
        ("x", r"https?://(?:www\.)?(?:twitter\.com|x\.com)/[A-Za-z0-9_]+/?"),
        ("youtube", r"https?://(?:www\.)?(?:youtube\.com|youtu\.be)/(?:@|channel/|c/)?[A-Za-z0-9_.-]+"),
    ):
        found = list(dict.fromkeys(re.findall(pat, blob, re.IGNORECASE)))
        if found:
            handles[plat] = found[:3]
    return handles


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


def crawl_reels_tab(page: Any, base_url: str, interceptor: GraphQLInterceptor) -> list[dict[str, Any]]:
    """Visit /reels tab to capture Reel views and top outlier videos."""
    clean = base_url.rstrip("/").split("?")[0]
    reels_url = f"{clean}/reels"
    reels: list[dict[str, Any]] = []
    try:
        page.goto(reels_url, wait_until="domcontentloaded", timeout=25000)
        human_pause(page, 2.2, 4.0)
        human_scroll(page, steps=2)

        # Merge GraphQL-captured reels first
        if interceptor.reels:
            reels.extend(interceptor.reels[:8])

        # DOM fallback for Reel links & view counts (e.g. 12.5K views)
        anchors = page.locator("a[href*='/reel/']")
        seen_urls = {r.get("url") for r in reels if r.get("url")}
        for i in range(min(anchors.count(), 12)):
            try:
                href = anchors.nth(i).get_attribute("href") or ""
                if href.startswith("/"):
                    parsed = urlparse(base_url)
                    href = f"{parsed.scheme}://{parsed.netloc}{href}"
                href = href.split("?")[0]
                if not href or href in seen_urls:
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
                reels.append({"url": href, "views": views, "label": txt[:80], "source": "dom_reels_tab"})
            except Exception:
                continue
    except Exception:
        pass
    return sorted(reels, key=lambda x: x.get("views") or 0, reverse=True)[:8]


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


def capture_post_screenshots(page: Any, slug: str, max_posts: int = 3) -> list[str]:
    """Capture up to 3 post/offer media screenshots (02_post.png..04_post.png) from top feed posts."""
    _SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", slug)[:40] or "brand"
    paths: list[str] = []
    try:
        articles = page.locator("div[role='article'], article")
        captured = 0
        for i in range(min(articles.count(), 10)):
            if captured >= max_posts:
                break
            try:
                el = articles.nth(i)
                if el.locator("img").count() == 0:
                    continue
                el.scroll_into_view_if_needed(timeout=2000)
                page.wait_for_timeout(450)
                shot_path = _SCREENSHOT_DIR / f"{safe_slug}_{captured + 2:02d}_post.png"
                el.screenshot(path=str(shot_path))
                paths.append(str(shot_path))
                captured += 1
            except Exception:
                continue
    except Exception:
        pass
    return paths


def analyze_screenshots_with_gemini(image_paths: list[str], brand_name: str) -> dict[str, Any]:
    """Send labeled header + post screenshots to Gemini Vision for strict commercial/visual JSON."""
    _load_dotenv_if_present()
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return {
            "vision_status": "skipped_no_api_key",
            "screenshots": image_paths,
            "cover_hero_message": None,
            "visual_dna": {"logo_colors": [], "primary_colors": []},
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
                "2. visual_dna: { logo_colors: [hex], primary_colors: [hex], photography_quality: 'high'|'medium'|'low', style: string }. "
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
        try:
            raw = Path(p).read_bytes()
            label = (
                "Image 1 = Page Header / Cover Banner / Brand Logo & Bio:"
                if idx == 0
                else f"Image {idx + 1} = Recent Product / Offer Post:"
            )
            parts.append({"text": label})
            parts.append({
                "inline_data": {
                    "mime_type": "image/png",
                    "data": base64.b64encode(raw).decode("ascii"),
                }
            })
            loaded_count += 1
        except OSError:
            continue

    if loaded_count == 0:
        return {"vision_status": "no_readable_images", "screenshots": image_paths}

    models_to_try = ("gemini-2.5-flash-lite", "gemini-flash-latest", "gemini-3-flash-preview")
    last_err: Exception | None = None
    for model_name in models_to_try:
        endpoint = (
            "https://generativelanguage.googleapis.com/v1beta/models/"
            f"{model_name}:generateContent"
        )
        try:
            resp = requests.post(
                endpoint,
                headers={"x-goog-api-key": api_key},
                json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
                },
                timeout=60,
            )
            if resp.status_code in (404, 429, 503):
                last_err = requests.HTTPError(f"{resp.status_code} for {model_name}")
                continue
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            parsed["vision_status"] = f"analyzed ({model_name})"
            parsed["screenshots"] = image_paths
            return parsed
        except Exception as exc:
            last_err = exc
            continue

    return {
        "vision_status": f"error: {last_err}",
        "screenshots": image_paths,
        "cover_hero_message": None,
        "visual_dna": {"logo_colors": [], "primary_colors": []},
        "core_products_pricing": [],
        "price_transparency": "unknown",
        "active_offer_mechanics": [],
    }


def compute_smart_price_transparency(vision: dict[str, Any], posts: list[dict[str, Any]]) -> str:
    """Combine Vision/caption prices + comment price-inquiries into public | mixed | hidden_dm | unknown."""
    vision_prices = vision.get("core_products_pricing") or []
    price_re = re.compile(r"(?:\d{2,5}\s*(?:جنيه|ج\.م|جم|egp|le|l\.e)|\b(?:egp|le)\s*\d{2,5})", re.IGNORECASE)
    inquiry_re = re.compile(r"(?:بكام|السعر|سعره|سعرها|how much|what is the price|price\?)", re.IGNORECASE)

    caption_has_price = any(price_re.search(_normalize_digits(p.get("caption") or "")) for p in posts)
    has_prices = bool(vision_prices) or caption_has_price

    inquiry_hits = 0
    for p in posts:
        text_blob = (p.get("caption") or "") + " " + " ".join(p.get("sample_comments") or [])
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


def _supa_request(method: str, path: str, payload: Any = None, extra_headers: dict[str, str] | None = None) -> Any:
    url = os.getenv("SUPABASE_URL", DEFAULT_SUPABASE_URL).rstrip("/")
    key = os.getenv("SUPABASE_ANON_KEY", DEFAULT_SUPABASE_ANON_KEY)
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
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


def scrape_meta_ads_v5(
    page: Any,
    brand_name: str,
    country: str = "EG",
    max_ads: int = 8,
    page_id: str | None = None,
) -> dict[str, Any]:
    """Query Meta Ad Library (Egypt) using exact view_all_page_id when available."""
    from urllib.parse import quote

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
                    })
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
    }


def build_3layer_payload(scrape_result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Structure raw scrape + Vision output into the 3 Raw Intelligence Layers."""
    about = scrape_result.get("about") or {}
    vision = scrape_result.get("vision") or {}
    posts = scrape_result.get("posts") or []
    reels = scrape_result.get("reels") or []
    ads = scrape_result.get("meta_ads") or {}
    smart_transparency = compute_smart_price_transparency(vision, posts)

    business_profile = {
        "business_model": scrape_result.get("business_model") or "B2C",
        "branches": about.get("branches_mentioned") or [],
        "founded_date": about.get("founded_date") or scrape_result.get("founded_date"),
        "page_age_months": about.get("page_age_months") or scrape_result.get("page_age_months"),
        "operating_hours": about.get("operating_hours"),
        "address": about.get("address") or scrape_result.get("address"),
        "price_tier": scrape_result.get("price_tier"),
        "price_transparency": smart_transparency,
        "core_products_pricing": vision.get("core_products_pricing") or [],
        "active_offer_mechanics": vision.get("active_offer_mechanics") or [],
        "sales_channels": {
            "phones": scrape_result.get("phones") or [],
            "websites": about.get("websites") or [],
            "social_url": scrape_result.get("url"),
            "social_handles": about.get("social_handles") or scrape_result.get("social_handles") or {},
        },
        "bio_cta_audit": scrape_result.get("bio") or "",
    }

    total_posts = len(posts)
    reels_count = len(reels) + sum(1 for p in posts if p.get("type") == "reel")
    total_media = total_posts + len(reels)
    marketing_engine = {
        "visual_dna": vision.get("visual_dna") or {},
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

    merged_reels = [dict(r, platform=r.get("platform") or "Facebook") for r in reels]
    for r_ig in ig_data.get("reels") or []:
        merged_reels.append(dict(r_ig, platform="Instagram"))
    for v_tt in tt_data.get("videos") or []:
        merged_reels.append(dict(v_tt, platform="TikTok"))
    merged_reels.sort(key=lambda x: x.get("views") or 0, reverse=True)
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

    raw_comments = []
    for p in posts:
        for c in p.get("sample_comments") or []:
            raw_comments.append(c)

    audience_proof = {
        "followers_breakdown": followers_breakdown,
        "fb_reviews": scrape_result.get("fb_reviews"),
        "google_maps_proof": scrape_result.get("cross_verification") or {},
        "engagement_rate": eng_rate,
        "reply_behavior": "unknown",
        "operational_pain_points": [],
        "marketing_ux_leaks": [],
        "buying_objections": [],
        "love_triggers": [],
        "raw_comments_sample": raw_comments[:15],
    }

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


def persist_v5_to_supabase(
    brand_name: str,
    scrape_result: dict[str, Any],
    category: str = "uncategorized",
    governorate: str = "Egypt",
    market_role: str = "local_battlefield",
) -> dict[str, Any]:
    """Upsert brand, social_metrics, 3-layer brand_dna, brand_snapshots, and market_events."""
    layers = build_3layer_payload(scrape_result)
    existing = _supa_request(
        "GET",
        f"brands?brand_name=eq.{requests.utils.quote(brand_name)}&select=id",
    )
    # Enforce strict local market rule: Ismailia ONLY -> local_battlefield
    enforced_role = "local_battlefield" if (governorate or "").strip().lower() == "ismailia" else "inspiration_lab"
    brand_payload = {
        "brand_name": brand_name,
        "category": category,
        "governorate": governorate,
        "market_role": enforced_role,
        "whatsapp_number": (scrape_result.get("phones") or [None])[0],
        "website_url": ((scrape_result.get("about") or {}).get("websites") or [None])[0],
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }
    if existing:
        brand_id = existing[0]["id"]
        _supa_request("PATCH", f"brands?id=eq.{brand_id}", payload=brand_payload)
    else:
        inserted = _supa_request(
            "POST",
            "brands",
            payload=brand_payload,
            extra_headers={"Prefer": "return=representation"},
        )
        brand_id = inserted[0]["id"]

    # Upsert social_metrics for each scraped platform (Facebook, Instagram, TikTok)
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
        if not pr.get("handle_or_url"):
            continue
        plat = pr["platform"]
        existing_sm = _supa_request(
            "GET",
            f"social_metrics?brand_id=eq.{brand_id}&platform=eq.{requests.utils.quote(plat)}&select=id",
        )
        sm_payload = {
            "brand_id": brand_id,
            "platform": plat,
            "followers_count": pr["followers_count"],
            "handle_or_url": pr["handle_or_url"],
            "engagement_rate": layers["audience_proof"]["engagement_rate"],
            "posting_frequency": layers["marketing_engine"]["posting_frequency"],
            "media_mix": layers["marketing_engine"]["media_mix_ratio"],
            "hook_patterns": layers["marketing_engine"]["top_video_hooks"],
            "recent_posts": pr["recent_posts"],
            "bio_summary": pr["bio_summary"],
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        if existing_sm:
            _supa_request("PATCH", f"social_metrics?id=eq.{existing_sm[0]['id']}", payload=sm_payload)
        else:
            _supa_request("POST", "social_metrics", payload=sm_payload)

    # Upsert meta_ads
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
            f"google_maps_data?brand_id=eq.{brand_id}&select=id",
        )
        gm_payload = {
            "brand_id": brand_id,
            "branch_name": gmaps_place.get("name") or brand_name,
            "rating": gmaps_place.get("rating"),
            "reviews_count": gmaps_place.get("reviews_count"),
            "address": gmaps_place.get("address"),
            "phone": (gmaps_place.get("phones") or [None])[0],
            "google_maps_url": gmaps_place.get("place_url"),
            "captured_at": datetime.now(timezone.utc).isoformat(),
        }
        if existing_gm:
            _supa_request("PATCH", f"google_maps_data?id=eq.{existing_gm[0]['id']}", payload=gm_payload)
        else:
            _supa_request("POST", "google_maps_data", payload=gm_payload)

    # Upsert brand_dna with 3 raw intelligence layers
    _supa_request(
        "POST",
        "brand_dna?on_conflict=brand_id",
        payload={
            "brand_id": brand_id,
            "business_profile": layers["business_profile"],
            "marketing_engine": layers["marketing_engine"],
            "audience_proof": layers["audience_proof"],
            "synthesized_at": datetime.now(timezone.utc).isoformat(),
        },
        extra_headers={"Prefer": "resolution=merge-duplicates"},
    )

    # Snapshot Diff
    prev_snaps = _supa_request(
        "GET",
        f"brand_snapshots?brand_id=eq.{brand_id}&order=captured_at.desc&limit=1",
    )
    prev_snap = prev_snaps[0] if prev_snaps else None
    snap_payload = {
        "active_offer_mechanics": layers["business_profile"]["active_offer_mechanics"],
        "reels_count": len(scrape_result.get("reels") or []),
        "posts_count": len(scrape_result.get("posts") or []),
    }
    snap_hash = hashlib.md5(json.dumps(snap_payload, sort_keys=True).encode("utf-8")).hexdigest()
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

    return {"brand_id": brand_id, "events_created": len(events), "events": events}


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


def _scrape_instagram_v5(page: Any, ig_url: str, max_posts: int = 8) -> dict[str, Any]:
    """Deep-scrape Instagram profile via Playwright GraphQL interception + DOM fallback."""
    ig_interceptor = GraphQLInterceptor()
    ig_interceptor.attach(page)
    out: dict[str, Any] = {
        "platform": "Instagram",
        "url": ig_url,
        "handle": ig_url.rstrip("/").split("/")[-1].lstrip("@"),
        "followers_count": None,
        "bio": "",
        "posts": [],
        "reels": [],
    }
    try:
        page.goto(ig_url, wait_until="domcontentloaded", timeout=30000)
        human_pause(page, 2.5, 4.0)
        human_scroll(page, steps=2)
        body = page.inner_text("body") or ""
        out["bio"] = " | ".join([ln.strip() for ln in body.splitlines()[:12] if len(ln.strip()) > 6])[:350]
        if ig_interceptor.followers_candidates:
            out["followers_count"] = max(ig_interceptor.followers_candidates)
        else:
            out["followers_count"] = _parse_followers_count(body)
        posts = ig_interceptor.deduplicated_posts(limit=max_posts)
        out["posts"] = posts
        out["reels"] = ig_interceptor.reels[:8]
    except Exception as exc:
        out["error"] = str(exc)
    return out


def _scrape_tiktok_v5(page: Any, tt_url: str, max_videos: int = 8) -> dict[str, Any]:
    """Deep-scrape TikTok profile via Playwright universal JSON + DOM fallback."""
    out: dict[str, Any] = {
        "platform": "TikTok",
        "url": tt_url,
        "handle": tt_url.rstrip("/").split("/")[-1],
        "followers_count": None,
        "total_likes": None,
        "bio": "",
        "videos": [],
    }
    try:
        page.goto(tt_url, wait_until="domcontentloaded", timeout=30000)
        human_pause(page, 2.5, 4.0)
        human_scroll(page, steps=2)
        body = page.inner_text("body") or ""
        out["bio"] = " | ".join([ln.strip() for ln in body.splitlines()[:12] if len(ln.strip()) > 6])[:350]

        for sel, key in (("[data-e2e='followers-count']", "followers_count"), ("[data-e2e='likes-count']", "total_likes")):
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

        items = page.locator("[data-e2e='user-post-item']")
        vids: list[dict[str, Any]] = []
        for i in range(min(items.count(), max_videos)):
            try:
                el = items.nth(i)
                a = el.locator("a").first
                href = a.get_attribute("href") or tt_url
                txt = (el.inner_text() or "").strip()
                views = _parse_compact_number(txt.splitlines()[-1]) if txt.splitlines() else None
                vids.append({
                    "url": href,
                    "views": views,
                    "caption": txt[:140],
                    "platform": "TikTok",
                    "source": "tiktok_dom",
                })
            except Exception:
                continue
        out["videos"] = vids
    except Exception as exc:
        out["error"] = str(exc)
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

    raw_urls = [u.strip() for u in (target_url or "").split(",") if u.strip()]
    fb_url = next((u for u in raw_urls if "facebook.com" in u.lower() or "fb.com" in u.lower()), None)
    ig_url = next((u for u in raw_urls if "instagram.com" in u.lower()), None)
    tt_url = next((u for u in raw_urls if "tiktok.com" in u.lower()), None)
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
    }

    with sync_playwright() as p:
        browser_or_ctx, ctx = open_context_fn(p, headless=True)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        interceptor = GraphQLInterceptor()
        interceptor.attach(page)
        try:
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
                return result

            # 1. Capture clean header/cover/logo screenshot BEFORE any scrolling
            header_shot = capture_header_screenshot(page, brand_name)

            human_scroll(page, steps=3)
            expanded_clicks = expand_captions_and_comments(page, max_clicks=10)
            result["expanded_clicks"] = expanded_clicks

            body_text = page.inner_text("body") or ""
            result["phones"] = phone_extractor(body_text)
            result["bio"] = " | ".join([ln.strip() for ln in body_text.splitlines()[:15] if len(ln.strip()) > 10])[:400]
            result["fb_reviews"] = _extract_fb_reviews(body_text)
            result["address"] = _extract_address(body_text)
            result["social_handles"] = _extract_social_handles(body_text)
            bio_founded, bio_age = _parse_creation_age_and_founded(body_text)
            if bio_founded:
                result["founded_date"] = bio_founded
            if bio_age is not None:
                result["page_age_months"] = bio_age

            if interceptor.followers_candidates:
                result["followers_count"] = max(interceptor.followers_candidates)
            else:
                result["followers_count"] = _parse_followers_count(body_text)

            # 2. Capture DOM posts while still on the main feed page
            articles = page.locator("div[role='article'], article")
            dom_posts: list[dict[str, Any]] = []
            for i in range(min(articles.count(), max_posts * 2)):
                if len(dom_posts) >= max_posts:
                    break
                txt = (articles.nth(i).inner_text() or "").strip()
                if len(txt) < 25:
                    continue
                lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
                dom_posts.append({
                    "url": target_url,
                    "type": "reel" if "reel" in txt.lower() else "post",
                    "caption": " ".join(lines[1:6])[:500] if len(lines) > 1 else lines[0][:500],
                    "likes": None,
                    "comments_count": None,
                    "sample_comments": [ln[:160] for ln in lines[-3:] if len(ln) > 12][:2],
                    "source": "dom_fallback",
                })

            # 3. Capture up to 3 post/offer screenshots & run Gemini Vision
            post_shots = capture_post_screenshots(page, brand_name, max_posts=3)
            all_shots = ([header_shot] if header_shot else []) + post_shots
            result["vision"] = analyze_screenshots_with_gemini(all_shots, brand_name)

            # 4. Extract Page ID & Deep Tab Crawling (FB About + Transparency + Reviews + Reels)
            page_id = _extract_facebook_page_id(page, primary_url, interceptor) if platform == "Facebook" else None
            result["page_id"] = page_id
            if platform == "Facebook":
                result["about"] = crawl_about_and_transparency(page, primary_url, phone_extractor)
                result["phones"] = list(dict.fromkeys(result["phones"] + (result["about"].get("phones") or [])))
                if not result.get("fb_reviews") and result["about"].get("fb_reviews"):
                    result["fb_reviews"] = result["about"]["fb_reviews"]
                # Auto-discover IG / TikTok handles if not explicitly passed
                all_handles = result["about"].get("social_handles") or result.get("social_handles") or {}
                if not ig_url and all_handles.get("instagram"):
                    ig_url = all_handles["instagram"][0]
                if not tt_url and all_handles.get("tiktok"):
                    tt_url = all_handles["tiktok"][0]
            if platform in ("Facebook", "Instagram"):
                result["reels"] = crawl_reels_tab(page, primary_url, interceptor)

            # 4b. Cross-Platform Instagram & TikTok Deep Scrape
            if ig_url and platform != "Instagram":
                result["instagram"] = _scrape_instagram_v5(page, ig_url, max_posts=max_posts)
            if tt_url and platform != "TikTok":
                result["tiktok"] = _scrape_tiktok_v5(page, tt_url, max_videos=max_posts)

            # 5. Meta Ad Library (EG) check using exact view_all_page_id when available
            meta_ads_res = scrape_meta_ads_v5(page, brand_name, country="EG", max_ads=8, page_id=page_id)
            result["meta_ads"] = meta_ads_res
            result["active_ads_count"] = meta_ads_res.get("active_ads_count", 0)

            gql_posts = interceptor.deduplicated_posts(limit=max_posts)
            result["posts"] = gql_posts if gql_posts else dom_posts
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
        try:
            from scrapers import scrape_maps

            maps_query = f"{brand_name} {det_gov}" if det_gov not in ("Egypt", "auto") else f"{brand_name} Egypt"
            maps_places = scrape_maps(maps_query, max_places=3) or []
            if maps_places:
                result["gmaps_place"] = maps_places[0]
                det_gov, det_cat = _auto_detect_gov_and_cat(result, det_gov, det_cat)
        except Exception:
            maps_places = []

    result["detected_governorate"] = det_gov
    result["detected_category"] = det_cat
    result["cross_verification"] = cross_verify_brand_sources(result, maps_places=maps_places)
    result["three_layers"] = build_3layer_payload(result)

    if save_db and not result.get("rate_limit_triggered"):
        result["supabase_sync"] = persist_v5_to_supabase(
            brand_name=brand_name,
            scrape_result=result,
            category=det_cat,
            governorate=det_gov,
            market_role=market_role,
        )

    return result
