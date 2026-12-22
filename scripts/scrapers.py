"""
Scraper Suite for Agent 1 (Power of Now OS)
Native Windows & UTF-8 compatible implementation supporting:
- Google Maps real place extraction via Playwright (max_places <= 8, UTF-8 quote encoding)
- Egyptian phone number & B2C social link extraction (Facebook, Instagram, TikTok, YouTube)
- Crawl4AI web scraping
- BeautifulSoup + Requests contact extraction
- yt-dlp social metadata scraping
- MarkItDown document parsing
- MD5 delta hashing for change detection
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import sys
from typing import Any
from urllib.parse import quote

import requests
from bs4 import BeautifulSoup
from markitdown import MarkItDown

EGYPT_GOVERNORATE_KEYWORDS = (
    "egypt",
    "مصر",
    "ismailia",
    "ismaillia",
    "الإسماعيلية",
    "الاسماعيلية",
    "cairo",
    "القاهرة",
    "giza",
    "الجيزة",
    "alexandria",
    "الإسكندرية",
    "الاسكندرية",
    "suez",
    "السويس",
    "port said",
    "بورسعيد",
    "mansoura",
    "المنصورة",
    "tanta",
    "طنطا",
    "zagazig",
    "الزقازيق",
    "shebin",
    "شبين",
    "sultan hussein",
    "السلطان حسين",
    "el-gomhoreya",
    "الجمهورية",
    "saad zaghloul",
    "سعد زغلول",
)

# Egyptian mobile (+20/0020/0 + 10/11/12/15 + 8 digits) & Egyptian landlines
_EG_PHONE_RE = re.compile(
    r"(?<!\d)(?:(?:\+|00)20[\s\-]?|0)"
    r"(?:1[0125](?:[\s\-]?\d){8}|[2-9]\d?(?:[\s\-]?\d){7,8})(?!\d)"
)

_SOCIAL_PATTERNS: dict[str, re.Pattern[str]] = {
    "facebook": re.compile(
        r"https?://(?:www\.|m\.|mbasic\.)?(?:facebook\.com|fb\.com)/[^\s\"'<>)\]]+",
        re.IGNORECASE,
    ),
    "instagram": re.compile(
        r"https?://(?:www\.)?instagram\.com/[^\s\"'<>)\]]+",
        re.IGNORECASE,
    ),
    "tiktok": re.compile(
        r"https?://(?:www\.|vm\.)?tiktok\.com/[^\s\"'<>)\]]+",
        re.IGNORECASE,
    ),
    "youtube": re.compile(
        r"https?://(?:www\.)?(?:youtube\.com|youtu\.be)/[^\s\"'<>)\]]+",
        re.IGNORECASE,
    ),
}

_EXCLUDED_SOCIAL_SUBSTRINGS = (
    "/sharer",
    "/share.php",
    "/tr?",
    "/plugins/",
    "/ads/library",
    "/policies/",
    "/privacy",
    "/help/",
    "l.facebook.com/l.php",
)


def _configure_utf8_stdio() -> None:
    """Ensure Windows console stdout/stderr handle Arabic and Unicode cleanly."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def compute_md5(content: str) -> str:
    """Return a deterministic MD5 hex digest for UTF-8 text."""
    return hashlib.md5(content.encode("utf-8")).hexdigest()


def parse_document(file_path: str) -> str:
    """Convert a local document (PDF, DOCX, HTML, etc.) to Markdown via MarkItDown."""
    md = MarkItDown()
    result = md.convert(file_path)
    return result.text_content


def normalize_egyptian_phone(raw_phone: str) -> str | None:
    """Normalize a raw Egyptian phone string to +20... or 0... format if valid."""
    digits = re.sub(r"\D", "", raw_phone)
    if digits.startswith("0020"):
        digits = "20" + digits[4:]

    if digits.startswith("20"):
        local = "0" + digits[2:]
    elif digits.startswith("0"):
        local = digits
    else:
        return None

    # Mobile: 010/011/012/015 + 8 digits = 11 digits
    if re.fullmatch(r"01[0125]\d{8}", local):
        return "+2" + local
    # Landline: 0 + area code + subscriber = 9 or 10 digits (avoid 01x invalid lengths)
    if not local.startswith("01") and re.fullmatch(r"0[2-9]\d{7,8}", local):
        return "+2" + local
    return None


def extract_egyptian_phones(text: str) -> list[str]:
    """Extract and deduplicate normalized Egyptian mobile & landline numbers."""
    if not text:
        return []
    seen: dict[str, None] = {}
    for match in _EG_PHONE_RE.finditer(text):
        normalized = normalize_egyptian_phone(match.group(0))
        if normalized:
            seen[normalized] = None
    return list(seen.keys())


def extract_social_links(html_or_text: str) -> dict[str, list[str]]:
    """Extract deduplicated B2C social links (Facebook, Instagram, TikTok, YouTube).

    Excludes LinkedIn and non-profile utility endpoints (pixels, sharers, ad library).
    """
    results: dict[str, list[str]] = {platform: [] for platform in _SOCIAL_PATTERNS}
    if not html_or_text:
        return results

    for platform, pattern in _SOCIAL_PATTERNS.items():
        seen: dict[str, None] = {}
        for match in pattern.finditer(html_or_text):
            url = match.group(0).rstrip(".,;:\"'/)\\")
            lowered = url.lower()
            if any(bad in lowered for bad in _EXCLUDED_SOCIAL_SUBSTRINGS):
                continue
            seen[url] = None
        results[platform] = list(seen.keys())
    return results


