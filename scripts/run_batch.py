"""Fault-Tolerant Sequential Batch Scraper (RUN BATCH) for Power of Now OS."""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from ops_validator import append_telemetry, evaluate_scrape_run, format_validation_card  # noqa: E402

MISSIONS_PATH = _SCRIPT_DIR.parent / "data" / "batch_missions.json"


def _load_missions_doc(path: Path | None = None) -> dict[str, Any]:
    target = path or MISSIONS_PATH
    if target.exists():
        try:
            loaded = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("missions"), list):
                return loaded
        except Exception:
            pass
    return {"schema_version": "1.0", "missions": []}


def _next_mission_id(existing: list[dict[str, Any]]) -> str:
    nums: list[int] = []
    for m in existing:
        mid = str(m.get("mission_id") or "")
        if mid.startswith("M") and mid[1:].isdigit():
            nums.append(int(mid[1:]))
    nxt = (max(nums) + 1) if nums else 1
    return f"M{nxt:02d}"


def append_batch_mission(
    mission_name: str,
    criteria: list[str] | None,
    reports: list[dict[str, Any]],
    brand_rows: list[dict[str, Any]],
    governorate: str,
    started_at: str,
    total_duration_s: float,
    missions_path: Path | None = None,
) -> dict[str, Any]:
    """Append a structured batch mission record non-destructively to data/batch_missions.json."""
    target = missions_path or MISSIONS_PATH
    doc = _load_missions_doc(target)
    missions: list[dict[str, Any]] = doc["missions"]

    total_brands = len(brand_rows)
    pass_cnt = sum(1 for r in brand_rows if r.get("verdict") == "PASS")
    partial_cnt = sum(1 for r in brand_rows if r.get("verdict") == "PARTIAL")
    fail_cnt = sum(1 for r in brand_rows if r.get("verdict") == "FAIL")
    avg_comp = round(sum(float(r.get("completeness_pct") or 0) for r in brand_rows) / total_brands, 1) if total_brands else 0.0
    total_tokens = sum(int(r.get("tokens") or 0) for r in brand_rows)
    total_cost = round(sum(float(r.get("cost_usd") or 0.0) for r in brand_rows), 6)

    status = "COMPLETED" if fail_cnt == 0 else ("PARTIAL" if (pass_cnt + partial_cnt) > 0 else "FAILED")
    mission = {
        "mission_id": _next_mission_id(missions),
        "name": (mission_name or "").strip() or f"دفعة تشغيل تلقائية ({total_brands} براندات)",
        "created_at": started_at,
        "governorate": governorate,
        "status": status,
        "search_criteria": [c.strip() for c in (criteria or []) if c and c.strip()],
        "summary": {
            "total_brands": total_brands,
            "pass_count": pass_cnt,
            "partial_count": partial_cnt,
            "fail_count": fail_cnt,
            "avg_completeness_pct": avg_comp,
            "total_duration_s": round(total_duration_s, 1),
            "total_tokens": total_tokens,
            "total_cost_usd": total_cost,
        },
        "brands": brand_rows,
    }
    missions.append(mission)
    doc["schema_version"] = "1.0"
    doc["missions"] = missions
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return mission


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def _infer_brand_name(url: str) -> str:
    parsed = urlparse(url.strip())
    slug = parsed.path.strip("/").split("/")[0] or parsed.netloc
    return slug.replace(".", " ").replace("_", " ").strip() or "Target Brand"


def _normalize_social_url(raw_url: str) -> str:
    """Validate and normalize social URLs (fixes instagram.com/_u/<handle> redirects and trims whitespace)."""
    u = _validate_target_url(raw_url)
    parsed = urlparse(u)
    host = parsed.netloc.lower()
    if "instagram.com" in host and parsed.path.startswith("/_u/"):
        handle = parsed.path[len("/_u/"):].strip("/").split("/")[0]
        if handle:
            return f"https://www.instagram.com/{handle}/"
    return u


def _collect_extra_urls(item: dict[str, Any]) -> list[str]:
    """Collect optional multi-platform URLs (IG / TikTok / Linktree) attached to a batch brand entry."""
    extras: list[str] = []
    for key in ("instagram_url", "tiktok_url", "linktree_url"):
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            extras.append(_normalize_social_url(val))
    for key in ("extra_urls", "links"):
        vals = item.get(key)
        if isinstance(vals, list):
            for v in vals:
                if isinstance(v, str) and v.strip():
                    extras.append(_normalize_social_url(v))
    # Preserve order while deduplicating
    return list(dict.fromkeys(extras))


def _is_linktree_url(url: str) -> bool:
    host = urlparse(url.strip()).netloc.lower()
    return any(d in host for d in ("linktr.ee", "beacons.ai", "bio.link", "taplink.cc"))


