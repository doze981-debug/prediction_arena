import gc

import numpy as np

from .downloads import verified_model
from .schema import ForecastRequest, ForecastResult


def as_numpy(value):
    return value.detach().cpu().numpy() if hasattr(value, "detach") else np.asarray(value)


def log_quantiles_to_result(quantiles, last_close):
    converted = np.asarray(quantiles, dtype=float) - np.log(float(last_close))
    if converted.shape != (3,) or not np.isfinite(converted).all() or last_close <= 0:
        raise ValueError("Quantili o close non validi")
    return ForecastResult(
        point_prediction=float(converted[1]),
        q10=float(converted[0]),
        q50=float(converted[1]),
        q90=float(converted[2]),
        quantile_kind="native_quantiles",
    )


class FoundationAdapter:
    """Univariate log-close forecasting; no remote Python code from model repositories."""

    def __init__(self, model_id, device="cpu"):
        import torch

        self.model_id = model_id
        self.device = device
        self.path, self.entry = verified_model(model_id)
        if device == "cuda":
            if not torch.cuda.is_available():
                raise RuntimeError("CUDA non disponibile")
            free, _ = torch.cuda.mem_get_info()
            if free < 2 * 1024**3:
                raise RuntimeError("Meno di 2 GB VRAM liberi; liberare GPU o usare --device cpu")
        if model_id.startswith("timestral"):
            from timestral import TimestralForecaster

            self.model = TimestralForecaster.from_pretrained(str(self.path), device=device)
        elif model_id == "chronos_2":
            from chronos import Chronos2Pipeline

            self.model = Chronos2Pipeline.from_pretrained(
                str(self.path), device_map=device, torch_dtype=torch.float32
            )
        elif model_id == "timesfm_3":
            from timesfm3 import ModelConfig, TimesFM3Evaluator

            self.model = TimesFM3Evaluator(
                ModelConfig(checkpoint_path=str(self.path), per_core_batch_size=1, device=device)
            )
        else:
            raise ValueError(model_id)

    def predict(self, request: ForecastRequest) -> ForecastResult:
        import torch

        context = np.log(request.history.iloc[-request.context_length :].to_numpy()).astype(
            "float32"
        )
        with torch.inference_mode():
            if self.model_id.startswith("timestral"):
                output = self.model.forecast(context, prediction_length=request.horizon)
                quantiles = [
                    float(as_numpy(output.quantile(q)).reshape(-1)[-1]) for q in [0.1, 0.5, 0.9]
                ]
            elif self.model_id == "chronos_2":
                levels = [0.1, 0.5, 0.9]
                if not set(levels).issubset(self.model.quantiles):
                    raise ValueError("Quantili richiesti non nativi: interpolazione vietata")
                output, _ = self.model.predict_quantiles(
                    [context.reshape(1, -1)],
                    prediction_length=request.horizon,
                    quantile_levels=levels,
                    context_length=request.context_length,
                    batch_size=1,
                )
                q = as_numpy(output[0])
                if q.shape != (1, request.horizon, 3):
                    raise ValueError(f"Chronos quantile shape inattesa: {q.shape}")
                quantiles = q[0, -1].tolist()
            else:
                output = list(
                    self.model.predict_batch(
                        [context],
                        horizon=request.horizon,
                        return_quantiles=True,
                        use_symmetric_averaging=False,
                        sort_quantiles=False,
                        make_positive=False,
                    )
                )[0]
                q = as_numpy(output.quantiles)
                if q.shape != (request.horizon, 9):
                    raise ValueError(f"TimesFM3 quantile shape inattesa: {q.shape}")
                quantiles = [float(q[-1, i]) for i in [0, 4, 8]]
        return log_quantiles_to_result(quantiles, request.history.iloc[-1])

    def close(self):
        import torch

        del self.model
        gc.collect()
        if self.device == "cuda":
            torch.cuda.empty_cache()