def is_egypt_verified(address: str | None, phones: list[str], query: str = "") -> bool:
    """Verify whether a candidate record matches Egypt / target Egyptian governorate."""
    if phones:
        return True
    haystack = f"{address or ''} {query}".lower()
    return any(keyword in haystack for keyword in EGYPT_GOVERNORATE_KEYWORDS)


def build_google_maps_search_url(query: str) -> str:
    """Build a UTF-8 percent-encoded Google Maps search URL for Arabic/English queries."""
    cleaned = query.strip()
    if not cleaned:
        raise ValueError("Search query must not be empty.")
    return f"https://www.google.com/maps/search/{quote(cleaned, safe='')}"


def _parse_rating(text: str | None) -> float | None:
    if not text:
        return None
    match = re.search(r"([1-5](?:[.,]\d)?)", text)
    if not match:
        return None
    try:
        return float(match.group(1).replace(",", "."))
    except ValueError:
        return None


_AR_DIGITS_MAPS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")


def _parse_reviews_count(text: str | None) -> int | None:
    if not text:
        return None
    norm = str(text).translate(_AR_DIGITS_MAPS).replace(",", "").replace("،", "").replace("\u200e", "").replace("\u200f", "").strip()
    m_compact = re.search(r"([\d.]+)\s*(K|M|ألف|مليون)\b", norm, re.IGNORECASE)
    if m_compact:
        try:
            val = float(m_compact.group(1))
            unit = m_compact.group(2).lower()
            mult = 1_000_000 if unit in ("m", "مليون") else 1_000
            return int(round(val * mult))
        except ValueError:
            pass
    m_paren = re.search(r"\(([\d.]+)\)", norm)
    if m_paren:
        try:
            return int(round(float(m_paren.group(1))))
        except ValueError:
            pass
    match = re.search(r"(\d+)", norm)
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:
        return None


def _dismiss_google_consent(page: Any) -> None:
    for selector in (
        "button:has-text('Accept all')",
        "button:has-text('Reject all')",
        "button:has-text('I agree')",
        "button[aria-label*='Accept']",
    ):
        try:
            btn = page.locator(selector).first
            if btn.is_visible(timeout=1500):
                btn.click()
                page.wait_for_timeout(1000)
                return
        except Exception:
            continue


def _extract_lat_lng_from_maps_url(url: str) -> tuple[float | None, float | None]:
    """Parse (latitude, longitude) from a Google Maps place URL (!3d/!4d or @lat,lng)."""
    if not url:
        return None, None
    m_pin = re.search(r"!3d(-?\d{1,3}\.\d+)!4d(-?\d{1,3}\.\d+)", url)
    if m_pin:
        return round(float(m_pin.group(1)), 6), round(float(m_pin.group(2)), 6)
    m_at = re.search(r"@(-?\d{1,3}\.\d+),(-?\d{1,3}\.\d+)", url)
    if m_at:
        return round(float(m_at.group(1)), 6), round(float(m_at.group(2)), 6)
    return None, None


def _extract_maps_opening_hours(page: Any) -> dict[str, Any] | None:
    """Extract structured opening_hours JSON (days + late_night flag) from a Google Maps place page."""
    try:
        raw = page.evaluate(
            """() => {
                const days = {};
                document.querySelectorAll("table.eK4R0e tr, tr.y0skZc").forEach(tr => {
                    const tds = Array.from(tr.querySelectorAll("td")).map(td => (td.innerText || "").trim()).filter(Boolean);
                    if (tds.length >= 2) {
                        days[tds[0]] = tds[1].replace(/\\s+/g, " ");
                    }
                });
                const ohBtn = document.querySelector("[data-item-id='oh'], button[aria-label*='Hours' i], div[aria-label*='Open' i], div[aria-label*='Closed' i]");
                const summary = ohBtn ? (ohBtn.getAttribute("aria-label") || ohBtn.innerText || "").trim() : "";
                return { days, summary };
            }"""
        ) or {}
        days = raw.get("days") if isinstance(raw.get("days"), dict) else {}
        summary = str(raw.get("summary") or "").strip()[:240]
        if not days and not summary:
            return None
        blob = (summary + " " + " ".join(days.values())).lower()
        late_night = (
            "24 hours" in blob
            or "open 24" in blob
            or "مفتوح على مدار" in blob
            or bool(re.search(r"(?:12|1|2|3|4|5)(?::\d{2})?\s*(?:am|ص)", blob))
        )
        return {
            "raw_summary": summary or None,
            "days": days,
            "late_night": late_night,
        }
    except Exception:
        return None


