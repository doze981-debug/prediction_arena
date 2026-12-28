# Protocollo 1.1 — decisioni congelate prima del test

Aggiorna la specifica 1.0 con le decisioni concordate nella chat:

- Storico dal 2010; training iniziale fino al 2017, validation 2018–2019.
- Dopo validazione, fit finale ML 2010–2019. Test retrospettivo dal 2020 al 23 novembre 2026.
- Purging per target maturato entro cutoff e stage. Orizzonti 1/5/10 sedute.
- Primary: MAE a 5 sedute. Parametri ML fissati in YAML; nessun tuning OOS.
- Foundation zero-shot su log-close, context 512 preregistrato; è un default operativo,
  non una lunghezza ottimizzata su validation. Pesi pinnati a commit immutabile.
  Chronos usa predict_quantiles su array, senza timestamp di calendario artificiali;
  quantili richiesti solo se nativi. TimesFM3 usa symmetric_averaging=False,
  sort_quantiles=False e make_positive=False; Timestral usa i default del proprio SDK.
  Il conteggio di quantile crossing rimane osservabile, senza riparazione locale.
- Forecast close-to-close di ^GSPC price-only. Point estimate distinta da mediana.
- Trading secondario su SPY adjusted open: long/liquidità, nessuna leva.
  Segnale dopo close t, ingresso open t+1, termine blocco open t+6 per h=5.
  Ribilanciamento ogni cinque sedute, calendario ancorato al primo giorno dello stage.
  Posizioni consecutive long rimangono aperte; costi solo sui cambi di esposizione,
  con liquidazione finale. Campione trading usa solo blocchi completi.
- Costi di default: commissione 1 bp e slippage 2 bp **per lato**, ipotesi modificabili
  solo creando un nuovo run. Liquidità: rendimento 0%; niente finanziamento o fiscalità.
- Soglia per modello scelta su validation per rendimento netto; tie-break soglia minore.
  La selezione può sovra-adattarsi alla validation: nessun risultato trading è una promessa.
- Buy & hold usa stesso proxy, date iniziali/finali e costi di ingresso/uscita.
- Prezzi adjusted come proxy di reinvestimento dividendi: non è un registro cash dei
  dividendi, e gli aggiustamenti odierni non ricostruiscono ogni vintage point-in-time.
- Drawdown e Sharpe calcolati su equity alle aperture; rischio intraday non misurato.
- Bootstrap circolare a blocchi di 20 sedute, almeno h, CI con Bonferroni sull'insieme
  dei confronti modello/modello e degli orizzonti; 1000 repliche, interpretare con cautela
  le code dei CI corretti. Report n e coverage; minimo 100 osservazioni, coverage 98%.
- Assenza di evidenza non dimostra equivalenza. Vincitore solo se batte tutti gli
  altri concorrenti idonei nei confronti corretti sul primary; nessun titolo generale.
- Gli esclusi e i loro errori restano nel manifest. Nessun vantaggio è attribuito
  a modelli mai eseguiti. Dati sintetici non producono verdetti finanziari.
- Possibile contaminazione del test da pretraining FM: mai dichiarare fully unseen.
- Nessuna modifica silenziosa del test: hash configurazione, dati e codice nel run-id.

Questa prima versione non include refit expanding, multivariato, test prospettico,
regimi o tier S/A/B arbitrari. Le estensioni richiedono protocollo/versione nuovi.

## Presentazione separata delle due valutazioni

- **Qualità predittiva**: errore dei rendimenti dell'indice, MAE/RMSE e relative
  skill, direzione, probabilità, CI e confronti appaiati. Il verdetto statistico
  principale riguarda soltanto il forecasting a cinque sedute.
- **Trading operativo simulato**: rendimento netto totale e CAGR, Sharpe,
  drawdown, turnover, esposizione, operazioni e costi sul proxy SPY. L'ordine per
  rendimento netto è descrittivo ex post; non è un test di superiorità del profitto.
  Buy & hold e la baseline liquidità sono riferimenti separatamente etichettati.
- La strategia da forecast col maggior rendimento viene indicata solo per periodi
  iniziali/finali uguali. Non viene costruito un punteggio combinato tra MAE e P&L.
- La presentazione introdotta dopo il run completo non modifica forecast, soglie,
  costi, periodi o risultati statistici. I run sintetici non assegnano vincitori.

