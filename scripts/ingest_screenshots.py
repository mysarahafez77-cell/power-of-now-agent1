"""Owner Screenshot Ingestion Engine (ADD SCREENSHOTS) for Power of Now OS."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from deep_scraper_v5 import (  # noqa: E402
    _filter_and_dedupe_hex_colors,
    _is_valid_comment_line,
    _load_dotenv_if_present,
    _quantize_pil_image,
    _supa_request,
    clean_comment_text,
    find_existing_brand_id,
    merge_non_destructive,
)
from gemini_client import call_gemini_json, compress_image_to_jpeg  # noqa: E402
from offer_tracker import _build_offer_record, merge_offers_log  # noqa: E402

SUPPORTED_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".jfif"}
MAX_IMAGE_BYTES = 15 * 1024 * 1024  # 15 MB per screenshot upload limit


def _has_valid_image_magic(path: Path) -> bool:
    """Verify actual image file signature (magic bytes) to reject spoofed extensions."""
    try:
        with path.open("rb") as fh:
            header = fh.read(16)
    except OSError:
        return False
    if header.startswith(b"\x89PNG\r\n\x1a\n"):
        return True
    if header.startswith(b"\xff\xd8\xff"):
        return True
    if len(header) >= 12 and header[:4] == b"RIFF" and header[8:12] == b"WEBP":
        return True
    return False


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def discover_image_files(raw_path: str, max_images: int = 24) -> list[Path]:
    """Discover supported screenshot files from a folder or comma-separated file paths."""
    found: list[Path] = []
    seen_hashes: set[str] = set()
    seen: set[Path] = set()
    for token in (raw_path or "").split(","):
        cleaned = token.strip().strip('"').strip("'")
        if not cleaned:
            continue
        p = Path(cleaned)
        if not p.exists():
            continue
        candidates = sorted(p.iterdir()) if p.is_dir() else [p]
        for child in candidates:
            if child.is_file() and child.suffix.lower() in SUPPORTED_EXTENSIONS:
                try:
                    if child.stat().st_size > MAX_IMAGE_BYTES:
                        continue
                except OSError:
                    continue
                if not _has_valid_image_magic(child):
                    continue
                resolved = child.resolve()
                if resolved in seen:
                    continue
                seen.add(resolved)
                try:
                    digest = hashlib.sha256(child.read_bytes()).hexdigest()
                except OSError:
                    continue
                if digest in seen_hashes:
                    continue
                seen_hashes.add(digest)
                found.append(child)
                if len(found) >= max_images:
                    break
        if len(found) >= max_images:
            break
    return found[:max_images]


def _image_to_jpeg_bytes(image_path: Path) -> bytes:
    """Normalize PNG/JPG/WEBP/JFIF into high-clarity RGB JPEG bytes (1600px max) for menu/offer OCR."""
    jpg = compress_image_to_jpeg(image_path, max_dim=1600, quality=84)
    if not jpg:
        raise ValueError(f"Unreadable image: {image_path}")
    return jpg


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


def _analyze_screenshot_chunk(
    chunk_paths: list[Path],
    brand_name: str,
    notes: str = "",
) -> dict[str, Any]:
    """Analyze a batch of up to 4 screenshots via shared gemini_client with strict Brand Isolation."""
    parts: list[dict[str, Any]] = [
        {
            "text": (
                f"You are extracting 100% evidence-only intelligence from owner-provided screenshots for Egyptian brand '{brand_name}'.\n"
                f"Owner field notes (if any): {notes or 'None'}\n"
                "CRITICAL 100% EVIDENCE RULE: Extract ONLY what is explicitly legible in the screenshots. NEVER invent or extrapolate missing prices, comments, offers, or ads.\n"
                f"CRITICAL BRAND ISOLATION HARD GATE: Verify the page header, logo, or watermark in EVERY screenshot. If ANY screenshot belongs to a DIFFERENT brand than '{brand_name}', DO NOT extract anything from that screenshot and list its exact filename in 'skipped_wrong_brand_images'.\n"
                "Return ONLY valid JSON with these exact keys:\n"
                "1. skipped_wrong_brand_images: array of filenames that belong to a different brand ([] if all match).\n"
                "2. cover_hero_message: exact verbatim headline/slogan printed in banner/cover screenshots (null if none).\n"
                "3. visual_dna: { logo_colors: [hex], primary_colors: [hex], photography_quality: 'high'|'medium'|'low', style: string }. Exclude white (#FFFFFF), gray UI, and Facebook blue (#1877F2).\n"
                "4. core_products_pricing: array of legible menu items & single product prices [{\"item\": \"...\", \"price\": \"80 EGP\", \"original_price\": null, \"note\": \"optional date/section\"}]. Extract up to 40 clear menu items per batch if a menu table is visible. Return [] if no legible item prices appear.\n"
                "5. offers_visible: array of visible promotional combo/offer cards [{\"title\": \"عرض الباشا\", \"components\": \"2 برجر جامبو + 2 حواوشي + 2 طحينة + 2 مخلل\", \"price_egp\": 220, \"source_image\": \"filename.jpeg\"}]. Return [] if none.\n"
                "6. active_offer_mechanics: array of short Arabic offer headlines/mechanics (e.g. ['عرض كل تلات: 2 بيتزا + نجرسكو وكول سلو مجاناً', 'عرض الباشا 220 جنيه']).\n"
                "7. raw_comments_sample: array of verbatim customer comments/replies visible in comment screenshots [{\"author\": \"Name or null\", \"text\": \"exact comment\", \"is_brand_reply\": false}]. Return [] if none.\n"
                "8. phones: array of visible Egyptian phone/landline numbers belonging ONLY to the target brand.\n"
                "9. meta_ads_visible: array of visible sponsored ad screenshots [{\"headline\": \"...\", \"ad_text\": \"...\", \"cta\": null, \"media_type\": \"image\"}] (ONLY if 'Sponsored'/'مُموَّل' is visible, else []).\n"
                "10. price_transparency: 'public' | 'mixed' | 'hidden_dm' | 'unknown'."
            )
        }
    ]

    loaded = 0
    for idx, img_path in enumerate(chunk_paths, start=1):
        try:
            jpg_bytes = _image_to_jpeg_bytes(img_path)
            parts.append({"text": f"Owner Screenshot {idx} (filename={img_path.name}):"})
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
        return {"ok": False, "error": "no_readable_images", "parsed": {}, "token_usage": {}}

    return call_gemini_json(parts, task_type="vision", timeout=(10, 60))


def analyze_owner_screenshots_with_gemini(
    image_paths: list[Path],
    brand_name: str,
    notes: str = "",
    chunk_size: int = 4,
) -> dict[str, Any]:
    """Run Gemini Vision in chunks across ALL discovered screenshots under 100% Evidence & Brand Isolation."""
    _load_dotenv_if_present()
    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        return {
            "vision_status": "skipped_no_api_key",
            "token_usage": {},
            "skipped_wrong_brand_images": [],
            "cover_hero_message": None,
            "visual_dna": {"logo_colors": [], "primary_colors": []},
            "core_products_pricing": [],
            "offers_visible": [],
            "active_offer_mechanics": [],
            "raw_comments_sample": [],
            "phones": [],
            "meta_ads_visible": [],
            "price_transparency": "unknown",
        }

    agg: dict[str, Any] = {
        "vision_status": "pending",
        "token_usage": {"model": None, "prompt_tokens": 0, "output_tokens": 0, "total_tokens": 0, "chunks": 0},
        "skipped_wrong_brand_images": [],
        "cover_hero_message": None,
        "visual_dna": {"logo_colors": [], "primary_colors": [], "photography_quality": None, "style": None},
        "core_products_pricing": [],
        "offers_visible": [],
        "active_offer_mechanics": [],
        "raw_comments_sample": [],
        "phones": [],
        "meta_ads_visible": [],
        "price_transparency": "unknown",
    }

    errors: list[str] = []
    models_used: list[str] = []
    transparency_rank = {"unknown": 0, "hidden_dm": 1, "mixed": 2, "public": 3}

    for start in range(0, len(image_paths), max(1, chunk_size)):
        chunk = image_paths[start : start + max(1, chunk_size)]
        res = _analyze_screenshot_chunk(chunk, brand_name=brand_name, notes=notes)
        if not res.get("ok") or not isinstance(res.get("parsed"), dict):
            errors.append(str(res.get("error") or "invalid_json"))
            continue

        parsed = res["parsed"]
        usage = res.get("token_usage") or {}
        if res.get("model") and res["model"] not in models_used:
            models_used.append(res["model"])
        agg["token_usage"]["model"] = ",".join(models_used) if models_used else None
        agg["token_usage"]["prompt_tokens"] += int(usage.get("prompt_tokens") or 0)
        agg["token_usage"]["output_tokens"] += int(usage.get("output_tokens") or 0)
        agg["token_usage"]["total_tokens"] += int(usage.get("total_tokens") or 0)
        agg["token_usage"]["chunks"] += 1

        for fn in parsed.get("skipped_wrong_brand_images") or []:
            s_fn = str(fn).strip()
            if s_fn and s_fn not in agg["skipped_wrong_brand_images"]:
                agg["skipped_wrong_brand_images"].append(s_fn)

        if not agg["cover_hero_message"] and parsed.get("cover_hero_message"):
            agg["cover_hero_message"] = str(parsed["cover_hero_message"]).strip()

        vdna = parsed.get("visual_dna") or {}
        if isinstance(vdna, dict):
            agg["visual_dna"]["logo_colors"].extend(vdna.get("logo_colors") or [])
            agg["visual_dna"]["primary_colors"].extend(vdna.get("primary_colors") or [])
            if not agg["visual_dna"].get("photography_quality") and vdna.get("photography_quality"):
                agg["visual_dna"]["photography_quality"] = vdna["photography_quality"]
            if not agg["visual_dna"].get("style") and vdna.get("style"):
                agg["visual_dna"]["style"] = vdna["style"]

        for key in ("core_products_pricing", "offers_visible", "active_offer_mechanics", "raw_comments_sample", "phones", "meta_ads_visible"):
            vals = parsed.get(key) or []
            if isinstance(vals, list):
                agg[key].extend(vals)

        pt = str(parsed.get("price_transparency") or "unknown").strip().lower()
        if transparency_rank.get(pt, 0) > transparency_rank.get(agg["price_transparency"], 0):
            agg["price_transparency"] = pt

    if agg["token_usage"]["chunks"] > 0:
        agg["vision_status"] = f"analyzed ({agg['token_usage']['model']}, {agg['token_usage']['chunks']} chunks)"
    else:
        agg["vision_status"] = f"error: {'; '.join(errors) or 'no_chunks_succeeded'}"

    return agg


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
    images = discover_image_files(raw_path, max_images=24)
    if not images:
        return {
            "status": "no_images_found",
            "brand_name": brand_name,
            "path": raw_path,
            "images": [],
        }

    if skip_vision:
        vision: dict[str, Any] = {
            "vision_status": "skipped_by_flag",
            "token_usage": {},
            "skipped_wrong_brand_images": [],
            "cover_hero_message": None,
            "visual_dna": {"logo_colors": [], "primary_colors": []},
            "core_products_pricing": [],
            "offers_visible": [],
            "active_offer_mechanics": [],
            "raw_comments_sample": [],
            "phones": [],
            "meta_ads_visible": [],
            "price_transparency": "unknown",
        }
    else:
        vision = analyze_owner_screenshots_with_gemini(images, brand_name=brand_name, notes=notes)

    skipped_names = {str(x).strip() for x in (vision.get("skipped_wrong_brand_images") or []) if str(x).strip()}
    valid_color_images = [p for p in images if p.name not in skipped_names] or images
    pillow_colors = extract_colors_from_screenshots(valid_color_images, limit=4)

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

    cleaned_comments: list[dict[str, Any]] = []
    seen_comment_texts: set[str] = set()
    for c in vision.get("raw_comments_sample") or []:
        if isinstance(c, dict):
            raw_txt = clean_comment_text(str(c.get("text") or ""))
            author = str(c.get("author") or "").strip() or None
            is_reply = bool(c.get("is_brand_reply"))
        else:
            raw_txt = clean_comment_text(str(c or ""))
            author = None
            is_reply = False
        if not raw_txt or not _is_valid_comment_line(raw_txt):
            continue
        tk = raw_txt.lower()
        if tk in seen_comment_texts:
            continue
        seen_comment_texts.add(tk)
        cleaned_comments.append({
            "author": author,
            "text": raw_txt[:240],
            "platform": "Screenshot",
            "timestamp": None,
            "is_brand_reply": is_reply,
        })

    deduped_pricing: list[dict[str, Any]] = []
    seen_pricing: set[tuple[str, str]] = set()
    for p_item in vision.get("core_products_pricing") or []:
        if not isinstance(p_item, dict):
            continue
        iname = str(p_item.get("item") or "").strip()
        iprice = str(p_item.get("price") or "").strip()
        if not iname or not iprice:
            continue
        pk = (iname.lower(), iprice.lower())
        if pk in seen_pricing:
            continue
        seen_pricing.add(pk)
        entry: dict[str, Any] = {"item": iname, "price": iprice, "original_price": p_item.get("original_price")}
        if p_item.get("note"):
            entry["note"] = str(p_item["note"]).strip()[:80]
        deduped_pricing.append(entry)

    now_iso = datetime.now(timezone.utc).isoformat()
    screenshot_offers: list[dict[str, Any]] = []
    for idx, off in enumerate(vision.get("offers_visible") or [], start=1):
        if not isinstance(off, dict):
            continue
        otitle = str(off.get("title") or "").strip()
        ocomp = str(off.get("components") or "").strip()
        oprice = off.get("price_egp")
        src_img = str(off.get("source_image") or f"screenshot_{idx}").strip()
        price_str = f"{int(oprice)} جنيه" if isinstance(oprice, (int, float)) and int(oprice) > 0 else ""
        combined_txt = " | ".join(part for part in (otitle, ocomp, price_str) if part)
        norm_title_slug = re.sub(r"[^\w\u0600-\u06FF]+", "_", (otitle or combined_txt[:40]).lower()).strip("_")
        rec = _build_offer_record(
            brand_name=brand_name,
            text=combined_txt,
            source_platform="Owner Screenshot",
            source_url=f"screenshot://owner/{norm_title_slug}/{int(oprice) if isinstance(oprice, (int, float)) else 0}",
            now_iso=now_iso,
        )
        if rec:
            if otitle:
                rec["title"] = otitle[:110]
            screenshot_offers.append(rec)
    screenshot_offers = merge_offers_log([], screenshot_offers)

    deduped_mechanics: list[str] = []
    for m in list(vision.get("active_offer_mechanics") or []) + [o["title"] for o in screenshot_offers]:
        sm = str(m or "").strip()
        if sm and sm not in deduped_mechanics:
            deduped_mechanics.append(sm)

    deduped_phones: list[str] = []
    for ph in vision.get("phones") or []:
        sph = str(ph or "").strip()
        if sph and sph not in deduped_phones:
            deduped_phones.append(sph)

    resolved_pt = vision.get("price_transparency") or "unknown"
    if (deduped_pricing or any(o.get("price_egp") for o in screenshot_offers)) and resolved_pt in ("unknown", "hidden_dm"):
        resolved_pt = "public"

    incoming_bp: dict[str, Any] = {
        "price_transparency": resolved_pt,
        "core_products_pricing": deduped_pricing,
        "active_offer_mechanics": deduped_mechanics[:25],
    }
    if deduped_phones:
        incoming_bp["sales_channels"] = {"phones": deduped_phones}

    incoming_me: dict[str, Any] = {
        "visual_dna": raw_vdna,
    }
    if screenshot_offers:
        incoming_me["offers_log"] = screenshot_offers
    if vision.get("cover_hero_message"):
        incoming_me["cover_hero_message"] = vision["cover_hero_message"]

    incoming_ap: dict[str, Any] = {}
    if cleaned_comments:
        incoming_ap["raw_comments_sample"] = cleaned_comments[:25]

    summary: dict[str, Any] = {
        "status": "dry_run" if (dry_run or not save_db) else "saved",
        "brand_name": brand_name,
        "images_processed": [str(p) for p in images],
        "skipped_wrong_brand_images": sorted(skipped_names),
        "pillow_colors": pillow_colors,
        "vision_status": vision.get("vision_status"),
        "token_usage": vision.get("token_usage") or {},
        "extracted_preview": {
            "primary_colors": merged_primary_colors,
            "core_products_pricing_count": len(deduped_pricing),
            "offers_visible_count": len(screenshot_offers),
            "active_offer_mechanics": incoming_bp["active_offer_mechanics"],
            "raw_comments_count": len(cleaned_comments),
            "phones": deduped_phones,
            "meta_ads_visible_count": len(vision.get("meta_ads_visible") or []),
            "cover_hero_message": vision.get("cover_hero_message"),
            "price_transparency": resolved_pt,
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

    existing_snaps = _supa_request(
        "GET",
        f"brand_snapshots?brand_id=eq.{brand_id}&order=captured_at.desc&select=id,captured_at,followers_count,active_ads_count,price_transparency,payload",
    ) or []
    prev_snap = existing_snaps[0] if existing_snaps else {}
    prev_pl = (prev_snap.get("payload") or {}) if isinstance(prev_snap, dict) else {}
    run_number = len(existing_snaps) + 1
    snap_payload = {
        "run_number": run_number,
        "evidence_mode": "auto_plus_screenshots",
        "fb_followers": prev_pl.get("fb_followers") or prev_snap.get("followers_count"),
        "ig_followers": prev_pl.get("ig_followers"),
        "tt_followers": prev_pl.get("tt_followers"),
        "posts_count": prev_pl.get("posts_count"),
        "reels_count": len(merged_me.get("top_reels") or []),
        "offers_count": len(merged_me.get("offers_log") or []),
        "menu_items_count": len(merged_bp.get("core_products_pricing") or []),
        "comments_count": len(merged_ap.get("raw_comments_sample") or []),
        "active_offer_mechanics": merged_bp.get("active_offer_mechanics") or [],
        "screenshots_ingested": len(images) - len(skipped_names),
        "skipped_wrong_brand_images": sorted(skipped_names),
        "verdict": "PASS",
    }
    snap_hash = hashlib.md5(json.dumps(snap_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()
    _supa_request(
        "POST",
        "brand_snapshots",
        payload={
            "brand_id": brand_id,
            "snapshot_hash": snap_hash,
            "followers_count": prev_snap.get("followers_count"),
            "active_ads_count": (prev_snap.get("active_ads_count") or 0) + ads_inserted,
            "price_transparency": merged_bp.get("price_transparency") or "unknown",
            "payload": snap_payload,
        },
    )
    summary["snapshot_run_number"] = run_number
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
