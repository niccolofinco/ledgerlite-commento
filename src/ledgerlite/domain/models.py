"""Definisce il modello contabile: Side, AccountType, Account, Posting e Transaction. Dare viene rappresentato con un intero positivo, Avere con un intero negativo. Le dataclass frozen rendono le entità immutabili e i costruttori verificano le regole strutturali."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa `re`, il modulo delle espressioni regolari. Viene usato per compilare e applicare i modelli che validano importi e codici conto.
import re
# Importa `dataclass, replace` dal modulo `dataclasses`: fornisce dataclass e strumenti per creare entità con campi dichiarati e comportamento automatico.
from dataclasses import dataclass, replace
# Importa `date, datetime` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date, datetime
# Importa `Enum` dal modulo `enum`: fornisce Enum per definire insiemi chiusi di valori ammessi.
from enum import Enum

# Importa `ValidationError` dal modulo `errors`: rende disponibili le eccezioni del dominio usate per segnalare dati non validi, risorse assenti o conflitti.
from .errors import ValidationError
# Importa `MAX_AMOUNT` dal modulo `money`: rende disponibili `MAX_AMOUNT` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from .money import MAX_AMOUNT

# Compila la regex che ammette codici conto inizianti con una lettera maiuscola o una cifra e seguiti da al massimo 19 caratteri tra lettere, cifre, punto, trattino e underscore.
# Compila e conserva il modello di testo usato per la validazione successiva. Espressione: `re.compile('[A-Z0-9][A-Z0-9._-]{0,19}')`.
ACCOUNT_CODE_RE = re.compile(r"[A-Z0-9][A-Z0-9._-]{0,19}")
# Imposta a 100 il numero massimo di caratteri ammessi per il nome di un conto.
MAX_NAME_LENGTH = 100
# Imposta a 200 il numero massimo di caratteri ammessi nella descrizione di una scrittura.
MAX_DESCRIPTION_LENGTH = 200


# Enum che rappresenta il lato della partita doppia. DEBIT corrisponde al segno positivo, CREDIT al segno negativo.
class Side(str, Enum):
    """Enum che rappresenta il lato della partita doppia. DEBIT corrisponde al segno positivo, CREDIT al segno negativo."""
    # Definisce il valore testuale dell’enumerazione che rappresenta il lato Dare nelle richieste API.
    DEBIT = "debit"
    # Definisce il valore testuale dell’enumerazione che rappresenta il lato Avere nelle richieste API.
    CREDIT = "credit"

    # Restituisce il segno associato al lato contabile: +1 per Dare e -1 per Avere. Posting.from_side moltiplica questo valore per un importo positivo per ottenere la rappresentazione interna con segno.
    @property
    def sign(self) -> int:
        """Restituisce il segno associato al lato contabile: +1 per Dare e -1 per Avere. Posting.from_side moltiplica questo valore per un importo positivo per ottenere la rappresentazione interna con segno."""
        # Termina la funzione e restituisce `1 if self is Side.DEBIT else -1` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return 1 if self is Side.DEBIT else -1


# Enum delle categorie di conto supportate: attività, passività, patrimonio netto, ricavo e costo. La categoria determina il lato normale del saldo.
class AccountType(str, Enum):
    """Enum delle categorie di conto supportate: attività, passività, patrimonio netto, ricavo e costo. La categoria determina il lato normale del saldo."""
    # Rappresenta la categoria dei conti di attività, come Cassa e Banca, che aumentano normalmente in Dare.
    ASSET = "asset"
    # Rappresenta la categoria dei conti di passività, come un prestito, che aumentano normalmente in Avere.
    LIABILITY = "liability"
    # Rappresenta la categoria del patrimonio netto, per esempio il capitale del proprietario.
    EQUITY = "equity"
    # Rappresenta la categoria dei ricavi, che aumentano normalmente in Avere.
    INCOME = "income"
    # Rappresenta la categoria dei costi, che aumentano normalmente in Dare.
    EXPENSE = "expense"

    # Stabilisce il lato sul quale il tipo di conto aumenta normalmente. Attività e costi crescono in Dare; passività, patrimonio netto e ricavi crescono in Avere. Il risultato viene usato per mostrare i saldi in modo naturale nei report.
    @property
    def normal_side(self) -> Side:
        """Stabilisce il lato sul quale il tipo di conto aumenta normalmente. Attività e costi crescono in Dare; passività, patrimonio netto e ricavi crescono in Avere. Il risultato viene usato per mostrare i saldi in modo naturale nei report."""
        # Confronta i valori indicati in `self in (AccountType.ASSET, AccountType.EXPENSE)`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if self in (AccountType.ASSET, AccountType.EXPENSE):
            # Termina la funzione e restituisce `Side.DEBIT` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
            return Side.DEBIT
        # Termina la funzione e restituisce `Side.CREDIT` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return Side.CREDIT

    # Converte il saldo interno, calcolato come Dare meno Avere, nel saldo espresso sul lato normale del conto. Moltiplica il saldo con segno per il segno del lato normale: ad esempio un saldo interno negativo su un conto ricavo diventa un saldo Avere positivo nel report.
    def natural_balance(self, signed_balance: int) -> int:
        """Converte il saldo interno, calcolato come Dare meno Avere, nel saldo espresso sul lato normale del conto. Moltiplica il saldo con segno per il segno del lato normale: ad esempio un saldo interno negativo su un conto ricavo diventa un saldo Avere positivo nel report."""
        # Termina la funzione e restituisce `signed_balance * self.normal_side.sign` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return signed_balance * self.normal_side.sign


# Entità immutabile che descrive un conto del piano contabile. Conserva ID, codice univoco, nome, categoria e stato attivo; il costruttore controlla formato e coerenza dei campi.
@dataclass(frozen=True)
class Account:
    """Entità immutabile che descrive un conto del piano contabile. Conserva ID, codice univoco, nome, categoria e stato attivo; il costruttore controlla formato e coerenza dei campi."""
    # Dichiara `id` con il tipo annotato; rappresenta identificativo univoco dell’entità. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    id: str
    # Dichiara `code` con il tipo annotato; rappresenta codice contabile univoco del conto. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    code: str
    # Dichiara `name` con il tipo annotato; rappresenta nome leggibile del conto. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    name: str
    # Dichiara `type` con il tipo annotato; rappresenta categoria del conto, che determina il lato normale del saldo. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    type: AccountType
    # Dichiara `active` con il tipo indicato e, se presente, gli assegna il valore `True`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
    active: bool = True

    # Valida un Account subito dopo la costruzione: controlla che ID e codice siano stringhe valide, verifica il formato e la lunghezza del codice, elimina gli spazi superflui dal nome e controlla che il nome abbia lunghezza ammessa. object.__setattr__ aggiorna il nome normalizzato nonostante frozen=True. Infine verifica che type sia un AccountType. In caso di errore solleva ValidationError.
    def __post_init__(self) -> None:
        """Valida un Account subito dopo la costruzione: controlla che ID e codice siano stringhe valide, verifica il formato e la lunghezza del codice, elimina gli spazi superflui dal nome e controlla che il nome abbia lunghezza ammessa. object.__setattr__ aggiorna il nome normalizzato nonostante frozen=True. Infine verifica che type sia un AccountType. In caso di errore solleva ValidationError."""
        # Controlla se l’identificativo del conto non è una stringa non vuota. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
        if not isinstance(self.id, str) or not self.id:
            # Interrompe il flusso sollevando `ValidationError('account id must be a non-empty string')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("account id must be a non-empty string")
        # Valuta tutte le condizioni collegate in `not isinstance(self.code, str) or ACCOUNT_CODE_RE.fullmatch(self.code) is None` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
        if not isinstance(self.code, str) or ACCOUNT_CODE_RE.fullmatch(self.code) is None:
            # Interrompe il flusso sollevando `ValidationError('account code must match [A-Z0-9][A-Z0-9._-]{0,19} (uppercase letters, digits, . ...`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(
                # Testo letterale `account code must match [A-Z0-9][A-Z0-9._-]{0,19} (uppercase letters, digits, . _ -)` usato come valore di questo parametro o elemento.
                "account code must match [A-Z0-9][A-Z0-9._-]{0,19} (uppercase letters, digits, . _ -)"
            )
        # Salva il risultato in `name`: contiene il nome ripulito dagli spazi ai bordi, oppure stringa vuota se il valore originale non è testuale. L’espressione valutata è `self.name.strip() if isinstance(self.name, str) else ''`.
        name = self.name.strip() if isinstance(self.name, str) else ""
        # Valuta tutte le condizioni collegate in `not name or len(name) > MAX_NAME_LENGTH` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
        if not name or len(name) > MAX_NAME_LENGTH:
            # Interrompe il flusso sollevando `ValidationError(f'account name must have 1-{MAX_NAME_LENGTH} characters')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(f"account name must have 1-{MAX_NAME_LENGTH} characters")
        # Chiama `object.__setattr__` passando `self, 'name', name`: assegna un attributo anche se la dataclass è dichiarata immutabile. Qui viene usato esclusivamente durante la costruzione dell’oggetto per memorizzare un valore già normalizzato.
        object.__setattr__(self, "name", name)
        # Valuta la condizione `not isinstance(self.type, AccountType)`: il blocco indentato viene eseguito soltanto quando il risultato è True.
        if not isinstance(self.type, AccountType):
            # Interrompe il flusso sollevando `ValidationError('invalid account type')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("invalid account type")

    # Stabilisce il lato sul quale il tipo di conto aumenta normalmente. Attività e costi crescono in Dare; passività, patrimonio netto e ricavi crescono in Avere. Il risultato viene usato per mostrare i saldi in modo naturale nei report.
    @property
    def normal_side(self) -> Side:
        """Stabilisce il lato sul quale il tipo di conto aumenta normalmente. Attività e costi crescono in Dare; passività, patrimonio netto e ricavi crescono in Avere. Il risultato viene usato per mostrare i saldi in modo naturale nei report."""
        # Termina la funzione e restituisce `self.type.normal_side` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self.type.normal_side

    # Restituisce una nuova istanza del conto con active=False usando dataclasses.replace. L’oggetto originale non viene modificato: questo è coerente con l’immutabilità delle entità del dominio.
    def deactivated(self) -> Account:
        """Restituisce una nuova istanza del conto con active=False usando dataclasses.replace. L’oggetto originale non viene modificato: questo è coerente con l’immutabilità delle entità del dominio."""
        # Termina la funzione e restituisce `replace(self, active=False)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return replace(self, active=False)


# Entità immutabile che rappresenta un singolo movimento su un conto. amount è un intero in centesimi con segno: positivo per Dare, negativo per Avere.
@dataclass(frozen=True)
class Posting:
    """Entità immutabile che rappresenta un singolo movimento su un conto. amount è un intero in centesimi con segno: positivo per Dare, negativo per Avere."""

    # Dichiara `account_id` con il tipo annotato; rappresenta identificativo del conto a cui appartiene il movimento. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    account_id: str
    # Dichiara `amount` con il tipo annotato; rappresenta importo in centesimi, rappresentato come intero. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    amount: int

    # Controlla che il riferimento al conto sia una stringa non vuota e che amount sia un intero vero (rifiuta anche bool, che in Python è una sottoclasse di int). Impedisce importi pari a zero e importi assoluti superiori al massimo definito. Ogni violazione genera ValidationError.
    def __post_init__(self) -> None:
        """Controlla che il riferimento al conto sia una stringa non vuota e che amount sia un intero vero (rifiuta anche bool, che in Python è una sottoclasse di int). Impedisce importi pari a zero e importi assoluti superiori al massimo definito. Ogni violazione genera ValidationError."""
        # Valuta tutte le condizioni collegate in `not isinstance(self.account_id, str) or not self.account_id` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
        if not isinstance(self.account_id, str) or not self.account_id:
            # Interrompe il flusso sollevando `ValidationError('posting account_id must be a non-empty string')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("posting account_id must be a non-empty string")
        # Valuta tutte le condizioni collegate in `isinstance(self.amount, bool) or not isinstance(self.amount, int)` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
        if isinstance(self.amount, bool) or not isinstance(self.amount, int):
            # Interrompe il flusso sollevando `ValidationError('posting amount must be an integer number of minor units')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("posting amount must be an integer number of minor units")
        # Confronta i valori indicati in `self.amount == 0`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if self.amount == 0:
            # Interrompe il flusso sollevando `ValidationError('posting amount must not be zero')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("posting amount must not be zero")
        # Confronta i valori indicati in `abs(self.amount) > MAX_AMOUNT`. Il blocco seguente viene eseguito soltanto se il confronto produce True.
        if abs(self.amount) > MAX_AMOUNT:
            # Interrompe il flusso sollevando `ValidationError('posting amount exceeds the maximum allowed value')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("posting amount exceeds the maximum allowed value")

    # Costruisce un Posting a partire dall’ID del conto, dal lato Dare/Avere e da un importo positivo in centesimi. Rifiuta booleani, valori non interi, zero e numeri negativi. Applica poi Side.sign: Dare resta positivo, Avere diventa negativo, e passa il risultato al costruttore Posting.
    @classmethod
    def from_side(cls, account_id: str, side: Side, amount: int) -> Posting:
        """Costruisce un Posting a partire dall’ID del conto, dal lato Dare/Avere e da un importo positivo in centesimi. Rifiuta booleani, valori non interi, zero e numeri negativi. Applica poi Side.sign: Dare resta positivo, Avere diventa negativo, e passa il risultato al costruttore Posting."""
        # Valuta tutte le condizioni collegate in `isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
        if isinstance(amount, bool) or not isinstance(amount, int) or amount <= 0:
            # Interrompe il flusso sollevando `ValidationError('amount must be strictly positive')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("amount must be strictly positive")
        # Termina la funzione e restituisce `cls(account_id, side.sign * amount)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return cls(account_id, side.sign * amount)

    # Ricava il lato contabile dal segno dell’importo memorizzato. Se amount è positivo restituisce DEBIT, altrimenti CREDIT. Il lato non viene conservato separatamente perché è già codificato nel segno.
    @property
    def side(self) -> Side:
        """Ricava il lato contabile dal segno dell’importo memorizzato. Se amount è positivo restituisce DEBIT, altrimenti CREDIT. Il lato non viene conservato separatamente perché è già codificato nel segno."""
        # Termina la funzione e restituisce `Side.DEBIT if self.amount > 0 else Side.CREDIT` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return Side.DEBIT if self.amount > 0 else Side.CREDIT

    # Crea un nuovo Posting sullo stesso conto con importo opposto. È l’operazione elementare usata dallo storno per compensare il movimento originario senza cambiarlo.
    def negated(self) -> Posting:
        """Crea un nuovo Posting sullo stesso conto con importo opposto. È l’operazione elementare usata dallo storno per compensare il movimento originario senza cambiarlo."""
        # Termina la funzione e restituisce `Posting(self.account_id, -self.amount)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return Posting(self.account_id, -self.amount)


# Entità immutabile che rappresenta una scrittura contabile completa. Contiene data, descrizione e almeno due Posting; il costruttore verifica che la loro somma con segno sia zero. Può inoltre indicare la scrittura originale che sta stornando.
@dataclass(frozen=True)
class Transaction:
    """Entità immutabile che rappresenta una scrittura contabile completa. Contiene data, descrizione e almeno due Posting; il costruttore verifica che la loro somma con segno sia zero. Può inoltre indicare la scrittura originale che sta stornando."""

    # Dichiara `id` con il tipo annotato; rappresenta identificativo univoco dell’entità. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    id: str
    # Dichiara `date` con il tipo annotato; rappresenta data contabile della scrittura o del movimento. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    date: date
    # Dichiara `description` con il tipo annotato; rappresenta descrizione leggibile dell’operazione. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    description: str
    # Dichiara `postings` con il tipo annotato; rappresenta sequenza dei movimenti che compongono la scrittura. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    postings: tuple[Posting, ...]
    # Dichiara `created_at` con il tipo annotato; rappresenta il valore conservato nell’oggetto e utilizzato dai metodi successivi. Il tipo indicato permette a chi legge e agli strumenti di controllo di capire quale dato deve essere fornito; il valore viene passato dal costruttore o dalla funzione chiamante.
    created_at: datetime
    # Dichiara `reverses` con il tipo indicato e, se presente, gli assegna il valore `None`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
    reverses: str | None = None
    # Dichiara `idempotency_key` con il tipo indicato e, se presente, gli assegna il valore `None`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
    idempotency_key: str | None = None

    # Valida la scrittura completa: ID non vuoto, data calendariale e non datetime, descrizione non vuota e entro il limite. Normalizza la descrizione e converte postings in tupla per impedire aggiunte/rimozioni successive. Richiede almeno due movimenti e somma gli importi con segno: la somma deve essere zero. Se una regola fallisce non viene creato l’oggetto e viene sollevata ValidationError.
    def __post_init__(self) -> None:
        """Valida la scrittura completa: ID non vuoto, data calendariale e non datetime, descrizione non vuota e entro il limite. Normalizza la descrizione e converte postings in tupla per impedire aggiunte/rimozioni successive. Richiede almeno due movimenti e somma gli importi con segno: la somma deve essere zero. Se una regola fallisce non viene creato l’oggetto e viene sollevata ValidationError."""
        # Controlla se l’identificativo del conto non è una stringa non vuota. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
        if not isinstance(self.id, str) or not self.id:
            # Interrompe il flusso sollevando `ValidationError('transaction id must be a non-empty string')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("transaction id must be a non-empty string")
        # Valuta tutte le condizioni collegate in `not isinstance(self.date, date) or isinstance(self.date, datetime)` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
        if not isinstance(self.date, date) or isinstance(self.date, datetime):
            # Interrompe il flusso sollevando `ValidationError('transaction date must be a calendar date')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("transaction date must be a calendar date")
        # Valuta l’espressione `self.description.strip() if isinstance(self.description, str) else ''` e assegna il risultato a `description`: rimuove gli spazi e i caratteri di a-capo all’inizio e alla fine del testo.
        description = self.description.strip() if isinstance(self.description, str) else ""
        # Valuta tutte le condizioni collegate in `not description or len(description) > MAX_DESCRIPTION_LENGTH` secondo l’operatore logico AND/OR. Il blocco seguente dipende dal risultato complessivo.
        if not description or len(description) > MAX_DESCRIPTION_LENGTH:
            # Interrompe il flusso sollevando `ValidationError(f'transaction description must have 1-{MAX_DESCRIPTION_LENGTH} characters')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(
                # Testo letterale `transaction description must have 1-` usato come valore di questo parametro o elemento.
                f"transaction description must have 1-{MAX_DESCRIPTION_LENGTH} characters"
            )
        # Chiama `object.__setattr__` passando `self, 'description', description`: assegna un attributo anche se la dataclass è dichiarata immutabile. Qui viene usato esclusivamente durante la costruzione dell’oggetto per memorizzare un valore già normalizzato.
        object.__setattr__(self, "description", description)
        # Salva il risultato in `postings`: conserva tutti i movimenti in una tupla immutabile prima di validare la scrittura. L’espressione valutata è `tuple(self.postings)`.
        postings = tuple(self.postings)
        # Chiama `object.__setattr__` passando `self, 'postings', postings`: assegna un attributo anche se la dataclass è dichiarata immutabile. Qui viene usato esclusivamente durante la costruzione dell’oggetto per memorizzare un valore già normalizzato.
        object.__setattr__(self, "postings", postings)
        # Controlla se la scrittura contiene meno di due movimenti e quindi non può rappresentare una registrazione in partita doppia. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
        if len(postings) < 2:
            # Interrompe il flusso sollevando `ValidationError('a transaction needs at least two postings')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError("a transaction needs at least two postings")
        # Calcola l’importo complessivo atteso: numero di lavoratori × registrazioni per lavoratore × importo di ciascuna registrazione. Espressione: `sum((p.amount for p in postings))`.
        total = sum(p.amount for p in postings)
        # Controlla se la somma dei movimenti con segno non è zero: Dare e Avere non si compensano. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
        if total != 0:
            # Interrompe il flusso sollevando `ValidationError(f'transaction is not balanced: debits - credits = {total}')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
            raise ValidationError(f"transaction is not balanced: debits - credits = {total}")

    # Costruisce una rappresentazione confrontabile del contenuto economico della scrittura per l’idempotenza. Ordina le coppie (conto, importo), così due richieste con gli stessi movimenti in ordine diverso risultano equivalenti. Include data e descrizione, ma non include l’ID generato né l’ora di creazione.
    def fingerprint(self) -> tuple:
        """Costruisce una rappresentazione confrontabile del contenuto economico della scrittura per l’idempotenza. Ordina le coppie (conto, importo), così due richieste con gli stessi movimenti in ordine diverso risultano equivalenti. Include data e descrizione, ma non include l’ID generato né l’ora di creazione."""
        # Valuta l’espressione `tuple(sorted(((p.account_id, p.amount) for p in self.postings)))` e assegna il risultato a `legs`: trasforma la sequenza in una tupla, impedendo aggiunte, rimozioni o sostituzioni degli elementi.
        legs = tuple(sorted((p.account_id, p.amount) for p in self.postings))
        # Termina la funzione e restituisce `(self.date, self.description, legs)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return (self.date, self.description, legs)

    # Restituisce una nuova tupla con un Posting per ogni movimento originale, ma con il segno invertito. La somma complessiva dello storno annulla quella della scrittura originaria; nessun oggetto originale viene modificato.
    def reversed_postings(self) -> tuple[Posting, ...]:
        """Restituisce una nuova tupla con un Posting per ogni movimento originale, ma con il segno invertito. La somma complessiva dello storno annulla quella della scrittura originaria; nessun oggetto originale viene modificato."""
        # Termina la funzione e restituisce `tuple((p.negated() for p in self.postings))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return tuple(p.negated() for p in self.postings)
