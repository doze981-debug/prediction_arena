from dataclasses import dataclass
from typing import Protocol

import pandas as pd


@dataclass(frozen=True)
class ForecastRequest:
    origin_date: pd.Timestamp
    horizon: int
    history: pd.Series
    context_length: int
    run_id: str
    seed: int = 42
    target_kind: str = "cumulative_log_return"
    frequency: str = "1d"

    def __post_init__(self):
        if self.horizon < 1 or self.history.empty:
            raise ValueError("Richiesta forecast non valida")
        if self.history.index.max() > self.origin_date:
            raise ValueError("La history contiene dati futuri")


@dataclass(frozen=True)
class ForecastResult:
    point_prediction: float
    q10: float | None = None
    q50: float | None = None
    q90: float | None = None
    quantile_kind: str = "unavailable"


class ForecastAdapter(Protocol):
    model_id: str
    def predict(self, request: ForecastRequest) -> ForecastResult: ...
