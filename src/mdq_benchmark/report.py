import html
import json
from pathlib import Path

import pandas as pd
import plotly.express as px

from .summaries import forecast_summary, trading_summary


def optional_csv(path):
    try:
        return pd.read_csv(path) if path.exists() else pd.DataFrame()
    except pd.errors.EmptyDataError:
        return pd.DataFrame()


def build_report(folder: Path, root=Path("reports")):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    destination = root / manifest["run_id"]
    destination.mkdir(parents=True, exist_ok=True)
    point = optional_csv(folder / "point_metrics.csv")
    trading = optional_csv(folder / "trading_metrics.csv")
    probability = optional_csv(folder / "probabilistic_metrics.csv")
    review_path = destination / "statistical_review.json"
    review = json.loads(review_path.read_text(encoding="utf-8")) if review_path.exists() else {}
    synthetic = manifest["data_kind"] == "synthetic"
    horizon = manifest["config"].get("primary_horizon", 5)
    prediction_board = forecast_summary(
        point, horizon, review.get("winner", manifest.get("winner", {})), synthetic=synthetic
    )
    strategy_board = trading_summary(trading, synthetic=synthetic)
    label = (
        "DATI SINTETICI · solo verifica software"
        if synthetic
        else "DATI DI MERCATO · test retrospettivo"
    )
    point_display = point.sort_values(["horizon", "model_id" if synthetic else "mae"]).copy()
    plot_points = point_display.assign(horizon=point_display.horizon.astype(str))
    prediction_figure = px.bar(
        plot_points,
        x="model_id",
        y="mae_skill",
        color="horizon",
        barmode="group",
        title="Qualità predittiva · MAE skill vs random walk",
    )
    prediction_figure.update_yaxes(tickformat=".1%")
    equity = pd.read_parquet(folder / "equity.parquet")
    strategy_figure = px.line(
        equity,
        x="date",
        y="equity",
        color="model_id",
        title="Trading operativo simulato · capitale dopo costi",
    )
    for fig in [prediction_figure, strategy_figure]:
        fig.update_layout(template="plotly_dark", paper_bgcolor="#101820", plot_bgcolor="#101820")
    forecast_plot = prediction_figure.to_html(full_html=False, include_plotlyjs=True)
    trading_plot = strategy_figure.to_html(full_html=False, include_plotlyjs=False)
    predictive_text = "Risultati predittivi non disponibili."
    if synthetic:
        predictive_text = "Collaudo sintetico: nessuna conclusione predittiva sul mercato."
    elif prediction_board["best_observed"]:
        predictive_text = (
            f"Miglior MAE osservato: {prediction_board['best_observed']}; "
            f"riduzione errore vs random walk {prediction_board['mae_skill']:+.2%}. "
        )
        predictive_text += (
            f"Vincitore predittivo supportato: {prediction_board['winner']}."
            if prediction_board["winner"]
            else "Nessun vincitore predittivo supportato dai confronti statistici."
        )
    trading_text = "Risultati trading non confrontabili o non disponibili."
    if synthetic:
        trading_text = "Collaudo sintetico: nessuna classifica operativa sul mercato."
    elif strategy_board["best_observed"]:
        trading_text = (
            f"Strategia da forecast col maggior rendimento netto: "
            f"{strategy_board['best_observed']}; "
            f"rendimento totale {strategy_board['total_return']:+.2%}."
        )
        if strategy_board["excess_return"] is not None:
            trading_text += (
                f" Differenza vs buy & hold: "
                f"{strategy_board['excess_return'] * 100:+.2f} punti percentuali."
            )
        trading_text += " Confronto descrittivo ex post; nessun verdetto statistico sul profitto."
    trading_display = trading.sort_values(
        "model_id" if synthetic else "total_return", ascending=synthetic
    ).copy()
    trading_display["ruolo"] = trading_display.model_id.map(
        lambda name: (
            "Riferimento buy & hold"
            if name == "buy_hold_spy"
            else "Riferimento liquidità"
            if name == "random_walk"
            else "Strategia da forecast"
        )
    )
    point_table = point_display.to_html(
        index=False,
        na_rep="N/D",
        formatters={
            "mae_skill": "{:+.2%}".format,
            "rmse_skill": "{:+.2%}".format,
            "directional_accuracy": "{:.2%}".format,
            "coverage": "{:.2%}".format,
        },
    )
    trading_table = trading_display.to_html(
        index=False,
        na_rep="N/D",
        formatters={
            "total_return": "{:+.2%}".format,
            "cagr": "{:+.2%}".format,
            "max_drawdown": "{:.2%}".format,
            "exposure": "{:.2%}".format,
        },
    )
    probability_table = (
        ""
        if probability.empty
        else "<h3>Qualità probabilistica · solo modelli con quantili</h3>"
        "<p>Coverage nominale q10–q90: 80%. Leggere insieme coverage, ampiezza e loss.</p>"
        f'<div class="table">{probability.to_html(index=False)}</div>'
    )
    review_section = ""
    if review:
        review_section = (
            "<!-- statistical-review-start --><h3>Riesame statistico predittivo</h3>"
            f"<p>{review['bootstrap_samples']:,} repliche bootstrap per l'orizzonte "
            f"principale di {horizon} sedute. I CI affinati riguardano solo gli errori "
            "di previsione; i CSV grezzi iniziali sono conservati.</p>"
            f'<div class="table">{pd.DataFrame(review["comparisons"]).to_html(index=False)}</div>'
            "<!-- statistical-review-end -->"
        )
    disclaimer = (
        "Forecast su S&P 500 price-only; trading simulato su SPY adjusted open. "
        "Possibile contaminazione del test da pretraining dei foundation model. "
        "Le due valutazioni hanno metriche e conclusioni indipendenti, "
        "senza un punteggio combinato."
    )
    page = f"""<!doctype html><html lang="it"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex">
<title>Prediction Arena · {html.escape(manifest["run_id"])}</title>
<style>body{{margin:0;background:#101820;color:#e9edf1;font:16px system-ui;line-height:1.6}}
main{{max-width:1200px;margin:auto;padding:32px}}h1{{font-size:40px}}.label{{color:#f5c166}}
.table{{overflow:auto}}table{{border-collapse:collapse;width:100%;font-size:13px}}
td,th{{padding:10px;text-align:left;border-bottom:1px solid #42515c}}code{{overflow-wrap:anywhere}}
.boards{{display:grid;grid-template-columns:1fr 1fr;gap:24px}}
.board{{padding:20px;border:1px solid #42515c;border-radius:12px}}a{{color:#7de0d3}}
@media(max-width:600px){{main{{padding:16px}}h1{{font-size:30px}}
.boards{{grid-template-columns:1fr}}}}</style></head>
<body><main><p class="label">{label}</p><h1>Prediction Arena</h1>
<p>Run <code>{html.escape(manifest["run_id"])}</code></p><p>{disclaimer}</p>
<nav><a href="#prediction-quality">Qualità predittiva</a> ·
<a href="#operational-trading">Trading operativo simulato</a></nav>
<div class="boards"><article class="board"><h2>Qualità predittiva</h2>
<p>{html.escape(predictive_text)}</p></article>
<article class="board"><h2>Trading operativo · simulato</h2>
<p>{html.escape(trading_text)}</p></article></div>
<section id="prediction-quality"><h2>1 · Qualità predittiva</h2>
<p>Errore dei log-rendimenti prima delle regole di ingresso: MAE, RMSE, skill,
direzione e probabilità. Campione comune per orizzonte; principale: {horizon} sedute.</p>
{forecast_plot}<div class="table">{point_table}</div>{probability_table}{review_section}</section>
<section id="operational-trading"><h2>2 · Trading operativo simulato</h2>
<p>Classifica per rendimento totale netto della strategia long/liquidità,
con Sharpe, drawdown, esposizione, operazioni e costi. Soglie selezionate sul
2018–2019, esecuzione al successivo open, costi inclusi. Buy & hold e liquidità
sono riferimenti. Drawdown alle aperture; rischio intraday non misurato.
Nessun ordine reale. Il verdetto statistico predittivo non si applica al P&amp;L.</p>
{trading_plot}<div class="table">{trading_table}</div></section>
<h2>Riproducibilità</h2><pre>{html.escape(json.dumps(manifest["config"], indent=2))}</pre>
</main></body></html>"""
    (destination / "benchmark_report.html").write_text(page, encoding="utf-8")
    summary = f"# Prediction Arena\n\n{label}\n\nRun: `{manifest['run_id']}`\n\n{disclaimer}\n\n"
    summary += (
        f"## Qualità predittiva\n\n{predictive_text}\n\n"
        f"## Trading operativo simulato\n\n{trading_text}\n\n"
        f"Modelli esclusi: {manifest['excluded_models']}\n"
    )
    (destination / "benchmark_summary.md").write_text(summary, encoding="utf-8")
    return destination
