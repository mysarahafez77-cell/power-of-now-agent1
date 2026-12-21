"""Shared resilient Gemini REST client with JPEG compression, pacing, backoff & diagnostics."""

from __future__ import annotations

import io
import json
import os
import re
import time
from pathlib import Path
from typing import Any

import requests

# Verified live HTTP 200 models (2026-12-20) — replaced deprecated 2.5-flash* / 429 flash-latest
DEFAULT_GEMINI_MODELS: tuple[str, ...] = (
    "gemini-flash-lite-latest",
    "gemini-3.1-flash-lite-preview",
    "gemini-3-flash-preview",
)

# Smart Model Routing profiles by task type (T31 — cheapest reliable tier first)
TASK_MODEL_PROFILES: dict[str, tuple[str, ...]] = {
    "light": ("gemini-flash-lite-latest", "gemini-3.1-flash-lite-preview", "gemini-3-flash-preview"),
    "vision": ("gemini-flash-lite-latest", "gemini-3.1-flash-lite-preview", "gemini-3-flash-preview"),
    "synthesis": ("gemini-flash-lite-latest", "gemini-3.1-flash-lite-preview", "gemini-3-flash-preview"),
}

_RETRYABLE_STATUS = {429, 500, 502, 503, 504}
_BACKOFF_SECONDS: tuple[float, ...] = (2.0, 6.0, 15.0)
_COOLDOWN_SECONDS: float = 120.0
_LAST_CALL_TS: float = 0.0
_MODEL_COOLDOWN_UNTIL: dict[str, float] = {}
_SESSION_USAGE: dict[str, Any] = {
    "calls": 0,
    "prompt_tokens": 0,
    "output_tokens": 0,
    "fallbacks": 0,
    "by_model": {},
}
_ROOT_DIR = Path(__file__).resolve().parent.parent


def resolve_models_for_task(task_type: str = "light", explicit_models: tuple[str, ...] | None = None) -> tuple[str, ...]:
    """Return ordered models for task_type, deprioritizing models currently in quota/overload cooldown."""
    base = explicit_models or TASK_MODEL_PROFILES.get((task_type or "light").lower(), DEFAULT_GEMINI_MODELS)
    now = time.monotonic()
    healthy = [m for m in base if _MODEL_COOLDOWN_UNTIL.get(m, 0.0) <= now]
    cooling = sorted([m for m in base if m not in healthy], key=lambda m: _MODEL_COOLDOWN_UNTIL.get(m, 0.0))
    return tuple(healthy + cooling)


def mark_model_cooldown(model_name: str, seconds: float = _COOLDOWN_SECONDS) -> None:
    """Temporarily cool down a model after 429/503 quota pressure so subsequent calls jump to a healthy backup."""
    _MODEL_COOLDOWN_UNTIL[model_name] = time.monotonic() + max(1.0, float(seconds))


def get_session_usage_summary() -> dict[str, Any]:
    """Return session token usage, fallback count, and active model cooldown state."""
    now = time.monotonic()
    active_cooldowns = {m: round(ts - now, 1) for m, ts in _MODEL_COOLDOWN_UNTIL.items() if ts > now}
    return {
        "calls": int(_SESSION_USAGE["calls"]),
        "prompt_tokens": int(_SESSION_USAGE["prompt_tokens"]),
        "output_tokens": int(_SESSION_USAGE["output_tokens"]),
        "total_tokens": int(_SESSION_USAGE["prompt_tokens"]) + int(_SESSION_USAGE["output_tokens"]),
        "fallbacks": int(_SESSION_USAGE["fallbacks"]),
        "by_model": dict(_SESSION_USAGE["by_model"]),
        "active_cooldowns_s": active_cooldowns,
    }


