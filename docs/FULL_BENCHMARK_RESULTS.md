# Arena completa · esito del 25 novembre 2026

Run: `real-b2460616732e1c76`. Snapshot: `data/processed/b715f0c5c2e3a2ef`.
Training iniziale 2010–2017, validation 2018–2019, fit finale ML fino al 2019.
Test retrospettivo 2020-01-02 → 2026-11-23; orizzonti 1/5/10 sedute.
Foundation zero-shot con contesto 512, log-close, checkpoint locali pinnati.

Tutti e dieci i concorrenti hanno completato il run senza esclusioni:
51.830 forecast di test e 14.930 di validazione. Campione comune al 100%:
1732 origini a h=1, 1728 a h=5, 1723 a h=10.

## Confronto principale: MAE a cinque sedute

Skill positiva significa riduzione dell'errore rispetto al random walk.
L'ordine seguente è descrittivo e non dimostra differenze statisticamente certe.

| Modello | MAE skill vs random walk |
|---|---:|
| Random Forest | +2,08% |
| XGBoost | +1,55% |
| Historical drift | +1,51% |
| LightGBM | +1,35% |
| Ridge | +1,24% |
| Timestral 28M | +1,07% |
| Timestral 209M | +1,02% |
| Random walk | 0,00% |
| Chronos-2 | −2,02% |
| TimesFM 3.0 | −3,19% |

Random Forest ha il migliore punteggio osservato. Tuttavia nessuno dei nove CI
corretti del suo vantaggio rispetto agli altri concorrenti esclude zero.
**Non emerge un vincitore unico supportato dai dati.** Questo non dimostra
equivalenza né superiorità generale dei modelli classici.

Riesame: bootstrap circolare a blocchi di 20 sedute, 100.000 repliche, seed 42,
correzione Bonferroni sull'insieme di 135 confronti tra coppie e orizzonti.
Sono rimasti invariati forecast, soglie e campione. I CI iniziali a 1000 repliche
restano nei CSV grezzi; il riesame del primary è salvato separatamente con SHA256
del file delle previsioni e del codice di revisione.

## Probabilità: coverage dell'intervallo nominale 80%, h=5

| Modello | Coverage osservata |
|---|---:|
| Timestral 28M | 79,40% |
| Timestral 209M | 78,59% |
| TimesFM 3.0 | 78,36% |
| Chronos-2 | 70,43% |

Nessun quantile incrociato o mancante nelle 20.732 righe probabilistiche del test.
Coverage da sola non elegge il migliore: leggere anche pinball loss, ampiezza e
interval score nel CSV probabilistico. I classici point-only non vengono inseriti
in questa classifica.

## Verifiche e ripetizione

L'audit indipendente ha superato 74 controlli, inclusi date comuni, target,
revisioni, prezzi/return e timing delle operazioni. Le curve e metriche trading
sono una valutazione separata, con costi e soglie scelti prima del test.

```powershell
.venv\Scripts\mdqb.exe run --stage all --device cuda
.venv\Scripts\python.exe scripts/audit_run.py --run-id real-b2460616732e1c76
.venv\Scripts\python.exe scripts/review_statistics.py --run-id real-b2460616732e1c76
```

Il primo comando riutilizza il run completo se dati, codice e configurazione
coincidono; una modifica dell'identità genera un altro run. I due script operano
sui forecast già salvati senza ripetere l'inferenza.

Possibile contaminazione da pretraining: questo test è holdout locale e non
garantisce dati sconosciuti ai foundation model. Snapshot Yahoo prototipale e
backtest su SPY adjusted open, con rischio intraday non misurato. Verificare le
licenze prima della pubblicazione, in particolare i pesi TimesFM3 per uso commerciale.
# Nota sul reset del progetto

Gli artefatti degli esperimenti descritti in questa pagina sono stati eliminati
il 25 novembre 2026 su richiesta dell'utente. Questa pagina è un resoconto storico;
non rappresenta risultati attualmente caricabili nella dashboard. Per ripartire,
eseguire un nuovo benchmark sui dati e checkpoint conservati.

