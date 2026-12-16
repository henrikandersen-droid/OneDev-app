"""F49: Varsler på Profil-siden.

Et varsel er et svar fra kontoret (F22) som montøren ikke har lest ennå.
Her ligger logikken, så profil.py bare viser det, og så det kan testes uten skjerm.
"""
from . import database as db
from .models import KontorSvar, Registrering


def nye_varsler(bruker_id: int) -> list[tuple[KontorSvar, Registrering]]:
    """Uleste svar fra kontoret til denne montøren, nyeste først."""
    return [(svar, reg) for svar, reg in db.hent_svar_til_montor(bruker_id) if not svar.lest]


def antall_nye_varsler(bruker_id: int) -> int:
    return len(nye_varsler(bruker_id))


def varsler_tekst(antall: int) -> str:
    """Teksten under «Varsler» på Profil-siden."""
    if antall <= 0:
        return "Ingen nye varsler"
    if antall == 1:
        return "1 nytt svar fra kontoret"
    return f"{antall} nye svar fra kontoret"


def merk_varsler_som_lest(bruker_id: int) -> int:
    """Merker alle nye varsler som lest. Returnerer hvor mange det var."""
    ider = [svar.id for svar, _ in nye_varsler(bruker_id)]
    db.marker_svar_som_lest(ider)
    return len(ider)