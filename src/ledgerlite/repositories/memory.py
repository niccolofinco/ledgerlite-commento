"""Modulo del livello di persistenza. Implementa o descrive il contratto con cui il servizio salva e recupera conti e scritture."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa Thread e Lock: i thread simulano richieste simultanee e i lock proteggono le strutture condivise.
import threading
# Importa `defaultdict` dal modulo `collections`: rende disponibili `defaultdict` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from collections import defaultdict
# Importa `replace` dal modulo `dataclasses`: fornisce dataclass e strumenti per creare entità con campi dichiarati e comportamento automatico.
from dataclasses import replace
# Importa `date` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date

# Importa `ConflictError, NotFoundError` dal modulo `domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ..domain.errors import ConflictError, NotFoundError
# Importa `Account, Transaction` dal modulo `domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ..domain.models import Account, Transaction
# Importa `StatementEntry` dal modulo `base`: rende disponibili `StatementEntry` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from .base import StatementEntry


# Implementazione del contratto LedgerRepository con dizionari, liste e indici Python. I dati esistono solo finché vive l’istanza; il lock protegge gli aggiornamenti composti. È usato soprattutto nei test unitari.
class InMemoryRepository:
    """Implementazione del contratto LedgerRepository con dizionari, liste e indici Python. I dati esistono solo finché vive l’istanza; il lock protegge gli aggiornamenti composti. È usato soprattutto nei test unitari."""
    # Prepara le strutture che rappresentano il database in memoria: dizionario dei conti, lista delle scritture, indici per ID e chiave idempotente e mappa degli storni. Crea anche un lock per proteggere le operazioni composte da più letture e scritture.
    def __init__(self) -> None:
        """Prepara le strutture che rappresentano il database in memoria: dizionario dei conti, lista delle scritture, indici per ID e chiave idempotente e mappa degli storni. Crea anche un lock per proteggere le operazioni composte da più letture e scritture."""
        # Valuta l’espressione `threading.RLock()` e assegna il risultato a `self._lock`: valuta l’espressione `threading.RLock()` e ne memorizza il risultato in `self._lock` per il controllo o l’operazione successiva.
        self._lock = threading.RLock()
        # Dichiara `self._accounts` con il tipo indicato e, se presente, gli assegna il valore `{}`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
        self._accounts: dict[str, Account] = {}
        # Dichiara `self._transactions` con il tipo indicato e, se presente, gli assegna il valore `[]`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
        self._transactions: list[Transaction] = []  # ordine in cui le scritture sono state inserite
        # Dichiara `self._by_id` con il tipo indicato e, se presente, gli assegna il valore `{}`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
        self._by_id: dict[str, Transaction] = {}
        # Dichiara `self._by_key` con il tipo indicato e, se presente, gli assegna il valore `{}`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
        self._by_key: dict[str, Transaction] = {}
        # Dichiara `self._reversal_of` con il tipo indicato e, se presente, gli assegna il valore `{}`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
        self._reversal_of: dict[str, Transaction] = {}

    # ---- operazioni sui conti ----------------------------------------------
    # Sotto lock controlla che ID e codice del conto non siano già registrati. Se uno dei due è duplicato solleva ConflictError; altrimenti aggiunge il conto al dizionario principale e all’indice per codice.
    def add_account(self, account: Account) -> None:
        """Sotto lock controlla che ID e codice del conto non siano già registrati. Se uno dei due è duplicato solleva ConflictError; altrimenti aggiunge il conto al dizionario principale e all’indice per codice."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Controlla se l’ID del conto è già presente oppure un altro conto usa lo stesso codice univoco. Il blocco indentato viene eseguito solo se questa condizione è vera.
            if account.id in self._accounts or any(
                # Usa il conto (`Account`) corrente esaminato dal ciclo come valore di questo argomento o elemento.
                a.code == account.code for a in self._accounts.values()
            ):
                # Interrompe il flusso sollevando `ConflictError(f'account {account.code!r} already exists')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                raise ConflictError(f"account {account.code!r} already exists")
            # Valuta l’espressione `account` e assegna il risultato a `self._accounts[account.id]`: riutilizza il conto contabile che si sta creando, aggiornando o serializzando, senza modificarlo.
            self._accounts[account.id] = account

    # Sotto lock controlla che l’ID esista e sostituisce la voce nel dizionario. Se manca il conto solleva NotFoundError.
    def update_account(self, account: Account) -> None:
        """Sotto lock controlla che l’ID esista e sostituisce la voce nel dizionario. Se manca il conto solleva NotFoundError."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Confronta i valori indicati in `account.id not in self._accounts`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
            if account.id not in self._accounts:
                # Interrompe il flusso sollevando `NotFoundError(f'account {account.id!r} not found')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                raise NotFoundError(f"account {account.id!r} not found")
            # Valuta l’espressione `replace(account)` e assegna il risultato a `self._accounts[account.id]`: valuta l’espressione `replace(account)` e ne memorizza il risultato in `self._accounts[account.id]` per il controllo o l’operazione successiva.
            self._accounts[account.id] = replace(account)

    # Legge dal dizionario il conto associato all’ID. Restituisce Account se presente o None se la chiave non esiste.
    def get_account(self, account_id: str) -> Account | None:
        """Legge dal dizionario il conto associato all’ID. Restituisce Account se presente o None se la chiave non esiste."""
        # Termina la funzione e restituisce `self._accounts.get(account_id)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._accounts.get(account_id)

    # Scorre i conti memorizzati sotto lock e restituisce quello con il codice richiesto. Se nessun conto corrisponde restituisce None.
    def get_account_by_code(self, code: str) -> Account | None:
        """Scorre i conti memorizzati sotto lock e restituisce quello con il codice richiesto. Se nessun conto corrisponde restituisce None."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Termina la funzione e restituisce `next((a for a in self._accounts.values() if a.code == code), None)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
            return next((a for a in self._accounts.values() if a.code == code), None)

    # Restituisce una nuova lista contenente i conti ordinati per codice. La copia evita di esporre al chiamante direttamente il dizionario interno.
    def list_accounts(self) -> list[Account]:
        """Restituisce una nuova lista contenente i conti ordinati per codice. La copia evita di esporre al chiamante direttamente il dizionario interno."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Termina la funzione e restituisce `sorted(self._accounts.values(), key=lambda a: a.code)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
            return sorted(self._accounts.values(), key=lambda a: a.code)

    # ---- operazioni sulle scritture ----------------------------------------
    # Sotto lock verifica ID e chiave idempotente unici, controlla il collegamento dello storno e verifica che tutti i conti citati esistano. Soltanto dopo aver superato tutti i controlli aggiunge la scrittura alla lista e aggiorna tutti gli indici correlati: ID, chiave idempotente e relazione di storno. In questo modo un errore non lascia dati parziali.
    def add_transaction(self, transaction: Transaction) -> None:
        """Sotto lock verifica ID e chiave idempotente unici, controlla il collegamento dello storno e verifica che tutti i conti citati esistano. Soltanto dopo aver superato tutti i controlli aggiunge la scrittura alla lista e aggiorna tutti gli indici correlati: ID, chiave idempotente e relazione di storno. In questo modo un errore non lascia dati parziali."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Controlla se l’identificativo della scrittura è già presente nel repository. Il blocco indentato viene eseguito solo se questa condizione è vera.
            if transaction.id in self._by_id:
                # Interrompe il flusso sollevando `ConflictError(f'transaction {transaction.id!r} already exists')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                raise ConflictError(f"transaction {transaction.id!r} already exists")
            # Valuta l’espressione `transaction.idempotency_key` e assegna il risultato a `key`: valuta l’espressione `transaction.idempotency_key` e ne memorizza il risultato in `key` per il controllo o l’operazione successiva.
            key = transaction.idempotency_key
            # Controlla se è stata fornita una chiave idempotente e questa chiave è già associata a una scrittura. Il blocco indentato viene eseguito solo se questa condizione è vera.
            if key is not None and key in self._by_key:
                # Interrompe il flusso sollevando `ConflictError(f'idempotency key {key!r} already used')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                raise ConflictError(f"idempotency key {key!r} already used")
            # Contiene la rappresentazione JSON della scrittura originale, in modo da confrontarla con la risposta dello storno o con il replay. Espressione: `transaction.reverses`.
            original = transaction.reverses
            # Confronta i valori indicati in `original is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
            if original is not None:
                # Controlla se la scrittura che lo storno dovrebbe compensare non esiste nel repository. Il blocco indentato viene eseguito solo se questa condizione è vera.
                if original not in self._by_id:
                    # Interrompe il flusso sollevando `ConflictError(f'reversed transaction {original!r} does not exist')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                    raise ConflictError(f"reversed transaction {original!r} does not exist")
                # Controlla se la scrittura originale risulta già associata a un altro storno. Il blocco indentato viene eseguito solo se questa condizione è vera.
                if original in self._reversal_of:
                    # Interrompe il flusso sollevando `ConflictError(f'transaction {original!r} is already reversed')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                    raise ConflictError(f"transaction {original!r} is already reversed")
            # Esamina uno alla volta i movimenti contenuti in `transaction.postings`; `posting` rappresenta il singolo Posting sul quale applicare il controllo o il calcolo.
            for posting in transaction.postings:
                # Controlla se il movimento cita un conto che non è presente nel piano dei conti. Il blocco indentato viene eseguito solo se questa condizione è vera.
                if posting.account_id not in self._accounts:
                    # Interrompe il flusso sollevando `ConflictError(f'unknown account {posting.account_id!r}')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                    raise ConflictError(f"unknown account {posting.account_id!r}")
            # Aggiunge `transaction` alla lista indicata da `self._transactions`; la lista viene estesa di un elemento.
            self._transactions.append(transaction)
            # Valuta l’espressione `transaction` e assegna il risultato a `self._by_id[transaction.id]`: riutilizza la scrittura contabile che si sta salvando o ricostruendo, senza modificarlo.
            self._by_id[transaction.id] = transaction
            # Confronta i valori indicati in `key is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
            if key is not None:
                # Valuta l’espressione `transaction` e assegna il risultato a `self._by_key[key]`: riutilizza la scrittura contabile che si sta salvando o ricostruendo, senza modificarlo.
                self._by_key[key] = transaction
            # Confronta i valori indicati in `original is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
            if original is not None:
                # Valuta l’espressione `transaction` e assegna il risultato a `self._reversal_of[original]`: riutilizza la scrittura contabile che si sta salvando o ricostruendo, senza modificarlo.
                self._reversal_of[original] = transaction

    # Recupera dall’indice per ID la scrittura corrispondente; restituisce None se non è presente.
    def get_transaction(self, transaction_id: str) -> Transaction | None:
        """Recupera dall’indice per ID la scrittura corrispondente; restituisce None se non è presente."""
        # Termina la funzione e restituisce `self._by_id.get(transaction_id)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._by_id.get(transaction_id)

    # Usa l’indice delle chiavi idempotenti per recuperare in modo diretto la scrittura associata alla chiave ricevuta. Il servizio la confronterà con il fingerprint della nuova richiesta.
    def get_transaction_by_idempotency_key(self, key: str) -> Transaction | None:
        """Usa l’indice delle chiavi idempotenti per recuperare in modo diretto la scrittura associata alla chiave ricevuta. Il servizio la confronterà con il fingerprint della nuova richiesta."""
        # Termina la funzione e restituisce `self._by_key.get(key)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._by_key.get(key)

    # Consulta la mappa che collega l’ID della scrittura originale alla Transaction che la storna. Se non trova una voce significa che non è stato registrato uno storno.
    def get_reversal_of(self, transaction_id: str) -> Transaction | None:
        """Consulta la mappa che collega l’ID della scrittura originale alla Transaction che la storna. Se non trova una voce significa che non è stato registrato uno storno."""
        # Termina la funzione e restituisce `self._reversal_of.get(transaction_id)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._reversal_of.get(transaction_id)

    # Filtra le scritture per conto e intervallo temporale, mantenendo inclusi i due estremi. Ordina per data, conserva l’ordine di inserimento a parità di data e infine applica offset e limit.
    def list_transactions(
        self,
        *,
        account_id: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Transaction]:
        """Filtra le scritture per conto e intervallo temporale, mantenendo inclusi i due estremi. Ordina per data, conserva l’ordine di inserimento a parità di data e infine applica offset e limit."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Crea `selected` raccogliendo un risultato per ogni elemento ammesso. La comprensione scorre `self._transactions` e applica i filtri indicati.
            selected = [
                # Usa la scrittura contabile (`Transaction`) corrente come valore di questo argomento o elemento.
                t
                # Usa la scrittura contabile (`Transaction`) corrente come valore di questo argomento o elemento.
                for t in self._transactions
                # Usa il limite iniziale dell’intervallo temporale come valore di questo argomento o elemento.
                if (date_from is None or t.date >= date_from)
                # Usa il limite finale dell’intervallo temporale come valore di questo argomento o elemento.
                and (date_to is None or t.date <= date_to)
                # Argomento calcolato tramite `any`: il risultato viene passato alla chiamata esterna.
                and (account_id is None or any(p.account_id == account_id for p in t.postings))
            ]
        # Chiama `selected.sort` passando ``: ordina la raccolta sul posto usando la chiave indicata; nel repository in memoria rende deterministico l’ordine delle scritture prima di applicare la paginazione.
        selected.sort(key=lambda t: t.date)  # L’ordinamento è stabile: a parità di data conserva l’ordine di inserimento.
        # Termina la funzione e restituisce `selected[offset:offset + limit]` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return selected[offset : offset + limit]

    # ---- calcolo di saldi e aggregati --------------------------------------
    # Somma gli importi con segno dei movimenti associati al conto. Se up_to è indicata, ignora le scritture successive a quel giorno. Se non ci sono movimenti il risultato resta zero.
    def balance_of(self, account_id: str, up_to: date | None = None) -> int:
        """Somma gli importi con segno dei movimenti associati al conto. Se up_to è indicata, ignora le scritture successive a quel giorno. Se non ci sono movimenti il risultato resta zero."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Termina la funzione e restituisce `sum((p.amount for t in self._transactions if up_to is None or t.date <= up_to for p in t.postings if p.account_id == account_id))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
            return sum(
                # Usa il singolo movimento contabile (`Posting`) corrente come valore di questo argomento o elemento.
                p.amount
                # Usa la scrittura contabile (`Transaction`) corrente come valore di questo argomento o elemento.
                for t in self._transactions
                # Usa la data massima inclusa nel calcolo del saldo come valore di questo argomento o elemento.
                if up_to is None or t.date <= up_to
                # Usa il singolo movimento contabile (`Posting`) corrente come valore di questo argomento o elemento.
                for p in t.postings
                # Usa l’identificativo del conto che deve essere cercato o filtrato come valore di questo argomento o elemento.
                if p.account_id == account_id
            )

    # Calcola i saldi di tutti i conti in un’unica scansione. Inizializza ogni saldo a zero e aggiunge l’importo di ciascun movimento, ignorando le scritture successive all’eventuale data limite.
    def balances(self, up_to: date | None = None) -> dict[str, int]:
        """Calcola i saldi di tutti i conti in un’unica scansione. Inizializza ogni saldo a zero e aggiunge l’importo di ciascun movimento, ignorando le scritture successive all’eventuale data limite."""
        # Dichiara `totals` con il tipo indicato e, se presente, gli assegna il valore `defaultdict(int)`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
        totals: dict[str, int] = defaultdict(int)
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Scorre le scritture registrate in `self._transactions`; ogni iterazione esamina una Transaction diversa.
            for t in self._transactions:
                # Valuta tutte le condizioni collegate in `up_to is None or t.date <= up_to` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
                if up_to is None or t.date <= up_to:
                    # Esamina uno alla volta i movimenti contenuti in `t.postings`; `p` rappresenta il singolo Posting sul quale applicare il controllo o il calcolo.
                    for p in t.postings:
                        # Aggiorna `totals[p.account_id]` sommando `p.amount` al valore che già contiene. Nel ciclo dell’estratto conto questo accumula il nuovo movimento nel saldo progressivo.
                        totals[p.account_id] += p.amount
        # Termina la funzione e restituisce `dict(totals)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return dict(totals)

    # Ordina le scritture e seleziona i movimenti del conto nell’intervallo inclusivo. Per ogni movimento crea una StatementEntry che combina data, ID e descrizione della scrittura con l’importo del Posting.
    def statement_entries(
        self,
        account_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> list[StatementEntry]:
        """Ordina le scritture e seleziona i movimenti del conto nell’intervallo inclusivo. Per ogni movimento crea una StatementEntry che combina data, ID e descrizione della scrittura con l’importo del Posting."""
        # Acquisisce il lock condiviso prima di leggere o modificare le strutture interne. In questo modo un altro thread non può intervenire nel mezzo della sezione critica; il lock viene rilasciato automaticamente anche se si verifica un errore.
        with self._lock:
            # Valuta l’espressione `sorted(self._transactions, key=lambda t: t.date)` e assegna il risultato a `ordered`: crea una nuova lista ordinata senza modificare la raccolta di partenza.
            ordered = sorted(self._transactions, key=lambda t: t.date)
        # Termina la funzione e restituisce `[StatementEntry(t.date, t.id, t.description, p.amount) for t in ordered if (date_from is None or t.date >= date_from) and (date_to is None or t.date <= date_to) for p in t.postings if p.account_id == account_id]` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return [
            # Argomento calcolato tramite `StatementEntry`: il risultato viene passato alla chiamata esterna.
            StatementEntry(t.date, t.id, t.description, p.amount)
            # Usa la scrittura contabile (`Transaction`) corrente come valore di questo argomento o elemento.
            for t in ordered
            # Usa il limite iniziale dell’intervallo temporale come valore di questo argomento o elemento.
            if (date_from is None or t.date >= date_from) and (date_to is None or t.date <= date_to)
            # Usa il singolo movimento contabile (`Posting`) corrente come valore di questo argomento o elemento.
            for p in t.postings
            # Usa l’identificativo del conto che deve essere cercato o filtrato come valore di questo argomento o elemento.
            if p.account_id == account_id
        ]

    # Non esegue operazioni perché il backend conserva i dati soltanto in memoria e non possiede file o connessioni esterne da chiudere.
    def close(self) -> None:
        """Non esegue operazioni perché il backend conserva i dati soltanto in memoria e non possiede file o connessioni esterne da chiudere."""
