# Prediction Arena · MDQuantLab

Laboratorio locale per confrontare previsioni sull'S&P 500 e una strategia semplice
long/liquidità su SPY. Python 3.12, dashboard Streamlit, risultati Parquet/CSV e report HTML.

## Cartelle del progetto

| Cartella | Contenuto |
|---|---|
| `src/mdq_benchmark/` | Addestramento, inferenza, valutazione e trading |
| `configs/`, `assets/`, `.streamlit/` | Configurazione e stile della dashboard |
| `tests/`, `scripts/` | Test e controlli ripetibili sui risultati |
| `data/raw/`, `data/processed/` | Snapshot originali e dati utilizzati |
| `results/`, `reports/` | Esperimenti reali, report e audit |
| `docs/` | [Indice della documentazione](docs/README.md), specifiche e verifiche |
| `deliverables/` | Word del video e sorgenti in `source/` |
| `imports/user_ml/` | Spazio per notebook e modelli da integrare |
| `.venv/` | Ambiente Python locale, necessario per il benchmark GPU |

I checkpoint sono esterni al progetto, in `D:/modelli-llm/prediction-arena`.
La cache di installazione e i vecchi intermedi temporanei possono essere rigenerati.

## Avvio dell'applicazione

Su Windows, con Docker Desktop avviato, fare doppio clic su
`avvio_dashboard.bat`: ricostruisce e avvia il servizio, attende che sia pronto
e apre il browser su **http://localhost:8510**. Non esegue nuovi benchmark.

```powershell
uv sync --python 3.12 --group dev
docker compose up -d --build
```

Aprire **http://localhost:8510**. La porta è pubblicata solo sul computer locale.
La 8501 era già occupata da un altro servizio e non viene modificata.
La dashboard permette di scaricare dati, eseguire demo e benchmark classici e
scaricare i checkpoint; non avvia operazioni costose all'apertura.

**Lo scopo principale è l'arena completa con i foundation model.** Il pulsante
"Avvia baseline e ML" esegue solo i sei concorrenti classici e di riferimento.
Per includere Timestral 28M/209M, TimesFM3 e Chronos-2, eseguire sull'host:

```powershell
.venv\Scripts\mdqb.exe run --stage all --device cuda
```

Il run completo compare nella stessa dashboard Docker. Se Streamlit è avviato
direttamente nell'ambiente host con i runtime foundation installati, è disponibile
anche il pulsante **Arena completa · GPU**. Al termine di un run avviato dal pannello
i risultati vengono selezionati automaticamente. Per un run avviato da terminale,
premere "Aggiorna elenco" e selezionare il nuovo esperimento.

Gli esperimenti precedenti sono stati eliminati su richiesta: `results/` e
`reports/` ripartono vuoti. Il confronto storico `real-b2460616732e1c76` resta
documentato nei [risultati storici](docs/FULL_BENCHMARK_RESULTS.md), ma i suoi
artefatti non sono più disponibili. Gli script
`scripts/audit_run.py` e `scripts/review_statistics.py` controllano gli artefatti
e affinano i CI del confronto principale senza rigenerare le previsioni.

Il pannello e il report separano **Qualità predittiva** (errore, direzione,
probabilità ed evidenza statistica) da **Trading operativo simulato** (rendimenti
netti, rischio, esposizione e costi). Le due classifiche sono indipendenti:
il verdetto predittivo non si applica ai profitti e non esiste uno score combinato.

La navigazione è organizzata in quattro sezioni:

- **Risultati**: sintesi delle due valutazioni e limiti del confronto.
- **Previsioni**: filtri per orizzonte e famiglia, errori, evidenza e singoli modelli.
- **Trading simulato**: rendimento netto, rischio e confronto con SPY buy & hold;
  inizialmente sono mostrate al massimo tre curve per agevolare la lettura.
- **Gestione e metodo**: esecuzioni, dati, checkpoint e protocollo.

Le metriche complete e i dettagli tecnici restano disponibili nei pannelli espandibili.

Senza Docker, dopo `uv sync`:

```powershell
.venv\Scripts\streamlit.exe run app.py --server.port 8510 --server.address 127.0.0.1
```

## Primo esperimento

```powershell
.venv\Scripts\mdqb.exe data fetch
.venv\Scripts\mdqb.exe data audit
.venv\Scripts\mdqb.exe demo
.venv\Scripts\mdqb.exe run --stage classical_ml
```

`demo` usa dati **sintetici** e lo dichiara in ogni run/report; non dà evidenza sui mercati.
`classical_ml` include random walk, historical drift, Ridge, Random Forest, XGBoost,
LightGBM. Parametri in `configs/experiment.yaml`; soglie trading selezionate sulla
validation prima di generare i forecast del test. Un run completo non si sovrascrive.

