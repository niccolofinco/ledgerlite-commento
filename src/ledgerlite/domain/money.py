"""Converte importi monetari tra il formato decimale usato dall’API e gli interi in centesimi usati nel dominio. Non usa numeri float: in questo modo i calcoli monetari non introducono errori di approssimazione binaria."""

# Importa `re`, il modulo delle espressioni regolari. Viene usato per compilare e applicare i modelli che validano importi e codici conto.
import re

# Importa `ValidationError` dal modulo `errors`: rende disponibili le eccezioni del dominio usate per segnalare dati non validi, risorse assenti o conflitti.
from .errors import ValidationError

# Importo assoluto massimo ammesso per un singolo movimento: 99.999.999.999,99 euro.
# Calcola il limite massimo in centesimi: sottrae 1 da 10 elevato alla 13. Il valore equivale a 99.999.999.999,99 euro ed è usato per rifiutare movimenti troppo grandi.
# Calcola il risultato: sottrae `1` da `10 ** 13`. Memorizza il valore in `MAX_AMOUNT`.
MAX_AMOUNT = 10**13 - 1

# Compila una regex che ammette un segno meno facoltativo, da 1 a 11 cifre per gli euro e, facoltativamente, un punto seguito da 1 o 2 cifre per i centesimi. I gruppi catturati permettono a parse_amount di separare segno, parte intera e parte decimale.
_AMOUNT_RE = re.compile(r"(-?)([0-9]{1,11})(?:\.([0-9]{1,2}))?")


# Riceve una stringa decimale (per esempio "12.50") e la converte in un intero di centesimi (1250). Prima controlla il tipo, poi verifica che tutta la stringa rispetti il formato ammesso, separa segno/euro/centesimi, completa una sola cifra decimale aggiungendo uno zero e compone il risultato intero. Solleva ValidationError se il valore non è una stringa o il formato non è ammesso. Non usa float.
def parse_amount(text: str) -> int:
    """Riceve una stringa decimale (per esempio "12.50") e la converte in un intero di centesimi (1250). Prima controlla il tipo, poi verifica che tutta la stringa rispetti il formato ammesso, separa segno/euro/centesimi, completa una sola cifra decimale aggiungendo uno zero e compone il risultato intero. Solleva ValidationError se il valore non è una stringa o il formato non è ammesso. Non usa float."""
    # Controlla se il parametro ricevuto non è una stringa, mentre il formato monetario dell’API richiede testo. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
    if not isinstance(text, str):
        # Interrompe il flusso sollevando `ValidationError("amount must be a string such as '12.50'")`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError("amount must be a string such as '12.50'")
    # Salva il risultato in `match`: conserva il risultato della verifica del formato; sarà None se la stringa non rispetta la regex. L’espressione valutata è `_AMOUNT_RE.fullmatch(text)`.
    match = _AMOUNT_RE.fullmatch(text)
    # Controlla se la regex non ha trovato una corrispondenza completa: l’importo non rispetta il formato ammesso. Se la condizione è vera viene eseguito il blocco seguente; altrimenti il flusso prosegue dopo il blocco o nel ramo alternativo.
    if match is None:
        # Interrompe il flusso sollevando `ValidationError(f'invalid amount {text!r}: expected up to 11 digits and 2 decimals')`; il chiamante dovrà gestire l’errore oppure lasciarlo risalire.
        raise ValidationError(f"invalid amount {text!r}: expected up to 11 digits and 2 decimals")
    # Valuta l’espressione `match.groups()` e assegna il risultato a `(sign, whole, fraction)`: valuta l’espressione `match.groups()` e ne memorizza il risultato in `(sign, whole, fraction)` per il controllo o l’operazione successiva.
    sign, whole, fraction = match.groups()
    # Calcola il risultato: somma `int(whole) * 100` e `int((fraction or '').ljust(2, '0'))`. Memorizza il valore in `minor_units`.
    minor_units = int(whole) * 100 + int((fraction or "").ljust(2, "0"))
    # Termina la funzione e restituisce `-minor_units if sign else minor_units` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return -minor_units if sign else minor_units


# Riceve un intero di centesimi e restituisce una stringa monetaria con esattamente due cifre decimali. Determina il segno, divide il valore assoluto per 100 e usa il resto come centesimi. Per esempio -5 diventa "-0.05".
def format_amount(minor_units: int) -> str:
    """Riceve un intero di centesimi e restituisce una stringa monetaria con esattamente due cifre decimali. Determina il segno, divide il valore assoluto per 100 e usa il resto come centesimi. Per esempio -5 diventa "-0.05"."""
    # Salva il risultato in `sign`: memorizza il carattere meno solo per importi negativi, altrimenti una stringa vuota. L’espressione valutata è `'-' if minor_units < 0 else ''`.
    sign = "-" if minor_units < 0 else ""
    # Valuta l’espressione `divmod(abs(minor_units), 100)` e assegna il risultato a `(whole, fraction)`: valuta l’espressione `divmod(abs(minor_units), 100)` e ne memorizza il risultato in `(whole, fraction)` per il controllo o l’operazione successiva.
    whole, fraction = divmod(abs(minor_units), 100)
    # Termina la funzione e restituisce `f'{sign}{whole}.{fraction:02d}'` al chiamante. Il valore permette allo strato successivo di usare il risultato calcolato senza ripetere l’operazione.
    return f"{sign}{whole}.{fraction:02d}"
