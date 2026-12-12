"""Livello applicativo del progetto. LedgerService coordina gli oggetti del dominio e il repository: crea e disattiva conti, registra scritture, gestisce retry idempotenti e storni e calcola saldi, estratti conto e bilancio di verifica. Qui vivono le regole che richiedono di conoscere lo stato già salvato."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa il generatore di identificativi universali usato quando il servizio non riceve un generatore personalizzato.
import uuid
# Importa `Callable, Sequence` dal modulo `collections.abc`: fornisce interfacce e tipi per funzioni, sequenze e iteratori.
from collections.abc import Callable, Sequence
# Importa `dataclass` dal modulo `dataclasses`: fornisce dataclass e strumenti per creare entità con campi dichiarati e comportamento automatico.
from dataclasses import dataclass
# Importa `date, datetime, timedelta, timezone` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date, datetime, timedelta, timezone

# Importa `ConflictError, NotFoundError, ValidationError` dal modulo `domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from .domain.errors import ConflictError, NotFoundError, ValidationError
# Importa `MAX_DESCRIPTION_LENGTH, Account, AccountType, Posting, Side, Transaction` dal modulo `domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from .domain.models import (
    MAX_DESCRIPTION_LENGTH,
    Account,
    AccountType,
    Posting,
    Side,
    Transaction,
)
# Importa `LedgerRepository` dal modulo `repositories.base`: rende disponibile il contratto comune che il servizio usa senza conoscere il backend concreto.
from .repositories.base import LedgerRepository

# Imposta a 200 il numero massimo di risultati che una singola richiesta può chiedere con la paginazione.
MAX_PAGE_SIZE = 200
# Limita a 128 caratteri la chiave idempotente, così l’identificativo della richiesta resta breve e gestibile dal database.
MAX_IDEMPOTENCY_KEY_LENGTH = 128


# ---- strutture dati restituite dal servizio ----------------------------
# Struttura dati in ingresso al servizio per descrivere un movimento: ID conto, lato Dare/Avere e importo positivo in centesimi. Il segno viene applicato quando si costruisce Posting.
@dataclass(frozen=True)
class PostingInput:
    """Struttura dati in ingresso al servizio per descrivere un movimento: ID conto, lato Dare/Avere e importo positivo in centesimi. Il segno viene applicato quando si costruisce Posting."""

    # Dichiara `account_id` con il tipo annotato; rappresenta identificativo del conto a cui appartiene il movimento. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    account_id: str
    # Dichiara `side` con il tipo annotato; rappresenta lato della partita doppia, Dare oppure Avere. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    side: Side
    # Dichiara `amount` con il tipo annotato; rappresenta importo in centesimi, rappresentato come intero. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    amount: int


# Risultato della registrazione di una scrittura. transaction contiene la scrittura restituita; created indica True se è stata appena salvata e False se il servizio ha restituito una scrittura già esistente dopo un retry idempotente.
@dataclass(frozen=True)
class RecordResult:
    """Risultato della registrazione di una scrittura. transaction contiene la scrittura restituita; created indica True se è stata appena salvata e False se il servizio ha restituito una scrittura già esistente dopo un retry idempotente."""
    # Dichiara `transaction` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    transaction: Transaction
    # Indica se questa chiamata ha inserito una nuova scrittura. False segnala che il servizio ha riconosciuto una richiesta ripetuta e ha restituito la scrittura già presente.
    created: bool  # False quando viene restituita la scrittura originale dopo un retry idempotente


# Risultato della consultazione del saldo di un conto. Contiene il conto, la data limite (se specificata) e il saldo già convertito nel lato normale del conto.
@dataclass(frozen=True)
class AccountBalance:
    """Risultato della consultazione del saldo di un conto. Contiene il conto, la data limite (se specificata) e il saldo già convertito nel lato normale del conto."""
    # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato.
    account: Account
    # Dichiara `as_of` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    as_of: date | None
    # Contiene il saldo espresso sul lato normale del conto, quindi positivo quando il saldo è coerente con la natura del conto.
    balance: int  # saldo espresso sul lato normale del conto


# Singola riga dell’estratto conto. Riporta dati del movimento e saldo progressivo dopo averlo applicato; amount e running_balance sono espressi sul lato normale del conto.
@dataclass(frozen=True)
class StatementLine:
    """Singola riga dell’estratto conto. Riporta dati del movimento e saldo progressivo dopo averlo applicato; amount e running_balance sono espressi sul lato normale del conto."""
    # Dichiara `date` con il tipo annotato; rappresenta data contabile della scrittura o del movimento. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    date: date
    # Dichiara `transaction_id` con il tipo annotato; rappresenta identificativo della scrittura a cui appartiene il movimento. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    transaction_id: str
    # Dichiara `description` con il tipo annotato; rappresenta descrizione leggibile dell’operazione. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    description: str
    # Dichiara `side` con il tipo annotato; rappresenta lato della partita doppia, Dare oppure Avere. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    side: Side
    # Contiene l’importo positivo del singolo movimento; il lato è espresso separatamente in `side`.
    amount: int  # sempre strettamente positivo
    # Contiene il saldo del conto dopo aver applicato la riga, espresso sul lato normale del conto.
    running_balance: int  # saldo progressivo sul lato normale


# Estratto conto completo. Comprende conto, periodo richiesto, saldo iniziale, righe in ordine cronologico e saldo finale.
@dataclass(frozen=True)
class Statement:
    """Estratto conto completo. Comprende conto, periodo richiesto, saldo iniziale, righe in ordine cronologico e saldo finale."""
    # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato.
    account: Account
    # Dichiara `date_from` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    date_from: date | None
    # Dichiara `date_to` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    date_to: date | None
    # Dichiara `opening_balance` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    opening_balance: int
    # Dichiara `lines` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    lines: tuple[StatementLine, ...]
    # Dichiara `closing_balance` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    closing_balance: int


# Riga di un bilancio di verifica: per un conto espone separatamente l’importo Dare e l’importo Avere.
@dataclass(frozen=True)
class TrialBalanceRow:
    """Riga di un bilancio di verifica: per un conto espone separatamente l’importo Dare e l’importo Avere."""
    # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato.
    account: Account
    # Dichiara `debit` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    debit: int
    # Dichiara `credit` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    credit: int


# Bilancio di verifica completo. Contiene data di riferimento, righe per conto e totali Dare/Avere; balanced confronta i due totali.
@dataclass(frozen=True)
class TrialBalance:
    """Bilancio di verifica completo. Contiene data di riferimento, righe per conto e totali Dare/Avere; balanced confronta i due totali."""
    # Dichiara `as_of` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    as_of: date | None
    # Contiene le righe lette dal database o le righe accumulate per il report.
    rows: tuple[TrialBalanceRow, ...]
    # Dichiara `total_debit` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    total_debit: int
    # Dichiara `total_credit` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    total_credit: int

    # Metodo `balanced` del modulo `src/ledgerlite/services.py`. Riceve i parametri indicati nella firma; le annotazioni di tipo documentano i valori attesi. I commenti nel corpo spiegano ogni assegnazione, controllo, ciclo, chiamata e valore restituito. La sua responsabilità è quella indicata dalla classe e dal punto del flusso in cui viene invocato.
    @property
    def balanced(self) -> bool:
        """Metodo `balanced` del modulo `src/ledgerlite/services.py`. Riceve i parametri indicati nella firma; le annotazioni di tipo documentano i valori attesi. I commenti nel corpo spiegano ogni assegnazione, controllo, ciclo, chiamata e valore restituito. La sua responsabilità è quella indicata dalla classe e dal punto del flusso in cui viene invocato."""
        # Termina la funzione e restituisce `self.total_debit == self.total_credit` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self.total_debit == self.total_credit


# Restituisce la data e ora correnti in UTC. Viene usata come orologio predefinito; nei test il servizio riceve invece una funzione finta che restituisce sempre lo stesso istante, così i risultati sono ripetibili.
def _utc_now() -> datetime:
    """Restituisce la data e ora correnti in UTC. Viene usata come orologio predefinito; nei test il servizio riceve invece una funzione finta che restituisce sempre lo stesso istante, così i risultati sono ripetibili."""
    # Termina la funzione e restituisce `datetime.now(timezone.utc)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return datetime.now(timezone.utc)


# Servizio applicativo che coordina dominio e repository. Contiene i casi d’uso, applica le regole che dipendono dallo stato già registrato e prepara i report contabili.
class LedgerService:
    """Servizio applicativo che coordina dominio e repository. Contiene i casi d’uso, applica le regole che dipendono dallo stato già registrato e prepara i report contabili."""
    # Riceve il repository e due dipendenze sostituibili: la funzione che fornisce l’orario e quella che genera gli ID. Salva queste tre dipendenze nell’istanza. In questo modo LedgerService non sceglie direttamente SQLite o l’orologio di sistema e i test possono controllare ambiente, date e identificativi.
    def __init__(
        self,
        repository: LedgerRepository,
        *,
        clock: Callable[[], datetime] = _utc_now,
        id_factory: Callable[[], str] = lambda: str(uuid.uuid4()),
    ) -> None:
        """Riceve il repository e due dipendenze sostituibili: la funzione che fornisce l’orario e quella che genera gli ID. Salva queste tre dipendenze nell’istanza. In questo modo LedgerService non sceglie direttamente SQLite o l’orologio di sistema e i test possono controllare ambiente, date e identificativi."""
        # Conserva il repository ricevuto nel servizio: tutte le operazioni successive useranno questo oggetto per leggere e salvare i dati, indipendentemente dal backend concreto.
        self._repo = repository
        # Conserva la funzione che fornisce l’orario corrente. Nei test può essere un clock fisso; in produzione è il clock reale.
        self._clock = clock
        # Conserva la funzione generatrice degli ID: in produzione produce identificativi univoci, mentre nei test può produrre valori sequenziali e prevedibili.
        self._new_id = id_factory

    # Chiama il clock configurato nel servizio, ottiene un datetime e ne estrae la parte date. Le regole sulle date future usano questa proprietà invece di leggere direttamente l’orologio di sistema.
    def today(self) -> date:
        """Chiama il clock configurato nel servizio, ottiene un datetime e ne estrae la parte date. Le regole sulle date future usano questa proprietà invece di leggere direttamente l’orologio di sistema."""
        # Termina la funzione e restituisce `self._clock().date()` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._clock().date()

    # ---- operazioni sui conti ----------------------------------------------
    # Riceve codice, nome e tipo. Se type è una stringa prova a convertirla nell’enum AccountType; un valore sconosciuto viene trasformato in ValidationError. Poi genera un ID, crea Account (che valida i campi), lo salva tramite repository e restituisce l’oggetto creato.
    def create_account(self, code: str, name: str, account_type: AccountType | str) -> Account:
        """Riceve codice, nome e tipo. Se type è una stringa prova a convertirla nell’enum AccountType; un valore sconosciuto viene trasformato in ValidationError. Poi genera un ID, crea Account (che valida i campi), lo salva tramite repository e restituisce l’oggetto creato."""
        # Controlla se il tipo ricevuto non è già un valore dell’enumerazione AccountType e deve essere convertito o rifiutato. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if not isinstance(account_type, AccountType):
            # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
            try:
                # Converte la stringa ricevuta nel corrispondente valore dell’enum AccountType; se la stringa non coincide con una categoria prevista, la conversione solleva ValueError e il servizio la traduce in ValidationError.
                account_type = AccountType(account_type)
            # Intercetta l’eccezione `ValueError`. Il blocco seguente decide come gestirla senza lasciare proseguire il percorso che ha generato l’errore.
            except ValueError:
                # Crea una stringa con tutti i valori ammessi di AccountType, separandoli con virgola e spazio. Serve a costruire un messaggio di errore che elenca le categorie valide.
                allowed = ", ".join(t.value for t in AccountType)
                # Interrompe il flusso sollevando `ValidationError(f'account type must be one of: {allowed}')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                raise ValidationError(f"account type must be one of: {allowed}") from None
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `Account(id=self._new_id(), code=code, name=name, type=account_type)`.
        account = Account(id=self._new_id(), code=code, name=name, type=account_type)
        # Salva il conto `account` nel repository. Il backend controlla ID/codice univoci e segnala un conflitto se trova un duplicato.
        self._repo.add_account(account)
        # Termina la funzione e restituisce `account` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return account

    # Chiede al repository il conto con l’ID ricevuto. Se il repository restituisce None, il servizio solleva NotFoundError; altrimenti restituisce il conto trovato.
    def get_account(self, account_id: str) -> Account:
        """Chiede al repository il conto con l’ID ricevuto. Se il repository restituisce None, il servizio solleva NotFoundError; altrimenti restituisce il conto trovato."""
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `self._repo.get_account(account_id)`.
        account = self._repo.get_account(account_id)
        # Controlla se la ricerca non ha trovato il conto richiesto. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
        if account is None:
            # Interrompe il flusso sollevando `NotFoundError(f'account {account_id!r} not found')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise NotFoundError(f"account {account_id!r} not found")
        # Termina la funzione e restituisce `account` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return account

    # Delega al repository la lettura di tutti i conti e restituisce l’elenco. L’ordinamento per codice è responsabilità del contratto del repository, quindi il servizio non duplica tale logica.
    def list_accounts(self) -> list[Account]:
        """Delega al repository la lettura di tutti i conti e restituisce l’elenco. L’ordinamento per codice è responsabilità del contratto del repository, quindi il servizio non duplica tale logica."""
        # Termina la funzione e restituisce `self._repo.list_accounts()` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._repo.list_accounts()

    # Recupera il conto e, se è già inattivo, lo restituisce senza ulteriori modifiche (ripetere l’operazione è innocuo). Se è attivo calcola il saldo: un saldo diverso da zero produce ConflictError. Con saldo zero crea una copia inattiva, aggiorna il repository e restituisce la nuova copia.
    def deactivate_account(self, account_id: str) -> Account:
        """Recupera il conto e, se è già inattivo, lo restituisce senza ulteriori modifiche (ripetere l’operazione è innocuo). Se è attivo calcola il saldo: un saldo diverso da zero produce ConflictError. Con saldo zero crea una copia inattiva, aggiorna il repository e restituisce la nuova copia."""
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `self.get_account(account_id)`.
        account = self.get_account(account_id)
        # Controlla se il conto non è attivo e quindi non può ricevere nuovi movimenti. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
        if not account.active:
            # Termina la funzione e restituisce `account` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
            return account  # operazione idempotente: ripeterla non produce effetti aggiuntivi
        # Controlla se il conto presenta ancora un saldo diverso da zero, quindi non può essere disattivato. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if self._repo.balance_of(account.id) != 0:
            # Interrompe il flusso sollevando `ConflictError('cannot deactivate an account with a non-zero balance')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ConflictError("cannot deactivate an account with a non-zero balance")
        # Crea una nuova copia del conto con active=False; l’oggetto originale resta invariato perché Account è immutabile.
        closed = account.deactivated()
        # Chiama `self._repo.update_account` passando `closed`: salva nel repository i nuovi valori del conto, mantenendo lo stesso identificativo.
        self._repo.update_account(closed)
        # Termina la funzione e restituisce `closed` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return closed

    # ---- operazioni sulle scritture ----------------------------------------
    # Coordina la registrazione. Valida prima la chiave idempotente, se presente; costruisce una Transaction candidata convertendo ogni PostingInput in Posting, così il dominio verifica almeno due movimenti e quadratura. Cerca poi la chiave già usata: se trova una scrittura con fingerprint uguale restituisce quella esistente con created=False; se il contenuto è diverso solleva ConflictError. Solo per una richiesta nuova verifica che la data non sia futura e che tutti i conti esistano e siano attivi; infine salva la Transaction e restituisce created=True.
    def record_transaction(
        self,
        tx_date: date,
        description: str,
        postings: Sequence[PostingInput],
        idempotency_key: str | None = None,
    ) -> RecordResult:
        """Coordina la registrazione. Valida prima la chiave idempotente, se presente; costruisce una Transaction candidata convertendo ogni PostingInput in Posting, così il dominio verifica almeno due movimenti e quadratura. Cerca poi la chiave già usata: se trova una scrittura con fingerprint uguale restituisce quella esistente con created=False; se il contenuto è diverso solleva ConflictError. Solo per una richiesta nuova verifica che la data non sia futura e che tutti i conti esistano e siano attivi; infine salva la Transaction e restituisce created=True."""
        # Confronta i valori indicati in `idempotency_key is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if idempotency_key is not None:
            # Chiama `self._validate_idempotency_key` passando `idempotency_key`: controlla che la chiave sia una stringa non vuota, stampabile e lunga al massimo 128 caratteri; altrimenti interrompe la registrazione con un errore di validazione.
            self._validate_idempotency_key(idempotency_key)
        # Salva il risultato in `candidate`: rappresenta la scrittura candidata al salvataggio; il costruttore Transaction esegue prima i controlli strutturali del dominio. L’espressione valutata è `Transaction(id=self._new_id(), date=tx_date, description=description, postings=tuple((Posting.from_side(p.account_id, p.side, p.amount) for p in postings)), created_at=self._clock(), idempotency_key=idempotency_key)`.
        candidate = Transaction(  # validates T1, T2, T3
            # Parametro `id`: Identificativo univoco da assegnare all’oggetto.
            id=self._new_id(),
            # Parametro `date`: Data contabile dell’operazione.
            date=tx_date,
            # Parametro `description`: Descrizione testuale che permette di riconoscere l’operazione.
            description=description,
            # Parametro `postings`: Elenco dei movimenti che compongono la scrittura; la somma con segno deve essere zero.
            postings=tuple(Posting.from_side(p.account_id, p.side, p.amount) for p in postings),
            # Parametro `created_at`: Istante di creazione usato per registrare quando la scrittura è stata inserita.
            created_at=self._clock(),
            # Parametro `idempotency_key`: Chiave che permette di riconoscere un nuovo invio della stessa richiesta.
            idempotency_key=idempotency_key,
        )
        # Confronta i valori indicati in `idempotency_key is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if idempotency_key is not None:
            # Salva il risultato in `existing`: contiene la scrittura già associata alla chiave idempotente, se una richiesta precedente l’ha registrata. L’espressione valutata è `self._repo.get_transaction_by_idempotency_key(idempotency_key)`.
            existing = self._repo.get_transaction_by_idempotency_key(idempotency_key)
            # Controlla se la chiave idempotente è già presente nel repository e potrebbe trattarsi di un retry. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
            if existing is not None:  # T7
                # Confronta i valori indicati in `existing.fingerprint() != candidate.fingerprint()`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
                if existing.fingerprint() != candidate.fingerprint():
                    # Interrompe il flusso sollevando `ConflictError('idempotency key already used with a different payload')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                    raise ConflictError("idempotency key already used with a different payload")
                # Termina la funzione e restituisce `RecordResult(existing, created=False)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
                return RecordResult(existing, created=False)
        # Chiama `self._ensure_not_future` passando `candidate.date`: confronta la data della scrittura con la data corrente fornita dal clock. Se è futura solleva ValidationError e impedisce il salvataggio.
        self._ensure_not_future(candidate.date)  # T5
        # Chiama `self._ensure_accounts_usable` passando `candidate.postings`: controlla che ogni conto citato nei movimenti esista e sia attivo; segnala un conto mancante o disattivato prima della persistenza.
        self._ensure_accounts_usable(candidate.postings)  # T4
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self._repo.add_transaction(candidate)
        # Termina la funzione e restituisce `RecordResult(candidate, created=True)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return RecordResult(candidate, created=True)

    # Recupera la scrittura originale; impedisce di stornare una scrittura che è già uno storno o che possiede già uno storno. Determina data e descrizione dello storno, controlla che la data non preceda l’originale e non sia futura, costruisce una nuova Transaction con i movimenti invertiti e il campo reverses collegato all’originale. Verifica che i conti coinvolti siano ancora utilizzabili, salva il nuovo record e lo restituisce. L’originale non viene mai modificato.
    def reverse_transaction(
        self,
        transaction_id: str,
        *,
        on: date | None = None,
        description: str | None = None,
    ) -> Transaction:
        """Recupera la scrittura originale; impedisce di stornare una scrittura che è già uno storno o che possiede già uno storno. Determina data e descrizione dello storno, controlla che la data non preceda l’originale e non sia futura, costruisce una nuova Transaction con i movimenti invertiti e il campo reverses collegato all’originale. Verifica che i conti coinvolti siano ancora utilizzabili, salva il nuovo record e lo restituisce. L’originale non viene mai modificato."""
        # Contiene la rappresentazione JSON della scrittura originale, in modo da confrontarla con la risposta dello storno o con il replay. Espressione: `self.get_transaction(transaction_id)`.
        original = self.get_transaction(transaction_id)
        # Controlla se la scrittura richiesta è già uno storno e non può essere stornata a sua volta. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if original.reverses is not None:  # R1
            # Interrompe il flusso sollevando `ConflictError('a reversal transaction cannot be reversed')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ConflictError("a reversal transaction cannot be reversed")
        # Controlla se esiste già uno storno collegato alla scrittura originale, quindi un secondo storno è vietato. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if self._repo.get_reversal_of(original.id) is not None:  # R2
            # Interrompe il flusso sollevando `ConflictError('transaction has already been reversed')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ConflictError("transaction has already been reversed")
        # Usa la data indicata dal chiamante quando presente; se non viene specificata, prende la data corrente dal clock del servizio.
        reversal_date = on if on is not None else self.today()
        # Controlla se la data scelta per lo storno precede la data della scrittura originale. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if reversal_date < original.date:  # R3
            # Interrompe il flusso sollevando `ValidationError('reversal date cannot precede the original transaction date')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("reversal date cannot precede the original transaction date")
        # Chiama `self._ensure_not_future` passando `reversal_date`: confronta la data della scrittura con la data corrente fornita dal clock. Se è futura solleva ValidationError e impedisce il salvataggio.
        self._ensure_not_future(reversal_date)
        # Contiene la nuova scrittura di storno restituita dal servizio; l’oggetto originale rimane separato e invariato. Espressione: `Transaction(id=self._new_id(), date=reversal_date, description=description or f'Reversal: {original.description}'[:MAX_DESCRIPTION_LENGTH], postings=original.reversed_postings(), created_at=self._clock(), reverses=original.id)`.
        reversal = Transaction(
            # Parametro `id`: Identificativo univoco da assegnare all’oggetto.
            id=self._new_id(),
            # Parametro `date`: Data contabile dell’operazione.
            date=reversal_date,
            # Parametro `description`: Descrizione testuale che permette di riconoscere l’operazione.
            description=description or f"Reversal: {original.description}"[:MAX_DESCRIPTION_LENGTH],
            # Parametro `postings`: Elenco dei movimenti che compongono la scrittura; la somma con segno deve essere zero.
            postings=original.reversed_postings(),
            # Parametro `created_at`: Istante di creazione usato per registrare quando la scrittura è stata inserita.
            created_at=self._clock(),
            # Parametro `reverses`: Identificativo della scrittura originale che questa nuova scrittura compensa.
            reverses=original.id,
        )
        # Chiama `self._ensure_accounts_usable` passando `reversal.postings`: controlla che ogni conto citato nei movimenti esista e sia attivo; segnala un conto mancante o disattivato prima della persistenza.
        self._ensure_accounts_usable(reversal.postings)  # R4
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self._repo.add_transaction(reversal)
        # Termina la funzione e restituisce `reversal` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return reversal

    # Cerca una scrittura per identificativo nel repository. Se non esiste converte il risultato None in NotFoundError; se esiste restituisce la Transaction completa.
    def get_transaction(self, transaction_id: str) -> Transaction:
        """Cerca una scrittura per identificativo nel repository. Se non esiste converte il risultato None in NotFoundError; se esiste restituisce la Transaction completa."""
        # Recupera la scrittura completa con tutti i movimenti collegati. Il risultato viene assegnato a `transaction` per essere usato nei passaggi successivi.
        transaction = self._repo.get_transaction(transaction_id)
        # Controlla se la ricerca non ha trovato la scrittura richiesta. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
        if transaction is None:
            # Interrompe il flusso sollevando `NotFoundError(f'transaction {transaction_id!r} not found')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise NotFoundError(f"transaction {transaction_id!r} not found")
        # Termina la funzione e restituisce `transaction` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return transaction

    # Valida i parametri di paginazione e l’intervallo temporale. Se è stato indicato un conto, verifica che esista. Poi inoltra i filtri al repository, che applica conto, date, ordinamento, limit e offset, e restituisce l’elenco ottenuto.
    def list_transactions(
        self,
        *,
        account_id: str | None = None,
        date_from: date | None = None,
        date_to: date | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Transaction]:
        """Valida i parametri di paginazione e l’intervallo temporale. Se è stato indicato un conto, verifica che esista. Poi inoltra i filtri al repository, che applica conto, date, ordinamento, limit e offset, e restituisce l’elenco ottenuto."""
        # Controlla se il limite di risultati non è compreso tra 1 e il massimo consentito. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if not 1 <= limit <= MAX_PAGE_SIZE:
            # Interrompe il flusso sollevando `ValidationError(f'limit must be between 1 and {MAX_PAGE_SIZE}')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(f"limit must be between 1 and {MAX_PAGE_SIZE}")
        # Controlla se la posizione di partenza della pagina è negativa e non è valida. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if offset < 0:
            # Interrompe il flusso sollevando `ValidationError('offset must not be negative')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("offset must not be negative")
        # Chiama `self._ensure_range` passando `date_from, date_to`: verifica che la data iniziale non sia successiva alla data finale. Un intervallo invertito viene rifiutato prima di interrogare il repository.
        self._ensure_range(date_from, date_to)
        # Confronta i valori indicati in `account_id is not None`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if account_id is not None:
            # Chiama `self.get_account` passando `account_id`: recupera un conto tramite identificativo; il servizio trasforma l’eventuale risultato assente in NotFoundError.
            self.get_account(account_id)
        # Termina la funzione e restituisce `self._repo.list_transactions(account_id=account_id, date_from=date_from, date_to=date_to, limit=limit, offset=offset)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self._repo.list_transactions(
            # Parametro `account_id`: Identificativo del conto a cui è collegato il movimento.
            account_id=account_id, date_from=date_from, date_to=date_to, limit=limit, offset=offset
        )

    # ---- reports --------------------------------------------------------
    # Verifica che il conto esista, richiede al repository la somma con segno dei suoi movimenti fino alla data indicata e converte il risultato sul lato normale del tipo di conto. Restituisce AccountBalance, che contiene conto, data di riferimento e saldo da mostrare.
    def get_balance(self, account_id: str, as_of: date | None = None) -> AccountBalance:
        """Verifica che il conto esista, richiede al repository la somma con segno dei suoi movimenti fino alla data indicata e converte il risultato sul lato normale del tipo di conto. Restituisce AccountBalance, che contiene conto, data di riferimento e saldo da mostrare."""
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `self.get_account(account_id)`.
        account = self.get_account(account_id)
        # Salva il risultato in `signed`: contiene il saldo interno Dare meno Avere prima della conversione sul lato normale. L’espressione valutata è `self._repo.balance_of(account.id, as_of)`.
        signed = self._repo.balance_of(account.id, as_of)
        # Termina la funzione e restituisce `AccountBalance(account, as_of, account.type.natural_balance(signed))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return AccountBalance(account, as_of, account.type.natural_balance(signed))

    # Costruisce l’estratto conto per un intervallo inclusivo. Recupera il conto e verifica le date. Calcola il saldo di apertura fino al giorno precedente all’inizio del periodo; poi scorre le righe fornite dal repository, aggiorna il saldo progressivo e crea una StatementLine per ogni movimento. Infine restituisce conto, intervallo, apertura, righe e saldo di chiusura espressi sul lato normale.
    def get_statement(
        self,
        account_id: str,
        date_from: date | None = None,
        date_to: date | None = None,
    ) -> Statement:
        """Costruisce l’estratto conto per un intervallo inclusivo. Recupera il conto e verifica le date. Calcola il saldo di apertura fino al giorno precedente all’inizio del periodo; poi scorre le righe fornite dal repository, aggiorna il saldo progressivo e crea una StatementLine per ogni movimento. Infine restituisce conto, intervallo, apertura, righe e saldo di chiusura espressi sul lato normale."""
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `self.get_account(account_id)`.
        account = self.get_account(account_id)
        # Chiama `self._ensure_range` passando `date_from, date_to`: verifica che la data iniziale non sia successiva alla data finale. Un intervallo invertito viene rifiutato prima di interrogare il repository.
        self._ensure_range(date_from, date_to)
        # Salva il risultato in `opening_signed`: memorizza il saldo con segno accumulato prima dell’inizio dell’intervallo dell’estratto conto. L’espressione valutata è `0`.
        opening_signed = 0
        # Controlla se la data iniziale è presente e non è la data minima: è quindi possibile calcolare il giorno precedente per il saldo di apertura. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if date_from is not None and date_from > date.min:
            # Salva il risultato in `opening_signed`: memorizza il saldo con segno accumulato prima dell’inizio dell’intervallo dell’estratto conto. L’espressione valutata è `self._repo.balance_of(account.id, date_from - timedelta(days=1))`.
            opening_signed = self._repo.balance_of(account.id, date_from - timedelta(days=1))
        # Salva il risultato in `running`: memorizza il saldo progressivo con segno, aggiornato dopo ogni movimento dell’estratto conto. L’espressione valutata è `opening_signed`.
        running = opening_signed
        # Dichiara `lines` con il tipo indicato e, se presente, gli assegna il valore `[]`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
        lines: list[StatementLine] = []
        # Scorre in ordine cronologico le righe dell’estratto conto restituite dal repository. A ogni passaggio `entry` rappresenta un movimento da applicare al saldo progressivo.
        for entry in self._repo.statement_entries(account.id, date_from, date_to):
            # Aggiorna `running` sommando `entry.amount` al valore che già contiene. Nel ciclo dell’estratto conto questo accumula il nuovo movimento nel saldo progressivo.
            running += entry.amount
            # Aggiunge `StatementLine(date=entry.date, t...` alla lista indicata da `lines`; la lista viene estesa di un elemento.
            lines.append(
                # Crea una riga dell’estratto conto con dati della scrittura, lato, importo e saldo progressivo.
                StatementLine(
                    # Parametro `date`: Data contabile dell’operazione.
                    date=entry.date,
                    # Parametro `transaction_id`: Valore assegnato al parametro `transaction_id` della chiamata.
                    transaction_id=entry.transaction_id,
                    # Parametro `description`: Descrizione testuale che permette di riconoscere l’operazione.
                    description=entry.description,
                    # Parametro `side`: Lato della partita doppia: Dare oppure Avere.
                    side=Side.DEBIT if entry.amount > 0 else Side.CREDIT,
                    # Parametro `amount`: Importo positivo in centesimi; il lato determina il segno interno.
                    amount=abs(entry.amount),
                    # Parametro `running_balance`: Valore assegnato al parametro `running_balance` della chiamata.
                    running_balance=account.type.natural_balance(running),
                )
            )
        # Termina la funzione e restituisce `Statement(account=account, date_from=date_from, date_to=date_to, opening_balance=account.type.natural_balance(opening_signed), lines=tuple(lines), closing_balance=account.type.natural_balance(running))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return Statement(
            # Parametro `account`: Entità Account da usare per il controllo o l’operazione.
            account=account,
            # Parametro `date_from`: Inizio dell’intervallo temporale richiesto, incluso nel filtro.
            date_from=date_from,
            # Parametro `date_to`: Fine dell’intervallo temporale richiesto, inclusa nel filtro.
            date_to=date_to,
            # Parametro `opening_balance`: Valore assegnato al parametro `opening_balance` della chiamata.
            opening_balance=account.type.natural_balance(opening_signed),
            # Parametro `lines`: Valore assegnato al parametro `lines` della chiamata.
            lines=tuple(lines),
            # Parametro `closing_balance`: Valore assegnato al parametro `closing_balance` della chiamata.
            closing_balance=account.type.natural_balance(running),
        )

    # Richiede al repository i saldi di tutti i conti alla data indicata. Per ogni conto converte il saldo con segno in una riga Dare oppure Avere; include anche conti senza movimenti. Somma le colonne e restituisce TrialBalance, la cui proprietà balanced segnala se i totali coincidono.
    def get_trial_balance(self, as_of: date | None = None) -> TrialBalance:
        """Richiede al repository i saldi di tutti i conti alla data indicata. Per ogni conto converte il saldo con segno in una riga Dare oppure Avere; include anche conti senza movimenti. Somma le colonne e restituisce TrialBalance, la cui proprietà balanced segnala se i totali coincidono."""
        # Chiede al repository i saldi con segno di tutti i conti fino alla data indicata. Il dizionario risultante permette di costruire una riga di report per ciascun conto.
        balances = self._repo.balances(as_of)
        # Contiene le righe lette dal database o le righe accumulate per il report. Espressione: `[]`.
        rows = []
        # Scorre i conti contenuti in `self._repo.list_accounts()`; a ogni passaggio `account` rappresenta un Account diverso del piano dei conti.
        for account in self._repo.list_accounts():
            # Legge il saldo del conto dal dizionario; se il conto non ha movimenti, usa zero come saldo iniziale invece di restituire None.
            net = balances.get(account.id, 0)
            # Aggiunge `TrialBalanceRow(account, debit=m...` alla lista indicata da `rows`; la lista viene estesa di un elemento.
            rows.append(TrialBalanceRow(account, debit=max(net, 0), credit=max(-net, 0)))
        # Termina la funzione e restituisce `TrialBalance(as_of=as_of, rows=tuple(rows), total_debit=sum((r.debit for r in rows)), total_credit=sum((r.credit for r in rows)))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return TrialBalance(
            # Parametro `as_of`: Data limite inclusiva fino alla quale calcolare il saldo o il report.
            as_of=as_of,
            # Parametro `rows`: Valore assegnato al parametro `rows` della chiamata.
            rows=tuple(rows),
            # Parametro `total_debit`: Valore assegnato al parametro `total_debit` della chiamata.
            total_debit=sum(r.debit for r in rows),
            # Parametro `total_credit`: Valore assegnato al parametro `total_credit` della chiamata.
            total_credit=sum(r.credit for r in rows),
        )

    # ---- internal checks ------------------------------------------------
    # Confronta la data dell’operazione con today. Se la data richiesta è successiva alla data corrente controllata dal clock, solleva ValidationError; altrimenti il controllo termina senza effetti.
    def _ensure_not_future(self, day: date) -> None:
        """Confronta la data dell’operazione con today. Se la data richiesta è successiva alla data corrente controllata dal clock, solleva ValidationError; altrimenti il controllo termina senza effetti."""
        # Controlla se la data contabile richiesta è successiva alla data corrente fornita dal servizio. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if day > self.today():
            # Interrompe il flusso sollevando `ValidationError('transaction date cannot be in the future')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("transaction date cannot be in the future")

    # Esamina gli ID dei conti citati dai movimenti. Usa un insieme per non ripetere il controllo se lo stesso conto compare più volte; per ogni ID recupera il conto, genera NotFoundError se manca e ConflictError se è disattivato.
    def _ensure_accounts_usable(self, postings: Sequence[Posting]) -> None:
        """Esamina gli ID dei conti citati dai movimenti. Usa un insieme per non ripetere il controllo se lo stesso conto compare più volte; per ogni ID recupera il conto, genera NotFoundError se manca e ConflictError se è disattivato."""
        # Esamina uno alla volta gli elementi di `dict.fromkeys((p.account_id for p in postings))`. A ogni iterazione `account_id` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for account_id in dict.fromkeys(p.account_id for p in postings):
            # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `self._repo.get_account(account_id)`.
            account = self._repo.get_account(account_id)
            # Controlla se la ricerca non ha trovato il conto richiesto. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
            if account is None:
                # Interrompe il flusso sollevando `NotFoundError(f'account {account_id!r} not found')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                raise NotFoundError(f"account {account_id!r} not found")
            # Controlla se il conto non è attivo e quindi non può ricevere nuovi movimenti. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
            if not account.active:
                # Interrompe il flusso sollevando `ConflictError(f'account {account.code!r} is inactive')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
                raise ConflictError(f"account {account.code!r} is inactive")

    # Controlla che la data iniziale non sia successiva alla data finale. Se l’intervallo è invertito genera ValidationError prima di eseguire query; gli estremi uguali sono ammessi.
    @staticmethod
    def _ensure_range(date_from: date | None, date_to: date | None) -> None:
        """Controlla che la data iniziale non sia successiva alla data finale. Se l’intervallo è invertito genera ValidationError prima di eseguire query; gli estremi uguali sono ammessi."""
        # Controlla se sono presenti entrambe le date ma l’inizio è successivo alla fine, quindi l’intervallo è invertito. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if date_from is not None and date_to is not None and date_from > date_to:
            # Interrompe il flusso sollevando `ValidationError('date_from must not be after date_to')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("date_from must not be after date_to")

    # Verifica che la chiave sia una stringa non vuota, composta da caratteri stampabili e lunga al massimo 128 caratteri. Blocca valori non adatti a identificare in modo stabile una richiesta ripetuta.
    @staticmethod
    def _validate_idempotency_key(key: str) -> None:
        """Verifica che la chiave sia una stringa non vuota, composta da caratteri stampabili e lunga al massimo 128 caratteri. Blocca valori non adatti a identificare in modo stabile una richiesta ripetuta."""
        # Controlla se la chiave idempotente non è una stringa stampabile oppure è vuota o supera 128 caratteri. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if (
            # Argomento calcolato tramite `isinstance`: il risultato viene passato alla chiamata esterna.
            not isinstance(key, str)
            # Passa il valore numerico `1` come dato del parametro o della collezione.
            or not 1 <= len(key) <= MAX_IDEMPOTENCY_KEY_LENGTH
            # Argomento calcolato tramite `key.isprintable`: il risultato viene passato alla chiamata esterna.
            or not key.isprintable()
        ):
            # Interrompe il flusso sollevando `ValidationError(f'idempotency key must be 1-{MAX_IDEMPOTENCY_KEY_LENGTH} printable characters')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(
                # Testo letterale `idempotency key must be 1-` usato come valore di questo parametro o elemento.
                f"idempotency key must be 1-{MAX_IDEMPOTENCY_KEY_LENGTH} printable characters"
            )
