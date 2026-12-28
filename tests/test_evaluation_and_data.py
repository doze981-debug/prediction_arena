import numpy as np
import pandas as pd
import pytest

from mdq_benchmark.config import load_config
from mdq_benchmark.datasets import audit_frame, load_snapshot, synthetic_data
from mdq_benchmark.evaluation import block_ci, evaluate
from mdq_benchmark.runner import run_benchmark


def test_calendar_missing_session_rejected():
    dates = pd.to_datetime(["2020-01-02", "2020-01-06"])
    frame = pd.DataFrame({"open": [1, 2], "close": [1, 2]}, index=dates)
    with pytest.raises(ValueError, match="mancanti"):
        audit_frame(frame)


def test_snapshot_tampering_rejected(tmp_path):
    config = load_config()
    folder = synthetic_data(config, tmp_path)
    with (folder / "index.parquet").open("ab") as stream:
        stream.write(b"tampered")
    with pytest.raises(ValueError, match="alterato"):
        load_snapshot(folder)


def test_bootstrap_direction_and_determinism():
    args = {"samples": 100, "block": 10, "seed": 42}
    assert block_ci(np.ones(100), **args) == (1.0, 1.0)
    assert block_ci(np.arange(100), **args) == block_ci(np.arange(100), **args)


def test_common_sample_and_quantile_scores():
    config = load_config()
    config["horizons"] = [5]
    config["evaluation"]["bootstrap_samples"] = 30
    dates = pd.bdate_range("2020-01-01", periods=110)
    rows = []
    for model in ["random_walk", "test_model"]:
        for date in dates:
            rows.append(
                {
                    "model_id": model,
                    "origin_date": date,
                    "horizon": 5,
                    "point_prediction": 0 if model == "random_walk" else 0.01,
                    "true_log_return": 0.01,
                    "q10": None if model == "random_walk" else -0.02,
                    "q50": None if model == "random_walk" else 0.01,
                    "q90": None if model == "random_walk" else 0.03,
                }
            )
    point, _, probabilistic, _ = evaluate(
        pd.DataFrame(rows), config, {5: 110}, ["random_walk", "test_model"]
    )
    assert set(probabilistic.model_id) == {"test_model"}
    assert probabilistic.iloc[0].coverage_80 == 1
    assert point[point.model_id == "test_model"].iloc[0].mae_skill == 1


def test_end_to_end_synthetic_is_never_financial_evidence(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    config = load_config(
        __import__("pathlib").Path(__file__).resolve().parents[1] / "configs/experiment.yaml"
    )
    config["models"] = ["random_walk", "historical_drift", "ridge"]
    config["evaluation"]["bootstrap_samples"] = 20
    folder = synthetic_data(config, tmp_path / "data")
    run = run_benchmark(config, folder, results=tmp_path / "results")
    import json

    manifest = json.loads((run / "manifest.json").read_text())
    assert manifest["status"] == "complete"
    assert manifest["winner"]["status"] == "synthetic_no_conclusion"
    assert pd.read_csv(run / "model_failures.csv").empty
    forecasts = pd.read_parquet(run / "predictions.parquet")
    assert forecasts.origin_date.min() >= pd.Timestamp("2020-01-01")
    assert forecasts.target_date.max() <= pd.Timestamp(config["oos_end"])
    assert (forecasts.last_available_timestamp == forecasts.origin_date).all()
