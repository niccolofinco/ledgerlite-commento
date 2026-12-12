"""Modulo di test di integrazione. Attraversa più componenti (API, servizio, repository e database) e controlla che collaborino correttamente. Le spiegazioni dei test descrivono richieste, dati e risultati attesi."""

# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest
# Importa `date` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date

# Importa `ConflictError, NotFoundError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import ConflictError, NotFoundError
# Importa `Account, AccountType, Posting, Transaction` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import Account, AccountType, Posting, Transaction
# Importa `InMemoryRepository, SqliteRepository, StatementEntry` dal modulo `ledgerlite.repositories`: rende disponibili `InMemoryRepository, SqliteRepository, StatementEntry` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.repositories import InMemoryRepository, SqliteRepository, StatementEntry

# Importa `NOW` dal modulo `tests.helpers`: rende disponibili `NOW` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.helpers import NOW


# Crea un Account di prova con ID, codice e categoria ricevuti; il nome viene derivato dal codice. I test usano questa funzione per preparare gli stessi dati per entrambi i repository.
def account(code, kind=AccountType.ASSET, active=True):
    """Crea un Account di prova con ID, codice e categoria ricevuti; il nome viene derivato dal codice. I test usano questa funzione per preparare gli stessi dati per entrambi i repository."""
    # Termina la funzione e restituisce `Account(f'id-{code}', code, code.title(), kind, active)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return Account(f"id-{code}", code, code.title(), kind, active)


# Costruisce una Transaction valida con due Posting opposti che puntano ai conti ricevuti. Data e timestamp sono fissi, così il confronto tra InMemory e SQLite riguarda soltanto il comportamento del repository.
def transaction(tx_id, day, postings, **kwargs):
    """Costruisce una Transaction valida con due Posting opposti che puntano ai conti ricevuti. Data e timestamp sono fissi, così il confronto tra InMemory e SQLite riguarda soltanto il comportamento del repository."""
    # Termina la funzione e restituisce `Transaction(id=tx_id, date=day, description=kwargs.pop('description', f'tx {tx_id}'), postings=tuple((Posting(a, n) for a, n in postings)), created_at=NOW, **kwargs)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return Transaction(
        # Parametro `id`: Identificativo univoco da assegnare all’oggetto.
        id=tx_id,
        # Parametro `date`: Data contabile dell’operazione.
        date=day,
        # Parametro `description`: Descrizione testuale che permette di riconoscere l’operazione.
        description=kwargs.pop("description", f"tx {tx_id}"),
        # Parametro `postings`: Elenco dei movimenti che compongono la scrittura; la somma con segno deve essere zero.
        postings=tuple(Posting(a, n) for a, n in postings),
        # Parametro `created_at`: Istante di creazione usato per registrare quando la scrittura è stata inserita.
        created_at=NOW,
        # Parametro `None`: Valore assegnato al parametro `None` della chiamata.
        **kwargs,
    )


