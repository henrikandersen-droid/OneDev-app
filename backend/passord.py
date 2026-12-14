"""F44: Bytt passord. Bruker samme hashing som innloggingen (F14):
passordet lagres aldri i klartekst, bare hash og et nytt tilfeldig salt."""
import hmac

from . import database as db
from .models import Bruker

MIN_LENGDE = 8


def sjekk_nytt_passord(gammelt: str, nytt: str, gjenta: str) -> str | None:
    """Sjekker reglene for et nytt passord. Returnerer en feilmelding, eller None hvis ok."""
    if not gammelt or not nytt or not gjenta:
        return "Fyll ut alle feltene."
    if len(nytt) < MIN_LENGDE:
        return f"Det nye passordet må ha minst {MIN_LENGDE} tegn."
    if nytt != gjenta:
        return "De to nye passordene er ikke like."
    if nytt == gammelt:
        return "Det nye passordet må være forskjellig fra det gamle."
    return None


def bytt_passord(bruker_id: int, gammelt: str, nytt: str, gjenta: str) -> str | None:
    """Bytter passordet hvis det gamle stemmer og det nye følger reglene.
    Returnerer en feilmelding, eller None hvis passordet ble byttet."""
    feil = sjekk_nytt_passord(gammelt, nytt, gjenta)
    if feil:
        return feil

    with db.ny_session() as s:
        bruker = s.get(Bruker, bruker_id)
        if bruker is None or not bruker.passord_hash:
            return "Fant ikke brukeren."
        riktig = hmac.compare_digest(
            db.lag_passord_hash(gammelt, bruker.salt), bruker.passord_hash
        )
        if not riktig:
            return "Det gamle passordet er feil."
        db.sett_passord(bruker, nytt)   # nytt salt + ny hash
        s.add(bruker)
        s.commit()
    return None