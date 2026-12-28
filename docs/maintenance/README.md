# Riordino del progetto — 25 novembre 2026

Successivamente, su richiesta esplicita dell'utente, tutti gli esperimenti e i
report salvati sono stati eliminati. `results/` e `reports/` sono stati svuotati;
vedere `experiment-reset.json`. L'inventario e le verifiche seguenti descrivono
la pulizia precedente al reset. I documenti e il Word restano materiali storici.

## Conservato

Tutti i quattro esperimenti reali, relativi report e audit, entrambi gli snapshot
originali e processati, codice, test, configurazioni e ambiente `.venv`.
I checkpoint esterni in `D:/modelli-llm/prediction-arena` non sono stati toccati.
Il Word finale e il file di blocco della sessione Word aperta sono rimasti al loro posto.

## Riorganizzato

Specifiche in `docs/specs`; verifiche in `docs/verification`; valutazioni e screenshot
della vecchia UI in `docs/verification/archive`. Sorgenti del video preservati in
`deliverables/source`. Percorsi operativi di dati, risultati e report invariati.

## Eliminato

Cache locale di uv e dei controlli, bytecode Python, intermedi di rendering e
temporanei delle valutazioni UI; vecchio collaudo sintetico con dati e report;
audit notebook vuoto e cartella `models` vuota (i pesi reali sono sul disco D).

L'inventario `removed-files.json` riporta circa 4,85 GiB di dimensione logica.
La cache uv può condividere hard link con `.venv`: la riduzione di spazio fisico
può essere inferiore. I dati sintetici possono essere ricreati con la demo.

## Evidenze

- `protected-files.json`: 166 file con SHA256 verificato identico dopo la pulizia.
- `moved-files.json`: spostamenti della documentazione.
- `removed-files.json`: cartelle rimosse, conteggi e dimensioni logiche.
- Nessun collegamento Markdown locale rotto nella documentazione.
- Docker ricostruito; quattro sezioni della dashboard senza eccezioni in AppTest.
- 21 test superati e Ruff senza errori. Restano avvisi di deprecazione NumPy delle
  dipendenze già presenti prima del riordino.
- Mypy superato sui 14 moduli; runtime foundation importabili e CUDA disponibile
  anche dopo la rimozione della cache uv. La cache Mypy è stata rimossa nuovamente
  dopo il controllo. Il tentativo con cache sul dispositivo Windows `NUL` aveva
  causato un errore interno del checker, risolto usando la cache normale.

Gli screenshot archiviati descrivono la versione precedente della UI.
