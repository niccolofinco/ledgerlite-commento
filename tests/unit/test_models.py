"""Modulo di test unitari. Isola un componente del progetto e controlla i suoi risultati usando input controllati. Le spiegazioni dei singoli test descrivono scenario, operazioni e controlli attesi."""
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest
# Importa `date, datetime, timezone` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date, datetime, timezone

# Importa `ValidationError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import ValidationError
# Importa `Account, AccountType, Posting, Side, Transaction` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import Account, AccountType, Posting, Side, Transaction
# Importa `MAX_AMOUNT` dal modulo `ledgerlite.domain.money`: rende disponibile la conversione degli importi in centesimi e il relativo limite massimo.
from ledgerlite.domain.money import MAX_AMOUNT

# Valuta l’espressione `datetime(2026, 10, 5, tzinfo=timezone.utc)` e assegna il risultato a `NOW`: valuta l’espressione `datetime(2026, 10, 5, tzinfo=timezone.utc)` e ne memorizza il risultato in `NOW` per il controllo o l’operazione successiva.
NOW = datetime(2026, 10, 5, tzinfo=timezone.utc)


# Funzione di supporto che prepara una Transaction valida per gli altri casi: usa un ID, una data, una descrizione e due movimenti opposti predefiniti. I parametri ricevuti possono sostituire i campi per costruire velocemente una scrittura specifica, anche non valida.
def make_tx(postings=None, **overrides):
    """Funzione di supporto che prepara una Transaction valida per gli altri casi: usa un ID, una data, una descrizione e due movimenti opposti predefiniti. I parametri ricevuti possono sostituire i campi per costruire velocemente una scrittura specifica, anche non valida."""
    # Valuta l’espressione `dict(id='t1', date=date(2026, 10, 1), description='Sale', postings=postings if postings is not None else (Posting('a', 500), Posting('b', -500)), created_at=NOW)` e assegna il risultato a `values`: sceglie il valore a sinistra di `else` quando la condizione è vera, altrimenti usa il valore a destra.
    values = dict(
        # Parametro `id`: Identificativo univoco da assegnare all’oggetto.
        id="t1",
        # Parametro `date`: Data contabile dell’operazione.
        date=date(2026, 10, 1),
        # Parametro `description`: Descrizione testuale che permette di riconoscere l’operazione.
        description="Sale",
        # Parametro `postings`: Elenco dei movimenti che compongono la scrittura; la somma con segno deve essere zero.
        postings=postings if postings is not None else (Posting("a", 500), Posting("b", -500)),
        # Parametro `created_at`: Istante di creazione usato per registrare quando la scrittura è stata inserita.
        created_at=NOW,
    )
    # Unisce al dizionario `values` le coppie chiave/valore contenute in `overrides`; le chiavi già presenti vengono aggiornate.
    values.update(overrides)
    # Termina la funzione e restituisce `Transaction(**values)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return Transaction(**values)


