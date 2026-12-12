"""Modulo di test di integrazione. Attraversa più componenti (API, servizio, repository e database) e controlla che collaborino correttamente. Le spiegazioni dei test descrivono richieste, dati e risultati attesi."""

# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest
# Importa `mock` dal modulo `unittest`: fornisce la struttura per organizzare test, preparare dati e verificare risultati o eccezioni.
from unittest import mock

# Importa `create_app` dal modulo `ledgerlite.api`: rende disponibili `create_app` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.api import create_app
# Importa `LedgerError` dal modulo `ledgerlite.domain.errors`: rende disponibili gli errori che distinguono validazione, risorsa assente e conflitto.
from ledgerlite.domain.errors import LedgerError
# Importa `SqliteRepository` dal modulo `ledgerlite.repositories`: rende disponibili `SqliteRepository` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.repositories import SqliteRepository
# Importa `LedgerService` dal modulo `ledgerlite.services`: rende disponibile la logica applicativa che coordina dominio e persistenza.
from ledgerlite.services import LedgerService

# Importa `NOW, SequentialIds` dal modulo `tests.helpers`: rende disponibili `NOW, SequentialIds` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from tests.helpers import NOW, SequentialIds


# Classe base dei test HTTP. Crea un’app Flask con repository in memoria e un client di prova; offre funzioni per creare conti, costruire payload, inviare POST e controllare gli errori JSON.
class ApiTestCase(unittest.TestCase):
    """Classe base dei test HTTP. Crea un’app Flask con repository in memoria e un client di prova; offre funzioni per creare conti, costruire payload, inviare POST e controllare gli errori JSON."""
    # Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati.
    def setUp(self):
        """Metodo di preparazione eseguito da unittest prima di ogni caso della classe. Crea un ambiente isolato e reinizializza i dati condivisi, così un test non dipende dai risultati di quello precedente. Le istruzioni successive specificano quali oggetti e valori vengono preparati."""
        # Contiene il repository appena aperto; nei test SQLite punta allo stesso file temporaneo usato per controllare persistenza e concorrenza. Espressione: `SqliteRepository(':memory:')`.
        repo = SqliteRepository(":memory:")
        # Chiama `self.addCleanup` passando `repo.close`: registra la chiusura o rimozione della risorsa per la fine del test.
        self.addCleanup(repo.close)
        # Crea il servizio applicativo che coordina le richieste del test e il repository configurato. Espressione: `LedgerService(repo, clock=lambda: NOW, id_factory=SequentialIds())`.
        service = LedgerService(repo, clock=lambda: NOW, id_factory=SequentialIds())
        # Valuta l’espressione `create_app(service=service).test_client()` e assegna il risultato a `self.client`: valuta l’espressione `create_app(service=service).test_client()` e ne memorizza il risultato in `self.client` per il controllo o l’operazione successiva.
        self.client = create_app(service=service).test_client()
        # Crea un nuovo account attraverso il servizio, che valida i campi e lo salva nel repository. Il risultato viene assegnato a `self.cash` per essere usato nei passaggi successivi.
        self.cash = self.create_account("CASH", "Cash", "asset")
        # Crea un nuovo account attraverso il servizio, che valida i campi e lo salva nel repository. Il risultato viene assegnato a `self.sales` per essere usato nei passaggi successivi.
        self.sales = self.create_account("SALES", "Sales", "income")

    # Invia una richiesta HTTP POST a /accounts con codice, nome e tipo. Controlla che il server risponda 201 Created, poi restituisce il JSON del conto creato, in modo che altri test possano riutilizzarne ID e dati.
    def create_account(self, code, name, kind):
        """Invia una richiesta HTTP POST a /accounts con codice, nome e tipo. Controlla che il server risponda 201 Created, poi restituisce il JSON del conto creato, in modo che altri test possano riutilizzarne ID e dati."""
        # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `self.client.post('/accounts', json={'code': code, 'name': name, 'type': kind})`.
        response = self.client.post("/accounts", json={"code": code, "name": name, "type": kind})
        # Confronta il risultato effettivo con quello atteso: `response.status_code, 201, response.get_json()`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(response.status_code, 201, response.get_json())
        # Termina la funzione e restituisce `response.get_json()` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return response.get_json()

    # Costruisce il corpo JSON usato per registrare una scrittura: data, descrizione e due movimenti di uguale importo, uno Dare e uno Avere. I parametri consentono di cambiare importo e data; overrides permette di sostituire altri campi per creare input di prova specifici.
    def tx_payload(self, amount="100.00", day="2026-10-01", **overrides):
        """Costruisce il corpo JSON usato per registrare una scrittura: data, descrizione e due movimenti di uguale importo, uno Dare e uno Avere. I parametri consentono di cambiare importo e data; overrides permette di sostituire altri campi per creare input di prova specifici."""
        # Contiene i campi che il client invierà al server nel corpo JSON della richiesta. Espressione: `{'date': day, 'description': 'Sale', 'postings': [{'account_id': self.cash['id'], 'side': 'debit', 'amount': amount}, {'account_id': self.sales['id'], 'side': 'credit', 'amount': amount}]}`.
        payload = {
            # Testo letterale `date` usato come valore di questo parametro o elemento.
            "date": day,
            # Testo letterale `description` usato come valore di questo parametro o elemento.
            "description": "Sale",
            # Testo letterale `postings` usato come valore di questo parametro o elemento.
            "postings": [
                # Dati della mappa: la chiave e il valore su questa riga formano una voce del dizionario passato al metodo.
                {"account_id": self.cash["id"], "side": "debit", "amount": amount},
                # Dati della mappa: la chiave e il valore su questa riga formano una voce del dizionario passato al metodo.
                {"account_id": self.sales["id"], "side": "credit", "amount": amount},
            ],
        }
        # Unisce al dizionario `payload` le coppie chiave/valore contenute in `overrides`; le chiavi già presenti vengono aggiornate.
        payload.update(overrides)
        # Termina la funzione e restituisce `payload` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return payload

    # Invia il payload alla rotta POST /transactions usando il client Flask. Se il chiamante fornisce header HTTP, li inoltra alla richiesta: i test li usano per passare Idempotency-Key e simulare retry. Restituisce l’oggetto Response da controllare.
    def post_tx(self, payload=None, **headers):
        """Invia il payload alla rotta POST /transactions usando il client Flask. Se il chiamante fornisce header HTTP, li inoltra alla richiesta: i test li usano per passare Idempotency-Key e simulare retry. Restituisce l’oggetto Response da controllare."""
        # Termina la funzione e restituisce `self.client.post('/transactions', json=payload or self.tx_payload(), headers=headers)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
        return self.client.post("/transactions", json=payload or self.tx_payload(), headers=headers)

    # Controlla una risposta di errore dell’API: confronta il codice HTTP e verifica che il JSON contenga il codice applicativo atteso dentro la struttura error. In questo modo ogni errore mantiene lo stesso formato per il client.
    def assert_error(self, response, status, code):
        """Controlla una risposta di errore dell’API: confronta il codice HTTP e verifica che il JSON contenga il codice applicativo atteso dentro la struttura error. In questo modo ogni errore mantiene lo stesso formato per il client."""
        # Confronta il risultato effettivo con quello atteso: `response.status_code, status, response.get_json()`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(response.status_code, status, response.get_json())
        # Confronta il risultato effettivo con quello atteso: `response.get_json()['error']['code'], code`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(response.get_json()["error"]["code"], code)


