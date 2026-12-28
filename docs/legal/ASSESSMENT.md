# Valutazione preliminare e limiti

Perimetro: laboratorio locale per ricerca su serie aggregate di mercato e backtest.
Nessun account, portafoglio personale, ordine reale, profilazione di persone,
telemetria applicativa o invio delle serie a servizi AI remoti. I pesi sono scaricati
da Hugging Face e l'inferenza è locale; i dati da Yahoo via yfinance.

Esito tecnico preliminare: AMMESSO CON MISURE. Non sono stati identificati casi
d'uso personali nei domini sensibili dell'Annex III; non equivale a certificazione.
GDPR, registro trattamenti, DPIA/FRIA e DPA per dati applicativi personali non sono
attivati da questo perimetro senza dati personali. Le richieste HTTP esterne hanno
metadati tecnici (es. IP) gestiti dai fornitori secondo i loro termini. Rivalutare
prima di aggiungere utenti, analytics, hosting pubblico o broker.

Licenze da verificare per pubblicazione e uso commerciale:
- yfinance è fonte prototipale: conservare snapshot e verificare termini del provider;
  non pubblicare automaticamente il dataset o gli snapshot con il codice.
- Timestral: Apache del codice, Modified MIT dei pesi, testo scaricato con checkpoint.
- Chronos-2: model card Apache-2.0.
- TimesFM3: pesi non commerciali/non produttivi. Il download non autorizza l'uso
  commerciale o un video monetizzato: chiarire il caso con il titolare prima dell'uso.
  Il sistema registra questa limitazione e non ridistribuisce i pesi.

Riferimenti ufficiali verificati durante lo sviluppo:
https://github.com/google-research/timesfm#license-notice-for-pretrained-weights
https://github.com/mistralai/timestral#license
https://huggingface.co/amazon/chronos-2

Audit: manifest con configurazione, revisioni, hash, date, fit cutoff e fallimenti;
nessun segreto nei report. Snapshot e pesi ignorati da git. Config Streamlit senza
statistiche di utilizzo; porta Docker pubblicata solo su localhost.

