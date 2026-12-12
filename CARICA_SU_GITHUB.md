# Pubblicare questa copia su un nuovo repository GitHub

1. Crea su GitHub un repository vuoto, senza inizializzare README/.gitignore/licenza.
2. Estrai questo ZIP e apri PowerShell nella cartella `ledgerlite` che contiene `README.md`, `src`, `tests` e `docs`.
3. Esegui i comandi, sostituendo l’URL con quello del repository che hai appena creato:

```powershell
git init
git branch -M main
git add .
git status
git commit -m "docs: add Italian line-by-line explanations"
git remote add origin https://github.com/UTENTE/NOME-REPOSITORY.git
git push -u origin main
```

`git init` crea la cronologia locale; `git branch -M main` nomina il ramo principale; `git add .` prepara i file; `git commit` salva una versione locale; `git remote add` memorizza il collegamento a GitHub; `git push` invia il commit al server.

La cartella `.git` originale è stata esclusa: il nuovo repository avrà una cronologia indipendente e non potrà inviare accidentalmente modifiche al progetto sorgente.
