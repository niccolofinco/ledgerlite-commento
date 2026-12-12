"""Modulo di test unitari. Isola un componente del progetto e controlla i suoi risultati usando input controllati. Le spiegazioni dei singoli test descrivono scenario, operazioni e controlli attesi."""
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest

# Importa `ValidationError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import ValidationError
# Importa `MAX_AMOUNT, format_amount, parse_amount` dal modulo `ledgerlite.domain.money`: rende disponibile la conversione degli importi in centesimi e il relativo limite massimo.
from ledgerlite.domain.money import MAX_AMOUNT, format_amount, parse_amount


# Raggruppa le prove della conversione da stringhe monetarie a centesimi interi. Controlla i formati accettati, i limiti numerici e il rifiuto di virgole, spazi, troppi decimali e tipi diversi da stringa.
class ParseAmountTest(unittest.TestCase):
    """Raggruppa le prove della conversione da stringhe monetarie a centesimi interi. Controlla i formati accettati, i limiti numerici e il rifiuto di virgole, spazi, troppi decimali e tipi diversi da stringa."""
    # Passa una serie di stringhe monetarie ammesse, incluse una o due cifre decimali, zero, valori negativi e limite massimo. Per ogni stringa confronta i centesimi ottenuti con il valore intero atteso.
    def test_valid_amounts(self):
        """Passa una serie di stringhe monetarie ammesse, incluse una o due cifre decimali, zero, valori negativi e limite massimo. Per ogni stringa confronta i centesimi ottenuti con il valore intero atteso."""
        # Valuta l’espressione `{'0': 0, '0.00': 0, '1': 100, '12.5': 1250, '12.50': 1250, '0.05': 5, '100.99': 10099, '-3.20': -320, '99999999999.99': MAX_AMOUNT}` e assegna il risultato a `cases`: valuta l’espressione `{'0': 0, '0.00': 0, '1': 100, '12.5': 1250, '12.50': 1250, '0.05': 5, '100.99': 10099, '-3.20': -320, '99999999999.99': MAX_AMOUNT}` e ne memorizza il risultato in `cases` per il controllo o l’operazione successiva.
        cases = {
            # Testo letterale `0` usato come valore di questo parametro o elemento.
            "0": 0,
            # Testo letterale `0.00` usato come valore di questo parametro o elemento.
            "0.00": 0,
            # Testo letterale `1` usato come valore di questo parametro o elemento.
            "1": 100,
            # Testo letterale `12.5` usato come valore di questo parametro o elemento.
            "12.5": 1250,
            # Testo letterale `12.50` usato come valore di questo parametro o elemento.
            "12.50": 1250,
            # Testo letterale `0.05` usato come valore di questo parametro o elemento.
            "0.05": 5,
            # Testo letterale `100.99` usato come valore di questo parametro o elemento.
            "100.99": 10099,
            # Testo letterale `-3.20` usato come valore di questo parametro o elemento.
            "-3.20": -320,
            # Testo letterale `99999999999.99` usato come valore di questo parametro o elemento.
            "99999999999.99": MAX_AMOUNT,
        }
        # Esamina uno alla volta gli elementi di `cases.items()`. A ogni iterazione `(text, expected)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for text, expected in cases.items():
            # Entra nel contesto `self.subTest(text=text)` e ne applica le regole di ingresso/uscita. Il contesto gestisce automaticamente la risorsa anche se il blocco termina con un’eccezione.
            with self.subTest(text=text):
                # Confronta il risultato effettivo con quello atteso: `parse_amount(text), expected`. Se i due valori differiscono, il test fallisce e mostra la differenza.
                self.assertEqual(parse_amount(text), expected)

    # Passa formati vietati: stringa vuota, testo, tre decimali, virgola, spazi, notazione scientifica, segno più, cifre non ASCII e valore oltre il limite. Tutti devono produrre ValidationError.
    def test_invalid_amounts(self):
        """Passa formati vietati: stringa vuota, testo, tre decimali, virgola, spazi, notazione scientifica, segno più, cifre non ASCII e valore oltre il limite. Tutti devono produrre ValidationError."""
        # Esamina uno alla volta gli elementi di `['', 'abc', '1.234', '1,50', ' 1.00', '1.00 ', '1e3', '.5', '5.', '+5', '١٢٣', '123456789012', '--1']`. A ogni iterazione `text` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for text in ["", "abc", "1.234", "1,50", " 1.00", "1.00 ", "1e3", ".5", "5.", "+5", "١٢٣",
                     # Testo letterale `123456789012` usato come valore di questo parametro o elemento.
                     "123456789012", "--1"]:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(text=text), self.assertRaises(ValidationError):
                # Chiama `parse_amount` con gli argomenti `text`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                parse_amount(text)

    # Invia a parse_amount numeri, booleani, None e liste. Verifica che la funzione accetti soltanto stringhe decimali, come previsto dal formato JSON dell’API.
    def test_non_string_inputs_are_rejected(self):
        """Invia a parse_amount numeri, booleani, None e liste. Verifica che la funzione accetti soltanto stringhe decimali, come previsto dal formato JSON dell’API."""
        # Esamina uno alla volta gli elementi di `[12.5, 12, None, True, ['1.00']]`. A ogni iterazione `value` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for value in [12.5, 12, None, True, ["1.00"]]:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(value=value), self.assertRaises(ValidationError):
                # Chiama `parse_amount` con gli argomenti `value`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                parse_amount(value)


