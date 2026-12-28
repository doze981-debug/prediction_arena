# Modelli

## Baseline e classici

- Random walk: rendimento previsto zero, quantili non disponibili.
- Historical drift: media expanding dei log-rendimenti osservati fino a t, per h.
  Si aggiorna con le osservazioni già disponibili nel test; non usa target futuri.
- Ridge: StandardScaler fittato soltanto sul training purged + Ridge alpha 100.
- Random Forest: 100 alberi, max depth 5, min leaf 20, seed 42.
- XGBoost: 100 alberi, max depth 3, learning rate .03, seed 42.
- LightGBM: 100 alberi, max depth 3, 7 foglie, learning rate .03, seed 42.

I classici hanno un estimatore diretto per orizzonte. Fit iniziale fino al 2017
per validation; fit finale fino al 2019 per test. I parametri sono default
preregistrati, non sono presentati come ottimi. I point estimate non vengono
etichettati come mediane e non ricevono quantili artificiali.

## Foundation

| ID | Checkpoint | Revisione iniziale registrata |
|---|---|---|
| timestral_28m | mistralai/Timestral-28M | 49b26409ac87b5935539a5d8ffe7f397b720db47 |
| timestral_209m | mistralai/Timestral-209M | 9874d252ab0aae16f7f7c999f98f98d6ad7d8365 |
| timesfm_3 | google/timesfm-3.0-pytorch | 43046b85ec22d584a13f8098c2ed39c889e129c2 |
| chronos_2 | amazon/chronos-2 | 29ec3766d36d6f73f0696f85560a422f50e8498c |

La fonte effettiva è `D:/modelli-llm/prediction-arena/model_manifest.json`, non
questa tabella: un aggiornamento esplicito crea revisioni nuove senza cancellare
i pesi precedenti. SHA256 di ogni file registrato e verificato prima del caricamento.

Input univariato log-close, zero-shot, contesto 512 per benchmark e 256 per smoke,
float32, batch 1. Quantili marginali terminali q10/q50/q90 convertiti sottraendo
log C[t]. Nessun fine-tuning. Le librerie vengono da package ufficiali e dal
repository ufficiale Timestral; `uv.lock` pinna dipendenze e commit del codice.
I repository dei pesi non vengono eseguiti come codice Python remoto.

Licenze pesi distinte da codice: Timestral Modified MIT; Chronos-2 Apache-2.0;
TimesFM3 non commerciale/non produttiva. Dettagli nel documento legal.

Risultati degli smoke test sono in `reports/smoke_<model_id>.json`; l'assenza
del file significa che il modello non è ancora verificato nell'ambiente corrente.
Un download completato non implica uno smoke passato o un risultato nel benchmark.

