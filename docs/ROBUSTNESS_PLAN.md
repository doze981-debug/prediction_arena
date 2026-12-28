# Verifiche aggiuntive — piano fissato il 26 novembre 2026

Run: `real-d960a534c96cddfc`. Analisi supplementare retrospettiva: i risultati
principali sono già stati osservati. Non è una nuova validazione indipendente.

## Criteri fissati prima di calcolare le verifiche aggiuntive

1. Ricontrollare l'integrità del run e usare tutti i dieci modelli, sugli stessi
   giorni. Mantenere MAE a cinque sedute come criterio principale.
2. Riportare il ranking descrittivo di ogni anno 2020–2026, includendo il 2026
   parziale, e dei due periodi fissi 2020–2022 / 2023–2026. Non scegliere finestre
   in base al vincitore. I periodi si sovrappongono all'analisi principale e non
   costituiscono nuove prove indipendenti.
3. Riesaminare il candidato con il minore MAE usando bootstrap circolare appaiato,
   100.000 repliche, seed del run, blocchi di 5, 20 e 60 sedute. Stessi indici per
   tutti i confronti di un blocco. Correzione Bonferroni originale: famiglia di
   135 confronti, alpha complessivo 0,05 per scenario. Tutti gli scenari saranno
   mostrati, senza selezionare il più favorevole. Gli scenari sono sensibilità,
   non tre repliche indipendenti né nuovi test confermativi.
4. Conferma supplementare del candidato solo se il vantaggio su tutti gli altri
   è positivo in ogni intervallo corretto dei tre scenari, e se il candidato è
   primo anche in entrambi i sottoperiodi fissi. Questo criterio supplementare
   non modifica il verdetto principale e non prova superiorità fuori campione.
   In assenza dei requisiti: nessun vincitore affidabile identificato.
5. Trading separato: riportare miglior rendimento netto, confronto buy & hold e
   rischio; nessun titolo di vincitore statistico dei profitti da queste analisi.

Nessun nuovo training, scelta di soglie, esclusione di modelli o ricampionamento
dei prezzi per produrre nuove previsioni. Conservare hash dei file sorgente.

La conclusione sarà una decisione esplicita, anche se negativa: un primo in
classifica non viene promosso a vincitore quando le verifiche non lo sostengono.
Conferme indipendenti richiedono nuovi dati o mercati con protocollo fissato
prima dei risultati. Rimane il limite del possibile overlap nel pretraining.

Riferimento metodologico per distinguere selezione di un singolo modello e
insieme non distinguibile: Hansen, Lunde e Nason (2011),
[The Model Confidence Set](https://doi.org/10.3982/ECTA5771).
Questo approfondimento non implementa la procedura MCS del paper.
