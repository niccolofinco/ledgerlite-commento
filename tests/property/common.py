"""Modulo di property-based testing. Hypothesis genera molti input e combinazioni; i test controllano proprietà generali del dominio invece di una sola serie fissa di esempi."""

# Importa `annotations` dal modulo `__future__`: posticipa la valutazione delle annotazioni di tipo, evitando dipendenze di importazione premature.
from __future__ import annotations

# Importa `date, timedelta` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date, timedelta

# Importa `settings` dal modulo `hypothesis`: fornisce strategie e decoratori per generare automaticamente casi di test.
from hypothesis import settings
# Importa `strategies` dal modulo `hypothesis`: fornisce strategie e decoratori per generare automaticamente casi di test.
from hypothesis import strategies as st
# Importa `Account, Side` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import Account, Side
# Importa `InMemoryRepository` dal modulo `ledgerlite.repositories`: rende disponibili `InMemoryRepository` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.repositories import InMemoryRepository
# Importa `LedgerService, PostingInput` dal modulo `ledgerlite.services`: rende disponibile la logica applicativa che coordina dominio e persistenza.
from ledgerlite.services import LedgerService, PostingInput

# Importa `make_service, seed_chart` dal modulo `tests.helpers`: rende disponibili `make_service, seed_chart` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.helpers import make_service, seed_chart

# Valuta l’espressione `settings(max_examples=100, deadline=None)` e assegna il risultato a `PROPERTY_SETTINGS`: valuta l’espressione `settings(max_examples=100, deadline=None)` e ne memorizza il risultato in `PROPERTY_SETTINGS` per il controllo o l’operazione successiva.
PROPERTY_SETTINGS = settings(max_examples=100, deadline=None)

# Valuta l’espressione `date(2026, 1, 1)` e assegna il risultato a `BASE_DAY`: valuta l’espressione `date(2026, 1, 1)` e ne memorizza il risultato in `BASE_DAY` per il controllo o l’operazione successiva.
BASE_DAY = date(2026, 1, 1)  # Ogni data generata è BASE_DAY più un numero di giorni tra 0 e 200, quindi non supera la data di riferimento dei test.
# Valuta l’espressione `200` e assegna il risultato a `MAX_DAY_OFFSET`: usa il numero costante 200 come valore iniziale o limite del calcolo.
MAX_DAY_OFFSET = 200
# Valuta l’espressione `6` e assegna il risultato a `ACCOUNT_COUNT`: usa il numero costante 6 come valore iniziale o limite del calcolo.
ACCOUNT_COUNT = 6  # Numero di conti presenti nel piano dei conti condiviso dai test.
# Valuta l’espressione `100000` e assegna il risultato a `MAX_LEG_AMOUNT`: usa il numero costante 100000 come valore iniziale o limite del calcolo.
MAX_LEG_AMOUNT = 100_000

# Valuta l’espressione `list[tuple[int, int]]` e assegna il risultato a `Legs`: valuta l’espressione `list[tuple[int, int]]` e ne memorizza il risultato in `Legs` per il controllo o l’operazione successiva.
Legs = list[tuple[int, int]]  # (indice del conto, importo con segno): Dare è positivo e Avere è negativo.
# Valuta l’espressione `tuple[int, Legs]` e assegna il risultato a `Operation`: valuta l’espressione `tuple[int, Legs]` e ne memorizza il risultato in `Operation` per il controllo o l’operazione successiva.
Operation = tuple[int, Legs]  # (numero di giorni dalla data base, elenco dei movimenti)


