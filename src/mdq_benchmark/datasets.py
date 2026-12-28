from datetime import datetime, timezone
from pathlib import Path

import exchange_calendars as xcals
import numpy as np
import pandas as pd

from .config import digest, file_hash, write_json


def audit_frame(frame: pd.DataFrame, *, check_calendar=True) -> dict:
    if frame.empty or not isinstance(frame.index, pd.DatetimeIndex):
        raise ValueError("Dataset vuoto o indice temporale non valido")
    if frame.index.has_duplicates or not frame.index.is_monotonic_increasing:
        raise ValueError("Date duplicate o non crescenti")
    if frame.index.tz is not None or not frame.index.equals(frame.index.normalize()):
        raise ValueError("Usare date di seduta locali senza componente oraria")
    for col in ["open", "close"]:
        if col not in frame or not np.isfinite(frame[col]).all() or (frame[col] <= 0).any():
            raise ValueError(f"Prezzi {col} mancanti, non finiti o non positivi")
    if check_calendar:
        calendar = xcals.get_calendar("XNYS", start=frame.index.min(), end=frame.index.max())
        expected = calendar.sessions_in_range(frame.index.min(), frame.index.max()).tz_localize(
            None
        )
        missing = expected.difference(frame.index)
        extra = frame.index.difference(expected)
        if len(missing) or len(extra):
            raise ValueError(
                f"Calendario XNYS: sedute mancanti={list(missing)}, extra={list(extra)}"
            )
    returns = np.log(frame.close).diff()
    return {
        "rows": len(frame),
        "first": str(frame.index.min().date()),
        "last": str(frame.index.max().date()),
        "outliers_abs_log_return_gt_20pct": int((returns.abs() > 0.2).sum()),
    }


def canonical(raw: pd.DataFrame, *, adjusted: bool) -> pd.DataFrame:
    raw = raw.copy()
    if isinstance(raw.columns, pd.MultiIndex):
        raw.columns = raw.columns.get_level_values(0)
    raw.index = pd.DatetimeIndex(raw.index).tz_localize(None).normalize()
    raw.columns = [str(c).lower().replace(" ", "_") for c in raw.columns]
    factor = raw["adj_close"] / raw["close"] if adjusted else 1.0
    result = pd.DataFrame({"open": raw["open"] * factor, "close": raw["close"] * factor})
    audit_frame(result)
    return result


def fetch_data(config: dict, root=Path("data")) -> Path:
    import yfinance as yf

    if pd.Timestamp(config["oos_end"]).date() >= datetime.now(timezone.utc).date():
        raise ValueError("Lo snapshot deve terminare prima della giornata corrente")
    extracted = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    snapshot = root / "raw" / extracted
    snapshot.mkdir(parents=True, exist_ok=False)
    frames = {}
    metadata = {
        "provider": "yfinance",
        "provider_version": yf.__version__,
        "extracted_at": extracted,
        "data_kind": "real",
        "instruments": {},
    }
    for name, symbol, adjusted in [
        ("index", config["symbol"], False),
        ("proxy", config["proxy"], True),
    ]:
        raw = yf.download(
            symbol,
            start=config["start_date"],
            end=str((pd.Timestamp(config["oos_end"]) + pd.Timedelta(days=1)).date()),
            auto_adjust=False,
            actions=True,
            progress=False,
            threads=False,
        )
        raw_path = snapshot / f"{name}.parquet"
        raw.to_parquet(raw_path)
        frames[name] = canonical(raw, adjusted=adjusted)
        metadata["instruments"][name] = {
            "symbol": symbol,
            "adjustment": "back_adjusted_total_return_proxy" if adjusted else "price_only",
            "raw_hash": file_hash(raw_path),
            "audit": audit_frame(frames[name]),
        }
    if not frames["index"].index.equals(frames["proxy"].index):
        raise ValueError("Indice e proxy hanno calendari diversi: correggere i dati alla fonte")
    metadata["data_hash"] = digest(metadata)
    processed = root / "processed" / metadata["data_hash"][:16]
    processed.mkdir(parents=True, exist_ok=False)
    for name, frame in frames.items():
        frame.to_parquet(processed / f"{name}.parquet")
    metadata["canonical_hashes"] = {
        name: file_hash(processed / f"{name}.parquet") for name in frames
    }
    write_json(processed / "metadata.json", metadata)
    write_json(root / "current.json", {"path": processed.as_posix()})
    return processed


def synthetic_data(config: dict, root=Path("data")) -> Path:
    """Deterministic integration fixture. Never used as market evidence."""
    calendar = xcals.get_calendar(
        "XNYS",
        start=pd.Timestamp(config["start_date"]) - pd.Timedelta(days=10),
        end=pd.Timestamp(config["oos_end"]) + pd.Timedelta(days=10),
    )
    dates = calendar.sessions_in_range(config["start_date"], config["oos_end"]).tz_localize(None)
    rng = np.random.default_rng(config["seed"])
    returns = rng.normal(0.0002, 0.012, len(dates))
    close = 100 * np.exp(np.cumsum(returns))
    opens = np.r_[close[0], close[:-1]] * np.exp(rng.normal(0, 0.003, len(dates)))
    frame = pd.DataFrame({"open": opens, "close": close}, index=dates)
    data_hash = digest({"kind": "synthetic", "seed": config["seed"], "dates": list(dates)})
    folder = root / "synthetic" / data_hash[:16]
    folder.mkdir(parents=True, exist_ok=True)
    for name in ["index", "proxy"]:
        frame.to_parquet(folder / f"{name}.parquet")
    write_json(
        folder / "metadata.json",
        {
            "data_kind": "synthetic",
            "data_hash": data_hash,
            "warning": "DATI SINTETICI: nessuna conclusione finanziaria",
            "canonical_hashes": {n: file_hash(folder / f"{n}.parquet") for n in ["index", "proxy"]},
        },
    )
    return folder


def load_snapshot(folder: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    import json

    metadata = json.loads((folder / "metadata.json").read_text(encoding="utf-8"))
    for name, expected in metadata["canonical_hashes"].items():
        if file_hash(folder / f"{name}.parquet") != expected:
            raise ValueError(f"Snapshot alterato: {name}")
    index, proxy = [pd.read_parquet(folder / f"{n}.parquet") for n in ["index", "proxy"]]
    audit_frame(index)
    audit_frame(proxy)
    if not index.index.equals(proxy.index):
        raise ValueError("Sedute indice/proxy non allineate")
    return index, proxy, metadata
