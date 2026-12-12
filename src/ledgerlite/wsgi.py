"""Punto di ingresso WSGI per Gunicorn. Crea l’applicazione Flask tramite create_app() e la espone nella variabile app, 
che è il nome cercato dal server WSGI quando avvia LedgerLite."""

# Importa `create_app` dal modulo `api`: rende disponibili `create_app` per le istruzioni di questo modulo, che li usano per la gestione delle operazioni.
from .api import create_app

# Costruisce l’applicazione flask, collegando configurazione, servizio e blueprint delle rotte. Il risultato viene assegnato a `app` per essere usato nei passaggi successivi.
app = create_app()
