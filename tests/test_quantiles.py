import numpy as np
import pytest

from mdq_benchmark.foundation import log_quantiles_to_result


def test_log_close_quantiles_are_cumulative_returns_not_daily_sums():
    result = log_quantiles_to_result(np.log([90, 100, 120]), 100)
    assert result.q10 == pytest.approx(np.log(0.9))
    assert result.q50 == 0
    assert result.q90 == pytest.approx(np.log(1.2))
    assert result.point_prediction == result.q50


def test_quantile_crossing_is_preserved_for_audit():
    result = log_quantiles_to_result(np.log([120, 100, 90]), 100)
    assert result.q10 > result.q90


def test_invalid_quantiles_rejected():
    with pytest.raises(ValueError):
        log_quantiles_to_result([1, np.nan, 2], 100)
