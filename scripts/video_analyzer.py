"""Deep Reel/Video Content Analyzer for Power of Now OS (100% Evidence-Based)."""

from __future__ import annotations

import base64
import json
import os
import re
import tempfile
from io import BytesIO
from pathlib import Path
from typing import Any

import requests

_ROOT_DIR = Path(__file__).resolve().parent.parent


def _load_dotenv_if_present() -> None:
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


def compute_view_to_follower_pct(views: int | None, followers: int | None) -> float | None:
    """Compute views-to-followers percentage when both metrics are positive."""
    if not isinstance(views, (int, float)) or not isinstance(followers, (int, float)):
        return None
    if views <= 0 or followers <= 0:
        return None
    return round((float(views) / float(followers)) * 100.0, 1)


def classify_angle_from_evidence(text: str | None) -> str:
    """Deterministically classify marketing angle in Arabic from caption/transcript evidence."""
    blob = (text or "").lower()
    if any(k in blob for k in ("خصم", "عرض", "سعر", "جنيه", "egp", "باقة", "بوكس", "توصيل", "sale", "offer", "discount")):
        return "عرض وسعر"
    if any(k in blob for k in ("رأي", "تجربة عميل", "مراجعة", "ريفيو", "تقييم", "review", "feedback", "testimonial")):
        return "مراجعة عملاء"
    if any(k in blob for k in ("كواليس", "تحضير", "تصنيع", "مصنع", "مطبخ", "فرن", "تجهيز", "behind")):
        return "كواليس وتصنيع"
    if any(k in blob for k in ("إزاي", "ازاي", "فرق", "مقارنة", "نصيحة", "خطوات", "how to", "tips", "vs")):
        return "مقارنة وتعليمي"
    if any(k in blob for k in ("جرب", "شوف", "تفاصيل", "خامة", "طعم", "مقاس", "كولكشن", "جديد", "new")):
        return "تجربة منتج"
    if any(k in blob for k in ("تحدي", "ترند", "ضحك", "مقلب", "pov", "trend")):
        return "ترفيه وترند"
    return "محتوى عضوي"


def _parse_subtitle_text(raw_text: str) -> str:
    lines: list[str] = []
    seen: set[str] = set()
    for line in (raw_text or "").splitlines():
        s = re.sub(r"<[^>]+>", "", line).strip()
        if (
            not s
            or s.startswith(("WEBVTT", "Kind:", "Language:"))
            or "-->" in s
            or s.isdigit()
        ):
            continue
        if s not in seen:
            seen.add(s)
            lines.append(s)
    return " ".join(lines).strip()


