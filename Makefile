# SPIEGAZIONE IN ITALIANO: raccoglie comandi abbreviati per installare, controllare, testare e avviare LedgerLite. 
# Un target viene eseguito digitando `make` seguito dal nome del target.

.PHONY: install lint format test test-unit test-integration test-property cov run docker-build docker-run clean

PYTHON ?= python3

# Installa dipendenze di sviluppo e pacchetto in modalità modificabile.
install:
	# Esegue il comando shell del target dichiarato sopra.
	$(PYTHON) -m pip install -r requirements-dev.txt
	# Esegue il comando shell del target dichiarato sopra.
	$(PYTHON) -m pip install -e .

# Esegue Ruff su sorgenti e test per individuare problemi statici e di stile.
lint:
	# Esegue il comando shell del target dichiarato sopra.
	ruff check src tests

# Applica le correzioni automatiche e formatta il codice Python.
format:
	# Esegue il comando shell del target dichiarato sopra.
	ruff check --fix src tests
	# Esegue il comando shell del target dichiarato sopra.
	ruff format src tests

# Esegue tutta la suite con pytest.
test:
	# Esegue il comando shell del target dichiarato sopra.
	pytest

# Esegue soltanto i test unitari.
test-unit:
	# Esegue il comando shell del target dichiarato sopra.
	pytest tests/unit

# Esegue soltanto i test di integrazione.
test-integration:
	# Esegue il comando shell del target dichiarato sopra.
	pytest tests/integration

# Esegue soltanto i test basati su proprietà generate da Hypothesis.
test-property:
	# Esegue il comando shell del target dichiarato sopra.
	pytest tests/property

# Esegue i test e misura copertura di righe e rami, fallendo sotto la soglia configurata.
cov:
	# Esegue il comando shell del target dichiarato sopra.
	pytest --cov=ledgerlite --cov-branch --cov-report=term-missing --cov-report=html --cov-report=xml --cov-fail-under=90

# Avvia il server Flask di sviluppo con il database locale.
run:
	# Esegue il comando shell del target dichiarato sopra.
	LEDGERLITE_DB=ledgerlite.db flask --app ledgerlite.wsgi run --debug

# Costruisce l’immagine Docker di LedgerLite.
docker-build:
	# Esegue il comando shell del target dichiarato sopra.
	docker build -t ledgerlite:dev .

# Avvia il container esponendo la porta HTTP e montando il volume persistente.
docker-run:
	# Esegue il comando shell del target dichiarato sopra.
	docker run --rm -p 8000:8000 -v ledgerlite-data:/data ledgerlite:dev

# Rimuove cache, report di copertura e artefatti temporanei.
clean:
	# Esegue il comando shell del target dichiarato sopra.
	rm -rf .pytest_cache .hypothesis .ruff_cache htmlcov .coverage coverage.xml build dist *.egg-info