## Checkpoint automatici e GPU

```powershell
.venv\Scripts\mdqb.exe models download --all
uv sync --python 3.12 --group dev --extra foundation
.venv\Scripts\mdqb.exe models smoke --model timestral_28m --device cuda
.venv\Scripts\mdqb.exe models smoke --model timestral_209m --device cuda
.venv\Scripts\mdqb.exe models smoke --model timesfm_3 --device cuda
.venv\Scripts\mdqb.exe models smoke --model chronos_2 --device cuda
```

Pesi su Windows in **`D:\modelli-llm\prediction-arena`**, configurabili con variabile
`MDQB_MODEL_DIR`. Docker monta la stessa cartella in `/models`. Il manifest contiene
commit esatto, licenza, dimensione e SHA256 di ogni file. Il downloader riprende
download interrotti e mantiene la revisione già registrata; `--refresh` aggiorna
esplicitamente il pin. I classici vengono addestrati dai dati, non richiedono pesi
preaddestrati scaricati. Nessun pickle/joblib esterno viene deserializzato.

I runtime foundation sono opzionali e vengono eseguiti sull'host per usare CUDA;
l'immagine dashboard contiene dati, ML classici e downloader, non PyTorch.
La prima installazione CUDA richiede diversi GB. Il controllo VRAM rifiuta l'avvio
con meno di 2 GB liberi; ciò non garantisce che ogni configurazione entri in memoria.

Dopo smoke test verificati, il benchmark foundation è un comando esplicito:

```powershell
.venv\Scripts\mdqb.exe run --stage foundation --device cuda
# Per una singola arena con classici e foundation sul medesimo campione:
.venv\Scripts\mdqb.exe run --stage all --device cuda
```

I modelli sono caricati uno alla volta e rilasciati tra esecuzioni. I checkpoint
dei forecast sono per fase/modello; un'interruzione all'interno di un modello
richiede di rigenerare quel modello. Gli adapter nuovi devono superare smoke e
controlli semantici prima di interpretare la classifica completa.

**TimesFM3:** download disponibile, pesi soggetti a licenza non commerciale/non
produttiva. Verificare l'uso previsto, incluso un eventuale video monetizzato.
La possibile contaminazione da pretraining è dichiarata per tutti i foundation.

## Regole dell'esperimento

- 2010–2017: training iniziale; 2018–2019: validation; fit finale ML 2010–2019.
- 2020–23 novembre 2026: test retrospettivo. Orizzonti 1/5/10 sedute; primary 5.
- Indice price-only per i forecast; SPY adjusted open per il simulatore.
- Long/liquidità, ingresso all'open successivo, ribilanciamento ogni 5 sedute,
  nessuna sovrapposizione di esposizioni, costi solo sui cambi di posizione.
- Commissione 1 bp + slippage 2 bp per lato, liquidità allo 0%, capitale 10.000.
- Risultati trading descrittivi, distinti da accuratezza e inferenza statistica.
- Nessun ordine reale e nessun collegamento a broker.

Dettagli: [protocollo](docs/PROTOCOL.md), [licenze e perimetro](docs/legal/ASSESSMENT.md).
La specifica originale resta conservata; il protocollo 1.1 documenta le modifiche
concordate successivamente. Dati Yahoo prototipali: verificare termini prima di
ridistribuire gli snapshot o pubblicare dataset.

## Risultati e verifiche

Ogni run in `results/<run_id>` contiene manifest, protocollo congelato, previsioni,
metriche point/probabilistiche, confronti appaiati, errori per anno, curva equity,
registro decisioni, costi e fallimenti. Report in `reports/<run_id>`.

```powershell
.venv\Scripts\pytest.exe -q
.venv\Scripts\ruff.exe check src tests app.py
.venv\Scripts\mypy.exe src/mdq_benchmark
```

Test: maturazione target, allineamento sedute, alterazione del futuro, mancato
accesso a etichette future, segnali mancanti, costi, tempi di esecuzione, selezione
soglia senza test, integrità snapshot, integrazione completa sintetica.

Notebook utente: inserirli in `imports/user_ml/notebooks`, poi
`mdqb notebooks audit`. L'audit è statico: non esegue celle e non certifica l'assenza
di leakage. L'integrazione dei notebook richiede revisione del codice.

Estensioni ancora separate: refit expanding, multivariato, dati point-in-time del
provider, raccolta prospettica, analisi regimi, robustezza non-overlap completa.