def scrape_maps(
    query: str,
    max_places: int = 8,
    headless: bool = True,
    timeout_ms: int = 25000,
) -> list[dict[str, Any]]:
    """Scrape real Google Maps listings for a bilingual (Arabic/English) query.

    Never fabricates fallback/mock entries; returns an empty list if no places match.
    """
    from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
    from playwright.sync_api import sync_playwright

    cap = max(1, min(int(max_places), 8))
    search_url = build_google_maps_search_url(query)
    places: list[dict[str, Any]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            locale="en-US",
            extra_http_headers={"Accept-Language": "en-US,en;q=0.9,ar;q=0.8"},
            viewport={"width": 1366, "height": 900},
        )
        page = context.new_page()
        page.set_default_timeout(timeout_ms)

        try:
            page.goto(search_url, wait_until="domcontentloaded")
            _dismiss_google_consent(page)

            # Wait briefly for either a results feed or a direct single-place heading
            try:
                page.wait_for_selector("div[role='feed'], h1.DUwDvf", timeout=12000)
            except PlaywrightTimeoutError:
                return []

            place_urls: list[str] = []
            feed = page.locator("div[role='feed']")
            if feed.count() > 0:
                for _ in range(5):
                    anchors = page.locator("a.hfpxzc, a[href*='/maps/place/']")
                    count = anchors.count()
                    for idx in range(count):
                        href = anchors.nth(idx).get_attribute("href")
                        if href and href not in place_urls:
                            place_urls.append(href)
                            if len(place_urls) >= cap:
                                break
                    if len(place_urls) >= cap:
                        break
                    feed.evaluate("el => el.scrollBy(0, 1200)")
                    page.wait_for_timeout(1200)
            else:
                # Direct single place match
                place_urls.append(page.url)

            for url in place_urls[:cap]:
                try:
                    if page.url != url:
                        page.goto(url, wait_until="domcontentloaded")
                    page.wait_for_selector("h1.DUwDvf", timeout=10000)
                    page.wait_for_timeout(1000)

                    name = (page.locator("h1.DUwDvf").first.inner_text() or "").strip()
                    if not name:
                        continue

                    rating_text = None
                    reviews_text = None
                    rating_loc = page.locator("div.F7nice span[aria-hidden='true']").first
                    if rating_loc.count() > 0:
                        rating_text = rating_loc.inner_text()

                    reviews_loc = page.locator(
                        "div.F7nice button[aria-label*='review' i], div.F7nice span[aria-label*='review' i], "
                        "div.F7nice button[aria-label*='مراجع'], div.F7nice span[aria-label*='مراجع'], "
                        "div.F7nice span[aria-label*='تقييم'], div.F7nice span[aria-label*='تعليق']"
                    ).first
                    if reviews_loc.count() > 0:
                        reviews_text = reviews_loc.get_attribute("aria-label") or reviews_loc.inner_text()
                    if not _parse_reviews_count(reviews_text):
                        f7_loc = page.locator("div.F7nice").first
                        if f7_loc.count() > 0:
                            f7_txt = (f7_loc.inner_text() or "").strip()
                            m_p = re.search(r"\(([\d,،٠-٩.]+(?:\s*(?:K|M|ألف|مليون))?)\)", f7_txt, re.IGNORECASE)
                            if m_p:
                                reviews_text = m_p.group(1)
                            else:
                                norm_f7 = f7_txt.translate(_AR_DIGITS_MAPS)
                                nums = re.findall(r"\d[\d.,]*", norm_f7)
                                if len(nums) >= 2:
                                    reviews_text = nums[1]

                    address = None
                    addr_loc = page.locator("button[data-item-id='address']").first
                    if addr_loc.count() > 0:
                        address = (addr_loc.get_attribute("aria-label") or addr_loc.inner_text() or "").replace("Address:", "").strip()

                    phone_raw = ""
                    phone_loc = page.locator("button[data-item-id^='phone:']").first
                    if phone_loc.count() > 0:
                        phone_raw = (phone_loc.get_attribute("aria-label") or phone_loc.inner_text() or "").replace("Phone:", "").strip()

                    website = None
                    web_loc = page.locator("a[data-item-id='authority']").first
                    if web_loc.count() > 0:
                        website = web_loc.get_attribute("href")

                    body_text = page.locator("div[role='main']").first.inner_text() if page.locator("div[role='main']").count() > 0 else ""
                    phones = extract_egyptian_phones(f"{phone_raw}\n{body_text}")
                    lat, lng = _extract_lat_lng_from_maps_url(page.url or url)
                    opening_hours = _extract_maps_opening_hours(page)

                    review_snippets: list[str] = []
                    rev_nodes = page.locator("span.wiI7pd")
                    for r_idx in range(min(rev_nodes.count(), 3)):
                        snippet = rev_nodes.nth(r_idx).inner_text().strip()
                        if snippet:
                            review_snippets.append(snippet)

                    record: dict[str, Any] = {
                        "name": name,
                        "rating": _parse_rating(rating_text),
                        "reviews_count": _parse_reviews_count(reviews_text),
                        "address": address,
                        "phones": phones,
                        "website": website,
                        "place_url": url,
                        "latitude": lat,
                        "longitude": lng,
                        "opening_hours": opening_hours,
                        "recent_reviews": review_snippets,
                        "egypt_verified": is_egypt_verified(address, phones, query=query),
                    }
                    record["hash"] = compute_md5(
                        json.dumps(
                            {
                                "name": record["name"],
                                "rating": record["rating"],
                                "reviews_count": record["reviews_count"],
                                "address": record["address"],
                                "phones": record["phones"],
                            },
                            sort_keys=True,
                            ensure_ascii=False,
                        )
                    )
                    places.append(record)
                except Exception:
                    continue
        finally:
            context.close()
            browser.close()

    return places


def fetch_website_contacts(url: str, timeout: int = 15) -> dict[str, Any]:
    """Fetch an official website with Requests + BeautifulSoup and extract Egyptian phones & social links."""
    headers = {
        "User-Agent": (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
        )
    }
    resp = requests.get(url, headers=headers, timeout=timeout)
    resp.raise_for_status()
    resp.encoding = resp.encoding or "utf-8"
    html = resp.text
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    title = soup.title.string.strip() if soup.title and soup.title.string else ""

    href_blob = " ".join(a.get("href", "") for a in soup.find_all("a", href=True))
    phones = extract_egyptian_phones(f"{text}\n{href_blob}")
    social_links = extract_social_links(f"{html}\n{href_blob}")
    return {
        "url": resp.url,
        "title": title,
        "phones": phones,
        "social_links": social_links,
        "egypt_verified": is_egypt_verified(text, phones, query=url),
        "hash": compute_md5(text[:5000]),
    }