# Verifica che ogni categoria di conto abbia il lato normale previsto e che un saldo interno con segno venga mostrato positivo sul lato naturale della categoria.
class AccountTypeTest(unittest.TestCase):
    """Verifica che ogni categoria di conto abbia il lato normale previsto e che un saldo interno con segno venga mostrato positivo sul lato naturale della categoria."""
    # Confronta i cinque tipi di conto con il loro lato normale atteso: attività e costi devono crescere in Dare; passività, patrimonio netto e ricavi in Avere. Il ciclo controlla ogni associazione e individua eventuali classificazioni errate.
    def test_normal_sides(self):
        """Confronta i cinque tipi di conto con il loro lato normale atteso: attività e costi devono crescere in Dare; passività, patrimonio netto e ricavi in Avere. Il ciclo controlla ogni associazione e individua eventuali classificazioni errate."""
        # Contiene il risultato corretto definito dal test e confrontato con quello effettivo. Espressione: `{AccountType.ASSET: Side.DEBIT, AccountType.EXPENSE: Side.DEBIT, AccountType.LIABILITY: Side.CREDIT, AccountType.EQUITY: Side.CREDIT, AccountType.INCOME: Side.CREDIT}`.
        expected = {
            # Usa il valore `AccountType` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            AccountType.ASSET: Side.DEBIT,
            # Usa il valore `AccountType` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            AccountType.EXPENSE: Side.DEBIT,
            # Usa il valore `AccountType` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            AccountType.LIABILITY: Side.CREDIT,
            # Usa il valore `AccountType` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            AccountType.EQUITY: Side.CREDIT,
            # Usa il valore `AccountType` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            AccountType.INCOME: Side.CREDIT,
        }
        # Esamina uno alla volta gli elementi di `expected.items()`. A ogni iterazione `(kind, side)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for kind, side in expected.items():
            # Entra nel contesto `self.subTest(kind=kind)` e ne applica le regole di ingresso/uscita. Il contesto gestisce automaticamente la risorsa anche se il blocco termina con un’eccezione.
            with self.subTest(kind=kind):
                # Confronta il risultato effettivo con quello atteso: `kind.normal_side, side`. Se i due valori differiscono, il test fallisce e mostra la differenza.
                self.assertEqual(kind.normal_side, side)

    # Usa saldi con segno su categorie diverse e verifica che natural_balance li mostri come valori positivi sul lato normale corretto. Controlla in particolare che il saldo interno negativo di un conto Avere diventi positivo nel report.
    def test_natural_balance(self):
        """Usa saldi con segno su categorie diverse e verifica che natural_balance li mostri come valori positivi sul lato normale corretto. Controlla in particolare che il saldo interno negativo di un conto Avere diventi positivo nel report."""
        # Confronta il risultato effettivo con quello atteso: `AccountType.ASSET.natural_balance(700), 700`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(AccountType.ASSET.natural_balance(700), 700)
        # Confronta il risultato effettivo con quello atteso: `AccountType.LIABILITY.natural_balance(-700), 700`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(AccountType.LIABILITY.natural_balance(-700), 700)
        # Confronta il risultato effettivo con quello atteso: `AccountType.INCOME.natural_balance(300), -300`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(AccountType.INCOME.natural_balance(300), -300)


