#!/usr/bin/env bash
# SPIEGAZIONE IN ITALIANO: prova rapida end-to-end verso un server LedgerLite già avviato.
# Attende /health, crea Cassa e Vendite, registra una scrittura da 42,50 €, controlla il saldo, la storna e verifica che tutto torni coerente.
# Attiva la modalità rigorosa: il primo comando fallito, una variabile non definita o un errore in una pipeline interrompe lo script.
set -euo pipefail

# Imposta l’indirizzo base ricevuto come primo argomento; se manca usa il server locale sulla porta 8000.
BASE_URL="${1:-http://localhost:8000}"
# Definisce una funzione di supporto: riceve JSON da standard input, lo decodifica con Python e stampa il campo richiesto.
json() { python3 -c "import sys, json; print(json.load(sys.stdin)$1)"; }
# Definisce una funzione che invia una richiesta POST con corpo JSON all’endpoint specificato.
post() { curl -fsS -X POST "$BASE_URL$1" -H 'Content-Type: application/json' -d "$2"; }

# Stampa un messaggio per mostrare quale controllo è in corso o che lo smoke test è terminato.
echo "Waiting for $BASE_URL/health ..."
# Inizializza a falso il flag che indica se il servizio è pronto.
ready=0
# Ripete il controllo un numero massimo di volte, così il servizio ha tempo di avviarsi.
for _ in $(seq 1 30); do
  # Interroga /health; se la risposta riesce imposta ready e interrompe il ciclo di attesa.
  if curl -fsS "$BASE_URL/health" > /dev/null 2>&1; then ready=1; break; fi
  # Attende un secondo prima di riprovare il controllo di disponibilità.
  sleep 1
done
# Se il flag è ancora falso dopo i tentativi, termina con errore perché il servizio non è diventato raggiungibile.
[ "$ready" = 1 ] || { echo "service did not become healthy" >&2; exit 1; }

# Crea una parte casuale nel codice dei conti, evitando collisioni se lo script viene eseguito più volte sullo stesso database.
suffix="$(date +%s)$RANDOM"
# Crea il conto Cassa tramite POST /accounts e salva l’ID restituito dal server.
cash=$(post /accounts "{\"code\":\"CASH$suffix\",\"name\":\"Cash\",\"type\":\"asset\"}" | json '["id"]')
# Crea il conto Vendite tramite POST /accounts e salva il relativo ID.
sales=$(post /accounts "{\"code\":\"SALES$suffix\",\"name\":\"Sales\",\"type\":\"income\"}" | json '["id"]')

# Registra una scrittura bilanciata: Dare Cassa e Avere Vendite per 42,50 €. Salva l’ID della Transaction creata.
tx=$(post /transactions "{\"date\":\"2020-01-01\",\"description\":\"smoke\",\"postings\":[
  # Esegue il passaggio operativo indicato dal comando; i valori tra virgolette sono i dati inviati al programma o all’API.
  {\"account_id\":\"$cash\",\"side\":\"debit\",\"amount\":\"42.50\"},
  # Esegue il passaggio operativo indicato dal comando; i valori tra virgolette sono i dati inviati al programma o all’API.
  {\"account_id\":\"$sales\",\"side\":\"credit\",\"amount\":\"42.50\"}]}" | json '["id"]')

# Richiede il saldo del conto Cassa e legge dal JSON il campo balance.
balance=$(curl -fsS "$BASE_URL/accounts/$cash/balance" | json '["balance"]')
# Confronta il saldo restituito con 42,50 €; se differisce interrompe lo smoke test.
[ "$balance" = "42.50" ] || { echo "unexpected balance: $balance" >&2; exit 1; }

# Chiede all’API di stornare la scrittura appena registrata; lo storno è una nuova Transaction con movimenti opposti.
post "/transactions/$tx/reverse" '{}' > /dev/null
# Richiede il saldo del conto Cassa e legge dal JSON il campo balance.
balance=$(curl -fsS "$BASE_URL/accounts/$cash/balance" | json '["balance"]')
# Esegue il passaggio operativo indicato dal comando; i valori tra virgolette sono i dati inviati al programma o all’API.
[ "$balance" = "0.00" ] || { echo "balance not zero after reversal: $balance" >&2; exit 1; }

# Richiede il bilancio di verifica e legge il campo booleano balanced.
balanced=$(curl -fsS "$BASE_URL/reports/trial-balance" | json '["balanced"]')
# Verifica che il report dichiari la quadratura; se Dare e Avere non coincidono termina con errore.
[ "$balanced" = "True" ] || { echo "trial balance is not balanced" >&2; exit 1; }

# Stampa un messaggio per mostrare quale controllo è in corso o che lo smoke test è terminato.
echo "Smoke test passed."
