@echo off
setlocal
cd /d "%~dp0"
if errorlevel 1 goto :errore

where docker >nul 2>&1
if errorlevel 1 (
    echo Docker non trovato. Installa Docker Desktop e riprova.
    goto :errore
)

docker info >nul 2>&1
if errorlevel 1 (
    echo Avvia Docker Desktop, attendi che sia pronto e riprova.
    goto :errore
)

echo Avvio e aggiornamento della dashboard. Attendi...
docker compose up -d --build --wait --wait-timeout 120 arena
if errorlevel 1 goto :errore

echo Dashboard disponibile su http://localhost:8510
echo Il servizio rimane attivo anche chiudendo questa finestra.
start "" "http://localhost:8510"
endlocal
exit /b 0

:errore
echo.
echo Avvio non completato. Controlla il messaggio precedente.
pause
endlocal
exit /b 1
