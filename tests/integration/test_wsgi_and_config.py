"""Modulo di test di integrazione. Attraversa più componenti (API, servizio, repository e database) e controlla che collaborino correttamente. Le spiegazioni dei test descrivono richieste, dati e risultati attesi."""

# Importa `importlib` dal modulo standard di Python; il codice lo usa per le operazioni specifiche di questo file.
import importlib
# Importa le funzioni del sistema operativo usate per generare byte casuali, gestire variabili d’ambiente e costruire percorsi.
import os
# Importa `sys` dal modulo standard di Python; il codice lo usa per le operazioni specifiche di questo file.
import sys
# Importa gli strumenti per creare directory temporanee che contengono file SQLite eliminati alla fine del test.
import tempfile
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest
# Importa `mock` dal modulo `unittest`: fornisce la struttura per organizzare test, preparare dati e verificare risultati o eccezioni.
from unittest import mock

# Importa `create_app` dal modulo `ledgerlite.api`: rende disponibili `create_app` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.api import create_app


# Verifica che il modulo WSGI esporti un’app Flask che risponde e che il percorso del database venga scelto correttamente tra parametro esplicito e variabile d’ambiente.
class WsgiEntryPointTest(unittest.TestCase):
    """Verifica che il modulo WSGI esporti un’app Flask che risponde e che il percorso del database venga scelto correttamente tra parametro esplicito e variabile d’ambiente."""
    # Importa il modulo WSGI con database in memoria e usa il client Flask per interrogare /health. Verifica che la variabile app esportata sia un’applicazione funzionante.
    def test_module_exposes_a_working_wsgi_app(self):
        """Importa il modulo WSGI con database in memoria e usa il client Flask per interrogare /health. Verifica che la variabile app esportata sia un’applicazione funzionante."""
        # Sostituisce temporaneamente il metodo indicato con il comportamento artificiale del test. All’uscita dal blocco il mock ripristina automaticamente il metodo originale. Contesto: `mock.patch.dict(os.environ, {'LEDGERLITE_DB': ':memory:'})`.
        with mock.patch.dict(os.environ, {"LEDGERLITE_DB": ":memory:"}):
            # Chiama `sys.modules.pop` passando `'ledgerlite.wsgi', None`: estrae e rimuove dalla raccolta la chiave indicata, restituendone il valore; se la chiave manca usa il valore predefinito se fornito.
            sys.modules.pop("ledgerlite.wsgi", None)
            # Valuta l’espressione `importlib.import_module('ledgerlite.wsgi')` e assegna il risultato a `module`: valuta l’espressione `importlib.import_module('ledgerlite.wsgi')` e ne memorizza il risultato in `module` per il controllo o l’operazione successiva.
            module = importlib.import_module("ledgerlite.wsgi")
        # Confronta il risultato effettivo con quello atteso: `module.app.test_client().get('/health').status_code, 200`. Se i due valori differiscono, il test fallisce e mostra la differenza.
        self.assertEqual(module.app.test_client().get("/health").status_code, 200)

    # Imposta LEDGERLITE_DB, crea l’app senza indicare un percorso esplicito e registra un conto. Verifica che il file SQLite venga creato nel percorso stabilito dalla variabile d’ambiente.
    def test_database_path_is_read_from_the_environment(self):
        """Imposta LEDGERLITE_DB, crea l’app senza indicare un percorso esplicito e registra un conto. Verifica che il file SQLite venga creato nel percorso stabilito dalla variabile d’ambiente."""
        # Crea una cartella temporanea per i file usati dal test. Quando il blocco termina, anche in caso di errore, Python elimina automaticamente la cartella e i suoi contenuti.
        with tempfile.TemporaryDirectory() as directory:
            # Valuta l’espressione `os.path.join(directory, 'from-env.db')` e assegna il risultato a `path`: valuta l’espressione `os.path.join(directory, 'from-env.db')` e ne memorizza il risultato in `path` per il controllo o l’operazione successiva.
            path = os.path.join(directory, "from-env.db")
            # Sostituisce temporaneamente il metodo indicato con il comportamento artificiale del test. All’uscita dal blocco il mock ripristina automaticamente il metodo originale. Contesto: `mock.patch.dict(os.environ, {'LEDGERLITE_DB': path})`.
            with mock.patch.dict(os.environ, {"LEDGERLITE_DB": path}):
                # Valuta l’espressione `create_app().test_client()` e assegna il risultato a `client`: valuta l’espressione `create_app().test_client()` e ne memorizza il risultato in `client` per il controllo o l’operazione successiva.
                client = create_app().test_client()
                # Contiene l’oggetto Response restituito dal client Flask, dal quale si leggono codice HTTP, header e JSON. Espressione: `client.post('/accounts', json={'code': 'CASH', 'name': 'Cash', 'type': 'asset'})`.
                response = client.post("/accounts", json={"code": "CASH", "name": "Cash", "type": "asset"})
            # Confronta il risultato effettivo con quello atteso: `response.status_code, 201`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(response.status_code, 201)
            # Verifica che il risultato sia True: `os.path.exists(path)`. Il test fallisce se l’espressione restituisce False.
            self.assertTrue(os.path.exists(path))

    # Imposta un percorso nella variabile d’ambiente e passa a create_app un altro percorso esplicito. Verifica che venga usato il parametro esplicito, che ha priorità sull’ambiente.
    def test_explicit_argument_wins_over_environment(self):
        """Imposta un percorso nella variabile d’ambiente e passa a create_app un altro percorso esplicito. Verifica che venga usato il parametro esplicito, che ha priorità sull’ambiente."""
        # Crea una cartella temporanea per i file usati dal test. Quando il blocco termina, anche in caso di errore, Python elimina automaticamente la cartella e i suoi contenuti.
        with tempfile.TemporaryDirectory() as directory:
            # Valuta l’espressione `os.path.join(directory, 'explicit.db')` e assegna il risultato a `explicit`: valuta l’espressione `os.path.join(directory, 'explicit.db')` e ne memorizza il risultato in `explicit` per il controllo o l’operazione successiva.
            explicit = os.path.join(directory, "explicit.db")
            # Sostituisce temporaneamente il metodo indicato con il comportamento artificiale del test. All’uscita dal blocco il mock ripristina automaticamente il metodo originale. Contesto: `mock.patch.dict(os.environ, {'LEDGERLITE_DB': os.path.join(directory, 'env.db')})`.
            with mock.patch.dict(os.environ, {"LEDGERLITE_DB": os.path.join(directory, "env.db")}):
                # Chiama `create_app` con gli argomenti `explicit`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
                create_app(explicit)
            # Verifica che il risultato sia True: `os.path.exists(explicit)`. Il test fallisce se l’espressione restituisce False.
            self.assertTrue(os.path.exists(explicit))
            # Verifica che il risultato sia False: `os.path.exists(os.path.join(directory, 'env.db'))`. Il test fallisce se l’espressione è vera.
            self.assertFalse(os.path.exists(os.path.join(directory, "env.db")))