# Definisce gli stessi scenari per ogni backend di persistenza. Le sottoclassi forniscono il repository concreto; se InMemory e SQLite superano tutti i casi, il servizio può usarli in modo intercambiabile.
class RepositoryContract:
    """Definisce gli stessi scenari per ogni backend di persistenza. Le sottoclassi forniscono il repository concreto; se InMemory e SQLite superano tutti i casi, il servizio può usarli in modo intercambiabile."""

    # Metodo-fabbrica astratto della suite di contratto. La classe base non sceglie un database: richiede alle sottoclassi di restituire un repository concreto, così lo stesso insieme di test può essere riutilizzato senza duplicare gli scenari.
    def make_repository(self):
        """Metodo-fabbrica astratto della suite di contratto. La classe base non sceglie un database: richiede alle sottoclassi di restituire un repository concreto, così lo stesso insieme di test può essere riutilizzato senza duplicare gli scenari."""
        # Interrompe il flusso sollevando `NotImplementedError`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise NotImplementedError

    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Valuta l’espressione `self.make_repository()` e assegna il risultato a `self.repo`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        self.repo = self.make_repository()
        # Chiama `self.addCleanup` passando `self.repo.close`: registra la chiusura o rimozione della risorsa per la fine del test.
        self.addCleanup(self.repo.close)
        # Scorre i conti contenuti in `(account('CASH'), account('SALES', AccountType.INCOME), account('RENT', AccountType.EXPENSE))`; a ogni passaggio `acc` rappresenta un Account diverso del piano dei conti.
        for acc in (account("CASH"), account("SALES", AccountType.INCOME), account("RENT", AccountType.EXPENSE)):
            # Salva il conto `acc` nel repository. Il backend controlla ID/codice univoci e segnala un conflitto se trova un duplicato.
            self.repo.add_account(acc)

    # ---- operazioni sui conti
    # Inserisce un conto e lo legge di nuovo sia per ID sia per codice. Confronta i campi per dimostrare che l’adattatore conserva i dati come richiesto dal contratto.
    def test_account_roundtrip(self):
        """Inserisce un conto e lo legge di nuovo sia per ID sia per codice. Confronta i campi per dimostrare che l’adattatore conserva i dati come richiesto dal contratto."""
        # Recupera un conto e permette al servizio di verificare che esista. Il risultato viene assegnato a `stored` per essere usato nei passaggi successivi.
        stored = self.repo.get_account("id-CASH")
        # Confronta il risultato effettivo con quello atteso: `stored, account('CASH')`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(stored, account("CASH"))
        # Confronta il risultato effettivo con quello atteso: `self.repo.get_account_by_code('CASH'), stored`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.get_account_by_code("CASH"), stored)

    # Cerca un conto che non è mai stato inserito e verifica che il repository restituisca None, senza trasformare una semplice assenza in un’eccezione.
    def test_missing_account_returns_none(self):
        """Cerca un conto che non è mai stato inserito e verifica che il repository restituisca None, senza trasformare una semplice assenza in un’eccezione."""
        # Controlla che la ricerca non abbia trovato un oggetto e abbia restituito None: `self.repo.get_account('nope')`.
        self.assertIsNone(self.repo.get_account("nope"))
        # Controlla che la ricerca non abbia trovato un oggetto e abbia restituito None: `self.repo.get_account_by_code('NOPE')`.
        self.assertIsNone(self.repo.get_account_by_code("NOPE"))

    # Tenta di inserire un conto con ID già presente e un altro con codice già utilizzato. Entrambe le situazioni devono generare ConflictError.
    def test_duplicate_account_code_or_id_conflicts(self):
        """Tenta di inserire un conto con ID già presente e un altro con codice già utilizzato. Entrambe le situazioni devono generare ConflictError."""
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Salva il conto `Account('other-id', 'CASH', 'Dup', AccountType.ASSET)` nel repository. Il backend controlla ID/codice univoci e segnala un conflitto se trova un duplicato.
            self.repo.add_account(Account("other-id", "CASH", "Dup", AccountType.ASSET))
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Salva il conto `Account('id-CASH', 'OTHER', 'Dup', AccountType.ASSET)` nel repository. Il backend controlla ID/codice univoci e segnala un conflitto se trova un duplicato.
            self.repo.add_account(Account("id-CASH", "OTHER", "Dup", AccountType.ASSET))

    # Inserisce conti in ordine volutamente non alfabetico e verifica che list_accounts li restituisca ordinati per codice.
    def test_accounts_are_listed_by_code(self):
        """Inserisce conti in ordine volutamente non alfabetico e verifica che list_accounts li restituisca ordinati per codice."""
        # Confronta il risultato effettivo con quello atteso: `[a.code for a in self.repo.list_accounts()], ['CASH', 'RENT', 'SALES']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([a.code for a in self.repo.list_accounts()], ["CASH", "RENT", "SALES"])

    # Modifica un conto esistente e lo recupera nuovamente. Verifica che i nuovi campi siano quelli memorizzati dal repository.
    def test_update_account(self):
        """Modifica un conto esistente e lo recupera nuovamente. Verifica che i nuovi campi siano quelli memorizzati dal repository."""
        # Chiama `self.repo.update_account` passando `account('CASH', active=False)`: salva nel repository i nuovi valori del conto, mantenendo lo stesso identificativo.
        self.repo.update_account(account("CASH", active=False))
        # Verifica che il risultato sia False: `self.repo.get_account('id-CASH').active`. Il test fallisce se l’espressione è vera.
        self.assertFalse(self.repo.get_account("id-CASH").active)

    # Tenta di aggiornare un Account usando un ID mai inserito. Il repository deve sollevare NotFoundError perché l’aggiornamento non può creare implicitamente un nuovo conto.
    def test_update_missing_account(self):
        """Tenta di aggiornare un Account usando un ID mai inserito. Il repository deve sollevare NotFoundError perché l’aggiornamento non può creare implicitamente un nuovo conto."""
        # Il test apre un contesto che si aspetta l’eccezione `NotFoundError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(NotFoundError):
            # Chiama `self.repo.update_account` passando `account('GHOST')`: salva nel repository i nuovi valori del conto, mantenendo lo stesso identificativo.
            self.repo.update_account(account("GHOST"))

    # ---- operazioni sulle scritture
    # Salva una Transaction con più movimenti, la rilegge e confronta i campi e l’ordine originario dei Posting. Il repository non deve riordinare i movimenti all’interno della scrittura.
    def test_transaction_roundtrip_preserves_posting_order(self):
        """Salva una Transaction con più movimenti, la rilegge e confronta i campi e l’ordine originario dei Posting. Il repository non deve riordinare i movimenti all’interno della scrittura."""
        # Valuta l’espressione `transaction('t1', date(2026, 9, 1), [('id-CASH', 300), ('id-RENT', 200), ('id-SALES', -500)], idempotency_key='key-1')` e assegna il risultato a `tx`: valuta l’espressione `transaction('t1', date(2026, 9, 1), [('id-CASH', 300), ('id-RENT', 200), ('id-SALES', -500)], idempotency_key='key-1')` e ne memorizza il risultato in `tx` per il controllo o l’operazione successiva.
        tx = transaction("t1", date(2026, 9, 1), [("id-CASH", 300), ("id-RENT", 200), ("id-SALES", -500)],
                         # Parametro `idempotency_key`: Chiave che permette di riconoscere un nuovo invio della stessa richiesta.
                         idempotency_key="key-1")
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(tx)
        # Confronta il risultato effettivo con quello atteso: `self.repo.get_transaction('t1'), tx`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.get_transaction("t1"), tx)
        # Confronta il risultato effettivo con quello atteso: `self.repo.get_transaction_by_idempotency_key('key-1'), tx`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.get_transaction_by_idempotency_key("key-1"), tx)

    # Richiede al repository una Transaction con ID inesistente e verifica che il risultato sia None, come previsto dal contratto per una ricerca senza corrispondenza.
    def test_missing_transaction_returns_none(self):
        """Richiede al repository una Transaction con ID inesistente e verifica che il risultato sia None, come previsto dal contratto per una ricerca senza corrispondenza."""
        # Controlla che la ricerca non abbia trovato un oggetto e abbia restituito None: `self.repo.get_transaction('nope')`.
        self.assertIsNone(self.repo.get_transaction("nope"))
        # Controlla che la ricerca non abbia trovato un oggetto e abbia restituito None: `self.repo.get_transaction_by_idempotency_key('nope')`.
        self.assertIsNone(self.repo.get_transaction_by_idempotency_key("nope"))
        # Controlla che la ricerca non abbia trovato un oggetto e abbia restituito None: `self.repo.get_reversal_of('nope')`.
        self.assertIsNone(self.repo.get_reversal_of("nope"))

    # Prova a registrare due scritture con lo stesso identificativo e poi due con la stessa chiave idempotente. Il contratto richiede ConflictError in entrambi i casi.
    def test_duplicate_id_and_idempotency_key_conflict(self):
        """Prova a registrare due scritture con lo stesso identificativo e poi due con la stessa chiave idempotente. Il contratto richiede ConflictError in entrambi i casi."""
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(
            # Argomento calcolato tramite `transaction`: il risultato viene passato alla chiamata esterna.
            transaction("t1", date(2026, 9, 1), [("id-CASH", 5), ("id-SALES", -5)], idempotency_key="k")
        )
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
            self.repo.add_transaction(transaction("t1", date(2026, 9, 2), [("id-CASH", 5), ("id-SALES", -5)]))
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
            self.repo.add_transaction(
                # Argomento calcolato tramite `transaction`: il risultato viene passato alla chiamata esterna.
                transaction("t2", date(2026, 9, 2), [("id-CASH", 5), ("id-SALES", -5)], idempotency_key="k")
            )
        # Confronta il risultato effettivo con quello atteso: `len(self.repo.list_transactions()), 1`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.repo.list_transactions()), 1)

    # Tenta di salvare una scrittura che cita un conto non esistente. Verifica il conflitto e controlla che non restino né la testata né movimenti parziali.
    def test_unknown_account_conflicts_and_leaves_no_trace(self):
        """Tenta di salvare una scrittura che cita un conto non esistente. Verifica il conflitto e controlla che non restino né la testata né movimenti parziali."""
        # Valuta l’espressione `transaction('t1', date(2026, 9, 1), [('id-CASH', 5), ('ghost', -5)])` e assegna il risultato a `bad`: valuta l’espressione `transaction('t1', date(2026, 9, 1), [('id-CASH', 5), ('ghost', -5)])` e ne memorizza il risultato in `bad` per il controllo o l’operazione successiva.
        bad = transaction("t1", date(2026, 9, 1), [("id-CASH", 5), ("ghost", -5)])
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
            self.repo.add_transaction(bad)
        # Controlla che la ricerca non abbia trovato un oggetto e abbia restituito None: `self.repo.get_transaction('t1')`.
        self.assertIsNone(self.repo.get_transaction("t1"))
        # Confronta il risultato effettivo con quello atteso: `self.repo.balance_of('id-CASH'), 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balance_of("id-CASH"), 0)

    # Salva una scrittura originaria e un’altra con reverses impostato sul suo ID. Verifica che get_reversal_of ritrovi la scrittura compensativa.
    def test_reversal_links(self):
        """Salva una scrittura originaria e un’altra con reverses impostato sul suo ID. Verifica che get_reversal_of ritrovi la scrittura compensativa."""
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(transaction("t1", date(2026, 9, 1), [("id-CASH", 5), ("id-SALES", -5)]))
        # Contiene la nuova scrittura di storno restituita dal servizio; l’oggetto originale rimane separato e invariato. Espressione: `transaction('t2', date(2026, 9, 2), [('id-CASH', -5), ('id-SALES', 5)], reverses='t1')`.
        reversal = transaction("t2", date(2026, 9, 2), [("id-CASH", -5), ("id-SALES", 5)], reverses="t1")
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(reversal)
        # Confronta il risultato effettivo con quello atteso: `self.repo.get_reversal_of('t1'), reversal`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.get_reversal_of("t1"), reversal)

    # Registra due storni collegati allo stesso originale. Il repository deve accettarne uno solo e rifiutare il secondo per il vincolo di unicità.
    def test_a_transaction_can_be_reversed_only_once(self):
        """Registra due storni collegati allo stesso originale. Il repository deve accettarne uno solo e rifiutare il secondo per il vincolo di unicità."""
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(transaction("t1", date(2026, 9, 1), [("id-CASH", 5), ("id-SALES", -5)]))
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(
            # Argomento calcolato tramite `transaction`: il risultato viene passato alla chiamata esterna.
            transaction("t2", date(2026, 9, 2), [("id-CASH", -5), ("id-SALES", 5)], reverses="t1")
        )
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
            self.repo.add_transaction(
                # Argomento calcolato tramite `transaction`: il risultato viene passato alla chiamata esterna.
                transaction("t3", date(2026, 9, 3), [("id-CASH", -5), ("id-SALES", 5)], reverses="t1")
            )

    # Prova a salvare uno storno che punta a una scrittura inesistente. La relazione non valida deve essere respinta dal repository.
    def test_reversing_a_missing_transaction_conflicts(self):
        """Prova a salvare uno storno che punta a una scrittura inesistente. La relazione non valida deve essere respinta dal repository."""
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
            self.repo.add_transaction(
                # Argomento calcolato tramite `transaction`: il risultato viene passato alla chiamata esterna.
                transaction("t2", date(2026, 9, 2), [("id-CASH", -5), ("id-SALES", 5)], reverses="ghost")
            )

    # ---- interrogazioni e filtri
    # Inserisce nel repository una serie di scritture con date e conti diversi. I dati noti permettono agli altri test di verificare ordinamento, filtri, paginazione e calcolo dei saldi.
    def fill(self):
        """Inserisce nel repository una serie di scritture con date e conti diversi. I dati noti permettono agli altri test di verificare ordinamento, filtri, paginazione e calcolo dei saldi."""
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(transaction("t1", date(2026, 9, 3), [("id-CASH", 100), ("id-SALES", -100)]))
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(transaction("t2", date(2026, 9, 1), [("id-CASH", 200), ("id-SALES", -200)]))
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(transaction("t3", date(2026, 9, 3), [("id-RENT", 50), ("id-CASH", -50)]))
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        self.repo.add_transaction(transaction("t4", date(2026, 9, 2), [("id-RENT", 10), ("id-SALES", -10)]))

    # Inserisce scritture fuori ordine cronologico e verifica che siano ordinate per data e, a parità di giorno, per ordine di inserimento.
    def test_list_order_is_date_then_insertion(self):
        """Inserisce scritture fuori ordine cronologico e verifica che siano ordinate per data e, a parità di giorno, per ordine di inserimento."""
        # Inserisce nel repository i record di prova necessari per verificare i filtri e l’ordinamento.
        self.fill()
        # Confronta il risultato effettivo con quello atteso: `[t.id for t in self.repo.list_transactions()], ['t2', 't4', 't1', 't3']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([t.id for t in self.repo.list_transactions()], ["t2", "t4", "t1", "t3"])

    # Richiede elenchi con filtri di conto/date e poi applica limit e offset. Controlla che le date estreme siano incluse e che le pagine restituiscano gli elementi corretti.
    def test_list_filters_and_paging(self):
        """Richiede elenchi con filtri di conto/date e poi applica limit e offset. Controlla che le date estreme siano incluse e che le pagine restituiscano gli elementi corretti."""
        # Inserisce nel repository i record di prova necessari per verificare i filtri e l’ordinamento.
        self.fill()
        # Valuta l’espressione `lambda **kw: [t.id for t in self.repo.list_transactions(**kw)]` e assegna il risultato a `ids`: valuta l’espressione `lambda **kw: [t.id for t in self.repo.list_transactions(**kw)]` e ne memorizza il risultato in `ids` per il controllo o l’operazione successiva.
        ids = lambda **kw: [t.id for t in self.repo.list_transactions(**kw)]  # noqa: E731: Ruff non segnala questa lambda perché nei test è utile una funzione breve e deterministica.
        # Confronta il risultato effettivo con quello atteso: `ids(account_id='id-RENT'), ['t4', 't3']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(ids(account_id="id-RENT"), ["t4", "t3"])
        # Confronta il risultato effettivo con quello atteso: `ids(date_from=date(2026, 9, 2)), ['t4', 't1', 't3']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(ids(date_from=date(2026, 9, 2)), ["t4", "t1", "t3"])
        # Confronta il risultato effettivo con quello atteso: `ids(date_to=date(2026, 9, 2)), ['t2', 't4']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(ids(date_to=date(2026, 9, 2)), ["t2", "t4"])
        # Confronta il risultato effettivo con quello atteso: `ids(date_from=date(2026, 9, 3), date_to=date(2026, 9, 3)), ['t1', 't3']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(ids(date_from=date(2026, 9, 3), date_to=date(2026, 9, 3)), ["t1", "t3"])
        # Confronta il risultato effettivo con quello atteso: `ids(account_id='id-CASH', limit=2), ['t2', 't1']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(ids(account_id="id-CASH", limit=2), ["t2", "t1"])
        # Confronta il risultato effettivo con quello atteso: `ids(limit=2, offset=3), ['t3']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(ids(limit=2, offset=3), ["t3"])
        # Confronta il risultato effettivo con quello atteso: `ids(account_id='id-RENT', date_from=date(2026, 9, 3)), ['t3']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(ids(account_id="id-RENT", date_from=date(2026, 9, 3)), ["t3"])

    # Registra movimenti su diversi conti e confronta i saldi aggregati con il risultato calcolato manualmente, anche a una data limite.
    def test_balances(self):
        """Registra movimenti su diversi conti e confronta i saldi aggregati con il risultato calcolato manualmente, anche a una data limite."""
        # Inserisce nel repository i record di prova necessari per verificare i filtri e l’ordinamento.
        self.fill()
        # Confronta il risultato effettivo con quello atteso: `self.repo.balance_of('id-CASH'), 250`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balance_of("id-CASH"), 250)
        # Confronta il risultato effettivo con quello atteso: `self.repo.balance_of('id-CASH', date(2026, 9, 2)), 200`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balance_of("id-CASH", date(2026, 9, 2)), 200)
        # Confronta il risultato effettivo con quello atteso: `self.repo.balance_of('id-SALES'), -310`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balance_of("id-SALES"), -310)
        # Confronta il risultato effettivo con quello atteso: `self.repo.balances(), {'id-CASH': 250, 'id-SALES': -310, 'id-RENT': 60}`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balances(), {"id-CASH": 250, "id-SALES": -310, "id-RENT": 60})
        # Confronta il risultato effettivo con quello atteso: `self.repo.balances(date(2026, 9, 1)), {'id-CASH': 200, 'id-SALES': -200}`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balances(date(2026, 9, 1)), {"id-CASH": 200, "id-SALES": -200})
        # Il limite superiore è incluso: il 3 settembre 2026 esistono movimenti su Cassa, Vendite e Affitto.
        # Confronta il risultato effettivo con quello atteso: `self.repo.balance_of('id-CASH', date(2026, 9, 3)), 250`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balance_of("id-CASH", date(2026, 9, 3)), 250)
        # Confronta il risultato effettivo con quello atteso: `self.repo.balance_of('id-RENT', date(2026, 9, 2)), 10`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balance_of("id-RENT", date(2026, 9, 2)), 10)
        # Confronta il risultato effettivo con quello atteso: `self.repo.balances(date(2026, 9, 3)), self.repo.balances()`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balances(date(2026, 9, 3)), self.repo.balances())
        # Confronta il risultato effettivo con quello atteso: `self.repo.balances(date(2026, 8, 1)), {}`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balances(date(2026, 8, 1)), {})

    # Richiede il saldo di un conto che esiste ma non ha movimenti. Il valore corretto è zero, non None e non un errore.
    def test_balance_of_account_without_postings_is_zero(self):
        """Richiede il saldo di un conto che esiste ma non ha movimenti. Il valore corretto è zero, non None e non un errore."""
        # Confronta il risultato effettivo con quello atteso: `self.repo.balance_of('id-CASH'), 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.balance_of("id-CASH"), 0)

    # Registra scritture con date e movimenti diversi, poi richiede le righe di estratto per un conto. Verifica dati, intervallo incluso e ordinamento stabile.
    def test_statement_entries(self):
        """Registra scritture con date e movimenti diversi, poi richiede le righe di estratto per un conto. Verifica dati, intervallo incluso e ordinamento stabile."""
        # Inserisce nel repository i record di prova necessari per verificare i filtri e l’ordinamento.
        self.fill()
        # Valuta l’espressione `self.repo.statement_entries('id-CASH')` e assegna il risultato a `entries`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        entries = self.repo.statement_entries("id-CASH")
        # Confronta il risultato effettivo con quello atteso: `entries, [StatementEntry(date(2026, 9, 1), 't2', 'tx t2', 200), StatementEntry(date(2026, 9, 3), 't1', 'tx t1', 100), StatementEntry(date(2026, 9, 3), 't3', 'tx t3', -50)]`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(
            # Usa il valore `entries` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            entries,
            # Aggiunge alla raccolta il valore `[`: valuta l’espressione `[` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
            [
                # Argomento calcolato tramite `StatementEntry`: il risultato viene passato alla chiamata esterna.
                StatementEntry(date(2026, 9, 1), "t2", "tx t2", 200),
                # Argomento calcolato tramite `StatementEntry`: il risultato viene passato alla chiamata esterna.
                StatementEntry(date(2026, 9, 3), "t1", "tx t1", 100),
                # Argomento calcolato tramite `StatementEntry`: il risultato viene passato alla chiamata esterna.
                StatementEntry(date(2026, 9, 3), "t3", "tx t3", -50),
            ],
        )
        # Confronta il risultato effettivo con quello atteso: `[e.transaction_id for e in self.repo.statement_entries('id-CASH', date(2026, 9, 2), date(2026, 9, 3))], ['t1', 't3']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(
            # Usa il valore `e` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            [e.transaction_id for e in self.repo.statement_entries("id-CASH", date(2026, 9, 2), date(2026, 9, 3))],
            # Aggiunge alla raccolta il valore `["t1", "t3"]`: valuta l’espressione `["t1", "t3"]` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
            ["t1", "t3"],
        )
        # Confronta il risultato effettivo con quello atteso: `self.repo.statement_entries('id-CASH', date_to=date(2026, 8, 1)), []`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.repo.statement_entries("id-CASH", date_to=date(2026, 8, 1)), [])


