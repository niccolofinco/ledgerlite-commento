"""Modulo di test unitari. Isola un componente del progetto e controlla i suoi risultati usando input controllati. Le spiegazioni dei singoli test descrivono scenario, operazioni e controlli attesi."""
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest
# Importa `date` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date

# Importa `ConflictError, NotFoundError, ValidationError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import ConflictError, NotFoundError, ValidationError
# Importa `Side` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import Side
# Importa `PostingInput` dal modulo `ledgerlite.services`: rende disponibile la logica applicativa che coordina dominio e persistenza.
from ledgerlite.services import PostingInput

# Importa `TODAY, credit, debit, make_service, record_simple, seed_chart` dal modulo `tests.helpers`: rende disponibili `TODAY, credit, debit, make_service, record_simple, seed_chart` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.helpers import TODAY, credit, debit, make_service, record_simple, seed_chart


# Raggruppa i casi che registrano nuove scritture. Verifica che il servizio accetti scritture bilanciate, anche con più movimenti, e rifiuti scritture con meno di due movimenti, importi non validi, conti non utilizzabili o date future.
class RecordTransactionTest(unittest.TestCase):
    """Raggruppa i casi che registrano nuove scritture. Verifica che il servizio accetti scritture bilanciate, anche con più movimenti, e rifiuti scritture con meno di due movimenti, importi non validi, conti non utilizzabili o date future."""
    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Crea l’istanza del servizio applicativo che verrà usata da questo scenario. Espressione: `make_service()`.
        self.service = make_service()
        # Crea nel servizio i sei conti del piano dei conti di prova e restituisce il dizionario che li indicizza per codice. Il risultato viene assegnato a `self.acc` per essere usato nei passaggi successivi.
        self.acc = seed_chart(self.service)

    # Registra una scrittura Dare Cassa/Avere Vendite da 120,50 euro. Controlla che sia indicata come nuova, recuperabile tramite ID e che il saldo di Cassa aumenti dell’importo esatto in centesimi.
    def test_records_balanced_transaction(self):
        """Registra una scrittura Dare Cassa/Avere Vendite da 120,50 euro. Controlla che sia indicata come nuova, recuperabile tramite ID e che il saldo di Cassa aumenti dell’importo esatto in centesimi."""
        # Registra tramite il servizio una scrittura bilanciata a due movimenti sui conti indicati. Il risultato viene assegnato a `result` per essere usato nei passaggi successivi.
        result = record_simple(self.service, self.acc, "CASH", "SALES", 12050)
        # Verifica che il risultato sia True: `result.created`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(result.created)
        # Confronta il risultato effettivo con quello atteso: `self.service.get_transaction(result.transaction.id), result.transaction`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.get_transaction(result.transaction.id), result.transaction)
        # Confronta il risultato effettivo con quello atteso: `self.service.get_balance(self.acc['CASH'].id).balance, 12050`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.get_balance(self.acc["CASH"].id).balance, 12050)

    # Registra una scrittura con due movimenti Dare e un movimento Avere, con totali uguali. Dimostra che Transaction ammette più di due righe se la quadratura è rispettata.
    def test_multi_leg_transaction(self):
        """Registra una scrittura con due movimenti Dare e un movimento Avere, con totali uguali. Dimostra che Transaction ammette più di due righe se la quadratura è rispettata."""
        # Salva il risultato in `result`: contiene il risultato dell’operazione applicativa, inclusa la scrittura restituita e l’indicazione created/replay. L’espressione valutata è `self.service.record_transaction(TODAY, 'Sale paid half cash, half bank', [debit(self.acc['CASH'], 500), debit(self.acc['BANK'], 500), credit(self.acc['SALES'], 1000)])`.
        result = self.service.record_transaction(
            # Usa la data fissa scelta dai test, usata al posto della data reale per rendere il risultato ripetibile come valore di questo argomento o elemento.
            TODAY,
            # Testo letterale `Sale paid half cash, half bank` usato come valore di questo parametro o elemento.
            "Sale paid half cash, half bank",
            # Aggiunge alla raccolta il valore `[debit(self.acc["CASH"], 500), debit(self.acc["BANK"], 500), credit(self.acc["SALES"], 1000)]`: valuta l’espressione `[debit(self.acc["CASH"], 500), debit(self.acc["BANK"], 500), credit(self.acc["SALES"], 1000)]` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
            [debit(self.acc["CASH"], 500), debit(self.acc["BANK"], 500), credit(self.acc["SALES"], 1000)],
        )
        # Confronta il risultato effettivo con quello atteso: `len(result.transaction.postings), 3`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(result.transaction.postings), 3)

    # Invia un movimento Dare di 100 centesimi e uno Avere di 99. Transaction deve sollevare ValidationError; la lista delle scritture deve restare vuota, dimostrando che il dato non arriva alla persistenza.
    def test_unbalanced_transaction_is_rejected(self):  # T3
        """Invia un movimento Dare di 100 centesimi e uno Avere di 99. Transaction deve sollevare ValidationError; la lista delle scritture deve restare vuota, dimostrando che il dato non arriva alla persistenza."""
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiede al servizio di registrare una nuova scrittura usando i dati `TODAY, 'bad', [debit(self.acc['CASH'], 100), credit(self.acc['SALES'], 99)]`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
            self.service.record_transaction(
                # Usa la data fissa scelta dai test, usata al posto della data reale per rendere il risultato ripetibile come valore di questo argomento o elemento.
                TODAY, "bad", [debit(self.acc["CASH"], 100), credit(self.acc["SALES"], 99)]
            )
        # Confronta il risultato effettivo con quello atteso: `self.service.list_transactions(), []`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.list_transactions(), [])

    # Tenta di registrare una scrittura con un solo movimento. La costruzione di Transaction deve rifiutarla perché manca la contropartita richiesta dalla partita doppia.
    def test_single_posting_is_rejected(self):  # T1
        """Tenta di registrare una scrittura con un solo movimento. La costruzione di Transaction deve rifiutarla perché manca la contropartita richiesta dalla partita doppia."""
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiede al servizio di registrare una nuova scrittura usando i dati `TODAY, 'bad', [debit(self.acc['CASH'], 100)]`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
            self.service.record_transaction(TODAY, "bad", [debit(self.acc["CASH"], 100)])

    # Invia importi zero o negativi nei PostingInput. Il servizio richiede importi positivi in ingresso e usa il lato Dare/Avere per applicare il segno, quindi entrambi i casi devono fallire.
    def test_non_positive_amounts_are_rejected(self):  # T2
        """Invia importi zero o negativi nei PostingInput. Il servizio richiede importi positivi in ingresso e usa il lato Dare/Avere per applicare il segno, quindi entrambi i casi devono fallire."""
        # Esamina uno alla volta gli elementi di `(0, -100)`. A ogni iterazione `amount` rappresenta un importo generato per il caso di test; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for amount in (0, -100):
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                # Chiede al servizio di registrare una nuova scrittura usando i dati `TODAY, 'bad', [PostingInput(self.acc['CASH'].id, Side.DEBIT, amount), credit(self.acc['SALES'], 100)]`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
                self.service.record_transaction(
                    # Usa la data fissa scelta dai test, usata al posto della data reale per rendere il risultato ripetibile come valore di questo argomento o elemento.
                    TODAY,
                    # Testo letterale `bad` usato come valore di questo parametro o elemento.
                    "bad",
                    # Aggiunge alla raccolta il valore `[PostingInput(self.acc["CASH"].id, Side.DEBIT, amount), credit(self.acc["SALES"], 100)]`: valuta l’espressione `[PostingInput(self.acc["CASH"].id, Side.DEBIT, amount), credit(self.acc["SALES"], 100)]` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                    [PostingInput(self.acc["CASH"].id, Side.DEBIT, amount), credit(self.acc["SALES"], 100)],
                )

    # Usa nella scrittura l’identificativo di un conto inesistente. Il servizio deve generare NotFoundError prima di chiedere al repository di salvare la Transaction.
    def test_unknown_account_is_rejected(self):  # T4
        """Usa nella scrittura l’identificativo di un conto inesistente. Il servizio deve generare NotFoundError prima di chiedere al repository di salvare la Transaction."""
        # Il test apre un contesto che si aspetta l’eccezione `NotFoundError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(NotFoundError):
            # Chiede al servizio di registrare una nuova scrittura usando i dati `TODAY, 'bad', [PostingInput('ghost', Side.DEBIT, 100), credit(self.acc['SALES'], 100)]`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
            self.service.record_transaction(
                # Usa la data fissa scelta dai test, usata al posto della data reale per rendere il risultato ripetibile come valore di questo argomento o elemento.
                TODAY,
                # Testo letterale `bad` usato come valore di questo parametro o elemento.
                "bad",
                # Aggiunge alla raccolta il valore `[PostingInput("ghost", Side.DEBIT, 100), credit(self.acc["SALES"], 100)]`: valuta l’espressione `[PostingInput("ghost", Side.DEBIT, 100), credit(self.acc["SALES"], 100)]` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                [PostingInput("ghost", Side.DEBIT, 100), credit(self.acc["SALES"], 100)],
            )

    # Disattiva un conto e prova poi a usarlo in un movimento. Il servizio deve generare ConflictError perché un conto inattivo non può ricevere nuove registrazioni.
    def test_inactive_account_is_rejected(self):  # T4
        """Disattiva un conto e prova poi a usarlo in un movimento. Il servizio deve generare ConflictError perché un conto inattivo non può ricevere nuove registrazioni."""
        # Crea un nuovo account attraverso il servizio, che valida i campi e lo salva nel repository. Il risultato viene assegnato a `old` per essere usato nei passaggi successivi.
        old = self.service.create_account("OLD", "Old", "asset")
        # Chiama `self.service.deactivate_account` passando `old.id`: chiede al servizio di disattivare il conto; l’operazione è consentita soltanto se il saldo è zero.
        self.service.deactivate_account(old.id)
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Chiede al servizio di registrare una nuova scrittura usando i dati `TODAY, 'bad', [debit(old, 100), credit(self.acc['SALES'], 100)]`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
            self.service.record_transaction(TODAY, "bad", [debit(old, 100), credit(self.acc["SALES"], 100)])

    # Prova a registrare una scrittura successiva al giorno restituito dal clock fisso dei test. Il controllo T5 deve bloccare la richiesta con ValidationError.
    def test_future_date_is_rejected(self):  # T5
        """Prova a registrare una scrittura successiva al giorno restituito dal clock fisso dei test. Il controllo T5 deve bloccare la richiesta con ValidationError."""
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, self.acc, 'CASH', 'SALES'`.
            record_simple(self.service, self.acc, "CASH", "SALES", 100, day=date(2026, 10, 6))

    # Registra una scrittura con la data corrente del test e una con data precedente. Entrambe devono essere accettate perché il divieto riguarda soltanto le date future.
    def test_today_and_past_dates_are_accepted(self):
        """Registra una scrittura con la data corrente del test e una con data precedente. Entrambe devono essere accettate perché il divieto riguarda soltanto le date future."""
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, self.acc, 'CASH', 'SALES'`.
        record_simple(self.service, self.acc, "CASH", "SALES", 100, day=TODAY)
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, self.acc, 'CASH', 'SALES'`.
        record_simple(self.service, self.acc, "CASH", "SALES", 100, day=date(2020, 1, 1))
        # Confronta il risultato effettivo con quello atteso: `len(self.service.list_transactions()), 2`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.service.list_transactions()), 2)

    # Inserisce Dare e Avere sullo stesso conto per lo stesso importo. Il sistema ammette la scrittura perché quadrata; il saldo complessivo del conto deve restare invariato.
    def test_same_account_on_both_sides_is_allowed_and_nets_to_zero(self):
        """Inserisce Dare e Avere sullo stesso conto per lo stesso importo. Il sistema ammette la scrittura perché quadrata; il saldo complessivo del conto deve restare invariato."""
        # Chiede al servizio di registrare una nuova scrittura usando i dati `TODAY, 'wash', [debit(self.acc['CASH'], 100), credit(self.acc['CASH'], 100)]`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
        self.service.record_transaction(
            # Usa la data fissa scelta dai test, usata al posto della data reale per rendere il risultato ripetibile come valore di questo argomento o elemento.
            TODAY, "wash", [debit(self.acc["CASH"], 100), credit(self.acc["CASH"], 100)]
        )
        # Confronta il risultato effettivo con quello atteso: `self.service.get_balance(self.acc['CASH'].id).balance, 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.get_balance(self.acc["CASH"].id).balance, 0)


