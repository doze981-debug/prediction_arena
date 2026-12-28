"""Local research dashboard. All scores come from versioned run artifacts."""

import json
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from mdq_benchmark.config import model_root
from mdq_benchmark.summaries import forecast_summary, trading_summary

ROOT = Path(__file__).resolve().parent
PALETTE = ["#62ddcd", "#f0b766", "#9db9fa", "#e693b6", "#c2d680", "#b5a6e8"]
st.set_page_config(page_title="Prediction Arena · MDQuantLab", page_icon="◈", layout="wide")
style_path = ROOT / "assets" / "style.css"
if style_path.exists():
    st.markdown(f"<style>{style_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def read_json(path):
    try:
        return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    except (OSError, json.JSONDecodeError):
        st.warning(f"Metadati non leggibili: {path.name}. Rigenerare il run.")
        return {}


def read_table(directory, name):
    path = directory / name
    if not path.exists():
        return pd.DataFrame()
    try:
        return pd.read_parquet(path) if path.suffix == ".parquet" else pd.read_csv(path)
    except (OSError, ValueError, pd.errors.EmptyDataError):
        st.warning(f"File non leggibile: {name}. Consultare il log del run.")
        return pd.DataFrame()


def command_button(label, arguments, key, help_text=None, disabled=False):
    if st.button(label, key=key, help=help_text, width="stretch", disabled=disabled):
        lines = []
        with st.status("Operazione in corso…", expanded=True) as progress:
            current_stage = st.empty()
            with st.expander("Log dell'operazione"):
                output = st.empty()
            child = subprocess.Popen(
                [sys.executable, "-u", "-m", "mdq_benchmark.cli", *arguments],
                cwd=ROOT,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            if child.stdout is not None:
                for line in child.stdout:
                    lines.append(line.rstrip())
                    output.code("\n".join(lines[-80:]), language="text")
                    if line.startswith("validation:"):
                        current_stage.write(f"Validazione · {line.split(':', 1)[1].strip()}")
                    elif line.startswith("test:"):
                        current_stage.write(f"Test storico · {line.split(':', 1)[1].strip()}")
            returncode = child.wait()
            progress.update(
                label="Operazione completata" if returncode == 0 else "Operazione non completata",
                state="complete" if returncode == 0 else "error",
            )
        process = subprocess.CompletedProcess(arguments, returncode, "\n".join(lines), "")
        if process.returncode == 0:
            if arguments[0] in ["run", "demo"]:
                completed = [line for line in lines if line.startswith("Run completato: ")]
                if completed:
                    run_path = completed[-1].split(": ", 1)[1].replace("\\", "/")
                    st.session_state["select_finished_run"] = Path(run_path).name
                    st.rerun()
            st.success("Operazione completata.")
        else:
            st.error("Operazione non completata. Verifica dipendenze, rete e configurazione.")
        if process.stdout.strip():
            with st.expander("Dettagli operazione"):
                st.code(process.stdout[-6000:], language="text")
        if process.returncode != 0:
            if process.stderr.strip():
                with st.expander("Motivo dell'errore", expanded=True):
                    st.code(process.stderr[-6000:], language="text")
            st.caption("Per il log completo, esegui lo stesso comando dal terminale.")


def chart(frame, x, y, color=None, title=None):
    figure = px.line(
        frame,
        x=x,
        y=y,
        color=color,
        title=title,
        color_discrete_sequence=PALETTE,
        template="plotly_dark",
        labels={
            "date": "Data",
            "origin_date": "Data della previsione",
            "equity": "Capitale simulato",
            "drawdown": "Drawdown",
        },
    )
    figure.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": "Segoe UI, sans-serif", "color": "#ecece6"},
        margin={"l": 12, "r": 12, "t": 48 if title else 16, "b": 16},
        legend={"orientation": "h", "title_text": ""},
        hovermode="x unified",
    )
    figure.update_xaxes(showgrid=False)
    figure.update_yaxes(gridcolor="#29353d")
    if y in {"drawdown", "Log-rendimento cumulato"}:
        figure.update_yaxes(tickformat=".1%")
    st.plotly_chart(figure, width="stretch")


def csv_download(frame, label, filename):
    if not frame.empty:
        st.download_button(
            label,
            frame.to_csv(index=False).encode("utf-8"),
            filename,
            mime="text/csv",
            key=filename,
        )


MODEL_LABELS = {
    "random_walk": "Rendimento zero · riferimento",
    "historical_drift": "Media storica · riferimento",
    "ridge": "Ridge",
    "random_forest": "Random Forest",
    "xgboost": "XGBoost",
    "lightgbm": "LightGBM",
    "timestral_28m": "Timestral 28M",
    "timestral_209m": "Timestral 209M",
    "timesfm_3": "TimesFM 3.0",
    "chronos_2": "Chronos-2",
    "buy_hold_spy": "SPY buy & hold · riferimento",
}
FOUNDATION = {"timestral_28m", "timestral_209m", "timesfm_3", "chronos_2"}
REFERENCES = {"random_walk", "historical_drift", "buy_hold_spy"}
EVIDENCE_LABELS = {
    "baseline": "Riferimento",
    "better_than_baseline": "Vantaggio supportato",
    "worse_than_baseline": "Peggiore del riferimento",
    "insufficient_evidence": "Evidenza insufficiente",
    "not_ranked": "Dati insufficienti",
}


def model_label(model):
    return MODEL_LABELS.get(model, str(model))


def percent(value, *, signed=False):
    return "N/D" if value is None or pd.isna(value) else format(value, "+.2%" if signed else ".2%")


def experiment_label(record):
    models = set(record.get("model_ids", []))
    classical = {"ridge", "random_forest", "xgboost", "lightgbm"}
    baselines = {"random_walk", "historical_drift"}
    if record.get("data_kind") == "synthetic":
        label = "Collaudo sintetico"
    elif models == FOUNDATION | classical | baselines:
        label = "Arena completa"
    elif models == FOUNDATION | baselines:
        label = "Foundation e riferimenti"
    elif models == classical | baselines:
        label = "Solo classici e riferimenti"
    elif models and models <= baselines:
        label = "Solo riferimenti"
    elif models & FOUNDATION and models <= FOUNDATION | baselines:
        label = "Foundation e riferimenti · parziale"
    elif models & classical and models <= classical | baselines:
        label = "Classici e riferimenti · parziale"
    else:
        label = "Arena parziale" if models else "Esperimento senza modelli"
    created = pd.to_datetime(record.get("created_at"), errors="coerce", utc=True)
    timestamp = (
        created.tz_convert("Europe/Rome").strftime("%d/%m %H:%M") if pd.notna(created) else ""
    )
    status = {"running": " · in corso", "failed": " · fallito"}.get(record.get("status"), "")
    return f"{label} · {len(models)} modelli · {timestamp}{status}"


def readable_metrics(frame, column_labels, percentage_columns=()):
    """Presentation copy only; the original artifacts and downloads remain unchanged."""
    display = frame[[column for column in column_labels if column in frame]].copy()
    if "model_id" in display:
        display["model_id"] = display.model_id.map(model_label)
    for column in percentage_columns:
        if column in display:
            display[column] = display[column] * 100
    return display.rename(columns=column_labels)


# Select the experiment once. Running and completed experiments keep their own identities.
run_paths = sorted(
    (ROOT / "results").glob("*/manifest.json"), key=lambda path: path.stat().st_mtime, reverse=True
)
records = {path: read_json(path) for path in run_paths}
with st.sidebar:
    st.image(str(ROOT / "assets" / "mdquantlab-logo.png"), width="stretch")
    st.caption("PREDICTION ARENA")
    st.link_button("www.mdquantlab.it", "https://www.mdquantlab.it", width="stretch")
    st.divider()
    finished_run = st.session_state.pop("select_finished_run", None)
    if finished_run:
        finished_path = next((path for path in run_paths if path.parent.name == finished_run), None)
        if finished_path is not None:
            st.session_state["selected_experiment"] = finished_path
            st.session_state["arena_section"] = "Risultati"
            st.toast("Esperimento terminato: risultati selezionati automaticamente.")
    selected = (
        st.selectbox(
            "Esperimento da leggere",
            run_paths,
            format_func=lambda path: experiment_label(records[path]),
            key="selected_experiment",
        )
        if run_paths
        else None
    )
    st.button("Aggiorna esperimenti", width="stretch")
    st.divider()
    st.markdown("**Come leggere l'arena**")
    st.caption(
        "1. Risultati: le due conclusioni\n\n2. Previsioni: quanto sbagliano i modelli"
        "\n\n3. Trading: cosa succede applicando la strategia"
    )
    st.caption("Nuovi esperimenti e download sono in Gestione e metodo.")
    st.divider()
    st.caption("Ricerca locale · trading simulato\n\nNessun ordine reale")

run_dir = selected.parent if selected else ROOT / "results" / "_empty"
manifest = records.get(selected, {})
synthetic = manifest.get("data_kind") == "synthetic"
config = manifest.get("config", {})
primary_horizon = config.get("primary_horizon", 5)
point_metrics = read_table(run_dir, "point_metrics.csv")
trading_metrics = read_table(run_dir, "trading_metrics.csv")
review = read_json(ROOT / "reports" / run_dir.name / "statistical_review.json")
forecast_board = forecast_summary(
    point_metrics,
    primary_horizon,
    review.get("winner", manifest.get("winner", {})),
    synthetic=synthetic,
)
trading_board = trading_summary(trading_metrics, synthetic=synthetic)

# Compact identity first; actions and implementation details live in management.
st.markdown('<p class="eyebrow">MDQUANTLAB / LABORATORIO DI RICERCA</p>', unsafe_allow_html=True)
st.title("Prediction Arena")
if manifest:
    st.markdown(f"**{experiment_label(manifest)}**")
    st.caption(
        f"Test: {config.get('oos_start', 'N/D')} → {config.get('oos_end', 'N/D')} · "
        f"{'Dati sintetici' if synthetic else 'Dati di mercato'} · "
        f"Previsione principale: {primary_horizon} sedute"
    )
if synthetic:
    st.warning(
        "Collaudo su dati sintetici: verifica il software e non assegna vincitori sul mercato."
    )
elif manifest:
    st.caption(
        "Limite del test storico: i foundation model potrebbero aver già incontrato "
        "questi dati nel pretraining. Dettagli in Gestione e metodo."
    )
if manifest.get("status") == "running":
    model_ids = manifest.get("model_ids", [])
    validation_count = sum(
        (run_dir / f"validation_{model}.parquet").exists() for model in model_ids
    )
    test_count = sum((run_dir / f"test_{model}.parquet").exists() for model in model_ids)
    st.info(
        f"Esperimento in corso · validazione {validation_count}/{len(model_ids)} modelli · "
        f"test {test_count}/{len(model_ids)}. Usa Aggiorna esperimenti per i progressi."
    )
section = st.radio(
    "Esplora l'esperimento",
    ["Risultati", "Previsioni", "Trading simulato", "Gestione e metodo"],
    horizontal=True,
    label_visibility="collapsed",
    key="arena_section",
)
st.divider()

# Two independent questions, with no combined winner.
if section == "Risultati":
    st.subheader("Chi prevede meglio? E chi ottiene il risultato economico migliore?")
    st.caption(
        "Sono due domande diverse. Il rendimento della strategia non decide la qualità "
        "delle previsioni, e l'errore di previsione non dimostra un profitto."
    )
    if not manifest:
        st.info(
            "Non ci sono ancora risultati. Apri Gestione e metodo per scaricare i dati "
            "e avviare un esperimento, oppure crea un collaudo sintetico."
        )
    else:
        predictive_column, trading_column = st.columns(2, gap="large")
        with predictive_column, st.container(border=True, key="forecast_panel"):
            st.markdown("### 01 · Qualità delle previsioni")
            st.caption(f"Indice S&P 500 · orizzonte di {primary_horizon} sedute")
            if forecast_board["best_observed"]:
                st.write("Miglior errore MAE osservato")
                st.markdown(f"**{model_label(forecast_board['best_observed'])}**")
                st.metric(
                    "Miglioramento rispetto a rendimento zero",
                    percent(forecast_board["mae_skill"], signed=True),
                )
                st.caption(
                    "Un valore positivo significa meno errore rispetto a prevedere "
                    "che il prezzo resti invariato."
                )
                if forecast_board["winner"]:
                    st.success(f"Vincitore supportato: {model_label(forecast_board['winner'])}.")
                else:
                    st.info("Non emerge un vincitore predittivo convincente.")
                    st.caption(
                        "Il miglior punteggio osservato non basta: i confronti "
                        "statistici non dimostrano una superiorità unica."
                    )
            else:
                st.info(
                    "Nessuna classifica sui dati sintetici."
                    if synthetic
                    else "Risultati predittivi non ancora disponibili."
                )
        with trading_column, st.container(border=True, key="trading_panel"):
            st.markdown("### 02 · Risultato del trading")
            st.caption("SPY · strategia long/liquidità · dopo i costi")
            if trading_board["best_observed"]:
                st.write("Strategia da forecast con il maggior rendimento netto")
                st.markdown(f"**{model_label(trading_board['best_observed'])}**")
                st.metric(
                    "Rendimento totale netto", percent(trading_board["total_return"], signed=True)
                )
                if trading_board["excess_return"] is not None:
                    st.write(
                        f"**{trading_board['excess_return'] * 100:+.2f} punti percentuali** "
                        f"rispetto a comprare e mantenere SPY "
                        f"({percent(trading_board['buy_hold_return'], signed=True)})."
                    )
                st.caption(
                    f"Drawdown massimo: {percent(trading_board['max_drawdown'])}. "
                    "Indica la perdita massima da un precedente picco del capitale."
                )
                st.warning(
                    "Risultato descrittivo del backtest, non un vincitore statistico sul profitto."
                )
            else:
                message = (
                    "Nessuna classifica sui dati sintetici."
                    if synthetic
                    else (
                        "Periodi diversi: le strategie non sono confrontabili."
                        if trading_board["evidence"] == "incomparable_periods"
                        else "Risultati trading non ancora disponibili."
                    )
                )
                st.info(message)
        st.markdown("#### Le due basi del confronto")
        st.write(
            "**Rendimento zero:** il riferimento per gli errori di previsione. "
            "**SPY buy & hold:** il riferimento economico, comprato e mantenuto "
            "sullo stesso periodo del backtest."
        )
        report_path = ROOT / "reports" / run_dir.name / "benchmark_report.html"
        if report_path.exists():
            st.download_button(
                "Scarica il report completo",
                report_path.read_bytes(),
                f"{run_dir.name}_report.html",
                mime="text/html",
            )

# A readable forecast board; raw statistics stay available one level deeper.
elif section == "Previsioni":
    st.subheader("Quanto sbaglia ogni modello?")
    st.write(
        "Il **MAE** misura l'errore medio sui log-rendimenti dell'S&P 500: "
        "più è basso, meglio è. Non è il rendimento di una strategia."
    )
    frame = read_table(run_dir, "predictions.parquet")
    if point_metrics.empty:
        st.info("Le metriche appariranno quando l'esperimento sarà completato.")
    else:
        horizons = sorted(point_metrics.horizon.unique())
        controls = st.columns(2)
        horizon = controls[0].selectbox(
            "Previsione a quante sedute?",
            horizons,
            index=horizons.index(primary_horizon) if primary_horizon in horizons else 0,
            key="forecast_horizon",
        )
        family = controls[1].selectbox(
            "Famiglia di modelli",
            ["Tutti", "Foundation", "Classici", "Riferimenti"],
            key="forecast_family",
        )
        selected_metrics = point_metrics[point_metrics.horizon == horizon].copy()
        if family != "Tutti":
            member = selected_metrics.model_id.isin(
                FOUNDATION if family == "Foundation" else REFERENCES
            )
            selected_metrics = (
                selected_metrics[~selected_metrics.model_id.isin(FOUNDATION | REFERENCES)]
                if family == "Classici"
                else selected_metrics[member]
            )
        selected_metrics = selected_metrics.sort_values("model_id" if synthetic else "mae")
        display = readable_metrics(
            selected_metrics,
            {
                "model_id": "Modello",
                "mae": "Errore medio (MAE)",
                "mae_skill": "Miglioramento vs zero",
                "directional_accuracy": "Direzioni corrette (%)",
                "evidence": "Evidenza vs rendimento zero",
            },
            ["mae_skill", "directional_accuracy"],
        )
        display["Evidenza vs rendimento zero"] = (
            "Collaudo: nessuna conclusione"
            if synthetic
            else display["Evidenza vs rendimento zero"]
            .map(EVIDENCE_LABELS)
            .fillna("Non disponibile")
        )
        st.dataframe(
            display,
            hide_index=True,
            width="stretch",
            column_config={
                "Errore medio (MAE)": st.column_config.NumberColumn(
                    format="%.5f",
                    help="Errore assoluto medio sul log-rendimento cumulato; più basso è meglio.",
                ),
                "Miglioramento vs zero": st.column_config.NumberColumn(
                    format="%+.2f%%",
                    help="Riduzione percentuale del MAE rispetto alla previsione "
                    "di rendimento zero.",
                ),
                "Direzioni corrette (%)": st.column_config.NumberColumn(
                    format="%.2f%%",
                    help="Percentuale di previsioni con segno uguale al risultato reale. "
                    "Una previsione esattamente zero è una classe distinta da rialzo e ribasso. "
                    "Non misura quanto il modello sbaglia né il rendimento del trading.",
                ),
                "Evidenza vs rendimento zero": st.column_config.TextColumn(
                    help="Confronto di ciascun modello con rendimento zero; non è il verdetto "
                    "sull'esistenza di un unico vincitore dell'arena."
                ),
            },
        )
        st.caption(
            "Collaudo sintetico: ordine alfabetico, nessuna classifica."
            if synthetic
            else f"Ordine per MAE osservato, descrittivo. Il verdetto principale resta a "
            f"{primary_horizon} sedute; cambiare questo filtro non cambia il trading."
        )
        if not frame.empty and not selected_metrics.empty:
            model = st.selectbox(
                "Modello da osservare nel grafico",
                selected_metrics.model_id.tolist(),
                format_func=model_label,
                key="forecast_model",
            )
            sample = frame[(frame.model_id == model) & (frame.horizon == horizon)].sort_values(
                "origin_date"
            )
            if not sample.empty and "directional_accuracy" in selected_metrics:
                direction = selected_metrics.set_index("model_id").loc[
                    model, "directional_accuracy"
                ]
                always_up = float(sample.true_log_return.gt(0).mean())
                st.markdown("#### Quante volte indovina la direzione?")
                direction_columns = st.columns(3)
                direction_columns[0].metric("Direzioni corrette", percent(direction))
                direction_columns[1].metric("Previsione sempre rialzo", percent(always_up))
                direction_columns[2].metric(
                    "Differenza vs sempre rialzo",
                    f"{(direction - always_up) * 100:+.2f} punti %",
                )
                st.write(
                    f"**{model_label(model)}** indovina il segno del rendimento in circa "
                    f"**{direction * 100:.0f} previsioni su 100**. "
                    "Questo numero è distinto dalla riduzione dell'errore medio."
                )
                st.caption(
                    f"Confronto descrittivo sulle {len(sample):,} previsioni del modello "
                    f"a {horizon} sedute. Sempre rialzo prevede un rendimento positivo ogni volta: "
                    "superare il 50% non basta se il mercato sale più spesso di quanto scende. "
                    "L'ordine per MAE e il verdetto statistico restano invariati. "
                    "Il rendimento zero è una classe distinta, "
                    "non un segnale rialzista o ribassista."
                )
            values = sample.melt(
                id_vars=["origin_date"],
                value_vars=["point_prediction", "true_log_return"],
                var_name="Serie",
                value_name="Log-rendimento cumulato",
            )
            values["Serie"] = values.Serie.map(
                {"point_prediction": "Previsione", "true_log_return": "Risultato osservato"}
            )
            chart(
                values,
                "origin_date",
                "Log-rendimento cumulato",
                "Serie",
                f"{model_label(model)} · previsione e risultato",
            )
            st.caption(
                "La data del grafico è quella in cui la previsione è stata formulata, "
                "dopo la chiusura del mercato."
            )
            csv_download(sample, "Scarica queste previsioni", "selected_predictions.csv")
        probabilistic = read_table(run_dir, "probabilistic_metrics.csv")
        if not probabilistic.empty:
            with st.expander("Quanto sono affidabili gli intervalli? · quantili nativi"):
                st.write(
                    "La fascia q10–q90 dovrebbe contenere il risultato nell'80% dei casi. "
                    "Si valutano insieme copertura, ampiezza ed errore probabilistico. "
                    "I modelli senza quantili restano esclusi da questo confronto."
                )
                st.dataframe(
                    readable_metrics(
                        probabilistic[probabilistic.horizon == horizon],
                        {
                            "model_id": "Modello",
                            "coverage_80": "Copertura osservata (%)",
                            "width": "Ampiezza media",
                            "pinball_loss": "Pinball loss",
                            "interval_score_80": "Punteggio intervallo",
                        },
                        ["coverage_80"],
                    ),
                    hide_index=True,
                    width="stretch",
                )
                csv_download(
                    probabilistic, "Scarica metriche probabilistiche", "probabilistic_metrics.csv"
                )
        with st.expander("Dettagli statistici, risultati annuali e file originali"):
            st.caption(
                "Le etichette vs riferimento della tabella si riferiscono al bootstrap "
                "del run. Il riesame seguente, quando presente, determina il verdetto "
                "principale mostrato nel riepilogo."
            )
            if review:
                st.write(
                    f"Riesame a {review.get('horizon', primary_horizon)} sedute · "
                    f"{review.get('bootstrap_samples', 0):,} repliche bootstrap"
                )
                st.dataframe(
                    pd.DataFrame(review.get("comparisons", [])), hide_index=True, width="stretch"
                )
            st.dataframe(selected_metrics, hide_index=True, width="stretch")
            yearly = read_table(run_dir, "yearly_metrics.csv")
            if not yearly.empty:
                st.dataframe(yearly[yearly.horizon == horizon], hide_index=True, width="stretch")
            csv_download(point_metrics, "Scarica metriche originali", "point_metrics.csv")

# Trading has a fixed horizon and its own descriptive outcomes, independent of UI forecast filters.
elif section == "Trading simulato":
    st.subheader("Cosa succede applicando una strategia semplice?")
    st.write(
        "**Long oppure liquidità su SPY**, con previsioni a 5 sedute. "
        "Il segnale usa la soglia scelta sulla validazione; l'esecuzione avviene "
        "all'apertura successiva, includendo i costi."
    )
    if trading_metrics.empty:
        st.info("Il backtest apparirà quando saranno disponibili previsioni e dati SPY.")
    else:
        if "start" in trading_metrics and "end" in trading_metrics:
            st.caption(
                f"Periodo effettivo: {trading_metrics.start.iloc[0]} → "
                f"{trading_metrics.end.iloc[0]} · nessun ordine reale"
            )
        if trading_board["evidence"] == "incomparable_periods":
            st.warning("Le strategie coprono periodi diversi: nessuna classifica comparabile.")
        ordered = trading_metrics.sort_values(
            "model_id" if synthetic else "total_return", ascending=synthetic
        )
        display = readable_metrics(
            ordered,
            {
                "model_id": "Strategia",
                "total_return": "Rendimento netto",
                "cagr": "Rendimento annuo (CAGR)",
                "sharpe": "Sharpe",
                "max_drawdown": "Drawdown massimo",
            },
            ["total_return", "cagr", "max_drawdown"],
        )
        st.dataframe(
            display,
            hide_index=True,
            width="stretch",
            column_config={
                column: st.column_config.NumberColumn(format="%.2f%%")
                for column in ["Rendimento netto", "Rendimento annuo (CAGR)", "Drawdown massimo"]
            }
            | {"Sharpe": st.column_config.NumberColumn(format="%.2f")},
        )
        st.caption(
            (
                "Collaudo sintetico: nessuna classifica. "
                if synthetic
                else "Ordine descrittivo per rendimento netto. "
            )
            + "Il drawdown misura il calo "
            "da un precedente massimo; lo Sharpe rapporta rendimento e variabilità. "
            "Questi risultati non ereditano la significatività dei confronti predittivi."
        )
        equity = read_table(run_dir, "equity.parquet")
        if not equity.empty:
            available = equity.model_id.unique().tolist()
            default = [] if synthetic else [trading_board["best_observed"]]
            foundations = ordered[ordered.model_id.isin(FOUNDATION)]
            if not synthetic and not foundations.empty:
                default.append(foundations.iloc[0].model_id)
            default.append("buy_hold_spy")
            default = list(dict.fromkeys(name for name in default if name in available))
            chosen = st.multiselect(
                "Curve da confrontare",
                available,
                default=default or available[:2],
                format_func=model_label,
                key="trading_curves",
            )
            visible = equity[equity.model_id.isin(chosen)].sort_values("date").copy()
            if not visible.empty:
                visible["Strategia"] = visible.model_id.map(model_label)
                chart(visible, "date", "equity", "Strategia", "Capitale nel tempo")
                chart(visible, "date", "drawdown", "Strategia", "Perdite dai massimi · drawdown")
            else:
                st.info("Seleziona almeno una strategia per vedere le curve.")
        with st.expander("Costi, esposizione e registro delle operazioni"):
            st.dataframe(
                readable_metrics(
                    trading_metrics,
                    {
                        "model_id": "Strategia",
                        "trade_count": "Operazioni",
                        "exposure": "Esposizione (%)",
                        "cost_paid": "Costi totali",
                        "turnover": "Turnover",
                        "threshold": "Soglia",
                    },
                    ["exposure"],
                ),
                hide_index=True,
                width="stretch",
            )
            trades = read_table(run_dir, "trades.csv")
            if not trades.empty:
                st.dataframe(trades, hide_index=True, width="stretch")
                csv_download(trades, "Scarica registro operazioni", "trades.csv")
            csv_download(
                trading_metrics, "Scarica metriche trading originali", "trading_metrics.csv"
            )

# Operational controls, technical provenance and limitations stay outside the main reading path.
else:
    st.subheader("Gestione degli esperimenti e metodo")
    operations, method = st.tabs(["Avvia e scarica", "Metodo e tracciabilità"])
    with operations:
        st.markdown("#### 1 · Prepara i dati")
        st.caption("Scarica indice S&P 500 e SPY in uno snapshot locale versionato.")
        command_button("Scarica dati di mercato", ["data", "fetch"], "fetch")
        st.markdown("#### 2 · Scegli quale confronto eseguire")
        st.caption(
            "Classici: 4 modelli ML + 2 riferimenti. Arena completa: gli stessi 6 "
            "più Timestral 28M/209M, TimesFM 3.0 e Chronos-2, per 10 concorrenti."
        )
        command_button(
            "Avvia solo classici e riferimenti · 6 modelli",
            ["run", "--stage", "classical_ml"],
            "run",
        )
        foundation_available = all(
            find_spec(package) is not None
            for package in ["torch", "timestral", "timesfm3", "chronos"]
        )
        command_button(
            "Avvia arena completa · 10 modelli · GPU",
            ["run", "--stage", "all", "--device", "cuda"],
            "run_all",
            "Esegue il benchmark completo: può richiedere tempo e memoria GPU.",
            disabled=not foundation_available,
        )
        if not foundation_available:
            st.info(
                "Questo ambiente non include i runtime foundation. Per l'arena completa "
                "usa il terminale host con il runtime CUDA del progetto."
            )
            st.code(
                r".\.venv\Scripts\mdqb.exe run --stage all --device cuda", language="powershell"
            )
        with st.expander("Collaudo del software senza dati di mercato"):
            st.caption("Un run sintetico verifica il percorso; non misura capacità predittiva.")
            command_button("Crea collaudo sintetico", ["demo"], "demo")
        with st.expander("Checkpoint foundation · download e stato"):
            st.write(
                "Il download conserva i checkpoint; non implica che il modello abbia "
                "superato lo smoke test. Download e inferenza sono operazioni separate."
            )
            st.warning(
                "TimesFM 3.0: pesi con licenza non commerciale. Verificare i termini "
                "per uso commerciale, produttivo o video monetizzati."
            )
            command_button(
                "Scarica tutti i checkpoint",
                ["models", "download", "--all"],
                "download_all",
                "Richiede rete e spazio disco; non carica la GPU.",
            )
            st.caption(f"Cartella checkpoint: {model_root()}")
            model_rows = read_json(model_root() / "model_manifest.json").get("models", {})
            if model_rows:
                rows = [
                    {
                        "Modello": model_label(name),
                        "Download": value.get("status"),
                        "Revisione": value.get("revision"),
                        "Licenza": value.get("license"),
                    }
                    for name, value in model_rows.items()
                ]
                st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
            else:
                st.info("Nessun manifest di download disponibile.")
            st.markdown(
                "[Timestral 28M](https://huggingface.co/mistralai/Timestral-28M) · "
                "[Timestral 209M](https://huggingface.co/mistralai/Timestral-209M) · "
                "[TimesFM 3.0](https://huggingface.co/google/timesfm-3.0-pytorch) · "
                "[Chronos-2](https://huggingface.co/amazon/chronos-2)"
            )
    with method:
        st.markdown("#### Come separiamo passato e test")
        st.dataframe(
            pd.DataFrame(
                [
                    {"Periodo": "2010–2017", "Uso": "Training iniziale dei modelli classici"},
                    {"Periodo": "2018–2019", "Uso": "Validazione: parametri e soglie"},
                    {"Periodo": "2010–2019", "Uso": "Fit finale ML con configurazione congelata"},
                    {
                        "Periodo": "2020–2026",
                        "Uso": "Test retrospettivo; fine fissata per ogni run",
                    },
                ]
            ),
            hide_index=True,
            width="stretch",
        )
        st.markdown("""
**Due strumenti e due domande.** L'errore di previsione riguarda l'indice S&P 500
(`^GSPC`); il backtest economico riguarda SPY. I prezzi SPY adjusted sono il proxy
usato dalla simulazione. Un errore piccolo non equivale a un alto rendimento.

**Riferimenti.** Rendimento zero prevede che il prezzo non cambi. Media storica usa
solo rendimenti già osservati. Nel trading, buy & hold compra e mantiene SPY sullo
stesso periodo; rendimento zero genera la posizione in liquidità.

**Regole trading.** Long o liquidità, senza leva, segnale dopo chiusura ed esecuzione
all'apertura successiva. Soglie scelte sulla validazione, poi congelate; costi e
trattamento della liquidità sono registrati nella configurazione. Cambiare il
filtro degli orizzonti predittivi non modifica questo backtest a 5 sedute.

**Evidenza e limiti.** L'ordine per MAE è descrittivo. Il verdetto usa confronti
statistici corretti per dipendenza temporale e confronti multipli; quando presente,
il riesame statistico guida il riepilogo. Nessuna vittoria viene forzata.
Il rendimento trading resta un risultato descrittivo ex post.

**Pretraining.** I foundation model possono aver incontrato dati del test durante
il pretraining: il confronto storico non garantisce pari esposizione o dati mai
visti. Una prova prospettica richiede previsioni registrate prima degli esiti.

**Perimetro.** Ricerca locale, nessun ordine reale, nessuna raccolta di dati personali
o aggiunta di tracker. Fonte prototipale yfinance: licenze e revisioni dei dati
restano limiti da considerare prima della pubblicazione.
""")
        if manifest:
            with st.expander("Identità, configurazione e file originali del run"):
                st.code(manifest.get("run_id", run_dir.name), language="text")
                st.caption(f"Cartella risultati: {run_dir}")
                st.json(manifest)
                if review:
                    st.json(review)
                for filename in [
                    "point_metrics.csv",
                    "trading_metrics.csv",
                    "efficiency.csv",
                    "model_failures.csv",
                ]:
                    path = run_dir / filename
                    if path.exists():
                        st.download_button(
                            f"Scarica {filename}",
                            path.read_bytes(),
                            filename,
                            mime="text/csv",
                            key=f"artifact_{filename}",
                        )
            failures = read_table(run_dir, "model_failures.csv")
            if not failures.empty:
                with st.expander(f"Fallimenti registrati: {len(failures)}"):
                    st.dataframe(failures, hide_index=True, width="stretch")

st.divider()
st.caption("MDQuantLab · previsione e trading restano due valutazioni indipendenti")
