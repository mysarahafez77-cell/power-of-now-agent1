"""Owner Screenshot Ingestion Engine (ADD SCREENSHOTS) for Power of Now OS."""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import sys
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path
from typing import Any

import requests

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from deep_scraper_v5 import (  # noqa: E402
    _filter_and_dedupe_hex_colors,
    _is_valid_comment_line,
    _load_dotenv_if_present,
    _quantize_pil_image,
    _supa_request,
    find_existing_brand_id,
    merge_non_destructive,
)

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".jfif"}


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def discover_image_files(raw_path: str, max_images: int = 6) -> list[Path]:
    """Discover supported screenshot files from a folder or comma-separated file paths."""
    found: list[Path] = []
    seen: set[Path] = set()
    for token in (raw_path or "").split(","):
        cleaned = token.strip().strip('"').strip("'")
        if not cleaned:
            continue
        p = Path(cleaned)
        if not p.exists():
            continue
        if p.is_dir():
            for child in sorted(p.iterdir()):
                if child.is_file() and child.suffix.lower() in SUPPORTED_EXTENSIONS:
                    resolved = child.resolve()
                    if resolved not in seen:
                        seen.add(resolved)
                        found.append(child)
        elif p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS:
            resolved = p.resolve()
            if resolved not in seen:
                seen.add(resolved)
                found.append(p)
        if len(found) >= max_images:
            break
    return found[:max_images]


def _image_to_jpeg_bytes(image_path: Path) -> bytes:
    """Normalize PNG/JPG/WEBP/JFIF into compact RGB JPEG bytes for fast Gemini Vision upload."""
    from PIL import Image

    with Image.open(image_path) as img:
        rgb = img.convert("RGB")
        rgb.thumbnail((1024, 1024))
        buf = BytesIO()
        rgb.save(buf, format="JPEG", quality=80)
        return buf.getvalue()


def extract_colors_from_screenshots(image_paths: list[Path], limit: int = 4) -> list[str]:
    """Extract filtered dominant brand colors across owner screenshots using Pillow."""
    try:
        from PIL import Image
    except ImportError:
        return []

    collected: list[str] = []
    for img_path in image_paths[:4]:
        try:
            with Image.open(img_path) as img:
                collected.extend(_quantize_pil_image(img, num_colors=limit))
        except Exception:
            continue
    return _filter_and_dedupe_hex_colors(collected, limit=limit)


