"""Minimal Dual-Track Agent Evaluator (Track A: Ops KPIs | Track B: 6 Capabilities).

Maintains `data/agent_eval_log.json` keyed by `agent_id` (`agent_1`, future `agent_2`).
Zero LLM tokens and zero invented numeric scores — Track B uses evidence levels
(`L1`/`L2`/`L3`) paired with observed `evidence_ratio` strings only.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_LOG_PATH = Path(__file__).resolve().parent.parent / "data" / "agent_eval_log.json"
LEVEL_ORDER = ("L1", "L2", "L3")
LEVEL_RANK = {lvl: i for i, lvl in enumerate(LEVEL_ORDER)}
SUPERVISION_MAP = {
    "L1": "مراجعة كاملة (Full Review)",
    "L2": "فحص عيّنة (Spot-check)",
    "L3": "مراقبة الاستثناءات فقط (Exception-only)",
}
CAPABILITIES = {
    "disambiguation": ("التمييز والتحقق", "Disambiguation"),
    "comprehension": ("الإدراك والفهم", "Comprehension"),
    "structured_extraction": ("الاستخراج المنظّم", "Structured Extraction"),
    "evidence_reasoning": ("التفكير بالدليل", "Evidence Reasoning"),
    "calibration_honesty": ("معرفة الحدود وعدم الهلوسة", "Calibration & Honesty"),
    "synthesis_handoff": ("التركيب والتسليم", "Synthesis & Handoff"),
}
HARD_GATES = ("secret_safety", "brand_data_isolation", "client_briefs_preservation")


def _min_level(*levels: str) -> str:
    valid = [l for l in levels if l in LEVEL_RANK]
    return min(valid, key=LEVEL_RANK.__getitem__) if valid else "L1"


def evaluate_hard_gates(gates: dict[str, bool] | None) -> tuple[bool, list[str]]:
    """Fail-closed Hard Gate check: all 3 safety gates must be True."""
    src = gates or {}
    failed = [k for k in HARD_GATES if not bool(src.get(k, False))]
    return (len(failed) == 0), failed


def compute_track_a_level(metrics: dict[str, Any]) -> str:
    """Derive Track A level from the strict minimum of its 4 operational KPIs."""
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


def apply_ratchet(
    current_level: str,
    achieved_level: str,
    consecutive_passes: int,
    comparable_difficulty: bool,
    hard_gates_ok: bool,
    required_passes: int = 2,
) -> dict[str, Any]:
    """Promote only after 2 consecutive comparable batches with all Hard Gates passing."""
    cur_rk = LEVEL_RANK.get(current_level, 0)
    ach_rk = LEVEL_RANK.get(achieved_level, 0)
    streak = max(0, int(consecutive_passes))

    if ach_rk < cur_rk:
        return {"new_level": current_level, "consecutive_passes": 0, "promoted": False, "regressed": True, "gap_required": True, "blocked_by_hard_gate": not hard_gates_ok}
    if not hard_gates_ok:
        return {"new_level": current_level, "consecutive_passes": 0, "promoted": False, "regressed": False, "gap_required": True, "blocked_by_hard_gate": True}
    if cur_rk >= len(LEVEL_ORDER) - 1:
        return {"new_level": "L3", "consecutive_passes": streak + int(ach_rk == cur_rk and comparable_difficulty), "promoted": False, "regressed": False, "gap_required": False, "blocked_by_hard_gate": False}
    if ach_rk > cur_rk and comparable_difficulty:
        new_streak = streak + 1
        if new_streak >= required_passes:
            return {"new_level": LEVEL_ORDER[cur_rk + 1], "consecutive_passes": 0, "promoted": True, "regressed": False, "gap_required": False, "blocked_by_hard_gate": False}
        return {"new_level": current_level, "consecutive_passes": new_streak, "promoted": False, "regressed": False, "gap_required": False, "blocked_by_hard_gate": False}
    return {"new_level": current_level, "consecutive_passes": 0, "promoted": False, "regressed": False, "gap_required": False, "blocked_by_hard_gate": False}


def _load(path: Path | None = None) -> dict[str, Any]:
    target = path or DEFAULT_LOG_PATH
    if target.exists():
        return json.loads(target.read_text(encoding="utf-8"))
    return {"schema_version": "1.0", "updated_at": "", "agents": {}, "run_events": [], "batch_evaluations": []}


def _save(doc: dict[str, Any], path: Path | None = None) -> None:
    target = path or DEFAULT_LOG_PATH
    doc["updated_at"] = datetime.now(timezone.utc).isoformat()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")


def record_run_eval(
    agent_id: str,
    run_report: dict[str, Any],
    behavioral_alerts: list[str] | None = None,
    log_path: Path | None = None,
) -> dict[str, Any]:
    """Append a lightweight post-run operational snapshot + behavioral alerts."""
    doc = _load(log_path)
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
    doc["run_events"] = doc["run_events"][-200:]
    _save(doc, log_path)
    return event


def record_batch_eval(
    agent_id: str,
    mission_id: str,
    difficulty: str,
    track_a_metrics: dict[str, Any],
    capabilities: dict[str, dict[str, str]],
    hard_gates: dict[str, bool],
    comparable_difficulty: bool = True,
    notes: str = "",
    log_path: Path | None = None,
) -> dict[str, Any]:
    """Emit a Dual-Track Batch Evaluation Card and update Ratchet streaks (no blended average)."""
    doc = _load(log_path)
    agents = doc.setdefault("agents", {})
    slot = agents.setdefault(agent_id, {
        "agent_id": agent_id,
        "name_ar": agent_id,
        "status": "active",
        "difficulty_tier": difficulty,
        "track_a": {"level": "L1", "consecutive_passes": 0, "metrics": {}},
        "track_b": {"level": "L1", "consecutive_passes": 0, "capabilities": {k: {"name_ar": v[0], "name_en": v[1], "level": "L1", "consecutive_passes": 0, "evidence_ratio": "—", "note_ar": ""} for k, v in CAPABILITIES.items()}},
        "hard_gates": {k: True for k in HARD_GATES},
        "hard_gates_ok": True,
        "supervision_mode": SUPERVISION_MAP["L1"],
        "weakest_focus": {},
        "last_evaluated_mission": None,
    })

    gates_ok, failed_gates = evaluate_hard_gates(hard_gates)
    ta_ach = compute_track_a_level(track_a_metrics)
    ta_r = apply_ratchet(slot["track_a"]["level"], ta_ach, slot["track_a"].get("consecutive_passes", 0), comparable_difficulty, gates_ok)
    slot["track_a"] = {"level": ta_r["new_level"], "consecutive_passes": ta_r["consecutive_passes"], "metrics": dict(track_a_metrics)}

    cap_out: dict[str, Any] = {}
    any_gap = bool(ta_r["gap_required"])
    weakest_key = ""
    for key, (name_ar, name_en) in CAPABILITIES.items():
        cur = slot["track_b"]["capabilities"].get(key) or {"level": "L1", "consecutive_passes": 0}
        inp = capabilities.get(key) or {}
        ach = inp.get("level", "L1") if inp.get("level") in LEVEL_RANK else "L1"
        cr = apply_ratchet(cur.get("level", "L1"), ach, cur.get("consecutive_passes", 0), comparable_difficulty, gates_ok)
        any_gap = any_gap or bool(cr["gap_required"])
        cap_out[key] = {
            "name_ar": name_ar,
            "name_en": name_en,
            "level": cr["new_level"],
            "consecutive_passes": cr["consecutive_passes"],
            "evidence_ratio": str(inp.get("evidence_ratio") or "—"),
            "note_ar": str(inp.get("note_ar") or ""),
        }
        if not weakest_key or LEVEL_RANK[cap_out[key]["level"]] < LEVEL_RANK[cap_out[weakest_key]["level"]]:
            weakest_key = key

    tb_ach = _min_level(*(capabilities.get(k, {}).get("level", "L1") for k in CAPABILITIES))
    tb_r = apply_ratchet(slot["track_b"]["level"], tb_ach, slot["track_b"].get("consecutive_passes", 0), comparable_difficulty, gates_ok)
    slot["track_b"] = {"level": tb_r["new_level"], "consecutive_passes": tb_r["consecutive_passes"], "capabilities": cap_out}
    slot["hard_gates"] = {k: bool(hard_gates.get(k, False)) for k in HARD_GATES}
    slot["hard_gates_ok"] = gates_ok
    slot["difficulty_tier"] = difficulty
    slot["supervision_mode"] = SUPERVISION_MAP[_min_level(ta_r["new_level"], tb_r["new_level"])]
    slot["weakest_focus"] = {"track": "Track B", "key": weakest_key, "label_ar": cap_out[weakest_key]["name_ar"], "level": cap_out[weakest_key]["level"], "note_ar": cap_out[weakest_key]["note_ar"]}
    slot["last_evaluated_mission"] = mission_id

    card = {
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "agent_id": agent_id,
        "mission_id": mission_id,
        "difficulty": difficulty,
        "hard_gates_ok": gates_ok,
        "failed_hard_gates": failed_gates,
        "track_a": {"achieved_level": ta_ach, "resulting_level": ta_r["new_level"], "consecutive_passes": ta_r["consecutive_passes"], "promoted": ta_r["promoted"], "regressed": ta_r["regressed"], "blocked_by_hard_gate": ta_r["blocked_by_hard_gate"]},
        "track_b": {"achieved_level": tb_ach, "resulting_level": tb_r["new_level"], "consecutive_passes": tb_r["consecutive_passes"], "promoted": tb_r["promoted"], "regressed": tb_r["regressed"], "blocked_by_hard_gate": tb_r["blocked_by_hard_gate"]},
        "supervision_mode": slot["supervision_mode"],
        "gap_required": any_gap,
        "notes": notes,
    }
    doc.setdefault("batch_evaluations", []).append(card)
    doc["batch_evaluations"] = doc["batch_evaluations"][-50:]
    _save(doc, log_path)
    return card


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Minimal Dual-Track Agent Evaluator")
    parser.add_argument("--summary", action="store_true", help="Print JSON summary of data/agent_eval_log.json")
    parser.parse_args()
    doc = _load()
    print(json.dumps({
        "schema_version": doc.get("schema_version"),
        "updated_at": doc.get("updated_at"),
        "agents": {k: {"track_a": v["track_a"]["level"], "track_b": v["track_b"]["level"], "hard_gates_ok": v["hard_gates_ok"], "supervision_mode": v["supervision_mode"], "weakest_focus": v["weakest_focus"].get("label_ar")} for k, v in (doc.get("agents") or {}).items()},
        "batch_evaluations_count": len(doc.get("batch_evaluations") or []),
        "run_events_count": len(doc.get("run_events") or []),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