async def _crawl4ai_async(url: str) -> dict[str, Any]:
    from crawl4ai import AsyncWebCrawler

    async with AsyncWebCrawler() as crawler:
        result = await crawler.arun(url=url)
        markdown = getattr(result, "markdown", "") or ""
        html = getattr(result, "html", "") or ""
        phones = extract_egyptian_phones(markdown + "\n" + html)
        social_links = extract_social_links(html + "\n" + markdown)
        return {
            "url": url,
            "success": bool(getattr(result, "success", True)),
            "phones": phones,
            "social_links": social_links,
            "markdown_preview": markdown[:2000],
            "hash": compute_md5(markdown),
        }


def scrape_web_crawl4ai(url: str) -> dict[str, Any]:
    """Run Crawl4AI against a target URL and return extracted Markdown + contacts."""
    return asyncio.run(_crawl4ai_async(url))


def scrape_social_ytdlp(url: str, max_items: int = 5) -> dict[str, Any]:
    """Extract social channel/video metadata via yt-dlp without downloading media."""
    import yt_dlp

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
        "playlistend": max_items,
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
    entries = []
    for entry in (info.get("entries") or [])[:max_items]:
        if isinstance(entry, dict):
            entries.append(
                {
                    "id": entry.get("id"),
                    "title": entry.get("title"),
                    "url": entry.get("url") or entry.get("webpage_url"),
                    "view_count": entry.get("view_count"),
                }
            )
    payload = {
        "title": info.get("title") or info.get("uploader"),
        "channel_follower_count": info.get("channel_follower_count"),
        "webpage_url": info.get("webpage_url") or url,
        "top_posts": entries,
    }
    payload["hash"] = compute_md5(json.dumps(payload, sort_keys=True, ensure_ascii=False))
    return payload


def run_self_check() -> dict[str, Any]:
    """Verify UTF-8 Arabic/English URL quoting, phone normalization, and social extraction."""
    ar_query = "فريو كافيه الإسماعيلية"
    en_query = "FRÍO Café Ismailia"
    ar_url = build_google_maps_search_url(ar_query)
    en_url = build_google_maps_search_url(en_query)

    sample_text = (
        "Call us at +20 101 234 5678 or 012-9876-5432 or 064 3912345. "
        "Follow https://www.facebook.com/friocafeeg/ and https://www.instagram.com/friocafe/ "
        "and https://www.tiktok.com/@friocafe and https://www.linkedin.com/company/ignored"
    )
    phones = extract_egyptian_phones(sample_text)
    socials = extract_social_links(sample_text)
    return {
        "status": "ok",
        "ar_maps_url": ar_url,
        "en_maps_url": en_url,
        "phones_extracted": phones,
        "socials_extracted": socials,
        "egypt_verified": is_egypt_verified("Shebin St, Ismailia, Egypt", phones),
        "md5_sample": compute_md5(ar_query),
    }


def _get_chrome_profile_dir():
    from pathlib import Path

    return Path(__file__).resolve().parent.parent / ".chrome_profile"


def _open_browser_context(playwright, headless: bool = True):
    """Launch authenticated persistent Chrome context if .chrome_profile exists, else guest Chromium."""
    profile_dir = _get_chrome_profile_dir()
    if profile_dir.exists():
        try:
            ctx = playwright.chromium.launch_persistent_context(
                user_data_dir=str(profile_dir),
                channel="chrome",
                headless=headless,
                locale="en-US",
            )
            return ctx, ctx
        except Exception:
            pass
    browser = playwright.chromium.launch(headless=headless)
    ctx = browser.new_context(
        locale="en-US",
        user_agent=(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
        ),
    )
    return browser, ctx


def init_login_session() -> dict[str, Any]:
    """Open headed Chrome with persistent .chrome_profile so user can log in to FB & IG once."""
    from playwright.sync_api import sync_playwright

    profile_dir = _get_chrome_profile_dir()
    profile_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        ctx = p.chromium.launch_persistent_context(
            user_data_dir=str(profile_dir),
            channel="chrome",
            headless=False,
            locale="en-US",
        )
        fb_page = ctx.pages[0] if ctx.pages else ctx.new_page()
        fb_page.goto("https://www.facebook.com", wait_until="domcontentloaded")
        ig_page = ctx.new_page()
        ig_page.goto("https://www.instagram.com", wait_until="domcontentloaded")
        print(
            "\nChrome persistent session opened for Facebook & Instagram.\n"
            "Log in with your research account in the browser window, then press Enter here to save cookies...",
            flush=True,
        )
        input()
        ctx.close()
    return {"status": "saved", "profile_dir": str(profile_dir)}


def _scrape_facebook_deep(fb_url: str, max_posts: int = 8) -> dict[str, Any]:
    """Extract Facebook Page via Deep Scraper v5.0 (GraphQL + About/Reels + Vision + Pacing)."""
    from deep_scraper_v5 import scrape_single_url_v5

    return scrape_single_url_v5(
        target_url=fb_url,
        brand_name=fb_url.rstrip("/").split("/")[-1] or "Facebook Page",
        open_context_fn=_open_browser_context,
        phone_extractor=extract_egyptian_phones,
        max_posts=max_posts,
        save_db=False,
    )


