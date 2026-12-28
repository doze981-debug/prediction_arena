import numpy as np
import pandas as pd
import pytest

from mdq_benchmark.trading import select_threshold, simulate


def fixture_data():
    dates = pd.bdate_range("2020-01-01", periods=22)
    proxy = pd.DataFrame(
        {"open": np.arange(100.0, 122), "close": np.arange(500.0, 522)}, index=dates
    )
    forecasts = pd.DataFrame({"origin_date": dates, "point_prediction": 1.0})
    settings = {
        "horizon": 5,
        "initial_capital": 10000.0,
        "commission_bps": 1,
        "slippage_bps": 2,
        "cash_annual_rate": 0,
    }
    return dates, proxy, forecasts, settings


def test_next_open_execution_and_buyhold_match():
    dates, proxy, forecasts, settings = fixture_data()
    metrics, curve, trades = simulate(
        forecasts, proxy, settings, 0.0, str(dates[0]), str(dates[-1])
    )
    assert trades.iloc[0].signal_date == dates[0]
    assert trades.iloc[0].entry_date == dates[1]
    assert trades.iloc[0].exit_date == dates[6]
    assert (trades.entry_date.iloc[1:].to_numpy() == trades.exit_date.iloc[:-1].to_numpy()).all()
    expected = 10000 * (1 - 0.0003) ** 2 * (proxy.open.iloc[21] / proxy.open.iloc[1])
    assert curve.equity.iloc[-1] == pytest.approx(expected)
    assert metrics["turnover"] == 2
    assert metrics["trade_count"] == 1
    buyhold, _, _ = simulate(
        forecasts.iloc[:0], proxy, settings, 0, str(dates[0]), str(dates[-1]), buy_hold=True
    )
    assert metrics["total_return"] == buyhold["total_return"]


def test_cash_and_missing_signal():
    dates, proxy, forecasts, settings = fixture_data()
    forecasts.point_prediction = -1.0
    metrics, _, _ = simulate(forecasts, proxy, settings, 0, str(dates[0]), str(dates[-1]))
    assert metrics["total_return"] == 0
    assert metrics["cost_paid"] == 0
    with pytest.raises(ValueError, match="mancante"):
        simulate(forecasts.iloc[1:], proxy, settings, 0, str(dates[0]), str(dates[-1]))


def test_threshold_selection_never_uses_test():
    dates, proxy, forecasts, settings = fixture_data()
    # Treat the fixture's first half as validation, and modify only the later test part.
    config = {
        "development_end": "2019-12-31",
        "validation_end": str(dates[11].date()),
        "trading": {**settings, "threshold_candidates": [0, 2]},
    }
    first = select_threshold(forecasts, proxy, config)
    changed = proxy.copy()
    changed.loc[dates[12] :, "open"] *= 10
    second = select_threshold(forecasts, changed, config)
    assert first == second


def test_costs_reduce_equity_and_drawdown_includes_initial_fee():
    dates, proxy, forecasts, settings = fixture_data()
    charged, curve, _ = simulate(forecasts, proxy, settings, 0, str(dates[0]), str(dates[-1]))
    free, _, _ = simulate(
        forecasts,
        proxy,
        {**settings, "commission_bps": 0, "slippage_bps": 0},
        0,
        str(dates[0]),
        str(dates[-1]),
    )
    assert charged["total_return"] < free["total_return"]
    assert curve.drawdown.min() < 0
