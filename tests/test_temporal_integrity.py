import numpy as np
import pandas as pd
import pytest

from mdq_benchmark.config import load_config
from mdq_benchmark.features import build_features, mature_training, targets
from mdq_benchmark.runner import forecast_model
from mdq_benchmark.schema import ForecastRequest


@pytest.fixture
def close():
    dates = pd.bdate_range("2010-01-01", "2021-12-31")
    rng = np.random.default_rng(21)
    return pd.Series(100 * np.exp(np.cumsum(rng.normal(0.0001, 0.01, len(dates)))), index=dates)


@pytest.mark.parametrize("horizon", [1, 5, 10])
def test_alignment_and_maturity(close, horizon):
    target = targets(close, horizon)
    i = 200
    assert target.target_date.iloc[i] == close.index[i + horizon]
    assert target.true_log_return.iloc[i] == pytest.approx(
        np.log(close.iloc[i + horizon] / close.iloc[i])
    )
    assert target.true_log_return.tail(horizon).isna().all()
    features = build_features(close)
    train_x, _ = mature_training(features, target, "2019-12-31")
    assert target.loc[train_x.index, "target_date"].max() <= pd.Timestamp("2019-12-31")
    assert len(features.loc[:"2019-12-31"].dropna()) - len(train_x) == horizon


def test_asof_features_and_ridge_ignore_future(close):
    cutoff = pd.Timestamp("2020-06-01")
    changed = close.copy()
    changed.loc[changed.index > cutoff] *= 7
    before, after = build_features(close), build_features(changed)
    pd.testing.assert_frame_equal(before.loc[:cutoff], after.loc[:cutoff])
    config = load_config()
    left = forecast_model(
        "ridge", close, before, config, "2019-12-31", str(cutoff.date()), "2020-07-01"
    )
    right = forecast_model(
        "ridge", changed, after, config, "2019-12-31", str(cutoff.date()), "2020-07-01"
    )
    a = left[left.origin_date == cutoff].point_prediction.to_numpy()
    b = right[right.origin_date == cutoff].point_prediction.to_numpy()
    np.testing.assert_array_equal(a, b)


def test_request_rejects_future(close):
    with pytest.raises(ValueError, match="futuri"):
        ForecastRequest(close.index[100], 5, close.iloc[:102], 512, "test")


def test_fit_never_sees_future_labels(close):
    features = build_features(close)
    target = targets(close, 10)
    x, y = mature_training(features, target, "2017-12-31")
    changed = target.copy()
    changed.loc[changed.target_date > pd.Timestamp("2017-12-31"), "true_log_return"] = 9999
    other_x, other_y = mature_training(features, changed, "2017-12-31")
    pd.testing.assert_frame_equal(x, other_x)
    pd.testing.assert_series_equal(y, other_y)
