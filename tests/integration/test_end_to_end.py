"""Modulo di test di integrazione. Attraversa più componenti (API, servizio, repository e database) e controlla che collaborino correttamente. Le spiegazioni dei test descrivono richieste, dati e risultati attesi."""

# Importa le funzioni del sistema operativo usate per generare byte casuali, gestire variabili d’ambiente e costruire percorsi.
import os
# Importa gli strumenti per creare directory temporanee che contengono file SQLite eliminati alla fine del test.
import tempfile
# Importa il framework standard per organizzare i test in classi e usare asserzioni come assertEqual e assertRaises.
import unittest

# Importa `create_app` dal modulo `ledgerlite.api`: rende disponibili `create_app` per le istruzioni di questo modulo, che li usano per preparare o verificare gli scenari di prova.
from ledgerlite.api import create_app


# Esegue un caso contabile realistico attraverso client HTTP, servizio e SQLite: crea il piano dei conti, registra operazioni, ripete una richiesta idempotente, corregge un errore con storno e controlla che i dati sopravvivano alla riapertura dell’app.
class SmallBusinessScenarioTest(unittest.TestCase):
    """Esegue un caso contabile realistico attraverso client HTTP, servizio e SQLite: crea il piano dei conti, registra operazioni, ripete una richiesta idempotente, corregge un errore con storno e controlla che i dati sopravvivano alla riapertura dell’app."""
    # Esegue uno scenario contabile completo usando API Flask e un file SQLite temporaneo: crea conti, registra capitale/vendite/spese, ripete una richiesta idempotente, corregge una registrazione con storno e nuova scrittura, poi ricrea l’app sullo stesso file. Verifica che i dati persistano e il bilancio sia ancora equilibrato.
    def test_month_of_bookkeeping_survives_a_restart(self):
        """Esegue uno scenario contabile completo usando API Flask e un file SQLite temporaneo: crea conti, registra capitale/vendite/spese, ripete una richiesta idempotente, corregge una registrazione con storno e nuova scrittura, poi ricrea l’app sullo stesso file. Verifica che i dati persistano e il bilancio sia ancora equilibrato."""
        # Crea una cartella temporanea per i file usati dal test. Quando il blocco termina, anche in caso di errore, Python elimina automaticamente la cartella e i suoi contenuti.
        with tempfile.TemporaryDirectory() as directory:
            # Valuta l’espressione `os.path.join(directory, 'ledger.db')` e assegna il risultato a `path`: valuta l’espressione `os.path.join(directory, 'ledger.db')` e ne memorizza il risultato in `path` per il controllo o l’operazione successiva.
            path = os.path.join(directory, "ledger.db")
            # Valuta l’espressione `create_app(path).test_client()` e assegna il risultato a `client`: valuta l’espressione `create_app(path).test_client()` e ne memorizza il risultato in `client` per il controllo o l’operazione successiva.
            client = create_app(path).test_client()

            # Valuta l’espressione `{}` e assegna il risultato a `ids`: valuta l’espressione `{}` e ne memorizza il risultato in `ids` per il controllo o l’operazione successiva.
            ids = {}
            # Esamina uno alla volta gli elementi di `[('BANK', 'Bank', 'asset'), ('CAPITAL', 'Capital', 'equity'), ('SALES', 'Sales', 'income'), ('RENT', 'Rent', 'expense')]`. A ogni iterazione `(code, name, kind)` rappresenta l’elemento corrente; il blocco interno viene quindi eseguito separatamente per ogni elemento.
            for code, name, kind in [("BANK", "Bank", "asset"), ("CAPITAL", "Capital", "equity"),
                                     # Aggiunge alla raccolta il valore `("SALES", "Sales", "income"), ("RENT", "Rent", "expense")]:`: valuta l’espressione `("SALES", "Sales", "income"), ("RENT", "Rent", "expense")]:` e ne memorizza il risultato in `elemento della raccolta` per il controllo o l’operazione successiva.
                                     ("SALES", "Sales", "income"), ("RENT", "Rent", "expense")]:
                # Valuta l’espressione `client.post('/accounts', json={'code': code, 'name': name, 'type': kind}).get_json()['id']` e assegna il risultato a `ids[code]`: valuta l’espressione `client.post('/accounts', json={'code': code, 'name': name, 'type': kind}).get_json()['id']` e ne memorizza il risultato in `ids[code]` per il controllo o l’operazione successiva.
                ids[code] = client.post("/accounts", json={"code": code, "name": name, "type": kind}).get_json()["id"]

            # Prepara una richiesta POST /transactions per lo scenario end-to-end: inserisce data, descrizione e movimenti nel payload e, se presente, allega l’header Idempotency-Key. Restituisce la risposta HTTP in modo che il test possa controllare status e JSON.
            def book(day, debit, credit, amount, description, key=None):
                """Prepara una richiesta POST /transactions per lo scenario end-to-end: inserisce data, descrizione e movimenti nel payload e, se presente, allega l’header Idempotency-Key. Restituisce la risposta HTTP in modo che il test possa controllare status e JSON."""
                # Contiene il corpo JSON già decodificato della risposta HTTP. Espressione: `{'date': day, 'description': description, 'postings': [{'account_id': ids[debit], 'side': 'debit', 'amount': amount}, {'account_id': ids[credit], 'side': 'credit', 'amount': amount}]}`.
                body = {"date": day, "description": description, "postings": [
                    # Dati della mappa: la chiave e il valore su questa riga formano una voce del dizionario passato al metodo.
                    {"account_id": ids[debit], "side": "debit", "amount": amount},
                    # Dati della mappa: la chiave e il valore su questa riga formano una voce del dizionario passato al metodo.
                    {"account_id": ids[credit], "side": "credit", "amount": amount}]}
                # Valuta l’espressione `{'Idempotency-Key': key} if key else {}` e assegna il risultato a `headers`: sceglie il valore a sinistra di `else` quando la condizione è vera, altrimenti usa il valore a destra.
                headers = {"Idempotency-Key": key} if key else {}
                # Termina la funzione e restituisce `client.post('/transactions', json=body, headers=headers)` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
                return client.post("/transactions", json=body, headers=headers)

            # Chiama `book` con gli argomenti `'2026-09-01', 'BANK', 'CAPITAL', '10000.00'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            book("2026-09-01", "BANK", "CAPITAL", "10000.00", "Initial capital")
            # Chiama `book` con gli argomenti `'2026-09-05', 'BANK', 'SALES', '2500.00'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            book("2026-09-05", "BANK", "SALES", "2500.00", "Invoice 1", key="inv-1")
            # Chiama `book` con gli argomenti `'2026-09-05', 'BANK', 'SALES', '2500.00'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            book("2026-09-05", "BANK", "SALES", "2500.00", "Invoice 1", key="inv-1")  # Il client ripete la richiesta dopo un timeout; la chiave idempotente evita una seconda registrazione.
            # Valuta l’espressione `book('2026-09-30', 'RENT', 'BANK', '9000.00', 'Rent (typo!)').get_json()` e assegna il risultato a `wrong`: valuta l’espressione `book('2026-09-30', 'RENT', 'BANK', '9000.00', 'Rent (typo!)').get_json()` e ne memorizza il risultato in `wrong` per il controllo o l’operazione successiva.
            wrong = book("2026-09-30", "RENT", "BANK", "9000.00", "Rent (typo!)").get_json()
            # Chiama `client.post` con gli argomenti `f"/transactions/{wrong['id']}/reverse"`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            client.post(f"/transactions/{wrong['id']}/reverse", json={"date": "2026-09-30"})
            # Chiama `book` con gli argomenti `'2026-09-30', 'RENT', 'BANK', '900.00'`; il metodo esegue l’operazione descritta dal suo nome e il flusso prosegue solo se non solleva un’eccezione.
            book("2026-09-30", "RENT", "BANK", "900.00", "Rent")

            # Valuta l’espressione `create_app(path).test_client()` e assegna il risultato a `restarted`: valuta l’espressione `create_app(path).test_client()` e ne memorizza il risultato in `restarted` per il controllo o l’operazione successiva.
            restarted = create_app(path).test_client()
            # Valuta l’espressione `restarted.get('/reports/trial-balance?as_of=2026-09-30').get_json()` e assegna il risultato a `report`: recupera da una mappa il valore associato alla chiave; se manca utilizza il valore di riserva indicato.
            report = restarted.get("/reports/trial-balance?as_of=2026-09-30").get_json()
            # Contiene le righe lette dal database o le righe accumulate per il report. Espressione: `{r['code']: r for r in report['rows']}`.
            rows = {r["code"]: r for r in report["rows"]}

            # Verifica che il risultato sia True: `report['balanced']`. Il test fallisce se l’espressione restituisce False.
            self.assertTrue(report["balanced"])
            # Confronta il risultato effettivo con quello atteso: `rows['BANK']['debit'], '11600.00'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(rows["BANK"]["debit"], "11600.00")  # 10000 + 2500 - 900
            # Confronta il risultato effettivo con quello atteso: `rows['SALES']['credit'], '2500.00'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(rows["SALES"]["credit"], "2500.00")  # Il nuovo tentativo non ha duplicato il ricavo della vendita.
            # Confronta il risultato effettivo con quello atteso: `rows['RENT']['debit'], '900.00'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(rows["RENT"]["debit"], "900.00")  # L’errore di registrazione è stato completamente compensato dallo storno.
            # Confronta il risultato effettivo con quello atteso: `rows['CAPITAL']['credit'], '10000.00'`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(rows["CAPITAL"]["credit"], "10000.00")
            # Confronta il risultato effettivo con quello atteso: `len(restarted.get('/transactions').get_json()), 5`. Se i due valori differiscono, il test fallisce e mostra la differenza.
            self.assertEqual(len(restarted.get("/transactions").get_json()), 5)
