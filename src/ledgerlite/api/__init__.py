"""Modulo dell’interfaccia HTTP di LedgerLite. Traduce richieste JSON in chiamate al servizio e converte i risultati del dominio in risposte HTTP."""

# Importa `create_app` dal modulo `app`: rende disponibili `create_app` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from .app import create_app

# Valuta l’espressione `['create_app']` e assegna il risultato a `__all__`: valuta l’espressione `['create_app']` 
# e ne memorizza il risultato in `__all__` per il controllo o l’operazione successiva.
__all__ = ["create_app"]
