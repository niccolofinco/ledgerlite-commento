"""Modulo di property-based testing. Hypothesis genera molti input e combinazioni; i test controllano proprietà generali del dominio invece di una sola serie fissa di esempi."""
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest

# Importa `given` dal modulo `hypothesis`: fornisce strategie e decoratori per generare automaticamente casi di test.
from hypothesis import given
# Importa `strategies` dal modulo `hypothesis`: fornisce strategie e decoratori per generare automaticamente casi di test.
from hypothesis import strategies as st
# Importa `ValidationError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import ValidationError
# Importa `Posting, Transaction` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import Posting, Transaction
# Importa `MAX_AMOUNT, format_amount, parse_amount` dal modulo `ledgerlite.domain.money`: rende disponibile la conversione degli importi in centesimi e il relativo limite massimo.
from ledgerlite.domain.money import MAX_AMOUNT, format_amount, parse_amount

# Importa `NOW, TODAY` dal modulo `tests.helpers`: rende disponibili `NOW, TODAY` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.helpers import NOW, TODAY
# Importa `PROPERTY_SETTINGS` dal modulo `tests.property.common`: rende disponibili `PROPERTY_SETTINGS` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.property.common import PROPERTY_SETTINGS


# Usa valori monetari generati automaticamente per verificare che parsing e formattazione siano coerenti e che il segno negativo si comporti in modo simmetrico.
class MoneyProperties(unittest.TestCase):
    """Usa valori monetari generati automaticamente per verificare che parsing e formattazione siano coerenti e che il segno negativo si comporti in modo simmetrico."""
    # Hypothesis genera interi di centesimi entro il limite. Il test formatta il valore in stringa e poi lo rilegge: il numero ottenuto deve coincidere con quello iniziale.
    @PROPERTY_SETTINGS
    @given(st.integers(-MAX_AMOUNT, MAX_AMOUNT))
    def test_format_then_parse_is_identity(self, minor_units):
        """Hypothesis genera interi di centesimi entro il limite. Il test formatta il valore in stringa e poi lo rilegge: il numero ottenuto deve coincidere con quello iniziale."""
        # Confronta il risultato effettivo con quello atteso: `parse_amount(format_amount(minor_units)), minor_units`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(parse_amount(format_amount(minor_units)), minor_units)

    # Genera euro e centesimi, costruisce una stringa canonica a due decimali e verifica che parsing seguito da formattazione restituisca la medesima stringa.
    @PROPERTY_SETTINGS
    @given(st.integers(0, 10**11 - 1), st.integers(0, 99))
    def test_parse_then_format_is_identity_on_canonical_strings(self, whole, cents):
        """Genera euro e centesimi, costruisce una stringa canonica a due decimali e verifica che parsing seguito da formattazione restituisca la medesima stringa."""
        # Valuta l’espressione `f'{whole}.{cents:02d}'` e assegna il risultato a `text`: valuta l’espressione `f'{whole}.{cents:02d}'` e ne memorizza il risultato in `text` per il controllo o l’operazione successiva.
        text = f"{whole}.{cents:02d}"
        # Confronta il risultato effettivo con quello atteso: `format_amount(parse_amount(text)), text`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(format_amount(parse_amount(text)), text)

    # Genera una stringa di importo positivo e la corrispondente con segno meno. Verifica che i valori convertiti siano uno l’opposto dell’altro.
    @PROPERTY_SETTINGS
    @given(st.integers(0, 10**11 - 1), st.integers(0, 99))
    def test_parsing_is_sign_symmetric(self, whole, cents):
        """Genera una stringa di importo positivo e la corrispondente con segno meno. Verifica che i valori convertiti siano uno l’opposto dell’altro."""
        # Valuta l’espressione `f'{whole}.{cents:02d}'` e assegna il risultato a `text`: valuta l’espressione `f'{whole}.{cents:02d}'` e ne memorizza il risultato in `text` per il controllo o l’operazione successiva.
        text = f"{whole}.{cents:02d}"
        # Confronta il risultato effettivo con quello atteso: `parse_amount('-' + text), -parse_amount(text)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(parse_amount("-" + text), -parse_amount(text))

    # Genera importi con una sola cifra dopo il punto decimale e verifica che la cifra sia interpretata come decine di centesimo: per esempio .5 equivale a .50.
    @PROPERTY_SETTINGS
    @given(st.integers(0, 10**11 - 1), st.integers(0, 99))
    def test_a_single_decimal_digit_means_tens_of_cents(self, whole, tenths):
        """Genera importi con una sola cifra dopo il punto decimale e verifica che la cifra sia interpretata come decine di centesimo: per esempio .5 equivale a .50."""
        # Confronta il risultato effettivo con quello atteso: `parse_amount(f'{whole}.{tenths % 10}'), whole * 100 + tenths % 10 * 10`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(parse_amount(f"{whole}.{tenths % 10}"), whole * 100 + (tenths % 10) * 10)


# Genera liste di movimenti con importi diversi e verifica che Transaction venga accettata se e soltanto se la somma con segno è zero.
class TransactionProperties(unittest.TestCase):
    """Genera liste di movimenti con importi diversi e verifica che Transaction venga accettata se e soltanto se la somma con segno è zero."""
    # Hypothesis genera movimenti non nulli, tenta di costruire una Transaction e confronta l’accettazione con la condizione matematica somma degli importi uguale a zero. Verifica entrambe le direzioni: se è bilanciata viene accettata, se non è bilanciata viene rifiutata.
    @PROPERTY_SETTINGS
    @given(st.lists(st.integers(-1000, 1000).filter(lambda n: n != 0), min_size=2, max_size=8))
    def test_a_transaction_is_valid_if_and_only_if_it_is_balanced(self, amounts):
        """Hypothesis genera movimenti non nulli, tenta di costruire una Transaction e confronta l’accettazione con la condizione matematica somma degli importi uguale a zero. Verifica entrambe le direzioni: se è bilanciata viene accettata, se non è bilanciata viene rifiutata."""
        # Salva il risultato in `postings`: conserva tutti i movimenti in una tupla immutabile prima di validare la scrittura. L’espressione valutata è `tuple((Posting(f'acc-{i % 3}', amount) for i, amount in enumerate(amounts)))`.
        postings = tuple(Posting(f"acc-{i % 3}", amount) for i, amount in enumerate(amounts))
        # Esegue il blocco protetto. Se una delle istruzioni solleva un’eccezione, il controllo passa al primo gestore except compatibile; finally, se presente, viene comunque eseguito.
        try:
            # Chiama `Transaction` con gli argomenti `'t', TODAY, 'generated', postings`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            Transaction("t", TODAY, "generated", postings, NOW)
            # Valuta l’espressione `True` e assegna il risultato a `accepted`: imposta il flag al valore vero, indicando che la condizione o lo stato è attivo.
            accepted = True
        # Intercetta l’eccezione `ValidationError`. Il blocco seguente decide come gestirla senza lasciare proseguire il percorso che ha generato l’errore.
        except ValidationError:
            # Valuta l’espressione `False` e assegna il risultato a `accepted`: imposta il flag al valore falso, indicando che la condizione o lo stato non è attivo.
            accepted = False
        # Confronta il risultato effettivo con quello atteso: `accepted, sum(amounts) == 0`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(accepted, sum(amounts) == 0)