# Raggruppa i test dell’endpoint di salute e della gestione uniforme degli errori HTTP e di dominio.
class HealthAndErrorsTest(ApiTestCase):
    """Raggruppa i test dell’endpoint di salute e della gestione uniforme degli errori HTTP e di dominio."""
    # Invia GET /health tramite il client Flask. Verifica risposta HTTP 200 e JSON con stato ok, lo stesso controllo usato dal container per capire se il servizio è pronto.
    def test_health(self):
        """Invia GET /health tramite il client Flask. Verifica risposta HTTP 200 e JSON con stato ok, lo stesso controllo usato dal container per capire se il servizio è pronto."""
        # Confronta il risultato effettivo con quello atteso: `self.client.get('/health').get_json(), {'status': 'ok'}`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.client.get("/health").get_json(), {"status": "ok"})

    # Richiede un percorso che non esiste. Flask deve rispondere 404, ma il gestore applicativo deve restituire il formato JSON uniforme invece della pagina HTML predefinita.
    def test_unknown_route_returns_json_404(self):
        """Richiede un percorso che non esiste. Flask deve rispondere 404, ma il gestore applicativo deve restituire il formato JSON uniforme invece della pagina HTML predefinita."""
        # Chiama `self.assert_error` con gli argomenti `self.client.get('/nope'), 404, 'not_found'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.get("/nope"), 404, "not_found")

    # Invia a un endpoint esistente un metodo HTTP non previsto. Verifica il codice 405 e il formato JSON comune degli errori.
    def test_wrong_method_returns_json_405(self):
        """Invia a un endpoint esistente un metodo HTTP non previsto. Verifica il codice 405 e il formato JSON comune degli errori."""
        # Chiama `self.assert_error` con gli argomenti `self.client.delete('/accounts'), 405, 'method_not_allowed'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.delete("/accounts"), 405, "method_not_allowed")

    # Recupera il servizio collegato all’app di test e sostituisce temporaneamente list_accounts con una funzione che solleva LedgerError generico. Richiede poi GET /accounts e verifica che l’errore non classificato venga tradotto in HTTP 500 con codice JSON ledger_error.
    def test_unmapped_domain_error_becomes_a_500(self):
        """Recupera il servizio collegato all’app di test e sostituisce temporaneamente list_accounts con una funzione che solleva LedgerError generico. Richiede poi GET /accounts e verifica che l’errore non classificato venga tradotto in HTTP 500 con codice JSON ledger_error."""
        # Crea il servizio applicativo che coordina le richieste del test e il repository configurato. Espressione: `self.client.application.extensions['ledger_service']`.
        service = self.client.application.extensions["ledger_service"]
        # Sostituisce temporaneamente il metodo indicato con il comportamento artificiale del test. All’uscita dal blocco il mock ripristina automaticamente il metodo originale. Contesto: `mock.patch.object(service, 'list_accounts', side_effect=LedgerError('boom'))`.
        with mock.patch.object(service, "list_accounts", side_effect=LedgerError("boom")):
            # Chiama `self.assert_error` con gli argomenti `self.client.get('/accounts'), 500, 'ledger_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            self.assert_error(self.client.get("/accounts"), 500, "ledger_error")

    # Invia a una rotta che richiede JSON un corpo vuoto e un contenuto non JSON. Entrambi devono essere rifiutati con risposta HTTP di validazione.
    def test_empty_and_non_json_bodies_are_rejected(self):
        """Invia a una rotta che richiede JSON un corpo vuoto e un contenuto non JSON. Entrambi devono essere rifiutati con risposta HTTP di validazione."""
        # Chiama `self.assert_error` con gli argomenti `self.client.post('/transactions'), 422, 'validation_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.post("/transactions"), 422, "validation_error")
        # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `self.client.post('/accounts', data='not json', content_type='text/plain')`.
        response = self.client.post("/accounts", data="not json", content_type="text/plain")
        # Chiama `self.assert_error` con gli argomenti `response, 422, 'validation_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(response, 422, "validation_error")
        # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `self.client.post('/accounts', data='{broken', content_type='application/json')`.
        response = self.client.post("/accounts", data="{broken", content_type="application/json")
        # Chiama `self.assert_error` con gli argomenti `response, 422, 'validation_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(response, 422, "validation_error")


