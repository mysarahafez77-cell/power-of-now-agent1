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


def _transcribe_audio_from_media(media_path: Path, model_size: str = "tiny") -> tuple[str, str | None]:
    """Decode audio stream via PyAV AudioResampler and transcribe locally via faster-whisper."""
    import av
    import numpy as np
    from faster_whisper import WhisperModel

    container = av.open(str(media_path))
    try:
        if not any(s.type == "audio" for s in container.streams):
            return "", None
        resampler = av.audio.resampler.AudioResampler(format="flt", layout="mono", rate=16000)
        chunks: list[np.ndarray] = []
        for frame in container.decode(audio=0):
            for out_frame in resampler.resample(frame):
                chunks.append(out_frame.to_ndarray().reshape(-1))
    finally:
        container.close()

    if not chunks:
        return "", None
    audio_array = np.concatenate(chunks).astype(np.float32)
    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, seg_info = model.transcribe(audio_array, beam_size=3)
    transcript = " ".join(seg.text.strip() for seg in segments if seg.text.strip()).strip()
    return transcript[:2500], getattr(seg_info, "language", None)


def extract_video_evidence(video_url: str, max_frames: int = 3, whisper_model: str = "tiny") -> dict[str, Any]:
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
        meta_opts = {"quiet": True, "no_warnings": True, "skip_download": True, "socket_timeout": 15, "noplaylist": True}
        with yt_dlp.YoutubeDL(meta_opts) as ydl:
            info = ydl.extract_info(video_url, download=False) or {}

        out["title"] = info.get("title")
        out["description"] = (info.get("description") or "")[:800]
        out["duration_seconds"] = info.get("duration")
        out["views"] = info.get("view_count")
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
                "socket_timeout": 15,
                "format": "best[filesize<25M]/best[height<=480]/best",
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
                        tr_text, _ = _transcribe_audio_from_media(media_path, model_size=whisper_model)
                        if tr_text:
                            out["transcript"] = tr_text
                            out["transcript_source"] = f"faster_whisper_{whisper_model}"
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
) -> dict[str, Any] | None:
    """Analyze extracted key frames + transcript/caption via Gemini under the 100% Evidence Rule."""
    _load_dotenv_if_present()
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return None

    frames: list[bytes] = evidence.get("frames_jpeg") or []
    transcript = (evidence.get("transcript") or "").strip()
    caption = (reel.get("caption") or evidence.get("description") or reel.get("label") or "").strip()
    if not frames and not transcript and not caption:
        return None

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
                "4. why_it_worked: 1-2 crisp Arabic sentences explaining why this Reel performed well based strictly on the visual/audio hook and observed engagement/views."
            )
        }
    ]
    for idx, jpg in enumerate(frames[:3], start=1):
        parts.append({"text": f"Key Frame {idx}:"})
        parts.append({
            "inline_data": {
                "mime_type": "image/jpeg",
                "data": base64.b64encode(jpg).decode("ascii"),
            }
        })

    for model_name in ("gemini-2.5-flash-lite", "gemini-flash-latest"):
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
                continue
            resp.raise_for_status()
            data = resp.json()
            parsed = json.loads(data["candidates"][0]["content"]["parts"][0]["text"])
            usage = data.get("usageMetadata") or {}
            parsed["token_usage"] = {
                "model": model_name,
                "prompt_tokens": usage.get("promptTokenCount", 0),
                "output_tokens": usage.get("candidatesTokenCount", 0),
                "total_tokens": usage.get("totalTokenCount", 0),
            }
            return parsed
        except (requests.exceptions.Timeout, requests.exceptions.ConnectionError):
            break
        except Exception:
            continue
    return None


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
    views = enriched.get("views")
    evidence: dict[str, Any] = {"transcript": "", "description": "", "frames_jpeg": [], "views": None}

    if enable_media_fetch and url:
        evidence = extract_video_evidence(url)
        if not views and isinstance(evidence.get("views"), int):
            views = evidence["views"]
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

    gemini_out = (
        _call_gemini_video_analysis(brand_name, enriched, evidence, v_pct)
        if enable_gemini
        else None
    )

    if gemini_out:
        has_frames = bool(evidence.get("frames_jpeg"))
        has_audio = bool(evidence.get("transcript"))
        if has_frames and has_audio:
            mode = "frames+audio+gemini"
        elif has_frames:
            mode = "frames+gemini"
        else:
            mode = "transcript+gemini"
        enriched["visual_hook"] = gemini_out.get("visual_hook")
        enriched["spoken_hook"] = gemini_out.get("spoken_hook") or (evidence.get("transcript") or "")[:140] or None
        enriched["angle_tag"] = gemini_out.get("angle_tag") or classify_angle_from_evidence(combined_text)
        enriched["why_it_worked"] = gemini_out.get("why_it_worked")
        enriched["analysis_mode"] = mode
        if gemini_out.get("token_usage"):
            enriched["token_usage"] = gemini_out["token_usage"]
        return enriched

    # Deterministic 100%-evidence fallback when video media/Gemini is unavailable
    angle = classify_angle_from_evidence(combined_text)
    facts: list[str] = []
    if isinstance(views, (int, float)) and views > 0:
        facts.append(f"حقق {int(views):,} مشاهدة")
    if v_pct is not None:
        facts.append(f"بنسبة وصول {v_pct}% من المتابعين")
    snippet = (evidence.get("transcript") or enriched.get("caption") or "").strip()[:110]
    if snippet:
        facts.append(f"مع نص واضح: «{snippet}»")
    else:
        facts.append("بناءً على بيانات المشاهدات المسحوبة بدون نص متاح")

    enriched["visual_hook"] = None
    enriched["spoken_hook"] = (evidence.get("transcript") or "")[:140] or None
    enriched["angle_tag"] = angle
    enriched["why_it_worked"] = "، ".join(facts) + "."
    enriched["analysis_mode"] = "metadata_fallback"
    return enriched


def analyze_top_reels(
    reels: list[dict[str, Any]],
    brand_name: str,
    followers_count: int | None = None,
    max_analyze: int = 2,
    enable_media_fetch: bool = True,
    enable_gemini: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Analyze top Reels (full media on top max_analyze, lightweight metrics/tags on rest)."""
    enriched_all: list[dict[str, Any]] = []
    token_entries: list[dict[str, Any]] = []
    for idx, reel in enumerate(reels or []):
        if idx < max_analyze:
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
