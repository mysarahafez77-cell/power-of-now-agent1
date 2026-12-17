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


def _parse_creation_age_months(text: str) -> int | None:
    """Parse 'Page created - March 12, 2021' or Arabic equivalent into months."""
    m = re.search(
        r"(?:created|تم إنشاء الصفحة)[^\n]{0,30}?(\d{1,2})\s+([A-Za-z\u0600-\u06FF]+)\s+(\d{4})|"
        r"(?:created|تم إنشاء الصفحة)[^\n]{0,30}?([A-Za-z]+)\s+(\d{1,2}),?\s+(\d{4})",
        text,
        re.IGNORECASE,
    )
    if not m:
        year_m = re.search(r"(?:created|تم إنشاء)[^\n]{0,35}?(20\d{2})", text, re.IGNORECASE)
        if year_m:
            yr = int(year_m.group(1))
            return max(1, (datetime.now(timezone.utc).year - yr) * 12)
        return None
    yr_str = m.group(3) or m.group(6)
    try:
        yr = int(yr_str)
        now = datetime.now(timezone.utc)
        return max(1, (now.year - yr) * 12)
    except ValueError:
        return None


def crawl_about_and_transparency(page: Any, base_url: str, phone_extractor: Any) -> dict[str, Any]:
    """Visit About and Page Transparency tabs on Facebook to extract age, contacts, branches, hours."""
    info: dict[str, Any] = {
        "page_age_months": None,
        "phones": [],
        "websites": [],
        "operating_hours": None,
        "branches_mentioned": [],
        "about_snippet": "",
    }
    clean = base_url.rstrip("/").split("?")[0]
    tabs = [
        f"{clean}/about",
        f"{clean}/about_profile_transparency",
    ]
    for tab_url in tabs:
        try:
            page.goto(tab_url, wait_until="domcontentloaded", timeout=25000)
            human_pause(page, 2.0, 3.5)
            txt = page.inner_text("body") or ""
            if "about_profile_transparency" in tab_url:
                age = _parse_creation_age_months(txt)
                if age is not None:
                    info["page_age_months"] = age
            else:
                info["phones"] = list(dict.fromkeys(info["phones"] + phone_extractor(txt)))
                urls = re.findall(r"https?://[^\s\"'<>]+", txt)
                info["websites"] = [
                    u for u in urls
                    if not any(d in u.lower() for d in ("facebook.com", "fb.com", "instagram.com", "meta.com"))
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

def capture_targeted_screenshots(page: Any, slug: str) -> list[str]:
    """Capture Page Header/Cover + up to 3 recent post/offer images for Gemini Vision."""
    _SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", slug)[:40] or "brand"
    paths: list[str] = []

    try:
        page.evaluate("window.scrollTo(0, 0)")
        human_pause(page, 1.0, 1.8)
        cover_path = _SCREENSHOT_DIR / f"{safe_slug}_cover.png"
        page.screenshot(path=str(cover_path), full_page=False)
        paths.append(str(cover_path))
    except Exception:
        pass

    # Capture up to 3 feed post / offer cards
    try:
        articles = page.locator("div[role='article'], article")
        captured = 0
        for i in range(min(articles.count(), 8)):
            if captured >= 3:
                break
            try:
                el = articles.nth(i)
                el.scroll_into_view_if_needed(timeout=2000)
                page.wait_for_timeout(400)
                shot_path = _SCREENSHOT_DIR / f"{safe_slug}_offer_{captured + 1}.png"
                el.screenshot(path=str(shot_path))
                paths.append(str(shot_path))
                captured += 1
            except Exception:
                continue
    except Exception:
        pass

    return paths


def analyze_screenshots_with_gemini(image_paths: list[str], brand_name: str) -> dict[str, Any]:
    """Send targeted screenshots to Gemini Vision to extract structured commercial/visual JSON."""
    _load_dotenv_if_present()
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return {
            "vision_status": "skipped_no_api_key",
            "screenshots": image_paths,
            "cover_hero_message": None,
            "visual_dna": {},
            "core_products_pricing": [],
            "price_transparency": "unknown",
            "active_offer_mechanics": [],
        }

    parts: list[dict[str, Any]] = [
        {
            "text": (
                f"Analyze these screenshots for Egyptian brand '{brand_name}'. "
                "Return ONLY valid JSON with these exact keys: "
                "cover_hero_message (string or null), "
                "visual_dna ({primary_colors: [hex], photography_quality: 'high'|'medium'|'low', style: string}), "
                "core_products_pricing ([{item: string, price_egp: string}]), "
                "price_transparency ('transparent'|'partial'|'hidden_dm'), "
                "active_offer_mechanics ([string]). "
                "Never invent prices not visible in the screenshots."
            )
        }
    ]
    for p in image_paths[:4]:
        try:
            raw = Path(p).read_bytes()
            parts.append({
                "inline_data": {
                    "mime_type": "image/png",
                    "data": base64.b64encode(raw).decode("ascii"),
                }
            })
        except OSError:
            continue

    if len(parts) == 1:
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
        "visual_dna": {},
        "core_products_pricing": [],
        "price_transparency": "unknown",
        "active_offer_mechanics": [],
    }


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
    resp = requests.request(method, f"{url}/rest/v1/{path}", headers=headers, json=payload, timeout=25)
    if not resp.ok:
        raise RuntimeError(f"Supabase {method} {path} failed ({resp.status_code}): {resp.text}")
    if resp.status_code == 204 or not resp.text:
        return None
    return resp.json()


