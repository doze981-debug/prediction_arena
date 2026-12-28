import numpy as np
import pandas as pd


def block_ci(differences, *, samples=1000, block=20, seed=42, alpha=0.05):
    values = np.asarray(differences, dtype=float)
    if len(values) < 2:
        return float("nan"), float("nan")
    block = min(block, len(values))
    rng = np.random.default_rng(seed)
    means = np.empty(samples)
    for i in range(samples):
        starts = rng.integers(0, len(values), int(np.ceil(len(values) / block)))
        indices = ((starts[:, None] + np.arange(block)) % len(values)).ravel()[: len(values)]
        means[i] = values[indices].mean()
    return tuple(np.quantile(means, [alpha / 2, 1 - alpha / 2]))


def evaluate(predictions, config, expected_counts, model_ids):
    point, yearly, probabilistic, pairwise = [], [], [], []
    min_coverage = config["evaluation"]["min_coverage"]
    # Bonferroni covers all baseline and pairwise comparisons across all horizons.
    comparisons = max(1, len(config["horizons"]) * len(model_ids) * (len(model_ids) - 1) // 2)
    alpha = config["evaluation"]["family_alpha"] / comparisons
    for horizon in config["horizons"]:
        part = predictions[predictions.horizon == horizon]
        pivot = part.pivot(index="origin_date", columns="model_id", values="point_prediction")
        if not set(model_ids).issubset(pivot.columns):
            continue
        common = pivot[model_ids].dropna()
        actual = (
            part[part.model_id == "random_walk"]
            .set_index("origin_date")
            .true_log_return.reindex(common.index)
        )
        valid = actual.notna()
        common, actual = common.loc[valid], actual.loc[valid]
        if common.empty:
            continue
        baseline_loss = (common.random_walk - actual).abs()
        eligible = (
            len(common) >= config["evaluation"]["min_observations"]
            and len(common) / expected_counts[horizon] >= min_coverage
        )
        for model in model_ids:
            error = common[model] - actual
            loss = error.abs()
            low, high = block_ci(
                baseline_loss - loss,
                samples=config["evaluation"]["bootstrap_samples"],
                block=max(horizon, config["evaluation"]["block_length"]),
                seed=config["seed"],
                alpha=alpha,
            )
            mae = float(loss.mean())
            rmse = float(np.sqrt((error**2).mean()))
            row = {
                "model_id": model,
                "horizon": horizon,
                "n": len(common),
                "mae": mae,
                "rmse": rmse,
                "mae_skill": 1 - mae / baseline_loss.mean(),
                "rmse_skill": 1 - rmse / np.sqrt(((common.random_walk - actual) ** 2).mean()),
                "ci_low": low,
                "ci_high": high,
                "coverage": len(common) / expected_counts[horizon],
                "forecast_coverage": int(
                    part[part.model_id == model].point_prediction.notna().sum()
                )
                / expected_counts[horizon],
                "evidence": "baseline"
                if model == "random_walk"
                else (
                    "not_ranked"
                    if not eligible
                    else "better_than_baseline"
                    if low > 0
                    else "worse_than_baseline"
                    if high < 0
                    else "insufficient_evidence"
                ),
                "directional_accuracy": float((np.sign(common[model]) == np.sign(actual)).mean()),
                "bias": float(error.mean()),
                "ci_family_alpha": config["evaluation"]["family_alpha"],
            }
            point.append(row)
            for year in sorted(common.index.year.unique()):
                mask = common.index.year == year
                yearly.append(
                    {
                        "model_id": model,
                        "horizon": horizon,
                        "year": year,
                        "n": int(mask.sum()),
                        "mae": float(loss[mask].mean()),
                        "mae_skill": 1 - loss[mask].mean() / baseline_loss[mask].mean(),
                    }
                )
            quantiles = (
                part[part.model_id == model]
                .set_index("origin_date")
                .reindex(common.index)[["q10", "q50", "q90"]]
                .dropna()
            )
            if not quantiles.empty:
                truth = actual.reindex(quantiles.index).to_numpy()[:, None]
                q = quantiles.to_numpy(dtype=float)
                diff = truth - q
                levels = np.array([0.1, 0.5, 0.9])
                crossing = np.any(np.diff(q, axis=1) < 0, axis=1)
                width = q[:, 2] - q[:, 0]
                interval = width + 10 * np.maximum(q[:, 0] - truth[:, 0], 0)
                interval += 10 * np.maximum(truth[:, 0] - q[:, 2], 0)
                probabilistic.append(
                    {
                        "model_id": model,
                        "horizon": horizon,
                        "n": len(q),
                        "pinball_loss": float(
                            np.maximum(levels * diff, (levels - 1) * diff).mean()
                        ),
                        "coverage_80": float(
                            ((q[:, 0] <= truth[:, 0]) & (truth[:, 0] <= q[:, 2])).mean()
                        ),
                        "width": float(width.mean()),
                        "interval_score_80": float(interval.mean()),
                        "quantile_crossing_rate": float(crossing.mean()),
                        "quantile_sample_coverage": len(q) / len(common),
                    }
                )
        for i, left in enumerate(model_ids):
            for right in model_ids[i + 1 :]:
                low, high = block_ci(
                    (common[right] - actual).abs() - (common[left] - actual).abs(),
                    samples=config["evaluation"]["bootstrap_samples"],
                    block=max(horizon, config["evaluation"]["block_length"]),
                    seed=config["seed"],
                    alpha=alpha,
                )
                pairwise.append(
                    {
                        "horizon": horizon,
                        "left": left,
                        "right": right,
                        "ci_low": low,
                        "ci_high": high,
                        "evidence": "insufficient_evidence"
                        if not eligible
                        else "left_better"
                        if low > 0
                        else "right_better"
                        if high < 0
                        else "insufficient_evidence",
                    }
                )
    return tuple(pd.DataFrame(rows) for rows in [point, yearly, probabilistic, pairwise])
