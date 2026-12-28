import numpy as np
import pandas as pd
import pytest

from scripts.verify_robustness import bootstrap_means, period_rankings


@pytest.mark.parametrize("block", [1, 3, 7, 15])
def test_batched_bootstrap_matches_explicit_circular_resampling(block):
    values = np.arange(21, dtype=float).reshape(7, 3) / 10
    effective_block = min(block, len(values))
    count = int(np.ceil(len(values) / effective_block))
    rng = np.random.default_rng(42)
    explicit = []
    for _ in range(257):
        starts = rng.integers(0, len(values), count)
        indices = ((starts[:, None] + np.arange(effective_block)) % len(values)).ravel()
        explicit.append(values[indices[: len(values)]].mean(axis=0))
    actual = bootstrap_means(values, block=block, samples=257, seed=42)
    np.testing.assert_allclose(actual, explicit, atol=1e-12)


def test_period_rankings_reports_every_year_and_preserves_changes_of_leader():
    dates = pd.to_datetime([f"{year}-06-01" for year in range(2020, 2027)])
    losses = pd.DataFrame(
        {"random_walk": [2] * 7, "a": [0.1] * 3 + [1] * 4, "b": [1] * 3 + [0.1] * 4},
        index=dates,
    )
    periods = period_rankings(losses)
    assert periods.period.nunique() == 9
    winners = periods[periods["rank"] == 1].set_index("period").model_id
    assert winners["2020-2022"] == "a"
    assert winners["2023-2026"] == "b"
