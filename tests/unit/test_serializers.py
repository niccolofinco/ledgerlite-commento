"""Modulo di test unitari. Isola un componente del progetto e controlla i suoi risultati usando input controllati. Le spiegazioni dei singoli test descrivono scenario, operazioni e controlli attesi."""
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest
# Importa `date` dal modulo `datetime`: fornisce tipi per rappresentare date, orari, fusi orari e intervalli temporali.
from datetime import date

# Importa `serializers` dal modulo `ledgerlite.api`: rende disponibili `serializers` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.api import serializers as s
# Importa `ValidationError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import ValidationError
# Importa `Side` dal modulo `ledgerlite.domain.models`: rende disponibili le entità e i tipi contabili usati dal servizio o dal test.
from ledgerlite.domain.models import Side


# Restituisce un dizionario Python che rappresenta il JSON valido di una scrittura: data ISO, descrizione e due movimenti opposti. I test copiano questo modello e cambiano un singolo campo per verificare una specifica validazione.
def valid_payload(**overrides):
    """Restituisce un dizionario Python che rappresenta il JSON valido di una scrittura: data ISO, descrizione e due movimenti opposti. I test copiano questo modello e cambiano un singolo campo per verificare una specifica validazione."""
    # Contiene i campi che il client invierà al server nel corpo JSON della richiesta. Espressione: `{'date': '2026-10-01', 'description': 'Sale', 'postings': [{'account_id': 'a', 'side': 'debit', 'amount': '10.00'}, {'account_id': 'b', 'side': 'credit', 'amount': '10.00'}]}`.
    payload = {
        # Testo letterale `date` usato come valore di questo parametro o elemento.
        "date": "2026-10-01",
        # Testo letterale `description` usato come valore di questo parametro o elemento.
        "description": "Sale",
        # Testo letterale `postings` usato come valore di questo parametro o elemento.
        "postings": [
            # Dati della mappa: la chiave e il valore su questa riga formano una voce del dizionario passato al metodo.
            {"account_id": "a", "side": "debit", "amount": "10.00"},
            # Dati della mappa: la chiave e il valore su questa riga formano una voce del dizionario passato al metodo.
            {"account_id": "b", "side": "credit", "amount": "10.00"},
        ],
    }
    # Unisce al dizionario `payload` le coppie chiave/valore contenute in `overrides`; le chiavi già presenti vengono aggiornate.
    payload.update(overrides)
    # Termina la funzione e restituisce `payload` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return payload


# Verifica che il parser accetti soltanto date reali nel formato ISO AAAA-MM-GG e gestisca correttamente l’assenza di una data facoltativa.
class ParseDateTest(unittest.TestCase):
    """Verifica che il parser accetti soltanto date reali nel formato ISO AAAA-MM-GG e gestisca correttamente l’assenza di una data facoltativa."""
    # Passa al parser una data in formato AAAA-MM-GG e verifica che venga restituito l’oggetto date Python con anno, mese e giorno corrispondenti.
    def test_valid(self):
        """Passa al parser una data in formato AAAA-MM-GG e verifica che venga restituito l’oggetto date Python con anno, mese e giorno corrispondenti."""
        # Confronta il risultato effettivo con quello atteso: `s.parse_date('2026-02-28', 'd'), date(2026, 2, 28)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(s.parse_date("2026-02-28", "d"), date(2026, 2, 28))

    # Prova date senza zeri iniziali, in formato compatto, con giorno inesistente, formato settimana, stringa vuota, None e numero. Il parser deve respingerle tutte con ValidationError.
    def test_invalid(self):
        """Prova date senza zeri iniziali, in formato compatto, con giorno inesistente, formato settimana, stringa vuota, None e numero. Il parser deve respingerle tutte con ValidationError."""
        # Esamina uno alla volta gli elementi di `['2026-2-28', '20261001', '2026-02-30', '2026-W40-1', '', None, 20261001]`. A ogni iterazione `value` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for value in ["2026-2-28", "20261001", "2026-02-30", "2026-W40-1", "", None, 20261001]:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(value=value), self.assertRaises(ValidationError):
                # Chiama `s.parse_date` con gli argomenti `value, 'd'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                s.parse_date(value, "d")

    # Verifica che un parametro data non fornito diventi None e che una data presente venga convertita. Questo consente all’API di distinguere filtro omesso da filtro valorizzato.
    def test_optional(self):
        """Verifica che un parametro data non fornito diventi None e che una data presente venga convertita. Questo consente all’API di distinguere filtro omesso da filtro valorizzato."""
        # Controlla che la ricerca non abbia trovato un oggetto e abbia restituito None: `s.parse_optional_date(None, 'd')`.
        self.assertIsNone(s.parse_optional_date(None, "d"))
        # Confronta il risultato effettivo con quello atteso: `s.parse_optional_date('2026-01-01', 'd'), date(2026, 1, 1)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(s.parse_optional_date("2026-01-01", "d"), date(2026, 1, 1))


