import argparse
import json
import sys
from pathlib import Path

from .config import load_config, write_json


def parser():
    cli = argparse.ArgumentParser(description="Prediction Arena · forecasting e trading simulato")
    cli.add_argument("--config", default="configs/experiment.yaml")
    commands = cli.add_subparsers(dest="command", required=True)
    data = commands.add_parser("data").add_subparsers(dest="action", required=True)
    data.add_parser("fetch")
    audit = data.add_parser("audit")
    audit.add_argument("--path", type=Path)
    models = commands.add_parser("models").add_subparsers(dest="action", required=True)
    download = models.add_parser("download")
    download.add_argument("--all", action="store_true")
    download.add_argument("--model")
    download.add_argument(
        "--refresh", action="store_true", help="Nuovo pin esplicito alla revisione corrente"
    )
    smoke = models.add_parser("smoke")
    smoke.add_argument("--model", required=True)
    smoke.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    commands.add_parser("demo", help="Verifica software con dati sintetici chiaramente etichettati")
    run = commands.add_parser("run")
    run.add_argument(
        "--stage",
        choices=["baselines", "classical_ml", "foundation", "all"],
        default="classical_ml",
    )
    run.add_argument("--data-path", type=Path)
    run.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    report = commands.add_parser("report")
    report.add_argument("--run-id", required=True)
    notebooks = commands.add_parser("notebooks").add_subparsers(dest="action", required=True)
    notebook_audit = notebooks.add_parser("audit")
    notebook_audit.add_argument("--path", type=Path, default=Path("imports/user_ml/notebooks"))
    return cli


def current_snapshot():
    path = Path("data/current.json")
    if not path.exists():
        raise ValueError(
            "Dati assenti. Eseguire: mdqb data fetch; oppure mdqb demo per la verifica sintetica"
        )
    return Path(json.loads(path.read_text(encoding="utf-8"))["path"])


def main(argv=None):
    args = parser().parse_args(argv)
    try:
        config = load_config(args.config)
        if args.command == "data":
            from .datasets import audit_frame, fetch_data, load_snapshot

            if args.action == "fetch":
                print(fetch_data(config))
            else:
                index, proxy, metadata = load_snapshot(args.path or current_snapshot())
                print(
                    json.dumps(
                        {
                            "index": audit_frame(index),
                            "proxy": audit_frame(proxy),
                            "data_kind": metadata["data_kind"],
                        },
                        indent=2,
                    )
                )
        elif args.command == "models":
            from .downloads import REGISTRY, download_models

            if args.action == "download":
                if not args.all and args.model not in REGISTRY:
                    raise ValueError("Specificare --all oppure --model " + "/".join(REGISTRY))
                download_models(list(REGISTRY) if args.all else [args.model], refresh=args.refresh)
            else:
                smoke_model(args.model, args.device, config)
        elif args.command in ["run", "demo"]:
            from .datasets import synthetic_data
            from .runner import run_benchmark

            if args.command == "demo":
                demo_config = {**config, "models": ["random_walk", "historical_drift", "ridge"]}
                folder = run_benchmark(demo_config, synthetic_data(demo_config))
            else:
                folder = run_benchmark(
                    config, args.data_path or current_snapshot(), args.stage, device=args.device
                )
            print(f"Run completato: {folder}")
        elif args.command == "report":
            from .report import build_report

            if Path(args.run_id).name != args.run_id:
                raise ValueError("run-id non valido")
            print(build_report(Path("results") / args.run_id))
        elif args.command == "notebooks":
            rows = []
            for path in sorted(args.path.glob("*.ipynb")):
                notebook = json.loads(path.read_text(encoding="utf-8"))
                cells = [
                    "".join(c.get("source", []))
                    for c in notebook.get("cells", [])
                    if c.get("cell_type") == "code"
                ]
                rows.append(
                    {
                        "file": str(path),
                        "code_cells": len(cells),
                        "executed": False,
                        "review_flags": [
                            token
                            for token in [
                                "pickle",
                                "joblib",
                                "fit(",
                                "shift(-",
                                "train_test_split",
                                "shuffle=True",
                            ]
                            if token in "\n".join(cells)
                        ],
                    }
                )
            write_json(
                Path("reports/notebook_audit.json"),
                {
                    "notebooks": rows,
                    "note": "Inventario statico; revisione semantica necessaria prima di integrare",
                },
            )
            print(json.dumps(rows, indent=2))
    except Exception as exc:
        print(f"ERRORE: {exc}", file=sys.stderr)
        return 1
    return 0


def smoke_model(model_id, device, config):
    import time

    import numpy as np
    import pandas as pd
    import torch

    from .foundation import FoundationAdapter
    from .schema import ForecastRequest

    torch.manual_seed(config["seed"])
    if device == "cuda":
        torch.cuda.reset_peak_memory_stats()
    adapter = FoundationAdapter(model_id, device=device)
    rows = []
    try:
        dates = pd.bdate_range("2018-01-01", periods=280)
        close = pd.Series(
            np.exp(5 + np.arange(280) * 0.001 + 0.01 * np.sin(np.arange(280))), index=dates
        )
        for origin in dates[-20:]:
            for horizon in config["horizons"]:
                request = ForecastRequest(origin, horizon, close.loc[:origin], 256, "smoke")
                begin = time.perf_counter()
                result = adapter.predict(request)
                if not np.isfinite(
                    np.array([result.q10, result.q50, result.q90], dtype=float)
                ).all():
                    raise ValueError("Smoke: quantili non validi")
                rows.append(
                    {
                        "origin_date": origin,
                        "horizon": horizon,
                        "q10": result.q10,
                        "q50": result.q50,
                        "q90": result.q90,
                        "latency_ms": (time.perf_counter() - begin) * 1000,
                    }
                )
        write_json(
            Path("reports") / f"smoke_{model_id}.json",
            {
                "model_id": model_id,
                "revision": adapter.entry["revision"],
                "device": device,
                "data_kind": "synthetic",
                "status": "passed",
                "torch_version": torch.__version__,
                "cuda_version": torch.version.cuda,
                "gpu": torch.cuda.get_device_name() if device == "cuda" else None,
                "peak_vram_mb": torch.cuda.max_memory_allocated() / 1024**2
                if device == "cuda"
                else None,
                "forecasts": rows,
            },
        )
        print(f"Smoke {model_id}: {len(rows)} forecast verificati, device={device}")
    finally:
        adapter.close()


if __name__ == "__main__":
    raise SystemExit(main())