# Esegue la suite di contratto usando il backend in memoria. Dimostra che le sue operazioni su conti, scritture, storni, liste e saldi rispettino le regole comuni.
class InMemoryRepositoryTest(RepositoryContract, unittest.TestCase):
    """Esegue la suite di contratto usando il backend in memoria. Dimostra che le sue operazioni su conti, scritture, storni, liste e saldi rispettino le regole comuni."""
    # Restituisce una nuova istanza di InMemoryRepository. Il metodo consente alla suite ereditata di eseguire i medesimi controlli usando strutture dati in memoria, senza creare un file SQLite.
    def make_repository(self):
        """Restituisce una nuova istanza di InMemoryRepository. Il metodo consente alla suite ereditata di eseguire i medesimi controlli usando strutture dati in memoria, senza creare un file SQLite."""
        # Termina la funzione e restituisce `InMemoryRepository()` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return InMemoryRepository()


# Esegue la stessa suite di contratto usando SQLite. Se supera gli stessi casi del backend in memoria, i due adattatori sono intercambiabili per il servizio.
class SqliteRepositoryTest(RepositoryContract, unittest.TestCase):
    """Esegue la stessa suite di contratto usando SQLite. Se supera gli stessi casi del backend in memoria, i due adattatori sono intercambiabili per il servizio."""
    # Restituisce una nuova istanza di SqliteRepository configurata con il database temporaneo o in memoria previsto dal test. In questo modo la stessa suite di contratto verifica il comportamento dell’adattatore SQL.
    def make_repository(self):
        """Restituisce una nuova istanza di SqliteRepository configurata con il database temporaneo o in memoria previsto dal test. In questo modo la stessa suite di contratto verifica il comportamento dell’adattatore SQL."""
        # Termina la funzione e restituisce `SqliteRepository(':memory:')` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return SqliteRepository(":memory:")