# Verifica il costruttore dell’entità Account: normalizzazione del nome, formato del codice, tipo ammesso, stato iniziale e creazione di una copia disattivata senza modificare l’originale.
class AccountTest(unittest.TestCase):
    """Verifica il costruttore dell’entità Account: normalizzazione del nome, formato del codice, tipo ammesso, stato iniziale e creazione di una copia disattivata senza modificare l’originale."""
    # Costruisce un conto con spazi prima e dopo il nome. Controlla che il modello elimini gli spazi superflui, mantenga il conto attivo e ricavi il lato normale dalla categoria.
    def test_valid_account_strips_name(self):
        """Costruisce un conto con spazi prima e dopo il nome. Controlla che il modello elimini gli spazi superflui, mantenga il conto attivo e ricavi il lato normale dalla categoria."""
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `Account('1', 'CASH-01', '  Petty cash ', AccountType.ASSET)`.
        account = Account("1", "CASH-01", "  Petty cash ", AccountType.ASSET)
        # Confronta il risultato effettivo con quello atteso: `account.name, 'Petty cash'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(account.name, "Petty cash")
        # Verifica che il risultato sia True: `account.active`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(account.active)
        # Confronta il risultato effettivo con quello atteso: `account.normal_side, Side.DEBIT`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(account.normal_side, Side.DEBIT)

    # Tenta di creare Account con ID vuoto o nullo, codice malformato o troppo lungo, nome vuoto o eccessivo e tipo non valido. Per ciascun caso deve essere sollevata ValidationError, così un conto scorretto non entra nel dominio.
    def test_invalid_fields(self):
        """Tenta di creare Account con ID vuoto o nullo, codice malformato o troppo lungo, nome vuoto o eccessivo e tipo non valido. Per ciascun caso deve essere sollevata ValidationError, così un conto scorretto non entra nel dominio."""
        # Valuta l’espressione `[dict(id=''), dict(id=None), dict(code='cash'), dict(code=''), dict(code='A' * 21), dict(code='-A'), dict(code=None), dict(name='   '), dict(name=None), dict(name='x' * 101), dict(type='asset')]` e assegna il risultato a `invalid`: valuta l’espressione `[dict(id=''), dict(id=None), dict(code='cash'), dict(code=''), dict(code='A' * 21), dict(code='-A'), dict(code=None), dict(name='   '), dict(name=None), dict(name='x' * 101), dict(type='asset')]` e ne memorizza il risultato in `invalid` per il controllo o l’operazione successiva.
        invalid = [
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(id=""),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(id=None),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(code="cash"),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(code=""),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(code="A" * 21),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(code="-A"),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(code=None),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(name="   "),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(name=None),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(name="x" * 101),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(type="asset"),
        ]
        # Esamina uno alla volta gli elementi di `invalid`. A ogni iterazione `override` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for override in invalid:
            # Calcola il risultato: calcola il valore dell’espressione indicata. Memorizza il valore in `values`.
            values = dict(id="1", code="CASH", name="Cash", type=AccountType.ASSET) | override
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(override=override), self.assertRaises(ValidationError):
                # Chiama `Account` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                Account(**values)

    # Disattiva un conto e confronta la copia restituita con l’istanza iniziale. La copia deve avere active=False mentre l’originale deve restare active=True, dimostrando che l’oggetto non viene modificato sul posto.
    def test_deactivated_returns_new_inactive_copy(self):
        """Disattiva un conto e confronta la copia restituita con l’istanza iniziale. La copia deve avere active=False mentre l’originale deve restare active=True, dimostrando che l’oggetto non viene modificato sul posto."""
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `Account('1', 'CASH', 'Cash', AccountType.ASSET)`.
        account = Account("1", "CASH", "Cash", AccountType.ASSET)
        # Crea una nuova copia del conto con active=False; l’oggetto originale resta invariato perché Account è immutabile.
        closed = account.deactivated()
        # Verifica che il risultato sia False: `closed.active`. Il test fallisce se l’espressione è vera.
        self.assertFalse(closed.active)
        # Verifica che il risultato sia True: `account.active`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(account.active)


