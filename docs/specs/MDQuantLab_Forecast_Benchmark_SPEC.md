# MDQuantLab — Financial Forecast Foundation Models Benchmark
**Spec operativa per LLM · v1.0 · 23 novembre 2026**

## 0. Missione e criteri di successo

Costruire un laboratorio locale, riproducibile e rigoroso per confrontare:
- **Foundation models**: Timestral-28M, Timestral-209M, TimesFM 3.0, Chronos-2.
- **ML classici**: XGBoost, LightGBM, Random Forest, Ridge Regression.
- **Baseline**: random walk (rendimento zero) e historical drift (media storica stimata senza futuro).

Benchmark su S&P 500, dati **daily**, orizzonti **1, 5, 10 sedute**, con ranking per accuratezza, qualità probabilistica, robustezza, utilità operativa e costo computazionale.

**Output obbligatori:** previsioni grezze per data/modello/orizzonte; metriche per anno e complessive; grafici fan chart e actual-vs-predicted; tabelle errori/calibrazione; tier list versionata; report metodologico; istruzioni per replicare l'esperimento.

**Non è l'obiettivo** ottimizzare una strategia sul periodo OOS, promettere un edge o assumere che un foundation model preveda bene i mercati solo perché è leader in benchmark generici.

## 1. Limite centrale: che cosa intendiamo per OOS?

- **Training e validazione modelli classici:** dati con timestamp antecedente a 2022-01-01.
- **Periodo di valutazione storico:** 2022-01-03 → ultima seduta disponibile ≤ 2026-11-23. La fine si aggiorna solo con un nuovo `run_id`, non silenziosamente.
- I modelli foundation 2026 sono **pretrained su corpora esterni**: il test 2022–2026 è *holdout rispetto al pipeline locale*, **non OOS garantito rispetto al pretraining originario**. Non chiamarlo "fully unseen" o prova conclusiva di generalizzazione.
- Separare `retrospective_test` da un futuro `prospective_post_release_test`, avviato dopo congelamento di codice, modelli, feature e metriche.
- Nessuna modifica a feature, orizzonti, segnali o tier thresholds dopo aver guardato il test finale senza etichettarla `exploratory`.

## 2. Ambito iniziale e dataset

### 2.1 Strumento
- Strumento primario: **S&P 500 index** (`^GSPC` o fornitore equivalente). **Non confondere indice price-only, SPY adjusted e total return**.
- Primary target: prezzo **close-to-close** su indice, convertito in rendimento; fonte e trattamento dividendi documentati.
- Dati 2000-01-03 → 2026-11-23, fuso orario `America/New_York`, sedute di borsa reali.
- Scaricare con un adapter `DataProvider`; registrare origine, data estrazione, versione, hash SHA256 e contesto adjusted/non-adjusted. Se si usa `yfinance`, trattarlo come sorgente prototipale non definitiva; conservare snapshot immutable.
- Verifiche: data crescente univoca, missing, split/adjustments se si passa a ETF, giorni mancanti, close positivo, outlier, audit delle correzioni storiche.
- Conservare CSV/Parquet raw e canonical, mai modificare raw.

### 2.2 Tempo e disponibilità
- Ogni previsione è generata **dopo il close del giorno t**, con dati disponibili entro t.
- Target per horizon h: `r(t,h) = log(C[t+h]/C[t])`, **h = numero di sedute**, non giorni solari.
- Aggiungere target ausiliario simple return `exp(r)-1` solo per rappresentazione economica, senza cambiare la metrica principale.
- Conservare `origin_date`, `target_date`, `horizon`, `last_available_timestamp`, `data_revision`.
- Nessuna previsione su data per cui `t+h` non esiste: gli ultimi h record non sono valutabili.

### 2.3 Split
- **2000–2018**: fit iniziale ML e feature research.
- **2019–2021**: validation, tuning, scelta iperparametri, calibrazione probabilistica e decision rules.
- **2022–2026**: test retrospettivo finale, mai usato per scegliere parametri.
- Per target sovrapposti ai confini: usare **purging per horizon** e impedire che etichette di training/validation osservino close oltre il relativo cutoff.
- In modalità expanding refit ML in OOS, a ogni refit includere soltanto osservazioni con **target già maturato**, cioè `target_date <= last_available_timestamp`; annotare date di refit. Preparare anche versione `frozen_at_2021` per confronto più rigoroso.

