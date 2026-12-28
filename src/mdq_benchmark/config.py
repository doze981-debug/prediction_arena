import hashlib
import json
import os
from pathlib import Path

import yaml


def model_root() -> Path:
    return Path(
        os.environ.get(
            "MDQB_MODEL_DIR", "D:/modelli-llm/prediction-arena" if os.name == "nt" else "/models"
        )
    )


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, default=str).encode()).hexdigest()


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def load_config(path="configs/experiment.yaml") -> dict:
    config = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    if not (
        config["start_date"]
        < config["development_end"]
        < config["validation_end"]
        < config["oos_start"]
        <= config["oos_end"]
    ):
        raise ValueError("Split temporali non validi o sovrapposti")
    if any(h < 1 for h in config["horizons"]):
        raise ValueError("Gli orizzonti devono essere positivi")
    trading = config["trading"]
    if trading["horizon"] not in config["horizons"]:
        raise ValueError("Orizzonte trading assente dai forecast")
    if trading["commission_bps"] < 0 or trading["slippage_bps"] < 0:
        raise ValueError("Costi negativi non ammessi")
    if trading["initial_capital"] <= 0:
        raise ValueError("Capitale iniziale non valido")
    return config


def write_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(value, indent=2, default=str, allow_nan=False), encoding="utf-8"
    )
    temporary.replace(path)
