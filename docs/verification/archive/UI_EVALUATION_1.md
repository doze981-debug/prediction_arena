# Evaluation — Attempt 1

## Overall Verdict: PASS

## Overall Assessment

La dashboard esprime un laboratorio di ricerca locale: fondo scuro, accento ciano,
numeri monospaziati, gerarchia leggibile e controlli operativi distinti dalla lettura
dei risultati. Le cinque aree sono coerenti e il passaggio fra dati reali e sintetici
mantiene visibili le limitazioni. La prima versione è utilizzabile come strumento
di ricerca; la presentazione dei risultati può essere semplificata per un pubblico video.

## Scores

| Criterion | Score | Status | Weight | Notes |
|-----------|-------|--------|--------|-------|
| Design Quality | 2/3 | PASS | HIGH | Ciano, superfici scure e indicatori monospaziati formano un'identità coerente da research desk; azioni e risultati sono separati chiaramente. |
| Originality | 2/3 | PASS | HIGH | Scelte editoriali specifiche del benchmark, disclosure sempre presente, tre indicatori con filetti ciano e navigazione per analisi; niente hero o illustrazioni generiche. |
| Craft | 2/3 | PASS | MEDIUM | Desktop e mobile leggibili, buon contrasto del testo primario, controlli ben delimitati; tabelle ampie richiedono scorrimento interno e alcune etichette tecniche rimangono grezze. |
| Functionality | 2/3 | PASS | MEDIUM | Cinque tab funzionanti, selezione modello e run verificata, grafici caricati, manifest checkpoint visibile e nessun errore browser; il verdetto finale non è ancora sintetizzato in primo piano. |

## Evidence and scope

- Verificata l'app Docker reale su `http://localhost:8510`, run
  `real-d9e69373753a0acb`: sei modelli e 31.098 forecast.
- Aperte le tab Panoramica, Forecast, Trading, Modelli e Protocollo.
- Cambio modello Forecast da historical_drift a ridge riuscito senza errore.
- Cambio al run `synthetic-07af08cb1c8699cb` verificato: avviso esplicito
  «SIMULAZIONE SU DATI SINTETICI» sopra le tab.
- Tab Modelli: quattro checkpoint con revisione e stato downloaded, percorso
  montato `/models`, avviso TimesFM3 visibile.
- Responsive controllato a 1440×900, 768×1024, 375×812. A 375 e 768 px,
  `document.documentElement.scrollWidth` coincide con la larghezza viewport:
  nessun overflow orizzontale della pagina. Le tabelle restano contenitori scorrevoli.
- Navigazione sidebar mobile espandibile/richiudibile verificata.
- Scorrimento mobile fino a grafico forecast, legenda, spiegazione, export e footer.
- Browser dev logs: nessun errore registrato durante le verifiche.
- Nessun pulsante che avvia download, benchmark o acquisizioni è stato premuto.
- Viewport ripristinato e run reale/Panoramica ripristinati a fine verifica.

Screenshot salvati in `docs/verification/archive/screenshots/`:

- `desktop-overview.png`
- `desktop-trading.png`
- `desktop-models.png`
- `tablet-forecast.png`
- `mobile-forecast.png`
- `mobile-synthetic.png`

## What's Working Well

- La distinzione tra forecast su indice e trading su SPY è visibile nella UI,
  non relegata alla documentazione tecnica.
- L'avviso sul pretraining è presente sopra le tab e quello sintetico lo sostituisce
  in modo inequivocabile: il run di collaudo non sembra un risultato di mercato.
- Grafici equity e drawdown sono separati e il selettore strategie esplicita le serie.
- Le operazioni costose richiedono un pulsante e non avvengono all'apertura pagina.
- Etichette dei controlli e nomi delle tab sono esposti nell'albero accessibile;
  il selettore modello ha un focus ciano visibile.

## Issues Found

### Issue 1: Il verdetto principale richiede interpretazione della tabella

- **What**: Panoramica espone la classifica e la colonna `evidence`, ma non presenta
  una frase chiara sul vincitore o sull'esito inconcludente.
- **Where**: Sotto gli indicatori iniziali, sopra la classifica.
- **Why it matters**: Per l'obiettivo dell'arena e del video, l'utente deve distinguere
  immediatamente miglior punteggio osservato ed evidenza statistica.
- **Suggested fix**: Leggere `manifest.winner` e mostrare una sintesi in italiano,
  ad esempio «Nessun vincitore convincente; miglior punteggio osservato: Random Forest».
  Modifica non bloccante: la tabella attuale non afferma un vincitore falso.

### Issue 2: Colonne CSV e valori decimali affollano i risultati

- **What**: Intestazioni come `model_id`, `mae_skill`, `ci_low` e metriche trading
  rimangono nei nomi tecnici; rendimenti e copertura sono numeri decimali.
- **Where**: Tabelle Panoramica e Trading; assi `equity`, `date`, `drawdown` dei grafici.
- **Why it matters**: Richiedono più interpretazione e scorrimento, soprattutto su mobile.
- **Suggested fix**: Presentare poche colonne primarie con nomi italiani e percentuali,
  mantenendo tabella tecnica completa ed export in una sezione espandibile.

### Issue 3: Gerarchia heading migliorabile

- **What**: L'h1 è seguito da sezioni h3 create da `st.subheader`.
- **Where**: Titoli delle tab e sezioni principali.
- **Why it matters**: Una gerarchia consecutiva aiuta la scansione con screen reader.
- **Suggested fix**: Usare h2 per le sezioni principali e h3 per le sottosezioni.

## Priority Fixes for Next Attempt

1. Sintesi del verdetto distinta dal miglior punteggio.
2. Tabella leggibile per il pubblico, dettagli CSV in espansione.
3. Heading consecutivi e assi grafici con etichette italiane.

## Should the next attempt REFINE or PIVOT?

REFINE. Direzione coerente e comportamento reale verificato; le migliorie riguardano
la leggibilità della sintesi e la preparazione alla presentazione video, senza
richiedere una nuova struttura.

## Limitations

- Un valutatore di provider diverso non era disponibile fra i modelli abilitati:
  questa è una revisione indipendente tramite un secondo agente dello stesso provider.
- Verifica visiva/manuale e albero accessibile; non è una certificazione WCAG.
- Gli stati di errore operativo e i download non sono stati provocati nel browser,
  per evitare operazioni pesanti o effetti sul lavoro in corso.
- Il QA di algoritmi, dati e simulatore resta distinto dal presente esame UI.

