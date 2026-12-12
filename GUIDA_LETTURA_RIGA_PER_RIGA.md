# Guida alla lettura di LedgerLite, riga per riga

Questa copia mantiene il codice eseguibile del repository e aggiunge spiegazioni italiane direttamente nei file. I commenti sono collocati prima delle istruzioni o dei blocchi che descrivono; le docstring di ogni classe e metodo spiegano la responsabilità e il risultato.

## Percorso di una richiesta di registrazione

1. Il client invia `POST /transactions` con un JSON e, facoltativamente, `Idempotency-Key`.
2. `api/routes.py` legge il corpo e l’header; `api/serializers.py` valida campi, data, lato e importo.
3. `parse_amount` trasforma l’importo decimale in centesimi interi senza float.
4. `LedgerService.record_transaction` costruisce una Transaction candidata: il dominio verifica almeno due movimenti e somma con segno pari a zero.
5. Se la chiave idempotente esiste, il servizio confronta il fingerprint. Contenuto uguale: restituisce l’originale; contenuto diverso: ConflictError.
6. Per una richiesta nuova controlla data non futura e conti esistenti/attivi.
7. Il repository salva la testata e i movimenti. SQLite li inserisce nella stessa transazione: COMMIT conferma tutto, ROLLBACK annulla tutto in caso di errore.
8. La rotta serializza il risultato e risponde 201 per una nuova scrittura o 200 per un replay.

## Dove cercare i concetti

- Importi e conversioni: `src/ledgerlite/domain/money.py`.
- Account, Posting, Transaction, segni e fingerprint: `src/ledgerlite/domain/models.py`.
- Regole applicative, idempotenza, storni e report: `src/ledgerlite/services.py`.
- Contratto dei repository: `src/ledgerlite/repositories/base.py`.
- Strutture in memoria: `src/ledgerlite/repositories/memory.py`.
- SQLite, query, vincoli e atomicità: `src/ledgerlite/repositories/sqlite.py`.
- Richieste HTTP: `src/ledgerlite/api/routes.py`.
- Conversione JSON/dominio: `src/ledgerlite/api/serializers.py`.
- Gestione app ed errori HTTP: `src/ledgerlite/api/app.py`.

## Differenza tra test

- I test unitari isolano una funzione o una classe: ad esempio controllano che Transaction rifiuti una scrittura sbilanciata.
- I test di integrazione attraversano più componenti: ad esempio inviano una richiesta HTTP e controllano ciò che viene salvato in SQLite.
- I test property-based usano Hypothesis per generare tanti casi e verificare proprietà generali, come quadratura e coerenza dei saldi.
- I contract test eseguono gli stessi scenari sui due repository per dimostrare che rispettino lo stesso contratto.

## Nota sulle righe di codice

Ogni istruzione Python (assegnazioni, chiamate, condizioni, cicli, return, raise e assert) è preceduta da un commento italiano che indica l’operazione concreta. Quando una chiamata o una collezione occupa più righe, il commento introduttivo spiega lo scopo dell’intera operazione e sono aggiunte note anche accanto ai singoli argomenti o elementi, così è chiaro quale dato viene passato e quale ruolo svolge. Le righe di continuazione puramente sintattiche (parentesi, virgole e chiusure) non rappresentano istruzioni autonome.
