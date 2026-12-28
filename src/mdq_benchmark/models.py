import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .schema import ForecastRequest, ForecastResult

BASELINES = ["random_walk", "historical_drift"]
CLASSICAL = ["ridge", "random_forest", "xgboost", "lightgbm"]


class BaselineAdapter:
    def __init__(self, model_id):
        if model_id not in BASELINES:
            raise ValueError(model_id)
        self.model_id = model_id

    def predict(self, request: ForecastRequest) -> ForecastResult:
        prediction = (
            0.0
            if self.model_id == "random_walk"
            else float(np.log(request.history).diff().dropna().mean() * request.horizon)
        )
        return ForecastResult(point_prediction=prediction)


def estimator(model_id, config):
    if model_id == "ridge":
        return make_pipeline(StandardScaler(), Ridge(alpha=config["ml"]["ridge_alpha"]))
    if model_id == "random_forest":
        return RandomForestRegressor(
            n_estimators=config["ml"]["trees"],
            max_depth=5,
            min_samples_leaf=20,
            random_state=config["seed"],
            n_jobs=2,
        )
    if model_id == "xgboost":
        from xgboost import XGBRegressor

        return XGBRegressor(
            n_estimators=config["ml"]["trees"],
            max_depth=3,
            learning_rate=0.03,
            subsample=1,
            random_state=config["seed"],
            n_jobs=2,
        )
    if model_id == "lightgbm":
        from lightgbm import LGBMRegressor

        return LGBMRegressor(
            n_estimators=config["ml"]["trees"],
            max_depth=3,
            num_leaves=7,
            learning_rate=0.03,
            random_state=config["seed"],
            n_jobs=2,
            verbosity=-1,
        )
    raise ValueError(f"Modello sconosciuto: {model_id}")
