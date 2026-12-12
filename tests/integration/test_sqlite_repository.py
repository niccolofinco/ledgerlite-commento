"""Modulo di test di integrazione. Attraversa più componenti (API, servizio, repository e database) e controlla che collaborino correttamente. Le spiegazioni dei test descrivono richieste, dati e risultati attesi."""

# Importa le funzioni del sistema operativo usate per generare byte casuali, gestire variabili d’ambiente e costruire percorsi.
import os
# Importa il driver standard che apre connessioni SQLite, esegue query e rende disponibili gli errori generati dai vincoli del database.
import sqlite3
# Importa gli strumenti per creare directory temporanee che contengono file SQLite eliminati alla fine del test.
import tempfile
# Importa Thread e Lock: i thread simulano richieste simultanee e i lock proteggono le strutture condivise.
import threading
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest
# Importa `date` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date

# Importa `ConflictError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import ConflictError
# Importa `AccountType` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import AccountType
# Importa `SqliteRepository` dal modulo `ledgerlite.repositories`: rende disponibili `SqliteRepository` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.repositories import SqliteRepository
# Importa `LedgerService` dal modulo `ledgerlite.services`: rende disponibile la logica applicativa che coordina dominio e persistenza.
from ledgerlite.services import LedgerService

# Importa `NOW, credit, debit, record_simple, seed_chart` dal modulo `tests.helpers`: rende disponibili `NOW, credit, debit, record_simple, seed_chart` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.helpers import NOW, credit, debit, record_simple, seed_chart
# Importa `account, transaction` dal modulo `tests.integration.test_repository_contract`: rende disponibili `account, transaction` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.integration.test_repository_contract import account, transaction


# Classe base per i test SQLite. Crea un file database temporaneo e offre un metodo per aprire nuove connessioni sullo stesso file; il file viene isolato dai dati reali dell’utente.
class TempDatabaseTestCase(unittest.TestCase):
    """Classe base per i test SQLite. Crea un file database temporaneo e offre un metodo per aprire nuove connessioni sullo stesso file; il file viene isolato dai dati reali dell’utente."""
    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Valuta l’espressione `tempfile.TemporaryDirectory()` e assegna il risultato a `directory`: valuta l’espressione `tempfile.TemporaryDirectory()` e ne memorizza il risultato in `directory` per il controllo o l’operazione successiva.
        directory = tempfile.TemporaryDirectory()
        # Chiama `self.addCleanup` passando `directory.cleanup`: registra la chiusura o rimozione della risorsa per la fine del test.
        self.addCleanup(directory.cleanup)
        # Valuta l’espressione `os.path.join(directory.name, 'ledger.db')` e assegna il risultato a `self.path`: valuta l’espressione `os.path.join(directory.name, 'ledger.db')` e ne memorizza il risultato in `self.path` per il controllo o l’operazione successiva.
        self.path = os.path.join(directory.name, "ledger.db")

    # Apre una nuova istanza SqliteRepository usando lo stesso file temporaneo preparato da setUp. Serve a verificare cosa rimane salvato dopo aver chiuso una connessione e averne aperta un’altra.
    def open_repo(self):
        """Apre una nuova istanza SqliteRepository usando lo stesso file temporaneo preparato da setUp. Serve a verificare cosa rimane salvato dopo aver chiuso una connessione e averne aperta un’altra."""
        # Contiene il repository appena aperto; nei test SQLite punta allo stesso file temporaneo usato per controllare persistenza e concorrenza. Espressione: `SqliteRepository(self.path)`.
        repo = SqliteRepository(self.path)
        # Chiama `self.addCleanup` passando `repo.close`: registra la chiusura o rimozione della risorsa per la fine del test.
        self.addCleanup(repo.close)
        # Termina la funzione e restituisce `repo` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return repo


