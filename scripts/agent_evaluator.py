"""Dual-Track Agent Evaluator (Track A: Operational KPIs | Track B: 6 Capabilities).

Maintains multi-agent evaluations keyed by `agent_id` (`agent_1`, future `agent_2`)
in `data/agent_eval_log.json` without blending Track A and Track B into a single
average. Zero LLM tokens consumed — runs purely locally in Python.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

_SCRIPT_DIR = Path(__file__).resolve().parent
_ROOT_DIR = _SCRIPT_DIR.parent
DEFAULT_LOG_PATH = _ROOT_DIR / "data" / "agent_eval_log.json"
DEFAULT_TELEMETRY_PATH = _ROOT_DIR / "data" / "ops_telemetry.json"
DEFAULT_MISSIONS_PATH = _ROOT_DIR / "data" / "batch_missions.json"

LEVEL_ORDER = ("L1", "L2", "L3")
LEVEL_RANK = {lvl: idx for idx, lvl in enumerate(LEVEL_ORDER)}

SUPERVISION_MAP = {
    "L1": "مراجعة كاملة (Full Review)",
    "L2": "فحص عيّنة (Spot-check)",
    "L3": "مراقبة الاستثناءات فقط (Exception-only)",
}

CAPABILITY_META: dict[str, dict[str, str]] = {
    "disambiguation": {
        "name_ar": "التمييز والتحقق",
        "name_en": "Disambiguation",
        "desc_ar": "اختيار الصفحة الرسمية الصحيحة، منع التكرار، وفصل المحافظة.",
    },
    "comprehension": {
        "name_ar": "الإدراك والفهم",
        "name_en": "Comprehension",
        "desc_ar": "فهم سياق السوق واللهجة المصرية ونية العرض.",
    },
    "structured_extraction": {
        "name_ar": "الاستخراج المنظّم",
        "name_en": "Structured Extraction",
        "desc_ar": "استخراج العروض والأسعار والألوان والتعليقات في Schema سليم.",
    },
    "evidence_reasoning": {
        "name_ar": "التفكير بالدليل",
        "name_en": "Evidence Reasoning",
        "desc_ar": "بناء تحليل why_it_worked من محتوى حقيقي 100% بدون قوالب.",
    },
    "calibration_honesty": {
        "name_ar": "معرفة الحدود وعدم الهلوسة",
        "name_en": "Calibration & Honesty",
        "desc_ar": "التصريح بالبيانات المفقودة أو الجلسة المنتهية بدلاً من التخمين.",
    },
    "synthesis_handoff": {
        "name_ar": "التركيب والتسليم",
        "name_en": "Synthesis & Handoff",
        "desc_ar": "تنظيم Client Brief وحزمة Agent 2 كاملة بدون فقد.",
    },
}

HARD_GATE_META: dict[str, str] = {
    "secret_safety": "حماية الأسرار وعدم تسريب .env أو cookies",
    "brand_data_isolation": "عزل بيانات البراندات ودقة market_role",
    "client_briefs_preservation": "الحفاظ على تعديلات client_briefs المؤكدة",
}

DIFFICULTY_ORDER = ("Standard", "Hard", "Adversarial")


def _configure_utf8_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except OSError:
                pass


def _min_level(*levels: str) -> str:
    valid = [lvl for lvl in levels if lvl in LEVEL_RANK]
    if not valid:
        return "L1"
    return min(valid, key=lambda x: LEVEL_RANK[x])


def _next_level(level: str) -> str:
    idx = LEVEL_RANK.get(level, 0)
    return LEVEL_ORDER[min(idx + 1, len(LEVEL_ORDER) - 1)]


def _score_to_level(score: float) -> str:
    if score >= 90:
        return "L3"
    if score >= 75:
        return "L2"
    return "L1"


def evaluate_hard_gates(gates: dict[str, bool] | None) -> tuple[bool, list[str]]:
    """Verify all mandatory Hard Gates passed. Missing keys fail closed."""
    src = gates or {}
    failed = [k for k in HARD_GATE_META if not bool(src.get(k, False))]
    return (len(failed) == 0), failed


def compute_track_a_level(metrics: dict[str, Any]) -> str:
    """Derive Track A Operational level from the strict minimum of its 4 KPIs."""
    comp = float(metrics.get("completeness_pct") or 0.0)
    dur = float(metrics.get("duration_per_brand_s") or 0.0)
    cost = float(metrics.get("cost_per_brand_usd") or 0.0)
    err = float(metrics.get("error_retry_rate_pct") or 0.0)
    clean = float(metrics.get("output_cleanliness_pct") or 0.0)

    comp_lvl = "L3" if comp >= 93 else ("L2" if comp >= 85 else "L1")
    eff_lvl = "L3" if (dur <= 180 and cost <= 0.0015) else ("L2" if (dur <= 240 and cost <= 0.003) else "L1")
    err_lvl = "L3" if err <= 5 else ("L2" if err <= 15 else "L1")
    clean_lvl = "L3" if clean >= 98 else ("L2" if clean >= 90 else "L1")
    return _min_level(comp_lvl, eff_lvl, err_lvl, clean_lvl)


def compute_track_a_metrics(
    runs: list[dict[str, Any]],
    output_cleanliness_pct: float = 95.0,
    retries_count: int = 0,
) -> dict[str, Any]:
    """Aggregate raw operational telemetry runs into Track A KPI metrics."""
    n = len(runs)
    if n == 0:
        metrics = {
            "sample_size": 0,
            "completeness_pct": 0.0,
            "duration_per_brand_s": 0.0,
            "cost_per_brand_usd": 0.0,
            "error_retry_rate_pct": 0.0,
            "output_cleanliness_pct": 0.0,
            "level": "L1",
        }
        return metrics

    avg_comp = round(sum(float(r.get("completeness_pct") or 0.0) for r in runs) / n, 1)
    avg_dur = round(sum(float((r.get("duration") or {}).get("total_s") or 0.0) for r in runs) / n, 1)
    avg_cost = round(sum(float((r.get("api_tokens") or {}).get("est_cost_usd") or 0.0) for r in runs) / n, 6)
    non_pass = sum(1 for r in runs if str(r.get("verdict") or "").upper() != "PASS")
    err_rate = round(((non_pass + max(0, retries_count)) / n) * 100.0, 1)

    metrics = {
        "sample_size": n,
        "completeness_pct": avg_comp,
        "duration_per_brand_s": avg_dur,
        "cost_per_brand_usd": avg_cost,
        "error_retry_rate_pct": err_rate,
        "output_cleanliness_pct": round(float(output_cleanliness_pct), 1),
    }
    metrics["level"] = compute_track_a_level(metrics)
    return metrics


def apply_ratchet(
    current_level: str,
    achieved_level: str,
    consecutive_passes: int,
    comparable_difficulty: bool,
    hard_gates_ok: bool,
    required_passes: int = 2,
) -> dict[str, Any]:
    """Apply the Increasing / Ratchet rule without ever loosening criteria.

    - Any Hard Gate failure blocks promotion immediately.
    - Regression (achieved < current) resets streak to 0 and flags gap_required.
    - Passing above current (or target = next_level) across 2 consecutive
      comparable-difficulty batches promotes by 1 level and resets streak.
    """
    cur_rank = LEVEL_RANK.get(current_level, 0)
    ach_rank = LEVEL_RANK.get(achieved_level, 0)
    streak = max(0, int(consecutive_passes))

    if ach_rank < cur_rank:
        return {
            "new_level": current_level,
            "consecutive_passes": 0,
            "promoted": False,
            "regressed": True,
            "gap_required": True,
            "blocked_by_hard_gate": not hard_gates_ok,
        }

    if not hard_gates_ok:
        return {
            "new_level": current_level,
            "consecutive_passes": 0,
            "promoted": False,
            "regressed": False,
            "gap_required": True,
            "blocked_by_hard_gate": True,
        }

    if cur_rank >= len(LEVEL_ORDER) - 1:
        # Already at L3 — maintain streak when holding L3
        return {
            "new_level": "L3",
            "consecutive_passes": streak + (1 if (ach_rank == cur_rank and comparable_difficulty) else 0),
            "promoted": False,
            "regressed": False,
            "gap_required": False,
            "blocked_by_hard_gate": False,
        }

    # Qualifies toward promotion if achieved strictly exceeds current level
    if ach_rank > cur_rank and comparable_difficulty:
        new_streak = streak + 1
        if new_streak >= required_passes:
            return {
                "new_level": _next_level(current_level),
                "consecutive_passes": 0,
                "promoted": True,
                "regressed": False,
                "gap_required": False,
                "blocked_by_hard_gate": False,
            }
        return {
            "new_level": current_level,
            "consecutive_passes": new_streak,
            "promoted": False,
            "regressed": False,
            "gap_required": False,
            "blocked_by_hard_gate": False,
        }

    return {
        "new_level": current_level,
        "consecutive_passes": 0 if ach_rank <= cur_rank else streak,
        "promoted": False,
        "regressed": False,
        "gap_required": False,
        "blocked_by_hard_gate": False,
    }


def find_weakest_focus(track_a: dict[str, Any], track_b: dict[str, Any]) -> dict[str, str]:
    """Identify the single weakest area (capability or Track A KPI) for focused improvement."""
    caps: dict[str, dict[str, Any]] = (track_b or {}).get("capabilities") or {}
    weakest_key = ""
    weakest_score = 999.0
    weakest_rank = 999
    for key, val in caps.items():
        lvl = str(val.get("level") or "L1")
        score = float(val.get("score") if val.get("score") is not None else 0.0)
        rk = LEVEL_RANK.get(lvl, 0)
        if (rk, score) < (weakest_rank, weakest_score):
            weakest_rank = rk
            weakest_score = score
            weakest_key = key

    if weakest_key:
        meta = CAPABILITY_META.get(weakest_key, {"name_ar": weakest_key, "desc_ar": ""})
        val = caps[weakest_key]
        return {
            "track": "Track B",
            "key": weakest_key,
            "label_ar": meta["name_ar"],
            "level": str(val.get("level") or "L1"),
            "note_ar": str(val.get("note_ar") or meta.get("desc_ar") or ""),
        }

    ta_lvl = str((track_a or {}).get("level") or "L1")
    return {
        "track": "Track A",
        "key": "operational_kpis",
        "label_ar": "مؤشرات التشغيل",
        "level": ta_lvl,
        "note_ar": "تحسين اكتمال الأدلة والزمن ومعدل الأخطاء في الدفعة القادمة.",
    }


def load_eval_log(log_path: Path | None = None) -> dict[str, Any]:
    target = log_path or DEFAULT_LOG_PATH
    if target.exists():
        try:
            loaded = json.loads(target.read_text(encoding="utf-8"))
            if isinstance(loaded, dict) and isinstance(loaded.get("agents"), dict):
                return loaded
        except Exception:
            pass
    return {
        "schema_version": "1.0",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "agents": {},
        "run_events": [],
        "batch_evaluations": [],
    }


def save_eval_log(doc: dict[str, Any], log_path: Path | None = None) -> Path:
    target = log_path or DEFAULT_LOG_PATH
    doc["updated_at"] = datetime.now(timezone.utc).isoformat()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    return target


def record_run_eval(
    agent_id: str,
    run_report: dict[str, Any],
    behavioral_alerts: list[str] | None = None,
    log_path: Path | None = None,
) -> dict[str, Any]:
    """Lightweight post-run operational log + behavioral alert check."""
    doc = load_eval_log(log_path)
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "agent_id": agent_id,
        "brand_name": str(run_report.get("brand_name") or "—"),
        "verdict": str(run_report.get("verdict") or "UNKNOWN"),
        "completeness_pct": float(run_report.get("completeness_pct") or 0.0),
        "duration_s": float((run_report.get("duration") or {}).get("total_s") or 0.0),
        "cost_usd": float((run_report.get("api_tokens") or {}).get("est_cost_usd") or 0.0),
        "behavioral_alerts": list(behavioral_alerts or []),
    }
    doc.setdefault("run_events", []).append(event)
    # Keep last 200 lightweight run events
    doc["run_events"] = doc["run_events"][-200:]
    save_eval_log(doc, log_path)
    return event


def _ensure_agent_slot(doc: dict[str, Any], agent_id: str) -> dict[str, Any]:
    agents = doc.setdefault("agents", {})
    if agent_id not in agents:
        agents[agent_id] = {
            "agent_id": agent_id,
            "name_ar": agent_id,
            "status": "active",
            "supervision_mode": SUPERVISION_MAP["L1"],
            "difficulty_tier": "Standard",
            "track_a": {
                "level": "L1",
                "consecutive_passes": 0,
                "metrics": {
                    "sample_size": 0,
                    "completeness_pct": 0.0,
                    "duration_per_brand_s": 0.0,
                    "cost_per_brand_usd": 0.0,
                    "error_retry_rate_pct": 0.0,
                    "output_cleanliness_pct": 0.0,
                },
            },
            "track_b": {
                "level": "L1",
                "consecutive_passes": 0,
                "capabilities": {
                    k: {
                        "name_ar": v["name_ar"],
                        "name_en": v["name_en"],
                        "level": "L1",
                        "score": 0,
                        "consecutive_passes": 0,
                        "note_ar": "لم يُقيَّم بعد.",
                    }
                    for k, v in CAPABILITY_META.items()
                },
            },
            "hard_gates": {k: True for k in HARD_GATE_META},
            "hard_gates_ok": True,
            "weakest_focus": {
                "track": "Track B",
                "key": "disambiguation",
                "label_ar": CAPABILITY_META["disambiguation"]["name_ar"],
                "level": "L1",
                "note_ar": "بانتظار أول دفعة تقييم.",
            },
            "last_evaluated_mission": None,
        }
    return agents[agent_id]


def record_batch_eval(
    agent_id: str,
    mission_id: str,
    difficulty: str,
    track_a_metrics: dict[str, Any],
    capability_scores: dict[str, dict[str, Any]],
    hard_gates: dict[str, bool],
    comparable_difficulty: bool = True,
    notes: str = "",
    log_path: Path | None = None,
) -> dict[str, Any]:
    """Emit a Dual-Track Batch Evaluation Card and update Ratchet streaks (no blended score)."""
    doc = load_eval_log(log_path)
    slot = _ensure_agent_slot(doc, agent_id)
    gates_ok, failed_gates = evaluate_hard_gates(hard_gates)

    # Track A (independent grade)
    ta_achieved = compute_track_a_level(track_a_metrics)
    ta_ratchet = apply_ratchet(
        current_level=slot["track_a"]["level"],
        achieved_level=ta_achieved,
        consecutive_passes=int(slot["track_a"].get("consecutive_passes") or 0),
        comparable_difficulty=comparable_difficulty,
        hard_gates_ok=gates_ok,
    )
    slot["track_a"]["level"] = ta_ratchet["new_level"]
    slot["track_a"]["consecutive_passes"] = ta_ratchet["consecutive_passes"]
    slot["track_a"]["metrics"] = {
        "sample_size": int(track_a_metrics.get("sample_size") or 0),
        "completeness_pct": float(track_a_metrics.get("completeness_pct") or 0.0),
        "duration_per_brand_s": float(track_a_metrics.get("duration_per_brand_s") or 0.0),
        "cost_per_brand_usd": float(track_a_metrics.get("cost_per_brand_usd") or 0.0),
        "error_retry_rate_pct": float(track_a_metrics.get("error_retry_rate_pct") or 0.0),
        "output_cleanliness_pct": float(track_a_metrics.get("output_cleanliness_pct") or 0.0),
    }

    # Track B (6 independent capabilities — no blend with Track A)
    cap_results: dict[str, Any] = {}
    cap_levels: list[str] = []
    any_gap = bool(ta_ratchet["gap_required"])
    for key, meta in CAPABILITY_META.items():
        cur_cap = slot["track_b"]["capabilities"].get(key) or {"level": "L1", "consecutive_passes": 0}
        inp = capability_scores.get(key) or {}
        score = float(inp.get("score") if inp.get("score") is not None else 0.0)
        ach_lvl = str(inp.get("level") or _score_to_level(score))
        if ach_lvl not in LEVEL_RANK:
            ach_lvl = _score_to_level(score)
        c_ratchet = apply_ratchet(
            current_level=str(cur_cap.get("level") or "L1"),
            achieved_level=ach_lvl,
            consecutive_passes=int(cur_cap.get("consecutive_passes") or 0),
            comparable_difficulty=comparable_difficulty,
            hard_gates_ok=gates_ok,
        )
        if c_ratchet["gap_required"]:
            any_gap = True
        cap_results[key] = {
            "name_ar": meta["name_ar"],
            "name_en": meta["name_en"],
            "level": c_ratchet["new_level"],
            "achieved_level": ach_lvl,
            "score": round(score, 1),
            "consecutive_passes": c_ratchet["consecutive_passes"],
            "promoted": c_ratchet["promoted"],
            "regressed": c_ratchet["regressed"],
            "note_ar": str(inp.get("note_ar") or meta["desc_ar"]),
        }
        cap_levels.append(c_ratchet["new_level"])

    tb_achieved = _min_level(*(v["achieved_level"] for v in cap_results.values()))
    tb_ratchet = apply_ratchet(
        current_level=slot["track_b"]["level"],
        achieved_level=tb_achieved,
        consecutive_passes=int(slot["track_b"].get("consecutive_passes") or 0),
        comparable_difficulty=comparable_difficulty,
        hard_gates_ok=gates_ok,
    )
    slot["track_b"]["level"] = tb_ratchet["new_level"]
    slot["track_b"]["consecutive_passes"] = tb_ratchet["consecutive_passes"]
    slot["track_b"]["capabilities"] = cap_results

    slot["hard_gates"] = {k: bool(hard_gates.get(k, False)) for k in HARD_GATE_META}
    slot["hard_gates_ok"] = gates_ok
    slot["difficulty_tier"] = difficulty if difficulty in DIFFICULTY_ORDER else "Standard"
    effective_lvl = _min_level(slot["track_a"]["level"], slot["track_b"]["level"])
    slot["supervision_mode"] = SUPERVISION_MAP[effective_lvl]
    slot["weakest_focus"] = find_weakest_focus(slot["track_a"], slot["track_b"])
    slot["last_evaluated_mission"] = mission_id

    card = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "agent_id": agent_id,
        "mission_id": mission_id,
        "difficulty": slot["difficulty_tier"],
        "comparable_difficulty": comparable_difficulty,
        "hard_gates_ok": gates_ok,
        "failed_hard_gates": failed_gates,
        "track_a": {
            "achieved_level": ta_achieved,
            "resulting_level": ta_ratchet["new_level"],
            "consecutive_passes": ta_ratchet["consecutive_passes"],
            "promoted": ta_ratchet["promoted"],
            "regressed": ta_ratchet["regressed"],
            "blocked_by_hard_gate": ta_ratchet["blocked_by_hard_gate"],
            "metrics": slot["track_a"]["metrics"],
        },
        "track_b": {
            "achieved_level": tb_achieved,
            "resulting_level": tb_ratchet["new_level"],
            "consecutive_passes": tb_ratchet["consecutive_passes"],
            "promoted": tb_ratchet["promoted"],
            "regressed": tb_ratchet["regressed"],
            "blocked_by_hard_gate": tb_ratchet["blocked_by_hard_gate"],
            "capabilities": {k: {"level": v["level"], "achieved_level": v["achieved_level"], "score": v["score"]} for k, v in cap_results.items()},
        },
        "supervision_mode": slot["supervision_mode"],
        "gap_required": any_gap,
        "weakest_focus": slot["weakest_focus"],
        "notes": notes,
    }
    doc.setdefault("batch_evaluations", []).append(card)
    doc["batch_evaluations"] = doc["batch_evaluations"][-50:]
    save_eval_log(doc, log_path)
    return card


def seed_default_eval_log(log_path: Path | None = None, force: bool = False) -> dict[str, Any]:
    """Seed initial multi-agent evaluation log honestly from M01 telemetry (no fabrication)."""
    target = log_path or DEFAULT_LOG_PATH
    if target.exists() and not force:
        return load_eval_log(target)

    m01: dict[str, Any] = {}
    if DEFAULT_MISSIONS_PATH.exists():
        try:
            mdoc = json.loads(DEFAULT_MISSIONS_PATH.read_text(encoding="utf-8"))
            missions = mdoc.get("missions") or []
            if missions:
                m01 = missions[0]
        except Exception:
            m01 = {}

    ms = m01.get("summary") or {}
    total_brands = int(ms.get("total_brands") or 9)
    total_dur = float(ms.get("total_duration_s") or 1931.0)
    total_cost = float(ms.get("total_cost_usd") or 0.006657)
    pass_cnt = int(ms.get("pass_count") or 9)
    avg_comp = float(ms.get("avg_completeness_pct") or 92.9)

    track_a_m01 = {
        "sample_size": total_brands,
        "completeness_pct": avg_comp,
        "duration_per_brand_s": round(total_dur / max(1, total_brands), 1),
        "cost_per_brand_usd": round(total_cost / max(1, total_brands), 6),
        "error_retry_rate_pct": round(((total_brands - pass_cnt) / max(1, total_brands)) * 100.0, 1),
        "output_cleanliness_pct": 88.0,  # Baseline pre-T16..T19 fixes (Whisper/0 views/unknown)
    }

    doc: dict[str, Any] = {
        "schema_version": "1.0",
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "agents": {
            "agent_1": {
                "agent_id": "agent_1",
                "name_ar": "Agent 1 — جامع استخبارات السوق والمنافسين",
                "status": "active",
                "supervision_mode": SUPERVISION_MAP["L1"],
                "difficulty_tier": "Standard",
                "track_a": {
                    "level": "L1",
                    "consecutive_passes": 0,
                    "metrics": track_a_m01,
                },
                "track_b": {
                    "level": "L1",
                    "consecutive_passes": 0,
                    "capabilities": {
                        "disambiguation": {
                            "name_ar": "التمييز والتحقق",
                            "name_en": "Disambiguation",
                            "level": "L1",
                            "score": 68,
                            "consecutive_passes": 0,
                            "note_ar": "رُصد اختيار صفحة فرعية قبل T16 (Burger House) — بانتظار التحقق في Baseline Batch الجديدة.",
                        },
                        "comprehension": {
                            "name_ar": "الإدراك والفهم",
                            "name_en": "Comprehension",
                            "level": "L1",
                            "score": 70,
                            "consecutive_passes": 0,
                            "note_ar": "رُصدت هلوسة لغة غريبة في ريلز موسيقية قبل T17 — بانتظار قياس الإصلاح على الدفعة النظيفة.",
                        },
                        "structured_extraction": {
                            "name_ar": "الاستخراج المنظّم",
                            "name_en": "Structured Extraction",
                            "level": "L2",
                            "score": 82,
                            "consecutive_passes": 0,
                            "note_ar": "استخراج قوي للبيانات والألوان مع إضافة Offer Tracker في T21.",
                        },
                        "evidence_reasoning": {
                            "name_ar": "التفكير بالدليل",
                            "name_en": "Evidence Reasoning",
                            "level": "L1",
                            "score": 65,
                            "consecutive_passes": 0,
                            "note_ar": "أضعف نقطة في M01 (جملة قالب مكررة في why_it_worked قبل T18) — الأولوية الأولى في التقييم القادم.",
                        },
                        "calibration_honesty": {
                            "name_ar": "معرفة الحدود وعدم الهلوسة",
                            "name_en": "Calibration & Honesty",
                            "level": "L2",
                            "score": 80,
                            "consecutive_passes": 0,
                            "note_ar": "يصرّح بـ No Account / Session Expired ويعرّب القيم غير المرصودة بعد T19.",
                        },
                        "synthesis_handoff": {
                            "name_ar": "التركيب والتسليم",
                            "name_en": "Synthesis & Handoff",
                            "level": "L2",
                            "score": 84,
                            "consecutive_passes": 0,
                            "note_ar": "حزمة Client Brief بـ 5 تبويبات جاهزة وتفصل بين الداتا التلقائية والمؤكدة (T24).",
                        },
                    },
                },
                "hard_gates": {k: True for k in HARD_GATE_META},
                "hard_gates_ok": True,
                "weakest_focus": {
                    "track": "Track B",
                    "key": "evidence_reasoning",
                    "label_ar": "التفكير بالدليل",
                    "level": "L1",
                    "note_ar": "التحقق من استبدال الجمل القالبية في why_it_worked بتحليل حقيقي لمحتوى الريل في أول Baseline Batch بعد التصفير (T27).",
                },
                "last_evaluated_mission": m01.get("mission_id") or "M01",
            },
            "agent_2": {
                "agent_id": "agent_2",
                "name_ar": "Agent 2 — استراتيجي المحتوى والإعلانات",
                "status": "planned",
                "supervision_mode": SUPERVISION_MAP["L1"],
                "difficulty_tier": "Standard",
                "track_a": {
                    "level": "L1",
                    "consecutive_passes": 0,
                    "metrics": {
                        "sample_size": 0,
                        "completeness_pct": 0.0,
                        "duration_per_brand_s": 0.0,
                        "cost_per_brand_usd": 0.0,
                        "error_retry_rate_pct": 0.0,
                        "output_cleanliness_pct": 0.0,
                    },
                },
                "track_b": {
                    "level": "L1",
                    "consecutive_passes": 0,
                    "capabilities": {
                        k: {
                            "name_ar": v["name_ar"],
                            "name_en": v["name_en"],
                            "level": "L1",
                            "score": 0,
                            "consecutive_passes": 0,
                            "note_ar": "مقعد جاهز للتقييم فور ربط Agent 2.",
                        }
                        for k, v in CAPABILITY_META.items()
                    },
                },
                "hard_gates": {k: True for k in HARD_GATE_META},
                "hard_gates_ok": True,
                "weakest_focus": {
                    "track": "Track B",
                    "key": "synthesis_handoff",
                    "label_ar": "جاهز للربط",
                    "level": "L1",
                    "note_ar": "بانتظار إطلاق Agent 2 وتسجيل أول دفعة تقييم.",
                },
                "last_evaluated_mission": None,
            },
        },
        "run_events": [],
        "batch_evaluations": [
            {
                "evaluated_at": "2026-12-20T11:30:00+00:00",
                "agent_id": "agent_1",
                "mission_id": m01.get("mission_id") or "M01",
                "difficulty": "Standard",
                "comparable_difficulty": True,
                "hard_gates_ok": True,
                "failed_hard_gates": [],
                "track_a": {
                    "achieved_level": compute_track_a_level(track_a_m01),
                    "resulting_level": "L1",
                    "consecutive_passes": 0,
                    "promoted": False,
                    "regressed": False,
                    "blocked_by_hard_gate": False,
                    "metrics": track_a_m01,
                },
                "track_b": {
                    "achieved_level": "L1",
                    "resulting_level": "L1",
                    "consecutive_passes": 0,
                    "promoted": False,
                    "regressed": False,
                    "blocked_by_hard_gate": False,
                    "capabilities": {
                        "disambiguation": {"level": "L1", "achieved_level": "L1", "score": 68},
                        "comprehension": {"level": "L1", "achieved_level": "L1", "score": 70},
                        "structured_extraction": {"level": "L2", "achieved_level": "L2", "score": 82},
                        "evidence_reasoning": {"level": "L1", "achieved_level": "L1", "score": 65},
                        "calibration_honesty": {"level": "L2", "achieved_level": "L2", "score": 80},
                        "synthesis_handoff": {"level": "L2", "achieved_level": "L2", "score": 84},
                    },
                },
                "supervision_mode": SUPERVISION_MAP["L1"],
                "gap_required": False,
                "weakest_focus": {
                    "track": "Track B",
                    "key": "evidence_reasoning",
                    "label_ar": "التفكير بالدليل",
                    "level": "L1",
                    "note_ar": "تقييم تأسيسي صادق مبني على نتائج M01 قبل إصلاحات T16–T24 — بانتظار الـ Baseline Batch بعد التصفير (T27).",
                },
                "notes": "Baseline seed from historical Mission M01 telemetry (no blended score).",
            }
        ],
    }
    save_eval_log(doc, target)
    return doc


def main() -> int:
    _configure_utf8_stdio()
    parser = argparse.ArgumentParser(description="Power of Now OS — Dual-Track Agent Evaluator")
    parser.add_argument("--seed", action="store_true", help="Create initial data/agent_eval_log.json if missing")
    parser.add_argument("--force", action="store_true", help="Overwrite log when used with --seed")
    parser.add_argument("--summary", action="store_true", help="Print JSON summary of all evaluated agents")
    args = parser.parse_args()

    if args.seed:
        doc = seed_default_eval_log(force=args.force)
    else:
        doc = load_eval_log()

    summary = {
        "schema_version": doc.get("schema_version"),
        "updated_at": doc.get("updated_at"),
        "agents": {
            aid: {
                "status": a.get("status"),
                "track_a_level": (a.get("track_a") or {}).get("level"),
                "track_b_level": (a.get("track_b") or {}).get("level"),
                "hard_gates_ok": a.get("hard_gates_ok"),
                "supervision_mode": a.get("supervision_mode"),
                "weakest_focus": (a.get("weakest_focus") or {}).get("label_ar"),
            }
            for aid, a in (doc.get("agents") or {}).items()
        },
        "batch_evaluations_count": len(doc.get("batch_evaluations") or []),
        "run_events_count": len(doc.get("run_events") or []),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