# ---- strategie per generare dati di prova -------------------------------
# Definisce una strategia Hypothesis che genera movimenti già bilanciati. Genera uno o più importi Dare, ne calcola il totale e lo ripartisce tra uno o più movimenti Avere; assegna poi i movimenti ai conti. Così ogni esempio prodotto rispetta la quadratura per costruzione.
@st.composite
def balanced_legs(draw) -> Legs:
    """Definisce una strategia Hypothesis che genera movimenti già bilanciati. Genera uno o più importi Dare, ne calcola il totale e lo ripartisce tra uno o più movimenti Avere; assegna poi i movimenti ai conti. Così ogni esempio prodotto rispetta la quadratura per costruzione."""
    # Valuta l’espressione `draw(st.lists(st.integers(1, MAX_LEG_AMOUNT), min_size=1, max_size=3))` e assegna il risultato a `debits`: valuta l’espressione `draw(st.lists(st.integers(1, MAX_LEG_AMOUNT), min_size=1, max_size=3))` e ne memorizza il risultato in `debits` per il controllo o l’operazione successiva.
    debits = draw(st.lists(st.integers(1, MAX_LEG_AMOUNT), min_size=1, max_size=3))
    # Calcola l’importo complessivo atteso: numero di lavoratori × registrazioni per lavoratore × importo di ciascuna registrazione. Espressione: `sum(debits)`.
    total = sum(debits)
    # Valuta l’espressione `draw(st.integers(1, min(3, total)))` e assegna il risultato a `credit_count`: valuta l’espressione `draw(st.integers(1, min(3, total)))` e ne memorizza il risultato in `credit_count` per il controllo o l’operazione successiva.
    credit_count = draw(st.integers(1, min(3, total)))
    # Dichiara `cuts` con il tipo indicato e, se presente, gli assegna il valore `[]`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
    cuts: list[int] = []
    # Controlla se la strategia ha deciso di generare più di un movimento Avere per ripartire il totale Dare. Il blocco indentato viene eseguito solo se questa condizione è vera.
    if credit_count > 1:
        # Valuta l’espressione `draw(st.lists(st.integers(1, total - 1), min_size=credit_count - 1, max_size=credit_count - 1, unique=True))` e assegna il risultato a `cuts`: valuta l’espressione `draw(st.lists(st.integers(1, total - 1), min_size=credit_count - 1, max_size=credit_count - 1, unique=True))` e ne memorizza il risultato in `cuts` per il controllo o l’operazione successiva.
        cuts = draw(
            # Argomento calcolato tramite `st.lists`: il risultato viene passato alla chiamata esterna.
            st.lists(
                # Argomento calcolato tramite `st.integers`: il risultato viene passato alla chiamata esterna.
                st.integers(1, total - 1),
                # Parametro `min_size`: Valore assegnato al parametro `min_size` della chiamata.
                min_size=credit_count - 1,
                # Parametro `max_size`: Valore assegnato al parametro `max_size` della chiamata.
                max_size=credit_count - 1,
                # Parametro `unique`: Valore assegnato al parametro `unique` della chiamata.
                unique=True,
            )
        )
    # Valuta l’espressione `[0, *sorted(cuts), total]` e assegna il risultato a `points`: crea una nuova lista ordinata senza modificare la raccolta di partenza.
    points = [0, *sorted(cuts), total]
    # Crea `credits` raccogliendo un risultato per ogni elemento ammesso. La comprensione scorre `zip(points, points[1:])` e applica i filtri indicati.
    credits = [end - start for start, end in zip(points, points[1:])]
    # Dichiara `legs` con il tipo indicato e, se presente, gli assegna il valore `[]`. L’annotazione documenta il tipo atteso ma non converte da sola il valore.
    legs: Legs = []
    # Esamina uno alla volta gli elementi di `debits`. A ogni iterazione `amount` rappresenta un importo generato per il caso di test; il blocco interno viene quindi eseguito separatamente per ogni elemento.
    for amount in debits:
        # Aggiunge `(draw(st.integers(0, ACCOUNT_COU...` alla lista indicata da `legs`; la lista viene estesa di un elemento.
        legs.append((draw(st.integers(0, ACCOUNT_COUNT - 1)), amount))
    # Esamina uno alla volta gli elementi di `credits`. A ogni iterazione `amount` rappresenta un importo generato per il caso di test; il blocco interno viene quindi eseguito separatamente per ogni elemento.
    for amount in credits:
        # Aggiunge `(draw(st.integers(0, ACCOUNT_COU...` alla lista indicata da `legs`; la lista viene estesa di un elemento.
        legs.append((draw(st.integers(0, ACCOUNT_COUNT - 1)), -amount))
    # Termina la funzione e restituisce `legs` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return legs


# Definisce la strategia che genera una storia di operazioni contabili. Ogni elemento contiene uno scostamento di giorni dalla data base e una lista di movimenti bilanciati; la lista complessiva ha lunghezza limitata per mantenere i casi di test gestibili.
def operations(max_size: int = 12):
    """Definisce la strategia che genera una storia di operazioni contabili. Ogni elemento contiene uno scostamento di giorni dalla data base e una lista di movimenti bilanciati; la lista complessiva ha lunghezza limitata per mantenere i casi di test gestibili."""
    # Termina la funzione e restituisce `st.lists(st.tuples(st.integers(0, MAX_DAY_OFFSET), balanced_legs()), max_size=max_size)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return st.lists(st.tuples(st.integers(0, MAX_DAY_OFFSET), balanced_legs()), max_size=max_size)


