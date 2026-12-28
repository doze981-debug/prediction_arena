# Evaluation — dashboard comprehension redesign

## Overall Verdict: PASS

PASS funzionale e di revisione del sorgente, con limite esplicito sul QA visivo:
il browser CUA non è disponibile in questa sessione. Il layout responsive aggiornato
non è stato osservato in screenshot e non viene dichiarato verificato.

## Overall Assessment

La nuova struttura guida il lettore attraverso quattro domande, invece di esporre
subito file e metriche tecniche. La sintesi separa la qualità delle previsioni dal
risultato economico, presenta riferimenti comprensibili e mantiene esplicita
l'assenza di un vincitore predittivo convincente. I controlli di esecuzione sono
ora fuori dal percorso di lettura dei risultati.

## Scores

| Criterion | Score | Status | Weight | Notes |
|-----------|-------|--------|--------|-------|
| Design Quality | 2/3 | PASS | HIGH | Le due schede previsione/trading, distinte da ciano e ambra, e la navigazione in quattro aree definiscono una gerarchia coerente con la domanda dell'arena. |
| Originality | 2/3 | PASS | HIGH | Struttura specifica del confronto, due riferimenti economici/statistici distinti e sintesi derivate dai risultati; nessuna classifica complessiva artificiale. |
| Craft | 1/3 | PASS | MEDIUM | Nomi, unità e colonne sono migliorati; CSS prevede wrapping della navigazione e pannelli senza altezza minima su mobile. Rendering visivo fresco non verificabile senza browser. |
| Functionality | 2/3 | PASS | MEDIUM | Quattro percorsi, filtri, stati sintetico/vuoto, etichette e controllo runtime Docker verificati senza eccezioni. Nessuna operazione pesante attivata. |

## Verification evidence

La verifica è stata eseguita **dopo il rebuild finale** comunicato dal coordinatore,
usando `.venv` e `Streamlit AppTest`, oltre a un controllo nell'immagine Docker
effettivamente avviata su `localhost:8510`.

### Risultati

- Navigazione con le quattro opzioni attese: Risultati, Previsioni, Trading simulato,
  Gestione e metodo.
- Prima schermata: due metriche riassuntive, nessuna tabella tecnica predefinita.
- Risultato predittivo: Random Forest, miglioramento MAE osservato `+2.08%`;
  messaggio esplicito che non emerge un vincitore predittivo convincente.
- Risultato trading: XGBoost, rendimento netto osservato `+164.72%`, con confronto
  in punti percentuali rispetto a buy & hold e avviso «non un vincitore statistico
  sul profitto».
- Le sintesi riusano `forecast_summary` e `trading_summary`; i valori non sono
  scritti a mano nella UI. Il riesame statistico esistente guida il primo verdetto.

### Previsioni

- Orizzonte iniziale di cinque sedute; filtro modificato a dieci senza eccezioni.
- Tabella principale di quattro colonne con nomi leggibili: Modello, Errore medio
  (MAE), Miglioramento vs zero, Evidenza vs rendimento zero.
- Filtri famiglia verificati sul run completo: 4 foundation, 4 classici, 2 riferimenti.
- Nomi foundation corretti e leggibili: Timestral 28M, Timestral 209M, TimesFM 3.0,
  Chronos-2.
- Evidenza di ciascun modello contro la baseline distinta dal verdetto globale.
- Grafico dedicato a un solo modello, con previsione e risultato osservato.
- Metriche probabilistiche e statistiche tecniche in espansioni, con fascia q10–q90
  descritta correttamente come intervallo nominale dell'80%.

### Trading simulato

- Dopo il filtro predittivo a dieci sedute, il trading continua a dichiarare cinque
  sedute: i due controlli non cambiano la stessa simulazione.
- Tre curve iniziali: XGBoost, Timestral 28M, SPY buy & hold. Non sono più selezionate
  tutte le strategie per impostazione predefinita.
