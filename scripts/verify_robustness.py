"""Supplementary retrospective checks; never replace the primary verdict."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from mdq_benchmark.config import file_hash, write_json
from mdq_benchmark.summaries import trading_summary

PLAN = Path("docs/ROBUSTNESS_PLAN.md")


def bootstrap_means(values, *, block, samples, seed):
    """Circular block means, sharing dates across columns; batches limit RAM use."""
    values = np.asarray(values, dtype=float)
    if values.ndim != 2 or len(values) < 2 or not np.isfinite(values).all():
        raise ValueError("Richiesta matrice finita con almeno due date")
    if block < 1 or samples < 1:
        raise ValueError("Blocco e repliche devono essere positivi")
    n = len(values)
    block = min(block, n)
    count = int(np.ceil(n / block))
    tail = n - (count - 1) * block
    circular = np.concatenate([values, values[: block - 1]], axis=0)
    cumulative = np.concatenate([np.zeros((1, values.shape[1])), circular.cumsum(axis=0)])
    starts = np.arange(n)
    full_sums = cumulative[starts + block] - cumulative[starts]
    tail_sums = cumulative[starts + tail] - cumulative[starts]
    rng = np.random.default_rng(seed)
    means = np.empty((samples, values.shape[1]))
    for offset in range(0, samples, 128):
        size = min(128, samples - offset)
        indices = rng.integers(0, n, (size, count))
        sums = full_sums[indices[:, :-1]].sum(axis=1) + tail_sums[indices[:, -1]]
        means[offset : offset + size] = sums / n
    return means


def period_rankings(losses):
    """Calendar years and two fixed periods, all descriptive and all reported."""
    periods = [(str(year), losses.index.year == year) for year in range(2020, 2027)]
    periods += [
        ("2020-2022", losses.index.year <= 2022),
        ("2023-2026", losses.index.year >= 2023),
    ]
    rows = []
    for label, mask in periods:
        part = losses.loc[mask]
        if part.empty:
            raise ValueError(f"Periodo senza osservazioni: {label}")
        means = part.mean()
        for model, mae in means.items():
            rows.append(
                {
                    "period": label,
                    "first_origin": str(part.index.min().date()),
                    "last_origin": str(part.index.max().date()),
                    "n": len(part),
                    "model_id": model,
                    "mae": float(mae),
                    "skill_vs_zero": float(1 - mae / means["random_walk"]),
                    "rank": int(means.rank(method="min")[model]),
                }
            )
    return pd.DataFrame(rows)


def verify_run(folder):
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    if (
        manifest["status"] != "complete"
        or manifest["data_kind"] != "real"
        or manifest["excluded_models"]
        or manifest["stage"] != "all"
    ):
        raise ValueError("Richiesta arena reale completa senza esclusioni")
    if manifest["run_id"] not in PLAN.read_text(encoding="utf-8"):
        raise ValueError("Run non incluso nel piano fissato")
    destination = Path("reports") / folder.name
    audit = json.loads((destination / "integrity_audit.json").read_text(encoding="utf-8"))
    primary = json.loads((destination / "statistical_review.json").read_text(encoding="utf-8"))
    hashes = {p.name: file_hash(p) for p in folder.iterdir() if p.is_file()}
    if audit["status"] != "passed" or not all(audit["checks"].values()):
        raise ValueError("Audit non superato")
    if primary["predictions_sha256"] != hashes["predictions.parquet"]:
        raise ValueError("Riesame principale riferito a previsioni diverse")
    primary_hash = file_hash(destination / "statistical_review.json")
    config = manifest["config"]
    horizon = config["primary_horizon"]
    if horizon != 5:
        raise ValueError("Il piano fissa cinque sedute")
    predictions = pd.read_parquet(folder / "predictions.parquet")
    part = predictions[predictions.horizon == horizon]
    if part.duplicated(["origin_date", "model_id"]).any():
        raise ValueError("Previsioni duplicate")
    common = part.pivot(index="origin_date", columns="model_id", values="point_prediction")
    if set(common.columns) != set(manifest["model_ids"]) or common.isna().any().any():
        raise ValueError("Campione comune incompleto")
    if part.groupby("origin_date").true_log_return.nunique().ne(1).any():
        raise ValueError("Target diversi tra concorrenti")
    actual = part[part.model_id == "random_walk"].set_index("origin_date").true_log_return
    losses = common.sub(actual, axis=0).abs().sort_index()
    if not np.isfinite(losses.to_numpy()).all():
        raise ValueError("Errori non finiti")
    candidate = losses.mean().idxmin()
    if candidate != primary["winner"]["best_observed"]:
        raise ValueError("Candidato diverso dal riesame principale")
    periods = period_rankings(losses)
    comparisons = len(config["horizons"]) * len(common.columns) * (len(common.columns) - 1) // 2
    alpha = config["evaluation"]["family_alpha"] / comparisons
    opponents = [model for model in losses if model != candidate]
    differences = losses[opponents].sub(losses[candidate], axis=0)
    rows = []
    for block in [5, 20, 60]:
        print(f"Sensibilita: blocco {block}, 100000 repliche", flush=True)
        means = bootstrap_means(
            differences.to_numpy(), block=block, samples=100000, seed=config["seed"]
        )
        limits = np.quantile(means, [alpha / 2, 1 - alpha / 2], axis=0)
        for i, opponent in enumerate(opponents):
            rows.append(
                {
                    "block": block,
                    "candidate": candidate,
                    "opponent": opponent,
                    "mean_loss_advantage": float(differences[opponent].mean()),
                    "ci_low": float(limits[0, i]),
                    "ci_high": float(limits[1, i]),
                    "candidate_better": bool(limits[0, i] > 0),
                }
            )
    sensitivity = pd.DataFrame(rows)
    halves = periods[periods.period.isin(["2020-2022", "2023-2026"])]
    first_in_both = bool(halves[halves.model_id == candidate]["rank"].eq(1).all())
    passed = bool(sensitivity.candidate_better.all() and first_in_both)
    result = {
        "run_id": folder.name,
        "analysis_type": "supplementary_retrospective_not_independent_confirmation",
        "plan_sha256": file_hash(PLAN),
        "analysis_code_sha256": file_hash(Path(__file__)),
        "source_hashes": hashes,
        "primary_review_sha256": primary_hash,
        "horizon": horizon,
        "n": len(losses),
        "candidate": candidate,
        "bootstrap_samples": 100000,
        "blocks": [5, 20, 60],
        "family_comparisons_per_scenario": comparisons,
        "individual_alpha": alpha,
        "first_in_both_periods": first_in_both,
        "supplementary_criteria_passed": passed,
        "primary_verdict_unchanged": primary["winner"],
        "trading_descriptive": trading_summary(pd.read_csv(folder / "trading_metrics.csv")),
        "sensitivity": rows,
        "period_rankings": periods.to_dict(orient="records"),
    }
    if any(file_hash(folder / name) != expected for name, expected in hashes.items()):
        raise RuntimeError("Artefatti modificati durante il controllo")
    if file_hash(destination / "statistical_review.json") != primary_hash:
        raise RuntimeError("Verdetto principale modificato durante il controllo")
    write_json(destination / "robustness_review.json", result)
    periods.to_csv(destination / "robustness_periods.csv", index=False)
    sensitivity.to_csv(destination / "robustness_sensitivity.csv", index=False)
    lines = [
        f"# Verdetto e stabilita — {folder.name}",
        "",
        "Analisi supplementare retrospettiva: non e una nuova conferma indipendente.",
        "Il verdetto principale resta invariato.",
        "",
        f"Candidato con minore MAE a {horizon} sedute: **{candidate}**; n={len(losses)}.",
        f"Criteri supplementari superati: **{'SI' if passed else 'NO'}**.",
        "",
        "## Sensibilita statistica",
        "",
        "Intervalli corretti con famiglia di 135 confronti per scenario; tutti riportati.",
        "Positivo significa vantaggio del candidato. Gli scenari non sono prove indipendenti.",
        "",
        "| Blocco | Avversario | Vantaggio MAE | Limite inferiore "
        "| Limite superiore | Supportato |",
        "|---|---|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row['block']} | {row['opponent']} | {row['mean_loss_advantage']:.6f} "
            f"| {row['ci_low']:.6f} | {row['ci_high']:.6f} | {row['candidate_better']} |"
        )
    lines += [
        "",
        "## Stabilita temporale descrittiva",
        "",
        "Periodi per data di origine; 2026 parziale. Nessuna inferenza aggiuntiva.",
        "",
        "| Periodo | Primo osservato | MAE | Skill vs zero | N |",
        "|---|---|---:|---:|---:|",
    ]
    for row in periods[periods["rank"] == 1].itertuples():
        lines.append(
            f"| {row.period} | {row.model_id} | {row.mae:.6f} "
            f"| {row.skill_vs_zero:+.2%} | {row.n} |"
        )
    lines += [
        "",
        "## Conclusione",
        "",
        "Il candidato supera i criteri supplementari di stabilita retrospettiva."
        if passed
        else "Nessun vincitore affidabile identificato dalle verifiche supplementari.",
        "Non e una prova di equivalenza e non esclude vantaggi in altri contesti.",
        "Conferme nuove richiedono dati futuri o mercati scelti prima dei risultati.",
        "",
        "Trading separato e solo descrittivo:",
        json.dumps(result["trading_descriptive"], ensure_ascii=False, indent=2),
    ]
    (destination / "robustness_review.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()
    if Path(args.run_id).name != args.run_id:
        raise ValueError("run-id non valido")
    review = verify_run(Path("results") / args.run_id)
    print(
        json.dumps(
            {
                key: review[key]
                for key in [
                    "run_id",
                    "candidate",
                    "first_in_both_periods",
                    "supplementary_criteria_passed",
                ]
            },
            indent=2,
        )
    )
