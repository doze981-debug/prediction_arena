import json
import platform
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np
import pandas as pd

from .config import digest, file_hash, write_json
from .datasets import load_snapshot
from .evaluation import evaluate
from .features import build_features, mature_training, targets
from .models import BASELINES, CLASSICAL, estimator
from .trading import select_threshold, simulate


def code_hash():
    folder = Path(__file__).parent
    return digest({p.name: file_hash(p) for p in sorted(folder.glob("*.py"))})


def forecast_model(model_id, close, features, config, cutoff, start, end, *, adapter=None):
    rows = []
    daily_returns = np.log(close).diff()
    drift = daily_returns.expanding().mean()
    for horizon in config["horizons"]:
        target = targets(close, horizon)
        mask = (close.index >= start) & (close.index <= end) & target.true_log_return.notna()
        # Target dates must mature within the stage, not merely within the data snapshot.
        mask &= target.target_date <= pd.Timestamp(end)
        mask &= features.notna().all(axis=1)
        dates = close.index[mask]
        begin = time.perf_counter()
        artifact_hash = digest({"model": model_id, "cutoff": cutoff, "config": config["ml"]})
        if model_id in CLASSICAL:
            train_x, train_y = mature_training(features, target, cutoff)
            model = estimator(model_id, config)
            model.fit(train_x, train_y)
            prediction = model.predict(features.loc[dates])
            artifact_hash = digest(
                {
                    "spec": artifact_hash,
                    "train_dates": list(train_x.index),
                    "train_y": train_y.tolist(),
                    "x": train_x.to_numpy().tolist(),
                }
            )
        elif model_id == "random_walk":
            prediction = np.zeros(len(dates))
        elif model_id == "historical_drift":
            prediction = drift.loc[dates].to_numpy() * horizon
        else:
            if adapter is None:
                raise ValueError(f"Adapter assente: {model_id}")
            artifact_hash = digest(adapter.entry["files"])
            from .schema import ForecastRequest

            prediction = []
            quantile_rows = []
            for date in dates:
                request = ForecastRequest(
                    date,
                    horizon,
                    close.loc[:date],
                    config["context_length"],
                    "pending",
                    config["seed"],
                )
                result = adapter.predict(request)
                prediction.append(result.point_prediction)
                quantile_rows.append([result.q10, result.q50, result.q90])
        latency = (time.perf_counter() - begin) * 1000 / max(1, len(dates))
        for i, date in enumerate(dates):
            point = float(prediction[i])
            q = quantile_rows[i] if model_id not in BASELINES + CLASSICAL else [None] * 3
            if not np.isfinite(point):
                raise ValueError(f"Output non finito {model_id} {date}")
            rows.append(
                {
                    "model_id": model_id,
                    "origin_date": date,
                    "target_date": target.loc[date, "target_date"],
                    "horizon": horizon,
                    "point_prediction": point,
                    "true_log_return": target.loc[date, "true_log_return"],
                    "true_close": target.loc[date, "true_close"],
                    "predicted_close": float(close.loc[date] * np.exp(point)),
                    "q10": q[0],
                    "q50": q[1],
                    "q90": q[2],
                    "quantile_kind": "native_quantiles" if q[1] is not None else "unavailable",
                    "point_kind": "median" if q[1] is not None else "point_estimate",
                    "status": "ok",
                    "latency_ms": latency,
                    "model_artifact_hash": artifact_hash,
                    "model_revision": adapter.entry["revision"]
                    if adapter is not None
                    else "local_frozen_fit",
                    "fit_cutoff": cutoff,
                    "last_available_timestamp": date,
                    "peak_vram_mb": None,
                }
            )
    return pd.DataFrame(rows)


