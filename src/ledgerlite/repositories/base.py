"""Modulo del livello di persistenza. Implementa o descrive il contratto con cui il servizio salva e recupera conti e scritture."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa `dataclass` dal modulo `dataclasses`: fornisce dataclass e strumenti per creare entità con campi dichiarati e comportamento automatico.
from dataclasses import dataclass
# Importa `date` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date
# Importa `Protocol` dal modulo `typing`: fornisce tipi e Protocol usati per descrivere il contratto delle interfacce.
from typing import Protocol

# Importa `Account, Transaction` dal modulo `domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ..domain.models import Account, Transaction


# Riga elementare di un estratto conto. Unisce il movimento (importo con segno) ai dati della scrittura che lo contiene (data, ID e descrizione), così il servizio può calcolare il saldo progressivo.
@dataclass(frozen=True)
class StatementEntry:
    """Riga elementare di un estratto conto. Unisce il movimento (importo con segno) ai dati della scrittura che lo contiene (data, ID e descrizione), così il servizio può calcolare il saldo progressivo."""

    # Dichiara `date` con il tipo annotato; rappresenta data contabile della scrittura o del movimento. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    date: date
    # Dichiara `transaction_id` con il tipo annotato; rappresenta identificativo della scrittura a cui appartiene il movimento. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    transaction_id: str
    # Dichiara `description` con il tipo annotato; rappresenta descrizione leggibile dell’operazione. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    description: str
    # Dichiara `amount` con il tipo annotato; rappresenta importo in centesimi, rappresentato come intero. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    amount: int  # importo con segno: Dare meno Avere


# Protocol che definisce il contratto richiesto dal servizio al livello di persistenza. InMemoryRepository e SqliteRepository devono offrire gli stessi metodi e gli stessi risultati, così il servizio può usare un backend senza conoscere la sua implementazione.
class LedgerRepository(Protocol):
    """Protocol che definisce il contratto richiesto dal servizio al livello di persistenza. InMemoryRepository e SqliteRepository devono offrire gli stessi metodi e gli stessi risultati, così il servizio può usare un backend senza conoscere la sua implementazione."""
    # Contratto: inserisce un conto. Deve rifiutare ID o codice duplicati con ConflictError e non deve lasciare una registrazione parziale.
    def add_account(self, account: Account) -> None: ...

    # Contratto: sostituisce i dati di un conto già esistente; se l’ID manca deve segnalare NotFoundError.
    def update_account(self, account: Account) -> None: ...

    # Contratto: cerca un conto per ID e restituisce Account se esiste, altrimenti None.
    def get_account(self, account_id: str) -> Account | None: ...

    # Contratto: cerca un conto usando il codice univoco e restituisce None se non è presente.
    def get_account_by_code(self, code: str) -> Account | None: ...

    # Contratto: restituisce tutti i conti ordinati per codice, così i due backend presentano lo stesso ordinamento.
    def list_accounts(self) -> list[Account]: ...

    # Contratto: salva testata e movimenti di una scrittura come un’unica operazione. Deve verificare riferimenti e unicità; in caso di errore non lascia dati parziali.
    def add_transaction(self, transaction: Transaction) -> None: ...

    # Contratto: recupera la scrittura completa per ID, inclusi i suoi movimenti, oppure restituisce None.
    def get_transaction(self, transaction_id: str) -> Transaction | None: ...

    # Contratto: cerca la scrittura associata alla chiave idempotente, necessaria per riconoscere una richiesta ripetuta.
    def get_transaction_by_idempotency_key(self, key: str) -> Transaction | None: ...

    # Contratto: cerca lo storno collegato a una scrittura originale; se esiste, un secondo storno deve essere rifiutato.
    def get_reversal_of(self, transaction_id: str) -> Transaction | None: ...

    # Contratto: restituisce scritture filtrate per conto e intervallo di date inclusivo, ordinate per data/inserimento e limitate da limit/offset.
    def list_transactions(
        self,
        *,
        account_id: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Transaction]: ...

    # Contratto: somma i movimenti con segno di un conto fino alla data opzionale inclusa; se non ci sono movimenti restituisce zero.
    def balance_of(self, account_id: str, up_to: date | None = None) -> int: ...

    # Contratto: calcola i saldi con segno di tutti i conti in una sola operazione, eventualmente fino alla data indicata.
    def balances(self, up_to: date | None = None) -> dict[str, int]: ...

    # Contratto: restituisce i movimenti di un conto in ordine cronologico, corredati dei dati della scrittura per costruire l’estratto conto.
    def statement_entries(
        self,
        account_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[StatementEntry]: ...

    # Contratto: rilascia le risorse del repository; SQLite chiude la connessione, mentre il backend in memoria non ha risorse esterne.
    def close(self) -> None: ...
