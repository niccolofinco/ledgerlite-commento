"""Modulo di property-based testing. Hypothesis genera molti input e combinazioni; i test controllano proprietà generali del dominio invece di una sola serie fissa di esempi."""

# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest

# Importa `given` dal modulo `hypothesis`: fornisce strategie e decoratori per generare automaticamente casi di test.
from hypothesis import given
# Importa `strategies` dal modulo `hypothesis`: fornisce strategie e decoratori per generare automaticamente casi di test.
from hypothesis import strategies as st
# Importa `ConflictError, ValidationError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import ConflictError, ValidationError
# Importa `Side` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import Side
# Importa `SqliteRepository` dal modulo `ledgerlite.repositories`: rende disponibili `SqliteRepository` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.repositories import SqliteRepository

# Importa `ACCOUNT_COUNT, MAX_DAY_OFFSET, PROPERTY_SETTINGS, apply, balanced_legs, build, day, model_signed_balance, operations, to_postings` dal modulo `tests.property.common`: rende disponibili `ACCOUNT_COUNT, MAX_DAY_OFFSET, PROPERTY_SETTINGS, apply, balanced_legs, build, day, model_signed_balance, operations, to_postings` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.property.common import (
    ACCOUNT_COUNT,
    MAX_DAY_OFFSET,
    PROPERTY_SETTINGS,
    apply,
    balanced_legs,
    build,
    day,
    model_signed_balance,
    operations,
    to_postings,
)


