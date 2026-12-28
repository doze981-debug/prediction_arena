# Dal punto 5: controlli aggiuntivi e verdetto — 26 novembre 2026

Run completo: `real-d960a534c96cddfc`, S&P 500, MAE principale a cinque sedute.

## Decisione

**Nessun vincitore predittivo affidabile identificato da questo esperimento.**
Random Forest ha il minor MAE complessivo osservato, ma non supera i criteri
supplementari fissati prima di calcolare queste verifiche. Non e una prova
di equivalenza, inutilita o impossibilita di prevedere il mercato.

## Evidenze raccolte

- Audit degli artefatti superato, tutti i concorrenti sul campione comune.
- 1.728 origini a cinque sedute. Previsioni, soglie e campione non modificati.
- Primo osservato nel 2020–2022: media storica (`historical_drift`).
- Primo osservato nel 2023–2026: Random Forest.
- Primi osservati per anno: Timestral 28M (2020), TimesFM (2021), rendimento zero
  (2022), Random Forest (2023), TimesFM (2024 e 2025), LightGBM (2026 parziale).
- Bootstrap appaiato a blocchi di 5, 20 e 60 sedute, 100.000 repliche per scenario:
  tutti i 27 intervalli corretti del vantaggio di Random Forest includono zero.
  Le variazioni non producono quindi un vincitore affidabile. Il controllo con
  blocco 20 riproduce i limiti del riesame principale, entro precisione numerica.

Gli ordinamenti per anno e sottoperiodo sono descrittivi, non vittorie
statisticamente dimostrate. Gli scenari bootstrap sono verifiche di sensibilita
sugli stessi dati, non nuove prove indipendenti. La correzione originale resta
di 135 confronti per scenario; il verdetto principale non e stato riscritto.
Le previsioni a cinque sedute si sovrappongono: non sono 1.728 prove indipendenti.

## Trading separato

Miglior rendimento netto osservato: XGBoost, +164,72%; SPY buy & hold: +144,21%.
Differenza +20,51 punti percentuali. Drawdown XGBoost: -26,16%.
Sono risultati descrittivi della strategia simulata; nessun vincitore statistico
dei profitti viene assegnato. Non risolvono il confronto sulla precisione.

## Copione sostitutivo del punto 5 — circa un minuto

SCHERMO: esito audit, poi tabella dei primi osservati per periodo in
`reports/real-d960a534c96cddfc/robustness_review.md`.

> Prima di assegnare il titolo, abbiamo controllato che il risultato reggesse
> anche a qualche verifica in piu. I dati e le previsioni sono rimasti gli stessi.
>
> Random Forest e primo sull'intero periodo. Dividendo pero il test in due parti,
> nel primo periodo prevale la semplice media storica, nel secondo Random Forest.
> Anche guardando i singoli anni, il primo posto cambia.
>
> Abbiamo poi ripetuto il controllo statistico con tre impostazioni temporali
> diverse. Nessuna conferma un vantaggio convincente di Random Forest su tutti
> gli avversari.
>
> Il verdetto e quindi chiaro: in questo esperimento nessun modello si guadagna
> il titolo di vincitore affidabile. Abbiamo un primo nella classifica complessiva,
> ma non una superiorita confermata dalle verifiche. Per una conferma nuova
> servira un test su dati futuri, con le regole fissate in anticipo.

## Riproduzione

```powershell
.\.venv\Scripts\python.exe -B scripts/audit_run.py --run-id real-d960a534c96cddfc
.\.venv\Scripts\python.exe -B scripts/verify_robustness.py --run-id real-d960a534c96cddfc
```

Piano: [ROBUSTNESS_PLAN.md](ROBUSTNESS_PLAN.md).
Artefatti: [report](../reports/real-d960a534c96cddfc/robustness_review.md),
JSON con hash, CSV delle classifiche temporali e CSV degli intervalli.

Per il problema generale della selezione tra molti modelli: Hansen, Lunde e
Nason (2011), [The Model Confidence Set](https://doi.org/10.3982/ECTA5771).
Questo approfondimento mantiene il bootstrap gia usato nel progetto e non
implementa il test MCS. Metodo aggiuntivo scelto dopo aver visto il risultato
principale: nessuna pretesa di preregistrazione dell'intero esperimento.
