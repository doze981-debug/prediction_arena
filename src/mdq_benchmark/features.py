import numpy as np
import pandas as pd


def build_features(close: pd.Series) -> pd.DataFrame:
    """Available after close t. All rolling windows end at t; no centered windows."""
    log_close = np.log(close)
    returns = log_close.diff()
    features = {}
    for lag in [1, 2, 5, 10, 20]:
        features[f"return_lag_{lag}"] = returns.shift(lag - 1)
    for window in [5, 20, 60]:
        features[f"vol_{window}"] = returns.rolling(window).std()
        features[f"momentum_{window}"] = log_close.diff(window)
    for window in [20, 60]:
        features[f"zscore_{window}"] = (
            log_close - log_close.rolling(window).mean()
        ) / log_close.rolling(window).std()
    features["drawdown_60"] = close / close.rolling(60).max() - 1
    return pd.DataFrame(features, index=close.index).replace([np.inf, -np.inf], np.nan)


def targets(close: pd.Series, horizon: int) -> pd.DataFrame:
    if horizon < 1:
        raise ValueError("horizon deve essere positivo")
    return pd.DataFrame(
        {
            "target_date": pd.Series(close.index, index=close.index).shift(-horizon),
            "true_log_return": np.log(close.shift(-horizon) / close),
            "true_close": close.shift(-horizon),
        }
    )


def mature_training(features, target, cutoff):
    cutoff = pd.Timestamp(cutoff)
    mask = (features.index <= cutoff) & (target.target_date <= cutoff)
    mask &= features.notna().all(axis=1) & target.true_log_return.notna()
    if mask.sum() < 50:
        raise ValueError("Training insufficiente dopo il purging")
    return features.loc[mask], target.loc[mask, "true_log_return"]
