# Changelog

## 0.1.1 · 2026-11-25

- Cartelle riordinate: specifiche e verifiche in sottocartelle di `docs`, sorgenti
  del video in `deliverables/source`; rimossi cache, intermedi e vecchio collaudo
  sintetico. Conservati tutti gli esperimenti reali e gli snapshot originali.
- Dashboard riorganizzata in Risultati, Previsioni, Trading simulato e Gestione e
  metodo; etichette italiane, filtri espliciti e grafici iniziali con poche curve.
- Tabelle essenziali in primo piano, metriche complete e controlli nei dettagli.
- Due valutazioni esplicite in pannello e report: qualità predittiva e trading
  operativo simulato, con riepiloghi e classifiche indipendenti. Riesame dei CI
  conservato nella sola sezione predittiva anche quando il report viene rigenerato.
- 21 test; verificata indipendenza dei due ordinamenti e delle selezioni di orizzonte.

- Comando esplicito dell'arena completa GPU nella dashboard host con runtime
  foundation; indicazione del comando host quando il pannello gira nel container.
- Selezione automatica dei risultati dopo esecuzione dal pannello.
- Stato del run in corso con conteggio checkpoint di validazione e test.

## 0.1.0 · 2026-11-24

- Prima implementazione di data provider con snapshot e audit, feature causali,
  target a sedute, split purged, baseline e quattro modelli classici.
- Trading long/liquidità su SPY, soglie validation, next-open, turnover e costi.
- Dashboard locale, report HTML, run versionati, confronti bootstrap e test leakage.
- Download automatico dei quattro checkpoint in D:/modelli-llm/prediction-arena,
  revisioni immutabili, SHA256 e manifest licenze; runtime foundation opzionali.
- Protocollo aggiornato agli split 2010–2019 / 2020–2026 concordati in chat.

