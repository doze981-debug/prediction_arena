"""Independently check stored forecasts and trade timing, without rerunning models."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from mdq_benchmark.config import digest, file_hash, write_json
from mdq_benchmark.datasets import load_snapshot


def audit_run(folder: Path) -> dict:
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if manifest["status"] != "complete":
        raise ValueError("Il run non è ancora completo")
    index, proxy, metadata = load_snapshot(Path(manifest["data_path"].replace("\\", "/")))
    predictions = pd.read_parquet(folder / "predictions.parquet")
    config = manifest["config"]
    checks = {
        "all_requested_models_present": set(predictions.model_id) == set(manifest["model_ids"]),
        "no_model_failures": pd.read_csv(folder / "model_failures.csv").empty,
        "no_duplicate_forecasts": not predictions.duplicated(
            ["model_id", "origin_date", "horizon"]
        ).any(),
        "finite_points_and_targets": bool(
            np.isfinite(
                predictions[["point_prediction", "true_log_return", "true_close"]].to_numpy()
            ).all()
        ),
        "config_hash_matches": bool((predictions.config_hash == digest(config)).all()),
        "data_hash_matches": bool((predictions.data_hash == metadata["data_hash"]).all()),
        "asof_contract": bool(
            (predictions.last_available_timestamp == predictions.origin_date).all()
        ),
        "test_boundary": bool(
            (predictions.origin_date >= pd.Timestamp(config["oos_start"])).all()
            and (predictions.target_date <= pd.Timestamp(config["oos_end"])).all()
        ),
    }
    calendar = index.index
    origins = calendar.get_indexer(predictions.origin_date)
    targets = calendar.get_indexer(predictions.target_date)
    checks["horizons_in_trading_sessions"] = bool(
        (
            (origins >= 0) & (targets >= 0) & (targets - origins == predictions.horizon.to_numpy())
        ).all()
    )
    actual = np.log(index.close.iloc[targets].to_numpy() / index.close.iloc[origins].to_numpy())
    checks["targets_match_snapshot"] = bool(
        np.allclose(predictions.true_log_return, actual, rtol=1e-12, atol=1e-12)
    )
    checks["actual_close_matches_snapshot"] = bool(
        np.allclose(
            predictions.true_close, index.close.iloc[targets].to_numpy(), rtol=1e-12, atol=1e-12
        )
    )
    checks["forecast_price_inverse"] = bool(
        np.allclose(
            np.log(predictions.predicted_close.to_numpy() / index.close.iloc[origins].to_numpy()),
            predictions.point_prediction,
            rtol=1e-10,
            atol=1e-12,
        )
    )
    coverage = []
    for horizon in config["horizons"]:
        expected = calendar[
            (calendar >= config["oos_start"])
            & (
                pd.Series(calendar, index=calendar).shift(-horizon)
                <= pd.Timestamp(config["oos_end"])
            )
        ]
        for model in manifest["model_ids"]:
            part = predictions[(predictions.model_id == model) & (predictions.horizon == horizon)]
            dates = pd.DatetimeIndex(part.origin_date).sort_values()
            coverage.append(
                {
                    "model_id": model,
                    "horizon": horizon,
                    "observed": len(part),
                    "expected": len(expected),
                }
            )
            checks[f"common_sample:{model}:h{horizon}"] = dates.equals(expected)
    quantiles = predictions.dropna(subset=["q10", "q50", "q90"])
    checks["median_matches_q50"] = bool(
        np.allclose(
            quantiles.point_prediction.to_numpy(dtype=float),
            quantiles.q50.to_numpy(dtype=float),
            rtol=0,
            atol=1e-12,
        )
    )
    for model_id in manifest.get("model_lock", {}):
        part = predictions[predictions.model_id == model_id]
        checks[f"native_quantiles:{model_id}"] = bool(
            part[["q10", "q50", "q90"]].notna().all().all()
            and np.isfinite(part[["q10", "q50", "q90"]]).all().all()
        )
        checks[f"revision:{model_id}"] = bool(
            (part.model_revision == manifest["model_lock"][model_id]["revision"]).all()
        )
    trades = pd.read_csv(
        folder / "trades.csv", parse_dates=["signal_date", "entry_date", "exit_date"]
    )
    signal_positions = proxy.index.get_indexer(trades.signal_date)
    entry_positions = proxy.index.get_indexer(trades.entry_date)
    exit_positions = proxy.index.get_indexer(trades.exit_date)
    checks["next_open_execution"] = bool((entry_positions - signal_positions == 1).all())
    checks["holding_period"] = bool(
        (exit_positions - entry_positions == config["trading"]["horizon"]).all()
    )
    frozen = json.loads((folder / "frozen_protocol.json").read_text(encoding="utf-8"))
    for model_id, part in trades.groupby("model_id"):
        checks[f"nonoverlap:{model_id}"] = bool(
            (part.entry_date.iloc[1:].to_numpy() >= part.exit_date.iloc[:-1].to_numpy()).all()
        )
        if model_id == "buy_hold_spy":
            continue
        threshold = frozen["thresholds"][model_id]["threshold"]
        forecast = predictions[
            (predictions.model_id == model_id)
            & (predictions.horizon == config["trading"]["horizon"])
        ]
        points = forecast.set_index("origin_date").point_prediction.reindex(part.signal_date)
        checks[f"frozen_signal:{model_id}"] = bool(
            np.array_equal((points.to_numpy() > threshold).astype(int), part.position.to_numpy())
        )
    return {
        "run_id": manifest["run_id"],
        "audit_code_sha256": file_hash(Path(__file__)),
        "status": "passed" if all(checks.values()) else "failed",
        "checks": checks,
        "forecast_count": len(predictions),
        "coverage": coverage,
        "quantile_rows": len(quantiles),
        "quantile_crossings": int(
            ((quantiles.q10 > quantiles.q50) | (quantiles.q50 > quantiles.q90)).sum()
        ),
        "note": "Audit degli artefatti; non prova assenza di contaminazione nel pretraining.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    arguments = parser.parse_args()
    if Path(arguments.run_id).name != arguments.run_id:
        raise ValueError("run-id non valido")
    result = audit_run(Path("results") / arguments.run_id)
    write_json(Path("reports") / arguments.run_id / "integrity_audit.json", result)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result["status"] == "passed" else 1)
