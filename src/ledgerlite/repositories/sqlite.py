"""Modulo del livello di persistenza. Implementa o descrive il contratto con cui il servizio salva e recupera conti e scritture."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa il driver standard che apre connessioni SQLite, esegue query e rende disponibili gli errori generati dai vincoli del database.
import sqlite3
# Importa Thread e Lock: i thread simulano richieste simultanee e i lock proteggono le strutture condivise.
import threading
# Importa `Iterator` dal modulo `collections.abc`: fornisce interfacce e tipi per funzioni, sequenze e iteratori.
from collections.abc import Iterator
# Importa `contextmanager` dal modulo `contextlib`: fornisce strumenti per creare un context manager che gestisce BEGIN/COMMIT/ROLLBACK.
from contextlib import contextmanager
# Importa `date, datetime` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date, datetime

# Importa `ConflictError, NotFoundError` dal modulo `domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ..domain.errors import ConflictError, NotFoundError
# Importa `Account, AccountType, Posting, Transaction` dal modulo `domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ..domain.models import Account, AccountType, Posting, Transaction
# Importa `StatementEntry` dal modulo `base`: rende disponibili `StatementEntry` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from .base import StatementEntry

# Valuta l’espressione `"\nCREATE TABLE IF NOT EXISTS accounts (\n    id     TEXT PRIMARY KEY,\n    code   TEXT NOT NULL UNIQUE,\n    name   TEXT NOT NULL,\n    type   TEXT NOT NULL CHECK (type IN ('asset','liability','equity','income','expense')),\n    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))\n);\n\nCREATE TABLE IF NOT EXISTS transactions (\n    seq             INTEGER PRIMARY KEY AUTOINCREMENT,\n    id              TEXT NOT NULL UNIQUE,\n    date            TEXT NOT NULL,\n    description     TEXT NOT NULL,\n    reverses        TEXT UNIQUE REFERENCES transactions(id),\n    idempotency_key TEXT UNIQUE,\n    created_at      TEXT NOT NULL\n);\n\nCREATE TABLE IF NOT EXISTS postings (\n    id              INTEGER PRIMARY KEY AUTOINCREMENT,\n    transaction_seq INTEGER NOT NULL REFERENCES transactions(seq),\n    position        INTEGER NOT NULL,\n    account_id      TEXT NOT NULL REFERENCES accounts(id),\n    amount          INTEGER NOT NULL CHECK (amount <> 0)\n);\n\nCREATE INDEX IF NOT EXISTS idx_postings_account ON postings(account_id);\nCREATE INDEX IF NOT EXISTS idx_postings_tx ON postings(transaction_seq);\nCREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);\n"` e assegna il risultato a `SCHEMA`: usa il testo letterale "\nCREATE TABLE IF NOT EXISTS accounts (\n    id     TEXT PRIMARY KEY,\n    code   TEXT NOT NULL UNIQUE,\n    name   TEXT NOT NULL,\n    type   TEXT NOT NULL CHECK (type IN ('asset','liability','equity','income','expense')),\n    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))\n);\n\nCREATE TABLE IF NOT EXISTS transactions (\n    seq             INTEGER PRIMARY KEY AUTOINCREMENT,\n    id              TEXT NOT NULL UNIQUE,\n    date            TEXT NOT NULL,\n    description     TEXT NOT NULL,\n    reverses        TEXT UNIQUE REFERENCES transactions(id),\n    idempotency_key TEXT UNIQUE,\n    created_at      TEXT NOT NULL\n);\n\nCREATE TABLE IF NOT EXISTS postings (\n    id              INTEGER PRIMARY KEY AUTOINCREMENT,\n    transaction_seq INTEGER NOT NULL REFERENCES transactions(seq),\n    position        INTEGER NOT NULL,\n    account_id      TEXT NOT NULL REFERENCES accounts(id),\n    amount          INTEGER NOT NULL CHECK (amount <> 0)\n);\n\nCREATE INDEX IF NOT EXISTS idx_postings_account ON postings(account_id);\nCREATE INDEX IF NOT EXISTS idx_postings_tx ON postings(transaction_seq);\nCREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);\n", cioè il valore costante previsto per questo campo.
SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    id     TEXT PRIMARY KEY,
    code   TEXT NOT NULL UNIQUE,
    name   TEXT NOT NULL,
    type   TEXT NOT NULL CHECK (type IN ('asset','liability','equity','income','expense')),
    active INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1))
);

CREATE TABLE IF NOT EXISTS transactions (
    seq             INTEGER PRIMARY KEY AUTOINCREMENT,
    id              TEXT NOT NULL UNIQUE,
    date            TEXT NOT NULL,
    description     TEXT NOT NULL,
    reverses        TEXT UNIQUE REFERENCES transactions(id),
    idempotency_key TEXT UNIQUE,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS postings (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    transaction_seq INTEGER NOT NULL REFERENCES transactions(seq),
    position        INTEGER NOT NULL,
    account_id      TEXT NOT NULL REFERENCES accounts(id),
    amount          INTEGER NOT NULL CHECK (amount <> 0)
);

CREATE INDEX IF NOT EXISTS idx_postings_account ON postings(account_id);
CREATE INDEX IF NOT EXISTS idx_postings_tx ON postings(transaction_seq);
CREATE INDEX IF NOT EXISTS idx_transactions_date ON transactions(date);
"""


