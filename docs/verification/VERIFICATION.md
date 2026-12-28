# Verifica della versione 0.1.0 · 24 novembre 2026

## Aggiornamento · 25 novembre 2026

Separazione delle valutazioni: pannello e report mostrano due sezioni e due
riepiloghi indipendenti. Verifica AppTest sul run completo: Random Forest primo
per MAE a cinque sedute, XGBoost primo tra le strategie da forecast per rendimento
netto; cambiare l'orizzonte predittivo non altera i risultati trading. Le metriche
economiche non compaiono nella sezione forecast e i CI predittivi non vengono
attribuiti al profitto. 21 test passati, ruff/mypy puliti, Docker aggiornato.
SHA256 delle previsioni coincidente con quello del riesame statistico originale.
Tutti i cinque report già completati sono stati rigenerati senza inferenza.

Il benchmark completo è stato eseguito sull'host CUDA, run
`real-b2460616732e1c76`, usando lo snapshot reale acquisito dall'utente.

- Dieci modelli: baseline, quattro ML classici e tutti e quattro i foundation.
- 51.830 previsioni di test, 14.930 di validazione; nessuna esclusione.
- 20.732 righe probabilistiche native nel test, nessun quantile mancante/incrociato.
- Audit indipendente: 74 controlli passati su campione comune, date, target,
  revisioni dei pesi, trasformazione prezzi e timing dei segnali trading.
- Riesame del primary h=5 con 100.000 repliche bootstrap e correzione per 135
  confronti: miglior MAE osservato Random Forest, nessun vincitore supportato.
- Pulsante arena completa host CUDA, avanzamento live e selezione automatica del
  run terminato verificati tramite AppTest. Il test del pulsante completo ha
  riutilizzato il run in cache, senza duplicare il calcolo GPU.
- Docker ricostruito dopo le modifiche del pannello; ruff e mypy passati.

Dettagli in `docs/FULL_BENCHMARK_RESULTS.md` e
`reports/real-b2460616732e1c76/benchmark_report.html`. Audit e riesame JSON/CSV
sono nella stessa cartella del report. Le informazioni sotto documentano lo
stato precedente del 24 novembre e non sostituiscono questo aggiornamento.

## Esiti osservati

- `pytest -q`: 18 test passati; presenti warning di deprecazione NumPy/pandas
  nelle dipendenze di calendario, nessun test fallito o saltato.
- `ruff check src tests app.py`: passato.
- `mypy src/mdq_benchmark`: nessun problema su 13 moduli.
- Streamlit AppTest con run popolato: cinque tab, zero eccezioni.
- Browser reale: cinque sezioni, cambio modello/run e stato sintetico verificati;
  viewport 1440/768/375 px senza overflow pagina. Rapporto UI separato.
- Docker ricostruito e avviato: `prediction-arena-arena-1` healthy,
  `127.0.0.1:8510`. Il servizio preesistente sulla 8501 non è stato modificato.
- Dataset reale verificato: 4249 sedute, 2010-01-04 → 2026-11-23, indice/proxy
  allineati, nessun outlier con log-rendimento assoluto >20%.
- Run reale completato **nel container aggiornato**: `real-e17cebb9130b2fa2`.
  Sei concorrenti, nessun modello escluso, report e backtest generati.
- Quattro checkpoint su `D:/modelli-llm/prediction-arena`, circa 2.75 GB decimali;
  SHA256 e revisioni nel manifest, stessa cartella letta dal container.
- Quattro smoke GPU superati, 20 origini × h=1/5/10 = 60 forecast per modello,
  240 totali. RTX 5070 Ti, PyTorch 2.11.0+cu128, risultati sintetici funzionali.

| Modello | Mediana latenza smoke ms | Picco allocato GPU MB |
|---|---:|---:|
| Timestral 28M | 18.73 | 116.2 |
| Timestral 209M | 40.61 | 813.5 |
| TimesFM 3 | 64.84 | 1271.3 |
| Chronos-2 | 13.81 | 465.6 |

Sono misure di smoke batch 1 e contesto 256, con caricamento separato: non sono
il benchmark prestazionale principale. File JSON integrali in reports/smoke_*.json.
Warning SDK osservati: torch_dtype deprecato in Transformers; avviso Windows
su redirect del multiprocessing. Gli smoke sono comunque terminati con esito positivo.

## Perimetro della verifica al 24 novembre, prima del run completo

Il benchmark storico completo dei quattro foundation model **non è stato eseguito**.
Il run reale disponibile riguarda baseline e classici; gli smoke non assegnano
posizioni o dimostrano capacità predittiva. Il comando per una singola arena
completa è `mdqb run --stage all --device cuda` sul runtime host foundation.

Ollama e il suo worker sono stati fermati su richiesta dell'utente. Dopo gli smoke
la GPU risultava con 14671 MiB liberi; le applicazioni di sistema restano aperte.