## 3. Esperimenti preregistrati

### E0 — Smoke test (obbligatorio)
- 20–30 origin dates, un modello per volta, piccolo contesto, batch 1.
- Verificare device, dtype, shapes, lunghezze, timestamp, NaN, memoria, output.
- Test di non-leakage su un campione inventato e test di allineamento h=1/5/10.

### E1 — Main benchmark
- **Univariato**: serie close o log-close come input principale ai foundation models; scegliere una rappresentazione primary su validation (non su OOS).
- ML riceve feature **predefinite e ritardate**: lag rendimenti [1,2,5,10,20], vol rolling [5,20,60], momentum [5,20,60], rolling z-score [20,60], drawdown rolling [60], eventualmente day-of-week. Creare documentazione feature e prove anti-leak.
- Per i classici: **direct multi-horizon**, un estimatore per h. Feature standardizzate solo con parametri del fold di training (Ridge soprattutto).
- Previsioni foundation: produrre un path forecast close **da t+1 a t+h**. Ricavare point forecast del **rendimento cumulato** dal forecast mediano al passo h e C[t], **non sommare quantili giornalieri**.
- **Cruciale:** il quantile del prezzo futuro trasformato con `log(Q_price(t+h,q) / C[t])` è il quantile del rendimento cumulato solo per trasformazione monotona con C[t] fissato e prezzo previsto positivo; verificare che l'output del modello sia effettivamente un quantile marginale di `C[t+h]`. Se si usa `log-close` come target, cambiano le regole di inversione. Mai interpolare tacitamente quantili non forniti.
- Horizon 1,5,10. Forecast da ogni seduta OOS, stessi origin dates per tutti.
- Quantili comuni target: [0.1,0.5,0.9]; aggiungere altri solo se supportati e comparabili.
- Prevedere anche versione `weekly_non_overlap` (origini distanziate) come robustness check.

### E2 — Varianti contesto
- Valutare 256, 512, 1024 e 2048 sedute ove supportato dal modello e dalla RAM/VRAM.
- Scegliere lunghezza primary **prima** di leggere OOS (con validation 2019–2021); raccogliere risultati delle altre lunghezze solo come sensitività.
- Registrare esattamente l'uso di context length, padding e troncamento di ogni SDK.

### E3 — Multivariato, solo fase 2
- Estendere a VIX, Treasury yields, oro, USD, altri indici solo dopo E1.
- Audit lag release/revision: usare **point-in-time data** per macro e calendario release.
- Covariate `known_future` solo per eventi realmente noti a t (es. calendario/sessione), **mai future VIX/rendimenti/tassi realizzati**.

## 4. Modelli, integrazioni e ambienti

| id | Tipo | Inizializzazione suggerita |
|---|---|---|
| `timestral_28m` | zero-shot | `TimestralForecaster.from_pretrained("mistralai/Timestral-28M")` |
| `timestral_209m` | zero-shot | `TimestralForecaster.from_pretrained("mistralai/Timestral-209M")` |
| `timesfm_3` | zero-shot | usare API ufficiale corrente del repository TimesFM 3, versione pin |
| `chronos_2` | zero-shot | `Chronos2Pipeline.from_pretrained("amazon/chronos-2", device_map="cuda")` |
| `xgboost` | ML | sklearn-like adapter, direct horizon |
| `lightgbm` | ML | sklearn-like adapter, direct horizon |
| `random_forest` | ML | `RandomForestRegressor` |
| `ridge` | ML | `StandardScaler` + `Ridge` |
| `historical_drift` | baseline | media dei rendimenti giornalieri già osservati × h |
| `random_walk` | baseline | `r_hat(t,h)=0` |

**TimesFM 3.0:** verificare API, checkpoint, backend e come viene abilitata la testa quantilica *nella versione bloccata*; mai assumere che il risultato standard contenga esattamente gli stessi quantili degli altri.

**Chronos-2:** usare API ufficiale `predict_df` o equivalente versionata, salvando quantili richiesti e output raw.

**Timestral:** `forecast(context, prediction_length=h)`; output con 21 livelli quantilici e mediana. Controllare semanticamente input `(B,V,T)` e transposizioni.