# ---- metodi di supporto interni ----------------------------------------------
# Crea l’ambiente usato dai test generativi: seleziona il repository richiesto (o quello in memoria), costruisce LedgerService deterministico, inserisce il piano dei conti e restituisce servizio, elenco dei conti e repository.
def build(repository=None) -> tuple[LedgerService, list[Account], object]:
    """Crea l’ambiente usato dai test generativi: seleziona il repository richiesto (o quello in memoria), costruisce LedgerService deterministico, inserisce il piano dei conti e restituisce servizio, elenco dei conti e repository."""
    # Valuta l’espressione `repository if repository is not None else InMemoryRepository()` e assegna il risultato a `repository`: sceglie il valore a sinistra di `else` quando la condizione è vera, altrimenti usa il valore a destra.
    repository = repository if repository is not None else InMemoryRepository()
    # Crea il servizio applicativo che coordina le richieste del test e il repository configurato. Espressione: `make_service(repository)`.
    service = make_service(repository)
    # Contiene i conti di prova indicizzati per codice, in modo che lo scenario possa costruire movimenti senza cercare gli ID manualmente. Espressione: `list(seed_chart(service).values())`.
    accounts = list(seed_chart(service).values())
    # Termina la funzione e restituisce `(service, accounts, repository)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return service, accounts, repository


# Converte la forma compatta generata da Hypothesis in PostingInput. L’indice seleziona il conto nell’elenco; il segno dell’importo decide Dare o Avere; abs trasforma il valore in importo positivo richiesto dal PostingInput.
def to_postings(accounts: list[Account], legs: Legs) -> list[PostingInput]:
    """Converte la forma compatta generata da Hypothesis in PostingInput. L’indice seleziona il conto nell’elenco; il segno dell’importo decide Dare o Avere; abs trasforma il valore in importo positivo richiesto dal PostingInput."""
    # Termina la funzione e restituisce `[PostingInput(accounts[index].id, Side.DEBIT if amount > 0 else Side.CREDIT, abs(amount)) for index, amount in legs]` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return [
        # Prepara i dati di un movimento da passare al servizio; non salva ancora la scrittura.
        PostingInput(accounts[index].id, Side.DEBIT if amount > 0 else Side.CREDIT, abs(amount))
        # Aggiunge alla raccolta il valore `for index, amount in legs`: valuta l’espressione `for index, amount in legs` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
        for index, amount in legs
    ]


# Converte un numero di giorni di scostamento in una data di calendario sommando lo scostamento a BASE_DAY. Tutte le operazioni generate usano quindi date ripetibili.
def day(offset: int) -> date:
    """Converte un numero di giorni di scostamento in una data di calendario sommando lo scostamento a BASE_DAY. Tutte le operazioni generate usano quindi date ripetibili."""
    # Termina la funzione e restituisce `BASE_DAY + timedelta(days=offset)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return BASE_DAY + timedelta(days=offset)


# Applica al servizio una storia generata: per ogni operazione calcola la data, converte la lista dei movimenti e registra una Transaction con descrizione generated. Il ciclo riproduce una sequenza di registrazioni sul libro mastro.
def apply(service: LedgerService, accounts: list[Account], ops: list[Operation]) -> None:
    """Applica al servizio una storia generata: per ogni operazione calcola la data, converte la lista dei movimenti e registra una Transaction con descrizione generated. Il ciclo riproduce una sequenza di registrazioni sul libro mastro."""
    # Esamina uno alla volta gli elementi di `ops`. A ogni iterazione `(offset, legs)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
    for offset, legs in ops:
        # Chiede al servizio di registrare una nuova scrittura usando i dati `day(offset), 'generated', to_postings(accounts, legs)`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
        service.record_transaction(day(offset), "generated", to_postings(accounts, legs))


# Calcola un saldo di riferimento senza usare LedgerService o il repository: scorre gli offset e i movimenti generati, seleziona il conto richiesto e somma gli importi con segno, escludendo le date oltre l’eventuale limite. Il risultato serve come termine indipendente di confronto.
def model_signed_balance(ops: list[Operation], account_index: int, up_to: int | None = None) -> int:
    """Calcola un saldo di riferimento senza usare LedgerService o il repository: scorre gli offset e i movimenti generati, seleziona il conto richiesto e somma gli importi con segno, escludendo le date oltre l’eventuale limite. Il risultato serve come termine indipendente di confronto."""
    # Termina la funzione e restituisce `sum((amount for offset, legs in ops if up_to is None or offset <= up_to for index, amount in legs if index == account_index))` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return sum(
        # Usa l’importo espresso in centesimi come valore di questo argomento o elemento.
        amount
        # Aggiunge alla raccolta il valore `for offset, legs in ops`: valuta l’espressione `for offset, legs in ops` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
        for offset, legs in ops
        # Usa la data massima inclusa nel calcolo del saldo come valore di questo argomento o elemento.
        if up_to is None or offset <= up_to
        # Aggiunge alla raccolta il valore `for index, amount in legs`: valuta l’espressione `for index, amount in legs` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
        for index, amount in legs
        # Usa la posizione numerica dell’elemento nella sequenza come valore di questo argomento o elemento.
        if index == account_index
    )
