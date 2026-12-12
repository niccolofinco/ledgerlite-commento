"""Modulo del livello di persistenza. Implementa o descrive il contratto con cui il servizio salva e recupera conti e scritture."""

# Importa `LedgerRepository, StatementEntry` dal modulo `base`: rende disponibili `LedgerRepository, StatementEntry` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from .base import LedgerRepository, StatementEntry
# Importa `InMemoryRepository` dal modulo `memory`: rende disponibili `InMemoryRepository` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from .memory import InMemoryRepository
# Importa `SqliteRepository` dal modulo `sqlite`: rende disponibili `SqliteRepository` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from .sqlite import SqliteRepository

# Valuta l’espressione `['InMemoryRepository', 'LedgerRepository', 'SqliteRepository', 'StatementEntry']` e assegna il risultato a `__all__`: valuta l’espressione `['InMemoryRepository', 'LedgerRepository', 'SqliteRepository', 'StatementEntry']` e ne memorizza il risultato in `__all__` per il controllo o l’operazione successiva.
__all__ = ["InMemoryRepository", "LedgerRepository", "SqliteRepository", "StatementEntry"]
