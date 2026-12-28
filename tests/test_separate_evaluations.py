import json
from pathlib import Path

import pandas as pd
import pytest

from mdq_benchmark.report import build_report
from mdq_benchmark.summaries import forecast_summary, trading_summary


def fixtures():
    point = pd.DataFrame(
        [
            {"model_id": "accurate_model", "horizon": 5, "mae": 0.01, "mae_skill": 0.5},
            {"model_id": "profitable_model", "horizon": 5, "mae": 0.02, "mae_skill": 0.0},
        ]
    )
    trading = pd.DataFrame(
        [
            {"model_id": "accurate_model", "total_return": 0.1},
            {"model_id": "profitable_model", "total_return": 0.5},
            {"model_id": "buy_hold_spy", "total_return": 0.6},
            {"model_id": "random_walk", "total_return": 0.0},
        ]
    ).assign(start="2020-01-02", end="2026-11-20", cagr=0.05, max_drawdown=-0.1)
    return point, trading


def test_forecast_and_trading_have_independent_leaders():
    point, trading = fixtures()
    verdict = {"status": "insufficient_evidence", "model_id": None}
    forecast = forecast_summary(point, 5, verdict)
    strategy = trading_summary(trading)
    assert forecast["best_observed"] == "accurate_model"
    assert forecast["winner"] is None
    assert strategy["best_observed"] == "profitable_model"
    assert strategy["excess_return"] == pytest.approx(-0.1)
    assert strategy["evidence"] == "descriptive_only"
    trading.loc[trading.model_id == "accurate_model", "total_return"] = 0.9
    assert forecast_summary(point, 5, verdict) == forecast
    changed_strategy = trading_summary(trading)
    point.loc[point.model_id == "profitable_model", "mae"] = 0.001
    # Forecast accuracy cannot alter the trading ranking already determined from returns.
    assert trading_summary(trading) == changed_strategy
    assert forecast_summary(point, 5, verdict)["best_observed"] == "profitable_model"
    assert changed_strategy["best_observed"] == "accurate_model"


def test_trading_cannot_rank_different_windows_or_synthetic_data():
    point, trading = fixtures()
    trading.loc[0, "start"] = "2021-01-01"
    assert trading_summary(trading)["evidence"] == "incomparable_periods"
    assert trading_summary(trading)["best_observed"] is None
    assert forecast_summary(point, 5, {}, synthetic=True)["best_observed"] is None
    assert trading_summary(fixtures()[1], synthetic=True)["best_observed"] is None


def test_report_keeps_scopes_and_statistical_review_separate(tmp_path: Path):
    point, trading = fixtures()
    folder = tmp_path / "results" / "test"
    folder.mkdir(parents=True)
    manifest = {
        "run_id": "test",
        "data_kind": "real",
        "config": {"primary_horizon": 5},
        "winner": {"status": "insufficient_evidence"},
        "excluded_models": [],
    }
    (folder / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    point.to_csv(folder / "point_metrics.csv", index=False)
    trading.to_csv(folder / "trading_metrics.csv", index=False)
    pd.DataFrame(
        {
            "model_id": ["accurate_model", "profitable_model"],
            "date": pd.to_datetime(["2020-01-02", "2020-01-02"]),
            "equity": [10000, 10000],
        }
    ).to_parquet(folder / "equity.parquet")
    destination = tmp_path / "reports" / "test"
    destination.mkdir(parents=True)
    review = {
        "winner": {"status": "insufficient_evidence"},
        "bootstrap_samples": 100000,
        "comparisons": [{"candidate": "accurate_model", "ci_low": -0.1, "ci_high": 0.1}],
    }
    (destination / "statistical_review.json").write_text(json.dumps(review), encoding="utf-8")
    build_report(folder, tmp_path / "reports")
    page = (destination / "benchmark_report.html").read_text(encoding="utf-8")
    prediction = page.split('<section id="prediction-quality">')[1].split("</section>")[0]
    trading_section = page.split('<section id="operational-trading">')[1].split("</section>")[0]
    assert "total_return" not in prediction
    assert "statistical-review-start" in prediction
    assert "100,000" in prediction
    assert "mae_skill" not in trading_section
    assert "total_return" in trading_section
    assert "Nessun vincitore predittivo" in page
    assert "profitable_model" in page
    assert json.loads((destination / "statistical_review.json").read_text()) == review
