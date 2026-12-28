"""Refine the primary-horizon winner check without changing forecasts or thresholds."""

import argparse
import json
from pathlib import Path

import pandas as pd

from mdq_benchmark.config import file_hash, write_json
from mdq_benchmark.evaluation import block_ci


def review_run(folder: Path, samples=100000):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if (
        manifest["status"] != "complete"
        or manifest["excluded_models"]
        or manifest["data_kind"] != "real"
    ):
        raise ValueError("Richiesto un run completo senza modelli esclusi")
    config = manifest["config"]
    horizon = config["primary_horizon"]
    predictions = pd.read_parquet(folder / "predictions.parquet")
    part = predictions[predictions.horizon == horizon]
    common = part.pivot(index="origin_date", columns="model_id", values="point_prediction")
    if common.isna().any().any():
        raise ValueError("Campione comune incompleto")
    actual = part[part.model_id == "random_walk"].set_index("origin_date").true_log_return
    losses = common.sub(actual, axis=0).abs()
    candidate = losses.mean().idxmin()
    comparisons = len(config["horizons"]) * len(common.columns) * (len(common.columns) - 1) // 2
    alpha = config["evaluation"]["family_alpha"] / max(1, comparisons)
    if samples * alpha / 2 < 10:
        raise ValueError("Repliche insufficienti per risolvere le code dei CI corretti")
    rows = []
    for opponent in common.columns:
        if opponent == candidate:
            continue
        print(f"Riesame CI: {candidate} vs {opponent}", flush=True)
        difference = losses[opponent] - losses[candidate]
        low, high = block_ci(
            difference,
            samples=samples,
            block=max(horizon, config["evaluation"]["block_length"]),
            seed=config["seed"],
            alpha=alpha,
        )
        rows.append(
            {
                "candidate": candidate,
                "opponent": opponent,
                "mean_loss_advantage": float(difference.mean()),
                "ci_low": float(low),
                "ci_high": float(high),
                "candidate_better": bool(low > 0),
            }
        )
    supported = bool(rows) and all(row["candidate_better"] for row in rows)
    winner = {
        "status": "supported_winner" if supported else "insufficient_evidence",
        "model_id": candidate if supported else None,
        "best_observed": candidate,
    }
    result = {
        "run_id": manifest["run_id"],
        "review_code_sha256": file_hash(Path(__file__)),
        "horizon": horizon,
        "n": len(common),
        "bootstrap_samples": samples,
        "block_length": max(horizon, config["evaluation"]["block_length"]),
        "family_comparisons": comparisons,
        "individual_alpha": alpha,
        "expected_draws_per_tail": samples * alpha / 2,
        "predictions_sha256": file_hash(folder / "predictions.parquet"),
        "winner": winner,
        "comparisons": rows,
        "note": "Solo precisione Monte Carlo aumentata. Previsioni, soglie e campione invariati. "
        "Il punteggio migliore non prova equivalenza o superiorità generale.",
    }
    destination = Path("reports") / manifest["run_id"]
    write_json(destination / "statistical_review.json", result)
    pd.DataFrame(rows).to_csv(destination / "statistical_review.csv", index=False)
    from mdq_benchmark.report import build_report

    build_report(folder)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--samples", type=int, default=100000)
    arguments = parser.parse_args()
    if Path(arguments.run_id).name != arguments.run_id:
        raise ValueError("run-id non valido")
    review = review_run(Path("results") / arguments.run_id, arguments.samples)
    print(json.dumps(review, indent=2))