# Raggruppa i casi relativi alla chiave idempotente. Verifica che la stessa richiesta ripetuta restituisca l’ID originale, che l’ordine dei movimenti non cambi il fingerprint e che una chiave riutilizzata per dati diversi produca un conflitto.
class IdempotencyTest(unittest.TestCase):
    """Raggruppa i casi relativi alla chiave idempotente. Verifica che la stessa richiesta ripetuta restituisca l’ID originale, che l’ordine dei movimenti non cambi il fingerprint e che una chiave riutilizzata per dati diversi produca un conflitto."""
    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Crea l’istanza del servizio applicativo che verrà usata da questo scenario. Espressione: `make_service()`.
        self.service = make_service()
        # Crea nel servizio i sei conti del piano dei conti di prova e restituisce il dizionario che li indicizza per codice. Il risultato viene assegnato a `self.acc` per essere usato nei passaggi successivi.
        self.acc = seed_chart(self.service)

    # Invia due volte la stessa scrittura con la chiave k1. Il primo risultato deve avere created=True, il secondo created=False; entrambi devono riferirsi allo stesso ID e nel registro deve esserci una sola Transaction.
    def test_replay_returns_original_without_duplicating(self):  # T7
        """Invia due volte la stessa scrittura con la chiave k1. Il primo risultato deve avere created=True, il secondo created=False; entrambi devono riferirsi allo stesso ID e nel registro deve esserci una sola Transaction."""
        # Contiene il risultato della prima richiesta, che deve creare la scrittura. Espressione: `record_simple(self.service, self.acc, 'CASH', 'SALES', 500, idempotency_key='k1')`.
        first = record_simple(self.service, self.acc, "CASH", "SALES", 500, idempotency_key="k1")
        # Registra tramite il servizio una scrittura bilanciata a due movimenti sui conti indicati. Il risultato viene assegnato a `second` per essere usato nei passaggi successivi.
        second = record_simple(self.service, self.acc, "CASH", "SALES", 500, idempotency_key="k1")
        # Verifica che il risultato sia True: `first.created`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(first.created)
        # Verifica che il risultato sia False: `second.created`. Il test fallisce se l’espressione è vera.
        self.assertFalse(second.created)
        # Confronta il risultato effettivo con quello atteso: `first.transaction.id, second.transaction.id`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(first.transaction.id, second.transaction.id)
        # Confronta il risultato effettivo con quello atteso: `len(self.service.list_transactions()), 1`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.service.list_transactions()), 1)
        # Confronta il risultato effettivo con quello atteso: `self.service.get_balance(self.acc['CASH'].id).balance, 500`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.get_balance(self.acc["CASH"].id).balance, 500)

    # Registra una scrittura e la ripete con chiave identica, stessi conti/importi e ordine dei movimenti invertito. Il fingerprint deve riconoscere contenuto uguale e il retry non deve creare una seconda scrittura.
    def test_replay_is_insensitive_to_posting_order(self):
        """Registra una scrittura e la ripete con chiave identica, stessi conti/importi e ordine dei movimenti invertito. Il fingerprint deve riconoscere contenuto uguale e il retry non deve creare una seconda scrittura."""
        # Valuta l’espressione `'k-order'` e assegna il risultato a `key`: usa il testo letterale 'k-order', cioè il valore costante previsto per questo campo.
        key = "k-order"
        # Chiede al servizio di registrare una nuova scrittura usando i dati `TODAY, 'x', [debit(self.acc['CASH'], 5), credit(self.acc['SALES'], 5)]`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
        self.service.record_transaction(
            # Usa la data fissa scelta dai test, usata al posto della data reale per rendere il risultato ripetibile come valore di questo argomento o elemento.
            TODAY, "x", [debit(self.acc["CASH"], 5), credit(self.acc["SALES"], 5)], idempotency_key=key
        )
        # Contiene il risultato del secondo invio con la stessa chiave: deve riferirsi alla scrittura già esistente. Espressione: `self.service.record_transaction(TODAY, 'x', [credit(self.acc['SALES'], 5), debit(self.acc['CASH'], 5)], idempotency_key=key)`.
        replay = self.service.record_transaction(
            # Usa la data fissa scelta dai test, usata al posto della data reale per rendere il risultato ripetibile come valore di questo argomento o elemento.
            TODAY, "x", [credit(self.acc["SALES"], 5), debit(self.acc["CASH"], 5)], idempotency_key=key
        )
        # Verifica che il risultato sia False: `replay.created`. Il test fallisce se l’espressione è vera.
        self.assertFalse(replay.created)

    # Riutilizza la stessa chiave idempotente cambiando l’importo di un movimento. Poiché una chiave identifica un solo contenuto, il servizio deve sollevare ConflictError.
    def test_same_key_with_different_payload_is_a_conflict(self):  # T7
        """Riutilizza la stessa chiave idempotente cambiando l’importo di un movimento. Poiché una chiave identifica un solo contenuto, il servizio deve sollevare ConflictError."""
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, self.acc, 'CASH', 'SALES'`.
        record_simple(self.service, self.acc, "CASH", "SALES", 500, idempotency_key="k1")
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, self.acc, 'CASH', 'SALES'`.
            record_simple(self.service, self.acc, "CASH", "SALES", 501, idempotency_key="k1")

    # Dopo aver registrato una richiesta, stornato la scrittura e disattivato il conto, ripete la richiesta originale con la stessa chiave. Il servizio deve restituire la scrittura originaria: il controllo idempotente avviene prima dei controlli sullo stato attuale del conto.
    def test_replay_still_works_after_account_is_closed(self):
        """Dopo aver registrato una richiesta, stornato la scrittura e disattivato il conto, ripete la richiesta originale con la stessa chiave. Il servizio deve restituire la scrittura originaria: il controllo idempotente avviene prima dei controlli sullo stato attuale del conto."""
        # Contiene il risultato della prima richiesta, che deve creare la scrittura. Espressione: `record_simple(self.service, self.acc, 'CASH', 'SALES', 500, idempotency_key='k1')`.
        first = record_simple(self.service, self.acc, "CASH", "SALES", 500, idempotency_key="k1")
        # Chiede al servizio di stornare la scrittura `first.transaction.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
        self.service.reverse_transaction(first.transaction.id)
        # Chiama `self.service.deactivate_account` passando `self.acc['CASH'].id`: chiede al servizio di disattivare il conto; l’operazione è consentita soltanto se il saldo è zero.
        self.service.deactivate_account(self.acc["CASH"].id)
        # Contiene il risultato del secondo invio con la stessa chiave: deve riferirsi alla scrittura già esistente. Espressione: `record_simple(self.service, self.acc, 'CASH', 'SALES', 500, idempotency_key='k1')`.
        replay = record_simple(self.service, self.acc, "CASH", "SALES", 500, idempotency_key="k1")
        # Verifica che il risultato sia False: `replay.created`. Il test fallisce se l’espressione è vera.
        self.assertFalse(replay.created)

    # Prova chiave vuota, troppo lunga e contenente un carattere di controllo come il ritorno a capo. Ogni chiave deve essere rifiutata prima del salvataggio.
    def test_invalid_keys_are_rejected(self):
        """Prova chiave vuota, troppo lunga e contenente un carattere di controllo come il ritorno a capo. Ogni chiave deve essere rifiutata prima del salvataggio."""
        # Esamina uno alla volta gli elementi di `['', 'x' * 129, 'line\nbreak']`. A ogni iterazione `key` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for key in ["", "x" * 129, "line\nbreak"]:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(key=key), self.assertRaises(ValidationError):
                # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, self.acc, 'CASH', 'SALES'`.
                record_simple(self.service, self.acc, "CASH", "SALES", 500, idempotency_key=key)


