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
from datetime import UTC, datetime, timedelta

import requests

DEFAULT_SUPABASE_URL = "https://rgxpoeslvulyhrpztfwv.supabase.co"
DEFAULT_SUPABASE_ANON_KEY = ""  # Loaded from .env (never hardcoded in source control)


def _load_dotenv_if_present() -> None:
    """Load key=value pairs from .env into os.environ without overwriting existing vars."""
    env_path = pathlib.Path(__file__).resolve().parent.parent / ".env"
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


def fetch_watched_brands(supabase_url: str, api_key: str) -> tuple[list[dict], dict[str, int]]:
    """Fetch watched brands and active Meta Ads counts per brand_id via Supabase REST."""
    auth_hdrs = {"apikey": api_key} if api_key.startswith("sb_secret_") else {"apikey": api_key, "Authorization": f"Bearer {api_key}"}
    headers = {
        **auth_hdrs,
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
    now = datetime.now(UTC)
    events = []

    for b in brands:
        bid = b["id"]
        name = b["brand_name"]
        category = b.get("category") or "Market Sector"
        interval_days = int(b.get("watch_interval_days") or 14)
        sig_type = b.get("signal_type") or ""
        sig_evidence = b.get("signal_evidence") or ""
        rec_task = b.get("recommended_task") or ""
        active_ads = ad_counts.get(bid, 0)

        # Strict Signal-Driven Gate: skip generic non-signal brands
        if not sig_type or not rec_task:
            continue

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

        short_name = name.split("|")[0].strip()
        description = (
            f"Brand: {name}\n"
            f"Sector: {category}\n"
            f"Signal Type: {sig_type}\n"
            f"Evidence: {sig_evidence or 'See dashboard Brand DNA drawer'}\n"
            f"Recommended Task: {rec_task}\n"
            f"Human Verified: {'Yes' if b.get('human_verified') else 'No'}\n"
            f"Last Completed: {b.get('last_completed_at') or 'Never'}\n"
            f"Active Meta Ads: {active_ads}"
        )

        events.append({
            "brand_id": bid,
            "brand_name": name,
            "signal_type": sig_type,
            "signal_evidence": sig_evidence,
            "recommended_task": rec_task,
            "is_due": is_due,
            "summary": f"[{sig_type}] {short_name} — {rec_task}",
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
        dt_start = datetime.fromisoformat(ev["start_time"]).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
        dt_end = datetime.fromisoformat(ev["end_time"]).astimezone(UTC).strftime("%Y%m%dT%H%M%SZ")
        uid = f"pon-{ev['brand_id']}@powerofnow.os"
        desc = ev["description"].replace("\n", "\\n")
        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{datetime.now(UTC).strftime('%Y%m%dT%H%M%SZ')}",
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

    _load_dotenv_if_present()
    url = os.getenv("SUPABASE_URL", DEFAULT_SUPABASE_URL)
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip() or os.getenv("SUPABASE_ANON_KEY", DEFAULT_SUPABASE_ANON_KEY).strip()
    if not key:
        raise RuntimeError("Missing SUPABASE_SERVICE_ROLE_KEY or SUPABASE_ANON_KEY in environment/.env")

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