def _validate_target_url(raw_url: str) -> str:
    u = str(raw_url or "").strip()
    if not (u.startswith("http://") or u.startswith("https://")):
        raise ValueError(f"Invalid target URL (must start with http:// or https://): {u!r}")
    return u


def parse_batch_targets(raw_urls: str = "", file_path: str = "") -> list[dict[str, str]]:
    """Parse comma-separated URLs or a JSON/newline file into validated batch targets."""
    targets: list[dict[str, str]] = []
    if file_path:
        p = Path(file_path)
        text = p.read_text(encoding="utf-8-sig")
        stripped = text.lstrip()
        is_json_file = p.suffix.lower() == ".json" or stripped.startswith(("[", "{"))
        if is_json_file:
            try:
                loaded = json.loads(stripped)
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSON in batch targets file '{p}': {exc}") from exc
            if not isinstance(loaded, list):
                raise ValueError(f"Batch JSON file '{p}' must contain a JSON array of targets")
            for item in loaded:
                if isinstance(item, str) and item.strip():
                    u = _validate_target_url(item)
                    targets.append({"url": u, "name": _infer_brand_name(u)})
                elif isinstance(item, dict) and item.get("url"):
                    u = _normalize_social_url(str(item["url"]))
                    extra_urls = _collect_extra_urls(item)
                    targets.append({
                        "url": u,
                        "name": str(item.get("name") or _infer_brand_name(u)),
                        "governorate": str(item.get("governorate") or "auto"),
                        "category": str(item.get("category") or "auto"),
                        "group": str(item.get("group") or ""),
                        "extra_urls": extra_urls,
                        "has_linktree": any(_is_linktree_url(x) for x in [u, *extra_urls]),
                    })
                else:
                    raise ValueError(f"Invalid target entry in '{p}': {item!r}")
            return targets

        for ln in text.splitlines():
            u = ln.strip()
            if u and not u.startswith("#"):
                u = _validate_target_url(u)
                targets.append({"url": u, "name": _infer_brand_name(u)})
        return targets

    for token in (raw_urls or "").split(","):
        u = token.strip()
        if u:
            u = _validate_target_url(u)
            targets.append({"url": u, "name": _infer_brand_name(u)})
    return targets