# Verifica che i dati persistano dopo la chiusura e riapertura di SQLite e che lo schema possa essere inizializzato più volte senza errori.
class DurabilityTest(TempDatabaseTestCase):
    """Verifica che i dati persistano dopo la chiusura e riapertura di SQLite e che lo schema possa essere inizializzato più volte senza errori."""
    # Inserisce conti e una scrittura su file, chiude la connessione e ne apre un’altra sullo stesso percorso. Controlla che conti, scrittura e saldo siano ancora disponibili.
    def test_data_survives_reopening_the_database(self):
        """Inserisce conti e una scrittura su file, chiude la connessione e ne apre un’altra sullo stesso percorso. Controlla che conti, scrittura e saldo siano ancora disponibili."""
        # Contiene il repository appena aperto; nei test SQLite punta allo stesso file temporaneo usato per controllare persistenza e concorrenza. Espressione: `self.open_repo()`.
        repo = self.open_repo()
        # Crea il servizio applicativo che coordina le richieste del test e il repository configurato. Espressione: `LedgerService(repo, clock=lambda: NOW)`.
        service = LedgerService(repo, clock=lambda: NOW)
        # Contiene i conti di prova indicizzati per codice, in modo che lo scenario possa costruire movimenti senza cercare gli ID manualmente. Espressione: `seed_chart(service)`.
        accounts = seed_chart(service)
        # Valuta l’espressione `record_simple(service, accounts, 'CASH', 'SALES', 4200, day=date(2026, 9, 1)).transaction` e assegna il risultato a `tx`: valuta l’espressione `record_simple(service, accounts, 'CASH', 'SALES', 4200, day=date(2026, 9, 1)).transaction` e ne memorizza il risultato in `tx` per il controllo o l’operazione successiva.
        tx = record_simple(service, accounts, "CASH", "SALES", 4200, day=date(2026, 9, 1)).transaction
        # Chiude la risorsa `repo` (per esempio la connessione SQLite) e rilascia le risorse associate.
        repo.close()

        # Valuta l’espressione `LedgerService(self.open_repo(), clock=lambda: NOW)` e assegna il risultato a `reopened`: valuta l’espressione `LedgerService(self.open_repo(), clock=lambda: NOW)` e ne memorizza il risultato in `reopened` per il controllo o l’operazione successiva.
        reopened = LedgerService(self.open_repo(), clock=lambda: NOW)
        # Confronta il risultato effettivo con quello atteso: `reopened.get_transaction(tx.id), tx`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(reopened.get_transaction(tx.id), tx)
        # Confronta il risultato effettivo con quello atteso: `reopened.get_balance(accounts['CASH'].id).balance, 4200`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(reopened.get_balance(accounts["CASH"].id).balance, 4200)
        # Confronta il risultato effettivo con quello atteso: `len(reopened.list_accounts()), 6`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(reopened.list_accounts()), 6)

    # Apre più volte il repository sullo stesso file. La creazione dello schema deve poter essere ripetuta senza errori o duplicazione delle tabelle.
    def test_schema_creation_is_idempotent(self):
        """Apre più volte il repository sullo stesso file. La creazione dello schema deve poter essere ripetuta senza errori o duplicazione delle tabelle."""
        # Salva il conto `account('CASH')` nel repository. Il backend controlla ID/codice univoci e segnala un conflitto se trova un duplicato.
        self.open_repo().add_account(account("CASH"))
        # Confronta il risultato effettivo con quello atteso: `len(self.open_repo().list_accounts()), 1`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.open_repo().list_accounts()), 1)


