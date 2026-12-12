"""Definisce le eccezioni del dominio. ValidationError rappresenta dati non validi, NotFoundError una risorsa assente e ConflictError un’operazione incompatibile con lo stato corrente. Lo strato API converte queste classi in risposte HTTP."""


# Classe base delle eccezioni specifiche del dominio. Fornisce un codice applicativo comune e consente allo strato API di intercettare gli errori LedgerLite in modo uniforme.
class LedgerError(Exception):
    """Classe base delle eccezioni specifiche del dominio. Fornisce un codice applicativo comune e consente allo strato API di intercettare gli errori LedgerLite in modo uniforme."""

    # Valuta l’espressione `'ledger_error'` e assegna il risultato a `code`: usa il testo letterale 'ledger_error', cioè il valore costante previsto per questo campo.
    code = "ledger_error"


# Eccezione usata quando un dato non rispetta formato o regole strutturali: per esempio importo malformato, data non valida o scrittura sbilanciata. L’API la traduce in HTTP 422.
class ValidationError(LedgerError):
    """Eccezione usata quando un dato non rispetta formato o regole strutturali: per esempio importo malformato, data non valida o scrittura sbilanciata. L’API la traduce in HTTP 422."""

    # Valuta l’espressione `'validation_error'` e assegna il risultato a `code`: usa il testo letterale 'validation_error', cioè il valore costante previsto per questo campo.
    code = "validation_error"


# Eccezione usata quando il client richiede un conto o una scrittura che non esistono. L’API la traduce in HTTP 404.
class NotFoundError(LedgerError):
    """Eccezione usata quando il client richiede un conto o una scrittura che non esistono. L’API la traduce in HTTP 404."""

    # Valuta l’espressione `'not_found'` e assegna il risultato a `code`: usa il testo letterale 'not_found', cioè il valore costante previsto per questo campo.
    code = "not_found"


# Eccezione usata quando i dati sono formalmente comprensibili ma l’operazione viola lo stato corrente o un vincolo di unicità, per esempio codice duplicato o storno già presente. L’API la traduce in HTTP 409.
class ConflictError(LedgerError):
    """Eccezione usata quando i dati sono formalmente comprensibili ma l’operazione viola lo stato corrente o un vincolo di unicità, per esempio codice duplicato o storno già presente. L’API la traduce in HTTP 409."""

    # Valuta l’espressione `'conflict'` e assegna il risultato a `code`: usa il testo letterale 'conflict', cioè il valore costante previsto per questo campo.
    code = "conflict"