# Verifica la rappresentazione dei singoli movimenti: segno Dare/Avere, importo intero positivo in ingresso, divieto di zero e inversione del segno quando si prepara uno storno.
class PostingTest(unittest.TestCase):
    """Verifica la rappresentazione dei singoli movimenti: segno Dare/Avere, importo intero positivo in ingresso, divieto di zero e inversione del segno quando si prepara uno storno."""
    # Crea un Posting con importo positivo e uno negativo. Verifica che la proprietà side interpreti il primo come Dare e il secondo come Avere.
    def test_side_follows_sign(self):
        """Crea un Posting con importo positivo e uno negativo. Verifica che la proprietà side interpreti il primo come Dare e il secondo come Avere."""
        # Confronta il risultato effettivo con quello atteso: `Posting('a', 10).side, Side.DEBIT`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(Posting("a", 10).side, Side.DEBIT)
        # Confronta il risultato effettivo con quello atteso: `Posting('a', -10).side, Side.CREDIT`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(Posting("a", -10).side, Side.CREDIT)

    # Usa from_side con importi positivi sul lato Dare e Avere. Controlla che il modello memorizzi il Dare con segno positivo e l’Avere con segno negativo, pur ricevendo importi positivi in ingresso.
    def test_from_side(self):
        """Usa from_side con importi positivi sul lato Dare e Avere. Controlla che il modello memorizzi il Dare con segno positivo e l’Avere con segno negativo, pur ricevendo importi positivi in ingresso."""
        # Confronta il risultato effettivo con quello atteso: `Posting.from_side('a', Side.DEBIT, 10).amount, 10`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(Posting.from_side("a", Side.DEBIT, 10).amount, 10)
        # Confronta il risultato effettivo con quello atteso: `Posting.from_side('a', Side.CREDIT, 10).amount, -10`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(Posting.from_side("a", Side.CREDIT, 10).amount, -10)

    # Fornisce al costruttore valori non ammessi: zero, negativo, float, booleano, stringa e None. Tutti devono essere respinti perché il metodo accetta soltanto un importo intero strettamente positivo.
    def test_from_side_requires_positive_integer(self):
        """Fornisce al costruttore valori non ammessi: zero, negativo, float, booleano, stringa e None. Tutti devono essere respinti perché il metodo accetta soltanto un importo intero strettamente positivo."""
        # Esamina uno alla volta gli elementi di `[0, -1, 1.5, True, '5', None]`. A ogni iterazione `amount` rappresenta un importo generato per il caso di test; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for amount in [0, -1, 1.5, True, "5", None]:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(amount=amount), self.assertRaises(ValidationError):
                # Chiama `Posting.from_side` con gli argomenti `'a', Side.DEBIT, amount`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                Posting.from_side("a", Side.DEBIT, amount)

    # Prova a costruire movimenti con ID conto vuoto/nullo, importo zero, float, booleano o superiore al limite. Ogni oggetto deve fallire in costruzione con ValidationError.
    def test_invalid_postings(self):
        """Prova a costruire movimenti con ID conto vuoto/nullo, importo zero, float, booleano o superiore al limite. Ogni oggetto deve fallire in costruzione con ValidationError."""
        # Esamina uno alla volta gli elementi di `[('', 5), (None, 5), ('a', 0), ('a', 1.0), ('a', True), ('a', MAX_AMOUNT + 1), ('a', -MAX_AMOUNT - 1)]`. A ogni iterazione `(account_id, amount)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for account_id, amount in [("", 5), (None, 5), ("a", 0), ("a", 1.0), ("a", True),
                                   # Aggiunge alla raccolta il valore `("a", MAX_AMOUNT + 1), ("a", -MAX_AMOUNT - 1)]:`: valuta l’espressione `("a", MAX_AMOUNT + 1), ("a", -MAX_AMOUNT - 1)]:` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                                   ("a", MAX_AMOUNT + 1), ("a", -MAX_AMOUNT - 1)]:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(account_id=account_id, amount=amount), self.assertRaises(ValidationError):
                # Chiama `Posting` con gli argomenti `account_id, amount`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                Posting(account_id, amount)

    # Crea un movimento e chiama negated. Verifica che il nuovo oggetto usi lo stesso conto ma il valore opposto, così un Dare diventa Avere e viceversa.
    def test_negated(self):
        """Crea un movimento e chiama negated. Verifica che il nuovo oggetto usi lo stesso conto ma il valore opposto, così un Dare diventa Avere e viceversa."""
        # Confronta il risultato effettivo con quello atteso: `Posting('a', 7).negated(), Posting('a', -7)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(Posting("a", 7).negated(), Posting("a", -7))


