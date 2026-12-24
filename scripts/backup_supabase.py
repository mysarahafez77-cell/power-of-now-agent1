"""Local JSON Backup Exporter for Power of Now OS (All 11 Supabase Tables)."""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import requests

DEFAULT_SUPABASE_URL = "https://rgxpoeslvulyhrpztfwv.supabase.co"
DEFAULT_SUPABASE_ANON_KEY = (
    "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9."
    "eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InJneHBvZXNsdnVseWhycHp0Znd2Iiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTY4MjQ3NzEsImV4cCI6MjExMjQwMDc3MX0."
    "7zyyIWUvTfbv-QL104c7kMbFvqiCMYuKAd_mTpGT4Y0"
)
PROJECT_REF = "rgxpoeslvulyhrpztfwv"
TABLES = (
    "brands",
    "social_metrics",
    "meta_ads",
    "google_maps_data",
    "brand_dna",
    "brand_snapshots",
    "market_events",
    "client_briefs",
    "menu_items",
    "agent2_runs",
    "agent2_deliverables",
)

_ROOT_DIR = Path(__file__).resolve().parent.parent


def _configure_utf8_stdio() -> None:
    """Ensure Windows console stdout/stderr handle Arabic and Unicode cleanly."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def _load_dotenv_if_present() -> None:
    """Load key=value pairs from .env into os.environ without overwriting existing vars."""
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


def fetch_table_rows(supabase_url: str, api_key: str, table: str, page_size: int = 1000) -> list[dict[str, Any]]:
    """Fetch all rows from a Supabase REST table using Range pagination."""
    rows: list[dict[str, Any]] = []
    offset = 0
    endpoint = f"{supabase_url.rstrip('/')}/rest/v1/{table}"
    while True:
        auth_hdrs = {"apikey": api_key} if api_key.startswith("sb_secret_") else {"apikey": api_key, "Authorization": f"Bearer {api_key}"}
        headers = {
            **auth_hdrs,
            "Accept": "application/json",
            "Range-Unit": "items",
            "Range": f"{offset}-{offset + page_size - 1}",
        }
        resp = requests.get(endpoint, params={"select": "*"}, headers=headers, timeout=30)
        if not resp.ok:
            raise RuntimeError(f"Failed to fetch table '{table}' ({resp.status_code}): {resp.text[:250]}")
        batch = resp.json()
        if not isinstance(batch, list):
            raise RuntimeError(f"Unexpected payload type for table '{table}': {type(batch).__name__}")
        rows.extend(batch)
        if len(batch) < page_size:
            break
        offset += page_size
    return rows


def export_backup(out_path: Path | None = None, check_only: bool = False) -> dict[str, Any]:
    """Export all 7 Supabase tables and optionally write a timestamped local JSON file."""
    _load_dotenv_if_present()
    supabase_url = os.getenv("SUPABASE_URL", DEFAULT_SUPABASE_URL)
    api_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip() or os.getenv("SUPABASE_ANON_KEY", DEFAULT_SUPABASE_ANON_KEY)

    tables_data: dict[str, list[dict[str, Any]]] = {}
    table_counts: dict[str, int] = {}
    for table in TABLES:
        rows = fetch_table_rows(supabase_url, api_key, table)
        tables_data[table] = rows
        table_counts[table] = len(rows)

    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "exported_at": now.isoformat(),
        "project_ref": PROJECT_REF,
        "table_counts": table_counts,
        "tables": tables_data,
    }

    saved_path: str | None = None
    if not check_only:
        target = out_path or (_ROOT_DIR / "backups" / f"supabase_backup_{now.strftime('%Y%m%d_%H%M%S')}.json")
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        saved_path = str(target)

    return {
        "status": "checked" if check_only else "backed_up",
        "exported_at": payload["exported_at"],
        "project_ref": PROJECT_REF,
        "table_counts": table_counts,
        "total_rows": sum(table_counts.values()),
        "backup_file": saved_path,
    }


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Export live Supabase tables to a local JSON backup")
    parser.add_argument("--out", type=str, default="", help="Optional custom output JSON path")
    parser.add_argument("--check", action="store_true", help="Print live row counts without writing a file")
    args = parser.parse_args()

    out_path = Path(args.out) if args.out else None
    summary = export_backup(out_path=out_path, check_only=args.check)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