def load_gemini_api_key() -> str:
    """Load GEMINI_API_KEY / GOOGLE_API_KEY from env or repo .env without ever logging it."""
    key = (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY") or "").strip()
    if key:
        return key
    env_path = _ROOT_DIR / ".env"
    if env_path.exists():
        try:
            for line in env_path.read_text(encoding="utf-8").splitlines():
                s = line.strip()
                if not s or s.startswith("#") or "=" not in s:
                    continue
                k, v = s.split("=", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if k in ("GEMINI_API_KEY", "GOOGLE_API_KEY") and v:
                    os.environ.setdefault(k, v)
                    return v
        except OSError:
            pass
    return ""


def compress_image_to_jpeg(
    src: str | Path | bytes,
    max_dim: int = 1024,
    quality: int = 82,
) -> bytes | None:
    """Compress a file path or raw image bytes into a compact RGB JPEG buffer."""
    try:
        from PIL import Image

        if isinstance(src, (bytes, bytearray)):
            img = Image.open(io.BytesIO(bytes(src)))
        else:
            img = Image.open(Path(src))
        with img:
            if img.mode not in ("RGB", "L"):
                if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
                    bg = Image.new("RGB", img.size, (255, 255, 255))
                    rgba = img.convert("RGBA")
                    bg.paste(rgba, mask=rgba.split()[3])
                    img = bg
                else:
                    img = img.convert("RGB")
            elif img.mode == "L":
                img = img.convert("RGB")

            w, h = img.size
            if max(w, h) > max_dim:
                scale = max_dim / float(max(w, h))
                new_size = (max(1, int(round(w * scale))), max(1, int(round(h * scale))))
                resampler = getattr(Image, "Resampling", Image).LANCZOS
                img = img.resize(new_size, resampler)

            buf = io.BytesIO()
            img.save(buf, format="JPEG", quality=quality, optimize=True)
            return buf.getvalue()
    except Exception:
        return None


def _strip_json_fences(raw_text: str) -> str:
    txt = (raw_text or "").strip()
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*", "", txt, flags=re.IGNORECASE)
        txt = re.sub(r"\s*```\s*$", "", txt)
    return txt.strip()


def _extract_error_message(resp: requests.Response) -> str:
    try:
        err = (resp.json() or {}).get("error") or {}
        if isinstance(err, dict):
            msg = str(err.get("message") or "").strip()
            if msg:
                return msg[:180]
    except Exception:
        pass
    return (resp.text or "").replace("\n", " ").strip()[:180]


def call_gemini_json(
    parts: list[dict[str, Any]],
    models: tuple[str, ...] | None = None,
    timeout: tuple[int, int] = (10, 45),
    max_retries_per_model: int = 2,
    min_interval_s: float = 1.5,
    temperature: float = 0.1,
    task_type: str = "light",
) -> dict[str, Any]:
    """Call Gemini REST generateContent expecting JSON, with task routing, cooldown circuit breaker, pacing, and diagnostics."""
    global _LAST_CALL_TS

    api_key = load_gemini_api_key()
    if not api_key:
        return {
            "ok": False,
            "parsed": None,
            "model": None,
            "token_usage": None,
            "http_status": None,
            "error": "missing_api_key",
            "task_type": task_type,
            "attempts": [{"model": None, "http_status": None, "error": "missing_api_key"}],
        }

    ordered_models = resolve_models_for_task(task_type=task_type, explicit_models=models)
    attempts: list[dict[str, Any]] = []
    last_status: int | None = None
    last_error: str | None = None

    for model_idx, model_name in enumerate(ordered_models):
        endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent"
        for attempt_idx in range(max_retries_per_model + 1):
            now = time.monotonic()
            wait_s = min_interval_s - (now - _LAST_CALL_TS)
            if _LAST_CALL_TS > 0 and wait_s > 0:
                time.sleep(wait_s)
            _LAST_CALL_TS = time.monotonic()

            try:
                resp = requests.post(
                    endpoint,
                    headers={"x-goog-api-key": api_key},
                    json={
                        "contents": [{"parts": parts}],
                        "generationConfig": {
                            "responseMimeType": "application/json",
                            "temperature": temperature,
                        },
                    },
                    timeout=timeout,
                )
                last_status = resp.status_code
                if resp.status_code in _RETRYABLE_STATUS:
                    err_msg = _extract_error_message(resp)
                    last_error = f"HTTP {resp.status_code}: {err_msg}"
                    attempts.append({"model": model_name, "http_status": resp.status_code, "error": err_msg})
                    if resp.status_code == 429:
                        mark_model_cooldown(model_name, _COOLDOWN_SECONDS)
                        _SESSION_USAGE["fallbacks"] += 1
                        break
                    if attempt_idx < max_retries_per_model:
                        backoff = _BACKOFF_SECONDS[min(attempt_idx, len(_BACKOFF_SECONDS) - 1)]
                        time.sleep(backoff)
                        continue
                    mark_model_cooldown(model_name, _COOLDOWN_SECONDS / 2.0)
                    _SESSION_USAGE["fallbacks"] += 1
                    break

                if not resp.ok:
                    err_msg = _extract_error_message(resp)
                    last_error = f"HTTP {resp.status_code}: {err_msg}"
                    attempts.append({"model": model_name, "http_status": resp.status_code, "error": err_msg})
                    break

                data = resp.json()
                candidates = data.get("candidates") or []
                text = ""
                if candidates:
                    c_parts = ((candidates[0].get("content") or {}).get("parts") or [])
                    text = "".join(str(p.get("text") or "") for p in c_parts if isinstance(p, dict))
                cleaned = _strip_json_fences(text)
                parsed = json.loads(cleaned)
                usage = data.get("usageMetadata") or {}
                token_usage = {
                    "model": model_name,
                    "prompt_tokens": int(usage.get("promptTokenCount") or 0),
                    "output_tokens": int(usage.get("candidatesTokenCount") or 0),
                    "total_tokens": int(usage.get("totalTokenCount") or 0),
                    "task_type": task_type,
                }
                _SESSION_USAGE["calls"] += 1
                _SESSION_USAGE["prompt_tokens"] += token_usage["prompt_tokens"]
                _SESSION_USAGE["output_tokens"] += token_usage["output_tokens"]
                _SESSION_USAGE["by_model"][model_name] = int(_SESSION_USAGE["by_model"].get(model_name, 0)) + 1
                if model_idx > 0:
                    _SESSION_USAGE["fallbacks"] += 1
                attempts.append({"model": model_name, "http_status": 200, "error": ""})
                return {
                    "ok": True,
                    "parsed": parsed,
                    "model": model_name,
                    "token_usage": token_usage,
                    "http_status": 200,
                    "error": None,
                    "task_type": task_type,
                    "attempts": attempts,
                }
            except (requests.exceptions.Timeout, requests.exceptions.ConnectionError) as exc:
                err_msg = f"{type(exc).__name__}: {str(exc)[:160]}"
                last_status = None
                last_error = err_msg
                attempts.append({"model": model_name, "http_status": None, "error": err_msg})
                if attempt_idx < max_retries_per_model:
                    backoff = _BACKOFF_SECONDS[min(attempt_idx, len(_BACKOFF_SECONDS) - 1)]
                    time.sleep(backoff)
                    continue
                break
            except Exception as exc:
                err_msg = f"{type(exc).__name__}: {str(exc)[:160]}"
                last_error = err_msg
                attempts.append({"model": model_name, "http_status": last_status, "error": err_msg})
                break

    return {
        "ok": False,
        "parsed": None,
        "model": None,
        "token_usage": None,
        "http_status": last_status,
        "error": last_error or "all_models_failed",
        "attempts": attempts,
    }
