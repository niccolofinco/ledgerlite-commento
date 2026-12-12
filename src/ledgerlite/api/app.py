"""Modulo dell’interfaccia HTTP di LedgerLite. Traduce richieste JSON in chiamate al servizio e converte i risultati del dominio in risposte HTTP."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa le funzioni del sistema operativo usate per generare byte casuali, gestire variabili d’ambiente e costruire percorsi.
import os

# Importa `Flask, jsonify` dal modulo `flask`: fornisce blueprint, richieste, risposte e funzioni necessarie a esporre gli endpoint HTTP.
from flask import Flask, jsonify
# Importa `HTTPException` dal modulo `werkzeug.exceptions`: rende disponibili `HTTPException` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from werkzeug.exceptions import HTTPException

# Importa `ConflictError, LedgerError, NotFoundError, ValidationError` dal modulo `domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ..domain.errors import ConflictError, LedgerError, NotFoundError, ValidationError
# Importa `SqliteRepository` dal modulo `repositories.sqlite`: rende disponibili `SqliteRepository` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from ..repositories.sqlite import SqliteRepository
# Importa `LedgerService` dal modulo `services`: rende disponibili `LedgerService` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from ..services import LedgerService
# Importa `bp` dal modulo `routes`: rende disponibili `bp` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from .routes import bp

# Valuta l’espressione `{ValidationError: 422, NotFoundError: 404, ConflictError: 409}` e assegna il risultato a `_STATUS`: valuta l’espressione `{ValidationError: 422, NotFoundError: 404, ConflictError: 409}` e ne memorizza il risultato in `_STATUS` per il controllo o l’operazione successiva.
_STATUS = {ValidationError: 422, NotFoundError: 404, ConflictError: 409}


# È la application factory: costruisce e configura Flask. Se riceve un LedgerService lo usa direttamente (utile nei test); altrimenti determina il percorso SQLite dal parametro o dalla variabile LEDGERLITE_DB, crea repository e servizio. Registra il servizio nell’app, collega il blueprint delle rotte e installa i gestori degli errori. Restituisce l’app Flask pronta per il server o per il test client.
def create_app(database: str | None = None, *, service: LedgerService | None = None) -> Flask:
    """È la application factory: costruisce e configura Flask. Se riceve un LedgerService lo usa direttamente (utile nei test); altrimenti determina il percorso SQLite dal parametro o dalla variabile LEDGERLITE_DB, crea repository e servizio. Registra il servizio nell’app, collega il blueprint delle rotte e installa i gestori degli errori. Restituisce l’app Flask pronta per il server o per il test client."""
    # Valuta l’espressione `Flask(__name__)` e assegna il risultato a `app`: valuta l’espressione `Flask(__name__)` e ne memorizza il risultato in `app` per il controllo o l’operazione successiva.
    app = Flask(__name__)
    # Valuta l’espressione `False` e assegna il risultato a `app.json.sort_keys`: imposta il flag al valore falso, indicando che la condizione o lo stato non è attivo.
    app.json.sort_keys = False
    # Controlla se non è stato iniettato un LedgerService già costruito: l’application factory deve crearne uno usando la configurazione. Il blocco indentato viene eseguito solo se questa condizione è vera.
    if service is None:
        # Valuta l’espressione `database or os.environ.get('LEDGERLITE_DB', ':memory:')` e assegna il risultato a `path`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
        path = database or os.environ.get("LEDGERLITE_DB", ":memory:")
        # Crea il servizio applicativo che coordina le richieste del test e il repository configurato. Espressione: `LedgerService(SqliteRepository(path))`.
        service = LedgerService(SqliteRepository(path))
    # Valuta l’espressione `service` e assegna il risultato a `app.extensions['ledger_service']`: valuta l’espressione `service` e ne memorizza il risultato in `app.extensions['ledger_service']` per il controllo o l’operazione successiva.
    app.extensions["ledger_service"] = service
    # Chiama `app.register_blueprint` con gli argomenti `bp`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
    app.register_blueprint(bp)

    # Riceve un’eccezione del dominio, individua il relativo codice HTTP e costruisce una risposta JSON uniforme con codice applicativo e messaggio. ValidationError diventa 422, NotFoundError 404 e ConflictError 409; per errori non mappati usa 500.
    @app.errorhandler(LedgerError)
    def handle_ledger_error(error: LedgerError):
        """Riceve un’eccezione del dominio, individua il relativo codice HTTP e costruisce una risposta JSON uniforme con codice applicativo e messaggio. ValidationError diventa 422, NotFoundError 404 e ConflictError 409; per errori non mappati usa 500."""
        # Valuta l’espressione `next((s for cls, s in _STATUS.items() if isinstance(error, cls)), 500)` e assegna il risultato a `status`: valuta l’espressione `next((s for cls, s in _STATUS.items() if isinstance(error, cls)), 500)` e ne memorizza il risultato in `status` per il controllo o l’operazione successiva.
        status = next((s for cls, s in _STATUS.items() if isinstance(error, cls)), 500)
        # Termina la funzione e restituisce `(jsonify({'error': {'code': error.code, 'message': str(error)}}), status)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return jsonify({"error": {"code": error.code, "message": str(error)}}), status

    # Gestisce errori HTTP generati da Flask/Werkzeug, ad esempio percorso inesistente o metodo non consentito. Ricava nome, codice e descrizione dell’errore e li restituisce nel formato JSON uniforme dell’API.
    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException):
        """Gestisce errori HTTP generati da Flask/Werkzeug, ad esempio percorso inesistente o metodo non consentito. Ricava nome, codice e descrizione dell’errore e li restituisce nel formato JSON uniforme dell’API."""
        # Valuta l’espressione `(error.name or 'error').lower().replace(' ', '_')` e assegna il risultato a `code`: usa il primo valore disponibile/vero secondo la semantica di `or`, passando al secondo solo se il primo è falso o assente.
        code = (error.name or "error").lower().replace(" ", "_")
        # Termina la funzione e restituisce `(jsonify({'error': {'code': code, 'message': error.description}}), error.code)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return jsonify({"error": {"code": code, "message": error.description}}), error.code

    # Termina la funzione e restituisce `app` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return app
