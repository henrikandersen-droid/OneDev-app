from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from datetime import datetime
import sqlite3
from pathlib import Path

from sqlalchemy.orm import selectinload
from sqlmodel import select


from backend import database as db
from backend.models import HvaSkjedde, Jobb, KontorSvar, Registrering, Videre

app = FastAPI(title="OneDevOS API")

# Registreringer ligger i app.db (backend/). Bare henvendelser (F12) ligger fortsatt i onedevos.db.
# Filen ligger alltid ved siden av api.py, uansett hvilken mappe API-et startes fra.
DB_FIL = Path(__file__).resolve().parent / "onedevos.db"


def opprett_henvendelse_database():
    tilkobling = sqlite3.connect(DB_FIL)
    peker = tilkobling.cursor()

    peker.execute("""
        CREATE TABLE IF NOT EXISTS henvendelser (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kunde TEXT NOT NULL,
            kontaktperson TEXT,
            telefon TEXT NOT NULL,
            beskrivelse TEXT NOT NULL,
            opprettet TEXT NOT NULL
        )
    """)

    tilkobling.commit()
    tilkobling.close()


class Jobbregistrering(BaseModel):
    jobb_id: int
    bruker_id: int
    hva_skjedde: HvaSkjedde
    videre: Videre = Videre.INGENTING_MER
    sekunder_brukt: int | None = None


class NyttSvar(BaseModel):
    tekst: str


class NyHenvendelse(BaseModel):
    kunde: str
    kontaktperson: str = ""
    telefon: str
    beskrivelse: str


@app.get("/")
def hjem():
    return {"melding": "OneDevOS API kjører"}


def til_hub(reg: Registrering, svar: str | None = None) -> dict:
    """Samme felt som før, så hub.py virker uten endringer. F22: «svar» er nytt."""
    jobb = reg.jobb
    return {
        "id": reg.id,
        "kunde": jobb.kunde.navn,
        "adresse": jobb.kunde.gateadresse,
        "jobb": f"J-{jobb.id} – {jobb.oppdrag}",
        "status": reg.hva_skjedde.value,
        "neste_handling": reg.videre.value,
        "opprettet": reg.tidspunkt.isoformat(),
        "svar": svar,
    }


@app.post("/registreringer")
def opprett_registrering(registrering: Jobbregistrering):
    try:
        reg = db.lagre_registrering(
            jobb_id=registrering.jobb_id,
            bruker_id=registrering.bruker_id,
            hva_skjedde=registrering.hva_skjedde,
            videre=registrering.videre,
            sekunder_brukt=registrering.sekunder_brukt,
        )
    except ValueError as feil:
        raise HTTPException(status_code=404, detail=str(feil))
    return {"melding": "Registrering lagret", "registrering_id": reg.id}


@app.get("/registreringer")
def hent_registreringer():
    with db.ny_session() as s:
        sporring = (
            select(Registrering)
            .order_by(Registrering.id)
            .options(selectinload(Registrering.jobb).selectinload(Jobb.kunde))
        )
        registreringer = s.exec(sporring).all()

        # F22: siste svar fra kontoret på hver registrering (nyeste overskriver eldre)
        siste_svar = {}
        for svar in s.exec(select(KontorSvar).order_by(KontorSvar.id)).all():
            siste_svar[svar.registrering_id] = svar.tekst

        return [til_hub(r, siste_svar.get(r.id)) for r in registreringer]


@app.post("/registreringer/{registrering_id}/svar")
def send_svar(registrering_id: int, svar: NyttSvar):
    """F22: Kontoret sender et svar til montøren, f.eks. «Ny tid er booket»."""
    if not svar.tekst.strip():
        raise HTTPException(status_code=400, detail="Svaret kan ikke være tomt")
    try:
        lagret = db.lagre_kontor_svar(registrering_id, svar.tekst)
    except ValueError as feil:
        raise HTTPException(status_code=404, detail=str(feil))
    return {"melding": "Svar sendt", "svar_id": lagret.id}


@app.post("/henvendelser")
def opprett_henvendelse(henvendelse: NyHenvendelse):
    tilkobling = sqlite3.connect(DB_FIL)
    peker = tilkobling.cursor()

    opprettet = datetime.now().isoformat()

    peker.execute("""
        INSERT INTO henvendelser
        (kunde, kontaktperson, telefon, beskrivelse, opprettet)
        VALUES (?, ?, ?, ?, ?)
    """, (
        henvendelse.kunde,
        henvendelse.kontaktperson,
        henvendelse.telefon,
        henvendelse.beskrivelse,
        opprettet
    ))

    henvendelse_id = peker.lastrowid

    tilkobling.commit()
    tilkobling.close()

    return {
        "melding": "Henvendelse lagret",
        "henvendelse": {
            "id": henvendelse_id,
            "kunde": henvendelse.kunde,
            "kontaktperson": henvendelse.kontaktperson,
            "telefon": henvendelse.telefon,
            "beskrivelse": henvendelse.beskrivelse,
            "opprettet": opprettet
        }
    }


@app.get("/henvendelser")
def hent_henvendelser():
    tilkobling = sqlite3.connect(DB_FIL)
    tilkobling.row_factory = sqlite3.Row
    peker = tilkobling.cursor()

    peker.execute("SELECT * FROM henvendelser ORDER BY id DESC")
    resultat = [dict(rad) for rad in peker.fetchall()]

    tilkobling.close()

    return resultat


db.opprett_database()
opprett_henvendelse_database()