# Verifica che i corpi JSON per conto, scrittura e storno siano convertiti in valori Python coerenti. Input incompleti, tipi sbagliati o importi non validi devono generare ValidationError.
class ParseRequestsTest(unittest.TestCase):
    """Verifica che i corpi JSON per conto, scrittura e storno siano convertiti in valori Python coerenti. Input incompleti, tipi sbagliati o importi non validi devono generare ValidationError."""
    # Fornisce un oggetto JSON completo con code, name e type e controlla che il serializer restituisca i tre valori in ordine e come stringhe.
    def test_account_request(self):
        """Fornisce un oggetto JSON completo con code, name e type e controlla che il serializer restituisca i tre valori in ordine e come stringhe."""
        # Confronta il risultato effettivo con quello atteso: `s.parse_account_request({'code': 'CASH', 'name': 'Cash', 'type': 'asset'}), ('CASH', 'Cash', 'asset')`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(
            # Argomento calcolato tramite `s.parse_account_request`: il risultato viene passato alla chiamata esterna.
            s.parse_account_request({"code": "CASH", "name": "Cash", "type": "asset"}),
            # Aggiunge alla raccolta il valore `("CASH", "Cash", "asset")`: valuta l’espressione `("CASH", "Cash", "asset")` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
            ("CASH", "Cash", "asset"),
        )

    # Fornisce un corpo non-oggetto, un oggetto senza campi richiesti e campi con tipo errato. Ogni caso deve essere rifiutato prima che i dati arrivino al servizio.
    def test_account_request_errors(self):
        """Fornisce un corpo non-oggetto, un oggetto senza campi richiesti e campi con tipo errato. Ogni caso deve essere rifiutato prima che i dati arrivino al servizio."""
        # Esamina uno alla volta gli elementi di `[None, [], 'x', {}, {'code': 'A', 'name': 'n'}, {'code': 1, 'name': 'n', 'type': 'asset'}]`. A ogni iterazione `body` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for body in [None, [], "x", {}, {"code": "A", "name": "n"}, {"code": 1, "name": "n", "type": "asset"}]:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(body=body), self.assertRaises(ValidationError):
                # Chiama `s.parse_account_request` con gli argomenti `body`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                s.parse_account_request(body)

    # Converte un payload valido con data, descrizione e due movimenti. Verifica che gli importi decimali diventino centesimi interi e che i lati testuali diventino valori Side corretti.
    def test_transaction_request(self):
        """Converte un payload valido con data, descrizione e due movimenti. Verifica che gli importi decimali diventino centesimi interi e che i lati testuali diventino valori Side corretti."""
        # Valuta l’espressione `s.parse_transaction_request(valid_payload())` e assegna il risultato a `(tx_date, description, postings)`: valuta l’espressione `s.parse_transaction_request(valid_payload())` e ne memorizza il risultato in `(tx_date, description, postings)` per il controllo o l’operazione successiva.
        tx_date, description, postings = s.parse_transaction_request(valid_payload())
        # Confronta il risultato effettivo con quello atteso: `(tx_date, description), (date(2026, 10, 1), 'Sale')`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((tx_date, description), (date(2026, 10, 1), "Sale"))
        # Confronta il risultato effettivo con quello atteso: `[(p.account_id, p.side, p.amount) for p in postings], [('a', Side.DEBIT, 1000), ('b', Side.CREDIT, 1000)]`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([(p.account_id, p.side, p.amount) for p in postings],
                         # Aggiunge alla raccolta il valore `[("a", Side.DEBIT, 1000), ("b", Side.CREDIT, 1000)])`: valuta l’espressione `[("a", Side.DEBIT, 1000), ("b", Side.CREDIT, 1000)])` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                         [("a", Side.DEBIT, 1000), ("b", Side.CREDIT, 1000)])

    # Prova corpo assente, data invalida, descrizione non stringa, lista movimenti errata, elemento non oggetto, ID conto non testuale, lato sconosciuto e importo malformato. Il serializer deve intercettare ogni difetto senza passarlo al servizio.
    def test_transaction_request_errors(self):
        """Prova corpo assente, data invalida, descrizione non stringa, lista movimenti errata, elemento non oggetto, ID conto non testuale, lato sconosciuto e importo malformato. Il serializer deve intercettare ogni difetto senza passarlo al servizio."""
        # Valuta l’espressione `[None, valid_payload(date='yesterday'), valid_payload(date=None), valid_payload(description=5), valid_payload(postings='nope'), valid_payload(postings=['x']), valid_payload(postings=[{'account_id': 1, 'side': 'debit', 'amount': '1.00'}]), valid_payload(postings=[{'account_id': 'a', 'side': 'left', 'amount': '1.00'}]), valid_payload(postings=[{'account_id': 'a', 'side': 'debit', 'amount': 1.0}]), valid_payload(postings=[{'account_id': 'a', 'side': 'debit'}])]` e assegna il risultato a `bad_payloads`: valuta l’espressione `[None, valid_payload(date='yesterday'), valid_payload(date=None), valid_payload(description=5), valid_payload(postings='nope'), valid_payload(postings=['x']), valid_payload(postings=[{'account_id': 1, 'side': 'debit', 'amount': '1.00'}]), valid_payload(postings=[{'account_id': 'a', 'side': 'left', 'amount': '1.00'}]), valid_payload(postings=[{'account_id': 'a', 'side': 'debit', 'amount': 1.0}]), valid_payload(postings=[{'account_id': 'a', 'side': 'debit'}])]` e ne memorizza il risultato in `bad_payloads` per il controllo o l’operazione successiva.
        bad_payloads = [
            # Passa None per indicare che questo valore facoltativo non è stato specificato.
            None,
            # Argomento calcolato tramite `valid_payload`: il risultato viene passato alla chiamata esterna.
            valid_payload(date="yesterday"),
            # Argomento calcolato tramite `valid_payload`: il risultato viene passato alla chiamata esterna.
            valid_payload(date=None),
            # Argomento calcolato tramite `valid_payload`: il risultato viene passato alla chiamata esterna.
            valid_payload(description=5),
            # Argomento calcolato tramite `valid_payload`: il risultato viene passato alla chiamata esterna.
            valid_payload(postings="nope"),
            # Argomento calcolato tramite `valid_payload`: il risultato viene passato alla chiamata esterna.
            valid_payload(postings=["x"]),
            # Argomento calcolato tramite `valid_payload`: il risultato viene passato alla chiamata esterna.
            valid_payload(postings=[{"account_id": 1, "side": "debit", "amount": "1.00"}]),
            # Argomento calcolato tramite `valid_payload`: il risultato viene passato alla chiamata esterna.
            valid_payload(postings=[{"account_id": "a", "side": "left", "amount": "1.00"}]),
            # Argomento calcolato tramite `valid_payload`: il risultato viene passato alla chiamata esterna.
            valid_payload(postings=[{"account_id": "a", "side": "debit", "amount": 1.0}]),
            # Argomento calcolato tramite `valid_payload`: il risultato viene passato alla chiamata esterna.
            valid_payload(postings=[{"account_id": "a", "side": "debit"}]),
        ]
        # Esamina uno alla volta gli elementi di `bad_payloads`. A ogni iterazione `body` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for body in bad_payloads:
            # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
            with self.subTest(body=body), self.assertRaises(ValidationError):
                # Chiama `s.parse_transaction_request` con gli argomenti `body`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                s.parse_transaction_request(body)

    # Verifica corpo assente, oggetto vuoto e oggetto con data/descrizione per lo storno. Controlla inoltre che descrizioni di tipo errato e corpi che non sono oggetti JSON vengano respinti.
    def test_reversal_request(self):
        """Verifica corpo assente, oggetto vuoto e oggetto con data/descrizione per lo storno. Controlla inoltre che descrizioni di tipo errato e corpi che non sono oggetti JSON vengano respinti."""
        # Confronta il risultato effettivo con quello atteso: `s.parse_reversal_request(None), (None, None)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(s.parse_reversal_request(None), (None, None))
        # Confronta il risultato effettivo con quello atteso: `s.parse_reversal_request({}), (None, None)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(s.parse_reversal_request({}), (None, None))
        # Confronta il risultato effettivo con quello atteso: `s.parse_reversal_request({'date': '2026-10-01', 'description': 'oops'}), (date(2026, 10, 1), 'oops')`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(
            # Argomento calcolato tramite `s.parse_reversal_request`: il risultato viene passato alla chiamata esterna.
            s.parse_reversal_request({"date": "2026-10-01", "description": "oops"}),
            # Aggiunge alla raccolta il valore `(date(2026, 10, 1), "oops")`: valuta l’espressione `(date(2026, 10, 1), "oops")` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
            (date(2026, 10, 1), "oops"),
        )
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiama `s.parse_reversal_request` con gli argomenti `{'description': 3}`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            s.parse_reversal_request({"description": 3})
        # Il test apre un contesto che si aspetta l’eccezione `ValidationError`. Le istruzioni interne devono sollevarla: se non accade, il test fallisce; se viene sollevata un’eccezione diversa, il test segnala un errore.
        with self.assertRaises(ValidationError):
            # Chiama `s.parse_reversal_request` con gli argomenti `[]`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            s.parse_reversal_request([])