# Verifica che un errore durante l’inserimento della scrittura annulli sia la testata sia i movimenti già inseriti e che il repository rimanga utilizzabile.
class AtomicityTest(TempDatabaseTestCase):
    """Verifica che un errore durante l’inserimento della scrittura annulli sia la testata sia i movimenti già inseriti e che il repository rimanga utilizzabile."""
    # Tenta di inserire una scrittura in cui un movimento viola una chiave esterna. Poiché testata e movimenti appartengono alla stessa transazione SQL, il rollback deve rimuovere anche gli inserimenti già eseguiti.
    def test_failed_insert_rolls_back_the_whole_transaction(self):
        """Tenta di inserire una scrittura in cui un movimento viola una chiave esterna. Poiché testata e movimenti appartengono alla stessa transazione SQL, il rollback deve rimuovere anche gli inserimenti già eseguiti."""
        # Contiene il repository appena aperto; nei test SQLite punta allo stesso file temporaneo usato per controllare persistenza e concorrenza. Espressione: `self.open_repo()`.
        repo = self.open_repo()
        # Salva il conto `account('CASH')` nel repository. Il backend controlla ID/codice univoci e segnala un conflitto se trova un duplicato.
        repo.add_account(account("CASH"))
        # Il secondo movimento fa riferimento a un conto inesistente: il vincolo di chiave esterna fallisce dopo
        # che il database ha già inserito la testata della scrittura e il primo movimento; il rollback deve annullarli entrambi.
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
            repo.add_transaction(transaction("t1", date(2026, 9, 1), [("id-CASH", 5), ("ghost", -5)]))
        # Valuta l’espressione `sqlite3.connect(self.path)` e assegna il risultato a `raw`: valuta l’espressione `sqlite3.connect(self.path)` e ne memorizza il risultato in `raw` per il controllo o l’operazione successiva.
        raw = sqlite3.connect(self.path)
        # Chiama `self.addCleanup` passando `raw.close`: registra la chiusura o rimozione della risorsa per la fine del test.
        self.addCleanup(raw.close)
        # Confronta il risultato effettivo con quello atteso: `raw.execute('SELECT COUNT(*) FROM transactions').fetchone()[0], 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(raw.execute("SELECT COUNT(*) FROM transactions").fetchone()[0], 0)
        # Confronta il risultato effettivo con quello atteso: `raw.execute('SELECT COUNT(*) FROM postings').fetchone()[0], 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(raw.execute("SELECT COUNT(*) FROM postings").fetchone()[0], 0)

    # Dopo un inserimento non valido, effettua un inserimento corretto. Verifica che il rollback abbia lasciato la connessione e il repository in uno stato utilizzabile.
    def test_repository_remains_usable_after_a_failure(self):
        """Dopo un inserimento non valido, effettua un inserimento corretto. Verifica che il rollback abbia lasciato la connessione e il repository in uno stato utilizzabile."""
        # Contiene il repository appena aperto; nei test SQLite punta allo stesso file temporaneo usato per controllare persistenza e concorrenza. Espressione: `self.open_repo()`.
        repo = self.open_repo()
        # Salva il conto `account('CASH')` nel repository. Il backend controlla ID/codice univoci e segnala un conflitto se trova un duplicato.
        repo.add_account(account("CASH"))
        # Salva il conto `account('SALES', AccountType.INCOME)` nel repository. Il backend controlla ID/codice univoci e segnala un conflitto se trova un duplicato.
        repo.add_account(account("SALES", AccountType.INCOME))
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
            repo.add_transaction(transaction("t1", date(2026, 9, 1), [("id-CASH", 5), ("ghost", -5)]))
        # Salva la testata della scrittura e tutti i suoi movimenti come singola operazione atomica.
        repo.add_transaction(transaction("t1", date(2026, 9, 1), [("id-CASH", 5), ("id-SALES", -5)]))
        # Confronta il risultato effettivo con quello atteso: `repo.balance_of('id-CASH'), 5`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(repo.balance_of("id-CASH"), 5)


# Verifica direttamente i vincoli SQL su importi, categoria di conto e codici duplicati: il database deve rifiutare i dati non validi anche se si bypassa la validazione applicativa.
class SchemaConstraintsTest(TempDatabaseTestCase):
    """Verifica direttamente i vincoli SQL su importi, categoria di conto e codici duplicati: il database deve rifiutare i dati non validi anche se si bypassa la validazione applicativa."""

    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Chiama `super().setUp` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        super().setUp()
        # Contiene il repository appena aperto; nei test SQLite punta allo stesso file temporaneo usato per controllare persistenza e concorrenza. Espressione: `self.open_repo()`.
        repo = self.open_repo()
        # Salva il conto `account('CASH')` nel repository. Il backend controlla ID/codice univoci e segnala un conflitto se trova un duplicato.
        repo.add_account(account("CASH"))
        # Chiude la risorsa `repo` (per esempio la connessione SQLite) e rilascia le risorse associate.
        repo.close()
        # Valuta l’espressione `sqlite3.connect(self.path)` e assegna il risultato a `self.raw`: valuta l’espressione `sqlite3.connect(self.path)` e ne memorizza il risultato in `self.raw` per il controllo o l’operazione successiva.
        self.raw = sqlite3.connect(self.path)
        # Esegue l’istruzione SQL `'PRAGMA foreign_keys = ON'` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
        self.raw.execute("PRAGMA foreign_keys = ON")
        # Chiama `self.addCleanup` passando `self.raw.close`: registra la chiusura o rimozione della risorsa per la fine del test.
        self.addCleanup(self.raw.close)

    # Tenta di inserire direttamente in SQLite un Posting con amount=0. Il vincolo CHECK deve rifiutarlo anche se non si passa dalla validazione Python.
    def test_zero_amount_is_rejected(self):
        """Tenta di inserire direttamente in SQLite un Posting con amount=0. Il vincolo CHECK deve rifiutarlo anche se non si passa dalla validazione Python."""
        # Esegue l’istruzione SQL `"INSERT INTO transactions (id, d...` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
        self.raw.execute("INSERT INTO transactions (id, date, description, created_at) VALUES ('t', '2026-01-01', 'd', 'x')")
        # Il test apre un contesto che si aspetta l’eccezione `sqlite3.IntegrityError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(sqlite3.IntegrityError):
            # Esegue l’istruzione SQL `"INSERT INTO postings (transacti...` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
            self.raw.execute(
                # Testo letterale `INSERT INTO postings (transaction_seq, position, account_id, amount) VALUES (1, 0, 'id-CASH', 0)` usato come valore di questo parametro o elemento.
                "INSERT INTO postings (transaction_seq, position, account_id, amount) VALUES (1, 0, 'id-CASH', 0)"
            )

    # Inserisce una categoria di conto non ammessa direttamente nel database. Il vincolo CHECK sulla colonna type deve impedire il valore.
    def test_invalid_account_type_is_rejected(self):
        """Inserisce una categoria di conto non ammessa direttamente nel database. Il vincolo CHECK sulla colonna type deve impedire il valore."""
        # Il test apre un contesto che si aspetta l’eccezione `sqlite3.IntegrityError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(sqlite3.IntegrityError):
            # Esegue l’istruzione SQL `"INSERT INTO accounts (id, code,...` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
            self.raw.execute("INSERT INTO accounts (id, code, name, type) VALUES ('x', 'X', 'X', 'bogus')")

    # Tenta di creare due conti con lo stesso codice direttamente attraverso il repository. Il vincolo UNIQUE impedisce il secondo inserimento.
    def test_duplicate_account_code_is_rejected(self):
        """Tenta di creare due conti con lo stesso codice direttamente attraverso il repository. Il vincolo UNIQUE impedisce il secondo inserimento."""
        # Il test apre un contesto che si aspetta l’eccezione `sqlite3.IntegrityError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(sqlite3.IntegrityError):
            # Esegue l’istruzione SQL `"INSERT INTO accounts (id, code,...` sulla connessione SQLite; i parametri passati separatamente vengono associati ai segnaposto della query.
            self.raw.execute("INSERT INTO accounts (id, code, name, type) VALUES ('x', 'CASH', 'X', 'asset')")