def build_3layer_payload(scrape_result: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Structure raw scrape + Vision output into the 3 Raw Intelligence Layers."""
    about = scrape_result.get("about") or {}
    vision = scrape_result.get("vision") or {}
    posts = scrape_result.get("posts") or []
    reels = scrape_result.get("reels") or []
    ads = scrape_result.get("meta_ads") or {}

    business_profile = {
        "business_model": scrape_result.get("business_model") or "B2C",
        "branches": about.get("branches_mentioned") or [],
        "page_age_months": about.get("page_age_months"),
        "operating_hours": about.get("operating_hours"),
        "price_tier": scrape_result.get("price_tier"),
        "price_transparency": vision.get("price_transparency") or "unknown",
        "core_products_pricing": vision.get("core_products_pricing") or [],
        "active_offer_mechanics": vision.get("active_offer_mechanics") or [],
        "sales_channels": {
            "phones": scrape_result.get("phones") or [],
            "websites": about.get("websites") or [],
            "social_url": scrape_result.get("url"),
        },
        "bio_cta_audit": scrape_result.get("bio") or "",
    }

    total_posts = len(posts)
    reels_count = sum(1 for p in posts if p.get("type") == "reel")
    marketing_engine = {
        "visual_dna": vision.get("visual_dna") or {},
        "cover_hero_message": vision.get("cover_hero_message"),
        "positioning_usp": about.get("about_snippet") or "",
        "tone": scrape_result.get("tone") or "Egyptian Arabic / Mixed",
        "posting_frequency": f"{total_posts} recent posts captured",
        "ghosting_gap_days": scrape_result.get("ghosting_gap_days"),
        "media_mix_ratio": {
            "reels_pct": round((reels_count / total_posts) * 100) if total_posts else 0,
            "static_pct": round(((total_posts - reels_count) / total_posts) * 100) if total_posts else 0,
        },
        "content_pillars_mix": scrape_result.get("content_pillars_mix") or [],
        "top_video_hooks": [p.get("caption", "")[:100] for p in posts if p.get("caption")][:5],
        "top_reels": reels[:5],
        "paid_ads_summary": {
            "active_ads_count": ads.get("active_ads_count", 0),
            "ad_library_url": ads.get("ad_library_url"),
        },
    }

    followers = scrape_result.get("followers_count") or 0
    avg_likes = round(sum(p.get("likes") or 0 for p in posts) / total_posts, 1) if total_posts else 0
    avg_comments = round(sum(p.get("comments_count") or 0 for p in posts) / total_posts, 1) if total_posts else 0
    eng_rate = round(((avg_likes + avg_comments) / followers) * 100, 2) if followers > 0 and total_posts else 0.0

    raw_comments = []
    for p in posts:
        for c in p.get("sample_comments") or []:
            raw_comments.append(c)

    audience_proof = {
        "followers_breakdown": {scrape_result.get("platform", "Social"): followers},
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
    brand_payload = {
        "brand_name": brand_name,
        "category": category,
        "governorate": governorate,
        "market_role": market_role,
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
    """Run all 5 v5.0 upgrades on a single Facebook or Instagram URL."""
    from playwright.sync_api import sync_playwright

    is_ig = "instagram.com" in target_url.lower()
    platform = "Instagram" if is_ig else "Facebook"
    result: dict[str, Any] = {
        "version": "5.0",
        "brand_name": brand_name,
        "platform": platform,
        "url": target_url,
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
            page.goto(target_url, wait_until="domcontentloaded", timeout=35000)
            human_pause(page, 2.5, 4.5)

            guard_msg = check_rate_limit_guard(page)
            if guard_msg:
                result["rate_limit_triggered"] = True
                result["error"] = guard_msg
                return result

            human_scroll(page, steps=3)
            expanded_clicks = expand_captions_and_comments(page, max_clicks=10)
            result["expanded_clicks"] = expanded_clicks

            body_text = page.inner_text("body") or ""
            result["phones"] = phone_extractor(body_text)
            result["bio"] = " | ".join([ln.strip() for ln in body_text.splitlines()[:15] if len(ln.strip()) > 10])[:400]

            if interceptor.followers_candidates:
                result["followers_count"] = max(interceptor.followers_candidates)
            else:
                m_foll = re.search(r"([\d.,]+[KkMm]?)\s+(?:followers|likes|متابع)", body_text, re.IGNORECASE)
                if m_foll:
                    raw_num = m_foll.group(1).replace(",", "").upper()
                    mult = 1_000_000 if raw_num.endswith("M") else (1_000 if raw_num.endswith("K") else 1)
                    try:
                        result["followers_count"] = int(float(raw_num.rstrip("KM")) * mult)
                    except ValueError:
                        pass

            # Capture DOM posts while still on the main feed page (fallback if GraphQL yields none)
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

            # Targeted screenshots for Gemini Vision before navigating away
            screenshots = capture_targeted_screenshots(page, brand_name)
            result["vision"] = analyze_screenshots_with_gemini(screenshots, brand_name)

            # Deep Tab Crawling (FB About + Transparency + Reels)
            if not is_ig:
                result["about"] = crawl_about_and_transparency(page, target_url, phone_extractor)
                result["phones"] = list(dict.fromkeys(result["phones"] + (result["about"].get("phones") or [])))
            result["reels"] = crawl_reels_tab(page, target_url, interceptor)

            gql_posts = interceptor.deduplicated_posts(limit=max_posts)
            result["posts"] = gql_posts if gql_posts else dom_posts
        except Exception as exc:
            result["error"] = str(exc)
        finally:
            try:
                browser_or_ctx.close()
            except Exception:
                pass

    result["cross_verification"] = cross_verify_brand_sources(result)
    result["three_layers"] = build_3layer_payload(result)

    if save_db and not result.get("rate_limit_triggered"):
        result["supabase_sync"] = persist_v5_to_supabase(
            brand_name=brand_name,
            scrape_result=result,
            category=category,
            governorate=governorate,
            market_role=market_role,
        )

    return result