def _extract_frames_from_video_file(video_path: Path, max_frames: int = 3) -> list[bytes]:
    """Extract up to 3 representative key frames (opening, midpoint, late CTA) as compact JPEG bytes."""
    import av
    from PIL import Image

    frames_out: list[bytes] = []
    container = av.open(str(video_path))
    try:
        video_stream = next((s for s in container.streams if s.type == "video"), None)
        if video_stream is None:
            return []
        total_frames = video_stream.frames or 0
        decoded_pil: list[Image.Image] = []
        step = max(1, total_frames // 18) if total_frames > 24 else 12
        for idx, frame in enumerate(container.decode(video_stream)):
            if idx == 0 or idx % step == 0:
                decoded_pil.append(frame.to_image())
            if len(decoded_pil) >= 24:
                break
        if not decoded_pil:
            return []
        if len(decoded_pil) <= max_frames:
            chosen = decoded_pil
        else:
            indices = [0, len(decoded_pil) // 2, int(len(decoded_pil) * 0.82)]
            chosen = [decoded_pil[min(i, len(decoded_pil) - 1)] for i in indices[:max_frames]]
        for img in chosen:
            work = img.convert("RGB")
            work.thumbnail((640, 640))
            buf = BytesIO()
            work.save(buf, format="JPEG", quality=76)
            frames_out.append(buf.getvalue())
    finally:
        container.close()
    return frames_out


_FOREIGN_SCRIPT_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uac00-\ud7af\u0400-\u04ff\u0900-\u097f\u0e00-\u0e7f]")
_AR_LATIN_LETTER_RE = re.compile(r"[A-Za-z\u0600-\u06FF]")
_EGYPTIAN_ARABIC_WHISPER_PROMPT = "عرض خصم سعر جنيه ساندوتش برجر فرايد تشيكن ملابس كاجوال الإسماعيلية"
_WHISPER_HALLUCINATION_PHRASES = (
    "شكراً للمشاهدة",
    "شكرا للمشاهدة",
    "اشتركوا في القناة",
    "اشترك في القناة",
    "ترجمة نانسي",
    "لا تنسوا الاشتراك",
    "لا تنس الاشتراك",
    "thanks for watching",
    "thank you for watching",
    "subscribe to my channel",
    "please subscribe",
    "amara.org",
    "subtitles by",
)


def _collapse_repeated_phrases(text: str) -> str:
    """Drop obvious Whisper hallucination loops where a short phrase repeats 3+ times."""
    tokens = (text or "").split()
    if len(tokens) < 6:
        return (text or "").strip()
    for n in range(1, 5):
        out: list[str] = []
        i = 0
        while i < len(tokens):
            gram = tokens[i:i + n]
            reps = 1
            while i + reps * n <= len(tokens) and tokens[i + reps * n:i + (reps + 1) * n] == gram:
                reps += 1
            if reps >= 3:
                # Drop repeated hallucination loop completely
                i += reps * n
                continue
            out.append(tokens[i])
            i += 1
        tokens = out
    return " ".join(tokens).strip()


def sanitize_transcript(
    text: str,
    detected_language: str | None = None,
    segments_meta: list[dict[str, Any]] | None = None,
) -> tuple[str, str]:
    """Filter Whisper foreign-script hallucinations, music-only noise, and repetition loops."""
    lang = (detected_language or "").strip().lower()
    if lang and lang not in ("ar", "en", "ar-eg", "en-us", "en-gb"):
        return "", "filtered_foreign_hallucination"

    if segments_meta:
        kept_parts: list[str] = []
        for seg in segments_meta:
            seg_txt = str(seg.get("text") or "").strip()
            if not seg_txt:
                continue
            no_speech = float(seg.get("no_speech_prob") or 0.0)
            avg_logprob = float(seg.get("avg_logprob") or 0.0)
            comp_ratio = float(seg.get("compression_ratio") or 1.0)
            if no_speech >= 0.65 or avg_logprob < -1.05 or comp_ratio > 2.4:
                continue
            kept_parts.append(seg_txt)
        working = " ".join(kept_parts).strip()
        if not working:
            return "", "music_or_non_speech"
    else:
        working = (text or "").strip()

    if not working:
        return "", "music_or_non_speech"

    foreign_hits = len(_FOREIGN_SCRIPT_RE.findall(working))
    non_space_len = max(1, len(re.sub(r"\s+", "", working)))
    if (foreign_hits / non_space_len) > 0.15:
        return "", "filtered_foreign_hallucination"

    working = _FOREIGN_SCRIPT_RE.sub("", working)
    working = _collapse_repeated_phrases(working)
    low = working.lower().strip(" .،!؟:-")
    for phrase in _WHISPER_HALLUCINATION_PHRASES:
        if low == phrase.lower():
            return "", "music_or_non_speech"
        if len(low) <= len(phrase) + 18 and phrase.lower() in low:
            return "", "music_or_non_speech"

    if len(_AR_LATIN_LETTER_RE.findall(working)) < 6:
        return "", "music_or_non_speech"

    return working[:2500], "ok"


def _transcribe_audio_from_media(media_path: Path, model_size: str | None = None) -> tuple[str, str | None]:
    """Decode audio via PyAV and transcribe via faster-whisper with VAD and anti-hallucination filtering."""
    import av
    import numpy as np
    from faster_whisper import WhisperModel

    container = av.open(str(media_path))
    try:
        if not any(s.type == "audio" for s in container.streams):
            return "", "music_only"
        resampler = av.audio.resampler.AudioResampler(format="flt", layout="mono", rate=16000)
        chunks: list[np.ndarray] = []
        for frame in container.decode(audio=0):
            for out_frame in resampler.resample(frame):
                chunks.append(out_frame.to_ndarray().reshape(-1))
    finally:
        container.close()

    if not chunks:
        return "", "music_only"
    audio_array = np.concatenate(chunks).astype(np.float32)

    preferred_size = (model_size or os.environ.get("WHISPER_MODEL_SIZE") or "small").strip()
    model = None
    for candidate_size in dict.fromkeys((preferred_size, "base", "tiny")):
        try:
            model = WhisperModel(candidate_size, device="cpu", compute_type="int8")
            break
        except Exception:
            continue
    if model is None:
        return "", "music_only"

    def _run_once(lang_hint: str | None = None) -> tuple[list[dict[str, Any]], str | None]:
        segs, seg_info = model.transcribe(
            audio_array,
            language=lang_hint,
            beam_size=5,
            vad_filter=True,
            vad_parameters={"min_silence_duration_ms": 500, "speech_pad_ms": 200},
            condition_on_previous_text=False,
            no_speech_threshold=0.6,
            initial_prompt=_EGYPTIAN_ARABIC_WHISPER_PROMPT,
        )
        meta: list[dict[str, Any]] = []
        for seg in segs:
            t = (seg.text or "").strip()
            if not t:
                continue
            meta.append({
                "text": t,
                "no_speech_prob": getattr(seg, "no_speech_prob", 0.0),
                "avg_logprob": getattr(seg, "avg_logprob", 0.0),
                "compression_ratio": getattr(seg, "compression_ratio", 1.0),
            })
        return meta, getattr(seg_info, "language", None)

    meta, detected_lang = _run_once(lang_hint=None)
    if (detected_lang or "").lower() not in ("ar", "en", "ar-eg", "en-us", "en-gb"):
        meta, detected_lang = _run_once(lang_hint="ar")

    raw_text = " ".join(m["text"] for m in meta).strip()
    cleaned, reason = sanitize_transcript(raw_text, detected_language=detected_lang, segments_meta=meta)
    if not cleaned:
        return "", "music_only" if reason in ("music_or_non_speech", "filtered_foreign_hallucination") else reason
    return cleaned, detected_lang


def extract_video_evidence(video_url: str, max_frames: int = 3, whisper_model: str | None = None) -> dict[str, Any]:
    """Fetch video metadata, subtitles/transcript, and up to 3 visual key frames using yt-dlp + PyAV."""
    out: dict[str, Any] = {
        "url": video_url,
        "title": None,
        "description": "",
        "duration_seconds": None,
        "views": None,
        "likes": None,
        "transcript": "",
        "transcript_source": "none",
        "frames_jpeg": [],
        "error": None,
    }
    try:
        import yt_dlp
    except ImportError as exc:
        out["error"] = f"yt-dlp unavailable: {exc}"
        return out

    try:
        meta_opts = {
            "quiet": True,
            "no_warnings": True,
            "skip_download": True,
            "socket_timeout": 30,
            "retries": 2,
            "fragment_retries": 2,
            "noplaylist": True,
        }
        with yt_dlp.YoutubeDL(meta_opts) as ydl:
            info = ydl.extract_info(video_url, download=False) or {}

        out["title"] = info.get("title")
        out["description"] = (info.get("description") or "")[:800]
        out["duration_seconds"] = info.get("duration")
        raw_v = info.get("view_count") or info.get("play_count")
        out["views"] = int(raw_v) if isinstance(raw_v, (int, float)) and int(raw_v) > 0 else None
        out["likes"] = info.get("like_count")

        # 1. Check subtitles / auto-captions first
        for src_name, pool in (("subtitles", info.get("subtitles") or {}), ("auto_captions", info.get("automatic_captions") or {})):
            for lang in ("ar", "ar-EG", "en", "en-US"):
                tracks = pool.get(lang) or []
                vtt_track = next((t for t in tracks if t.get("ext") in ("vtt", "srt") and t.get("url")), None)
                if vtt_track:
                    resp = requests.get(vtt_track["url"], timeout=12)
                    if resp.ok:
                        cleaned = _parse_subtitle_text(resp.text)
                        if cleaned:
                            out["transcript"] = cleaned[:2500]
                            out["transcript_source"] = src_name
                            break
            if out["transcript"]:
                break

        # 2. Download compact video to extract key frames (and audio fallback if no subtitles)
        with tempfile.TemporaryDirectory() as tmpdir:
            dl_opts = {
                "quiet": True,
                "no_warnings": True,
                "noplaylist": True,
                "socket_timeout": 30,
                "retries": 2,
                "fragment_retries": 2,
                "format": "best[filesize<35M]/best[height<=480]/best",
                "outtmpl": os.path.join(tmpdir, "reel.%(ext)s"),
            }
            try:
                with yt_dlp.YoutubeDL(dl_opts) as ydl:
                    ydl.download([video_url])
            except Exception:
                pass

            media_files = [Path(tmpdir) / f for f in os.listdir(tmpdir) if (Path(tmpdir) / f).is_file()]
            if media_files:
                media_path = media_files[0]
                try:
                    out["frames_jpeg"] = _extract_frames_from_video_file(media_path, max_frames=max_frames)
                except Exception:
                    out["frames_jpeg"] = []
                if not out["transcript"]:
                    try:
                        tr_text, tr_lang = _transcribe_audio_from_media(media_path, model_size=whisper_model)
                        if tr_text:
                            out["transcript"] = tr_text
                            used_sz = whisper_model or os.environ.get("WHISPER_MODEL_SIZE") or "small"
                            out["transcript_source"] = f"faster_whisper_{used_sz}"
                        elif tr_lang == "music_only":
                            out["transcript"] = ""
                            out["transcript_source"] = "music_only_filtered"
                    except Exception:
                        pass

        # 3. Thumbnail fallback if no video frames were decoded
        if not out["frames_jpeg"] and info.get("thumbnail"):
            try:
                t_resp = requests.get(info["thumbnail"], timeout=10)
                if t_resp.ok and t_resp.content:
                    out["frames_jpeg"] = [t_resp.content]
            except Exception:
                pass
    except Exception as exc:
        out["error"] = str(exc)
    return out


def _call_gemini_video_analysis(
    brand_name: str,
    reel: dict[str, Any],
    evidence: dict[str, Any],
    view_to_follower_pct: float | None,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """Analyze extracted key frames + transcript/caption via shared resilient Gemini client."""
    from gemini_client import call_gemini_json, compress_image_to_jpeg, load_gemini_api_key

    if not load_gemini_api_key():
        return None, {"stage": "video_analyzer", "url": reel.get("url"), "http_status": None, "error": "missing_api_key", "attempts": []}

    frames: list[bytes] = evidence.get("frames_jpeg") or []
    transcript = (evidence.get("transcript") or "").strip()
    caption = (reel.get("caption") or evidence.get("description") or reel.get("label") or "").strip()
    if not frames and not transcript and not caption:
        return None, None

    views = reel.get("views") or evidence.get("views")
    parts: list[dict[str, Any]] = [
        {
            "text": (
                f"You are analyzing a real marketing Reel/Video for Egyptian brand '{brand_name}'.\n"
                "STRICT 100% EVIDENCE RULE: Base every field ONLY on the attached frames, transcript, caption, and real numbers below. NEVER invent prices, offers, or details not visible/spoken.\n"
                f"Metrics: views={views}, view_to_follower_pct={view_to_follower_pct}\n"
                f"Caption: {caption[:400] or 'None'}\n"
                f"Spoken transcript: {transcript[:1200] or 'None'}\n"
                "Return ONLY valid JSON with these exact Arabic keys/values:\n"
                "1. visual_hook: short Arabic description of what visually happens in the opening frame(s) (null if no frames).\n"
                "2. spoken_hook: exact opening hook spoken or printed in transcript/caption (null if none).\n"
                "3. angle_tag: short Arabic marketing angle tag (e.g. 'عرض وسعر', 'تجربة منتج', 'مراجعة عملاء', 'كواليس وتصنيع', 'مقارنة وتعليمي', 'محتوى عضوي').\n"
                "4. why_it_worked: 1-2 crisp Arabic sentences explaining specifically why this Reel works based ONLY on the actual product, offer/price, storytelling, or visual/audio hook visible in the frames/transcript/caption (use the corrected Egyptian Arabic meaning if the raw transcript has speech-to-text typos). NEVER use generic boilerplate like 'حقق X مشاهدة بناءً على بيانات المشاهدات بدون نص متاح'. If there is truly no content evidence at all, return null.\n"
                "5. cleaned_transcript: if Spoken transcript is provided and has Egyptian Arabic speech-to-text phonetic typos (e.g. 'تلك كتاب في المحالة' -> 'تلات قطع في المحل', 'منطون' -> 'بنطلون', 'أفراد' -> 'أوفر', 'تفل' -> 'طفل'), return the corrected natural Egyptian Arabic transcript strictly faithful to what was spoken (never invent new claims); return null if Spoken transcript is 'None'."
            )
        }
    ]
    for idx, jpg in enumerate(frames[:3], start=1):
        compact_jpg = compress_image_to_jpeg(jpg, max_dim=768, quality=78) or jpg
        parts.append({"text": f"Key Frame {idx}:"})
        parts.append({
            "inline_data": {
                "mime_type": "image/jpeg",
                "data": base64.b64encode(compact_jpg).decode("ascii"),
            }
        })

    res = call_gemini_json(parts, timeout=(10, 45), max_retries_per_model=2, min_interval_s=1.5, task_type="vision")
    diag = {
        "stage": "video_analyzer",
        "url": reel.get("url"),
        "ok": bool(res.get("ok")),
        "model": res.get("model"),
        "http_status": res.get("http_status"),
        "error": res.get("error"),
        "attempts": res.get("attempts") or [],
    }
    if res.get("ok") and isinstance(res.get("parsed"), dict):
        parsed = dict(res["parsed"])
        if res.get("token_usage"):
            parsed["token_usage"] = res["token_usage"]
        return parsed, diag
    return None, diag


def build_evidence_based_why_it_worked(
    reel: dict[str, Any],
    evidence: dict[str, Any],
    v_pct: float | None,
    angle: str,
) -> str | None:
    """Build a content-grounded Arabic explanation from real offer/hook/metric evidence (None if no content)."""
    transcript = (evidence.get("transcript") or reel.get("transcript") or "").strip()
    caption = (reel.get("caption") or evidence.get("description") or reel.get("label") or "").strip()
    content_text = (transcript or caption).strip()
    if len(content_text) < 12:
        return None

    # Normalize Arabic-Indic digits for price/discount detection
    norm_txt = content_text.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789"))
    views = reel.get("views") or evidence.get("views")
    likes = reel.get("likes") or evidence.get("likes")
    comments = reel.get("comments_count")

    reasons: list[str] = []
    price_m = re.search(r"(\d{2,5})\s*(?:جنيه|جنية|ج\b|egp|le\b)", norm_txt, re.IGNORECASE)
    disc_m = re.search(r"(?:خصم|تخفيض|off|sale)\s*(\d{1,2})\s*%|(\d{1,2})\s*%\s*(?:خصم|تخفيض|off)", norm_txt, re.IGNORECASE)
    if disc_m:
        pct = disc_m.group(1) or disc_m.group(2)
        reasons.append(f"يركز على عرض خصم مباشر ({pct}%) يحفز الشراء السريع")
    elif price_m:
        reasons.append(f"يوضح السعر مباشرة ({price_m.group(1)} جنيه) مما يقلل تردد العميل")
    elif angle and angle != "محتوى عضوي":
        reasons.append(f"يعرض المحتوى بزاوية «{angle}»")

    first_line = next((ln.strip() for ln in content_text.splitlines() if len(ln.strip()) >= 8), content_text)
    hook_snippet = first_line[:90].rstrip(" .،")
    reasons.append(f"وبدأ برسالة: «{hook_snippet}»")

    perf_bits: list[str] = []
    if isinstance(views, (int, float)) and views > 0:
        perf_bits.append(f"{int(views):,} مشاهدة")
    if v_pct is not None and v_pct > 0:
        perf_bits.append(f"وصول {v_pct}% من المتابعين")
    if isinstance(likes, (int, float)) and likes > 0:
        perf_bits.append(f"{int(likes):,} إعجاب")
    if isinstance(comments, (int, float)) and comments > 0:
        perf_bits.append(f"{int(comments):,} تعليق")
    if perf_bits:
        reasons.append(f"وحقق تفاعلاً مرصوداً ({'، '.join(perf_bits)})")

    return "، ".join(reasons) + "."


def analyze_reel_content(
    reel: dict[str, Any],
    brand_name: str,
    followers_count: int | None = None,
    enable_media_fetch: bool = True,
    enable_gemini: bool = True,
) -> dict[str, Any]:
    """Enrich a Reel dict with key-frame/audio context, view_to_follower_pct, angle_tag, and evidence-based why_it_worked."""
    enriched = dict(reel)
    url = str(enriched.get("url") or "").strip()
    raw_views = enriched.get("views")
    views = int(raw_views) if isinstance(raw_views, (int, float)) and int(raw_views) > 0 else None
    enriched["views"] = views
    evidence: dict[str, Any] = {"transcript": "", "description": "", "frames_jpeg": [], "views": None}

    if enable_media_fetch and url:
        evidence = extract_video_evidence(url)
        ev_views = evidence.get("views")
        if not views and isinstance(ev_views, (int, float)) and int(ev_views) > 0:
            views = int(ev_views)
            enriched["views"] = views

    v_pct = compute_view_to_follower_pct(views, followers_count)
    enriched["view_to_follower_pct"] = v_pct

    combined_text = " ".join(
        p for p in (
            enriched.get("caption") or "",
            enriched.get("label") or "",
            evidence.get("description") or "",
            evidence.get("transcript") or "",
        ) if p
    ).strip()

    gemini_out = None
    gemini_diag = None
    if enable_gemini:
        gemini_out, gemini_diag = _call_gemini_video_analysis(brand_name, enriched, evidence, v_pct)
    if gemini_diag:
        enriched["gemini_diagnostic"] = gemini_diag
        if not gemini_diag.get("ok"):
            enriched["gemini_error"] = gemini_diag.get("error")

    if gemini_out:
        has_frames = bool(evidence.get("frames_jpeg"))
        has_audio = bool(evidence.get("transcript"))
        if has_frames and has_audio:
            mode = "frames+audio+gemini"
        elif has_frames:
            mode = "frames+gemini"
        else:
            mode = "transcript+gemini"
        cleaned_tr = (gemini_out.get("cleaned_transcript") or "").strip()
        if cleaned_tr and cleaned_tr.lower() != "null":
            evidence["transcript"] = cleaned_tr
            enriched["transcript"] = cleaned_tr
        enriched["visual_hook"] = gemini_out.get("visual_hook")
        enriched["spoken_hook"] = gemini_out.get("spoken_hook") or (evidence.get("transcript") or "")[:140] or None
        enriched["angle_tag"] = gemini_out.get("angle_tag") or classify_angle_from_evidence(combined_text)
        why_txt = (gemini_out.get("why_it_worked") or "").strip()
        if "بدون نص متاح" in why_txt:
            why_txt = ""
        enriched["why_it_worked"] = why_txt or build_evidence_based_why_it_worked(enriched, evidence, v_pct, enriched["angle_tag"])
        enriched["analysis_mode"] = mode
        if gemini_out.get("token_usage"):
            enriched["token_usage"] = gemini_out["token_usage"]
        return enriched

    # Deterministic 100%-evidence analysis when Gemini is unavailable (NO boilerplate!)
    angle = classify_angle_from_evidence(combined_text)
    enriched["visual_hook"] = None
    enriched["spoken_hook"] = (evidence.get("transcript") or "")[:140] or None
    enriched["angle_tag"] = angle
    enriched["why_it_worked"] = build_evidence_based_why_it_worked(enriched, evidence, v_pct, angle)
    enriched["analysis_mode"] = "content_evidence" if enriched["why_it_worked"] else "no_content_evidence"
    return enriched


def analyze_top_reels(
    reels: list[dict[str, Any]],
    brand_name: str,
    followers_count: int | None = None,
    max_analyze: int = 3,
    enable_media_fetch: bool = True,
    enable_gemini: bool = True,
    per_reel_timeout_s: int = 300,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Analyze top Reels (full media on top max_analyze with Windows-safe anti-freeze timeout, lightweight tags on rest)."""
    enriched_all: list[dict[str, Any]] = []
    token_entries: list[dict[str, Any]] = []
    for idx, reel in enumerate(reels or []):
        if idx < max_analyze:
            if enable_media_fetch and per_reel_timeout_s > 0:
                from process_watchdog import run_callable_with_watchdog

                ok, item_res, err = run_callable_with_watchdog(
                    "video_analyzer",
                    "analyze_reel_content",
                    {
                        "reel": reel,
                        "brand_name": brand_name,
                        "followers_count": followers_count,
                        "enable_media_fetch": enable_media_fetch,
                        "enable_gemini": enable_gemini,
                    },
                    timeout_s=float(per_reel_timeout_s),
                )
                if ok and isinstance(item_res, dict):
                    item = item_res
                else:
                    raw_views = reel.get("views")
                    views = int(raw_views) if isinstance(raw_views, (int, float)) and int(raw_views) > 0 else None
                    item = dict(reel)
                    item["views"] = views
                    item["view_to_follower_pct"] = compute_view_to_follower_pct(views, followers_count)
                    item["analysis_mode"] = "timeout_skipped" if (err and err.startswith("timeout_after_")) else "watchdog_error"
                    item["timeout_error"] = err
            else:
                item = analyze_reel_content(
                    reel,
                    brand_name=brand_name,
                    followers_count=followers_count,
                    enable_media_fetch=enable_media_fetch,
                    enable_gemini=enable_gemini,
                )
            if isinstance(item.get("token_usage"), dict) and item["token_usage"]:
                token_entries.append(item["token_usage"])
        else:
            item = analyze_reel_content(
                reel,
                brand_name=brand_name,
                followers_count=followers_count,
                enable_media_fetch=False,
                enable_gemini=False,
            )
        enriched_all.append(item)
    return enriched_all, token_entries