- Due grafici: capitale e drawdown; selezione vuota gestita con messaggio comprensibile.
- Tabella principale con cinque colonne: Strategia, Rendimento netto, Rendimento
  annuo (CAGR), Sharpe, Drawdown massimo.
- Unità percentuali corrette: per esempio rendimento XGBoost `164.719856...` nella
  copia di presentazione, mentre il file originale conserva `1.64719856...`.
- Periodo effettivo, esecuzione all'apertura successiva, costi e natura simulata
  dichiarati; statistiche di profitto non ereditano i CI delle previsioni.

### Gestione e metodo

- Pulsanti dati, classici, arena completa, collaudo e checkpoint presenti solamente
  nell'area operativa; nessun pulsante è stato premuto durante il QA.
- Distinzione leggibile tra sei concorrenti classici/riferimenti e dieci dell'arena
  completa. Download distinto da superamento dello smoke test.
- In Docker il pulsante GPU è **disabilitato** perché mancano i runtime opzionali;
  il comando host `.\.venv\Scripts\mdqb.exe run --stage all --device cuda` è visibile.
- AppTest nell'immagine finale: zero eccezioni.
- Endpoint salute container: `ok`; `docker compose ps`: container **healthy**,
  porta pubblicata solamente su `127.0.0.1:8510`.
- Log CLI progressivi e selezione automatica del run terminato preservati nel
  sorgente; non è stato avviato un benchmark per provocarli durante questo QA.

### Stati e identità

- Run sintetico selezionato realmente tramite AppTest: nessuna metrica di vincitore,
  due messaggi «Nessuna classifica sui dati sintetici» e avviso di collaudo.
- Stato vuoto verificato in un contesto AppTest temporaneo senza artefatti:
  nessuna eccezione, nessuna metrica e istruzione per aprire Gestione e metodo.
- Matrice delle etichette verificata senza alterare manifest: arena completa,
  foundation/riferimenti, classici/riferimenti, fallito.

## Issues found and resolved during this review

### Etichetta troppo ampia per i run foundation-only

La prima versione della riorganizzazione chiamava «Arena completa» qualunque run
con almeno un foundation. Dopo la segnalazione, l'implementazione è stata corretta
e l'immagine ricostruita. Il caso foundation più riferimenti ora mostra
«Foundation e riferimenti · 6 modelli»; solamente l'insieme completo di dieci
concorrenti riceve l'etichetta «Arena completa».

### Stato fallito non esplicitato nel nome dell'esperimento

È stato aggiunto il suffisso «fallito» alla selezione degli esperimenti con stato
failed, preservando «in corso» per running. Il caso è stato verificato sul helper
senza creare run fittizi negli artefatti reali.

## Remaining limitations

1. L'inventario CUA corrente restituisce `browsers: []`: niente screenshot fresh a
   1440/768/375 px e niente verifica visiva del wrapping aggiornato. I precedenti
   screenshot in `docs/verification/archive/screenshots/` appartengono alla versione precedente, non a
   questa riorganizzazione; non sono stati rinominati o riutilizzati come nuove prove.
2. La progressione di operazioni lunghe è stata revisionata nel sorgente; non sono
   stati attivati download o benchmark per provarla nel pannello.
3. Non è una certificazione WCAG né una revisione umana indipendente. Un valutatore
   di provider diverso non è disponibile fra i modelli abilitati: controllo tramite
   secondo agente dello stesso provider, con verifiche automatiche dichiarate.
4. Il QA dei dati, dei modelli e del simulatore resta separato da questa valutazione UI.

## Priority fixes for next attempt

Nessuna ulteriore correzione bloccante identificata. Alla prossima disponibilità
del browser, completare screenshot desktop/mobile della versione riorganizzata e
controllare visivamente wrapping della navigazione, schede e leggibilità dei grafici.

## Should the next attempt REFINE or PIVOT?

REFINE. La riorganizzazione risponde al problema di comprensione con domande,
etichette, riferimenti e default più semplici, senza cambiare i risultati numerici
o mescolare la qualità predittiva con il rendimento della simulazione.

