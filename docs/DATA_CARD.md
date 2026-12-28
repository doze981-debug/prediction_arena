# Dataset

Fonte prototipale: Yahoo Finance attraverso yfinance, dati giornalieri dal
4 gennaio 2010 all'ultima seduta entro il 23 novembre 2026.

`index`: ^GSPC, indice S&P 500 price-only, close non adjusted per i forecast.
`proxy`: SPY, open/close moltiplicati per Adj Close / Close, proxy di total return
per il backtest. Il simulatore usa soltanto gli open adjusted e non mescola
rendimenti economici del proxy con errori di previsione sull'indice.

Ogni estrazione conserva dati raw in cartella dedicata, versione provider,
timestamp UTC, hash SHA256 raw e canonical, trattamento prezzi e audit calendario
XNYS. I raw non vengono sovrascritti. Le revisioni dei prezzi storici non sono
ricostruite point-in-time: conservare il vintage acquisito e dichiarare il limite.

I dati sintetici usano sedute XNYS e seed deterministico, sono conservati in
`data/synthetic`, non aggiornano `data/current.json`, e sono sempre identificati
come collaudo software nei manifest e nei report.

Dataset e pesi non sono inclusi nel codice né automaticamente redistribuiti.
Prima di pubblicare dati o grafici nel video verificare i termini dei fornitori.

