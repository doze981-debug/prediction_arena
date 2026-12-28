"""Unlevered long/cash simulator, marked at adjusted opens, with explicit timing."""

import numpy as np
import pandas as pd


def simulate(
    forecasts: pd.DataFrame,
    proxy: pd.DataFrame,
    settings: dict,
    threshold: float,
    start: str,
    end: str,
    *,
    buy_hold=False,
):
    horizon = settings["horizon"]
    eligible = np.flatnonzero((proxy.index >= start) & (proxy.index <= end))
    if len(eligible) < horizon + 2:
        raise ValueError("Periodo insufficiente per il trading")
    # The schedule is anchored to the market calendar, never to forecast availability.
    origins = eligible[::horizon]
    lookup = forecasts.set_index("origin_date")["point_prediction"]
    if lookup.index.has_duplicates:
        raise ValueError("Segnali duplicati")
    blocks = []
    for origin in origins:
        entry, exit_ = origin + 1, origin + 1 + horizon
        if exit_ >= len(proxy) or proxy.index[exit_] > pd.Timestamp(end):
            continue
        date = proxy.index[origin]
        if not buy_hold and (date not in lookup or not np.isfinite(lookup.loc[date])):
            raise ValueError(f"Segnale mancante/non valido alla data {date.date()}")
        position = 1 if buy_hold else int(lookup.loc[date] > threshold)
        blocks.append((origin, entry, exit_, position))
    if not blocks:
        raise ValueError("Nessun periodo di detenzione completo")
    cost = (settings["commission_bps"] + settings["slippage_bps"]) / 10000
    if cost >= 1:
        raise ValueError("Costi per lato non validi")
    cash_daily = (1 + settings["cash_annual_rate"]) ** (1 / 252) - 1
    capital = float(settings["initial_capital"])
    current_position = 0
    total_cost = 0.0
    turnover = 0
    trades = []
    equity = [{"date": proxy.index[blocks[0][1]], "equity": capital, "position": 0}]
    exposure_sessions = 0
    for origin, entry, exit_, position in blocks:
        before = capital
        changed = abs(position - current_position)
        paid = capital * cost * changed
        capital -= paid
        total_cost += paid
        turnover += changed
        equity.append({"date": proxy.index[entry], "equity": capital, "position": position})
        for day in range(entry + 1, exit_ + 1):
            growth = proxy.open.iloc[day] / proxy.open.iloc[day - 1] if position else 1 + cash_daily
            capital *= growth
            equity.append({"date": proxy.index[day], "equity": capital, "position": position})
        exposure_sessions += position * horizon
        trades.append(
            {
                "signal_date": proxy.index[origin],
                "entry_date": proxy.index[entry],
                "exit_date": proxy.index[exit_],
                "position": position,
                "threshold": threshold,
                "net_return": capital / before - 1,
                "turnover": changed,
                "cost_paid": paid,
            }
        )
        current_position = position
    # Liquidate at the final scheduled exit, including the final sell cost.
    paid = capital * cost * current_position
    total_cost += paid
    capital -= paid
    turnover += current_position
    trades[-1]["net_return"] = (1 + trades[-1]["net_return"]) * (1 - cost * current_position) - 1
    trades[-1]["cost_paid"] += paid
    trades[-1]["turnover"] += current_position
    equity[-1]["equity"] = capital
    equity[-1]["position"] = 0
    # Preserve initial capital on the day before first execution for honest daily risk metrics.
    first_date = proxy.index[blocks[0][1] - 1]
    curve = pd.DataFrame(equity).drop_duplicates("date", keep="last")
    curve = pd.concat(
        [
            pd.DataFrame(
                [{"date": first_date, "equity": settings["initial_capital"], "position": 0}]
            ),
            curve,
        ]
    )
    curve["drawdown"] = curve.equity / curve.equity.cummax() - 1
    daily = curve.equity.pct_change().dropna()
    sessions = len(blocks) * horizon
    total_return = capital / settings["initial_capital"] - 1
    metrics = {
        "total_return": total_return,
        "cagr": (1 + total_return) ** (252 / (sessions + 1)) - 1,
        "sharpe": float(np.sqrt(252) * (daily.mean() - cash_daily) / daily.std())
        if daily.std() > 0
        else None,
        "max_drawdown": float(curve.drawdown.min()),
        "turnover": turnover,
        "trade_count": int(turnover // 2),
        "exposure": exposure_sessions / sessions,
        "cost_paid": total_cost,
        "start": str(curve.date.min().date()),
        "end": str(curve.date.max().date()),
        "marking": "adjusted_open",
        "threshold": threshold,
    }
    return metrics, curve, pd.DataFrame(trades)


def select_threshold(forecasts, proxy, config):
    scores = []
    for threshold in config["trading"]["threshold_candidates"]:
        metric, _, _ = simulate(
            forecasts,
            proxy,
            config["trading"],
            threshold,
            str((pd.Timestamp(config["development_end"]) + pd.Timedelta(days=1)).date()),
            config["validation_end"],
        )
        scores.append({"threshold": threshold, "validation_return": metric["total_return"]})
    # Fixed tie-break: smallest threshold, never inspect the test period.
    best = sorted(scores, key=lambda row: (-row["validation_return"], row["threshold"]))[0]
    return best["threshold"], scores
