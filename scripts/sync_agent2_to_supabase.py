"""Sync Agent 2 Markdown deliverable packs into Supabase (agent2_runs / agent2_deliverables).

Reads local `.env` (requires SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY — NO anon fallback
and NO secret printing) and reads `power-of-now-agent2/clients/*/*.md` strictly read-only.
Supports `--dry-run` and idempotent upserts keyed on (brand_id, run_slug) and
(run_id, section_order).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

import requests

try:
    from dotenv import load_dotenv
except ImportError:
    load_dotenv = None

REPO_ROOT = Path(__file__).resolve().parent.parent

SECTION_MAP: dict[int, tuple[str, str]] = {
    1: ("demo_asset", "client_shareable"),
    2: ("outreach_message", "internal_only"),
    3: ("technical_proposal", "client_shareable"),
    4: ("sales_deck_outline", "client_shareable"),
    5: ("pre_meeting_brief", "internal_only"),
    6: ("human_approval_checklist", "internal_only"),
}

SECTION_HEADING_RE = re.compile(r"^##\s+(\d+)\.\s+(.+?)\s*$", re.MULTILINE)


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def _load_local_env(env_path: Path) -> None:
    if not env_path.exists():
        return
    if callable(load_dotenv):
        load_dotenv(env_path, override=False)
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


try:
    from backup_supabase import DEFAULT_SUPABASE_URL
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from backup_supabase import DEFAULT_SUPABASE_URL


def _get_required_env() -> tuple[str, str]:
    _load_local_env(REPO_ROOT / ".env")
    url = os.getenv("SUPABASE_URL", "").strip().rstrip("/") or DEFAULT_SUPABASE_URL.rstrip("/")
    service_key = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
    if not service_key:
        raise RuntimeError("Missing required environment variable in .env: SUPABASE_SERVICE_ROLE_KEY")
    return url, service_key


def _build_headers(api_key: str, *, prefer: str = "") -> dict[str, str]:
    auth_hdrs = (
        {"apikey": api_key}
        if api_key.startswith("sb_secret_")
        else {"apikey": api_key, "Authorization": f"Bearer {api_key}"}
    )
    headers = {
        **auth_hdrs,
        "Content-Type": "application/json",
    }
    if prefer:
        headers["Prefer"] = prefer
    return headers


def _extract_header_meta(md_text: str) -> dict[str, Any]:
    """Extract optional agent_version, entry_wedge, and skills_invoked from the top header."""
    first_section = SECTION_HEADING_RE.search(md_text)
    header = md_text[: first_section.start()] if first_section else md_text[:2000]

    version_match = re.search(r"power-of-now-agent2\s+(v[0-9]+\.[0-9]+(?:\.[0-9]+)?)", header, re.I)
    agent_version = version_match.group(1) if version_match else "v2.0.0"

    wedge_match = re.search(r"Entry-Wedge[^:\n]*:\**\s*`?([^`\n]+?)`?\s*$", header, re.MULTILINE | re.I)
    entry_wedge = wedge_match.group(1).strip(" *`") if wedge_match else "Marketing & Social Media Management"

    skills: list[str] = []
    skills_block = re.search(r"المهارات المستدعاة.*?:\**\s*\n\s*`([^`]+)`", header, re.DOTALL)
    if skills_block:
        raw_chain = skills_block.group(1)
        for token in re.split(r"[→+,]", raw_chain):
            cleaned = token.strip()
            if cleaned and re.match(r"^[a-z0-9-]+$", cleaned) and cleaned not in skills:
                skills.append(cleaned)

    return {
        "agent_version": agent_version,
        "entry_wedge": entry_wedge,
        "skills_invoked": skills,
    }


def parse_stage02_markdown(md_text: str) -> list[dict[str, Any]]:
    """Split markdown by `## 1.` .. `## 6.` headings into deliverable payloads."""
    matches = list(SECTION_HEADING_RE.finditer(md_text))
    if not matches:
        raise ValueError("No numbered '## N. Title' sections found in markdown file.")

    deliverables: list[dict[str, Any]] = []
    for idx, m in enumerate(matches):
        sec_num = int(m.group(1))
        title = m.group(2).strip()
        start = m.start()
        end = matches[idx + 1].start() if idx + 1 < len(matches) else len(md_text)
        content_md = md_text[start:end].strip()
        content_md = re.sub(r"\n+---\s*$", "", content_md).strip()

        deliv_type, visibility = SECTION_MAP.get(sec_num, (f"section_{sec_num}", "internal_only"))
        meta: dict[str, Any] = {}
        if "[Human Entry Required]" in content_md:
            meta["needs_human_pricing"] = True
        if "للتحقق والتوحيد" in content_md:
            meta["has_verification_items"] = True

        deliverables.append(
            {
                "section_order": sec_num,
                "deliverable_type": deliv_type,
                "title": title,
                "visibility": visibility,
                "approval_status": "draft_for_human_approval",
                "content_md": content_md,
                "metadata": meta,
            }
        )
    return deliverables


def resolve_brand_id(supabase_url: str, service_key: str, brand_query: str) -> tuple[str, str]:
    resp = requests.get(
        f"{supabase_url}/rest/v1/brands",
        params={"select": "id,brand_name"},
        headers=_build_headers(service_key),
        timeout=20,
    )
    resp.raise_for_status()
    rows = resp.json()
    q = brand_query.strip().lower()
    if not q:
        raise ValueError("Brand name query must be non-empty.")

    for r in rows:
        if str(r.get("brand_name") or "").strip().lower() == q:
            return str(r["id"]), str(r["brand_name"])

    matches = [r for r in rows if q in str(r.get("brand_name") or "").lower()]
    if len(matches) == 1:
        return str(matches[0]["id"]), str(matches[0]["brand_name"])
    if len(matches) > 1:
        names = ", ".join(str(m.get("brand_name")) for m in matches)
        raise ValueError(f"Ambiguous brand query '{brand_query}'. Matches: {names}")
    available = ", ".join(str(r.get("brand_name")) for r in rows)
    raise ValueError(f"Brand '{brand_query}' not found in public.brands. Available: {available}")


def _relative_source_label(file_path: Path) -> str:
    try:
        return file_path.resolve().relative_to(REPO_ROOT).as_posix()
    except ValueError:
        return file_path.name


def upsert_run(supabase_url: str, service_key: str, payload: dict[str, Any]) -> dict[str, Any]:
    resp = requests.post(
        f"{supabase_url}/rest/v1/agent2_runs",
        params={"on_conflict": "brand_id,run_slug"},
        headers=_build_headers(service_key, prefer="resolution=merge-duplicates,return=representation"),
        json=payload,
        timeout=20,
    )
    resp.raise_for_status()
    data = resp.json()
    if isinstance(data, list) and data:
        return data[0]
    raise RuntimeError(f"Unexpected response from agent2_runs upsert: {resp.status_code}")


def upsert_deliverables(supabase_url: str, service_key: str, payloads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    resp = requests.post(
        f"{supabase_url}/rest/v1/agent2_deliverables",
        params={"on_conflict": "run_id,section_order"},
        headers=_build_headers(service_key, prefer="resolution=merge-duplicates,return=representation"),
        json=payloads,
        timeout=30,
    )
    resp.raise_for_status()
    data = resp.json()
    return data if isinstance(data, list) else []


def parse_v2_json(raw_json: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Parse Agent 2 v2.0.0 structured JSON payload into run meta + deliverable rows."""
    header_meta = {
        "agent_version": str(raw_json.get("agent_version") or "v2.0.0"),
        "entry_wedge": str(raw_json.get("entry_wedge") or "Marketing & Social Media Management"),
        "skills_invoked": list(raw_json.get("skills_invoked") or []),
    }
    raw_delivs = raw_json.get("deliverables") or []
    if not isinstance(raw_delivs, list) or not raw_delivs:
        raise ValueError("v2 JSON must contain a non-empty 'deliverables' list.")

    deliverables: list[dict[str, Any]] = []
    for idx, item in enumerate(raw_delivs, start=1):
        sec_order = int(item.get("section_order") or idx)
        deliv_type = str(item.get("deliverable_type") or f"section_{sec_order}")
        title = str(item.get("title") or deliv_type)
        visibility = str(item.get("visibility") or "internal_only")
        approval_status = str(item.get("approval_status") or "draft_for_human_approval")
        data = item.get("data") if isinstance(item.get("data"), dict) else {}
        serialized = json.dumps(data, ensure_ascii=False, indent=2)
        content_md = str(item.get("content_md") or "").strip() or f"## {sec_order}. {title}\n\n```json\n{serialized}\n```"

        meta: dict[str, Any] = {
            "schema_version": str(raw_json.get("schema_version") or "2.0.0"),
            "structured": data,
        }
        if "[Human Entry Required]" in serialized or "[Human Entry Required]" in content_md:
            meta["needs_human_pricing"] = True
        if "للتحقق والتوحيد" in serialized or "يُؤكَّد" in serialized or "تُؤكَّد" in serialized:
            meta["has_verification_items"] = True

        deliverables.append(
            {
                "section_order": sec_order,
                "deliverable_type": deliv_type,
                "title": title,
                "visibility": visibility,
                "approval_status": approval_status,
                "content_md": content_md,
                "metadata": meta,
            }
        )
    return header_meta, deliverables


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Idempotently sync Agent 2 v2 JSON or legacy markdown deliverables into Supabase.")
    parser.add_argument("--file", required=True, help="Path to Agent 2 v2 JSON or markdown deliverable file")
    parser.add_argument("--brand-name", required=True, help="Brand name (exact or unique substring) in public.brands")
    parser.add_argument("--run-slug", default="", help="Optional run_slug (defaults to file stem or JSON run_slug)")
    parser.add_argument("--run-type", default="", help="run_type value (defaults to JSON run_type or stage02_pitch)")
    parser.add_argument("--dry-run", action="store_true", help="Parse and print summary without writing to Supabase")
    args = parser.parse_args()

    file_path = Path(args.file)
    if not file_path.exists():
        raise FileNotFoundError(f"Deliverable file not found: {file_path}")

    raw_text = file_path.read_text(encoding="utf-8")
    if file_path.suffix.lower() == ".json":
        raw_json = json.loads(raw_text)
        header_meta, deliverables = parse_v2_json(raw_json)
        run_slug = (args.run_slug or str(raw_json.get("run_slug") or "") or file_path.stem).strip()
        run_type = (args.run_type or str(raw_json.get("run_type") or "") or "v2_output_first").strip()
    else:
        header_meta = _extract_header_meta(raw_text)
        deliverables = parse_stage02_markdown(raw_text)
        run_slug = (args.run_slug or file_path.stem).strip()
        run_type = (args.run_type or "stage02_pitch").strip()

    source_label = _relative_source_label(file_path)

    if args.dry_run:
        # In dry-run mode, avoid failing if .env/network is offline; resolve brand_id only if env is present.
        brand_id = str(raw_json.get("brand_id") or "unavailable") if file_path.suffix.lower() == ".json" else "unavailable"
        resolved_brand_name = args.brand_name
        try:
            supabase_url, service_key = _get_required_env()
            brand_id, resolved_brand_name = resolve_brand_id(supabase_url, service_key, args.brand_name)
        except Exception:
            pass
    else:
        supabase_url, service_key = _get_required_env()
        brand_id, resolved_brand_name = resolve_brand_id(supabase_url, service_key, args.brand_name)

    summary = {
        "mode": "dry_run" if args.dry_run else "live_upsert",
        "brand_id": brand_id,
        "brand_name": resolved_brand_name,
        "run_slug": run_slug,
        "run_type": run_type,
        "agent_version": header_meta["agent_version"],
        "entry_wedge": header_meta["entry_wedge"],
        "skills_invoked_count": len(header_meta["skills_invoked"]),
        "source_file": source_label,
        "deliverables_count": len(deliverables),
        "deliverables": [
            {
                "section_order": d["section_order"],
                "deliverable_type": d["deliverable_type"],
                "visibility": d["visibility"],
                "approval_status": d["approval_status"],
                "title": d["title"],
                "content_len": len(d["content_md"]),
                "has_structured": "structured" in d["metadata"],
                "metadata_flags": {k: v for k, v in d["metadata"].items() if k != "structured"},
            }
            for d in deliverables
        ],
    }

    if args.dry_run:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
        return 0

    run_row = upsert_run(
        supabase_url,
        service_key,
        {
            "brand_id": brand_id,
            "run_slug": run_slug,
            "run_type": run_type,
            "agent_version": header_meta["agent_version"],
            "entry_wedge": header_meta["entry_wedge"],
            "skills_invoked": header_meta["skills_invoked"],
            "status": "draft_for_human_approval",
            "source_file": source_label,
        },
    )
    run_id = str(run_row["id"])

    deliv_payloads = [
        {
            "run_id": run_id,
            "brand_id": brand_id,
            "section_order": d["section_order"],
            "deliverable_type": d["deliverable_type"],
            "title": d["title"],
            "visibility": d["visibility"],
            "approval_status": d["approval_status"],
            "content_md": d["content_md"],
            "metadata": d["metadata"],
        }
        for d in deliverables
    ]
    saved_delivs = upsert_deliverables(supabase_url, service_key, deliv_payloads)

    summary["run_id"] = run_id
    summary["saved_deliverables_count"] = len(saved_delivs)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
