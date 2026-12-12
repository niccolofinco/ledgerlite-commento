"""Modulo di test unitari. Isola un componente del progetto e controlla i suoi risultati usando input controllati. Le spiegazioni dei singoli test descrivono scenario, operazioni e controlli attesi."""
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest
# Importa `date` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date

# Importa `NotFoundError, ValidationError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import NotFoundError, ValidationError
# Importa `Side` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import Side

# Importa `make_service, record_simple, seed_chart` dal modulo `tests.helpers`: rende disponibili `make_service, record_simple, seed_chart` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.helpers import make_service, record_simple, seed_chart


# Verifica saldo dei singoli conti e bilancio di verifica con una serie nota di scritture. I risultati attesi sono calcolabili a mano e consentono di controllare lato normale, date e quadratura complessiva.
class ReportsTest(unittest.TestCase):
    """Verifica saldo dei singoli conti e bilancio di verifica con una serie nota di scritture. I risultati attesi sono calcolabili a mano e consentono di controllare lato normale, date e quadratura complessiva."""

    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Crea l’istanza del servizio applicativo che verrà usata da questo scenario. Espressione: `make_service()`.
        self.service = make_service()
        # Crea nel servizio i sei conti del piano dei conti di prova e restituisce il dizionario che li indicizza per codice. Il risultato viene assegnato a `self.acc` per essere usato nei passaggi successivi.
        self.acc = seed_chart(self.service)
        # Valuta l’espressione `(self.service, self.acc)` e assegna il risultato a `(s, a)`: valuta l’espressione `(self.service, self.acc)` e ne memorizza il risultato in `(s, a)` per il controllo o l’operazione successiva.
        s, a = self.service, self.acc
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `s, a, 'BANK', 'CAPITAL'`.
        record_simple(s, a, "BANK", "CAPITAL", 1_000_000, day=date(2026, 9, 1), description="Initial capital")
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `s, a, 'BANK', 'LOAN'`.
        record_simple(s, a, "BANK", "LOAN", 500_000, day=date(2026, 9, 5), description="Loan")
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `s, a, 'CASH', 'SALES'`.
        record_simple(s, a, "CASH", "SALES", 120_000, day=date(2026, 9, 10), description="Sale 1")
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `s, a, 'RENT', 'BANK'`.
        record_simple(s, a, "RENT", "BANK", 80_000, day=date(2026, 9, 15), description="Rent")
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `s, a, 'CASH', 'SALES'`.
        record_simple(s, a, "CASH", "SALES", 30_000, day=date(2026, 9, 20), description="Sale 2")

    # Funzione di supporto dei test: riceve il codice leggibile del conto, lo usa per trovare l’Account nel dizionario preparato dal setUp e chiede al servizio il saldo alla data facoltativa. Restituisce soltanto l’importo del saldo, così le asserzioni restano brevi.
    def balance(self, code, as_of=None):
        """Funzione di supporto dei test: riceve il codice leggibile del conto, lo usa per trovare l’Account nel dizionario preparato dal setUp e chiede al servizio il saldo alla data facoltativa. Restituisce soltanto l’importo del saldo, così le asserzioni restano brevi."""
        # Termina la funzione e restituisce `self.service.get_balance(self.acc[code].id, as_of).balance` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self.service.get_balance(self.acc[code].id, as_of).balance

    # Prepara scritture su conti attività, passività, ricavi e costi e confronta i saldi mostrati con il loro lato normale. Dimostra che un saldo Avere viene esposto positivo sul lato Avere.
    def test_current_balances_use_the_normal_side(self):  # B1
        """Prepara scritture su conti attività, passività, ricavi e costi e confronta i saldi mostrati con il loro lato normale. Dimostra che un saldo Avere viene esposto positivo sul lato Avere."""
        # Confronta il risultato effettivo con quello atteso: `self.balance('BANK'), 1420000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.balance("BANK"), 1_420_000)  # Un conto di attività ha saldo normale Dare.
        # Confronta il risultato effettivo con quello atteso: `self.balance('LOAN'), 500000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.balance("LOAN"), 500_000)  # Un conto di passività ha saldo normale Avere.
        # Confronta il risultato effettivo con quello atteso: `self.balance('SALES'), 150000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.balance("SALES"), 150_000)
        # Confronta il risultato effettivo con quello atteso: `self.balance('RENT'), 80000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.balance("RENT"), 80_000)

    # Richiede lo stesso saldo in date differenti: dopo un movimento, tra due movimenti e prima di tutte le operazioni. Verifica che siano conteggiate soltanto le scritture con data minore o uguale alla data scelta.
    def test_balance_as_of_a_date(self):  # B1
        """Richiede lo stesso saldo in date differenti: dopo un movimento, tra due movimenti e prima di tutte le operazioni. Verifica che siano conteggiate soltanto le scritture con data minore o uguale alla data scelta."""
        # Confronta il risultato effettivo con quello atteso: `self.balance('BANK', date(2026, 9, 1)), 1000000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.balance("BANK", date(2026, 9, 1)), 1_000_000)
        # Confronta il risultato effettivo con quello atteso: `self.balance('BANK', date(2026, 9, 14)), 1500000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.balance("BANK", date(2026, 9, 14)), 1_500_000)
        # Confronta il risultato effettivo con quello atteso: `self.balance('BANK', date(2026, 8, 31)), 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.balance("BANK", date(2026, 8, 31)), 0)
        # Confronta il risultato effettivo con quello atteso: `self.balance('SALES', date(2026, 9, 10)), 120000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.balance("SALES", date(2026, 9, 10)), 120_000)

    # Richiede il saldo di un conto inesistente e verifica che venga segnalato NotFoundError.
    def test_balance_of_unknown_account(self):
        """Richiede il saldo di un conto inesistente e verifica che venga segnalato NotFoundError."""
        # Il test apre un contesto che si aspetta l’eccezione `NotFoundError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(NotFoundError):
            # Richiede al servizio il report `get_balance` con i parametri `'ghost'`; il risultato viene usato per verificare saldo, movimenti o quadratura.
            self.service.get_balance("ghost")

    # Calcola il bilancio di verifica dopo le scritture predisposte. Controlla che totale Dare e totale Avere coincidano, che il valore numerico sia quello atteso e che le righe siano ordinate per codice conto.
    def test_trial_balance_is_always_balanced(self):  # B2
        """Calcola il bilancio di verifica dopo le scritture predisposte. Controlla che totale Dare e totale Avere coincidano, che il valore numerico sia quello atteso e che le righe siano ordinate per codice conto."""
        # Costruisce il bilancio di verifica e calcola i totali dare e avere. Il risultato viene assegnato a `report` per essere usato nei passaggi successivi.
        report = self.service.get_trial_balance()
        # Verifica che il risultato sia True: `report.balanced`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(report.balanced)
        # Confronta il risultato effettivo con quello atteso: `report.total_debit, report.total_credit`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(report.total_debit, report.total_credit)
        # I saldi Dare di Banca, Cassa e Affitto devono coincidere con i saldi Avere di Capitale, Prestito e Vendite.
        # Confronta il risultato effettivo con quello atteso: `report.total_debit, 1650000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(report.total_debit, 1_650_000)
        # Confronta il risultato effettivo con quello atteso: `[r.account.code for r in report.rows], sorted((r.account.code for r in report.rows))`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([r.account.code for r in report.rows], sorted(r.account.code for r in report.rows))

    # Controlla la collocazione dei saldi nelle colonne: attività in Dare e ricavi in Avere. Verifica che il report non mostri soltanto un totale aggregato ma la colonna corretta per ciascun conto.
    def test_trial_balance_columns(self):
        """Controlla la collocazione dei saldi nelle colonne: attività in Dare e ricavi in Avere. Verifica che il report non mostri soltanto un totale aggregato ma la colonna corretta per ciascun conto."""
        # Contiene le righe lette dal database o le righe accumulate per il report. Espressione: `{r.account.code: r for r in self.service.get_trial_balance().rows}`.
        rows = {r.account.code: r for r in self.service.get_trial_balance().rows}
        # Confronta il risultato effettivo con quello atteso: `(rows['BANK'].debit, rows['BANK'].credit), (1420000, 0)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((rows["BANK"].debit, rows["BANK"].credit), (1_420_000, 0))
        # Confronta il risultato effettivo con quello atteso: `(rows['SALES'].debit, rows['SALES'].credit), (0, 150000)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((rows["SALES"].debit, rows["SALES"].credit), (0, 150_000))
        # Confronta il risultato effettivo con quello atteso: `(rows['CASH'].debit, rows['CASH'].credit), (150000, 0)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((rows["CASH"].debit, rows["CASH"].credit), (150_000, 0))

    # Richiede il bilancio a una data intermedia e controlla che escluda le operazioni successive, mantenendo la quadratura del prospetto.
    def test_trial_balance_as_of(self):
        """Richiede il bilancio a una data intermedia e controlla che escluda le operazioni successive, mantenendo la quadratura del prospetto."""
        # Costruisce il bilancio di verifica e calcola i totali dare e avere. Il risultato viene assegnato a `report` per essere usato nei passaggi successivi.
        report = self.service.get_trial_balance(date(2026, 9, 5))
        # Confronta il risultato effettivo con quello atteso: `report.total_debit, 1500000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(report.total_debit, 1_500_000)
        # Verifica che il risultato sia True: `report.balanced`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(report.balanced)

    # Chiede il bilancio di verifica quando non sono state ancora registrate scritture. Il report deve essere vuoto, avere totali zero e risultare bilanciato.
    def test_trial_balance_of_empty_ledger(self):
        """Chiede il bilancio di verifica quando non sono state ancora registrate scritture. Il report deve essere vuoto, avere totali zero e risultare bilanciato."""
        # Costruisce il bilancio di verifica e calcola i totali dare e avere. Il risultato viene assegnato a `report` per essere usato nei passaggi successivi.
        report = make_service().get_trial_balance()
        # Confronta il risultato effettivo con quello atteso: `(report.rows, report.total_debit, report.total_credit), ((), 0, 0)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((report.rows, report.total_debit, report.total_credit), ((), 0, 0))
        # Verifica che il risultato sia True: `report.balanced`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(report.balanced)

    # Aggiunge un conto senza movimenti e verifica che il bilancio lo includa comunque, con Dare e Avere a zero.
    def test_accounts_without_postings_appear_with_zero(self):
        """Aggiunge un conto senza movimenti e verifica che il bilancio lo includa comunque, con Dare e Avere a zero."""
        # Chiede a LedgerService di creare un nuovo conto con i dati `'EMPTY', 'Empty', 'asset'`. Il servizio costruisce l’entità, ne valida i campi e la passa al repository.
        self.service.create_account("EMPTY", "Empty", "asset")
        # Valuta l’espressione `next((r for r in self.service.get_trial_balance().rows if r.account.code == 'EMPTY'))` e assegna il risultato a `row`: valuta l’espressione `next((r for r in self.service.get_trial_balance().rows if r.account.code == 'EMPTY'))` e ne memorizza il risultato in `row` per il controllo o l’operazione successiva.
        row = next(r for r in self.service.get_trial_balance().rows if r.account.code == "EMPTY")
        # Confronta il risultato effettivo con quello atteso: `(row.debit, row.credit), (0, 0)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((row.debit, row.credit), (0, 0))