# Raggruppa le prove degli storni. Controlla che lo storno crei una nuova scrittura con importi opposti, lasci intatta quella originale e rifiuti doppio storno, date non ammesse e riferimenti a conti inattivi.
class ReversalTest(unittest.TestCase):
    """Raggruppa le prove degli storni. Controlla che lo storno crei una nuova scrittura con importi opposti, lasci intatta quella originale e rifiuti doppio storno, date non ammesse e riferimenti a conti inattivi."""
    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Crea l’istanza del servizio applicativo che verrà usata da questo scenario. Espressione: `make_service()`.
        self.service = make_service()
        # Crea nel servizio i sei conti del piano dei conti di prova e restituisce il dizionario che li indicizza per codice. Il risultato viene assegnato a `self.acc` per essere usato nei passaggi successivi.
        self.acc = seed_chart(self.service)
        # Valuta l’espressione `record_simple(self.service, self.acc, 'RENT', 'BANK', 80000, day=date(2026, 9, 1), description='September rent').transaction` e assegna il risultato a `self.original`: valuta l’espressione `record_simple(self.service, self.acc, 'RENT', 'BANK', 80000, day=date(2026, 9, 1), description='September rent').transaction` e ne memorizza il risultato in `self.original` per il controllo o l’operazione successiva.
        self.original = record_simple(
            # Testo letterale `RENT` usato come valore di questo parametro o elemento.
            self.service, self.acc, "RENT", "BANK", 80000, day=date(2026, 9, 1), description="September rent"
        ).transaction

    # Storna una scrittura e verifica che il nuovo record punti all’originale, abbia i movimenti opposti e riporti a zero i saldi dei conti coinvolti. Controlla anche che il bilancio generale resti in quadratura.
    def test_reversal_cancels_the_original(self):
        """Storna una scrittura e verifica che il nuovo record punti all’originale, abbia i movimenti opposti e riporti a zero i saldi dei conti coinvolti. Controlla anche che il bilancio generale resti in quadratura."""
        # Contiene la nuova scrittura di storno restituita dal servizio; l’oggetto originale rimane separato e invariato. Espressione: `self.service.reverse_transaction(self.original.id)`.
        reversal = self.service.reverse_transaction(self.original.id)
        # Confronta il risultato effettivo con quello atteso: `reversal.reverses, self.original.id`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(reversal.reverses, self.original.id)
        # Confronta il risultato effettivo con quello atteso: `reversal.date, TODAY`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(reversal.date, TODAY)
        # Confronta il risultato effettivo con quello atteso: `reversal.description, 'Reversal: September rent'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(reversal.description, "Reversal: September rent")
        # Esamina uno alla volta gli elementi di `('RENT', 'BANK')`. A ogni iterazione `code` rappresenta un codice del piano dei conti; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for code in ("RENT", "BANK"):
            # Confronta il risultato effettivo con quello atteso: `self.service.get_balance(self.acc[code].id).balance, 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(self.service.get_balance(self.acc[code].id).balance, 0)
        # Verifica che il risultato sia True: `self.service.get_trial_balance().balanced`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(self.service.get_trial_balance().balanced)

    # Registra uno storno e poi recupera la Transaction originaria. Verifica che sia identica a prima e che il repository contenga due scritture distinte: originale e storno.
    def test_original_is_untouched(self):  # T6 immutability
        """Registra uno storno e poi recupera la Transaction originaria. Verifica che sia identica a prima e che il repository contenga due scritture distinte: originale e storno."""
        # Chiede al servizio di stornare la scrittura `self.original.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
        self.service.reverse_transaction(self.original.id)
        # Confronta il risultato effettivo con quello atteso: `self.service.get_transaction(self.original.id), self.original`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.get_transaction(self.original.id), self.original)
        # Confronta il risultato effettivo con quello atteso: `len(self.service.list_transactions()), 2`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.service.list_transactions()), 2)

    # Invia uno storno con data e descrizione personalizzate. Il nuovo record deve conservare proprio i valori ricevuti e non quelli predefiniti dal servizio.
    def test_custom_date_and_description(self):
        """Invia uno storno con data e descrizione personalizzate. Il nuovo record deve conservare proprio i valori ricevuti e non quelli predefiniti dal servizio."""
        # Contiene la nuova scrittura di storno restituita dal servizio; l’oggetto originale rimane separato e invariato. Espressione: `self.service.reverse_transaction(self.original.id, on=date(2026, 9, 15), description='Booked twice')`.
        reversal = self.service.reverse_transaction(
            # Parametro `on`: Valore assegnato al parametro `on` della chiamata.
            self.original.id, on=date(2026, 9, 15), description="Booked twice"
        )
        # Confronta il risultato effettivo con quello atteso: `(reversal.date, reversal.description), (date(2026, 9, 15), 'Booked twice')`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((reversal.date, reversal.description), (date(2026, 9, 15), "Booked twice"))

    # Esegue uno storno e poi tenta di stornare nuovamente lo stesso originale. Il secondo tentativo deve produrre ConflictError perché ogni scrittura può essere stornata una sola volta.
    def test_cannot_reverse_twice(self):  # R2
        """Esegue uno storno e poi tenta di stornare nuovamente lo stesso originale. Il secondo tentativo deve produrre ConflictError perché ogni scrittura può essere stornata una sola volta."""
        # Chiede al servizio di stornare la scrittura `self.original.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
        self.service.reverse_transaction(self.original.id)
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Chiede al servizio di stornare la scrittura `self.original.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
            self.service.reverse_transaction(self.original.id)

    # Crea uno storno e prova a stornare a sua volta la scrittura compensativa. Il servizio deve impedire questa operazione per evitare catene di storni.
    def test_cannot_reverse_a_reversal(self):  # R1
        """Crea uno storno e prova a stornare a sua volta la scrittura compensativa. Il servizio deve impedire questa operazione per evitare catene di storni."""
        # Contiene la nuova scrittura di storno restituita dal servizio; l’oggetto originale rimane separato e invariato. Espressione: `self.service.reverse_transaction(self.original.id)`.
        reversal = self.service.reverse_transaction(self.original.id)
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Chiede al servizio di stornare la scrittura `reversal.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
            self.service.reverse_transaction(reversal.id)

    # Fornisce allo storno una data anteriore a quella dell’operazione originale. Il servizio deve rifiutare la cronologia impossibile con ValidationError.
    def test_reversal_cannot_precede_original(self):  # R3
        """Fornisce allo storno una data anteriore a quella dell’operazione originale. Il servizio deve rifiutare la cronologia impossibile con ValidationError."""
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiede al servizio di stornare la scrittura `self.original.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
            self.service.reverse_transaction(self.original.id, on=date(2026, 8, 31))

    # Prova a creare uno storno con data successiva a oggi, secondo il clock del test. La data futura deve essere rifiutata anche per gli storni.
    def test_reversal_cannot_be_in_the_future(self):
        """Prova a creare uno storno con data successiva a oggi, secondo il clock del test. La data futura deve essere rifiutata anche per gli storni."""
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiede al servizio di stornare la scrittura `self.original.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
            self.service.reverse_transaction(self.original.id, on=date(2026, 12, 1))

    # Crea una descrizione originale molto lunga e chiede lo storno senza descrizione personalizzata. Verifica che la descrizione generata venga limitata alla lunghezza massima consentita.
    def test_long_descriptions_are_truncated(self):
        """Crea una descrizione originale molto lunga e chiede lo storno senza descrizione personalizzata. Verifica che la descrizione generata venga limitata alla lunghezza massima consentita."""
        # Valuta l’espressione `record_simple(self.service, self.acc, 'CASH', 'SALES', 100, description='d' * 200).transaction` e assegna il risultato a `long_tx`: valuta l’espressione `record_simple(self.service, self.acc, 'CASH', 'SALES', 100, description='d' * 200).transaction` e ne memorizza il risultato in `long_tx` per il controllo o l’operazione successiva.
        long_tx = record_simple(
            # Testo letterale `CASH` usato come valore di questo parametro o elemento.
            self.service, self.acc, "CASH", "SALES", 100, description="d" * 200
        ).transaction
        # Confronta il risultato effettivo con quello atteso: `len(self.service.reverse_transaction(long_tx.id).description), 200`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.service.reverse_transaction(long_tx.id).description), 200)

    # Chiede di stornare un identificativo di scrittura inesistente. Il servizio deve sollevare NotFoundError e non deve creare alcun record.
    def test_unknown_transaction(self):
        """Chiede di stornare un identificativo di scrittura inesistente. Il servizio deve sollevare NotFoundError e non deve creare alcun record."""
        # Il test apre un contesto che si aspetta l’eccezione `NotFoundError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(NotFoundError):
            # Chiede al servizio di stornare la scrittura `'missing'`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
            self.service.reverse_transaction("missing")

    # Storna e azzera il saldo, disattiva il conto coinvolto e prova a creare un ulteriore storno che lo userebbe. Il servizio deve bloccare l’operazione perché il conto è inattivo.
    def test_cannot_reverse_into_an_inactive_account(self):  # R4
        """Storna e azzera il saldo, disattiva il conto coinvolto e prova a creare un ulteriore storno che lo userebbe. Il servizio deve bloccare l’operazione perché il conto è inattivo."""
        # Valuta l’espressione `record_simple(self.service, self.acc, 'CASH', 'CAPITAL', 100).transaction` e assegna il risultato a `tx`: valuta l’espressione `record_simple(self.service, self.acc, 'CASH', 'CAPITAL', 100).transaction` e ne memorizza il risultato in `tx` per il controllo o l’operazione successiva.
        tx = record_simple(self.service, self.acc, "CASH", "CAPITAL", 100).transaction
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, self.acc, 'CAPITAL', 'CASH'`.
        record_simple(self.service, self.acc, "CAPITAL", "CASH", 100)  # Dopo questa registrazione il saldo della Cassa torna a zero.
        # Chiama `self.service.deactivate_account` passando `self.acc['CASH'].id`: chiede al servizio di disattivare il conto; l’operazione è consentita soltanto se il saldo è zero.
        self.service.deactivate_account(self.acc["CASH"].id)
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Chiede al servizio di stornare la scrittura `tx.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
            self.service.reverse_transaction(tx.id)