def run_benchmark(config, snapshot, stage="classical_ml", results=Path("results"), *, device="cpu"):
    index, proxy, data_meta = load_snapshot(snapshot)
    close = index.close
    features = build_features(close)
    models = [m for m in config["models"] if m in BASELINES]
    if "random_walk" not in models:
        models.insert(0, "random_walk")
    if stage in ["classical_ml", "all"]:
        models += [m for m in config["models"] if m in CLASSICAL]
    model_lock = {}
    if stage in ["foundation", "all"]:
        from .downloads import REGISTRY, verified_model

        for model_id in REGISTRY:
            _, entry = verified_model(model_id)
            model_lock[model_id] = entry
        models += list(REGISTRY)
    identity = {
        "config": config,
        "data_hash": data_meta["data_hash"],
        "code_hash": code_hash(),
        "models": models,
        "model_revisions": {k: v["revision"] for k, v in model_lock.items()},
        "stage": stage,
        "device": device,
        "dependency_lock_hash": file_hash(Path("uv.lock")) if Path("uv.lock").exists() else None,
    }
    run_id = f"{data_meta['data_kind']}-" + digest(identity)[:16]
    folder = results / run_id
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = folder / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("status") == "complete":
            print(f"Run già completo, nessuna sovrascrittura: {run_id}", flush=True)
            return folder
    manifest = {
        **identity,
        "run_id": run_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "data_kind": data_meta["data_kind"],
        "model_ids": models,
        "config_hash": digest(config),
        "feature_hash": digest(list(features.columns)),
        "environment": {
            "python": platform.python_version(),
            "platform": platform.platform(),
            "packages": {
                name: version(name) for name in ["numpy", "pandas", "scikit-learn", "yfinance"]
            },
        },
        "status": "running",
        "stage": stage,
        "pretraining_warning": "retrospective_test: foundation pretraining overlap unknown",
        "data_path": str(snapshot),
        "model_lock": model_lock,
    }
    write_json(manifest_path, manifest)
    validation_start = str((pd.Timestamp(config["development_end"]) + pd.Timedelta(days=1)).date())
    thresholds = {}
    validation_parts = []
    test_parts = []
    failures = []
    # Validation stage finishes and is persisted before any OOS forecasts are generated.
    for phase, cutoff, start, end in [
        ("validation", config["development_end"], validation_start, config["validation_end"]),
        ("test", config["validation_end"], config["oos_start"], config["oos_end"]),
    ]:
        for model_id in models:
            checkpoint = folder / f"{phase}_{model_id}.parquet"
            print(f"{phase}: {model_id}", flush=True)
            try:
                if phase == "test" and model_id not in thresholds:
                    raise ValueError("Modello escluso: validazione/soglia non disponibile")
                if checkpoint.exists():
                    part = pd.read_parquet(checkpoint)
                else:
                    adapter = None
                    if model_id in model_lock:
                        from .foundation import FoundationAdapter

                        adapter = FoundationAdapter(model_id, device=device)
                    try:
                        part = forecast_model(
                            model_id, close, features, config, cutoff, start, end, adapter=adapter
                        )
                    finally:
                        if adapter is not None:
                            adapter.close()
                    part["data_hash"] = data_meta["data_hash"]
                    part["config_hash"] = digest(config)
                    part["feature_hash"] = manifest["feature_hash"]
                    part["run_id"] = run_id
                    part.to_parquet(checkpoint.with_suffix(".tmp"), index=False)
                    checkpoint.with_suffix(".tmp").replace(checkpoint)
                if phase == "validation":
                    threshold, scores = select_threshold(
                        part[part.horizon == config["trading"]["horizon"]], proxy, config
                    )
                    thresholds[model_id] = {"threshold": threshold, "candidates": scores}
                    validation_parts.append(part)
                else:
                    test_parts.append(part)
            except Exception as exc:
                failures.append({"model_id": model_id, "stage": phase, "error": str(exc)})
                print(f"ESCLUSO {model_id}: {exc}", flush=True)
        if phase == "validation":
            write_json(
                folder / "frozen_protocol.json",
                {
                    "frozen_at": datetime.now(timezone.utc).isoformat(),
                    "identity": identity,
                    "thresholds": thresholds,
                    "selection_period": [validation_start, config["validation_end"]],
                    "hyperparameters": "preregistered defaults; no OOS tuning",
                },
            )
            if validation_parts:
                pd.concat(validation_parts, ignore_index=True).to_parquet(
                    folder / "validation_predictions.parquet", index=False
                )
    pd.DataFrame(failures, columns=["model_id", "stage", "error"]).to_csv(
        folder / "model_failures.csv", index=False
    )
    if not test_parts:
        manifest["status"] = "failed"
        write_json(manifest_path, manifest)
        raise RuntimeError(f"Nessun modello valutabile. Consultare {folder / 'model_failures.csv'}")
    predictions = pd.concat(test_parts, ignore_index=True)
    predictions.to_parquet(folder / "predictions.parquet", index=False)
    expected = {
        h: int(
            (
                (close.index >= config["oos_start"])
                & (targets(close, h).target_date <= pd.Timestamp(config["oos_end"]))
                & features.notna().all(axis=1)
            ).sum()
        )
        for h in config["horizons"]
    }
    # Failed entrants remain in requested_models, explicitly excluded from the eligible arena.
    eligible_models = list(predictions.model_id.unique())
    point, yearly, probabilistic, pairwise = evaluate(
        predictions, config, expected, eligible_models
    )
    for name, frame in [
        ("point_metrics", point),
        ("yearly_metrics", yearly),
        ("probabilistic_metrics", probabilistic),
        ("pairwise_comparisons", pairwise),
    ]:
        frame.to_csv(folder / f"{name}.csv", index=False)
    baseline_rows, _, _, _ = evaluate(
        predictions[predictions.model_id == "random_walk"], config, expected, ["random_walk"]
    )
    baseline_rows["evaluation_scope"] = "full_baseline_sample"
    baseline_rows.to_csv(folder / "baseline_reference.csv", index=False)
    trading_metrics, equity_parts, trade_parts = [], [], []
    for model_id in eligible_models + ["buy_hold_spy"]:
        buy_hold = model_id == "buy_hold_spy"
        threshold = 0.0 if buy_hold else thresholds[model_id]["threshold"]
        part = predictions[
            (predictions.model_id == model_id)
            & (predictions.horizon == config["trading"]["horizon"])
        ]
        try:
            metrics, equity, trades = simulate(
                part,
                proxy,
                config["trading"],
                threshold,
                config["oos_start"],
                config["oos_end"],
                buy_hold=buy_hold,
            )
            trading_metrics.append({"model_id": model_id, **metrics})
            equity["model_id"], trades["model_id"] = model_id, model_id
            equity_parts.append(equity)
            trade_parts.append(trades)
        except ValueError as exc:
            failures.append({"model_id": model_id, "stage": "trading", "error": str(exc)})
    pd.DataFrame(trading_metrics).to_csv(folder / "trading_metrics.csv", index=False)
    if equity_parts:
        pd.concat(equity_parts, ignore_index=True).to_parquet(
            folder / "equity.parquet", index=False
        )
        pd.concat(trade_parts, ignore_index=True).to_csv(folder / "trades.csv", index=False)
    pd.DataFrame(failures, columns=["model_id", "stage", "error"]).to_csv(
        folder / "model_failures.csv", index=False
    )
    predictions.groupby("model_id").agg(
        forecasts=("point_prediction", "size"), mean_latency_ms=("latency_ms", "mean")
    ).to_csv(folder / "efficiency.csv")
    manifest["status"] = "complete"
    manifest["eligible_models"] = eligible_models
    manifest["excluded_models"] = [m for m in models if m not in eligible_models]
    manifest["coverage"] = dict(
        zip(point.model_id + ":h" + point.horizon.astype(str), point.coverage)
    )
    manifest["winner"] = winner(point, pairwise, config["primary_horizon"], data_meta["data_kind"])
    write_json(manifest_path, manifest)
    from .report import build_report

    build_report(folder)
    return folder


def winner(point, pairwise, horizon, data_kind):
    if data_kind == "synthetic":
        return {"status": "synthetic_no_conclusion", "model_id": None}
    selected = point[point.horizon == horizon].sort_values("mae")
    if selected.empty:
        return {"status": "insufficient_evidence", "model_id": None}
    best = selected.iloc[0].model_id
    comparisons = pairwise[
        (pairwise.horizon == horizon) & ((pairwise.left == best) | (pairwise.right == best))
    ]
    wins = ((comparisons.left == best) & (comparisons.evidence == "left_better")) | (
        (comparisons.right == best) & (comparisons.evidence == "right_better")
    )
    conclusive = len(comparisons) > 0 and bool(wins.all())
    return {
        "status": "supported_winner" if conclusive else "insufficient_evidence",
        "model_id": best if conclusive else None,
        "best_observed": best,
        "scope": "eligible entrants on S&P500 daily, primary horizon only",
    }