# Usa Hypothesis per generare storie di scritture e verificare proprietà globali del libro mastro: quadratura, saldi, storni, idempotenza, estratti conto ed equivalenza dei backend.
class LedgerInvariants(unittest.TestCase):
    """Usa Hypothesis per generare storie di scritture e verificare proprietà globali del libro mastro: quadratura, saldi, storni, idempotenza, estratti conto ed equivalenza dei backend."""
    # Hypothesis genera sequenze di scritture bilanciate e il test le applica al servizio. Dopo le operazioni controlla che il trial balance abbia Dare uguale ad Avere e che la somma dei saldi con segno sia zero.
    @PROPERTY_SETTINGS
    @given(operations())
    def test_ledger_always_balances(self, ops):  # B2 / T3
        """Hypothesis genera sequenze di scritture bilanciate e il test le applica al servizio. Dopo le operazioni controlla che il trial balance abbia Dare uguale ad Avere e che la somma dei saldi con segno sia zero."""
        # Prepara servizio, conti di prova e repository che verranno usati dalla proprietà generata da hypothesis. Il risultato viene assegnato a `(service, accounts, repo)` per essere usato nei passaggi successivi.
        service, accounts, repo = build()
        # Chiama `apply` con gli argomenti `service, accounts, ops`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        apply(service, accounts, ops)
        # Costruisce il bilancio di verifica e calcola i totali dare e avere. Il risultato viene assegnato a `report` per essere usato nei passaggi successivi.
        report = service.get_trial_balance()
        # Verifica che il risultato sia True: `report.balanced`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(report.balanced)
        # Confronta il risultato effettivo con quello atteso: `report.total_debit, report.total_credit`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(report.total_debit, report.total_credit)
        # Confronta il risultato effettivo con quello atteso: `sum(repo.balances().values()), 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(sum(repo.balances().values()), 0)

    # Genera una storia di operazioni e una data di riferimento. Per ciascun conto confronta i saldi del servizio con quelli calcolati da un modello di riferimento che somma indipendentemente i movimenti.
    @PROPERTY_SETTINGS
    @given(operations(), st.integers(0, MAX_DAY_OFFSET))
    def test_balances_agree_with_the_reference_model(self, ops, as_of_offset):  # B1
        """Genera una storia di operazioni e una data di riferimento. Per ciascun conto confronta i saldi del servizio con quelli calcolati da un modello di riferimento che somma indipendentemente i movimenti."""
        # Prepara servizio, conti di prova e repository che verranno usati dalla proprietà generata da hypothesis. Il risultato viene assegnato a `(service, accounts, _)` per essere usato nei passaggi successivi.
        service, accounts, _ = build()
        # Chiama `apply` con gli argomenti `service, accounts, ops`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        apply(service, accounts, ops)
        # Esamina uno alla volta gli elementi di `enumerate(accounts)`. A ogni iterazione `(index, account)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for index, account in enumerate(accounts):
            # Esamina uno alla volta gli elementi di `((None, None), (day(as_of_offset), as_of_offset))`. A ogni iterazione `(as_of, up_to)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
            for as_of, up_to in ((None, None), (day(as_of_offset), as_of_offset)):
                # Contiene il risultato corretto definito dal test e confrontato con quello effettivo. Espressione: `account.type.natural_balance(model_signed_balance(ops, index, up_to))`.
                expected = account.type.natural_balance(model_signed_balance(ops, index, up_to))
                # Confronta il risultato effettivo con quello atteso: `service.get_balance(account.id, as_of).balance, expected`. Se i due valori differiscono, il test fallisce e mostra la differenza.
                self.assertEqual(service.get_balance(account.id, as_of).balance, expected)

    # Genera una storia, registra una scrittura aggiuntiva e la storna. Confronta i saldi di tutti i conti prima e dopo la coppia originale/storno: devono tornare ai valori precedenti.
    @PROPERTY_SETTINGS
    @given(operations(), balanced_legs())
    def test_reversal_restores_every_balance(self, ops, legs):  # R1-R4
        """Genera una storia, registra una scrittura aggiuntiva e la storna. Confronta i saldi di tutti i conti prima e dopo la coppia originale/storno: devono tornare ai valori precedenti."""
        # Prepara servizio, conti di prova e repository che verranno usati dalla proprietà generata da hypothesis. Il risultato viene assegnato a `(service, accounts, repo)` per essere usato nei passaggi successivi.
        service, accounts, repo = build()
        # Chiama `apply` con gli argomenti `service, accounts, ops`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        apply(service, accounts, ops)
        # Valuta l’espressione `repo.balances()` e assegna il risultato a `before`: valuta l’espressione `repo.balances()` e ne memorizza il risultato in `before` per il controllo o l’operazione successiva.
        before = repo.balances()
        # Valuta l’espressione `service.record_transaction(day(0), 'to be reversed', to_postings(accounts, legs)).transaction` e assegna il risultato a `tx`: valuta l’espressione `service.record_transaction(day(0), 'to be reversed', to_postings(accounts, legs)).transaction` e ne memorizza il risultato in `tx` per il controllo o l’operazione successiva.
        tx = service.record_transaction(day(0), "to be reversed", to_postings(accounts, legs)).transaction
        # Chiede al servizio di stornare la scrittura `tx.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
        service.reverse_transaction(tx.id)
        # Valuta l’espressione `repo.balances()` e assegna il risultato a `after`: valuta l’espressione `repo.balances()` e ne memorizza il risultato in `after` per il controllo o l’operazione successiva.
        after = repo.balances()
        # Scorre i conti contenuti in `accounts`; a ogni passaggio `account` rappresenta un Account diverso del piano dei conti.
        for account in accounts:
            # Confronta il risultato effettivo con quello atteso: `after.get(account.id, 0), before.get(account.id, 0)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(after.get(account.id, 0), before.get(account.id, 0))
        # Verifica che il risultato sia True: `service.get_trial_balance().balanced`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(service.get_trial_balance().balanced)

    # Genera dati di scrittura, esegue il primo storno e verifica che il secondo tentativo sulla stessa originale venga rifiutato con ConflictError.
    @PROPERTY_SETTINGS
    @given(operations(), balanced_legs())
    def test_a_transaction_can_never_be_reversed_twice(self, ops, legs):  # R2
        """Genera dati di scrittura, esegue il primo storno e verifica che il secondo tentativo sulla stessa originale venga rifiutato con ConflictError."""
        # Prepara servizio, conti di prova e repository che verranno usati dalla proprietà generata da hypothesis. Il risultato viene assegnato a `(service, accounts, _)` per essere usato nei passaggi successivi.
        service, accounts, _ = build()
        # Chiama `apply` con gli argomenti `service, accounts, ops`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        apply(service, accounts, ops)
        # Valuta l’espressione `service.record_transaction(day(0), 'x', to_postings(accounts, legs)).transaction` e assegna il risultato a `tx`: valuta l’espressione `service.record_transaction(day(0), 'x', to_postings(accounts, legs)).transaction` e ne memorizza il risultato in `tx` per il controllo o l’operazione successiva.
        tx = service.record_transaction(day(0), "x", to_postings(accounts, legs)).transaction
        # Chiede al servizio di stornare la scrittura `tx.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
        service.reverse_transaction(tx.id)
        # Il test apre un contesto che si aspetta l’eccezione `ConflictError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ConflictError):
            # Chiede al servizio di stornare la scrittura `tx.id`. Il servizio crea una Transaction separata con i segni invertiti e conserva intatta quella originale.
            service.reverse_transaction(tx.id)

    # Parte da una storia valida, altera un importo per rompere la quadratura e tenta la registrazione. Verifica ValidationError e confronta saldi e numero di scritture prima/dopo per dimostrare che non ci siano effetti.
    @PROPERTY_SETTINGS
    @given(operations(), balanced_legs(), st.integers(0, 50), st.integers(1, 1000))
    def test_unbalanced_transactions_are_rejected_and_change_nothing(self, ops, legs, index, delta):  # T3
        """Parte da una storia valida, altera un importo per rompere la quadratura e tenta la registrazione. Verifica ValidationError e confronta saldi e numero di scritture prima/dopo per dimostrare che non ci siano effetti."""
        # Prepara servizio, conti di prova e repository che verranno usati dalla proprietà generata da hypothesis. Il risultato viene assegnato a `(service, accounts, repo)` per essere usato nei passaggi successivi.
        service, accounts, repo = build()
        # Chiama `apply` con gli argomenti `service, accounts, ops`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        apply(service, accounts, ops)
        # Valuta l’espressione `repo.balances()` e assegna il risultato a `before_balances`: valuta l’espressione `repo.balances()` e ne memorizza il risultato in `before_balances` per il controllo o l’operazione successiva.
        before_balances = repo.balances()
        # Valuta l’espressione `len(service.list_transactions(limit=200))` e assegna il risultato a `before_count`: calcola il numero di elementi della raccolta o di caratteri della stringa.
        before_count = len(service.list_transactions(limit=200))
        # Valuta l’espressione `list(legs)` e assegna il risultato a `broken`: valuta l’espressione `list(legs)` e ne memorizza il risultato in `broken` per il controllo o l’operazione successiva.
        broken = list(legs)
        # Calcola il risultato: calcola il valore dell’espressione indicata. Memorizza il valore in `position`.
        position = index % len(broken)
        # Valuta l’espressione `broken[position]` e assegna il risultato a `(account_index, amount)`: valuta l’espressione `broken[position]` e ne memorizza il risultato in `(account_index, amount)` per il controllo o l’operazione successiva.
        account_index, amount = broken[position]
        # Valuta l’espressione `(account_index, amount + delta if amount > 0 else amount - delta)` e assegna il risultato a `broken[position]`: sceglie il valore a sinistra di `else` quando la condizione è vera, altrimenti usa il valore a destra.
        broken[position] = (account_index, amount + delta if amount > 0 else amount - delta)
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiede al servizio di registrare una nuova scrittura usando i dati `day(0), 'broken', to_postings(accounts, broken)`. Prima del salvataggio il servizio applica i controlli del dominio, l’idempotenza e le verifiche di data e conti.
            service.record_transaction(day(0), "broken", to_postings(accounts, broken))
        # Confronta il risultato effettivo con quello atteso: `repo.balances(), before_balances`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(repo.balances(), before_balances)
        # Confronta il risultato effettivo con quello atteso: `len(service.list_transactions(limit=200)), before_count`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(service.list_transactions(limit=200)), before_count)

    # Registra una scrittura generata e la ripete con la stessa chiave ma ordine dei movimenti invertito. Verifica che il replay restituisca lo stesso ID e lasci invariati saldo e numero di scritture.
    @PROPERTY_SETTINGS
    @given(operations(), balanced_legs(), st.integers(0, 10**6))
    def test_replaying_an_idempotent_request_is_a_no_op(self, ops, legs, key_number):  # T7
        """Registra una scrittura generata e la ripete con la stessa chiave ma ordine dei movimenti invertito. Verifica che il replay restituisca lo stesso ID e lasci invariati saldo e numero di scritture."""
        # Prepara servizio, conti di prova e repository che verranno usati dalla proprietà generata da hypothesis. Il risultato viene assegnato a `(service, accounts, repo)` per essere usato nei passaggi successivi.
        service, accounts, repo = build()
        # Chiama `apply` con gli argomenti `service, accounts, ops`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        apply(service, accounts, ops)
        # Valuta l’espressione `f'key-{key_number}'` e assegna il risultato a `key`: valuta l’espressione `f'key-{key_number}'` e ne memorizza il risultato in `key` per il controllo o l’operazione successiva.
        key = f"key-{key_number}"
        # Contiene il risultato della prima richiesta, che deve creare la scrittura. Espressione: `service.record_transaction(day(1), 'x', to_postings(accounts, legs), idempotency_key=key)`.
        first = service.record_transaction(day(1), "x", to_postings(accounts, legs), idempotency_key=key)
        # Valuta l’espressione `(repo.balances(), len(service.list_transactions(limit=200)))` e assegna il risultato a `snapshot`: calcola il numero di elementi della raccolta o di caratteri della stringa.
        snapshot = (repo.balances(), len(service.list_transactions(limit=200)))
        # Contiene il risultato del secondo invio con la stessa chiave: deve riferirsi alla scrittura già esistente. Espressione: `service.record_transaction(day(1), 'x', to_postings(accounts, list(reversed(legs))), idempotency_key=key)`.
        replay = service.record_transaction(day(1), "x", to_postings(accounts, list(reversed(legs))), idempotency_key=key)
        # Verifica che il risultato sia True: `first.created`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(first.created)
        # Verifica che il risultato sia False: `replay.created`. Il test fallisce se l’espressione è vera.
        self.assertFalse(replay.created)
        # Confronta il risultato effettivo con quello atteso: `replay.transaction.id, first.transaction.id`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(replay.transaction.id, first.transaction.id)
        # Confronta il risultato effettivo con quello atteso: `(repo.balances(), len(service.list_transactions(limit=200))), snapshot`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((repo.balances(), len(service.list_transactions(limit=200))), snapshot)

    # Genera una storia, un conto e un intervallo temporale. Controlla l’identità saldo iniziale + movimenti del periodo = saldo finale e confronta apertura/chiusura con i saldi calcolati alle date corrispondenti.
    @PROPERTY_SETTINGS
    @given(
        operations(),
        st.integers(0, ACCOUNT_COUNT - 1),
        st.integers(0, MAX_DAY_OFFSET),
        st.integers(0, MAX_DAY_OFFSET),
    )
    def test_statement_is_consistent_with_balances(self, ops, account_index, first, second):  # S1
        """Genera una storia, un conto e un intervallo temporale. Controlla l’identità saldo iniziale + movimenti del periodo = saldo finale e confronta apertura/chiusura con i saldi calcolati alle date corrispondenti."""
        # Prepara servizio, conti di prova e repository che verranno usati dalla proprietà generata da hypothesis. Il risultato viene assegnato a `(service, accounts, _)` per essere usato nei passaggi successivi.
        service, accounts, _ = build()
        # Chiama `apply` con gli argomenti `service, accounts, ops`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        apply(service, accounts, ops)
        # Contiene il conto restituito dalla creazione o dalla ricerca; le istruzioni successive ne usano ID, codice e stato. Espressione: `accounts[account_index]`.
        account = accounts[account_index]
        # Valuta l’espressione `(min(first, second), max(first, second))` e assegna il risultato a `(start, end)`: valuta l’espressione `(min(first, second), max(first, second))` e ne memorizza il risultato in `(start, end)` per il controllo o l’operazione successiva.
        start, end = min(first, second), max(first, second)
        # Costruisce l’estratto conto con saldo iniziale, righe e saldo progressivo. Il risultato viene assegnato a `statement` per essere usato nei passaggi successivi.
        statement = service.get_statement(account.id, day(start), day(end))

        # Valuta l’espressione `sum((line.amount if line.side is Side.DEBIT else -line.amount for line in statement.lines))` e assegna il risultato a `signed_sum`: somma i valori prodotti dall’espressione interna; qui il totale serve per controllare la quadratura o calcolare un saldo.
        signed_sum = sum(line.amount if line.side is Side.DEBIT else -line.amount for line in statement.lines)
        # Confronta il risultato effettivo con quello atteso: `statement.closing_balance, statement.opening_balance + account.type.natural_balance(signed_sum)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(
            # Usa il valore `statement` già calcolato nelle istruzioni precedenti come valore di questo argomento o elemento.
            statement.closing_balance,
            # Argomento calcolato tramite `account.type.natural_balance`: il risultato viene passato alla chiamata esterna.
            statement.opening_balance + account.type.natural_balance(signed_sum),
        )
        # Confronta il risultato effettivo con quello atteso: `statement.closing_balance, service.get_balance(account.id, day(end)).balance`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(statement.closing_balance, service.get_balance(account.id, day(end)).balance)
        # Controlla se l’importo generato per il test è positivo e può essere suddiviso in più movimenti Avere. Il blocco indentato viene eseguito solo se questa condizione è vera.
        if start > 0:
            # Confronta il risultato effettivo con quello atteso: `statement.opening_balance, service.get_balance(account.id, day(start - 1)).balance`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(statement.opening_balance, service.get_balance(account.id, day(start - 1)).balance)

    # Esegue la stessa sequenza generata sia su InMemoryRepository sia su SqliteRepository e confronta scritture, bilanci, saldi alla data ed estratti. Se i risultati coincidono i due backend rispettano il contratto comune.
    @PROPERTY_SETTINGS
    @given(operations(), st.integers(0, MAX_DAY_OFFSET))
    def test_in_memory_and_sqlite_repositories_are_equivalent(self, ops, as_of_offset):  # differential
        """Esegue la stessa sequenza generata sia su InMemoryRepository sia su SqliteRepository e confronta scritture, bilanci, saldi alla data ed estratti. Se i risultati coincidono i due backend rispettano il contratto comune."""
        # Prepara servizio, conti di prova e repository che verranno usati dalla proprietà generata da hypothesis. Il risultato viene assegnato a `(memory_service, memory_accounts, _)` per essere usato nei passaggi successivi.
        memory_service, memory_accounts, _ = build()
        # Valuta l’espressione `SqliteRepository(':memory:')` e assegna il risultato a `sqlite_repo`: valuta l’espressione `SqliteRepository(':memory:')` e ne memorizza il risultato in `sqlite_repo` per il controllo o l’operazione successiva.
        sqlite_repo = SqliteRepository(":memory:")
        # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
        try:
            # Prepara servizio, conti di prova e repository che verranno usati dalla proprietà generata da hypothesis. Il risultato viene assegnato a `(sqlite_service, sqlite_accounts, _)` per essere usato nei passaggi successivi.
            sqlite_service, sqlite_accounts, _ = build(sqlite_repo)
            # Chiama `apply` con gli argomenti `memory_service, memory_accounts, ops`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            apply(memory_service, memory_accounts, ops)
            # Chiama `apply` con gli argomenti `sqlite_service, sqlite_accounts, ops`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            apply(sqlite_service, sqlite_accounts, ops)

            # Confronta il risultato effettivo con quello atteso: `memory_service.list_transactions(limit=200), sqlite_service.list_transactions(limit=200)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(
                # Argomento calcolato tramite `memory_service.list_transactions`: il risultato viene passato alla chiamata esterna.
                memory_service.list_transactions(limit=200), sqlite_service.list_transactions(limit=200)
            )
            # Confronta il risultato effettivo con quello atteso: `memory_service.get_trial_balance(), sqlite_service.get_trial_balance()`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(memory_service.get_trial_balance(), sqlite_service.get_trial_balance())
            # Valuta l’espressione `day(as_of_offset)` e assegna il risultato a `as_of`: valuta l’espressione `day(as_of_offset)` e ne memorizza il risultato in `as_of` per il controllo o l’operazione successiva.
            as_of = day(as_of_offset)
            # Confronta il risultato effettivo con quello atteso: `memory_service.get_trial_balance(as_of), sqlite_service.get_trial_balance(as_of)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(memory_service.get_trial_balance(as_of), sqlite_service.get_trial_balance(as_of))
            # Esamina uno alla volta gli elementi di `range(ACCOUNT_COUNT)`. A ogni iterazione `index` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
            for index in range(ACCOUNT_COUNT):
                # Confronta il risultato effettivo con quello atteso: `memory_service.get_statement(memory_accounts[index].id), sqlite_service.get_statement(sqlite_accounts[index].id)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
                self.assertEqual(
                    # Argomento calcolato tramite `memory_service.get_statement`: il risultato viene passato alla chiamata esterna.
                    memory_service.get_statement(memory_accounts[index].id),
                    # Argomento calcolato tramite `sqlite_service.get_statement`: il risultato viene passato alla chiamata esterna.
                    sqlite_service.get_statement(sqlite_accounts[index].id),
                )
                # Confronta il risultato effettivo con quello atteso: `memory_service.get_balance(memory_accounts[index].id, as_of), sqlite_service.get_balance(sqlite_accounts[index].id, as_of)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
                self.assertEqual(
                    # Argomento calcolato tramite `memory_service.get_balance`: il risultato viene passato alla chiamata esterna.
                    memory_service.get_balance(memory_accounts[index].id, as_of),
                    # Argomento calcolato tramite `sqlite_service.get_balance`: il risultato viene passato alla chiamata esterna.
                    sqlite_service.get_balance(sqlite_accounts[index].id, as_of),
                )
        finally:
            # Chiude la risorsa `sqlite_repo` (per esempio la connessione SQLite) e rilascia le risorse associate.
            sqlite_repo.close()