# Verifica tramite HTTP creazione, lettura, elenco ed eventuale disattivazione dei conti, compreso il rifiuto di chiudere un conto con saldo non nullo.
class AccountsApiTest(ApiTestCase):
    """Verifica tramite HTTP creazione, lettura, elenco ed eventuale disattivazione dei conti, compreso il rifiuto di chiudere un conto con saldo non nullo."""
    # Crea un conto con POST /accounts e controlla status 201, header Location, campi JSON e lato normale coerente con il tipo di conto.
    def test_create_returns_201_location_and_normal_side(self):
        """Crea un conto con POST /accounts e controlla status 201, header Location, campi JSON e lato normale coerente con il tipo di conto."""
        # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `self.client.post('/accounts', json={'code': 'RENT', 'name': 'Rent', 'type': 'expense'})`.
        response = self.client.post("/accounts", json={"code": "RENT", "name": "Rent", "type": "expense"})
        # Contiene il corpo JSON già decodificato della risposta HTTP. Espressione: `response.get_json()`.
        body = response.get_json()
        # Confronta il risultato effettivo con quello atteso: `response.status_code, 201`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(response.status_code, 201)
        # Verifica che il risultato sia True: `response.headers['Location'].endswith(f"/accounts/{body['id']}")`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(response.headers["Location"].endswith(f"/accounts/{body['id']}"))
        # Confronta il risultato effettivo con quello atteso: `(body['normal_side'], body['active']), ('debit', True)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((body["normal_side"], body["active"]), ("debit", True))

    # Crea più conti, recupera un conto con GET puntuale e richiede poi l’elenco completo. Controlla che entrambi gli endpoint restituiscano gli oggetti attesi.
    def test_get_and_list(self):
        """Crea più conti, recupera un conto con GET puntuale e richiede poi l’elenco completo. Controlla che entrambi gli endpoint restituiscano gli oggetti attesi."""
        # Confronta il risultato effettivo con quello atteso: `self.client.get(f"/accounts/{self.cash['id']}").get_json(), self.cash`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.client.get(f"/accounts/{self.cash['id']}").get_json(), self.cash)
        # Confronta il risultato effettivo con quello atteso: `[a['code'] for a in self.client.get('/accounts').get_json()], ['CASH', 'SALES']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([a["code"] for a in self.client.get("/accounts").get_json()], ["CASH", "SALES"])

    # Invia quattro richieste non valide: codice conto duplicato, codice con formato errato, tipo di conto sconosciuto e lettura di un ID inesistente. Verifica che il server distingua conflitto (409), validazione (422) e risorsa assente (404).
    def test_errors(self):
        """Invia quattro richieste non valide: codice conto duplicato, codice con formato errato, tipo di conto sconosciuto e lettura di un ID inesistente. Verifica che il server distingua conflitto (409), validazione (422) e risorsa assente (404)."""
        # Chiama `self.assert_error` con gli argomenti `self.client.post('/accounts', json={'code': 'CASH', 'name': 'x', 'type': 'asset'}), 409, 'conflict'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.post("/accounts", json={"code": "CASH", "name": "x", "type": "asset"}), 409, "conflict")
        # Chiama `self.assert_error` con gli argomenti `self.client.post('/accounts', json={'code': 'bad code', 'name': 'x', 'type': 'asset'}), 422, 'validation_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.post("/accounts", json={"code": "bad code", "name": "x", "type": "asset"}), 422, "validation_error")
        # Chiama `self.assert_error` con gli argomenti `self.client.post('/accounts', json={'code': 'X', 'name': 'x', 'type': 'wrong'}), 422, 'validation_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.post("/accounts", json={"code": "X", "name": "x", "type": "wrong"}), 422, "validation_error")
        # Chiama `self.assert_error` con gli argomenti `self.client.get('/accounts/ghost'), 404, 'not_found'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.get("/accounts/ghost"), 404, "not_found")

    # Crea un conto vuoto e chiama l’endpoint di disattivazione. La risposta deve confermare active=false.
    def test_deactivate(self):
        """Crea un conto vuoto e chiama l’endpoint di disattivazione. La risposta deve confermare active=false."""
        # Crea un nuovo account attraverso il servizio, che valida i campi e lo salva nel repository. Il risultato viene assegnato a `empty` per essere usato nei passaggi successivi.
        empty = self.create_account("OLD", "Old", "asset")
        # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `self.client.post(f"/accounts/{empty['id']}/deactivate")`.
        response = self.client.post(f"/accounts/{empty['id']}/deactivate")
        # Confronta il risultato effettivo con quello atteso: `(response.status_code, response.get_json()['active']), (200, False)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((response.status_code, response.get_json()["active"]), (200, False))

    # Registra un movimento su un conto, lasciandolo con saldo non nullo, e prova a disattivarlo via HTTP. L’API deve restituire 409 Conflict.
    def test_cannot_deactivate_account_with_balance(self):
        """Registra un movimento su un conto, lasciandolo con saldo non nullo, e prova a disattivarlo via HTTP. L’API deve restituire 409 Conflict."""
        # Chiama `self.post_tx` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.post_tx()
        # Chiama `self.assert_error` con gli argomenti `self.client.post(f"/accounts/{self.cash['id']}/deactivate"), 409, 'conflict'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.post(f"/accounts/{self.cash['id']}/deactivate"), 409, "conflict")

    # Disattiva un conto e poi invia una scrittura che lo cita. La rotta deve restituire 409 perché non si possono effettuare nuovi movimenti su un conto inattivo.
    def test_cannot_post_to_deactivated_account(self):
        """Disattiva un conto e poi invia una scrittura che lo cita. La rotta deve restituire 409 perché non si possono effettuare nuovi movimenti su un conto inattivo."""
        # Crea un nuovo account attraverso il servizio, che valida i campi e lo salva nel repository. Il risultato viene assegnato a `empty` per essere usato nei passaggi successivi.
        empty = self.create_account("OLD", "Old", "asset")
        # Chiama `self.client.post` con gli argomenti `f"/accounts/{empty['id']}/deactivate"`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.client.post(f"/accounts/{empty['id']}/deactivate")
        # Contiene i campi che il client invierà al server nel corpo JSON della richiesta. Espressione: `self.tx_payload()`.
        payload = self.tx_payload()
        # Valuta l’espressione `empty['id']` e assegna il risultato a `payload['postings'][0]['account_id']`: valuta l’espressione `empty['id']` e ne memorizza il risultato in `payload['postings'][0]['account_id']` per il controllo o l’operazione successiva.
        payload["postings"][0]["account_id"] = empty["id"]
        # Chiama `self.assert_error` con gli argomenti `self.post_tx(payload), 409, 'conflict'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.post_tx(payload), 409, "conflict")