**Tutti i foundation models**: niente fine-tuning in E1. Registrare model revision e licenza pesi separatamente dalla licenza del codice; in particolare verificare la licenza del checkpoint TimesFM 3.0 prima di pubblicare pesi, bundle o servizi commerciali.

### 4.1 Hardware e performance
- Target: NVIDIA RTX 5070 Ti, **16 GB VRAM**.
- Caricare i modelli **in sequenza**, iniziare `float32`, batch conservativo, `torch.inference_mode()`, svuotare riferimenti/memoria tra modelli.
- Loggare CUDA, driver, torch, GPU, picco VRAM, RAM, batch size, samples/sec, elapsed wall time. Non promettere che tutte le configurazioni e contesti vadano in 16 GB prima di smoke test.
- Se librerie incompatibili, gestire env separati (`envs/timestral`, `envs/timesfm`, `envs/chronos`, `envs/ml`), comunicando via file Parquet con schema unico.

## 5. Contratto unico di previsione

Codex deve implementare `ForecastAdapter` con:
```python
class ForecastAdapter(Protocol):
    model_id: str
    def predict(self, request: ForecastRequest) -> ForecastResult: ...
```

**Input (`ForecastRequest`)**
- `origin_date`, `horizon`, `history` fino a t, `target_kind`, `frequency`, `context_length`
- `past_covariates` opzionali, `known_future_covariates` opzionali con verifica temporale
- `fit_cutoff`, `seed`, `run_id`

**Output (`ForecastResult`)**
- `model_id`, `model_revision`, `origin_date`, `target_date`, `horizon`
- `predicted_log_return_median`, `q10`, `q50`, `q90` *(nullable se non nativi/non calibrati)*
- `predicted_close_median`, `true_close`, `true_log_return`
- `latency_ms`, `peak_vram_mb`, `status`, `warnings`
- `feature_hash`, `data_hash`, `config_hash`, `model_artifact_hash`

Per i baseline e i modelli ML originariamente point-only, **non inventare** quantili: segnare probabilistic scores `N/A` fino all'aggiunta di un metodo legittimo (residual bootstrap/quantile regressors), calibrato su training/validation. Distinguere esplicitamente `native_quantiles` da `calibrated_quantiles`.

## 6. Integrazione dei notebook Jupyter ML esistenti

L'utente inserirà notebook `.ipynb`, eventuali serializzazioni (`.joblib`, `.pkl`, `.json`, `.ubj`), requirements e dataset/feature definitions in:
```
imports/user_ml/
    notebooks/
    artifacts/
    notes/
```

Codex deve:
1. Inventariare notebook e artifact; documentare quali modelli/feature/target sono realmente implementati.
2. **Non eseguire automaticamente notebook sconosciuti né deserializzare pickle/joblib non fidati**; ispezionare le celle e le dipendenze prima. Gli artifact attendibili possono essere caricati in ambiente isolato.
3. Estrarre solo il codice necessario a `feature_builder`, `fit`, `predict`, senza copiare output temporanei.
4. Conservare i modelli ML dell'utente: **non sovrascrivere notebook originali**. Aggiungere adapter in `src/models/user_ml/`.
5. Audit: target, feature, fit scalers, normalization, timestamp, CV, leakage, random seed e `predict` shape.
6. Adattare i modelli esistenti al `ForecastAdapter`, oppure registrare `excluded` con ragione esplicita se non confrontabili.
7. Prevedere due categorie di ranking: `core_benchmark` (config preregistrata) e `user_ml_extensions` (estensioni, non confondere i leaderboard).
8. Se artifact sono stati fittati anche su dati 2022+, **non usarli come modelli validi OOS**: rifittare da codice su split legittimo o segnare `ineligible`.

Codex non deve richiedere all'utente di riscrivere manualmente i notebook: deve proporre una mappatura automatica e segnalare solo ambiguità reali.

## 7. Protocollo di valutazione

