"""Independent summaries for forecast skill and simulated trading outcomes."""

from typing import Any

import numpy as np
import pandas as pd


def forecast_summary(point, horizon, verdict, *, synthetic=False):
    summary: dict[str, Any] = {
        "scope": "forecast",
        "horizon": horizon,
        "metric": "mae",
        "best_observed": None,
        "mae_skill": None,
        "winner": None,
        "evidence": "synthetic_no_conclusion" if synthetic else "unavailable",
    }
    if synthetic or point.empty:
        return summary
    selected = point[(point.horizon == horizon) & np.isfinite(point.mae)]
    if selected.empty:
        return summary
    best = selected.sort_values(["mae", "model_id"]).iloc[0]
    summary.update(
        best_observed=best.model_id,
        mae_skill=float(best.mae_skill),
        evidence=verdict.get("status", "insufficient_evidence"),
    )
    if summary["evidence"] == "supported_winner":
        summary["winner"] = verdict.get("model_id")
    return summary


def trading_summary(metrics, *, synthetic=False):
    summary: dict[str, Any] = {
        "scope": "trading",
        "metric": "total_return",
        "best_observed": None,
        "total_return": None,
        "cagr": None,
        "max_drawdown": None,
        "buy_hold_return": None,
        "excess_return": None,
        "evidence": "synthetic_no_conclusion" if synthetic else "unavailable",
    }
    if synthetic or metrics.empty:
        return summary
    # Ranking net returns requires the same observation window for every strategy.
    for column in ["start", "end"]:
        if column not in metrics or metrics[column].isna().any() or metrics[column].nunique() != 1:
            summary["evidence"] = "incomparable_periods"
            return summary
    reference = metrics[metrics.model_id == "buy_hold_spy"]
    if not reference.empty and np.isfinite(reference.iloc[0].total_return):
        summary["buy_hold_return"] = float(reference.iloc[0].total_return)
    # Buy & hold and the zero-signal cash baseline are references, not model-strategy winners.
    candidates = metrics[
        ~metrics.model_id.isin(["buy_hold_spy", "random_walk"]) & np.isfinite(metrics.total_return)
    ]
    if candidates.empty:
        return summary
    best = candidates.sort_values(["total_return", "model_id"], ascending=[False, True]).iloc[0]
    summary.update(
        best_observed=best.model_id,
        total_return=float(best.total_return),
        evidence="descriptive_only",
    )
    for column in ["cagr", "max_drawdown"]:
        if column in best and pd.notna(best[column]):
            summary[column] = float(best[column])
    if summary["buy_hold_return"] is not None:
        summary["excess_return"] = summary["total_return"] - summary["buy_hold_return"]
    return summary
