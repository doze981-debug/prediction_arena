# Audit temporale della prima versione

1. Feature calcolate dopo il close t con finestre trailing e lag non negativi.
   `return_lag_1` è il rendimento che termina a t, disponibile al momento del segnale.
2. Target h = differenza tra log-close t+h e t, h in sedute effettive.
3. Training e standardizzazione includono soltanto righe con target_date <= cutoff.
4. Validation termina al 2019: target oltre cutoff esclusi, anche se il dataset li contiene.
5. Ogni richiesta foundation riceve esclusivamente history fino alla data di origine.
6. Soglia trading selezionata sul 2018–2019, poi salvata nel protocollo congelato
   prima di generare previsioni OOS. Calendario dei segnali indipendente dal modello.
7. Ingresso open t+1; posizione mantenuta fino al prossimo ribilanciamento open,
   mai eseguita retroattivamente al close del segnale.
8. Previsioni mancanti causano esclusione/errore, non diventano segnali cash impliciti.
9. Test automatici modificano prezzi/etichette futuri e verificano invarianti sul passato.

Limiti aperti: pretraining foundation non auditabile integralmente, snapshot
Yahoo corrente e aggiustamenti storici SPY non point-in-time, hyperparameter defaults
senza ricerca esaustiva, selection bias possibile nella soglia validation.
Un test software passato non elimina questi limiti empirici.