# Raggruppa le prove della consultazione delle scritture. Verifica ordinamento cronologico, filtri per conto e intervallo temporale, paginazione con limit/offset e rifiuto dei parametri non validi.
class ListTransactionsTest(unittest.TestCase):
    """Raggruppa le prove della consultazione delle scritture. Verifica ordinamento cronologico, filtri per conto e intervallo temporale, paginazione con limit/offset e rifiuto dei parametri non validi."""
    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Crea l’istanza del servizio applicativo che verrà usata da questo scenario. Espressione: `make_service()`.
        self.service = make_service()
        # Crea nel servizio i sei conti del piano dei conti di prova e restituisce il dizionario che li indicizza per codice. Il risultato viene assegnato a `self.acc` per essere usato nei passaggi successivi.
        self.acc = seed_chart(self.service)
        # Esamina uno alla volta gli elementi di `[(date(2026, 9, 3), 100), (date(2026, 9, 1), 200), (date(2026, 9, 2), 300)]`. A ogni iterazione `(day, amount)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for day, amount in [(date(2026, 9, 3), 100), (date(2026, 9, 1), 200), (date(2026, 9, 2), 300)]:
            # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, self.acc, 'CASH', 'SALES'`.
            record_simple(self.service, self.acc, "CASH", "SALES", amount, day=day)
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, self.acc, 'RENT', 'BANK'`.
        record_simple(self.service, self.acc, "RENT", "BANK", 50, day=date(2026, 9, 2))

    # Registra scritture in ordine temporale non ordinato e verifica che l’elenco venga presentato in ordine crescente di data.
    def test_ordered_by_date(self):
        """Registra scritture in ordine temporale non ordinato e verifica che l’elenco venga presentato in ordine crescente di data."""
        # Contiene le date delle scritture restituite, usate per verificare l’ordinamento cronologico. Espressione: `[t.date for t in self.service.list_transactions()]`.
        dates = [t.date for t in self.service.list_transactions()]
        # Confronta il risultato effettivo con quello atteso: `dates, sorted(dates)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(dates, sorted(dates))

    # Crea più scritture e applica filtri per conto, data iniziale e finale, anche combinati. Verifica che gli estremi dell’intervallo siano inclusi e che compaiano soltanto le scritture corrispondenti.
    def test_filters(self):
        """Crea più scritture e applica filtri per conto, data iniziale e finale, anche combinati. Verifica che gli estremi dell’intervallo siano inclusi e che compaiano soltanto le scritture corrispondenti."""
        # Confronta il risultato effettivo con quello atteso: `len(self.service.list_transactions(account_id=self.acc['CASH'].id)), 3`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.service.list_transactions(account_id=self.acc["CASH"].id)), 3)
        # Confronta il risultato effettivo con quello atteso: `len(self.service.list_transactions(date_from=date(2026, 9, 2))), 3`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.service.list_transactions(date_from=date(2026, 9, 2))), 3)
        # Confronta il risultato effettivo con quello atteso: `len(self.service.list_transactions(date_to=date(2026, 9, 2))), 3`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.service.list_transactions(date_to=date(2026, 9, 2))), 3)
        # Confronta il risultato effettivo con quello atteso: `len(self.service.list_transactions(date_from=date(2026, 9, 2), date_to=date(2026, 9, 2))), 2`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(
            # Argomento calcolato tramite `len`: il risultato viene passato alla chiamata esterna.
            len(self.service.list_transactions(date_from=date(2026, 9, 2), date_to=date(2026, 9, 2))), 2
        )

    # Confronta la lista completa con due richieste paginate: la prima restituisce i primi due risultati, la seconda usa offset=2 per ottenere i successivi. Verifica che le pagine non si sovrappongano.
    def test_pagination(self):
        """Confronta la lista completa con due richieste paginate: la prima restituisce i primi due risultati, la seconda usa offset=2 per ottenere i successivi. Verifica che le pagine non si sovrappongano."""
        # Valuta l’espressione `self.service.list_transactions()` e assegna il risultato a `everything`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        everything = self.service.list_transactions()
        # Confronta il risultato effettivo con quello atteso: `self.service.list_transactions(limit=2), everything[:2]`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.list_transactions(limit=2), everything[:2])
        # Confronta il risultato effettivo con quello atteso: `self.service.list_transactions(limit=2, offset=2), everything[2:]`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.list_transactions(limit=2, offset=2), everything[2:])

    # Passa limite nullo/negativo/troppo grande, offset negativo e intervallo date invertito. Il servizio deve rifiutare i parametri prima della query.
    def test_invalid_parameters(self):
        """Passa limite nullo/negativo/troppo grande, offset negativo e intervallo date invertito. Il servizio deve rifiutare i parametri prima della query."""
        # Esamina uno alla volta gli elementi di `[dict(limit=0), dict(limit=201), dict(offset=-1), dict(date_from=date(2026, 9, 3), date_to=date(2026, 9, 1))]`. A ogni iterazione `kwargs` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for kwargs in [
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(limit=0),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(limit=201),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(offset=-1),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(date_from=date(2026, 9, 3), date_to=date(2026, 9, 1)),
        ]:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(kwargs=kwargs), self.assertRaises(ValidationError):
                # Chiama `self.service.list_transactions` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                self.service.list_transactions(**kwargs)

    # Filtra le scritture usando l’ID di un conto che non esiste. Il servizio deve segnalare NotFoundError invece di confondere un filtro non valido con una lista vuota.
    def test_unknown_account_filter(self):
        """Filtra le scritture usando l’ID di un conto che non esiste. Il servizio deve segnalare NotFoundError invece di confondere un filtro non valido con una lista vuota."""
        # Il test apre un contesto che si aspetta l’eccezione `NotFoundError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(NotFoundError):
            # Chiama `self.service.list_transactions` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            self.service.list_transactions(account_id="ghost")