def analyze_owner_screenshots_with_gemini(
    image_paths: list[Path],
    brand_name: str,
    notes: str = "",
) -> dict[str, Any]:
    """Run Gemini Vision strictly under the 100% Evidence Rule on owner screenshots."""
    _load_dotenv_if_present()
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return {
            "vision_status": "skipped_no_api_key",
            "token_usage": {},
            "cover_hero_message": None,
            "visual_dna": {"logo_colors": [], "primary_colors": []},
            "core_products_pricing": [],
            "active_offer_mechanics": [],
            "raw_comments_sample": [],
            "phones": [],
            "meta_ads_visible": [],
            "price_transparency": "unknown",
        }

    parts: list[dict[str, Any]] = [
        {
            "text": (
                f"You are extracting 100% evidence-only intelligence from owner-provided screenshots for Egyptian brand '{brand_name}'.\n"
                f"Owner field notes (if any): {notes or 'None'}\n"
                "CRITICAL 100% EVIDENCE RULE: Extract ONLY what is explicitly visible in the screenshots. NEVER invent or extrapolate missing prices, comments, offers, or ads.\n"
                "Return ONLY valid JSON with these exact keys:\n"
                "1. cover_hero_message: exact verbatim headline/slogan printed in banner/cover screenshots (null if none).\n"
                "2. visual_dna: { logo_colors: [hex], primary_colors: [hex], photography_quality: 'high'|'medium'|'low', style: string }. Exclude white (#FFFFFF), gray UI, and Facebook blue (#1877F2).\n"
                "3. core_products_pricing: array of visible menu/post items & prices e.g. [{\"item\": \"...\", \"price\": \"250 EGP\", \"original_price\": null}]. Return [] if no prices appear.\n"
                "4. active_offer_mechanics: array of visible promo/discount mechanics (e.g. ['خصم 20%', 'توصيل مجاني']).\n"
                "5. raw_comments_sample: array of verbatim customer comments/questions visible in comment screenshots (empty [] if none).\n"
                "6. phones: array of visible Egyptian phone numbers.\n"
                "7. meta_ads_visible: array of visible ad screenshots [{headline, ad_text, cta, media_type}] (empty [] if none).\n"
                "8. price_transparency: 'public' | 'mixed' | 'hidden_dm' | 'unknown'."
            )
        }
    ]

    loaded = 0
    for idx, img_path in enumerate(image_paths[:4], start=1):
        try:
            jpg_bytes = _image_to_jpeg_bytes(img_path)
            parts.append({"text": f"Owner Screenshot {idx} ({img_path.name}):"})
            parts.append({
                "inline_data": {
                    "mime_type": "image/jpeg",
                    "data": base64.b64encode(jpg_bytes).decode("ascii"),
                }
            })
            loaded += 1
        except Exception:
            continue

    if loaded == 0:
        return {"vision_status": "no_readable_images", "token_usage": {}}

    models_to_try = ("gemini-2.5-flash-lite", "gemini-flash-latest", "gemini-3-flash-preview")
    last_err: Exception | None = None
    for model_name in models_to_try:
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        try:
            resp = requests.post(
                endpoint,
                headers={"x-goog-api-key": api_key},
                json={
                    "contents": [{"parts": parts}],
                    "generationConfig": {"responseMimeType": "application/json", "temperature": 0.1},
                },
                timeout=(10, 25),
            )
            if resp.status_code in (404, 429, 503):
                last_err = requests.HTTPError(f"{resp.status_code} for {model_name}")
                continue
            resp.raise_for_status()
            data = resp.json()
            text = data["candidates"][0]["content"]["parts"][0]["text"]
            parsed = json.loads(text)
            usage = data.get("usageMetadata") or {}
            parsed["vision_status"] = f"analyzed ({model_name})"
            parsed["token_usage"] = {
                "model": model_name,
                "prompt_tokens": usage.get("promptTokenCount", 0),
                "output_tokens": usage.get("candidatesTokenCount", 0),
                "total_tokens": usage.get("totalTokenCount", 0),
            }
            return parsed
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
            last_err = exc
            break
        except Exception as exc:
            last_err = exc
            continue

    return {
        "vision_status": f"error: {last_err}",
        "token_usage": {},
        "cover_hero_message": None,
        "visual_dna": {"logo_colors": [], "primary_colors": []},
        "core_products_pricing": [],
        "active_offer_mechanics": [],
        "raw_comments_sample": [],
        "phones": [],
        "meta_ads_visible": [],
        "price_transparency": "unknown",
    }


