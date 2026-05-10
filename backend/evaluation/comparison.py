"""
Version comparison logic for eval runs.
"""

import logging
from .models import EvalRun, EvalRunItem

logger = logging.getLogger(__name__)


def compare_runs(run_ids: list[str]) -> dict:
    """
    Compare multiple eval runs side-by-side.
    Returns per-item comparison and aggregated summary.
    """
    runs = list(EvalRun.objects.filter(id__in=run_ids).order_by("created_at"))
    if len(runs) < 2:
        return {"items": [], "summary": []}

    # Get all run items grouped by dataset_item_id
    all_items: dict[str, dict] = {}  # dataset_item_id -> {run_id -> EvalRunItem}

    for run in runs:
        for item in run.items.all():
            did = str(item.dataset_item_id)
            if did not in all_items:
                all_items[did] = {
                    "dataset_item_id": did,
                    "input": item.input,
                    "expected_output": item.expected_output,
                    "runs": {},
                }
            all_items[did]["runs"][str(run.id)] = item

    # Build comparison items
    comparison_items = []
    for did, data in all_items.items():
        item_comparison = {
            "dataset_item_id": data["dataset_item_id"],
            "input": data["input"],
            "expected_output": data["expected_output"],
            "runs": [],
        }
        for run in runs:
            run_item = data["runs"].get(str(run.id))
            if run_item:
                item_comparison["runs"].append({
                    "run_id": str(run.id),
                    "run_name": run.name,
                    "output": run_item.actual_output,
                    "scores": run_item.scores,
                    "latency_ms": run_item.latency_ms,
                    "cost": run_item.cost,
                })
        comparison_items.append(item_comparison)

    # Build summary
    summary = []
    for run in runs:
        items = list(run.items.all())
        all_scores: dict[str, list[float]] = {}
        total_latency = 0
        total_cost = 0

        for item in items:
            total_latency += item.latency_ms
            total_cost += item.cost or 0
            for score_name, score_value in item.scores.items():
                all_scores.setdefault(score_name, []).append(score_value)

        avg_scores = {name: sum(vals) / len(vals) for name, vals in all_scores.items() if vals}

        summary.append({
            "run_id": str(run.id),
            "run_name": run.name,
            "model": run.model,
            "prompt_version": run.prompt_version,
            "avg_scores": avg_scores,
            "avg_latency_ms": total_latency / len(items) if items else 0,
            "total_cost": total_cost,
            "item_count": len(items),
        })

    return {"items": comparison_items, "summary": summary}


def detect_regressions(
    baseline_run_id: str, candidate_run_id: str, threshold: float = 0.05
) -> dict:
    """
    Compare a candidate run against a baseline.
    Returns regression info if avg score drops by more than threshold.
    """
    comparison = compare_runs([baseline_run_id, candidate_run_id])
    if len(comparison["summary"]) < 2:
        return {"error": "Need exactly 2 runs"}

    baseline = comparison["summary"][0]
    candidate = comparison["summary"][1]

    regressions = []
    for score_name in baseline["avg_scores"]:
        baseline_val = baseline["avg_scores"].get(score_name, 0)
        candidate_val = candidate["avg_scores"].get(score_name, 0)
        delta = candidate_val - baseline_val

        if delta < -threshold:
            regressions.append({
                "metric": score_name,
                "baseline": baseline_val,
                "candidate": candidate_val,
                "delta": delta,
                "regression": True,
            })

    return {
        "baseline": baseline,
        "candidate": candidate,
        "regressions": regressions,
        "has_regression": len(regressions) > 0,
        "pass": len(regressions) == 0,
    }