# Verifica attraverso le rotte HTTP la registrazione, il recupero, la validazione, l’idempotenza, i filtri e la paginazione delle scritture.
class TransactionsApiTest(ApiTestCase):
    """Verifica attraverso le rotte HTTP la registrazione, il recupero, la validazione, l’idempotenza, i filtri e la paginazione delle scritture."""
    # Crea due conti e una scrittura tramite POST, quindi usa GET con l’ID restituito. Verifica che il JSON recuperato corrisponda ai dati registrati.
    def test_create_and_fetch(self):
        """Crea due conti e una scrittura tramite POST, quindi usa GET con l’ID restituito. Verifica che il JSON recuperato corrisponda ai dati registrati."""
        # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `self.post_tx()`.
        response = self.post_tx()
        # Contiene il corpo JSON già decodificato della risposta HTTP. Espressione: `response.get_json()`.
        body = response.get_json()
        # Confronta il risultato effettivo con quello atteso: `response.status_code, 201`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(response.status_code, 201)
        # Confronta il risultato effettivo con quello atteso: `body['postings'][0], {'account_id': self.cash['id'], 'side': 'debit', 'amount': '100.00'}`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(body["postings"][0], {"account_id": self.cash["id"], "side": "debit", "amount": "100.00"})
        # Verifica che il risultato sia True: `response.headers['Location'].endswith(f"/transactions/{body['id']}")`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(response.headers["Location"].endswith(f"/transactions/{body['id']}"))
        # Confronta il risultato effettivo con quello atteso: `self.client.get(f"/transactions/{body['id']}").get_json(), body`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.client.get(f"/transactions/{body['id']}").get_json(), body)

    # Invia payload con campi o valori che violano formato, numero dei movimenti o quadratura. Controlla che ValidationError diventi una risposta HTTP 422.
    def test_validation_errors(self):
        """Invia payload con campi o valori che violano formato, numero dei movimenti o quadratura. Controlla che ValidationError diventi una risposta HTTP 422."""
        # Valuta l’espressione `self.tx_payload()` e assegna il risultato a `unbalanced`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        unbalanced = self.tx_payload()
        # Valuta l’espressione `'99.99'` e assegna il risultato a `unbalanced['postings'][1]['amount']`: usa il testo letterale '99.99', cioè il valore costante previsto per questo campo.
        unbalanced["postings"][1]["amount"] = "99.99"
        # Valuta l’espressione `{'unbalanced': unbalanced, 'single posting': self.tx_payload(postings=self.tx_payload()['postings'][:1]), 'future date': self.tx_payload(day='2026-10-06'), 'bad amount': self.tx_payload(amount='1.999'), 'zero amount': self.tx_payload(amount='0.00'), 'negative amount': self.tx_payload(amount='-5.00'), 'bad date': self.tx_payload(day='05/10/2026')}` e assegna il risultato a `cases`: valuta l’espressione `{'unbalanced': unbalanced, 'single posting': self.tx_payload(postings=self.tx_payload()['postings'][:1]), 'future date': self.tx_payload(day='2026-10-06'), 'bad amount': self.tx_payload(amount='1.999'), 'zero amount': self.tx_payload(amount='0.00'), 'negative amount': self.tx_payload(amount='-5.00'), 'bad date': self.tx_payload(day='05/10/2026')}` e ne memorizza il risultato in `cases` per il controllo o l’operazione successiva.
        cases = {
            # Testo letterale `unbalanced` usato come valore di questo parametro o elemento.
            "unbalanced": unbalanced,
            # Testo letterale `single posting` usato come valore di questo parametro o elemento.
            "single posting": self.tx_payload(postings=self.tx_payload()["postings"][:1]),
            # Testo letterale `future date` usato come valore di questo parametro o elemento.
            "future date": self.tx_payload(day="2026-10-06"),
            # Testo letterale `bad amount` usato come valore di questo parametro o elemento.
            "bad amount": self.tx_payload(amount="1.999"),
            # Testo letterale `zero amount` usato come valore di questo parametro o elemento.
            "zero amount": self.tx_payload(amount="0.00"),
            # Testo letterale `negative amount` usato come valore di questo parametro o elemento.
            "negative amount": self.tx_payload(amount="-5.00"),
            # Testo letterale `bad date` usato come valore di questo parametro o elemento.
            "bad date": self.tx_payload(day="05/10/2026"),
        }
        # Esamina uno alla volta gli elementi di `cases.items()`. A ogni iterazione `(name, payload)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for name, payload in cases.items():
            # Entra nel contesto `self.subTest(name)` e ne applica le regole di ingresso/uscita. Il contesto gestisce automaticamente la risorsa anche se il blocco termina con un’eccezione.
            with self.subTest(name):
                # Chiama `self.assert_error` con gli argomenti `self.post_tx(payload), 422, 'validation_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                self.assert_error(self.post_tx(payload), 422, "validation_error")
        # Confronta il risultato effettivo con quello atteso: `self.client.get('/transactions').get_json(), []`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(self.client.get("/transactions").get_json(), [])

    # Prepara una scrittura valida e sostituisce l’ID del conto Dare con un valore inesistente. Quando il client invia POST /transactions, il servizio rileva il conto mancante e l’API deve rispondere 404 not_found.
    def test_unknown_account_is_404(self):
        """Prepara una scrittura valida e sostituisce l’ID del conto Dare con un valore inesistente. Quando il client invia POST /transactions, il servizio rileva il conto mancante e l’API deve rispondere 404 not_found."""
        # Contiene i campi che il client invierà al server nel corpo JSON della richiesta. Espressione: `self.tx_payload()`.
        payload = self.tx_payload()
        # Valuta l’espressione `'ghost'` e assegna il risultato a `payload['postings'][0]['account_id']`: usa il testo letterale 'ghost', cioè il valore costante previsto per questo campo.
        payload["postings"][0]["account_id"] = "ghost"
        # Chiama `self.assert_error` con gli argomenti `self.post_tx(payload), 404, 'not_found'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.post_tx(payload), 404, "not_found")

    # Richiede con GET il dettaglio di una Transaction identificata da un ID inesistente. Verifica che NotFoundError venga tradotto in HTTP 404.
    def test_unknown_transaction_is_404(self):
        """Richiede con GET il dettaglio di una Transaction identificata da un ID inesistente. Verifica che NotFoundError venga tradotto in HTTP 404."""
        # Chiama `self.assert_error` con gli argomenti `self.client.get('/transactions/ghost'), 404, 'not_found'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.get("/transactions/ghost"), 404, "not_found")

    # Invia due volte la stessa richiesta con la medesima Idempotency-Key. La prima risposta deve essere 201, la seconda 200, e il contenuto deve identificare la stessa Transaction.
    def test_idempotency_key(self):
        """Invia due volte la stessa richiesta con la medesima Idempotency-Key. La prima risposta deve essere 201, la seconda 200, e il contenuto deve identificare la stessa Transaction."""
        # Contiene il risultato della prima richiesta, che deve creare la scrittura. Espressione: `self.post_tx(**{'Idempotency-Key': 'abc'})`.
        first = self.post_tx(**{"Idempotency-Key": "abc"})
        # Contiene il risultato del secondo invio con la stessa chiave: deve riferirsi alla scrittura già esistente. Espressione: `self.post_tx(**{'Idempotency-Key': 'abc'})`.
        replay = self.post_tx(**{"Idempotency-Key": "abc"})
        # Confronta il risultato effettivo con quello atteso: `(first.status_code, replay.status_code), (201, 200)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((first.status_code, replay.status_code), (201, 200))
        # Confronta il risultato effettivo con quello atteso: `first.get_json()['id'], replay.get_json()['id']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(first.get_json()["id"], replay.get_json()["id"])
        # Confronta il risultato effettivo con quello atteso: `len(self.client.get('/transactions').get_json()), 1`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(self.client.get("/transactions").get_json()), 1)

    # Riutilizza una chiave già usata cambiando il contenuto del payload. L’API deve restituire 409 perché una chiave non può identificare due operazioni differenti.
    def test_idempotency_key_reuse_with_other_payload_is_409(self):
        """Riutilizza una chiave già usata cambiando il contenuto del payload. L’API deve restituire 409 perché una chiave non può identificare due operazioni differenti."""
        # Chiama `self.post_tx` con gli argomenti ``; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.post_tx(**{"Idempotency-Key": "abc"})
        # Chiama `self.assert_error` con gli argomenti `self.post_tx(self.tx_payload(amount='5.00'), **{'Idempotency-Key': 'abc'}), 409, 'conflict'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.post_tx(self.tx_payload(amount="5.00"), **{"Idempotency-Key": "abc"}), 409, "conflict")

    # Registra tre scritture con date consecutive. Verifica che l’elenco sia ordinato per data, che limit=2 restituisca due righe, che offset=2 mostri la terza, che l’intervallo con data iniziale/finale uguali restituisca una sola scrittura e che il filtro per conto restituisca tutte e tre.
    def test_listing_filters_and_pagination(self):
        """Registra tre scritture con date consecutive. Verifica che l’elenco sia ordinato per data, che limit=2 restituisca due righe, che offset=2 mostri la terza, che l’intervallo con data iniziale/finale uguali restituisca una sola scrittura e che il filtro per conto restituisca tutte e tre."""
        # Esamina uno alla volta gli elementi di `('2026-09-01', '2026-09-02', '2026-09-03')`. A ogni iterazione `day` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for day in ("2026-09-01", "2026-09-02", "2026-09-03"):
            # Chiama `self.post_tx` con gli argomenti `self.tx_payload(day=day)`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            self.post_tx(self.tx_payload(day=day))
        # Valuta l’espressione `lambda query: self.client.get(f'/transactions?{query}').get_json()` e assegna il risultato a `listing`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
        listing = lambda query: self.client.get(f"/transactions?{query}").get_json()  # noqa: E731: Ruff non segnala questa lambda perché nei test è utile una funzione breve e deterministica.
        # Confronta il risultato effettivo con quello atteso: `[t['date'] for t in listing('')], ['2026-09-01', '2026-09-02', '2026-09-03']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([t["date"] for t in listing("")], ["2026-09-01", "2026-09-02", "2026-09-03"])
        # Confronta il risultato effettivo con quello atteso: `len(listing('limit=2')), 2`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(listing("limit=2")), 2)
        # Confronta il risultato effettivo con quello atteso: `listing('limit=2&offset=2')[0]['date'], '2026-09-03'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(listing("limit=2&offset=2")[0]["date"], "2026-09-03")
        # Confronta il risultato effettivo con quello atteso: `len(listing('date_from=2026-09-02&date_to=2026-09-02')), 1`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(listing("date_from=2026-09-02&date_to=2026-09-02")), 1)
        # Confronta il risultato effettivo con quello atteso: `len(listing(f"account_id={self.cash['id']}")), 3`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(len(listing(f"account_id={self.cash['id']}")), 3)

    # Invia richieste GET /transactions con parametri non validi: limite non numerico, limite zero, offset negativo, data malformata e ID conto inesistente. Controlla che i primi quattro casi producano 422 e il conto mancante produca 404.
    def test_listing_errors(self):
        """Invia richieste GET /transactions con parametri non validi: limite non numerico, limite zero, offset negativo, data malformata e ID conto inesistente. Controlla che i primi quattro casi producano 422 e il conto mancante produca 404."""
        # Esamina uno alla volta gli elementi di `[('limit=abc', 422), ('limit=0', 422), ('offset=-1', 422), ('date_from=oops', 422), ('account_id=ghost', 404)]`. A ogni iterazione `(query, status)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
        for query, status in [("limit=abc", 422), ("limit=0", 422), ("offset=-1", 422),
                              # Aggiunge alla raccolta il valore `("date_from=oops", 422), ("account_id=ghost", 404)]:`: valuta l’espressione `("date_from=oops", 422), ("account_id=ghost", 404)]:` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                              ("date_from=oops", 422), ("account_id=ghost", 404)]:
            # Entra nel contesto `self.subTest(query=query)` e ne applica le regole di ingresso/uscita. Il contesto gestisce automaticamente la risorsa anche se il blocco termina con un’eccezione.
            with self.subTest(query=query):
                # Confronta il risultato effettivo con quello atteso: `self.client.get(f'/transactions?{query}').status_code, status`. Se i due valori differiscono, il test fallisce e mostra la differenza.
                self.assertEqual(self.client.get(f"/transactions?{query}").status_code, status)


# Verifica la creazione di storni tramite API, sia con corpo vuoto sia con data e descrizione personalizzate, e controlla gli errori per storni non ammessi.
class ReversalApiTest(ApiTestCase):
    """Verifica la creazione di storni tramite API, sia con corpo vuoto sia con data e descrizione personalizzate, e controlla gli errori per storni non ammessi."""
    # Invia una richiesta di storno senza corpo JSON. Il servizio sceglie data e descrizione predefinite, crea una nuova Transaction e la rotta risponde 201.
    def test_reverse_with_empty_body(self):
        """Invia una richiesta di storno senza corpo JSON. Il servizio sceglie data e descrizione predefinite, crea una nuova Transaction e la rotta risponde 201."""
        # Contiene la rappresentazione JSON della scrittura originale, in modo da confrontarla con la risposta dello storno o con il replay. Espressione: `self.post_tx().get_json()`.
        original = self.post_tx().get_json()
        # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `self.client.post(f"/transactions/{original['id']}/reverse")`.
        response = self.client.post(f"/transactions/{original['id']}/reverse")
        # Contiene il corpo JSON già decodificato della risposta HTTP. Espressione: `response.get_json()`.
        body = response.get_json()
        # Confronta il risultato effettivo con quello atteso: `response.status_code, 201`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(response.status_code, 201)
        # Confronta il risultato effettivo con quello atteso: `body['reverses'], original['id']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(body["reverses"], original["id"])
        # Confronta il risultato effettivo con quello atteso: `[p['side'] for p in body['postings']], ['credit', 'debit']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([p["side"] for p in body["postings"]], ["credit", "debit"])
        # Valuta l’espressione `self.client.get(f"/accounts/{self.cash['id']}/balance").get_json()` e assegna il risultato a `balance`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
        balance = self.client.get(f"/accounts/{self.cash['id']}/balance").get_json()
        # Confronta il risultato effettivo con quello atteso: `balance['balance'], '0.00'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(balance["balance"], "0.00")

    # Invia la richiesta di storno con data e descrizione nel JSON. Verifica che il server utilizzi e restituisca i valori personalizzati.
    def test_reverse_with_body(self):
        """Invia la richiesta di storno con data e descrizione nel JSON. Verifica che il server utilizzi e restituisca i valori personalizzati."""
        # Contiene la rappresentazione JSON della scrittura originale, in modo da confrontarla con la risposta dello storno o con il replay. Espressione: `self.post_tx().get_json()`.
        original = self.post_tx().get_json()
        # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `self.client.post(f"/transactions/{original['id']}/reverse", json={'date': '2026-10-02', 'description': 'Mistake'})`.
        response = self.client.post(
            # Parametro `json`: Valore assegnato al parametro `json` della chiamata.
            f"/transactions/{original['id']}/reverse", json={"date": "2026-10-02", "description": "Mistake"}
        )
        # Confronta il risultato effettivo con quello atteso: `(response.get_json()['date'], response.get_json()['description']), ('2026-10-02', 'Mistake')`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((response.get_json()["date"], response.get_json()["description"]), ("2026-10-02", "Mistake"))

    # Crea una scrittura e la stornia; poi riprova a stornare l’originale e controlla il conflitto 409. Verifica inoltre che uno storno di una scrittura inesistente produca 404 e che uno storno con data precedente all’originale produca 422.
    def test_errors(self):
        """Crea una scrittura e la stornia; poi riprova a stornare l’originale e controlla il conflitto 409. Verifica inoltre che uno storno di una scrittura inesistente produca 404 e che uno storno con data precedente all’originale produca 422."""
        # Contiene la rappresentazione JSON della scrittura originale, in modo da confrontarla con la risposta dello storno o con il replay. Espressione: `self.post_tx().get_json()`.
        original = self.post_tx().get_json()
        # Chiama `self.client.post` con gli argomenti `f"/transactions/{original['id']}/reverse"`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.client.post(f"/transactions/{original['id']}/reverse")
        # Chiama `self.assert_error` con gli argomenti `self.client.post(f"/transactions/{original['id']}/reverse"), 409, 'conflict'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.post(f"/transactions/{original['id']}/reverse"), 409, "conflict")
        # Chiama `self.assert_error` con gli argomenti `self.client.post('/transactions/ghost/reverse'), 404, 'not_found'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.post("/transactions/ghost/reverse"), 404, "not_found")
        # Valuta l’espressione `self.post_tx(self.tx_payload(amount='7.00')).get_json()` e assegna il risultato a `other`: riutilizza il valore già memorizzato nell’attributo, senza modificarlo.
        other = self.post_tx(self.tx_payload(amount="7.00")).get_json()
        # Chiama `self.assert_error` con gli argomenti `self.client.post(f"/transactions/{other['id']}/reverse", json={'date': '2026-09-01'}), 422, 'validation_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(
            # Argomento calcolato tramite `self.client.post`: il risultato viene passato alla chiamata esterna.
            self.client.post(f"/transactions/{other['id']}/reverse", json={"date": "2026-09-01"}), 422, "validation_error"
        )


