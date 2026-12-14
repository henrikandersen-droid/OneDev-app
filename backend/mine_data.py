"""F16: Laste ned og be om sletting av egne data.

Montøren kan laste ned alt appen har lagret om ham som en JSON-fil
(innsynsretten og dataportabilitet, GDPR art. 15 og 20), og be om sletting
(art. 17). Selve slettingen gjøres av kontoret, fordi noe må lagres så lenge
man er ansatt (f.eks. jobbregistreringer i 5 år). Forespørselen lagres
i databasen, så den ikke forsvinner og kontoret kan følge den opp.
"""
import json
from datetime import datetime
from pathlib import Path

from sqlalchemy import DateTime
from sqlalchemy.orm import selectinload
from sqlmodel import Field, SQLModel, select

from . import database as db
from .models import Bruker, Feilmelding, Jobb, KontorSvar, Registrering, naa


class SletteForesporsel(SQLModel, table=True):
    """En montør har bedt om at dataene hans slettes."""
    id: int | None = Field(default=None, primary_key=True)
    bruker_id: int = Field(foreign_key="bruker.id", index=True)
    tidspunkt: datetime = Field(default_factory=naa, sa_type=DateTime(timezone=True))
    behandlet: bool = False            # settes til True av kontoret når den er fulgt opp


def _sikre_tabeller() -> None:
    SQLModel.metadata.create_all(db.engine)


def _tid(t: datetime | None) -> str | None:
    return t.isoformat() if t else None


def samle_mine_data(bruker_id: int, posisjon: dict | None = None) -> dict:
    """Alt som er lagret om brukeren, som en ordbok som kan lagres som JSON.
    Passord-hash og salt tas aldri med. Posisjon ligger lokalt i appen og sendes inn."""
    _sikre_tabeller()
    with db.ny_session() as s:
        bruker = s.exec(select(Bruker).where(Bruker.id == bruker_id)
                        .options(selectinload(Bruker.firma))).first()
        if bruker is None:
            raise KeyError(f"Fant ikke bruker {bruker_id}")

        registreringer = s.exec(
            select(Registrering).where(Registrering.bruker_id == bruker_id)
            .order_by(Registrering.tidspunkt)
            .options(selectinload(Registrering.jobb).selectinload(Jobb.kunde))
        ).all()
        reg_ider = [r.id for r in registreringer]
        svar = s.exec(select(KontorSvar).where(KontorSvar.registrering_id.in_(reg_ider))
                      .order_by(KontorSvar.tidspunkt)).all() if reg_ider else []
        feil = s.exec(select(Feilmelding).where(Feilmelding.bruker_id == bruker_id)
                      .order_by(Feilmelding.tidspunkt)).all()
        slett = s.exec(select(SletteForesporsel).where(SletteForesporsel.bruker_id == bruker_id)
                       .order_by(SletteForesporsel.tidspunkt)).all()

        return {
            "laget": naa().isoformat(),
            "profil": {
                "navn": bruker.navn,
                "telefon": bruker.telefon,
                "rolle": bruker.rolle.value,
                "firma": bruker.firma.navn if bruker.firma else None,
                "brukernavn": bruker.brukernavn,
                "opprettet": _tid(bruker.opprettet),
            },
            "jobbregistreringer": [
                {
                    "tidspunkt": _tid(r.tidspunkt),
                    "kunde": r.jobb.kunde.navn,
                    "adresse": r.jobb.kunde.gateadresse,
                    "oppdrag": r.jobb.oppdrag,
                    "hva_skjedde": r.hva_skjedde.value,
                    "videre": r.videre.value,
                    "videre_tidspunkt": _tid(r.videre_tidspunkt),
                    "tekst": r.tekst,
                    "sekunder_brukt": r.sekunder_brukt,
                }
                for r in registreringer
            ],
            "svar_fra_kontoret": [
                {"tidspunkt": _tid(v.tidspunkt), "tekst": v.tekst, "lest": v.lest} for v in svar
            ],
            "meldte_feil": [
                {"tidspunkt": _tid(f.tidspunkt), "tekst": f.tekst} for f in feil
            ],
            "sletteforesporsler": [
                {"tidspunkt": _tid(f.tidspunkt), "behandlet": f.behandlet} for f in slett
            ],
            "posisjon": posisjon or {},
        }


def lagre_mine_data(bruker_id: int, mappe: str | Path, posisjon: dict | None = None) -> Path:
    """Lagrer dataene som en JSON-fil i mappen og returnerer stien."""
    mappe = Path(mappe)
    mappe.mkdir(parents=True, exist_ok=True)
       fil = mappe / f"mine_data_{datetime.now():%Y-%m-%d_%H%M%S}.json"  # lokal tid i filnavnet
    data = samle_mine_data(bruker_id, posisjon)
    fil.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return fil


def be_om_sletting(bruker_id: int) -> SletteForesporsel:
    """Lagrer en forespørsel om sletting. Har brukeren allerede en som ikke er
    behandlet, returneres den, så kontoret ikke får samme forespørsel flere ganger."""
    _sikre_tabeller()
    with db.ny_session() as s:
        apen = s.exec(select(SletteForesporsel).where(
            SletteForesporsel.bruker_id == bruker_id,
            SletteForesporsel.behandlet == False)).first()  # noqa: E712
        if apen:
            return apen
        foresporsel = SletteForesporsel(bruker_id=bruker_id)
        s.add(foresporsel)
        s.commit()
        s.refresh(foresporsel)
        return foresporsel


def apen_sletteforesporsel(bruker_id: int) -> SletteForesporsel | None:
    """Forespørselen som venter på kontoret, hvis det finnes en."""
    _sikre_tabeller()
    with db.ny_session() as s:
        return s.exec(select(SletteForesporsel).where(
            SletteForesporsel.bruker_id == bruker_id,
            SletteForesporsel.behandlet == False)).first()  # noqa: E712