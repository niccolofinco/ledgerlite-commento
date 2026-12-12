"""Modulo dell’interfaccia HTTP di LedgerLite. Traduce richieste JSON in chiamate al servizio e converte i risultati del dominio in risposte HTTP."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa `Any` dal modulo `typing`: fornisce tipi e Protocol usati per descrivere il contratto delle interfacce.
from typing import Any

# Importa `Blueprint, current_app, jsonify, request, url_for` dal modulo `flask`: fornisce blueprint, richieste, risposte e funzioni necessarie a esporre gli endpoint HTTP.
from flask import Blueprint, current_app, jsonify, request, url_for

# Importa `ValidationError` dal modulo `domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ..domain.errors import ValidationError
# Importa `LedgerService` dal modulo `services`: rende disponibili `LedgerService` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from ..services import LedgerService
# Importa `serializers` dal modulo `il modulo corrente`: rende disponibili `serializers` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from . import serializers as s

# Valuta l’espressione `Blueprint('ledger', __name__)` e assegna il risultato a `bp`: valuta l’espressione `Blueprint('ledger', __name__)` e ne memorizza il risultato in `bp` per il controllo o l’operazione successiva.
bp = Blueprint("ledger", __name__)


# Recupera LedgerService dall’oggetto current_app.extensions, dove create_app lo ha registrato. Le rotte non creano un servizio nuovo a ogni richiesta e usano quindi la stessa configurazione applicativa.
def _service() -> LedgerService:
    """Recupera LedgerService dall’oggetto current_app.extensions, dove create_app lo ha registrato. Le rotte non creano un servizio nuovo a ogni richiesta e usano quindi la stessa configurazione applicativa."""
    # Termina la funzione e restituisce `current_app.extensions['ledger_service']` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return current_app.extensions["ledger_service"]


# Legge e decodifica il corpo JSON della richiesta. Se il corpo manca e required è vero genera ValidationError; se è facoltativo restituisce None. Se il contenuto non è JSON valido genera un errore di validazione.
def _json_body(*, required: bool) -> Any:
    """Legge e decodifica il corpo JSON della richiesta. Se il corpo manca e required è vero genera ValidationError; se è facoltativo restituisce None. Se il contenuto non è JSON valido genera un errore di validazione."""
    # Controlla se il corpo HTTP è vuoto e il client non ha inviato un contenuto da decodificare. Il blocco indentato viene eseguito solo se questa condizione è vera.
    if not request.get_data():
        # Controlla se la rotta richiede obbligatoriamente un corpo JSON. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if required:
            # Interrompe il flusso sollevando `ValidationError('request body must be a JSON object')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("request body must be a JSON object")
        # Termina la funzione e restituisce `None` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return None
    # Contiene il corpo JSON già decodificato della risposta HTTP. Espressione: `request.get_json(silent=True)`.
    body = request.get_json(silent=True)
    # Controlla se il parser non ha ricevuto un corpo JSON, quindi non può estrarre i campi richiesti. Il blocco indentato viene eseguito solo se questa condizione è vera.
    if body is None:
        # Interrompe il flusso sollevando `ValidationError('request body is not valid JSON (check the Content-Type header)')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError("request body is not valid JSON (check the Content-Type header)")
    # Termina la funzione e restituisce `body` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return body


# Legge un parametro dalla query string. Se manca usa il valore predefinito; se c’è prova a convertirlo in int e segnala con ValidationError un valore non numerico.
def _int_arg(name: str, default: int) -> int:
    """Legge un parametro dalla query string. Se manca usa il valore predefinito; se c’è prova a convertirlo in int e segnala con ValidationError un valore non numerico."""
    # Valuta l’espressione `request.args.get(name)` e assegna il risultato a `raw`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
    raw = request.args.get(name)
    # Controlla se il parametro facoltativo non è stato fornito dal client. Il blocco indentato viene eseguito solo se questa condizione è vera.
    if raw is None:
        # Termina la funzione e restituisce `default` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return default
    # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
    try:
        # Termina la funzione e restituisce `int(raw)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return int(raw)
    # Intercetta l’eccezione `ValueError`. Il blocco seguente decide come gestirla senza lasciare proseguire il percorso che ha generato l’errore.
    except ValueError:
        # Interrompe il flusso sollevando `ValidationError(f'{name} must be an integer')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError(f"{name} must be an integer") from None


# Legge il parametro data dalla query string e lo passa al parser condiviso. Restituisce una date oppure None se il parametro non è stato specificato.
def _date_arg(name: str):
    """Legge il parametro data dalla query string e lo passa al parser condiviso. Restituisce una date oppure None se il parametro non è stato specificato."""
    # Termina la funzione e restituisce `s.parse_optional_date(request.args.get(name), name)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return s.parse_optional_date(request.args.get(name), name)


# Risponde a GET /health con un JSON minimo che segnala che l’app HTTP è raggiungibile. Docker usa questo endpoint nel proprio health check.
@bp.get("/health")
def health():
    """Risponde a GET /health con un JSON minimo che segnala che l’app HTTP è raggiungibile. Docker usa questo endpoint nel proprio health check."""
    # Termina la funzione e restituisce `jsonify({'status': 'ok'})` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return jsonify({"status": "ok"})


# ---- operazioni sui conti ----------------------------------------------------
# Legge il JSON, estrae codice/nome/tipo con parse_account_request, chiede a LedgerService di creare il conto e serializza il risultato. Risponde 201 Created e aggiunge Location con l’indirizzo del nuovo conto.
@bp.post("/accounts")
def create_account():
    """Legge il JSON, estrae codice/nome/tipo con parse_account_request, chiede a LedgerService di creare il conto e serializza il risultato. Risponde 201 Created e aggiunge Location con l’indirizzo del nuovo conto."""
    # Valuta l’espressione `s.parse_account_request(_json_body(required=True))` e assegna il risultato a `(code, name, account_type)`: valuta l’espressione `s.parse_account_request(_json_body(required=True))` e ne memorizza il risultato in `(code, name, account_type)` per il controllo o l’operazione successiva.
    code, name, account_type = s.parse_account_request(_json_body(required=True))
    # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `_service().create_account(code, name, account_type)`.
    account = _service().create_account(code, name, account_type)
    # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `jsonify(s.account_to_json(account))`.
    response = jsonify(s.account_to_json(account))
    # Valuta l’espressione `201` e assegna il risultato a `response.status_code`: usa il numero costante 201 come valore iniziale o limite del calcolo.
    response.status_code = 201
    # Valuta l’espressione `url_for('ledger.get_account', account_id=account.id)` e assegna il risultato a `response.headers['Location']`: valuta l’espressione `url_for('ledger.get_account', account_id=account.id)` e ne memorizza il risultato in `response.headers['Location']` per il controllo o l’operazione successiva.
    response.headers["Location"] = url_for("ledger.get_account", account_id=account.id)
    # Termina la funzione e restituisce `response` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return response


# Chiede al servizio l’elenco dei conti, converte ciascun Account in un dizionario JSON e restituisce l’array al client.
@bp.get("/accounts")
def list_accounts():
    """Chiede al servizio l’elenco dei conti, converte ciascun Account in un dizionario JSON e restituisce l’array al client."""
    # Termina la funzione e restituisce `jsonify([s.account_to_json(a) for a in _service().list_accounts()])` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return jsonify([s.account_to_json(a) for a in _service().list_accounts()])


# Prende account_id dal percorso HTTP, chiede il conto al servizio e lo converte in JSON. Se non esiste, NotFoundError viene trasformato dal gestore globale in HTTP 404.
@bp.get("/accounts/<account_id>")
def get_account(account_id: str):
    """Prende account_id dal percorso HTTP, chiede il conto al servizio e lo converte in JSON. Se non esiste, NotFoundError viene trasformato dal gestore globale in HTTP 404."""
    # Termina la funzione e restituisce `jsonify(s.account_to_json(_service().get_account(account_id)))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return jsonify(s.account_to_json(_service().get_account(account_id)))


# Invoca il servizio per disattivare il conto indicato nel percorso. Il servizio controlla il saldo zero; se l’operazione riesce la rotta restituisce il conto aggiornato in JSON.
@bp.post("/accounts/<account_id>/deactivate")
def deactivate_account(account_id: str):
    """Invoca il servizio per disattivare il conto indicato nel percorso. Il servizio controlla il saldo zero; se l’operazione riesce la rotta restituisce il conto aggiornato in JSON."""
    # Termina la funzione e restituisce `jsonify(s.account_to_json(_service().deactivate_account(account_id)))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return jsonify(s.account_to_json(_service().deactivate_account(account_id)))


# Legge l’eventuale parametro as_of, chiede al servizio il saldo del conto fino a quella data e trasforma il risultato in JSON con conto, lato normale e importo.
@bp.get("/accounts/<account_id>/balance")
def get_balance(account_id: str):
    """Legge l’eventuale parametro as_of, chiede al servizio il saldo del conto fino a quella data e trasforma il risultato in JSON con conto, lato normale e importo."""
    # Termina la funzione e restituisce `jsonify(s.balance_to_json(_service().get_balance(account_id, _date_arg('as_of'))))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return jsonify(s.balance_to_json(_service().get_balance(account_id, _date_arg("as_of"))))


# Legge le date iniziale e finale dalla query string, richiede l’estratto conto al servizio e lo converte in JSON con saldo iniziale, righe e saldo finale.
@bp.get("/accounts/<account_id>/statement")
def get_statement(account_id: str):
    """Legge le date iniziale e finale dalla query string, richiede l’estratto conto al servizio e lo converte in JSON con saldo iniziale, righe e saldo finale."""
    # Costruisce l’estratto conto con saldo iniziale, righe e saldo progressivo. Il risultato viene assegnato a `statement` per essere usato nei passaggi successivi.
    statement = _service().get_statement(account_id, _date_arg("date_from"), _date_arg("date_to"))
    # Termina la funzione e restituisce `jsonify(s.statement_to_json(statement))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return jsonify(s.statement_to_json(statement))


# ---- operazioni sulle scritture ----------------------------------------------
# Decodifica il JSON della scrittura, legge l’header Idempotency-Key e passa tutti i dati al servizio. Serializza la Transaction risultante: risponde 201 se è stata creata ora, 200 se è un replay idempotente. Location punta alla rotta della scrittura restituita.
@bp.post("/transactions")
def record_transaction():
    """Decodifica il JSON della scrittura, legge l’header Idempotency-Key e passa tutti i dati al servizio. Serializza la Transaction risultante: risponde 201 se è stata creata ora, 200 se è un replay idempotente. Location punta alla rotta della scrittura restituita."""
    # Valuta l’espressione `s.parse_transaction_request(_json_body(required=True))` e assegna il risultato a `(tx_date, description, postings)`: valuta l’espressione `s.parse_transaction_request(_json_body(required=True))` e ne memorizza il risultato in `(tx_date, description, postings)` per il controllo o l’operazione successiva.
    tx_date, description, postings = s.parse_transaction_request(_json_body(required=True))
    # Salva il risultato in `result`: contiene il risultato dell’operazione applicativa, inclusa la scrittura restituita e l’indicazione created/replay. L’espressione valutata è `_service().record_transaction(tx_date, description, postings, idempotency_key=request.headers.get('Idempotency-Key'))`.
    result = _service().record_transaction(
        # Usa il valore `tx_date` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
        tx_date, description, postings, idempotency_key=request.headers.get("Idempotency-Key")
    )
    # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `jsonify(s.transaction_to_json(result.transaction))`.
    response = jsonify(s.transaction_to_json(result.transaction))
    # Valuta l’espressione `201 if result.created else 200` e assegna il risultato a `response.status_code`: sceglie il valore a sinistra di `else` quando la condizione è vera, altrimenti usa il valore a destra.
    response.status_code = 201 if result.created else 200
    # Valuta l’espressione `url_for('ledger.get_transaction', transaction_id=result.transaction.id)` e assegna il risultato a `response.headers['Location']`: valuta l’espressione `url_for('ledger.get_transaction', transaction_id=result.transaction.id)` e ne memorizza il risultato in `response.headers['Location']` per il controllo o l’operazione successiva.
    response.headers["Location"] = url_for("ledger.get_transaction", transaction_id=result.transaction.id)
    # Termina la funzione e restituisce `response` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return response


# Raccoglie i filtri account_id, date_from e date_to e i parametri limit/offset. Il servizio valida i valori e il repository applica i filtri; la rotta serializza ogni Transaction in JSON.
@bp.get("/transactions")
def list_transactions():
    """Raccoglie i filtri account_id, date_from e date_to e i parametri limit/offset. Il servizio valida i valori e il repository applica i filtri; la rotta serializza ogni Transaction in JSON."""
    # Valuta l’espressione `_service().list_transactions(account_id=request.args.get('account_id'), date_from=_date_arg('date_from'), date_to=_date_arg('date_to'), limit=_int_arg('limit', 50), offset=_int_arg('offset', 0))` e assegna il risultato a `transactions`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
    transactions = _service().list_transactions(
        # Parametro `account_id`: Identificativo del conto a cui è collegato il movimento.
        account_id=request.args.get("account_id"),
        # Parametro `date_from`: Inizio dell’intervallo temporale richiesto, incluso nel filtro.
        date_from=_date_arg("date_from"),
        # Parametro `date_to`: Fine dell’intervallo temporale richiesto, inclusa nel filtro.
        date_to=_date_arg("date_to"),
        # Parametro `limit`: Numero massimo di risultati da restituire in questa pagina.
        limit=_int_arg("limit", 50),
        # Parametro `offset`: Numero di risultati da saltare prima di iniziare la pagina.
        offset=_int_arg("offset", 0),
    )
    # Termina la funzione e restituisce `jsonify([s.transaction_to_json(t) for t in transactions])` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return jsonify([s.transaction_to_json(t) for t in transactions])


# Usa l’ID nel percorso per recuperare una scrittura, la serializza e la restituisce al client. Se l’ID non esiste, il gestore degli errori restituisce 404.
@bp.get("/transactions/<transaction_id>")
def get_transaction(transaction_id: str):
    """Usa l’ID nel percorso per recuperare una scrittura, la serializza e la restituisce al client. Se l’ID non esiste, il gestore degli errori restituisce 404."""
    # Termina la funzione e restituisce `jsonify(s.transaction_to_json(_service().get_transaction(transaction_id)))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return jsonify(s.transaction_to_json(_service().get_transaction(transaction_id)))


# Legge il corpo facoltativo della richiesta di storno, estraendo eventuale data e descrizione. Invoca reverse_transaction nel servizio, serializza la nuova scrittura e risponde 201 con Location del nuovo storno.
@bp.post("/transactions/<transaction_id>/reverse")
def reverse_transaction(transaction_id: str):
    """Legge il corpo facoltativo della richiesta di storno, estraendo eventuale data e descrizione. Invoca reverse_transaction nel servizio, serializza la nuova scrittura e risponde 201 con Location del nuovo storno."""
    # Valuta l’espressione `s.parse_reversal_request(_json_body(required=False))` e assegna il risultato a `(on, description)`: valuta l’espressione `s.parse_reversal_request(_json_body(required=False))` e ne memorizza il risultato in `(on, description)` per il controllo o l’operazione successiva.
    on, description = s.parse_reversal_request(_json_body(required=False))
    # Contiene la nuova scrittura di storno restituita dal servizio; l’oggetto originale rimane separato e invariato. Espressione: `_service().reverse_transaction(transaction_id, on=on, description=description)`.
    reversal = _service().reverse_transaction(transaction_id, on=on, description=description)
    # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `jsonify(s.transaction_to_json(reversal))`.
    response = jsonify(s.transaction_to_json(reversal))
    # Valuta l’espressione `201` e assegna il risultato a `response.status_code`: usa il numero costante 201 come valore iniziale o limite del calcolo.
    response.status_code = 201
    # Valuta l’espressione `url_for('ledger.get_transaction', transaction_id=reversal.id)` e assegna il risultato a `response.headers['Location']`: valuta l’espressione `url_for('ledger.get_transaction', transaction_id=reversal.id)` e ne memorizza il risultato in `response.headers['Location']` per il controllo o l’operazione successiva.
    response.headers["Location"] = url_for("ledger.get_transaction", transaction_id=reversal.id)
    # Termina la funzione e restituisce `response` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return response


# ---- reports --------------------------------------------------------------
# Legge l’eventuale data as_of, chiede al servizio il bilancio di verifica e restituisce in JSON righe per conto, totali Dare/Avere e indicatore balanced.
@bp.get("/reports/trial-balance")
def trial_balance():
    """Legge l’eventuale data as_of, chiede al servizio il bilancio di verifica e restituisce in JSON righe per conto, totali Dare/Avere e indicatore balanced."""
    # Termina la funzione e restituisce `jsonify(s.trial_balance_to_json(_service().get_trial_balance(_date_arg('as_of'))))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return jsonify(s.trial_balance_to_json(_service().get_trial_balance(_date_arg("as_of"))))
