"""Modulo dell’interfaccia HTTP di LedgerLite. Traduce richieste JSON in chiamate al servizio e converte i risultati del dominio in risposte HTTP."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa `re`, il modulo delle espressioni regolari. Viene usato per compilare e applicare i modelli che validano importi e codici conto.
import re
# Importa `date` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date
# Importa `Any` dal modulo `typing`: fornisce tipi e Protocol usati per descrivere il contratto delle interfacce.
from typing import Any

# Importa `ValidationError` dal modulo `domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ..domain.errors import ValidationError
# Importa `Account, Posting, Side, Transaction` dal modulo `domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ..domain.models import Account, Posting, Side, Transaction
# Importa `format_amount, parse_amount` dal modulo `domain.money`: rende disponibile la conversione degli importi in centesimi e il relativo limite massimo.
from ..domain.money import format_amount, parse_amount
# Importa `AccountBalance, PostingInput, Statement, TrialBalance` dal modulo `services`: rende disponibili `AccountBalance, PostingInput, Statement, TrialBalance` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from ..services import (
    AccountBalance,
    PostingInput,
    Statement,
    TrialBalance,
)

# Compila e conserva il modello di testo usato per la validazione successiva. Espressione: `re.compile('[0-9]{4}-[0-9]{2}-[0-9]{2}')`.
_DATE_RE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


# ---- parsing --------------------------------------------------------------
# Controlla che il valore sia una stringa nel formato esatto AAAA-MM-GG e che rappresenti una data reale. Restituisce datetime.date; se formato o calendario non sono validi genera ValidationError.
def parse_date(value: Any, field: str) -> date:
    """Controlla che il valore sia una stringa nel formato esatto AAAA-MM-GG e che rappresenti una data reale. Restituisce datetime.date; se formato o calendario non sono validi genera ValidationError."""
    # Valuta tutte le condizioni collegate in `not isinstance(value, str) or _DATE_RE.fullmatch(value) is None` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
    if not isinstance(value, str) or _DATE_RE.fullmatch(value) is None:
        # Interrompe il flusso sollevando `ValidationError(f'{field} must be a date in YYYY-MM-DD format')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError(f"{field} must be a date in YYYY-MM-DD format")
    # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
    try:
        # Termina la funzione e restituisce `date.fromisoformat(value)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return date.fromisoformat(value)
    # Intercetta l’eccezione `ValueError`. Il blocco seguente decide come gestirla senza lasciare proseguire il percorso che ha generato l’errore.
    except ValueError:
        # Interrompe il flusso sollevando `ValidationError(f'{field} is not a valid calendar date')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError(f"{field} is not a valid calendar date") from None


# Gestisce date facoltative: se il valore è None mantiene None, altrimenti delega parse_date per applicare le stesse verifiche di formato e calendario.
def parse_optional_date(value: Any, field: str) -> date | None:
    """Gestisce date facoltative: se il valore è None mantiene None, altrimenti delega parse_date per applicare le stesse verifiche di formato e calendario."""
    # Termina la funzione e restituisce `None if value is None else parse_date(value, field)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return None if value is None else parse_date(value, field)


# Verifica che il corpo JSON decodificato sia un dizionario. Rifiuta array, stringhe, numeri e null perché queste richieste richiedono campi nominati.
def require_object(data: Any) -> dict[str, Any]:
    """Verifica che il corpo JSON decodificato sia un dizionario. Rifiuta array, stringhe, numeri e null perché queste richieste richiedono campi nominati."""
    # Controlla se il JSON decodificato non è un oggetto con coppie chiave/valore. Il blocco indentato viene eseguito solo se questa condizione è vera.
    if not isinstance(data, dict):
        # Interrompe il flusso sollevando `ValidationError('request body must be a JSON object')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError("request body must be a JSON object")
    # Termina la funzione e restituisce `data` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return data


# Controlla che il JSON sia un oggetto e che contenga code, name e type come stringhe. Restituisce i tre valori: la creazione vera e propria dell’entità viene demandata al servizio.
def parse_account_request(data: Any) -> tuple[str, str, str]:
    """Controlla che il JSON sia un oggetto e che contenga code, name e type come stringhe. Restituisce i tre valori: la creazione vera e propria dell’entità viene demandata al servizio."""
    # Valuta l’espressione `require_object(data)` e assegna il risultato a `data`: valuta l’espressione `require_object(data)` e ne memorizza il risultato in `data` per il controllo o l’operazione successiva.
    data = require_object(data)
    # Esamina uno alla volta gli elementi di `('code', 'name', 'type')`. A ogni iterazione `field` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
    for field in ("code", "name", "type"):
        # Valuta la condizione `not isinstance(data.get(field), str)`: il blocco indentato viene eseguito soltanto quando il risultato è True.
        if not isinstance(data.get(field), str):
            # Interrompe il flusso sollevando `ValidationError(f'{field} is required and must be a string')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(f"{field} is required and must be a string")
    # Termina la funzione e restituisce `(data['code'], data['name'], data['type'])` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return data["code"], data["name"], data["type"]


# Valida il corpo della richiesta di scrittura: data, descrizione e lista dei movimenti. Per ogni elemento controlla che sia un oggetto, che account_id sia una stringa e che side sia debit o credit; converte amount in centesimi e crea PostingInput. Restituisce data, descrizione e movimenti pronti per il servizio.
def parse_transaction_request(data: Any) -> tuple[date, str, list[PostingInput]]:
    """Valida il corpo della richiesta di scrittura: data, descrizione e lista dei movimenti. Per ogni elemento controlla che sia un oggetto, che account_id sia una stringa e che side sia debit o credit; converte amount in centesimi e crea PostingInput. Restituisce data, descrizione e movimenti pronti per il servizio."""
    # Valuta l’espressione `require_object(data)` e assegna il risultato a `data`: valuta l’espressione `require_object(data)` e ne memorizza il risultato in `data` per il controllo o l’operazione successiva.
    data = require_object(data)
    # Valuta l’espressione `parse_date(data.get('date'), 'date')` e assegna il risultato a `tx_date`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
    tx_date = parse_date(data.get("date"), "date")
    # Valuta l’espressione `data.get('description')` e assegna il risultato a `description`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
    description = data.get("description")
    # Controlla se la descrizione ricevuta non è testuale, come richiesto dal contratto dell’API. Il blocco indentato viene eseguito solo se questa condizione è vera.
    if not isinstance(description, str):
        # Interrompe il flusso sollevando `ValidationError('description is required and must be a string')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError("description is required and must be a string")
    # Valuta l’espressione `data.get('postings')` e assegna il risultato a `raw_postings`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
    raw_postings = data.get("postings")
    # Controlla se il campo postings non è una lista di movimenti. Il blocco indentato viene eseguito solo se questa condizione è vera.
    if not isinstance(raw_postings, list):
        # Interrompe il flusso sollevando `ValidationError('postings is required and must be a list')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError("postings is required and must be a list")
    # Salva il risultato in `postings`: conserva tutti i movimenti in una tupla immutabile prima di validare la scrittura. L’espressione valutata è `[]`.
    postings = []
    # Esamina uno alla volta gli elementi di `enumerate(raw_postings)`. A ogni iterazione `(index, item)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
    for index, item in enumerate(raw_postings):
        # Controlla se uno degli elementi della lista postings non è un oggetto JSON con campi nominati. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if not isinstance(item, dict):
            # Interrompe il flusso sollevando `ValidationError(f'postings[{index}] must be an object')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(f"postings[{index}] must be an object")
        # Salva il risultato in `account_id`: conserva l’identificativo del conto selezionato per la ricerca o per il movimento. L’espressione valutata è `item.get('account_id')`.
        account_id = item.get("account_id")
        # Controlla se l’identificativo del conto nel movimento non è una stringa. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if not isinstance(account_id, str):
            # Interrompe il flusso sollevando `ValidationError(f'postings[{index}].account_id must be a string')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(f"postings[{index}].account_id must be a string")
        # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
        try:
            # Valuta l’espressione `Side(item.get('side'))` e assegna il risultato a `side`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
            side = Side(item.get("side"))
        # Intercetta l’eccezione `ValueError`. Il blocco seguente decide come gestirla senza lasciare proseguire il percorso che ha generato l’errore.
        except ValueError:
            # Interrompe il flusso sollevando `ValidationError(f"postings[{index}].side must be 'debit' or 'credit'")`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(f"postings[{index}].side must be 'debit' or 'credit'") from None
        # Aggiunge `PostingInput(account_id, side, p...` alla lista indicata da `postings`; la lista viene estesa di un elemento.
        postings.append(PostingInput(account_id, side, parse_amount(item.get("amount"))))
    # Termina la funzione e restituisce `(tx_date, description, postings)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return tx_date, description, postings


# Gestisce il corpo opzionale dello storno. Se manca restituisce (None, None), così il servizio sceglierà i valori predefiniti; se è presente verifica che sia un oggetto, controlla la descrizione e converte l’eventuale data.
def parse_reversal_request(data: Any) -> tuple[date | None, str | None]:
    """Gestisce il corpo opzionale dello storno. Se manca restituisce (None, None), così il servizio sceglierà i valori predefiniti; se è presente verifica che sia un oggetto, controlla la descrizione e converte l’eventuale data."""
    # Controlla se il corpo facoltativo è assente, quindi lo storno userà data e descrizione predefinite. Il blocco indentato viene eseguito solo se questa condizione è vera.
    if data is None:
        # Termina la funzione e restituisce `(None, None)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return None, None
    # Valuta l’espressione `require_object(data)` e assegna il risultato a `data`: valuta l’espressione `require_object(data)` e ne memorizza il risultato in `data` per il controllo o l’operazione successiva.
    data = require_object(data)
    # Valuta l’espressione `data.get('description')` e assegna il risultato a `description`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
    description = data.get("description")
    # Valuta tutte le condizioni collegate in `description is not None and (not isinstance(description, str))` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
    if description is not None and not isinstance(description, str):
        # Interrompe il flusso sollevando `ValidationError('description must be a string')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError("description must be a string")
    # Termina la funzione e restituisce `(parse_optional_date(data.get('date'), 'date'), description)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return parse_optional_date(data.get("date"), "date"), description


# ---- rendering ------------------------------------------------------------
# Converte Account in un dizionario JSON: include identificativo, codice, nome, tipo, lato normale e stato attivo. Gli Enum vengono trasformati nelle rispettive stringhe tramite value.
def account_to_json(account: Account) -> dict[str, Any]:
    """Converte Account in un dizionario JSON: include identificativo, codice, nome, tipo, lato normale e stato attivo. Gli Enum vengono trasformati nelle rispettive stringhe tramite value."""
    # Termina la funzione e restituisce `{'id': account.id, 'code': account.code, 'name': account.name, 'type': account.type.value, 'normal_side': account.normal_side.value, 'active': account.active}` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return {
        # Testo letterale `id` usato come valore di questo parametro o elemento.
        "id": account.id,
        # Testo letterale `code` usato come valore di questo parametro o elemento.
        "code": account.code,
        # Testo letterale `name` usato come valore di questo parametro o elemento.
        "name": account.name,
        # Testo letterale `type` usato come valore di questo parametro o elemento.
        "type": account.type.value,
        # Testo letterale `normal_side` usato come valore di questo parametro o elemento.
        "normal_side": account.normal_side.value,
        # Testo letterale `active` usato come valore di questo parametro o elemento.
        "active": account.active,
    }


# Converte un Posting nella rappresentazione REST. Include conto, lato debit/credit e importo assoluto formattato in euro; il segno interno viene comunicato separatamente nel campo side.
def _posting_to_json(posting: Posting) -> dict[str, str]:
    """Converte un Posting nella rappresentazione REST. Include conto, lato debit/credit e importo assoluto formattato in euro; il segno interno viene comunicato separatamente nel campo side."""
    # Termina la funzione e restituisce `{'account_id': posting.account_id, 'side': posting.side.value, 'amount': format_amount(abs(posting.amount))}` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return {
        # Testo letterale `account_id` usato come valore di questo parametro o elemento.
        "account_id": posting.account_id,
        # Testo letterale `side` usato come valore di questo parametro o elemento.
        "side": posting.side.value,
        # Testo letterale `amount` usato come valore di questo parametro o elemento.
        "amount": format_amount(abs(posting.amount)),
    }


# Converte una Transaction in JSON: data e timestamp diventano stringhe ISO, ogni Posting viene serializzato, e vengono inclusi descrizione, identificativo e riferimento all’eventuale scrittura stornata.
def transaction_to_json(transaction: Transaction) -> dict[str, Any]:
    """Converte una Transaction in JSON: data e timestamp diventano stringhe ISO, ogni Posting viene serializzato, e vengono inclusi descrizione, identificativo e riferimento all’eventuale scrittura stornata."""
    # Termina la funzione e restituisce `{'id': transaction.id, 'date': transaction.date.isoformat(), 'description': transaction.description, 'postings': [_posting_to_json(p) for p in transaction.postings], 'reverses': transaction.reverses, 'created_at': transaction.created_at.isoformat()}` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return {
        # Testo letterale `id` usato come valore di questo parametro o elemento.
        "id": transaction.id,
        # Testo letterale `date` usato come valore di questo parametro o elemento.
        "date": transaction.date.isoformat(),
        # Testo letterale `description` usato come valore di questo parametro o elemento.
        "description": transaction.description,
        # Testo letterale `postings` usato come valore di questo parametro o elemento.
        "postings": [_posting_to_json(p) for p in transaction.postings],
        # Testo letterale `reverses` usato come valore di questo parametro o elemento.
        "reverses": transaction.reverses,
        # Testo letterale `created_at` usato come valore di questo parametro o elemento.
        "created_at": transaction.created_at.isoformat(),
    }


# Converte AccountBalance in JSON. Include identificativo/codice conto, data di riferimento, lato normale e saldo formattato a due decimali.
def balance_to_json(result: AccountBalance) -> dict[str, Any]:
    """Converte AccountBalance in JSON. Include identificativo/codice conto, data di riferimento, lato normale e saldo formattato a due decimali."""
    # Termina la funzione e restituisce `{'account_id': result.account.id, 'code': result.account.code, 'as_of': result.as_of.isoformat() if result.as_of else None, 'normal_side': result.account.normal_side.value, 'balance': format_amount(result.balance)}` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return {
        # Testo letterale `account_id` usato come valore di questo parametro o elemento.
        "account_id": result.account.id,
        # Testo letterale `code` usato come valore di questo parametro o elemento.
        "code": result.account.code,
        # Testo letterale `as_of` usato come valore di questo parametro o elemento.
        "as_of": result.as_of.isoformat() if result.as_of else None,
        # Testo letterale `normal_side` usato come valore di questo parametro o elemento.
        "normal_side": result.account.normal_side.value,
        # Testo letterale `balance` usato come valore di questo parametro o elemento.
        "balance": format_amount(result.balance),
    }


# Converte l’estratto conto in JSON. Trasforma apertura, ogni riga e chiusura; per ciascun movimento include data, Transaction, descrizione, lato, importo e saldo progressivo.
def statement_to_json(statement: Statement) -> dict[str, Any]:
    """Converte l’estratto conto in JSON. Trasforma apertura, ogni riga e chiusura; per ciascun movimento include data, Transaction, descrizione, lato, importo e saldo progressivo."""
    # Termina la funzione e restituisce `{'account_id': statement.account.id, 'code': statement.account.code, 'date_from': statement.date_from.isoformat() if statement.date_from else None, 'date_to': statement.date_to.isoformat() if statement.date_to else None, 'normal_side': statement.account.normal_side.value, 'opening_balance': format_amount(statement.opening_balance), 'lines': [{'date': line.date.isoformat(), 'transaction_id': line.transaction_id, 'description': line.description, 'side': line.side.value, 'amount': format_amount(line.amount), 'running_balance': format_amount(line.running_balance)} for line in statement.lines], 'closing_balance': format_amount(statement.closing_balance)}` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return {
        # Testo letterale `account_id` usato come valore di questo parametro o elemento.
        "account_id": statement.account.id,
        # Testo letterale `code` usato come valore di questo parametro o elemento.
        "code": statement.account.code,
        # Testo letterale `date_from` usato come valore di questo parametro o elemento.
        "date_from": statement.date_from.isoformat() if statement.date_from else None,
        # Testo letterale `date_to` usato come valore di questo parametro o elemento.
        "date_to": statement.date_to.isoformat() if statement.date_to else None,
        # Testo letterale `normal_side` usato come valore di questo parametro o elemento.
        "normal_side": statement.account.normal_side.value,
        # Testo letterale `opening_balance` usato come valore di questo parametro o elemento.
        "opening_balance": format_amount(statement.opening_balance),
        # Testo letterale `lines` usato come valore di questo parametro o elemento.
        "lines": [
            # Dati della mappa: la chiave e il valore su questa riga formano una voce del dizionario passato al metodo.
            {
                # Testo letterale `date` usato come valore di questo parametro o elemento.
                "date": line.date.isoformat(),
                # Testo letterale `transaction_id` usato come valore di questo parametro o elemento.
                "transaction_id": line.transaction_id,
                # Testo letterale `description` usato come valore di questo parametro o elemento.
                "description": line.description,
                # Testo letterale `side` usato come valore di questo parametro o elemento.
                "side": line.side.value,
                # Testo letterale `amount` usato come valore di questo parametro o elemento.
                "amount": format_amount(line.amount),
                # Testo letterale `running_balance` usato come valore di questo parametro o elemento.
                "running_balance": format_amount(line.running_balance),
            }
            # Usa il valore `line` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            for line in statement.lines
        ],
        # Testo letterale `closing_balance` usato come valore di questo parametro o elemento.
        "closing_balance": format_amount(statement.closing_balance),
    }


# Converte il bilancio di verifica in JSON. Per ciascun conto include anagrafica e importi Dare/Avere; in fondo espone data, totali e booleano balanced.
def trial_balance_to_json(report: TrialBalance) -> dict[str, Any]:
    """Converte il bilancio di verifica in JSON. Per ciascun conto include anagrafica e importi Dare/Avere; in fondo espone data, totali e booleano balanced."""
    # Termina la funzione e restituisce `{'as_of': report.as_of.isoformat() if report.as_of else None, 'rows': [{'account_id': row.account.id, 'code': row.account.code, 'name': row.account.name, 'type': row.account.type.value, 'debit': format_amount(row.debit), 'credit': format_amount(row.credit)} for row in report.rows], 'total_debit': format_amount(report.total_debit), 'total_credit': format_amount(report.total_credit), 'balanced': report.balanced}` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return {
        # Testo letterale `as_of` usato come valore di questo parametro o elemento.
        "as_of": report.as_of.isoformat() if report.as_of else None,
        # Testo letterale `rows` usato come valore di questo parametro o elemento.
        "rows": [
            # Dati della mappa: la chiave e il valore su questa riga formano una voce del dizionario passato al metodo.
            {
                # Testo letterale `account_id` usato come valore di questo parametro o elemento.
                "account_id": row.account.id,
                # Testo letterale `code` usato come valore di questo parametro o elemento.
                "code": row.account.code,
                # Testo letterale `name` usato come valore di questo parametro o elemento.
                "name": row.account.name,
                # Testo letterale `type` usato come valore di questo parametro o elemento.
                "type": row.account.type.value,
                # Testo letterale `debit` usato come valore di questo parametro o elemento.
                "debit": format_amount(row.debit),
                # Testo letterale `credit` usato come valore di questo parametro o elemento.
                "credit": format_amount(row.credit),
            }
            # Usa il valore `row` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            for row in report.rows
        ],
        # Testo letterale `total_debit` usato come valore di questo parametro o elemento.
        "total_debit": format_amount(report.total_debit),
        # Testo letterale `total_credit` usato come valore di questo parametro o elemento.
        "total_credit": format_amount(report.total_credit),
        # Testo letterale `balanced` usato come valore di questo parametro o elemento.
        "balanced": report.balanced,
    }