### 7.1 Point forecasts
- MAE e RMSE dei **log-rendimenti cumulati**, per h.
- `MAE_skill = 1 - MAE_model / MAE_random_walk` (valori > 0 migliorano la baseline).
- Directional accuracy e balanced accuracy rispetto a `sign(r_true)`, con gestione esplicita dei rendimenti esattamente zero.
- Bias medio e correlazione predetto/realizzato (secondarie).
- Stesse osservazioni disponibili per tutti i modelli: leaderboard `common_sample`.

### 7.2 Forecast probabilistici
- Pinball loss su q10,q50,q90, mediata con uguale peso.
- Coverage empirica di [q10,q90] (nominale 80%); coverage e ampiezza dell'intervallo.
- Winkler interval score 80%, eventualmente WIS se quantili comparabili.
- Non chiamare "90% interval" la fascia q10–q90 (è **80% nominale**).
- Quantili devono essere non incrociati; in caso contrario riportare `quantile_crossing_rate`, non correggerli senza traccia.
- Valutare calibrated ML e native FM con etichette chiare. **Le metriche probabilistiche NON mettono in classifica gli algoritmi point-only**.

### 7.3 Robustezza
- Metriche aggregate e per anno (2022, 2023, 2024, 2025, 2026 YTD).
- Regimi bull/bear, vol elevata/bassa definiti ex ante con variabili osservabili a t.
- Errori per modello vs baseline su serie temporale appaiata.
- Bootstrap a blocchi o stationary bootstrap su origini OOS; tenere conto della sovrapposizione di h=5/10.
- Intervalli di confidenza su differenze di loss; correzione per confronti multipli o disclosure.
- Semaforo `insufficient_evidence` se CI comprende 0 o campione troppo piccolo.
- Riportare anche fallimenti di inferenza, timeout, missing forecast e copertura del dataset.

### 7.4 Trading utility (separato e secondario)
Pre-registrare su validation 2019–2021, per h=5 inizialmente:
- segnale long/flat/short solo se il forecast supera una soglia tarata prima di OOS; mantenere anche benchmark long-only/flat.
- tutti i modelli stessi costi ipotizzati, esecuzione **al successivo prezzo disponibile**, no execution at close t con segnale calcolato dopo close.
- chiarire indice non direttamente negoziabile: usare eventuale proxy implementabile (SPY o micro futures) per risultati economici; **non confondere il P&L sul proxy con l'errore forecast su indice**.
- metriche Sharpe annualizzato, CAGR ove appropriato, max drawdown, turnover, trade count, costi, exposure.
- evitare ordini giornalieri con posizioni sovrapposte non intenzionali per h=5/10; specificare rebalance schedule e regole di esposizione.
- Non promuovere a tier S un modello solo perché ha avuto più P&L in una configurazione.

## 8. Tier list — regole definibili prima del test

**Non fissare etichette arbitrarie dopo aver osservato il leaderboard.** Salvare le soglie e i pesi in `configs/tier_rules.yaml`, approvati e congelati prima di OOS.

Leaderboard separate:
1. **Point forecasting** (per ciascun h): MAE_skill, RMSE_skill; robustezza.
2. **Probabilistic forecasting** (solo modelli idonei): pinball skill e interval score, coverage deviation e sharpness.
3. **Trading utility**: solo strategia pre-registrata e con riferimento negoziabile.
4. **Efficiency**: throughput, memoria, tempo; non mescolarlo automaticamente con accuracy.

Esempio **proposta iniziale** per point tier:
- S: skill MAE positiva, CI bootstrap della differenza di loss esclude zero a vantaggio del modello, robustezza interannuale.
- A: skill positiva, evidenza non pienamente conclusiva.
- B: sostanziale parità con benchmark.
- C: degrado stabile.
- D: fail di affidabilità, errori molto gravi o dati insufficienti (`not-ranked` preferibile per fallimenti tecnici).

Se non si raggiunge significatività, dichiarare pareggi o tier B; non forzare una classifica totale. Nel report mostrare posizione, score e CI. Strumenti secondari: classifica per anno, per regime, per orizzonte.

## 9. Requisiti qualità, test e riproducibilità

