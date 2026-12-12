"""Fornisce strumenti riutilizzati dai test: data e orario fissi, generatore di identificativi prevedibili, piano dei conti di esempio e funzioni per costruire movimenti Dare/Avere e registrare scritture semplici."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa gli strumenti per costruire iteratori; qui serve `count`, che genera ID progressivi senza preparare una lista completa.
import itertools
# Importa `date, datetime, timezone` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date, datetime, timezone

# Importa `Account, AccountType, Side` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import Account, AccountType, Side
# Importa `InMemoryRepository` dal modulo `ledgerlite.repositories.memory`: rende disponibili `InMemoryRepository` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.repositories.memory import InMemoryRepository
# Importa `LedgerService, PostingInput` dal modulo `ledgerlite.services`: rende disponibile la logica applicativa che coordina dominio e persistenza.
from ledgerlite.services import LedgerService, PostingInput

# Valuta l’espressione `date(2026, 10, 5)` e assegna il risultato a `TODAY`: valuta l’espressione `date(2026, 10, 5)` e ne memorizza il risultato in `TODAY` per il controllo o l’operazione successiva.
TODAY = date(2026, 10, 5)
# Valuta l’espressione `datetime(2026, 10, 5, 12, 0, tzinfo=timezone.utc)` e assegna il risultato a `NOW`: valuta l’espressione `datetime(2026, 10, 5, 12, 0, tzinfo=timezone.utc)` e ne memorizza il risultato in `NOW` per il controllo o l’operazione successiva.
NOW = datetime(2026, 10, 5, 12, 0, tzinfo=timezone.utc)

# Valuta l’espressione `[('CASH', 'Cash', AccountType.ASSET), ('BANK', 'Bank account', AccountType.ASSET), ('LOAN', 'Bank loan', AccountType.LIABILITY), ('CAPITAL', "Owner's capital", AccountType.EQUITY), ('SALES', 'Sales', AccountType.INCOME), ('RENT', 'Rent expense', AccountType.EXPENSE)]` e assegna il risultato a `CHART_OF_ACCOUNTS`: valuta l’espressione `[('CASH', 'Cash', AccountType.ASSET), ('BANK', 'Bank account', AccountType.ASSET), ('LOAN', 'Bank loan', AccountType.LIABILITY), ('CAPITAL', "Owner's capital", AccountType.EQUITY), ('SALES', 'Sales', AccountType.INCOME), ('RENT', 'Rent expense', AccountType.EXPENSE)]` e ne memorizza il risultato in `CHART_OF_ACCOUNTS` per il controllo o l’operazione successiva.
CHART_OF_ACCOUNTS = [
    # Aggiunge alla raccolta il valore `("CASH", "Cash", AccountType.ASSET)`: valuta l’espressione `("CASH", "Cash", AccountType.ASSET)` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
    ("CASH", "Cash", AccountType.ASSET),
    # Aggiunge alla raccolta il valore `("BANK", "Bank account", AccountType.ASSET)`: valuta l’espressione `("BANK", "Bank account", AccountType.ASSET)` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
    ("BANK", "Bank account", AccountType.ASSET),
    # Aggiunge alla raccolta il valore `("LOAN", "Bank loan", AccountType.LIABILITY)`: valuta l’espressione `("LOAN", "Bank loan", AccountType.LIABILITY)` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
    ("LOAN", "Bank loan", AccountType.LIABILITY),
    # Aggiunge alla raccolta il valore `("CAPITAL", "Owner's capital", AccountType.EQUITY)`: valuta l’espressione `("CAPITAL", "Owner's capital", AccountType.EQUITY)` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
    ("CAPITAL", "Owner's capital", AccountType.EQUITY),
    # Aggiunge alla raccolta il valore `("SALES", "Sales", AccountType.INCOME)`: valuta l’espressione `("SALES", "Sales", AccountType.INCOME)` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
    ("SALES", "Sales", AccountType.INCOME),
    # Aggiunge alla raccolta il valore `("RENT", "Rent expense", AccountType.EXPENSE)`: valuta l’espressione `("RENT", "Rent expense", AccountType.EXPENSE)` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
    ("RENT", "Rent expense", AccountType.EXPENSE),
]


# Generatore di ID deterministici per i test. A ogni chiamata restituisce un identificativo progressivo con prefisso, evitando valori casuali non prevedibili.
class SequentialIds:
    """Generatore di ID deterministici per i test. A ogni chiamata restituisce un identificativo progressivo con prefisso, evitando valori casuali non prevedibili."""

    # Riceve un prefisso da usare negli identificativi e crea un contatore che parte da 1. Conserva entrambi gli elementi nell’oggetto: il prefisso verrà unito al numero progressivo e il contatore produrrà un ID nuovo a ogni chiamata.
    def __init__(self, prefix: str = "id") -> None:
        """Riceve un prefisso da usare negli identificativi e crea un contatore che parte da 1. Conserva entrambi gli elementi nell’oggetto: il prefisso verrà unito al numero progressivo e il contatore produrrà un ID nuovo a ogni chiamata."""
        # Valuta l’espressione `prefix` e assegna il risultato a `self._prefix`: valuta l’espressione `prefix` e ne memorizza il risultato in `self._prefix` per il controllo o l’operazione successiva.
        self._prefix = prefix
        # Valuta l’espressione `itertools.count(1)` e assegna il risultato a `self._counter`: valuta l’espressione `itertools.count(1)` e ne memorizza il risultato in `self._counter` per il controllo o l’operazione successiva.
        self._counter = itertools.count(1)

    # Richiama next sul contatore, ottenendo il numero successivo, e lo unisce al prefisso con un trattino. Se il prefisso è "id", le chiamate successive restituiscono "id-1", "id-2" e così via; il risultato rende gli ID di test ripetibili.
    def __call__(self) -> str:
        """Richiama next sul contatore, ottenendo il numero successivo, e lo unisce al prefisso con un trattino. Se il prefisso è "id", le chiamate successive restituiscono "id-1", "id-2" e così via; il risultato rende gli ID di test ripetibili."""
        # Termina la funzione e restituisce `f'{self._prefix}-{next(self._counter)}'` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return f"{self._prefix}-{next(self._counter)}"


# Crea il LedgerService usato dai test. Se il chiamante passa un repository, utilizza quello; altrimenti ne crea uno in memoria. Inietta inoltre un orologio fissato a NOW e il generatore SequentialIds, così date e identificativi sono prevedibili e i risultati non dipendono dall’orologio reale o dalla casualità.
def make_service(repository=None) -> LedgerService:
    """Crea il LedgerService usato dai test. Se il chiamante passa un repository, utilizza quello; altrimenti ne crea uno in memoria. Inietta inoltre un orologio fissato a NOW e il generatore SequentialIds, così date e identificativi sono prevedibili e i risultati non dipendono dall’orologio reale o dalla casualità."""
    # Termina la funzione e restituisce `LedgerService(repository if repository is not None else InMemoryRepository(), clock=lambda: NOW, id_factory=SequentialIds())` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return LedgerService(
        # Usa il backend di persistenza passato al servizio come valore di questo argomento o elemento.
        repository if repository is not None else InMemoryRepository(),
        # Parametro `clock`: Valore assegnato al parametro `clock` della chiamata.
        clock=lambda: NOW,
        # Parametro `id_factory`: Valore assegnato al parametro `id_factory` della chiamata.
        id_factory=SequentialIds(),
    )


# Scorre le sei righe del piano dei conti di prova e, per ciascuna, chiama service.create_account con codice, nome e categoria. Costruisce un dizionario in cui la chiave è il codice, ad esempio CASH o SALES, e il valore è l’Account restituito dal servizio.
def seed_chart(service: LedgerService) -> dict[str, Account]:
    """Scorre le sei righe del piano dei conti di prova e, per ciascuna, chiama service.create_account con codice, nome e categoria. Costruisce un dizionario in cui la chiave è il codice, ad esempio CASH o SALES, e il valore è l’Account restituito dal servizio."""
    # Termina la funzione e restituisce `{code: service.create_account(code, name, kind) for code, name, kind in CHART_OF_ACCOUNTS}` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return {code: service.create_account(code, name, kind) for code, name, kind in CHART_OF_ACCOUNTS}


# Riceve un Account e un importo positivo in centesimi e crea un PostingInput sul lato Side.DEBIT. Non salva ancora nulla: prepara soltanto il movimento che sarà passato a LedgerService.record_transaction.
def debit(account: Account, amount: int) -> PostingInput:
    """Riceve un Account e un importo positivo in centesimi e crea un PostingInput sul lato Side.DEBIT. Non salva ancora nulla: prepara soltanto il movimento che sarà passato a LedgerService.record_transaction."""
    # Termina la funzione e restituisce `PostingInput(account.id, Side.DEBIT, amount)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return PostingInput(account.id, Side.DEBIT, amount)


# Riceve un Account e un importo positivo in centesimi e crea un PostingInput sul lato Side.CREDIT. Il valore resta positivo in input; sarà Posting.from_side a trasformarlo nel segno negativo usato internamente per Avere.
def credit(account: Account, amount: int) -> PostingInput:
    """Riceve un Account e un importo positivo in centesimi e crea un PostingInput sul lato Side.CREDIT. Il valore resta positivo in input; sarà Posting.from_side a trasformarlo nel segno negativo usato internamente per Avere."""
    # Termina la funzione e restituisce `PostingInput(account.id, Side.CREDIT, amount)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return PostingInput(account.id, Side.CREDIT, amount)


# Costruisce una scrittura a due movimenti usando i codici dei conti ricevuti: crea un Dare sul primo conto e un Avere sul secondo per lo stesso importo. Sceglie la descrizione dai kwargs oppure ne genera una combinando i codici, quindi passa data, descrizione, movimenti e altri parametri al servizio.
def record_simple(service, accounts, debit_code, credit_code, amount, day=TODAY, **kwargs):
    """Costruisce una scrittura a due movimenti usando i codici dei conti ricevuti: crea un Dare sul primo conto e un Avere sul secondo per lo stesso importo. Sceglie la descrizione dai kwargs oppure ne genera una combinando i codici, quindi passa data, descrizione, movimenti e altri parametri al servizio."""
    # Termina la funzione e restituisce `service.record_transaction(day, kwargs.pop('description', f'{debit_code} / {credit_code}'), [debit(accounts[debit_code], amount), credit(accounts[credit_code], amount)], **kwargs)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return service.record_transaction(
        # Usa la data contabile usata nello scenario di test come valore di questo argomento o elemento.
        day,
        # Argomento calcolato tramite `kwargs.pop`: il risultato viene passato alla chiamata esterna.
        kwargs.pop("description", f"{debit_code} / {credit_code}"),
        # Aggiunge alla raccolta il valore `[debit(accounts[debit_code], amount), credit(accounts[credit_code], amount)]`: valuta l’espressione `[debit(accounts[debit_code], amount), credit(accounts[credit_code], amount)]` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
        [debit(accounts[debit_code], amount), credit(accounts[credit_code], amount)],
        # Parametro `None`: Valore assegnato al parametro `None` della chiamata.
        **kwargs,
    )