def scrape_social_deep(target: str, max_posts: int = 8, auto_video: bool = True) -> dict[str, Any]:
    """Deep-scrape Facebook Page URL or Instagram handle/URL + auto-run --video-intel on top Reels."""
    if "facebook.com" in target.lower():
        return _scrape_facebook_deep(target.strip(), max_posts=max_posts)

    clean_handle = target.strip().lstrip("@").rstrip("/").split("/")[-1].split("?")[0]
    try:
        import instaloader
    except ImportError:
        return {"handle": clean_handle, "error": "instaloader not installed", "posts": []}

    L = instaloader.Instaloader(
        download_pictures=False,
        download_videos=False,
        download_video_thumbnails=False,
        save_metadata=False,
        compress_json=False,
        quiet=True,
    )
    try:
        profile = instaloader.Profile.from_username(L.context, clean_handle)
        followers = 0
        bio = ""
        full_name = clean_handle
        external_url = None
        profile_pic_url = None
        mediacount = 0
        followees = 0
        try:
            followers = profile.followers or 0
            followees = profile.followees or 0
            mediacount = profile.mediacount or 0
            full_name = profile.full_name or clean_handle
            bio = profile.biography or ""
            profile_pic_url = profile.profile_pic_url
        except Exception:
            pass
        try:
            external_url = profile.external_url
        except Exception:
            external_url = None

        posts: list[dict[str, Any]] = []
        seasonal_keywords = [
            "ramadan", "رمضان", "eid", "عيد", "summer", "صيف",
            "back to school", "offer", "عرض", "خصم", "discount", "sale", "menu", "منيو",
        ]
        try:
            for idx, post in enumerate(profile.get_posts()):
                if idx >= max_posts:
                    break
                caption = (post.caption or "").strip()
                cap_lower = caption.lower()
                is_seasonal = any(kw in cap_lower for kw in seasonal_keywords)
                top_comments: list[str] = []
                try:
                    for c_idx, comment in enumerate(post.get_comments()):
                        if c_idx >= 3:
                            break
                        top_comments.append(f"{comment.owner.username}: {comment.text[:140]}")
                except Exception:
                    pass
                posts.append({
                    "shortcode": post.shortcode,
                    "post_url": f"https://www.instagram.com/p/{post.shortcode}/",
                    "type": "reel_video" if post.is_video else "image",
                    "caption": caption[:400],
                    "likes": post.likes,
                    "comments_count": post.comments,
                    "is_video": bool(post.is_video),
                    "is_seasonal_offer": is_seasonal,
                    "timestamp": post.date_utc.isoformat() if post.date_utc else None,
                    "sample_comments": top_comments,
                })
        except Exception as post_exc:
            if not followers:
                raise post_exc

        video_intel_results: list[dict[str, Any]] = []
        if auto_video and posts:
            top_videos = sorted(
                [p for p in posts if p.get("is_video")],
                key=lambda x: (x.get("likes") or 0) + (x.get("comments_count") or 0) * 3,
                reverse=True,
            )[:2]
            for vp in top_videos:
                video_intel_results.append(scrape_video_intel(vp["post_url"]))

        total_posts = len(posts)
        reels_count = sum(1 for p in posts if p.get("is_video"))
        media_mix = {
            "reels_pct": round((reels_count / total_posts) * 100) if total_posts else 0,
            "image_pct": round(((total_posts - reels_count) / total_posts) * 100) if total_posts else 0,
        }
        hook_patterns = [
            p["caption"].splitlines()[0][:100]
            for p in posts
            if p.get("caption")
        ][:5]

        avg_likes = round(sum(p["likes"] for p in posts) / len(posts), 1) if posts else 0
        avg_comments = round(sum(p["comments_count"] for p in posts) / len(posts), 1) if posts else 0
        engagement_rate = round(((avg_likes + avg_comments) / followers) * 100, 2) if followers > 0 and posts else 0.0

        return {
            "platform": "Instagram",
            "handle": clean_handle,
            "full_name": full_name,
            "followers_count": followers,
            "following_count": followees,
            "posts_count": mediacount,
            "bio": bio,
            "external_url": external_url,
            "profile_pic_url": profile_pic_url,
            "avg_likes": avg_likes,
            "avg_comments": avg_comments,
            "engagement_rate": engagement_rate,
            "media_mix": media_mix,
            "hook_patterns": hook_patterns,
            "posts": posts,
            "video_intel": video_intel_results,
        }
    except Exception as exc:
        return {"platform": "Instagram", "handle": clean_handle, "error": str(exc), "posts": []}