# Raggruppa le prove della conversione inversa: centesimi interi in stringhe con due decimali. Verifica anche valori negativi, importi piccoli e reversibilità parsing/formattazione.
class FormatAmountTest(unittest.TestCase):
    """Raggruppa le prove della conversione inversa: centesimi interi in stringhe con due decimali. Verifica anche valori negativi, importi piccoli e reversibilità parsing/formattazione."""
    # Controlla la formattazione di centesimi che rappresentano zero, pochi centesimi, euro interi e valori negativi. Ogni risultato deve avere due cifre decimali.
    def test_format(self):
        """Controlla la formattazione di centesimi che rappresentano zero, pochi centesimi, euro interi e valori negativi. Ogni risultato deve avere due cifre decimali."""
        # Valuta l’espressione `{0: '0.00', 5: '0.05', 100: '1.00', 1250: '12.50', -5: '-0.05', -123456: '-1234.56'}` e assegna il risultato a `cases`: valuta l’espressione `{0: '0.00', 5: '0.05', 100: '1.00', 1250: '12.50', -5: '-0.05', -123456: '-1234.56'}` e ne memorizza il risultato in `cases` per il controllo o l’operazione successiva.
        cases = {0: "0.00", 5: "0.05", 100: "1.00", 1250: "12.50", -5: "-0.05", -123456: "-1234.56"}
        # Esamina uno alla volta gli elementi di `cases.items()`. A ogni iterazione `(minor, expected)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for minor, expected in cases.items():
            # Entra nel contesto `self.subTest(minor=minor)` e ne applica le regole di ingresso/uscita. Il contesto gestisce automaticamente la risorsa anche se il blocco termina con un’eccezione.
            with self.subTest(minor=minor):
                # Confronta il risultato effettivo con quello atteso: `format_amount(minor), expected`. Se i due valori differiscono, il test fallisce e mostra la differenza.
                self.assertEqual(format_amount(minor), expected)

    # Per importi scelti, inclusi valori negativi e limite massimo, esegue format_amount e poi parse_amount. Il numero di centesimi ricostruito deve essere identico a quello di partenza.
    def test_roundtrip_examples(self):
        """Per importi scelti, inclusi valori negativi e limite massimo, esegue format_amount e poi parse_amount. Il numero di centesimi ricostruito deve essere identico a quello di partenza."""
        # Esamina uno alla volta gli elementi di `[0, 1, 99, 100, 101, -1, -250, MAX_AMOUNT, -MAX_AMOUNT]`. A ogni iterazione `minor` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for minor in [0, 1, 99, 100, 101, -1, -250, MAX_AMOUNT, -MAX_AMOUNT]:
            # Entra nel contesto `self.subTest(minor=minor)` e ne applica le regole di ingresso/uscita. Il contesto gestisce automaticamente la risorsa anche se il blocco termina con un’eccezione.
            with self.subTest(minor=minor):
                # Confronta il risultato effettivo con quello atteso: `parse_amount(format_amount(minor)), minor`. Se i due valori differiscono, il test fallisce e mostra la differenza.
                self.assertEqual(parse_amount(format_amount(minor)), minor)
