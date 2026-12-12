"""Modulo di test unitari. Isola un componente del progetto e controlla i suoi risultati usando input controllati. Le spiegazioni dei singoli test descrivono scenario, operazioni e controlli attesi."""
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest

# Importa `ConflictError, NotFoundError, ValidationError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import ConflictError, NotFoundError, ValidationError
# Importa `AccountType` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import AccountType

# Importa `make_service, record_simple, seed_chart` dal modulo `tests.helpers`: rende disponibili `make_service, record_simple, seed_chart` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.helpers import make_service, record_simple, seed_chart


# Raggruppa le prove sulle operazioni dei conti: creazione con tipo corretto, rifiuto di codici duplicati, ricerca di ID inesistenti e disattivazione. I casi verificano in particolare che un conto possa essere disattivato soltanto quando il suo saldo è zero.
class AccountServiceTest(unittest.TestCase):
    """Raggruppa le prove sulle operazioni dei conti: creazione con tipo corretto, rifiuto di codici duplicati, ricerca di ID inesistenti e disattivazione. I casi verificano in particolare che un conto possa essere disattivato soltanto quando il suo saldo è zero."""
    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Crea l’istanza del servizio applicativo che verrà usata da questo scenario. Espressione: `make_service()`.
        self.service = make_service()

    # Crea un conto Cassa tramite servizio e recupera il conto usando l’ID restituito. Verifica che l’oggetto letto conservi codice, nome e categoria impostati.
    def test_create_and_get_account(self):
        """Crea un conto Cassa tramite servizio e recupera il conto usando l’ID restituito. Verifica che l’oggetto letto conservi codice, nome e categoria impostati."""
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `self.service.create_account('CASH', 'Cash', AccountType.ASSET)`.
        account = self.service.create_account("CASH", "Cash", AccountType.ASSET)
        # Confronta il risultato effettivo con quello atteso: `self.service.get_account(account.id), account`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.get_account(account.id), account)

    # Passa il tipo del conto come stringa "income" e controlla che il servizio lo trasformi nell’enum AccountType.INCOME.
    def test_type_can_be_given_as_string(self):
        """Passa il tipo del conto come stringa "income" e controlla che il servizio lo trasformi nell’enum AccountType.INCOME."""
        # Confronta il risultato effettivo con quello atteso: `self.service.create_account('SALES', 'Sales', 'income').type, AccountType.INCOME`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.service.create_account("SALES", "Sales", "income").type, AccountType.INCOME)

    # Chiede la creazione di un conto usando una categoria non presente nell’enum. Il servizio deve trasformare il fallimento di conversione in ValidationError.
    def test_invalid_type_string_is_rejected(self):
        """Chiede la creazione di un conto usando una categoria non presente nell’enum. Il servizio deve trasformare il fallimento di conversione in ValidationError."""
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiede a LedgerService di creare un nuovo conto con i dati `'X', 'X', 'bogus'`. Il servizio costruisce l’entità, ne valida i campi e la passa al repository.
            self.service.create_account("X", "X", "bogus")

    # Crea due conti con lo stesso codice ma dati diversi. Il secondo inserimento deve produrre ConflictError perché il codice è univoco nel piano dei conti.
    def test_duplicate_code_is_a_conflict(self):  # A1
        """Crea due conti con lo stesso codice ma dati diversi. Il secondo inserimento deve produrre ConflictError perché il codice è univoco nel piano dei conti."""
        # Chiede a LedgerService di creare un nuovo conto con i dati `'CASH', 'Cash', 'asset'`. Il servizio costruisce l’entità, ne valida i campi e la passa al repository.
        self.service.create_account("CASH", "Cash", "asset")
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Chiede a LedgerService di creare un nuovo conto con i dati `'CASH', 'Another cash', 'asset'`. Il servizio costruisce l’entità, ne valida i campi e la passa al repository.
            self.service.create_account("CASH", "Another cash", "asset")

    # Richiede un identificativo che non è mai stato creato. Il servizio deve trasformare l’assenza del repository in NotFoundError.
    def test_unknown_account_is_not_found(self):
        """Richiede un identificativo che non è mai stato creato. Il servizio deve trasformare l’assenza del repository in NotFoundError."""
        # Il test apre un contesto che si aspetta l’eccezione `NotFoundError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(NotFoundError):
            # Chiama `self.service.get_account` passando `'missing'`: recupera un conto tramite identificativo; il servizio trasforma l’eventuale risultato assente in NotFoundError.
            self.service.get_account("missing")

    # Crea il piano dei conti di esempio e controlla che l’elenco sia ordinato per codice e contenga tutti i conti previsti.
    def test_accounts_are_listed_by_code(self):
        """Crea il piano dei conti di esempio e controlla che l’elenco sia ordinato per codice e contenga tutti i conti previsti."""
        # Crea nel servizio il piano dei conti di prova e restituisce gli Account indicizzati per codice: `self.service`.
        seed_chart(self.service)
        # Contiene i codici dei conti restituiti dal servizio, così il test può confrontarne l’ordine e il numero. Espressione: `[a.code for a in self.service.list_accounts()]`.
        codes = [a.code for a in self.service.list_accounts()]
        # Confronta il risultato effettivo con quello atteso: `codes, sorted(codes)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(codes, sorted(codes))
        # Confronta il risultato effettivo con quello atteso: `len(codes), 6`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(codes), 6)

    # Disattiva un conto privo di movimenti e poi lo recupera. Verifica che il risultato e il dato persistito indichino active=False.
    def test_deactivate_empty_account(self):  # A3
        """Disattiva un conto privo di movimenti e poi lo recupera. Verifica che il risultato e il dato persistito indichino active=False."""
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `self.service.create_account('OLD', 'Old', 'asset')`.
        account = self.service.create_account("OLD", "Old", "asset")
        # Verifica che il risultato sia False: `self.service.deactivate_account(account.id).active`. Il test fallisce se l’espressione è vera.
        self.assertFalse(self.service.deactivate_account(account.id).active)
        # Verifica che il risultato sia False: `self.service.get_account(account.id).active`. Il test fallisce se l’espressione è vera.
        self.assertFalse(self.service.get_account(account.id).active)

    # Disattiva una prima volta un conto vuoto e ripete la stessa operazione. La seconda chiamata deve restituire il conto già inattivo senza creare errori o modifiche aggiuntive.
    def test_deactivate_is_idempotent(self):
        """Disattiva una prima volta un conto vuoto e ripete la stessa operazione. La seconda chiamata deve restituire il conto già inattivo senza creare errori o modifiche aggiuntive."""
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `self.service.create_account('OLD', 'Old', 'asset')`.
        account = self.service.create_account("OLD", "Old", "asset")
        # Chiama `self.service.deactivate_account` passando `account.id`: chiede al servizio di disattivare il conto; l’operazione è consentita soltanto se il saldo è zero.
        self.service.deactivate_account(account.id)
        # Verifica che il risultato sia False: `self.service.deactivate_account(account.id).active`. Il test fallisce se l’espressione è vera.
        self.assertFalse(self.service.deactivate_account(account.id).active)

    # Registra un movimento che lascia saldo diverso da zero sul conto e tenta di disattivarlo. Il servizio deve sollevare ConflictError perché un conto con saldo non può essere chiuso.
    def test_cannot_deactivate_account_with_balance(self):  # A3
        """Registra un movimento che lascia saldo diverso da zero sul conto e tenta di disattivarlo. Il servizio deve sollevare ConflictError perché un conto con saldo non può essere chiuso."""
        # Contiene i conti di prova indicizzati per codice, in modo che lo scenario possa costruire movimenti senza cercare gli ID manualmente. Espressione: `seed_chart(self.service)`.
        accounts = seed_chart(self.service)
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `self.service, accounts, 'CASH', 'CAPITAL'`.
        record_simple(self.service, accounts, "CASH", "CAPITAL", 1000)
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Chiama `self.service.deactivate_account` passando `accounts['CASH'].id`: chiede al servizio di disattivare il conto; l’operazione è consentita soltanto se il saldo è zero.
            self.service.deactivate_account(accounts["CASH"].id)

    # Registra un movimento e poi uno storno che riporta il saldo a zero. Solo dopo questa compensazione la disattivazione deve riuscire.
    def test_can_deactivate_after_balance_returns_to_zero(self):
        """Registra un movimento e poi uno storno che riporta il saldo a zero. Solo dopo questa compensazione la disattivazione deve riuscire."""
        # Contiene i conti di prova indicizzati per codice, in modo che lo scenario possa costruire movimenti senza cercare gli ID manualmente. Espressione: `seed_chart(self.service)`.
        accounts = seed_chart(self.service)
        # Valuta l’espressione `record_simple(self.service, accounts, 'CASH', 'CAPITAL', 1000).transaction` e assegna il risultato a `tx`: valuta l’espressione `record_simple(self.service, accounts, 'CASH', 'CAPITAL', 1000).transaction` e ne memorizza il risultato in `tx` per il controllo o l’operazione successiva.
        tx = record_simple(self.service, accounts, "CASH", "CAPITAL", 1000).transaction
        # Chiede al servizio di stornare la scrittura `tx.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
        self.service.reverse_transaction(tx.id)
        # Verifica che il risultato sia False: `self.service.deactivate_account(accounts['CASH'].id).active`. Il test fallisce se l’espressione è vera.
        self.assertFalse(self.service.deactivate_account(accounts["CASH"].id).active)

    # Tenta di disattivare un ID che non corrisponde ad alcun conto. Il servizio deve rispondere con NotFoundError.
    def test_deactivate_unknown_account(self):
        """Tenta di disattivare un ID che non corrisponde ad alcun conto. Il servizio deve rispondere con NotFoundError."""
        # Il test apre un contesto che si aspetta l’eccezione `NotFoundError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(NotFoundError):
            # Chiama `self.service.deactivate_account` passando `'missing'`: chiede al servizio di disattivare il conto; l’operazione è consentita soltanto se il saldo è zero.
            self.service.deactivate_account("missing")