def scrape_meta_ads(brand_name: str, country: str = "EG", max_ads: int = 8) -> dict[str, Any]:
    """Query Meta Ad Library (Egypt) using persistent Chrome session if available, else guest mode."""
    query = quote(brand_name.strip())
    url = f"https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country={country}&q={query}"
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return {"brand_name": brand_name, "ad_library_url": url, "error": "playwright not installed", "ads": []}

    ads: list[dict[str, Any]] = []
    status_note = "ok"
    used_auth = _get_chrome_profile_dir().exists()
    try:
        with sync_playwright() as p:
            browser_or_ctx, ctx = _open_browser_context(p, headless=True)
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.goto(url, wait_until="domcontentloaded", timeout=30000)
            page.wait_for_timeout(5000)

            body_text = page.inner_text("body")
            if "login" in page.url.lower() or "you must log in" in body_text.lower():
                status_note = "blocked_by_login_wall"
            elif "0 results" in body_text.lower() or "no results match" in body_text.lower():
                status_note = "no_active_ads"
            else:
                cards = page.locator("div._7jvw, div[role='article'], div.xh8yej3")
                seen_texts: set[str] = set()
                count = min(cards.count(), 30)
                for i in range(count):
                    if len(ads) >= max_ads:
                        break
                    txt = (cards.nth(i).inner_text() or "").strip()
                    if len(txt) < 40 or "Started running on" not in txt:
                        continue
                    lines = [ln.strip() for ln in txt.splitlines() if ln.strip()]
                    ad_id_match = re.search(r"Library ID:\s*(\d+)", txt)
                    ad_id = ad_id_match.group(1) if ad_id_match else None
                    started_at = next((ln.replace("Started running on", "").strip() for ln in lines if "Started running on" in ln), None)
                    copy_lines = [
                        ln for ln in lines
                        if not ln.startswith("Library ID:")
                        and not ln.startswith("Started running on")
                        and ln not in {"Active", "Sponsored", "See ad details"}
                    ]
                    headline = copy_lines[0][:140] if copy_lines else None
                    ad_copy = "\n".join(copy_lines)[:500]
                    if ad_copy and ad_copy not in seen_texts:
                        seen_texts.add(ad_copy)
                        cta = next((c for c in ["Shop Now", "Learn More", "Send Message", "Order Now", "Sign Up", "Get Offer"] if c.lower() in txt.lower()), None)
                        ads.append({
                            "ad_id": ad_id,
                            "headline": headline,
                            "ad_text": ad_copy,
                            "cta": cta,
                            "started_at": started_at,
                            "ad_library_url": url,
                        })
                if not ads:
                    status_note = "no_extractable_ad_cards"
            browser_or_ctx.close()
    except Exception as exc:
        return {"brand_name": brand_name, "ad_library_url": url, "status": "error", "error": str(exc), "ads": []}

    return {
        "brand_name": brand_name,
        "country": country,
        "authenticated_session": used_auth,
        "ad_library_url": url,
        "status": status_note,
        "active_ads_count": len(ads),
        "ads": ads,
    }


def extract_dominant_colors(image_url: str, num_colors: int = 3) -> dict[str, Any]:
    """Download an image URL and extract top dominant HEX colors using Pillow."""
    try:
        from io import BytesIO

        from PIL import Image
    except ImportError:
        return {"image_url": image_url, "error": "Pillow not installed", "colors": []}

    try:
        resp = requests.get(
            image_url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"},
        )
        resp.raise_for_status()
        img = Image.open(BytesIO(resp.content)).convert("RGB")
        img.thumbnail((150, 150))
        quantized = img.quantize(colors=12, method=Image.Quantize.MEDIANCUT).convert("RGB")
        counts = quantized.getcolors(maxcolors=150 * 150) or []
        counts.sort(key=lambda x: x[0], reverse=True)

        hex_colors: list[str] = []
        for _, (r, g, b) in counts:
            # Skip near-pure white/black background noise unless nothing else exists
            if (r > 245 and g > 245 and b > 245) or (r < 12 and g < 12 and b < 12):
                continue
            hx = f"#{r:02X}{g:02X}{b:02X}"
            if hx not in hex_colors:
                hex_colors.append(hx)
            if len(hex_colors) >= num_colors:
                break

        if not hex_colors and counts:
            for _, (r, g, b) in counts[:num_colors]:
                hex_colors.append(f"#{r:02X}{g:02X}{b:02X}")

        return {"image_url": image_url, "colors": hex_colors}
    except Exception as exc:
        return {"image_url": image_url, "error": str(exc), "colors": []}


def _parse_subtitle_text(raw_text: str) -> str:
    """Strip WebVTT/SRT timestamps and formatting tags into clean transcript text."""
    lines: list[str] = []
    seen: set[str] = set()
    for line in raw_text.splitlines():
        s = re.sub(r"<[^>]+>", "", line).strip()
        if (
            not s
            or s.startswith("WEBVTT")
            or s.startswith("Kind:")
            or s.startswith("Language:")
            or "-->" in s
            or s.isdigit()
        ):
            continue
        if s not in seen:
            seen.add(s)
            lines.append(s)
    return " ".join(lines).strip()