Codex deve scrivere:
- test unitari per calendario trading, alignment, h=1/5/10, target-maturity cutoff, leakage delle features, rolling standardization, quantile conversion;
- test `as-of`: alterare il **futuro** del dataset e verificare che forecast a t rimanga identico;
- test `no-contamination`: ML.fit non vede label che superano cutoff;
- integration tests con mock adapters e un piccolo dataset sintetico;
- smoke test live per ogni foundation model;
- controlli con `ruff`, `pytest`, typing dove utile;
- checkpoint Parquet dei forecast per riprendere run interrotti, `run_id` deterministico/versionato;
- config congelata, seed, pip/uv lock, revision degli checkpoint HF;
- warning esplicito su datalicensing e termini d'uso.

**Non è accettabile:** risultati inventati, benchmark con modelli valutati su date diverse senza segnalarlo, OOS selezionato retrospettivamente per il risultato, quantili generati dalla mediana con euristiche implicite.

## 10. Struttura repository

```text
mdquantlab-forecast-benchmark/
├── README.md
├── pyproject.toml
├── uv.lock
├── .gitignore
├── docs/
│   ├── PROTOCOL.md
│   ├── DATA_CARD.md
│   ├── MODEL_CARDS.md
│   ├── LEAKAGE_AUDIT.md
│   └── RESULTS_TEMPLATE.md
├── configs/
│   ├── experiment.yaml
│   ├── models.yaml
│   └── tier_rules.yaml
├── data/
│   ├── raw/.gitkeep
│   └── processed/.gitkeep
├── imports/user_ml/
│   ├── notebooks/.gitkeep
│   ├── artifacts/.gitkeep
│   └── notes/.gitkeep
├── src/mdq_benchmark/
│   ├── cli.py
│   ├── datasets.py
│   ├── features.py
│   ├── splits.py
│   ├── schema.py
│   ├── run_manager.py
│   ├── evaluation.py
│   ├── visualization.py
│   ├── tiering.py
│   └── models/
│       ├── base.py
│       ├── baselines.py
│       ├── classic_ml.py
│       ├── timestral.py
│       ├── timesfm.py
│       ├── chronos2.py
│       └── user_ml/
├── notebooks/
│   ├── 01_data_quality.ipynb
│   ├── 02_foundation_smoke.ipynb
│   ├── 03_baselines_ml.ipynb
│   ├── 04_walkforward.ipynb
│   └── 05_tier_list_report.ipynb
├── tests/
│   ├── test_splits.py
│   ├── test_features.py
│   ├── test_leakage.py
│   ├── test_quantiles.py
│   └── test_adapters.py
├── scripts/
│   ├── download_data.py
│   ├── audit_user_notebooks.py
│   ├── run_smoke.py
│   ├── run_benchmark.py
│   └── build_report.py
├── results/               # ignorare artefatti pesanti in git
└── reports/
```

## 11. Esempio configurazione

```yaml
project: mdquantlab_forecast_benchmark
protocol_version: "1.0"
asset: sp500_price_index
symbol: "^GSPC"
frequency: "1d"
timezone: "America/New_York"
source: "configurable"
start_date: "2000-01-03"
development_end: "2018-12-31"
validation_end: "2021-12-31"
oos_start: "2022-01-03"
oos_end: "2026-11-23"
horizons: [1, 5, 10]
target: "cumulative_log_return"
forecast_origin: "after_close"
quantiles: [0.1, 0.5, 0.9]
context_candidates: [256, 512, 1024, 2048]
primary_context: 512  # da confermare solo su validation
inference:
  device: "cuda"
  dtype: "float32"
  batch_size: 1
  sequential_models: true
ml:
  fit_mode_primary: "frozen_at_2021"
  refit_mode_secondary: "expanding"
  refit_frequency: "monthly"
  seed: 42
evaluation:
  primary_metric: "mae_skill_vs_random_walk"
  uncertainty: "stationary_block_bootstrap"
  nominal_interval: 0.8
  common_sample: true
```

## 12. CLI e risultati richiesti

CLI desiderata (sintassi da implementare):
```bash
mdqb data fetch --config configs/experiment.yaml
mdqb data audit
mdqb models smoke --model timestral_28m
mdqb models smoke --model timestral_209m
mdqb models smoke --model timesfm_3
mdqb models smoke --model chronos_2
mdqb notebooks audit --path imports/user_ml/notebooks
mdqb run --stage baselines
mdqb run --stage classical_ml
mdqb run --stage foundation
mdqb evaluate --run-id <RUN_ID>
mdqb report --run-id <RUN_ID>
```

