"""Fault-Tolerant Sequential Batch Scraper (RUN BATCH) for Power of Now OS."""

from __future__ import annotations

import argparse
import json
import random
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from ops_validator import append_telemetry, evaluate_scrape_run, format_validation_card  # noqa: E402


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


def parse_batch_targets(raw_urls: str = "", file_path: str = "") -> list[dict[str, str]]:
    """Parse comma-separated URLs or a JSON/newline file into normalized batch targets."""
    targets: list[dict[str, str]] = []
    if file_path:
        p = Path(file_path)
        text = p.read_text(encoding="utf-8")
        try:
            loaded = json.loads(text)
            if isinstance(loaded, list):
                for item in loaded:
                    if isinstance(item, str) and item.strip():
                        targets.append({"url": item.strip(), "name": _infer_brand_name(item)})
                    elif isinstance(item, dict) and item.get("url"):
                        targets.append({
                            "url": str(item["url"]).strip(),
                            "name": str(item.get("name") or _infer_brand_name(str(item["url"]))),
                            "governorate": str(item.get("governorate") or "auto"),
                            "category": str(item.get("category") or "auto"),
                        })
                return targets
        except json.JSONDecodeError:
            for ln in text.splitlines():
                u = ln.strip()
                if u and not u.startswith("#"):
                    targets.append({"url": u, "name": _infer_brand_name(u)})
            return targets

    for token in (raw_urls or "").split(","):
        u = token.strip()
        if u:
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
) -> dict[str, Any]:
    """Execute sequential brand scrapes with human pauses and strict per-brand fault isolation."""
    if scrape_fn is None:
        from deep_scraper_v5 import scrape_single_url_v5
        from scrapers import _open_browser_context, extract_egyptian_phones

        def _default_scrape(t: dict[str, str]) -> dict[str, Any]:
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
    cards: list[str] = []
    verdict_counts = {"PASS": 0, "PARTIAL": 0, "FAIL": 0}
    total_tokens = 0
    total_cost = 0.0
    t_batch = time.perf_counter()

    for idx, target in enumerate(targets):
        brand_name = target.get("name") or _infer_brand_name(target.get("url", ""))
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
        append_telemetry(report, telemetry_path=telemetry_path)
        reports.append(report)
        cards.append(format_validation_card(report))
        v = report.get("verdict", "FAIL")
        verdict_counts[v] = verdict_counts.get(v, 0) + 1
        total_tokens += int((report.get("api_tokens") or {}).get("total_tokens") or 0)
        total_cost += float((report.get("api_tokens") or {}).get("est_cost_usd") or 0.0)

        if idx < len(targets) - 1 and pause_max > 0:
            time.sleep(random.uniform(max(0.0, pause_min), max(pause_min, pause_max)))

    return {
        "status": "completed",
        "total_brands": len(targets),
        "verdict_counts": verdict_counts,
        "total_tokens": total_tokens,
        "est_cost_usd": round(total_cost, 6),
        "total_duration_s": round(time.perf_counter() - t_batch, 2),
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
    parser.add_argument("--save-db", action="store_true")
    parser.add_argument("--pause-min", type=float, default=8.0)
    parser.add_argument("--pause-max", type=float, default=18.0)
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
    )
    for card in summary["validation_cards"]:
        print(card)
        print("-" * 40)
    print(json.dumps({k: v for k, v in summary.items() if k != "validation_cards"}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
