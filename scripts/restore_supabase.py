"""Safe, FK-Ordered, Non-Destructive Supabase Restore / Upsert Script.

- NEVER touches `agent2_runs`, `agent2_deliverables`, or `client_briefs`.
- Uses `Prefer: resolution=ignore-duplicates` so existing newer rows are preserved.
- Defaults to `--dry-run` unless `--live` is explicitly passed.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

import requests

try:
    from backup_supabase import DEFAULT_SUPABASE_URL, _configure_utf8_stdio, _load_dotenv_if_present, fetch_table_rows
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from backup_supabase import DEFAULT_SUPABASE_URL, _configure_utf8_stdio, _load_dotenv_if_present, fetch_table_rows

# Strict FK restore order; protected tables are deliberately EXCLUDED.
RESTORE_ORDER: tuple[str, ...] = (
    "brands",
    "social_metrics",
    "google_maps_data",
    "brand_dna",
    "brand_snapshots",
    "market_events",
    "meta_ads",
    "menu_items",
)
PROTECTED_TABLES = frozenset({"agent2_runs", "agent2_deliverables", "client_briefs"})


def _get_service_env() -> tuple[str, str]:
    _load_dotenv_if_present()
    url = os.getenv("SUPABASE_URL", "").strip().rstrip("/") or DEFAULT_SUPABASE_URL.rstrip("/")
    key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not key:
        raise RuntimeError("Missing SUPABASE_SERVICE_ROLE_KEY in .env")
    return url, key


def _auth_headers(api_key: str, prefer: str = "") -> dict[str, str]:
    hdrs = {"apikey": api_key} if api_key.startswith("sb_secret_") else {"apikey": api_key, "Authorization": f"Bearer {api_key}"}
    hdrs["Content-Type"] = "application/json"
    if prefer:
        hdrs["Prefer"] = prefer
    return hdrs


def _load_backup_tables(backup_path: Path, menu_items_path: Path | None = None) -> dict[str, list[dict[str, Any]]]:
    loaded: dict[str, list[dict[str, Any]]] = {}
    if backup_path.is_dir():
        for tbl in RESTORE_ORDER:
            f = backup_path / f"{tbl}.json"
            if f.exists():
                rows = json.loads(f.read_text(encoding="utf-8"))
                if isinstance(rows, list):
                    loaded[tbl] = rows
    else:
        raw = json.loads(backup_path.read_text(encoding="utf-8"))
        tables = raw.get("tables", raw)
        for tbl in RESTORE_ORDER:
            if tbl in tables and isinstance(tables[tbl], list):
                loaded[tbl] = tables[tbl]

    if menu_items_path and menu_items_path.exists():
        rows = json.loads(menu_items_path.read_text(encoding="utf-8"))
        if isinstance(rows, list):
            loaded["menu_items"] = rows

    # Hard guard against protected tables
    for pt in PROTECTED_TABLES:
        loaded.pop(pt, None)
    return loaded


import re


def _normalize_brand_name(raw: Any) -> str:
    """Normalize brand names for fuzzy dedup across UUID resets (strips pipe suffix, punctuation, extra spaces)."""
    s = str(raw or "").strip().lower()
    s = s.split("|")[0].strip()
    s = re.sub(r"[^a-z0-9\u0600-\u06ff]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _brand_matches_live(bname: str, live_norms: set[str]) -> bool:
    bnorm = _normalize_brand_name(bname)
    if not bnorm:
        return False
    if bnorm in live_norms:
        return True
    for ln in live_norms:
        if len(ln) >= 5 and (bnorm.startswith(ln + " ") or ln.startswith(bnorm + " ")):
            return True
    return False


def _row_identity(tbl: str, row: dict[str, Any]) -> str:
    rid = row.get("id")
    if rid is not None and str(rid).strip():
        return f"id:{rid}"
    if tbl == "brands":
        return f"name:{_normalize_brand_name(row.get('brand_name'))}"
    return json.dumps(row, sort_keys=True, ensure_ascii=False)[:120]


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Safe FK-ordered Supabase restore using ignore-duplicates + brand_name dedup.")
    parser.add_argument("--backup", required=True, help="Path to backup JSON file or archive supabase/ folder")
    parser.add_argument("--menu-items", default="", help="Optional separate menu_items.json path")
    parser.add_argument("--dry-run", action="store_true", help="Compare only; do not write to Supabase")
    parser.add_argument("--live", action="store_true", help="Execute live ignore-duplicates insert")
    args = parser.parse_args()

    if not args.dry_run and not args.live:
        args.dry_run = True
    if args.dry_run and args.live:
        raise ValueError("Pass either --dry-run or --live, not both.")

    backup_path = Path(args.backup)
    if not backup_path.exists():
        raise FileNotFoundError(f"Backup not found: {backup_path}")
    menu_path = Path(args.menu_items) if args.menu_items else None

    source_tables = _load_backup_tables(backup_path, menu_path)
    url, key = _get_service_env()

    # Step 0: Determine which backup brand_ids match existing live brands (by UUID or normalized brand_name)
    live_brands = fetch_table_rows(url, key, "brands")
    live_brand_ids = {str(r["id"]) for r in live_brands if r.get("id")}
    live_brand_names_norm = {_normalize_brand_name(r.get("brand_name")) for r in live_brands if r.get("brand_name")}
    src_brands = source_tables.get("brands", [])
    skipped_backup_brand_ids: set[str] = set()
    allowed_brand_ids: set[str] = set(live_brand_ids)
    skipped_brand_names: list[str] = []
    added_brand_names: list[str] = []

    for b in src_brands:
        bid = str(b.get("id") or "")
        bname = str(b.get("brand_name") or "")
        bnorm = _normalize_brand_name(bname)
        if bid in live_brand_ids or _brand_matches_live(bname, live_brand_names_norm):
            if bid:
                skipped_backup_brand_ids.add(bid)
            skipped_brand_names.append(bname)
        else:
            if bid:
                allowed_brand_ids.add(bid)
            added_brand_names.append(bname)

    report: list[dict[str, Any]] = []
    inserted_total = 0

    for tbl in RESTORE_ORDER:
        src_rows = source_tables.get(tbl, [])
        if not src_rows:
            report.append({"table": tbl, "backup_rows": 0, "live_before": 0, "would_skip_existing": 0, "would_add_new": 0})
            continue

        live_rows = live_brands if tbl == "brands" else fetch_table_rows(url, key, tbl)
        live_ids = {_row_identity(tbl, r) for r in live_rows}

        new_rows: list[dict[str, Any]] = []
        skipped = 0
        fk_skipped = 0
        for r in src_rows:
            ident = _row_identity(tbl, r)
            if tbl == "brands":
                bid = str(r.get("id") or "")
                bnorm = _normalize_brand_name(r.get("brand_name"))
                if ident in live_ids or bid in skipped_backup_brand_ids or _brand_matches_live(str(r.get("brand_name") or ""), live_brand_names_norm):
                    skipped += 1
                    continue
            else:
                parent_bid = str(r.get("brand_id") or "")
                if parent_bid and parent_bid in skipped_backup_brand_ids:
                    skipped += 1
                    continue
                if parent_bid and parent_bid not in allowed_brand_ids:
                    fk_skipped += 1
                    continue
                if ident in live_ids:
                    skipped += 1
                    continue
            new_rows.append(r)

        entry: dict[str, Any] = {
            "table": tbl,
            "backup_rows": len(src_rows),
            "live_before": len(live_rows),
            "would_skip_existing": skipped,
            "would_skip_fk_orphan": fk_skipped,
            "would_add_new": len(new_rows),
        }

        if args.live and new_rows:
            endpoint = f"{url}/rest/v1/{tbl}"
            chunk_size = 200
            tbl_inserted = 0
            for i in range(0, len(new_rows), chunk_size):
                chunk = new_rows[i : i + chunk_size]
                resp = requests.post(
                    endpoint,
                    headers=_auth_headers(key, prefer="resolution=ignore-duplicates,return=minimal"),
                    json=chunk,
                    timeout=30,
                )
                if not resp.ok:
                    entry["error"] = f"{resp.status_code}: {resp.text[:250]}"
                    break
                tbl_inserted += len(chunk)
            entry["sent_rows"] = tbl_inserted
            inserted_total += tbl_inserted

        report.append(entry)

    out = {
        "mode": "live_ignore_duplicates" if args.live else "dry_run",
        "protected_tables_skipped": sorted(PROTECTED_TABLES),
        "brands_skipped_as_existing": skipped_brand_names,
        "brands_to_add_new": added_brand_names,
        "tables": report,
        "total_would_add_new": sum(r["would_add_new"] for r in report),
        "total_would_skip": sum(r["would_skip_existing"] for r in report),
    }
    if args.live:
        out["total_sent_rows"] = inserted_total
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