# Verifica l’estratto conto: saldo di apertura, movimenti ordinati, saldo progressivo e chiusura. Include periodi vuoti, intervalli con estremi inclusivi e conti con lato normale Avere.
class StatementTest(unittest.TestCase):
    """Verifica l’estratto conto: saldo di apertura, movimenti ordinati, saldo progressivo e chiusura. Include periodi vuoti, intervalli con estremi inclusivi e conti con lato normale Avere."""
    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Crea l’istanza del servizio applicativo che verrà usata da questo scenario. Espressione: `make_service()`.
        self.service = make_service()
        # Crea nel servizio i sei conti del piano dei conti di prova e restituisce il dizionario che li indicizza per codice. Il risultato viene assegnato a `self.acc` per essere usato nei passaggi successivi.
        self.acc = seed_chart(self.service)
        # Valuta l’espressione `(self.service, self.acc)` e assegna il risultato a `(s, a)`: valuta l’espressione `(self.service, self.acc)` e ne memorizza il risultato in `(s, a)` per il controllo o l’operazione successiva.
        s, a = self.service, self.acc
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `s, a, 'CASH', 'SALES'`.
        record_simple(s, a, "CASH", "SALES", 1000, day=date(2026, 9, 1), description="Sale A")
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `s, a, 'CASH', 'SALES'`.
        record_simple(s, a, "CASH", "SALES", 2000, day=date(2026, 9, 10), description="Sale B")
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `s, a, 'RENT', 'CASH'`.
        record_simple(s, a, "RENT", "CASH", 700, day=date(2026, 9, 12), description="Rent")
        # Usa la funzione di supporto per registrare una scrittura bilanciata Dare/Avere tra i conti indicati: `s, a, 'CASH', 'SALES'`.
        record_simple(s, a, "CASH", "SALES", 400, day=date(2026, 9, 20), description="Sale C")

    # Funzione di supporto dei test: traduce il codice del conto nel relativo ID e invoca get_statement passando i filtri ricevuti. Restituisce l’oggetto Statement completo per controllare apertura, righe e chiusura.
    def statement(self, code="CASH", **kwargs):
        """Funzione di supporto dei test: traduce il codice del conto nel relativo ID e invoca get_statement passando i filtri ricevuti. Restituisce l’oggetto Statement completo per controllare apertura, righe e chiusura."""
        # Termina la funzione e restituisce `self.service.get_statement(self.acc[code].id, **kwargs)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self.service.get_statement(self.acc[code].id, **kwargs)

    # Verifica un estratto conto completo per Cassa: saldo iniziale, numero e ordine delle righe, lato e importo di ciascun movimento, saldo progressivo e saldo di chiusura devono corrispondere ai calcoli manuali.
    def test_full_statement(self):  # S1
        """Verifica un estratto conto completo per Cassa: saldo iniziale, numero e ordine delle righe, lato e importo di ciascun movimento, saldo progressivo e saldo di chiusura devono corrispondere ai calcoli manuali."""
        # Valuta l’espressione `self.statement()` e assegna il risultato a `st`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        st = self.statement()
        # Confronta il risultato effettivo con quello atteso: `st.opening_balance, 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(st.opening_balance, 0)
        # Confronta il risultato effettivo con quello atteso: `[line.running_balance for line in st.lines], [1000, 3000, 2300, 2700]`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([line.running_balance for line in st.lines], [1000, 3000, 2300, 2700])
        # Confronta il risultato effettivo con quello atteso: `[line.side for line in st.lines], [Side.DEBIT, Side.DEBIT, Side.CREDIT, Side.DEBIT]`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([line.side for line in st.lines], [Side.DEBIT, Side.DEBIT, Side.CREDIT, Side.DEBIT])
        # Confronta il risultato effettivo con quello atteso: `[line.amount for line in st.lines], [1000, 2000, 700, 400]`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([line.amount for line in st.lines], [1000, 2000, 700, 400])
        # Confronta il risultato effettivo con quello atteso: `st.closing_balance, 2700`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(st.closing_balance, 2700)

    # Richiede l’estratto soltanto per un periodo successivo alle prime operazioni. Verifica che il saldo di apertura includa il passato precedente, che le righe siano limitate all’intervallo e che la chiusura sia corretta.
    def test_statement_with_range_has_opening_balance(self):  # S1
        """Richiede l’estratto soltanto per un periodo successivo alle prime operazioni. Verifica che il saldo di apertura includa il passato precedente, che le righe siano limitate all’intervallo e che la chiusura sia corretta."""
        # Valuta l’espressione `self.statement(date_from=date(2026, 9, 11), date_to=date(2026, 9, 30))` e assegna il risultato a `st`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        st = self.statement(date_from=date(2026, 9, 11), date_to=date(2026, 9, 30))
        # Confronta il risultato effettivo con quello atteso: `st.opening_balance, 3000`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(st.opening_balance, 3000)
        # Confronta il risultato effettivo con quello atteso: `[line.description for line in st.lines], ['Rent', 'Sale C']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([line.description for line in st.lines], ["Rent", "Sale C"])
        # Confronta il risultato effettivo con quello atteso: `st.closing_balance, 2700`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(st.closing_balance, 2700)

    # Confronta il saldo finale dell’estratto con il saldo restituito dalla funzione di saldo alla stessa data finale. I due percorsi devono produrre lo stesso importo.
    def test_closing_balance_matches_balance_at_end_date(self):  # S1
        """Confronta il saldo finale dell’estratto con il saldo restituito dalla funzione di saldo alla stessa data finale. I due percorsi devono produrre lo stesso importo."""
        # Valuta l’espressione `self.statement(date_to=date(2026, 9, 12))` e assegna il risultato a `st`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        st = self.statement(date_to=date(2026, 9, 12))
        # Confronta il risultato effettivo con quello atteso: `st.closing_balance, self.service.get_balance(self.acc['CASH'].id, date(2026, 9, 12)).balance`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(st.closing_balance, self.service.get_balance(self.acc["CASH"].id, date(2026, 9, 12)).balance)

    # Richiede l’estratto di un conto ricavo, il cui lato normale è Avere. Controlla che il saldo venga mostrato positivo sul lato Avere e che il movimento sia etichettato correttamente.
    def test_credit_normal_account_statement(self):
        """Richiede l’estratto di un conto ricavo, il cui lato normale è Avere. Controlla che il saldo venga mostrato positivo sul lato Avere e che il movimento sia etichettato correttamente."""
        # Valuta l’espressione `self.statement('SALES')` e assegna il risultato a `st`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        st = self.statement("SALES")
        # Confronta il risultato effettivo con quello atteso: `st.closing_balance, 3400`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(st.closing_balance, 3400)
        # Confronta il risultato effettivo con quello atteso: `st.lines[0].side, Side.CREDIT`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(st.lines[0].side, Side.CREDIT)

    # Richiede un intervallo in cui non esistono movimenti. L’estratto deve contenere zero righe e avere saldo iniziale e finale pari a zero.
    def test_empty_range(self):
        """Richiede un intervallo in cui non esistono movimenti. L’estratto deve contenere zero righe e avere saldo iniziale e finale pari a zero."""
        # Valuta l’espressione `self.statement(date_from=date(2026, 8, 1), date_to=date(2026, 8, 31))` e assegna il risultato a `st`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        st = self.statement(date_from=date(2026, 8, 1), date_to=date(2026, 8, 31))
        # Confronta il risultato effettivo con quello atteso: `(st.opening_balance, st.lines, st.closing_balance), (0, (), 0)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((st.opening_balance, st.lines, st.closing_balance), (0, (), 0))

    # Usa la data minima supportata da datetime.date. Verifica che il calcolo del giorno precedente non venga eseguito in modo da causare overflow.
    def test_date_min_does_not_overflow(self):
        """Usa la data minima supportata da datetime.date. Verifica che il calcolo del giorno precedente non venga eseguito in modo da causare overflow."""
        # Confronta il risultato effettivo con quello atteso: `self.statement(date_from=date.min).opening_balance, 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.statement(date_from=date.min).opening_balance, 0)

    # Verifica due condizioni di errore: intervallo con inizio successivo alla fine (ValidationError) e conto non esistente (NotFoundError).
    def test_invalid_range_and_unknown_account(self):
        """Verifica due condizioni di errore: intervallo con inizio successivo alla fine (ValidationError) e conto non esistente (NotFoundError)."""
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiama `self.statement` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            self.statement(date_from=date(2026, 9, 2), date_to=date(2026, 9, 1))
        # Il test apre un contesto che si aspetta l’eccezione `NotFoundError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(NotFoundError):
            # Richiede al servizio il report `get_statement` con i parametri `'ghost'`; il risultato viene usato per verificare saldo, movimenti o quadratura.
            self.service.get_statement("ghost")