def ingest_screenshots(
    brand_name: str,
    raw_path: str,
    governorate: str = "auto",
    category: str = "auto",
    notes: str = "",
    save_db: bool = False,
    dry_run: bool = False,
    skip_vision: bool = False,
) -> dict[str, Any]:
    """Ingest owner screenshots via Pillow + Vision and merge non-destructively into Supabase."""
    images = discover_image_files(raw_path, max_images=6)
    if not images:
        return {
            "status": "no_images_found",
            "brand_name": brand_name,
            "path": raw_path,
            "images": [],
        }

    pillow_colors = extract_colors_from_screenshots(images, limit=4)
    if skip_vision:
        vision: dict[str, Any] = {
            "vision_status": "skipped_by_flag",
            "token_usage": {},
            "cover_hero_message": None,
            "visual_dna": {"logo_colors": [], "primary_colors": []},
            "core_products_pricing": [],
            "active_offer_mechanics": [],
            "raw_comments_sample": [],
            "phones": [],
            "meta_ads_visible": [],
            "price_transparency": "unknown",
        }
    else:
        vision = analyze_owner_screenshots_with_gemini(images, brand_name=brand_name, notes=notes)

    raw_vdna = dict(vision.get("visual_dna") or {})
    merged_logo_colors = _filter_and_dedupe_hex_colors(
        pillow_colors + list(raw_vdna.get("logo_colors") or []),
        limit=4,
    )
    merged_primary_colors = _filter_and_dedupe_hex_colors(
        merged_logo_colors + list(raw_vdna.get("primary_colors") or []),
        limit=4,
    )
    raw_vdna["logo_colors"] = merged_logo_colors
    raw_vdna["primary_colors"] = merged_primary_colors

    cleaned_comments = [
        re.sub(r"\s+", " ", str(c)).strip()[:220]
        for c in (vision.get("raw_comments_sample") or [])
        if _is_valid_comment_line(c)
    ]

    incoming_bp: dict[str, Any] = {
        "price_transparency": vision.get("price_transparency") or "unknown",
        "core_products_pricing": vision.get("core_products_pricing") or [],
        "active_offer_mechanics": vision.get("active_offer_mechanics") or [],
    }
    if vision.get("phones"):
        incoming_bp["sales_channels"] = {"phones": vision["phones"]}

    incoming_me: dict[str, Any] = {
        "visual_dna": raw_vdna,
    }
    if vision.get("cover_hero_message"):
        incoming_me["cover_hero_message"] = vision["cover_hero_message"]

    incoming_ap: dict[str, Any] = {}
    if cleaned_comments:
        incoming_ap["raw_comments_sample"] = cleaned_comments[:20]

    summary: dict[str, Any] = {
        "status": "dry_run" if (dry_run or not save_db) else "saved",
        "brand_name": brand_name,
        "images_processed": [str(p) for p in images],
        "pillow_colors": pillow_colors,
        "vision_status": vision.get("vision_status"),
        "token_usage": vision.get("token_usage") or {},
        "extracted_preview": {
            "primary_colors": merged_primary_colors,
            "core_products_pricing_count": len(incoming_bp["core_products_pricing"]),
            "active_offer_mechanics": incoming_bp["active_offer_mechanics"],
            "raw_comments_count": len(cleaned_comments),
            "meta_ads_visible_count": len(vision.get("meta_ads_visible") or []),
            "cover_hero_message": vision.get("cover_hero_message"),
        },
        "merged_layers_preview": {
            "business_profile": incoming_bp,
            "marketing_engine": incoming_me,
            "audience_proof": incoming_ap,
        },
    }

    if dry_run or not save_db:
        return summary

    existing_brand = find_existing_brand_id(brand_name=brand_name, governorate=governorate)
    resolved_gov = governorate
    if resolved_gov in ("auto", "Egypt", "") and existing_brand and existing_brand.get("governorate"):
        resolved_gov = existing_brand["governorate"]
    elif resolved_gov in ("auto", ""):
        resolved_gov = "Egypt"

    resolved_cat = category
    if resolved_cat in ("auto", "uncategorized", "") and existing_brand and existing_brand.get("category"):
        resolved_cat = existing_brand["category"]
    elif resolved_cat in ("auto", ""):
        resolved_cat = "uncategorized"

    enforced_role = "local_battlefield" if resolved_gov.strip().lower() == "ismailia" else "inspiration_lab"
    prev_notes = (existing_brand.get("field_insights") or "").strip() if existing_brand else ""
    clean_note = (notes or "").strip()
    if clean_note and clean_note not in prev_notes:
        merged_notes = f"{prev_notes}\n{clean_note}".strip() if prev_notes else clean_note
    else:
        merged_notes = prev_notes or None

    brand_payload: dict[str, Any] = {
        "brand_name": existing_brand["brand_name"] if existing_brand else brand_name,
        "category": resolved_cat,
        "governorate": resolved_gov,
        "market_role": enforced_role,
        "human_verified": True,
        "field_insights": merged_notes,
        "whatsapp_number": (vision.get("phones") or [None])[0] or (existing_brand.get("whatsapp_number") if existing_brand else None),
        "last_updated": datetime.now(timezone.utc).isoformat(),
    }

    if existing_brand:
        brand_id = existing_brand["id"]
        _supa_request("PATCH", f"brands?id=eq.{brand_id}", payload=brand_payload)
    else:
        inserted = _supa_request(
            "POST",
            "brands",
            payload=brand_payload,
            extra_headers={"Prefer": "return=representation"},
        )
        brand_id = inserted[0]["id"]

    existing_dna_rows = _supa_request("GET", f"brand_dna?brand_id=eq.{brand_id}&select=*") or []
    existing_dna = existing_dna_rows[0] if existing_dna_rows else {}

    merged_bp = merge_non_destructive(existing_dna.get("business_profile") or {}, incoming_bp)
    merged_me = merge_non_destructive(existing_dna.get("marketing_engine") or {}, incoming_me)
    merged_ap = merge_non_destructive(existing_dna.get("audience_proof") or {}, incoming_ap)
    merged_top_colors = _filter_and_dedupe_hex_colors(
        list(existing_dna.get("primary_colors") or []) + merged_primary_colors,
        limit=4,
    )

    _supa_request(
        "POST",
        "brand_dna?on_conflict=brand_id",
        payload={
            "brand_id": brand_id,
            "primary_colors": merged_top_colors,
            "business_profile": merged_bp,
            "marketing_engine": merged_me,
            "audience_proof": merged_ap,
            "evidence_source": "human_screenshot",
            "synthesized_at": datetime.now(timezone.utc).isoformat(),
        },
        extra_headers={"Prefer": "resolution=merge-duplicates"},
    )

    ads_inserted = 0
    for ad in vision.get("meta_ads_visible") or []:
        if not isinstance(ad, dict) or not (ad.get("headline") or ad.get("ad_text")):
            continue
        _supa_request(
            "POST",
            "meta_ads",
            payload={
                "brand_id": brand_id,
                "headline": str(ad.get("headline") or "")[:140] or None,
                "ad_text": str(ad.get("ad_text") or "")[:500] or None,
                "cta": ad.get("cta"),
                "media_type": ad.get("media_type") or "image",
                "is_active": True,
                "evidence_source": "human_screenshot",
                "captured_at": datetime.now(timezone.utc).isoformat(),
            },
        )
        ads_inserted += 1

    summary["brand_id"] = brand_id
    summary["market_role"] = enforced_role
    summary["ads_inserted"] = ads_inserted
    return summary


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Power of Now OS — ADD SCREENSHOTS Owner Ingestion")
    parser.add_argument("--brand", required=True, type=str, help="Brand name")
    parser.add_argument("--path", required=True, type=str, help="Folder or comma-separated screenshot file paths")
    parser.add_argument("--governorate", type=str, default="auto", help="Governorate (Ismailia -> local_battlefield)")
    parser.add_argument("--category", type=str, default="auto", help="Brand category")
    parser.add_argument("--notes", type=str, default="", help="Optional field insights / owner notes")
    parser.add_argument("--save-db", action="store_true", help="Non-destructively save into Supabase")
    parser.add_argument("--dry-run", action="store_true", help="Preview extraction without writing to Supabase")
    parser.add_argument("--no-vision", action="store_true", help="Skip Gemini Vision call (Pillow + file discovery only)")
    args = parser.parse_args()

    res = ingest_screenshots(
        brand_name=args.brand,
        raw_path=args.path,
        governorate=args.governorate,
        category=args.category,
        notes=args.notes,
        save_db=args.save_db,
        dry_run=args.dry_run,
        skip_vision=args.no_vision,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