def run_batch(
    targets: list[dict[str, str]],
    governorate: str = "auto",
    category: str = "auto",
    save_db: bool = False,
    pause_min: float = 8.0,
    pause_max: float = 18.0,
    telemetry_path: Path | None = None,
    scrape_fn: Any = None,
    mission_name: str = "",
    criteria: list[str] | None = None,
    missions_path: Path | None = None,
    record_mission: bool = True,
    brand_timeout_s: int = 1500,
) -> dict[str, Any]:
    """Execute sequential brand scrapes with human pauses, Windows-safe watchdog, and per-brand fault isolation."""
    if scrape_fn is None:
        from process_watchdog import run_callable_with_watchdog

        def _default_scrape(t: dict[str, str]) -> dict[str, Any]:
            if brand_timeout_s > 0:
                ok, res_obj, err = run_callable_with_watchdog(
                    "deep_scraper_v5",
                    "scrape_single_url_v5_default",
                    {
                        "target_url": t["url"],
                        "brand_name": t["name"],
                        "save_db": save_db,
                        "category": t.get("category") or category,
                        "governorate": t.get("governorate") or governorate,
                    },
                    timeout_s=float(brand_timeout_s),
                )
                if ok and isinstance(res_obj, dict):
                    return res_obj
                return {
                    "brand_name": t["name"],
                    "url": t["url"],
                    "error": f"PARTIAL (timeout): {err}" if (err and err.startswith("timeout_after_")) else f"Watchdog error: {err}",
                    "timeout_triggered": bool(err and err.startswith("timeout_after_")),
                    "timings": {"total_s": float(brand_timeout_s) if (err and err.startswith("timeout_after_")) else 0.0},
                }

            from deep_scraper_v5 import scrape_single_url_v5
            from scrapers import _open_browser_context, extract_egyptian_phones

            return scrape_single_url_v5(
                target_url=t["url"],
                brand_name=t["name"],
                open_context_fn=_open_browser_context,
                phone_extractor=extract_egyptian_phones,
                save_db=save_db,
                category=t.get("category") or category,
                governorate=t.get("governorate") or governorate,
            )

        scrape_fn = _default_scrape

    reports: list[dict[str, Any]] = []
    brand_rows: list[dict[str, Any]] = []
    cards: list[str] = []
    verdict_counts = {"PASS": 0, "PARTIAL": 0, "FAIL": 0}
    total_tokens = 0
    total_cost = 0.0
    started_at = datetime.now(timezone.utc).astimezone().isoformat()
    t_batch = time.perf_counter()

    total_n = len(targets)
    print(f"[RUN BATCH] Validated targets: {total_n}", flush=True)
    for idx, t in enumerate(targets, 1):
        print(f"  ({idx}/{total_n}) {t.get('name')} -> {t.get('url')} [{t.get('governorate') or governorate} | {t.get('category') or category}]", flush=True)

    for idx, target in enumerate(targets):
        brand_name = target.get("name") or _infer_brand_name(target.get("url", ""))
        print(f"\n[RUN BATCH {idx + 1}/{total_n}] >>> Starting: {brand_name} ({target.get('url')})", flush=True)
        try:
            res = scrape_fn(target)
        except Exception as exc:
            res = {
                "brand_name": brand_name,
                "url": target.get("url"),
                "error": f"Batch isolated error: {exc}",
                "timings": {"total_s": 0.0},
            }

        report = evaluate_scrape_run(res, command="RUN BATCH")
        if isinstance(res, dict) and res.get("timeout_triggered") and report.get("verdict") == "FAIL":
            report["verdict"] = "PARTIAL"
        append_telemetry(report, telemetry_path=telemetry_path)
        reports.append(report)
        card = format_validation_card(report)
        cards.append(card)
        print(card, flush=True)
        print("-" * 40, flush=True)
        v = report.get("verdict", "FAIL")
        verdict_counts[v] = verdict_counts.get(v, 0) + 1
        tokens = int((report.get("api_tokens") or {}).get("total_tokens") or 0)
        cost = float((report.get("api_tokens") or {}).get("est_cost_usd") or 0.0)
        total_tokens += tokens
        total_cost += cost
        brand_id = ""
        if isinstance(res, dict):
            brand_id = str(res.get("brand_id") or (res.get("supabase") or {}).get("brand_id") or "")
        brand_rows.append({
            "brand_id": brand_id,
            "brand_name": str(report.get("brand_name") or brand_name),
            "group": str(target.get("group") or ""),
            "category": str(target.get("category") or category),
            "governorate": str(report.get("governorate") or target.get("governorate") or governorate),
            "verdict": v,
            "completeness_pct": float(report.get("completeness_pct") or 0),
            "duration_s": round(float((report.get("duration") or {}).get("total_s") or 0.0), 1),
            "tokens": tokens,
            "cost_usd": round(cost, 6),
        })

        if idx < len(targets) - 1 and pause_max > 0:
            pause_s = random.uniform(max(0.0, pause_min), max(pause_min, pause_max))
            print(f"[RUN BATCH] Human pause {pause_s:.1f}s before next brand...", flush=True)
            time.sleep(pause_s)

    total_duration_s = round(time.perf_counter() - t_batch, 2)
    mission: dict[str, Any] | None = None
    if record_mission and targets:
        mission = append_batch_mission(
            mission_name=mission_name,
            criteria=criteria,
            reports=reports,
            brand_rows=brand_rows,
            governorate=governorate,
            started_at=started_at,
            total_duration_s=total_duration_s,
            missions_path=missions_path,
        )

    return {
        "status": "completed",
        "mission_id": mission.get("mission_id") if mission else "",
        "total_brands": len(targets),
        "verdict_counts": verdict_counts,
        "total_tokens": total_tokens,
        "est_cost_usd": round(total_cost, 6),
        "total_duration_s": total_duration_s,
        "reports": reports,
        "validation_cards": cards,
    }


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Power of Now OS — Fault-Tolerant RUN BATCH")
    parser.add_argument("--urls", type=str, default="", help="Comma-separated brand URLs")
    parser.add_argument("--file", type=str, default="", help="Optional JSON or text file with batch targets")
    parser.add_argument("--governorate", type=str, default="auto")
    parser.add_argument("--category", type=str, default="auto")
    parser.add_argument("--mission-name", type=str, default="", help="Optional Batch Mission title saved to data/batch_missions.json")
    parser.add_argument("--criteria", action="append", default=[], help="Repeatable search criterion line for the mission log")
    parser.add_argument("--save-db", action="store_true")
    parser.add_argument("--pause-min", type=float, default=8.0)
    parser.add_argument("--pause-max", type=float, default=18.0)
    parser.add_argument("--brand-timeout", type=int, default=1500, help="Hard per-brand anti-freeze timeout in seconds (default: 1500s / 25m)")
    args = parser.parse_args()

    targets = parse_batch_targets(raw_urls=args.urls, file_path=args.file)
    if not targets:
        print(json.dumps({"status": "error", "message": "No batch targets provided"}, ensure_ascii=False))
        return 1

    summary = run_batch(
        targets=targets,
        governorate=args.governorate,
        category=args.category,
        save_db=args.save_db,
        pause_min=args.pause_min,
        pause_max=args.pause_max,
        mission_name=args.mission_name,
        criteria=args.criteria,
        brand_timeout_s=args.brand_timeout,
    )
    print(json.dumps({k: v for k, v in summary.items() if k != "validation_cards"}, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