Esportare:
- `results/<run_id>/predictions.parquet`
- `results/<run_id>/point_metrics.csv`
- `results/<run_id>/probabilistic_metrics.csv`
- `results/<run_id>/regime_metrics.csv`
- `results/<run_id>/efficiency.csv`
- `results/<run_id>/model_failures.csv`
- `results/<run_id>/tier_list.csv`
- `reports/<run_id>/benchmark_report.html`
- `reports/<run_id>/benchmark_summary.md`

Il report deve includere: metadati del run, distribuzione errori, previsione vs realizzato, fan-chart esemplificativi, rank per anno/orizzonte, CI e limiti, inclusa possibile contaminazione da pretraining.

## 13. Piano di sviluppo Codex (ordine tassativo)

**Fase A — Fondamenta**
1. Scaffold repo, configurazione, package, schema, test e ambiente.
2. Data provider + snapshot + data audit + calendar alignment.
3. Target e split point-in-time, test leakage.
4. Baseline e metriche point; primo report reale usando baseline.

**Fase B — ML classici**
5. Feature engineering senza leakage.
6. Ridge, Random Forest, XGBoost, LightGBM.
7. Validation/tuning 2019–2021; congelamento configurazione.
8. Auditor `imports/user_ml` e integrazione notebook dell'utente quando disponibili.
9. Esecuzione test 2022+ solo dopo congelamento.

**Fase C — Foundation**
10. Adapter Timestral 28M e 209M, smoke test GPU.
11. Adapter TimesFM 3.0; test API versione corrente, quantile head e device.
12. Adapter Chronos-2; smoke test GPU.
13. Normalizzazione output, conversione target, checks quantili.
14. Walk-forward con checkpoint e profilo prestazioni.

**Fase D — Analisi**
15. Score point e probabilistici; verifica `common_sample`.
16. Test statisticamente corretti per orizzonti sovrapposti; regimi; robustness.
17. Tier list con criteri preregistrati e report HTML/Markdown.
18. Solo dopo: trading utility e multivariate E3.

Per ogni fase Codex deve: implementare → testare → mostrare esito → aggiornare docs e changelog. Non eseguire l'intero benchmark pesante come primo passo e non saltare il quality gate.

## 14. Prompt iniziale da incollare in Codex

> Leggi `MDQuantLab_Forecast_Benchmark_SPEC.md` come fonte primaria dei requisiti. Crea il repository seguendo la Fase A e **non partire dal benchmark completo**. Usa Python >= 3.10, package `src/`, test `pytest`, `ruff` e config YAML. Implementa prima data provider, snapshot, split point-in-time, target, baseline, metriche e test di leakage. Metti codice eseguibile e non mock di risultati. Mantieni input e output standardizzati in modo che Timestral, TimesFM 3.0, Chronos-2 e i notebook ML esistenti siano integrabili senza modificare il core. Terminata Fase A, produci elenco file, comandi esatti per eseguire i test, problemi aperti e una proposta dei prossimi commit. Non cambiare scelte metodologiche senza evidenziarlo nel documento.

## 15. Riferimenti primari da verificare e pinnare

- Timestral: https://github.com/mistralai/timestral
- Timestral checkpoint: https://huggingface.co/mistralai/Timestral-28M e https://huggingface.co/mistralai/Timestral-209M
- TimesFM 3.0: https://github.com/google-research/timesfm
- Chronos-2: https://github.com/amazon-science/chronos-forecasting
- Chronos-2 checkpoint: https://huggingface.co/amazon/chronos-2

**Nota licenze:** fare un audit esplicito delle licenze **dei singoli pesi** e delle dipendenze nella fase A/C. La licenza open source del repository non implica automaticamente uguali permessi per pesi, commercializzazione e redistribuzione.

---

## Definition of done

Il progetto è completo quando un utente può clonare la repository, procurarsi i dati conformemente alle licenze, eseguire un run con config versionata, verificare ogni previsione rispetto all'informazione disponibile alla sua data, aggiungere un nuovo notebook ML attraverso un adapter e rigenerare il report/tier list senza modifiche manuali ai risultati. Nessuna posizione nella tier list viene attribuita prima dell'esecuzione e della verifica dei dati.
