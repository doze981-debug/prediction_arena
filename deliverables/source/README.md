# Sorgenti del video

- `content.json`: testo da leggere e indicazioni di regia.
- `metrics.json`: valori del benchmark usati nel documento.
- `build.cjs`: generazione del Word, da eseguire dalla radice del progetto.
- `export_metrics.py`: aggiorna i valori dai risultati salvati.
- `check_docx.py`: controllo strutturale del documento generato.

Il generatore usa la libreria `docx` del runtime Codex indicato nel suo import;
su un altro computer occorre adattare quel percorso. Non serve alla dashboard.
Gli intermedi di rendering sono stati eliminati dopo la verifica delle 11 pagine.