# Implementazione persistente di LedgerRepository su SQLite. Usa tre tabelle, vincoli relazionali, WAL e transazioni esplicite per mantenere coerenti le scritture e tutti i movimenti associati.
class SqliteRepository:
    """Implementazione persistente di LedgerRepository su SQLite. Usa tre tabelle, vincoli relazionali, WAL e transazioni esplicite per mantenere coerenti le scritture e tutti i movimenti associati."""
    # Apre una connessione SQLite sul percorso ricevuto. Attiva le foreign key, imposta row_factory per leggere le colonne per nome, configura WAL quando il database è su file e crea tabelle/indici tramite lo schema. isolation_level=None lascia al codice la gestione esplicita di BEGIN, COMMIT e ROLLBACK.
    def __init__(self, path: str = ":memory:") -> None:
        """Apre una connessione SQLite sul percorso ricevuto. Attiva le foreign key, imposta row_factory per leggere le colonne per nome, configura WAL quando il database è su file e crea tabelle/indici tramite lo schema. isolation_level=None lascia al codice la gestione esplicita di BEGIN, COMMIT e ROLLBACK."""
        # Valuta l’espressione `threading.RLock()` e assegna il risultato a `self._lock`: valuta l’espressione `threading.RLock()` e ne memorizza il risultato in `self._lock` per il controllo o l’operazione successiva.
        self._lock = threading.RLock()
        # isolation_level=None abilita l’autocommit: il codice apre e conclude esplicitamente le transazioni con BEGIN, COMMIT e ROLLBACK.
        # Valuta l’espressione `sqlite3.connect(path, check_same_thread=False, isolation_level=None, timeout=10)` e assegna il risultato a `self._conn`: valuta l’espressione `sqlite3.connect(path, check_same_thread=False, isolation_level=None, timeout=10)` e ne memorizza il risultato in `self._conn` per il controllo o l’operazione successiva.
        self._conn = sqlite3.connect(path, check_same_thread=False, isolation_level=None, timeout=10)
        # Valuta l’espressione `sqlite3.Row` e assegna il risultato a `self._conn.row_factory`: valuta l’espressione `sqlite3.Row` e ne memorizza il risultato in `self._conn.row_factory` per il controllo o l’operazione successiva.
        self._conn.row_factory = sqlite3.Row
        # Esegue l’istruzione SQL `'PRAGMA foreign_keys = ON'` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
        self._conn.execute("PRAGMA foreign_keys = ON")
        # Controlla se il database è un file persistente e non il database temporaneo in memoria; in questo caso si può abilitare la modalità WAL. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if path != ":memory:":
            # Esegue l’istruzione SQL `'PRAGMA journal_mode = WAL'` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
            self._conn.execute("PRAGMA journal_mode = WAL")
        # Chiama `self._conn.executescript` passando `SCHEMA`: esegue in un’unica chiamata lo script SQL dello schema, che crea tabelle, indici e vincoli se non esistono già.
        self._conn.executescript(SCHEMA)

    # È un context manager che rende atomica una modifica. Acquisisce il lock locale, apre una transazione con BEGIN IMMEDIATE, lascia eseguire gli inserimenti al codice chiamante, annulla tutto con ROLLBACK se si verifica un’eccezione e conferma con COMMIT se il blocco termina correttamente.
    @contextmanager
    def _transaction(self) -> Iterator[None]:
        """È un context manager che rende atomica una modifica. Acquisisce il lock locale, apre una transazione con BEGIN IMMEDIATE, lascia eseguire gli inserimenti al codice chiamante, annulla tutto con ROLLBACK se si verifica un’eccezione e conferma con COMMIT se il blocco termina correttamente."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Esegue l’istruzione SQL `'BEGIN IMMEDIATE'` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
            self._conn.execute("BEGIN IMMEDIATE")
            # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
            try:
                # Valuta l’espressione `(yield)`; eventuali chiamate contenute nell’espressione producono qui il proprio effetto.
                yield
            # Intercetta un errore inatteso durante il lavoro del thread e lo registra nella raccolta condivisa; il test principale lo controllerà quando tutti i thread saranno terminati.
            except BaseException:
                # Esegue l’istruzione SQL `'ROLLBACK'` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
                self._conn.execute("ROLLBACK")
                # Interrompe il flusso sollevando `l’eccezione corrente`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                raise
            # Esegue l’istruzione SQL `'COMMIT'` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
            self._conn.execute("COMMIT")

    # ---- operazioni sui conti ----------------------------------------------
    # Inserisce il conto nella tabella accounts usando parametri separati dalla query SQL. L’inserimento è protetto da _transaction; se PRIMARY KEY, UNIQUE o CHECK vengono violati, l’errore SQLite è convertito in ConflictError.
    def add_account(self, account: Account) -> None:
        """Inserisce il conto nella tabella accounts usando parametri separati dalla query SQL. L’inserimento è protetto da _transaction; se PRIMARY KEY, UNIQUE o CHECK vengono violati, l’errore SQLite è convertito in ConflictError."""
        # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
        try:
            # Entra nella transazione gestita dal repository SQLite. Le istruzioni interne vengono confermate tutte insieme se terminano senza errori; se un’eccezione interrompe il blocco, il contesto esegue il rollback.
            with self._transaction():
                # Esegue l’istruzione SQL `'INSERT INTO accounts (id, code,..., (account.id, account.code, accou...` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
                self._conn.execute(
                    # Testo letterale `INSERT INTO accounts (id, code, name, type, active) VALUES (?, ?, ?, ?, ?)` usato come valore di questo parametro o elemento.
                    "INSERT INTO accounts (id, code, name, type, active) VALUES (?, ?, ?, ?, ?)",
                    # Aggiunge alla raccolta il valore `(account.id, account.code, account.name, account.type.value, int(account.active))`: valuta l’espressione `(account.id, account.code, account.name, account.type.value, int(account.active))` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                    (account.id, account.code, account.name, account.type.value, int(account.active)),
                )
        # Intercetta l’errore SQLite che segnala la violazione di un vincolo (per esempio UNIQUE, CHECK o FOREIGN KEY). Il blocco seguente lo converte nell’errore applicativo appropriato.
        except sqlite3.IntegrityError as exc:
            # Interrompe il flusso sollevando `ConflictError(f'account {account.code!r} already exists')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ConflictError(f"account {account.code!r} already exists") from exc

    # Aggiorna i campi modificabili del conto identificato. Se rowcount è zero, nessuna riga corrisponde all’ID: il metodo solleva NotFoundError invece di dichiarare riuscito un aggiornamento inesistente.
    def update_account(self, account: Account) -> None:
        """Aggiorna i campi modificabili del conto identificato. Se rowcount è zero, nessuna riga corrisponde all’ID: il metodo solleva NotFoundError invece di dichiarare riuscito un aggiornamento inesistente."""
        # Entra nella transazione gestita dal repository SQLite. Le istruzioni interne vengono confermate tutte insieme se terminano senza errori; se un’eccezione interrompe il blocco, il contesto esegue il rollback.
        with self._transaction():
            # Rappresenta il risultato dell’esecuzione di una query SQL e permette di leggere le righe restituite. Espressione: `self._conn.execute('UPDATE accounts SET name = ?, type = ?, active = ? WHERE id = ?', (account.name, account.type.value, int(account.active), account.id))`.
            cursor = self._conn.execute(
                # Testo letterale `UPDATE accounts SET name = ?, type = ?, active = ? WHERE id = ?` usato come valore di questo parametro o elemento.
                "UPDATE accounts SET name = ?, type = ?, active = ? WHERE id = ?",
                # Aggiunge alla raccolta il valore `(account.name, account.type.value, int(account.active), account.id)`: valuta l’espressione `(account.name, account.type.value, int(account.active), account.id)` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                (account.name, account.type.value, int(account.active), account.id),
            )
            # Controlla se la query UPDATE non ha modificato righe: l’identificativo cercato non corrisponde a un conto presente. Il blocco indentato viene eseguito solo se questa condizione è vera.
            if cursor.rowcount == 0:
                # Interrompe il flusso sollevando `NotFoundError(f'account {account.id!r} not found')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                raise NotFoundError(f"account {account.id!r} not found")

    # Esegue una SELECT parametrizzata per ID. Se trova una riga la converte in Account tramite _account; se non trova nulla restituisce None.
    def get_account(self, account_id: str) -> Account | None:
        """Esegue una SELECT parametrizzata per ID. Se trova una riga la converte in Account tramite _account; se non trova nulla restituisce None."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Valuta l’espressione `self._conn.execute('SELECT * FROM accounts WHERE id = ?', (account_id,)).fetchone()` e assegna il risultato a `row`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
            row = self._conn.execute("SELECT * FROM accounts WHERE id = ?", (account_id,)).fetchone()
        # Termina la funzione e restituisce `_account(row) if row else None` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return _account(row) if row else None

    # Cerca il conto tramite il codice univoco. Passa il codice come parametro SQL e converte la riga in Account; in assenza di risultati restituisce None.
    def get_account_by_code(self, code: str) -> Account | None:
        """Cerca il conto tramite il codice univoco. Passa il codice come parametro SQL e converte la riga in Account; in assenza di risultati restituisce None."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Valuta l’espressione `self._conn.execute('SELECT * FROM accounts WHERE code = ?', (code,)).fetchone()` e assegna il risultato a `row`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
            row = self._conn.execute("SELECT * FROM accounts WHERE code = ?", (code,)).fetchone()
        # Termina la funzione e restituisce `_account(row) if row else None` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return _account(row) if row else None

    # Legge tutti i conti ordinandoli per code e trasforma ogni riga SQLite in Account. In questo modo il risultato rispetta il contratto condiviso con il repository in memoria.
    def list_accounts(self) -> list[Account]:
        """Legge tutti i conti ordinandoli per code e trasforma ogni riga SQLite in Account. In questo modo il risultato rispetta il contratto condiviso con il repository in memoria."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Contiene le righe lette dal database o le righe accumulate per il report. Espressione: `self._conn.execute('SELECT * FROM accounts ORDER BY code').fetchall()`.
            rows = self._conn.execute("SELECT * FROM accounts ORDER BY code").fetchall()
        # Termina la funzione e restituisce `[_account(r) for r in rows]` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return [_account(r) for r in rows]

    # ---- operazioni sulle scritture ----------------------------------------
    # Inserisce prima la testata della scrittura in transactions e poi ogni movimento in postings usando la chiave progressiva creata da SQLite. Tutte le INSERT sono racchiuse nella stessa transazione: se un Posting fallisce, ROLLBACK annulla anche la testata e i movimenti già inseriti. Le violazioni dei vincoli vengono convertite in ConflictError.
    def add_transaction(self, transaction: Transaction) -> None:
        """Inserisce prima la testata della scrittura in transactions e poi ogni movimento in postings usando la chiave progressiva creata da SQLite. Tutte le INSERT sono racchiuse nella stessa transazione: se un Posting fallisce, ROLLBACK annulla anche la testata e i movimenti già inseriti. Le violazioni dei vincoli vengono convertite in ConflictError."""
        # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
        try:
            # Entra nella transazione gestita dal repository SQLite. Le istruzioni interne vengono confermate tutte insieme se terminano senza errori; se un’eccezione interrompe il blocco, il contesto esegue il rollback.
            with self._transaction():
                # Rappresenta il risultato dell’esecuzione di una query SQL e permette di leggere le righe restituite. Espressione: `self._conn.execute('INSERT INTO transactions (id, date, description, reverses, idempotency_key, created_at) VALUES (?, ?, ?, ?, ?, ?)', (transaction.id, transaction.date.isoformat(), transaction.description, transaction.reverses, transaction.idempotency_key, transaction.created_at.isoformat()))`.
                cursor = self._conn.execute(
                    # Testo letterale `INSERT INTO transactions (id, date, description, reverses, idempotency_key, created_at) VALUES (?, ?, ?, ?, ?, ?)` usato come valore di questo parametro o elemento.
                    "INSERT INTO transactions (id, date, description, reverses, idempotency_key,"
                    " created_at) VALUES (?, ?, ?, ?, ?, ?)",
                    # Aggiunge alla raccolta il valore `(`: valuta l’espressione `(` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                    (
                        # Usa la scrittura contabile che si sta salvando o ricostruendo come valore di questo argomento o elemento.
                        transaction.id,
                        # Argomento calcolato tramite `transaction.date.isoformat`: il risultato viene passato alla chiamata esterna.
                        transaction.date.isoformat(),
                        # Usa la scrittura contabile che si sta salvando o ricostruendo come valore di questo argomento o elemento.
                        transaction.description,
                        # Usa la scrittura contabile che si sta salvando o ricostruendo come valore di questo argomento o elemento.
                        transaction.reverses,
                        # Usa la scrittura contabile che si sta salvando o ricostruendo come valore di questo argomento o elemento.
                        transaction.idempotency_key,
                        # Argomento calcolato tramite `transaction.created_at.isoformat`: il risultato viene passato alla chiamata esterna.
                        transaction.created_at.isoformat(),
                    ),
                )
                # Chiama `self._conn.executemany` passando `'INSERT INTO postings (transaction_seq, position, account_id, amount) VALUES (?, ?, ?, ?)', [(cursor.lastrowid, position, p.account_id, p.amount) for position, p in enumerate(transaction.postings)]`: esegue la stessa istruzione SQL per ogni tupla di parametri; qui inserisce in sequenza tutti i movimenti della scrittura.
                self._conn.executemany(
                    # Testo letterale `INSERT INTO postings (transaction_seq, position, account_id, amount) VALUES (?, ?, ?, ?)` usato come valore di questo parametro o elemento.
                    "INSERT INTO postings (transaction_seq, position, account_id, amount)"
                    " VALUES (?, ?, ?, ?)",
                    [
                        # Aggiunge alla raccolta il valore `(cursor.lastrowid, position, p.account_id, p.amount)`: valuta l’espressione `(cursor.lastrowid, position, p.account_id, p.amount)` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                        (cursor.lastrowid, position, p.account_id, p.amount)
                        # Aggiunge alla raccolta il valore `for position, p in enumerate(transaction.postings)`: scorre la sequenza producendo insieme l’indice progressivo e l’elemento corrente.
                        for position, p in enumerate(transaction.postings)
                    ],
                )
        # Intercetta l’errore SQLite che segnala la violazione di un vincolo (per esempio UNIQUE, CHECK o FOREIGN KEY). Il blocco seguente lo converte nell’errore applicativo appropriato.
        except sqlite3.IntegrityError as exc:
            # Interrompe il flusso sollevando `ConflictError('transaction violates a ledger constraint (duplicate id, idempotency key or reversa...`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ConflictError(
                # Testo letterale `transaction violates a ledger constraint (duplicate id, idempotency key or reversal, or unknown account)` usato come valore di questo parametro o elemento.
                "transaction violates a ledger constraint "
                "(duplicate id, idempotency key or reversal, or unknown account)"
            ) from exc

    # Recupera una scrittura usando l’ID e delega a _fetch_one la lettura della testata e dei movimenti collegati. Restituisce Transaction oppure None.
    def get_transaction(self, transaction_id: str) -> Transaction | None:
        """Recupera una scrittura usando l’ID e delega a _fetch_one la lettura della testata e dei movimenti collegati. Restituisce Transaction oppure None."""
        # Termina la funzione e restituisce `self._fetch_one('WHERE t.id = ?', (transaction_id,))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._fetch_one("WHERE t.id = ?", (transaction_id,))

    # Cerca la scrittura associata alla chiave idempotente e usa _fetch_one per restituire l’oggetto completo, non soltanto la testata SQL.
    def get_transaction_by_idempotency_key(self, key: str) -> Transaction | None:
        """Cerca la scrittura associata alla chiave idempotente e usa _fetch_one per restituire l’oggetto completo, non soltanto la testata SQL."""
        # Termina la funzione e restituisce `self._fetch_one('WHERE t.idempotency_key = ?', (key,))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._fetch_one("WHERE t.idempotency_key = ?", (key,))

    # Cerca una scrittura che abbia reverses uguale all’ID originale. Il vincolo UNIQUE sul campo reverses assicura che un originale non possa essere collegato a più di uno storno.
    def get_reversal_of(self, transaction_id: str) -> Transaction | None:
        """Cerca una scrittura che abbia reverses uguale all’ID originale. Il vincolo UNIQUE sul campo reverses assicura che un originale non possa essere collegato a più di uno storno."""
        # Termina la funzione e restituisce `self._fetch_one('WHERE t.reverses = ?', (transaction_id,))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._fetch_one("WHERE t.reverses = ?", (transaction_id,))

    # Costruisce la SELECT aggiungendo soltanto i filtri richiesti: conto, data iniziale e data finale. I valori sono aggiunti a una lista parametri, non concatenati nella query. EXISTS verifica se la scrittura contiene un movimento sul conto richiesto; poi il risultato viene ordinato e limitato con limit/offset.
    def list_transactions(
        self,
        *,
        account_id: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Transaction]:
        """Costruisce la SELECT aggiungendo soltanto i filtri richiesti: conto, data iniziale e data finale. I valori sono aggiunti a una lista parametri, non concatenati nella query. EXISTS verifica se la scrittura contiene un movimento sul conto richiesto; poi il risultato viene ordinato e limitato con limit/offset."""
        # Dichiara `clauses` con il tipo indicato e, se presente, gli assegna il valore `[]`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
        clauses: list[str] = []
        # Raccoglie i valori SQL separatamente dal testo della query; SQLite li associa ai segnaposto senza concatenare input nel comando.
        params: list[object] = []
        # Confronta i valori indicati in `account_id is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if account_id is not None:
            # Aggiunge `'EXISTS (SELECT 1 FROM postings ...` alla lista indicata da `clauses`; la lista viene estesa di un elemento.
            clauses.append(
                # Testo letterale `EXISTS (SELECT 1 FROM postings p WHERE p.transaction_seq = t.seq AND p.account_id = ?)` usato come valore di questo parametro o elemento.
                "EXISTS (SELECT 1 FROM postings p WHERE p.transaction_seq = t.seq"
                " AND p.account_id = ?)"
            )
            # Aggiunge `account_id` alla lista indicata da `params`; la lista viene estesa di un elemento.
            params.append(account_id)
        # Confronta i valori indicati in `date_from is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if date_from is not None:
            # Aggiunge `'t.date >= ?'` alla lista indicata da `clauses`; la lista viene estesa di un elemento.
            clauses.append("t.date >= ?")
            # Aggiunge `date_from.isoformat()` alla lista indicata da `params`; la lista viene estesa di un elemento.
            params.append(date_from.isoformat())
        # Confronta i valori indicati in `date_to is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if date_to is not None:
            # Aggiunge `'t.date <= ?'` alla lista indicata da `clauses`; la lista viene estesa di un elemento.
            clauses.append("t.date <= ?")
            # Aggiunge `date_to.isoformat()` alla lista indicata da `params`; la lista viene estesa di un elemento.
            params.append(date_to.isoformat())
        # Valuta l’espressione `'WHERE ' + ' AND '.join(clauses) if clauses else ''` e assegna il risultato a `where`: usa il testo letterale 'WHERE ' + ' AND '.join(clauses) if clauses else '', cioè il valore costante previsto per questo campo.
        where = ("WHERE " + " AND ".join(clauses)) if clauses else ""
        # Termina la funzione e restituisce `self._fetch_many(f'{where} ORDER BY t.date, t.seq LIMIT ? OFFSET ?', (*params, limit, offset))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._fetch_many(f"{where} ORDER BY t.date, t.seq LIMIT ? OFFSET ?", (*params, limit, offset))

    # ---- calcolo di saldi e aggregati --------------------------------------
    # Calcola con SUM il saldo con segno di un conto unendo postings e transactions. Se è indicata una data aggiunge il filtro inclusivo sulla data. COALESCE trasforma il risultato NULL (nessun movimento) in zero.
    def balance_of(self, account_id: str, up_to: date | None = None) -> int:
        """Calcola con SUM il saldo con segno di un conto unendo postings e transactions. Se è indicata una data aggiunge il filtro inclusivo sulla data. COALESCE trasforma il risultato NULL (nessun movimento) in zero."""
        # Valuta l’espressione `'SELECT COALESCE(SUM(p.amount), 0) FROM postings p JOIN transactions t ON t.seq = p.transaction_seq WHERE p.account_id = ?'` e assegna il risultato a `sql`: usa il testo letterale 'SELECT COALESCE(SUM(p.amount), 0) FROM postings p JOIN transactions t ON t.seq = p.transaction_seq WHERE p.account_id = ?', cioè il valore costante previsto per questo campo.
        sql = (
            "SELECT COALESCE(SUM(p.amount), 0) FROM postings p"
            " JOIN transactions t ON t.seq = p.transaction_seq WHERE p.account_id = ?"
        )
        # Raccoglie i valori SQL separatamente dal testo della query; SQLite li associa ai segnaposto senza concatenare input nel comando.
        params: list[object] = [account_id]
        # Confronta i valori indicati in `up_to is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if up_to is not None:
            # Aggiorna `sql` sommando `' AND t.date <= ?'` al valore che già contiene. Nel ciclo dell’estratto conto questo accumula il nuovo movimento nel saldo progressivo.
            sql += " AND t.date <= ?"
            # Aggiunge `up_to.isoformat()` alla lista indicata da `params`; la lista viene estesa di un elemento.
            params.append(up_to.isoformat())
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Termina la funzione e restituisce `int(self._conn.execute(sql, params).fetchone()[0])` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
            return int(self._conn.execute(sql, params).fetchone()[0])

    # Calcola in una sola query i saldi di tutti i conti: raggruppa i movimenti per account_id e somma amount. L’eventuale data limite viene applicata prima del raggruppamento; il risultato diventa un dizionario ID conto → saldo con segno.
    def balances(self, up_to: date | None = None) -> dict[str, int]:
        """Calcola in una sola query i saldi di tutti i conti: raggruppa i movimenti per account_id e somma amount. L’eventuale data limite viene applicata prima del raggruppamento; il risultato diventa un dizionario ID conto → saldo con segno."""
        # Valuta l’espressione `'SELECT p.account_id, SUM(p.amount) FROM postings p JOIN transactions t ON t.seq = p.transaction_seq'` e assegna il risultato a `sql`: usa il testo letterale 'SELECT p.account_id, SUM(p.amount) FROM postings p JOIN transactions t ON t.seq = p.transaction_seq', cioè il valore costante previsto per questo campo.
        sql = (
            "SELECT p.account_id, SUM(p.amount) FROM postings p"
            " JOIN transactions t ON t.seq = p.transaction_seq"
        )
        # Raccoglie i valori SQL separatamente dal testo della query; SQLite li associa ai segnaposto senza concatenare input nel comando.
        params: list[object] = []
        # Confronta i valori indicati in `up_to is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if up_to is not None:
            # Aggiorna `sql` sommando `' WHERE t.date <= ?'` al valore che già contiene. Nel ciclo dell’estratto conto questo accumula il nuovo movimento nel saldo progressivo.
            sql += " WHERE t.date <= ?"
            # Aggiunge `up_to.isoformat()` alla lista indicata da `params`; la lista viene estesa di un elemento.
            params.append(up_to.isoformat())
        # Aggiorna `sql` sommando `' GROUP BY p.account_id'` al valore che già contiene. Nel ciclo dell’estratto conto questo accumula il nuovo movimento nel saldo progressivo.
        sql += " GROUP BY p.account_id"
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Contiene le righe lette dal database o le righe accumulate per il report. Espressione: `self._conn.execute(sql, params).fetchall()`.
            rows = self._conn.execute(sql, params).fetchall()
        # Termina la funzione e restituisce `{row[0]: int(row[1]) for row in rows}` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return {row[0]: int(row[1]) for row in rows}

    # Seleziona i movimenti di un conto unendo postings e transactions per recuperare data e descrizione. Applica le date iniziale/finale incluse, ordina per data, sequenza di inserimento e posizione del movimento e converte le righe in StatementEntry.
    def statement_entries(
        self,
        account_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[StatementEntry]:
        """Seleziona i movimenti di un conto unendo postings e transactions per recuperare data e descrizione. Applica le date iniziale/finale incluse, ordina per data, sequenza di inserimento e posizione del movimento e converte le righe in StatementEntry."""
        # Valuta l’espressione `'SELECT t.date, t.id, t.description, p.amount FROM postings p JOIN transactions t ON t.seq = p.transaction_seq WHERE p.account_id = ?'` e assegna il risultato a `sql`: usa il testo letterale 'SELECT t.date, t.id, t.description, p.amount FROM postings p JOIN transactions t ON t.seq = p.transaction_seq WHERE p.account_id = ?', cioè il valore costante previsto per questo campo.
        sql = (
            "SELECT t.date, t.id, t.description, p.amount FROM postings p"
            " JOIN transactions t ON t.seq = p.transaction_seq WHERE p.account_id = ?"
        )
        # Raccoglie i valori SQL separatamente dal testo della query; SQLite li associa ai segnaposto senza concatenare input nel comando.
        params: list[object] = [account_id]
        # Confronta i valori indicati in `date_from is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if date_from is not None:
            # Aggiorna `sql` sommando `' AND t.date >= ?'` al valore che già contiene. Nel ciclo dell’estratto conto questo accumula il nuovo movimento nel saldo progressivo.
            sql += " AND t.date >= ?"
            # Aggiunge `date_from.isoformat()` alla lista indicata da `params`; la lista viene estesa di un elemento.
            params.append(date_from.isoformat())
        # Confronta i valori indicati in `date_to is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if date_to is not None:
            # Aggiorna `sql` sommando `' AND t.date <= ?'` al valore che già contiene. Nel ciclo dell’estratto conto questo accumula il nuovo movimento nel saldo progressivo.
            sql += " AND t.date <= ?"
            # Aggiunge `date_to.isoformat()` alla lista indicata da `params`; la lista viene estesa di un elemento.
            params.append(date_to.isoformat())
        # Aggiorna `sql` sommando `' ORDER BY t.date, t.seq, p.position'` al valore che già contiene. Nel ciclo dell’estratto conto questo accumula il nuovo movimento nel saldo progressivo.
        sql += " ORDER BY t.date, t.seq, p.position"
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Contiene le righe lette dal database o le righe accumulate per il report. Espressione: `self._conn.execute(sql, params).fetchall()`.
            rows = self._conn.execute(sql, params).fetchall()
        # Termina la funzione e restituisce `[StatementEntry(date.fromisoformat(r[0]), r[1], r[2], int(r[3])) for r in rows]` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return [
            # Argomento calcolato tramite `StatementEntry`: il risultato viene passato alla chiamata esterna.
            StatementEntry(date.fromisoformat(r[0]), r[1], r[2], int(r[3])) for r in rows
        ]

    # Chiude la connessione SQLite dentro il lock, rilasciando la risorsa associata al file di database.
    def close(self) -> None:
        """Chiude la connessione SQLite dentro il lock, rilasciando la risorsa associata al file di database."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Chiude la risorsa `self._conn` (per esempio la connessione SQLite) e rilascia le risorse associate.
            self._conn.close()

    # ---- metodi di supporto interni ----------------------------------------
    # Richiama _fetch_many con la stessa query e gli stessi parametri, poi restituisce il primo oggetto trovato. Se la lista è vuota restituisce None. Centralizza così il recupero di una singola Transaction.
    def _fetch_one(self, where: str, params: tuple) -> Transaction | None:
        """Richiama _fetch_many con la stessa query e gli stessi parametri, poi restituisce il primo oggetto trovato. Se la lista è vuota restituisce None. Centralizza così il recupero di una singola Transaction."""
        # Valuta l’espressione `self._fetch_many(where, params)` e assegna il risultato a `found`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        found = self._fetch_many(where, params)
        # Termina la funzione e restituisce `found[0] if found else None` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return found[0] if found else None

    # Esegue la query delle testate e raccoglie i numeri progressivi. Se esistono risultati, esegue una seconda query per recuperare tutti i Posting collegati; raggruppa i movimenti per transazione e ricostruisce oggetti Transaction completi, convertendo data e timestamp dai formati memorizzati.
    def _fetch_many(self, tail: str, params: tuple) -> list[Transaction]:
        """Esegue la query delle testate e raccoglie i numeri progressivi. Se esistono risultati, esegue una seconda query per recuperare tutti i Posting collegati; raggruppa i movimenti per transazione e ricostruisce oggetti Transaction completi, convertendo data e timestamp dai formati memorizzati."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Contiene le righe lette dal database o le righe accumulate per il report. Espressione: `self._conn.execute(f'SELECT t.* FROM transactions t {tail}', params).fetchall()`.
            rows = self._conn.execute(f"SELECT t.* FROM transactions t {tail}", params).fetchall()
            # Controlla se la query non ha restituito scritture; la funzione può quindi restituire un elenco vuoto senza tentare di ricostruire movimenti. Il blocco indentato viene eseguito solo se questa condizione è vera.
            if not rows:
                # Termina la funzione e restituisce `[]` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
                return []
            # Valuta l’espressione `','.join('?' * len(rows))` e assegna il risultato a `placeholders`: usa il testo letterale ','.join('?' * len(rows)), cioè il valore costante previsto per questo campo.
            placeholders = ",".join("?" * len(rows))
            # Contiene tutte le righe della tabella postings selezionate dalla query e da associare alle rispettive scritture. Espressione: `self._conn.execute(f'SELECT transaction_seq, account_id, amount FROM postings WHERE transaction_seq IN ({placeholders}) ORDER BY transaction_seq, position', [r['seq'] for r in rows]).fetchall()`.
            posting_rows = self._conn.execute(
                # Testo letterale `SELECT transaction_seq, account_id, amount FROM postings WHERE transaction_seq IN (` usato come valore di questo parametro o elemento.
                "SELECT transaction_seq, account_id, amount FROM postings"
                # Testo letterale `) ORDER BY transaction_seq, position` usato come valore di questo parametro o elemento.
                f" WHERE transaction_seq IN ({placeholders}) ORDER BY transaction_seq, position",
                # Usa la riga restituita da SQLite, accessibile tramite il nome delle colonne come valore di questo argomento o elemento.
                [r["seq"] for r in rows],
            ).fetchall()
        # Dichiara `postings` con il tipo indicato e, se presente, gli assegna il valore `{}`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
        postings: dict[int, list[Posting]] = {}
        # Esamina uno alla volta gli elementi di `posting_rows`. A ogni iterazione `pr` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for pr in posting_rows:
            # Aggiunge `Posting(pr['account_id'], pr['am...` alla lista indicata da `postings.setdefault(pr['transaction_seq'], [])`; la lista viene estesa di un elemento.
            postings.setdefault(pr["transaction_seq"], []).append(
                # Argomento calcolato tramite `Posting`: il risultato viene passato alla chiamata esterna.
                Posting(pr["account_id"], pr["amount"])
            )
        # Termina la funzione e restituisce `[Transaction(id=r['id'], date=date.fromisoformat(r['date']), description=r['description'], postings=tuple(postings[r['seq']]), created_at=datetime.fromisoformat(r['created_at']), reverses=r['reverses'], idempotency_key=r['idempotency_key']) for r in rows]` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return [
            # Costruisce la scrittura completa; il costruttore applica i controlli strutturali del dominio.
            Transaction(
                # Parametro `id`: Identificativo univoco da assegnare all’oggetto.
                id=r["id"],
                # Parametro `date`: Data contabile dell’operazione.
                date=date.fromisoformat(r["date"]),
                # Parametro `description`: Descrizione testuale che permette di riconoscere l’operazione.
                description=r["description"],
                # Parametro `postings`: Elenco dei movimenti che compongono la scrittura; la somma con segno deve essere zero.
                postings=tuple(postings[r["seq"]]),
                # Parametro `created_at`: Istante di creazione usato per registrare quando la scrittura è stata inserita.
                created_at=datetime.fromisoformat(r["created_at"]),
                # Parametro `reverses`: Identificativo della scrittura originale che questa nuova scrittura compensa.
                reverses=r["reverses"],
                # Parametro `idempotency_key`: Chiave che permette di riconoscere un nuovo invio della stessa richiesta.
                idempotency_key=r["idempotency_key"],
            )
            # Usa la riga restituita da SQLite, accessibile tramite il nome delle colonne come valore di questo argomento o elemento.
            for r in rows
        ]


# Converte una riga SQL nell’entità Account: ricostruisce AccountType dall’etichetta salvata e converte il numero active in booleano. È il punto centralizzato di conversione tra record SQLite e modello Python.
def _account(row: sqlite3.Row) -> Account:
    """Converte una riga SQL nell’entità Account: ricostruisce AccountType dall’etichetta salvata e converte il numero active in booleano. È il punto centralizzato di conversione tra record SQLite e modello Python."""
    # Termina la funzione e restituisce `Account(id=row['id'], code=row['code'], name=row['name'], type=AccountType(row['type']), active=bool(row['active']))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return Account(
        # Parametro `id`: Identificativo univoco da assegnare all’oggetto.
        id=row["id"],
        # Parametro `code`: Codice univoco del conto nel piano dei conti.
        code=row["code"],
        # Parametro `name`: Nome leggibile del conto.
        name=row["name"],
        # Parametro `type`: Categoria contabile del conto.
        type=AccountType(row["type"]),
        # Parametro `active`: Stato che indica se il conto può essere usato in nuove scritture.
        active=bool(row["active"]),
    )