# Verifica la struttura della scrittura contabile: campi validi, almeno due movimenti, somma algebrica zero, sequenza immutabile e fingerprint uguale solo quando il contenuto economico coincide.
class TransactionTest(unittest.TestCase):
    """Verifica la struttura della scrittura contabile: campi validi, almeno due movimenti, somma algebrica zero, sequenza immutabile e fingerprint uguale solo quando il contenuto economico coincide."""
    # Crea una scrittura con descrizione circondata da spazi e movimenti forniti come lista. Controlla che la descrizione venga normalizzata e che postings venga convertita in tupla, impedendo modifiche successive della sequenza.
    def test_valid_transaction_normalises_description_and_postings(self):
        """Crea una scrittura con descrizione circondata da spazi e movimenti forniti come lista. Controlla che la descrizione venga normalizzata e che postings venga convertita in tupla, impedendo modifiche successive della sequenza."""
        # Costruisce una transaction di esempio, usando i valori predefiniti e sostituendo soltanto i campi indicati dal test. Il risultato viene assegnato a `tx` per essere usato nei passaggi successivi.
        tx = make_tx(postings=[Posting("a", 5), Posting("b", -5)], description="  Sale  ")
        # Confronta il risultato effettivo con quello atteso: `tx.description, 'Sale'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(tx.description, "Sale")
        # Chiama `self.assertIsInstance` con gli argomenti `tx.postings, tuple`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assertIsInstance(tx.postings, tuple)

    # Prova a costruire una Transaction con un solo movimento e poi con una sequenza vuota. Entrambi i casi devono fallire: una scrittura in partita doppia richiede almeno due movimenti.
    def test_requires_two_postings(self):
        """Prova a costruire una Transaction con un solo movimento e poi con una sequenza vuota. Entrambi i casi devono fallire: una scrittura in partita doppia richiede almeno due movimenti."""
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiama `make_tx` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            make_tx(postings=[Posting("a", 5)])
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiama `make_tx` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            make_tx(postings=[])

    # Fornisce due movimenti il cui Dare e Avere differiscono di un centesimo. La costruzione deve sollevare ValidationError perché la somma algebrica dei valori con segno non è zero.
    def test_must_be_balanced(self):
        """Fornisce due movimenti il cui Dare e Avere differiscono di un centesimo. La costruzione deve sollevare ValidationError perché la somma algebrica dei valori con segno non è zero."""
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiama `make_tx` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            make_tx(postings=[Posting("a", 500), Posting("b", -499)])

    # Crea una scrittura con due movimenti Dare da 300 e 200 centesimi e un movimento Avere da 500. Il test dimostra che possono esserci più di due movimenti purché la somma complessiva sia zero.
    def test_multi_leg_balanced_transaction(self):
        """Crea una scrittura con due movimenti Dare da 300 e 200 centesimi e un movimento Avere da 500. Il test dimostra che possono esserci più di due movimenti purché la somma complessiva sia zero."""
        # Costruisce una transaction di esempio, usando i valori predefiniti e sostituendo soltanto i campi indicati dal test. Il risultato viene assegnato a `tx` per essere usato nei passaggi successivi.
        tx = make_tx(postings=[Posting("a", 300), Posting("b", 200), Posting("c", -500)])
        # Confronta il risultato effettivo con quello atteso: `sum((p.amount for p in tx.postings)), 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(sum(p.amount for p in tx.postings), 0)

    # Prova valori non validi per ID, descrizione e data: campi vuoti, descrizione oltre il limite, None, date in forma di stringa e datetime al posto di date. Il modello deve rifiutare i dati che non rispettano i tipi o i limiti.
    def test_invalid_scalar_fields(self):
        """Prova valori non validi per ID, descrizione e data: campi vuoti, descrizione oltre il limite, None, date in forma di stringa e datetime al posto di date. Il modello deve rifiutare i dati che non rispettano i tipi o i limiti."""
        # Valuta l’espressione `[dict(id=''), dict(description=''), dict(description='x' * 201), dict(description=None), dict(date='2026-10-01'), dict(date=datetime(2026, 10, 1))]` e assegna il risultato a `invalid`: valuta l’espressione `[dict(id=''), dict(description=''), dict(description='x' * 201), dict(description=None), dict(date='2026-10-01'), dict(date=datetime(2026, 10, 1))]` e ne memorizza il risultato in `invalid` per il controllo o l’operazione successiva.
        invalid = [
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(id=""),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(description=""),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(description="x" * 201),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(description=None),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(date="2026-10-01"),
            # Argomento calcolato tramite `dict`: il risultato viene passato alla chiamata esterna.
            dict(date=datetime(2026, 10, 1)),
        ]
        # Esamina uno alla volta gli elementi di `invalid`. A ogni iterazione `override` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for override in invalid:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(override=override), self.assertRaises(ValidationError):
                # Chiama `make_tx` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                make_tx(**override)

    # Crea due scritture con stessa data, descrizione, conti e importi ma con i movimenti in ordine diverso e ID differenti. I fingerprint devono coincidere perché l’ordine di presentazione dei movimenti non cambia il contenuto economico.
    def test_fingerprint_ignores_posting_order(self):
        """Crea due scritture con stessa data, descrizione, conti e importi ma con i movimenti in ordine diverso e ID differenti. I fingerprint devono coincidere perché l’ordine di presentazione dei movimenti non cambia il contenuto economico."""
        # Contiene il risultato della prima richiesta, che deve creare la scrittura. Espressione: `make_tx(postings=[Posting('a', 5), Posting('b', -5)])`.
        first = make_tx(postings=[Posting("a", 5), Posting("b", -5)])
        # Costruisce una transaction di esempio, usando i valori predefiniti e sostituendo soltanto i campi indicati dal test. Il risultato viene assegnato a `second` per essere usato nei passaggi successivi.
        second = make_tx(id="t2", postings=[Posting("b", -5), Posting("a", 5)])
        # Confronta il risultato effettivo con quello atteso: `first.fingerprint(), second.fingerprint()`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(first.fingerprint(), second.fingerprint())

    # Modifica a turno descrizione, data e importo rispetto alla scrittura iniziale. Verifica che ogni cambiamento sostanziale produca un fingerprint differente.
    def test_fingerprint_detects_changes(self):
        """Modifica a turno descrizione, data e importo rispetto alla scrittura iniziale. Verifica che ogni cambiamento sostanziale produca un fingerprint differente."""
        # Costruisce una transaction di esempio, usando i valori predefiniti e sostituendo soltanto i campi indicati dal test. Il risultato viene assegnato a `base` per essere usato nei passaggi successivi.
        base = make_tx()
        # Chiama `self.assertNotEqual` con gli argomenti `base.fingerprint(), make_tx(description='Other').fingerprint()`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assertNotEqual(base.fingerprint(), make_tx(description="Other").fingerprint())
        # Chiama `self.assertNotEqual` con gli argomenti `base.fingerprint(), make_tx(date=date(2026, 10, 2)).fingerprint()`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assertNotEqual(base.fingerprint(), make_tx(date=date(2026, 10, 2)).fingerprint())
        # Chiama `self.assertNotEqual` con gli argomenti `base.fingerprint(), make_tx(postings=[Posting('a', 600), Posting('b', -600)]).fingerprint()`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assertNotEqual(
            # Argomento calcolato tramite `base.fingerprint`: il risultato viene passato alla chiamata esterna.
            base.fingerprint(),
            # Argomento calcolato tramite `make_tx(postings=[Posting('a', 600), Posting('b', -600)]).fingerprint`: il risultato viene passato alla chiamata esterna.
            make_tx(postings=[Posting("a", 600), Posting("b", -600)]).fingerprint(),
        )

    # Inverte tutti i movimenti di una scrittura multi-conto, accumula gli importi per conto e verifica che per ogni conto la somma tra originale e storno sia zero.
    def test_reversed_postings_cancel_the_original(self):
        """Inverte tutti i movimenti di una scrittura multi-conto, accumula gli importi per conto e verifica che per ogni conto la somma tra originale e storno sia zero."""
        # Costruisce una transaction di esempio, usando i valori predefiniti e sostituendo soltanto i campi indicati dal test. Il risultato viene assegnato a `tx` per essere usato nei passaggi successivi.
        tx = make_tx(postings=[Posting("a", 300), Posting("b", 200), Posting("c", -500)])
        # Valuta l’espressione `{}` e assegna il risultato a `net`: valuta l’espressione `{}` e ne memorizza il risultato in `net` per il controllo o l’operazione successiva.
        net = {}
        # Esamina uno alla volta i movimenti contenuti in `(*tx.postings, *tx.reversed_postings())`; `p` rappresenta il singolo Posting sul quale applicare il controllo o il calcolo.
        for p in (*tx.postings, *tx.reversed_postings()):
            # Calcola il risultato: somma `net.get(p.account_id, 0)` e `p.amount`. Memorizza il valore in `net[p.account_id]`.
            net[p.account_id] = net.get(p.account_id, 0) + p.amount
        # Confronta il risultato effettivo con quello atteso: `set(net.values()), {0}`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(set(net.values()), {0})
