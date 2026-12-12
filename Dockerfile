# SPIEGAZIONE IN ITALIANO: immagine Docker multi-stage. Lo stadio builder crea un virtualenv e installa il progetto; lo stadio runtime copia l’ambiente già pronto, esegue Gunicorn senza privilegi amministrativi e conserva il database in /data.

# syntax=docker/dockerfile:1

# ---- fase di build: prepara l’ambiente virtuale e installa il pacchetto ----
# Sceglie l’immagine base e apre uno stadio di build/esecuzione.
FROM python:3.13-slim AS builder

# Imposta variabili d’ambiente disponibili nelle istruzioni successive o nel container.
ENV PIP_NO_CACHE_DIR=1 PIP_DISABLE_PIP_VERSION_CHECK=1
# Esegue un comando durante la costruzione dell’immagine.
RUN python -m venv /opt/venv
# Imposta variabili d’ambiente disponibili nelle istruzioni successive o nel container.
ENV PATH="/opt/venv/bin:$PATH"

# Imposta la cartella di lavoro per le istruzioni successive.
WORKDIR /build
# Copia file o directory nel filesystem dello stadio Docker.
COPY requirements.txt .
# Esegue un comando durante la costruzione dell’immagine.
RUN pip install -r requirements.txt

# Copia file o directory nel filesystem dello stadio Docker.
COPY pyproject.toml ./
# Copia file o directory nel filesystem dello stadio Docker.
COPY src ./src
# Esegue un comando durante la costruzione dell’immagine.
RUN pip install --no-deps .

# ---- fase di esecuzione: immagine essenziale e utente senza privilegi ----
# Sceglie l’immagine base e apre uno stadio di build/esecuzione.
FROM python:3.13-slim AS runtime

# Imposta variabili d’ambiente disponibili nelle istruzioni successive o nel container.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    LEDGERLITE_DB=/data/ledgerlite.db

# Esegue un comando durante la costruzione dell’immagine.
RUN useradd --system --uid 10001 --no-create-home ledger \
    && mkdir /data \
    && chown ledger:ledger /data

# Copia file o directory nel filesystem dello stadio Docker.
COPY --from=builder /opt/venv /opt/venv

# Seleziona l’utente che eseguirà le istruzioni o il processo del container.
USER ledger
# Imposta la cartella di lavoro per le istruzioni successive.
WORKDIR /app
# Dichiara una directory destinata a contenere dati persistenti.
VOLUME /data
# Documenta la porta sulla quale il servizio ascolta dentro il container.
EXPOSE 8000

# Configura il controllo periodico che verifica se l’endpoint del servizio risponde.
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"

# Definisce il processo avviato quando il container parte.
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "--workers", "2", "--threads", "4", \
     "--access-logfile", "-", "ledgerlite.wsgi:app"]
