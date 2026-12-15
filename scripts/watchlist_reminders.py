"""
Power of Now OS v3.0 — Watchlist & Smart Reminder Generator
Scans watched brands in Supabase (`is_watched = true`), evaluates due reviews,
delta changes, and zero-Meta-Ad opportunities, and formats Google Calendar
event payloads + optional `.ics` import files.
"""

import argparse
import json
import os
import pathlib
from datetime import datetime, timedelta, timezone
import requests

DEFAULT_SUPABASE_URL = "https://rgxpoeslvulyhrpztfwv.supabase.co"
DEFAULT_SUPABASE_ANON_KEY = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJneHBvZXNsdnVseWhycHp0Znd2Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY4MjQ3NzEsImV4cCI6MjExMjQwMDc3MX0."
    "7zyyIWUvTfbv-QL104c7kMbFvqiCMYuKAd_mTpGT4Y0"
)


def fetch_watched_brands(supabase_url: str, api_key: str) -> tuple[list[dict], dict[str, int]]:
    """Fetch watched brands and active Meta Ads counts per brand_id via Supabase REST."""
    headers = {
        "apikey": api_key,
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }
    brands_resp = requests.get(
        f"{supabase_url}/rest/v1/brands",
        params={"is_watched": "eq.true", "select": "*", "order": "next_review_at.asc"},
        headers=headers,
        timeout=20,
    )
    brands_resp.raise_for_status()
    brands = brands_resp.json()

    ads_resp = requests.get(
        f"{supabase_url}/rest/v1/meta_ads",
        params={"is_active": "eq.true", "select": "brand_id"},
        headers=headers,
        timeout=20,
    )
    ads_resp.raise_for_status()
    ad_counts: dict[str, int] = {}
    for row in ads_resp.json():
        bid = row.get("brand_id")
        if bid:
            ad_counts[bid] = ad_counts.get(bid, 0) + 1

    return brands, ad_counts


def build_calendar_events(brands: list[dict], ad_counts: dict[str, int], include_future: bool = True) -> list[dict]:
    """Build structured Google Calendar event payloads for watched brands."""
    now = datetime.now(timezone.utc)
    events = []

    for b in brands:
        bid = b["id"]
        name = b["brand_name"]
        category = b.get("category") or "Market Sector"
        interval_days = int(b.get("watch_interval_days") or 14)
        triggers = b.get("watch_triggers") or ["periodic_delta_check"]
        active_ads = ad_counts.get(bid, 0)

        next_raw = b.get("next_review_at")
        if next_raw:
            start_dt = datetime.fromisoformat(next_raw.replace("Z", "+00:00"))
        else:
            start_dt = now + timedelta(days=interval_days)

        is_due = start_dt <= now
        if not include_future and not is_due:
            continue

        # Normalize reminder slot to 10:00 AM UTC (12:00 PM Cairo/Ismailia) for clean calendar scheduling
        slot_start = start_dt.replace(hour=10, minute=0, second=0, microsecond=0)
        slot_end = slot_start + timedelta(minutes=30)

        reasons = []
        if is_due:
            reasons.append("Scheduled review is DUE")
        else:
            reasons.append(f"Periodic {interval_days}-day watchlist check")
        if active_ads == 0:
            reasons.append("0 active Meta Ads (blue-ocean ad opportunity)")
        if b.get("delta_hash"):
            reasons.append(f"Delta hash tracked ({b['delta_hash'][:8]})")

        action = (
            "Run Agent 1 v3.0 delta check: inspect Meta Ad Library, recent Google Maps reviews, "
            "and seasonal menu/promo changes; drop updated screenshots in Stage 2."
        )
        description = (
            f"Brand: {name}\n"
            f"Sector: {category}\n"
            f"Watch Reason: {b.get('watch_reason') or 'Selective Watchlist'}\n"
            f"Human Verified: {'Yes' if b.get('human_verified') else 'No'}\n"
            f"Last Completed: {b.get('last_completed_at') or 'Never'}\n"
            f"Watch Triggers: {', '.join(triggers)}\n"
            f"Trigger Reason: {' | '.join(reasons)}\n"
            f"Recommended Action: {action}"
        )

        events.append({
            "brand_id": bid,
            "brand_name": name,
            "is_due": is_due,
            "summary": f"[Power of Now Watchlist] Review {name.split('|')[0].strip()} ({category})",
            "description": description,
            "start_time": slot_start.isoformat(),
            "end_time": slot_end.isoformat(),
        })

    return events


def write_ics(events: list[dict], out_path: pathlib.Path) -> None:
    """Export events to a standard `.ics` calendar file for one-click import."""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//Power of Now OS//Watchlist Reminders//EN",
        "CALSCALE:GREGORIAN",
    ]
    for ev in events:
        dt_start = datetime.fromisoformat(ev["start_time"]).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        dt_end = datetime.fromisoformat(ev["end_time"]).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        uid = f"pon-{ev['brand_id']}@powerofnow.os"
        desc = ev["description"].replace("\n", "\\n")
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}",
            f"DTSTART:{dt_start}",
            f"DTEND:{dt_end}",
            f"SUMMARY:{ev['summary']}",
            f"DESCRIPTION:{desc}",
            "END:VEVENT",
        ])
    lines.append("END:VCALENDAR")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\r\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Power of Now OS Watchlist & Calendar Reminder Generator")
    parser.add_argument("--due-only", action="store_true", help="Only include reminders where next_review_at <= now")
    parser.add_argument("--ics", type=str, default="", help="Optional path to write an .ics calendar file")
    parser.add_argument("--check", action="store_true", help="Fetch watched brands and print summary count")
    args = parser.parse_args()

    url = os.getenv("SUPABASE_URL", DEFAULT_SUPABASE_URL)
    key = os.getenv("SUPABASE_ANON_KEY", DEFAULT_SUPABASE_ANON_KEY)

    brands, ad_counts = fetch_watched_brands(url, key)
    events = build_calendar_events(brands, ad_counts, include_future=not args.due_only)

    if args.ics:
        write_ics(events, pathlib.Path(args.ics))

    if args.check:
        print(f"Watched brands: {len(brands)} | Calendar events generated: {len(events)}")
        return

    print(json.dumps(events, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