def scrape_video_intel(video_url: str, model_size: str = "small") -> dict[str, Any]:
    """Extract video metadata, subtitles, or local faster-whisper speech transcript."""
    import os
    import shutil
    import tempfile

    import yt_dlp

    result: dict[str, Any] = {
        "url": video_url,
        "title": None,
        "description": None,
        "uploader": None,
        "views": None,
        "likes": None,
        "duration_seconds": None,
        "thumbnail_url": None,
        "transcript_source": "none",
        "detected_language": None,
        "transcript": "",
    }

    try:
        ydl_meta_opts = {"quiet": True, "no_warnings": True, "skip_download": True}
        with yt_dlp.YoutubeDL(ydl_meta_opts) as ydl:
            info = ydl.extract_info(video_url, download=False)

        result.update({
            "url": info.get("webpage_url") or video_url,
            "title": info.get("title"),
            "description": (info.get("description") or "")[:1000],
            "uploader": info.get("uploader") or info.get("channel"),
            "views": info.get("view_count"),
            "likes": info.get("like_count"),
            "duration_seconds": info.get("duration"),
            "thumbnail_url": info.get("thumbnail"),
        })

        # 1. Check available subtitles / auto-captions (prefer Arabic or English)
        subs_pool = info.get("subtitles") or {}
        auto_pool = info.get("automatic_captions") or {}
        for source_name, pool in [("subtitles", subs_pool), ("auto_captions", auto_pool)]:
            for lang in ("ar", "ar-EG", "en", "en-US"):
                tracks = pool.get(lang) or []
                vtt_track = next((t for t in tracks if t.get("ext") in ("vtt", "srt") and t.get("url")), None)
                if vtt_track:
                    resp = requests.get(vtt_track["url"], timeout=15)
                    if resp.ok:
                        cleaned = _parse_subtitle_text(resp.text)
                        if cleaned:
                            result["transcript_source"] = source_name
                            result["detected_language"] = lang
                            result["transcript"] = cleaned[:4000]
                            return result

        # 2. Subtitles absent: download lightweight audio track & transcribe via faster-whisper
        with tempfile.TemporaryDirectory() as tmpdir:
            out_tmpl = os.path.join(tmpdir, "audio.%(ext)s")
            ydl_dl_opts: dict[str, Any] = {
                "quiet": True,
                "no_warnings": True,
                "format": "bestaudio[ext=m4a]/bestaudio/best",
                "outtmpl": out_tmpl,
            }
            if shutil.which("ffmpeg"):
                ydl_dl_opts["postprocessors"] = [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "96",
                }]

            with yt_dlp.YoutubeDL(ydl_dl_opts) as ydl:
                ydl.download([video_url])

            audio_files = [
                os.path.join(tmpdir, f)
                for f in os.listdir(tmpdir)
                if os.path.isfile(os.path.join(tmpdir, f))
            ]
            if not audio_files:
                result["error"] = "No audio file downloaded for transcription"
                return result

            import av
            import numpy as np
            from faster_whisper import WhisperModel

            container = av.open(audio_files[0])
            resampler = av.audio.resampler.AudioResampler(format="flt", layout="mono", rate=16000)
            chunks: list[np.ndarray] = []
            for frame in container.decode(audio=0):
                for out_frame in resampler.resample(frame):
                    chunks.append(out_frame.to_ndarray().reshape(-1))
            container.close()
            if not chunks:
                result["error"] = "No decodable audio stream found in media file"
                return result
            audio_array = np.concatenate(chunks).astype(np.float32)

            from video_analyzer import _EGYPTIAN_ARABIC_WHISPER_PROMPT, sanitize_transcript

            model = WhisperModel(model_size, device="cpu", compute_type="int8")
            segments, seg_info = model.transcribe(
                audio_array,
                beam_size=5,
                vad_filter=True,
                vad_parameters={"min_silence_duration_ms": 500, "speech_pad_ms": 200},
                condition_on_previous_text=False,
                no_speech_threshold=0.6,
                initial_prompt=_EGYPTIAN_ARABIC_WHISPER_PROMPT,
            )
            seg_meta = [
                {
                    "text": (seg.text or "").strip(),
                    "no_speech_prob": getattr(seg, "no_speech_prob", 0.0),
                    "avg_logprob": getattr(seg, "avg_logprob", 0.0),
                    "compression_ratio": getattr(seg, "compression_ratio", 1.0),
                }
                for seg in segments
                if (seg.text or "").strip()
            ]
            det_lang = getattr(seg_info, "language", None)
            raw_txt = " ".join(m["text"] for m in seg_meta).strip()
            cleaned_txt, clean_reason = sanitize_transcript(raw_txt, detected_language=det_lang, segments_meta=seg_meta)
            result["transcript_source"] = f"faster_whisper_{model_size}" if cleaned_txt else "music_only_filtered"
            result["detected_language"] = det_lang
            result["transcript"] = cleaned_txt[:4000]
            if not cleaned_txt:
                result["transcript_filter_reason"] = clean_reason
            return result
    except Exception as exc:
        result["error"] = str(exc)
        return result


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Power of Now OS — Agent 1 Scraper Suite")
    parser.add_argument("--check", action="store_true", help="Run Windows/UTF-8 self-check")
    parser.add_argument("--login-session", action="store_true", help="Open Chrome to save persistent FB/IG cookies in .chrome_profile")
    parser.add_argument("--maps", type=str, help="Scrape Google Maps for query (Arabic or English)")
    parser.add_argument("--max-places", type=int, default=8, help="Max Google Maps places (<= 8)")
    parser.add_argument("--web", type=str, help="Extract Egyptian phones & social links from website")
    parser.add_argument("--crawl", type=str, help="Crawl URL via Crawl4AI")
    parser.add_argument("--social", type=str, help="Extract social metadata via yt-dlp")
    parser.add_argument("--social-deep", type=str, help="Deep-scrape Instagram profile + last 6 posts via Instaloader")
    parser.add_argument("--meta-ads", type=str, help="Query Meta Ad Library (Egypt) for active ads")
    parser.add_argument("--colors", type=str, help="Extract top 3 dominant HEX colors from an image URL")
    parser.add_argument("--video-intel", type=str, help="Extract video metadata, captions, or faster-whisper speech transcript")
    parser.add_argument("--doc", type=str, help="Parse local document via MarkItDown")
    parser.add_argument("--add-screenshots", type=str, help="Ingest owner screenshots folder/files (ADD SCREENSHOTS workflow)")
    parser.add_argument("--notes", type=str, default="", help="Owner field notes for --add-screenshots")
    parser.add_argument("--dry-run", action="store_true", help="Preview extraction without Supabase writes")
    parser.add_argument("--url", type=str, help="Multi-platform Deep Scraper v5.0 target(s): FB, IG, and/or TikTok URL(s) (comma-separated)")
    parser.add_argument("--name", type=str, default="Target Brand", help="Brand name for --url mode")
    parser.add_argument("--category", type=str, default="auto", help="Category for --url --save-db (default: auto-detect)")
    parser.add_argument("--governorate", type=str, default="auto", help="Governorate for --url --save-db (default: auto-detect)")
    parser.add_argument("--market-role", type=str, default="auto", help="Market role (auto: Ismailia->local_battlefield, else inspiration_lab)")
    parser.add_argument("--save-db", action="store_true", help="Persist --url v5.0 output & Snapshot Diff to Supabase")
    parser.add_argument("--dump-json", action="store_true", help="Print full 3-layer JSON output to stdout")
    parser.add_argument("--no-telemetry", action="store_true", help="Skip appending ops_telemetry.json")
    parser.add_argument("--no-watchdog", action="store_true", help="Run --url inline without the outer brand-level watchdog")
    parser.add_argument("--brand-timeout", type=int, default=1500, help="Hard per-brand anti-freeze timeout in seconds (default: 1500s / 25m)")
    parser.add_argument("--batch", type=str, help="Comma-separated URLs for fault-tolerant sequential RUN BATCH")
    args = parser.parse_args()

    if args.add_screenshots:
        from ingest_screenshots import ingest_screenshots

        res = ingest_screenshots(
            brand_name=args.name,
            raw_path=args.add_screenshots,
            governorate=args.governorate,
            category=args.category,
            notes=args.notes,
            save_db=args.save_db,
            dry_run=args.dry_run,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))
        return 0

    if args.batch:
        from run_batch import parse_batch_targets, run_batch

        targets = parse_batch_targets(raw_urls=args.batch)
        batch_summary = run_batch(targets=targets, governorate=args.governorate, category=args.category, save_db=args.save_db)
        for card in batch_summary["validation_cards"]:
            print(card, file=sys.stderr)
        print(json.dumps({k: v for k, v in batch_summary.items() if k != "validation_cards"}, indent=2, ensure_ascii=False))
        return 0

    if args.url:
        from ops_validator import append_telemetry, evaluate_scrape_run, format_validation_card

        if not args.no_watchdog and args.brand_timeout > 0:
            from process_watchdog import run_callable_with_watchdog

            ok, res_obj, err = run_callable_with_watchdog(
                "deep_scraper_v5",
                "scrape_single_url_v5_default",
                {
                    "target_url": args.url,
                    "brand_name": args.name,
                    "save_db": args.save_db,
                    "category": args.category,
                    "governorate": args.governorate,
                    "market_role": args.market_role,
                },
                timeout_s=float(args.brand_timeout),
            )
            if ok and isinstance(res_obj, dict):
                data = res_obj
            else:
                data = {
                    "brand_name": args.name,
                    "url": args.url,
                    "error": f"PARTIAL (timeout): {err}" if (err and err.startswith("timeout_after_")) else f"Watchdog error: {err}",
                    "timeout_triggered": bool(err and err.startswith("timeout_after_")),
                    "timings": {"total_s": float(args.brand_timeout) if (err and err.startswith("timeout_after_")) else 0.0},
                }
        else:
            from deep_scraper_v5 import scrape_single_url_v5

            data = scrape_single_url_v5(
                target_url=args.url,
                brand_name=args.name,
                open_context_fn=_open_browser_context,
                phone_extractor=extract_egyptian_phones,
                save_db=args.save_db,
                category=args.category,
                governorate=args.governorate,
                market_role=args.market_role,
            )
        ops_report = evaluate_scrape_run(data, command="RUN AGENT 1")
        if data.get("timeout_triggered") and ops_report.get("verdict") == "FAIL":
            ops_report["verdict"] = "PARTIAL"
        if not args.no_telemetry:
            append_telemetry(ops_report)
        print(format_validation_card(ops_report), file=sys.stderr)
        data["ops_validation"] = ops_report
        if args.dump_json or not args.save_db:
            print(json.dumps(data, indent=2, ensure_ascii=False))
        else:
            print(json.dumps({
                "status": "saved",
                "brand_name": args.name,
                "supabase_sync": data.get("supabase_sync"),
                "ops_validation": ops_report,
            }, indent=2, ensure_ascii=False))
        return 0

    if args.check:
        print(json.dumps(run_self_check(), indent=2, ensure_ascii=False))
        return 0
    if args.login_session:
        print(json.dumps(init_login_session(), indent=2, ensure_ascii=False))
        return 0
    if args.maps:
        print(json.dumps(scrape_maps(args.maps, max_places=args.max_places), indent=2, ensure_ascii=False))
        return 0
    if args.web:
        print(json.dumps(fetch_website_contacts(args.web), indent=2, ensure_ascii=False))
        return 0
    if args.crawl:
        print(json.dumps(scrape_web_crawl4ai(args.crawl), indent=2, ensure_ascii=False))
        return 0
    if args.social:
        print(json.dumps(scrape_social_ytdlp(args.social), indent=2, ensure_ascii=False))
        return 0
    if args.social_deep:
        print(json.dumps(scrape_social_deep(args.social_deep), indent=2, ensure_ascii=False))
        return 0
    if args.meta_ads:
        print(json.dumps(scrape_meta_ads(args.meta_ads), indent=2, ensure_ascii=False))
        return 0
    if args.colors:
        print(json.dumps(extract_dominant_colors(args.colors), indent=2, ensure_ascii=False))
        return 0
    if args.video_intel:
        print(json.dumps(scrape_video_intel(args.video_intel), indent=2, ensure_ascii=False))
        return 0
    if args.doc:
        print(parse_document(args.doc))
        return 0

    print("Scraper suite initialized successfully. Run with --check or --help.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