# Verifica che saldo, estratto conto e bilancio di verifica vengano restituiti dall’API in JSON con gli importi e i totali corretti.
class ReportsApiTest(ApiTestCase):
    """Verifica che saldo, estratto conto e bilancio di verifica vengano restituiti dall’API in JSON con gli importi e i totali corretti."""
    # Registra movimenti tramite HTTP e richiede saldo, estratto conto e bilancio di verifica. Confronta i report JSON con i risultati attesi per le scritture eseguite.
    def test_balance_statement_and_trial_balance(self):
        """Registra movimenti tramite HTTP e richiede saldo, estratto conto e bilancio di verifica. Confronta i report JSON con i risultati attesi per le scritture eseguite."""
        # Chiama `self.post_tx` con gli argomenti `self.tx_payload(amount='100.00', day='2026-09-01')`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.post_tx(self.tx_payload(amount="100.00", day="2026-09-01"))
        # Chiama `self.post_tx` con gli argomenti `self.tx_payload(amount='50.50', day='2026-09-10')`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.post_tx(self.tx_payload(amount="50.50", day="2026-09-10"))

        # Valuta l’espressione `self.client.get(f"/accounts/{self.cash['id']}/balance").get_json()` e assegna il risultato a `balance`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
        balance = self.client.get(f"/accounts/{self.cash['id']}/balance").get_json()
        # Confronta il risultato effettivo con quello atteso: `(balance['balance'], balance['normal_side'], balance['as_of']), ('150.50', 'debit', None)`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((balance["balance"], balance["normal_side"], balance["as_of"]), ("150.50", "debit", None))
        # Valuta l’espressione `self.client.get(f"/accounts/{self.cash['id']}/balance?as_of=2026-09-05").get_json()` e assegna il risultato a `earlier`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
        earlier = self.client.get(f"/accounts/{self.cash['id']}/balance?as_of=2026-09-05").get_json()
        # Confronta il risultato effettivo con quello atteso: `(earlier['balance'], earlier['as_of']), ('100.00', '2026-09-05')`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((earlier["balance"], earlier["as_of"]), ("100.00", "2026-09-05"))

        # Valuta l’espressione `self.client.get(f"/accounts/{self.sales['id']}/statement?date_from=2026-09-05").get_json()` e assegna il risultato a `statement`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
        statement = self.client.get(f"/accounts/{self.sales['id']}/statement?date_from=2026-09-05").get_json()
        # Confronta il risultato effettivo con quello atteso: `statement['opening_balance'], '100.00'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(statement["opening_balance"], "100.00")
        # Confronta il risultato effettivo con quello atteso: `statement['closing_balance'], '150.50'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(statement["closing_balance"], "150.50")
        # Confronta il risultato effettivo con quello atteso: `[(line['side'], line['amount'], line['running_balance']) for line in statement['lines']], [('credit', '50.50', '150.50')]`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([(line["side"], line["amount"], line["running_balance"]) for line in statement["lines"]],
                         # Aggiunge alla raccolta il valore `[("credit", "50.50", "150.50")])`: valuta l’espressione `[("credit", "50.50", "150.50")])` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                         [("credit", "50.50", "150.50")])

        # Valuta l’espressione `self.client.get('/reports/trial-balance').get_json()` e assegna il risultato a `report`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
        report = self.client.get("/reports/trial-balance").get_json()
        # Verifica che il risultato sia True: `report['balanced']`. Il test fallisce se l’espressione restituisce False.
        self.assertTrue(report["balanced"])
        # Confronta il risultato effettivo con quello atteso: `(report['total_debit'], report['total_credit']), ('150.50', '150.50')`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual((report["total_debit"], report["total_credit"]), ("150.50", "150.50"))
        # Confronta il risultato effettivo con quello atteso: `[r['code'] for r in report['rows']], ['CASH', 'SALES']`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual([r["code"] for r in report["rows"]], ["CASH", "SALES"])
        # Valuta l’espressione `self.client.get('/reports/trial-balance?as_of=2026-09-05').get_json()` e assegna il risultato a `as_of`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
        as_of = self.client.get("/reports/trial-balance?as_of=2026-09-05").get_json()
        # Confronta il risultato effettivo con quello atteso: `as_of['total_debit'], '100.00'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(as_of["total_debit"], "100.00")

    # Interroga saldo ed estratto conto con ID di conto inesistente e controlla 404. Passa poi una data malformata e un intervallo con inizio successivo alla fine e controlla 422. Infine disattiva un conto e verifica che la richiesta di estratto per quel conto venga gestita secondo la regola del servizio.
    def test_report_errors(self):
        """Interroga saldo ed estratto conto con ID di conto inesistente e controlla 404. Passa poi una data malformata e un intervallo con inizio successivo alla fine e controlla 422. Infine disattiva un conto e verifica che la richiesta di estratto per quel conto venga gestita secondo la regola del servizio."""
        # Chiama `self.assert_error` con gli argomenti `self.client.get('/accounts/ghost/balance'), 404, 'not_found'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.get("/accounts/ghost/balance"), 404, "not_found")
        # Chiama `self.assert_error` con gli argomenti `self.client.get(f"/accounts/{self.cash['id']}/balance?as_of=x"), 422, 'validation_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.get(f"/accounts/{self.cash['id']}/balance?as_of=x"), 422, "validation_error")
        # Chiama `self.assert_error` con gli argomenti `self.client.get('/accounts/ghost/statement'), 404, 'not_found'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(self.client.get("/accounts/ghost/statement"), 404, "not_found")
        # Chiama `self.assert_error` con gli argomenti `self.client.get(f"/accounts/{self.cash['id']}/statement?date_from=2026-02-01&date_to=2026-01-01"), 422, 'validation_error'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
        self.assert_error(
            # Argomento calcolato tramite `self.client.get`: il risultato viene passato alla chiamata esterna.
            self.client.get(f"/accounts/{self.cash['id']}/statement?date_from=2026-02-01&date_to=2026-01-01"),
            # Passa il valore numerico `422` come dato del parametro o della collezione.
            422,
            # Testo letterale `validation_error` usato come valore di questo parametro o elemento.
            "validation_error",
        )