# Verifica che scrittori e retry simultanei, provenienti da connessioni diverse, non corrompano i dati e non creino più scritture con la stessa chiave.
class ConcurrencyTest(TempDatabaseTestCase):
    """Verifica che scrittori e retry simultanei, provenienti da connessioni diverse, non corrompano i dati e non creino più scritture con la stessa chiave."""
    # Avvia più thread con connessioni SQLite separate e fa registrare scritture in parallelo. Alla fine controlla che le scritture previste siano state registrate e che i saldi e la quadratura restino coerenti.
    def test_parallel_writers_on_separate_connections_keep_the_ledger_consistent(self):
        """Avvia più thread con connessioni SQLite separate e fa registrare scritture in parallelo. Alla fine controlla che le scritture previste siano state registrate e che i saldi e la quadratura restino coerenti."""
        # Apre una nuova connessione al database sqlite temporaneo usato dallo scenario. Il risultato viene assegnato a `setup_repo` per essere usato nei passaggi successivi.
        setup_repo = self.open_repo()
        # Crea il servizio applicativo che coordina le richieste del test e il repository configurato. Espressione: `LedgerService(setup_repo, clock=lambda: NOW)`.
        service = LedgerService(setup_repo, clock=lambda: NOW)
        # Contiene i conti di prova indicizzati per codice, in modo che lo scenario possa costruire movimenti senza cercare gli ID manualmente. Espressione: `seed_chart(service)`.
        accounts = seed_chart(service)
        # Valuta l’espressione `(4, 15)` e assegna il risultato a `(workers, per_worker)`: valuta l’espressione `(4, 15)` e ne memorizza il risultato in `(workers, per_worker)` per il controllo o l’operazione successiva.
        workers, per_worker = 4, 15
        # Crea una lista condivisa in cui i thread raccolgono le eventuali eccezioni: il test principale la controllerà dopo la conclusione dei lavoratori. Espressione: `[]`.
        errors = []

        # Funzione worker eseguita in parallelo. Riceve il gruppo di scritture da assegnare al thread, apre una connessione indipendente sullo stesso file SQLite, invia le richieste al servizio e registra eventuali eccezioni in una raccolta condivisa; il test principale controlla tale raccolta dopo aver atteso tutti i thread.
        def work(worker_index):
            """Funzione worker eseguita in parallelo. Riceve il gruppo di scritture da assegnare al thread, apre una connessione indipendente sullo stesso file SQLite, invia le richieste al servizio e registra eventuali eccezioni in una raccolta condivisa; il test principale controlla tale raccolta dopo aver atteso tutti i thread."""
            # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
            try:
                # Crea il servizio usato dal singolo thread, assegnandogli una connessione SQLite propria, un orologio fisso e un generatore di ID. Espressione: `LedgerService(self.open_repo(), clock=lambda: NOW, id_factory=lambda: f'w{worker_index}-{os.urandom(6).hex()}')`.
                svc = LedgerService(
                    # Argomento calcolato tramite `self.open_repo`: il risultato viene passato alla chiamata esterna.
                    self.open_repo(), clock=lambda: NOW, id_factory=lambda: f"w{worker_index}-{os.urandom(6).hex()}"
                )
                # Ripete il blocco per il numero di volte indicato da `range(per_worker)`. La variabile `_` rappresenta l’indice dell’iterazione, che in questo punto non serve per calcolare il risultato.
                for _ in range(per_worker):
                    # Chiede al servizio di registrare una nuova scrittura usando i dati `date(2026, 9, 1), 'parallel', [debit(accounts['CASH'], 100), credit(accounts['SALES'], 100)]`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
                    svc.record_transaction(
                        # Argomento calcolato tramite `date`: il risultato viene passato alla chiamata esterna.
                        date(2026, 9, 1), "parallel", [debit(accounts["CASH"], 100), credit(accounts["SALES"], 100)]
                    )
            # Intercetta un errore inatteso durante il lavoro del thread e lo registra nella raccolta condivisa; il test principale lo controllerà quando tutti i thread saranno terminati.
            except Exception as exc:  # pragma: no cover - il ramo viene eseguito soltanto quando si verifica un errore
                # Aggiunge `exc` alla lista indicata da `errors`; la lista viene estesa di un elemento.
                errors.append(exc)

        # Crea gli oggetti Thread che eseguono la funzione worker in parallelo, uno per ciascun indice previsto. Espressione: `[threading.Thread(target=work, args=(i,)) for i in range(workers)]`.
        threads = [threading.Thread(target=work, args=(i,)) for i in range(workers)]
        # Scorre i thread creati per lo scenario concorrente. A ogni iterazione `t` è un oggetto Thread: il metodo start lo avvia e join ne attende la conclusione.
        for t in threads:
            # Avvia il thread `t`: da questo momento la funzione worker può essere eseguita contemporaneamente al thread principale.
            t.start()
        # Scorre i thread creati per lo scenario concorrente. A ogni iterazione `t` è un oggetto Thread: il metodo start lo avvia e join ne attende la conclusione.
        for t in threads:
            # Attende che il thread `t` finisca. Il test non legge i risultati condivisi finché tutti i lavoratori non hanno terminato.
            t.join()

        # Confronta il risultato effettivo con quello atteso: `errors, []`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(errors, [])
        # Calcola l’importo complessivo atteso: numero di lavoratori × registrazioni per lavoratore × importo di ciascuna registrazione. Espressione: `workers * per_worker * 100`.
        total = workers * per_worker * 100
        # Confronta il risultato effettivo con quello atteso: `service.get_balance(accounts['CASH'].id).balance, total`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(service.get_balance(accounts["CASH"].id).balance, total)
        # Costruisce il bilancio di verifica e calcola i totali dare e avere. Il risultato viene assegnato a `report` per essere usato nei passaggi successivi.
        report = service.get_trial_balance()
        # Verifica che il risultato sia True: `report.balanced`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(report.balanced)
        # Confronta il risultato effettivo con quello atteso: `report.total_debit, total`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(report.total_debit, total)

    # Lancia più richieste simultanee con la stessa chiave idempotente e lo stesso contenuto. Verifica che il vincolo UNIQUE faccia sì che nel database esista una sola scrittura per quella chiave.
    def test_concurrent_replays_of_the_same_idempotency_key_create_one_transaction(self):
        """Lancia più richieste simultanee con la stessa chiave idempotente e lo stesso contenuto. Verifica che il vincolo UNIQUE faccia sì che nel database esista una sola scrittura per quella chiave."""
        # Contiene il repository appena aperto; nei test SQLite punta allo stesso file temporaneo usato per controllare persistenza e concorrenza. Espressione: `self.open_repo()`.
        repo = self.open_repo()
        # Crea il servizio applicativo che coordina le richieste del test e il repository configurato. Espressione: `LedgerService(repo, clock=lambda: NOW)`.
        service = LedgerService(repo, clock=lambda: NOW)
        # Contiene i conti di prova indicizzati per codice, in modo che lo scenario possa costruire movimenti senza cercare gli ID manualmente. Espressione: `seed_chart(service)`.
        accounts = seed_chart(service)
        # Crea la lista condivisa che raccoglie l’esito di ogni richiesta concorrente: creazione, replay o conflitto. Espressione: `[]`.
        outcomes = []

        # Lavora in un thread separato e usa la connessione SQLite assegnata a quel lavoratore. Per il numero di iterazioni ricevuto invoca record_transaction con la stessa chiave idempotente e con lo stesso contenuto. Aggiunge il booleano created o l’eccezione alla raccolta condivisa; il test principale, dopo join di tutti i thread, controlla che una sola richiesta abbia creato la scrittura e che non siano comparsi errori inattesi.
        def work(index):
            """Lavora in un thread separato e usa la connessione SQLite assegnata a quel lavoratore. Per il numero di iterazioni ricevuto invoca record_transaction con la stessa chiave idempotente e con lo stesso contenuto. Aggiunge il booleano created o l’eccezione alla raccolta condivisa; il test principale, dopo join di tutti i thread, controlla che una sola richiesta abbia creato la scrittura e che non siano comparsi errori inattesi."""
            # Crea il servizio usato dal singolo thread, assegnandogli una connessione SQLite propria, un orologio fisso e un generatore di ID. Espressione: `LedgerService(self.open_repo(), clock=lambda: NOW, id_factory=lambda: f'r{index}-{os.urandom(6).hex()}')`.
            svc = LedgerService(self.open_repo(), clock=lambda: NOW, id_factory=lambda: f"r{index}-{os.urandom(6).hex()}")
            # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
            try:
                # Salva il risultato in `result`: contiene il risultato dell’operazione applicativa, inclusa la scrittura restituita e l’indicazione created/replay. L’espressione valutata è `svc.record_transaction(date(2026, 9, 1), 'once', [debit(accounts['CASH'], 100), credit(accounts['SALES'], 100)], idempotency_key='same-key')`.
                result = svc.record_transaction(
                    # Argomento calcolato tramite `date`: il risultato viene passato alla chiamata esterna.
                    date(2026, 9, 1), "once", [debit(accounts["CASH"], 100), credit(accounts["SALES"], 100)],
                    # Parametro `idempotency_key`: Chiave che permette di riconoscere un nuovo invio della stessa richiesta.
                    idempotency_key="same-key",
                )
                # Aggiunge `'created' if result.created else...` alla lista indicata da `outcomes`; la lista viene estesa di un elemento.
                outcomes.append("created" if result.created else "replayed")
            # Intercetta il conflitto prodotto da una richiesta concorrente. In questo scenario significa che un’altra richiesta ha già inserito la stessa chiave idempotente.
            except ConflictError:
                # Aggiunge `'conflict'` alla lista indicata da `outcomes`; la lista viene estesa di un elemento.
                outcomes.append("conflict")  # questa richiesta ha perso la competizione: il vincolo UNIQUE ha impedito il duplicato.

        # Crea gli oggetti Thread che eseguono la funzione worker in parallelo, uno per ciascun indice previsto. Espressione: `[threading.Thread(target=work, args=(i,)) for i in range(5)]`.
        threads = [threading.Thread(target=work, args=(i,)) for i in range(5)]
        # Scorre i thread creati per lo scenario concorrente. A ogni iterazione `t` è un oggetto Thread: il metodo start lo avvia e join ne attende la conclusione.
        for t in threads:
            # Avvia il thread `t`: da questo momento la funzione worker può essere eseguita contemporaneamente al thread principale.
            t.start()
        # Scorre i thread creati per lo scenario concorrente. A ogni iterazione `t` è un oggetto Thread: il metodo start lo avvia e join ne attende la conclusione.
        for t in threads:
            # Attende che il thread `t` finisca. Il test non legge i risultati condivisi finché tutti i lavoratori non hanno terminato.
            t.join()

        # Confronta il risultato effettivo con quello atteso: `outcomes.count('created'), 1`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(outcomes.count("created"), 1)
        # Confronta il risultato effettivo con quello atteso: `len(service.list_transactions()), 1`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(service.list_transactions()), 1)
        # Confronta il risultato effettivo con quello atteso: `service.get_balance(accounts['CASH'].id).balance, 100`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(service.get_balance(accounts["CASH"].id).balance, 100)
