from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from datetime import date, datetime, time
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

# F46: maks lengde på tekst som kommer inn i API-et. For lang tekst gir 422 og lagres ikke,
# så ingen kan fylle databasen eller gjøre svar og notater uleselige.
MAKS_KORT = 100       # navn, kunde, kontaktperson
MAKS_TELEFON = 20
MAKS_OPPDRAG = 200
MAKS_TEKST = 1000     # svar fra kontoret og beskrivelse av henvendelse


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
    # F18: id-en appen allerede har lagret den med. Appen og API-et bruker
    # samme database, så da skal den ikke lagres en gang til.
    registrering_id: int | None = None


class NyttSvar(BaseModel):
    tekst: str = Field(max_length=MAKS_TEKST)


class NyHenvendelse(BaseModel):
    kunde: str = Field(max_length=MAKS_KORT)
    kontaktperson: str = Field("", max_length=MAKS_KORT)
    telefon: str = Field(max_length=MAKS_TELEFON)
    beskrivelse: str = Field(max_length=MAKS_TEKST)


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
    if registrering.registrering_id is not None:
        with db.ny_session() as s:
            if s.get(Registrering, registrering.registrering_id) is not None:
                return {"melding": "Registreringen finnes allerede",
                        "registrering_id": registrering.registrering_id}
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
    except PermissionError as feil:
        # F45: jobben tilhører en annen montør
        raise HTTPException(status_code=403, detail=str(feil))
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


# ---------------------------------------------------------------------------
# F23: Sjefen legger inn dagsplan
# ---------------------------------------------------------------------------

class NyJobbIDagsplan(BaseModel):
    montor_id: int
    kunde_id: int
    dato: date                 # «2026-12-10»
    starttid: time             # «08:00»
    sluttid: time              # «09:30»
    oppdrag: str = Field(max_length=MAKS_OPPDRAG)   # f.eks. «Bytte vindu, kjøkken»
    opprettet_av_id: int | None = None


def jobb_til_dict(jobb: Jobb) -> dict:
    return {
        "id": jobb.id,
        "montor_id": jobb.montor_id,
        "kunde_id": jobb.kunde_id,
        "kunde": jobb.kunde.navn if jobb.kunde else None,
        "adresse": jobb.kunde.gateadresse if jobb.kunde else None,
        "dato": jobb.dato.isoformat(),
        "starttid": jobb.starttid.strftime("%H:%M"),
        "sluttid": jobb.sluttid.strftime("%H:%M"),
        "oppdrag": jobb.oppdrag,
        "rekkefolge": jobb.rekkefolge,
        "status": jobb.status.value,
    }


@app.get("/montorer")
def hent_montorer():
    """Håndverkerne sjefen kan velge i skjemaet."""
    return [{"id": b.id, "navn": b.navn} for b in db.hent_montorer()]


@app.get("/kunder")
def hent_kunder():
    """Kundene sjefen kan velge i skjemaet."""
    return [{"id": k.id, "navn": k.navn, "adresse": k.gateadresse} for k in db.hent_kunder()]


@app.post("/dagsplan")
def legg_til_i_dagsplan(jobb: NyJobbIDagsplan):
    """Sjefen legger en jobb inn i dagsplanen til en håndverker."""
    try:
        ny = db.legg_til_i_dagsplan(
            montor_id=jobb.montor_id,
            kunde_id=jobb.kunde_id,
            dato=jobb.dato,
            starttid=jobb.starttid,
            sluttid=jobb.sluttid,
            oppdrag=jobb.oppdrag,
            opprettet_av_id=jobb.opprettet_av_id,
        )
    except LookupError as feil:
        raise HTTPException(status_code=404, detail=str(feil))
    except ValueError as feil:
        raise HTTPException(status_code=400, detail=str(feil))
    return {"melding": "Jobben er lagt inn i dagsplanen", "jobb_id": ny.id}


@app.get("/dagsplan/{montor_id}")
def hent_dagsplan(montor_id: int, dato: date | None = None):
    """Dagsplanen til én håndverker (i dag hvis ingen dato er gitt)."""
    if db.hent_bruker(montor_id) is None:
        raise HTTPException(status_code=404, detail=f"Fant ingen montør med id {montor_id}")
    return [jobb_til_dict(j) for j in db.hent_dagens_jobber(montor_id, dato)]


db.opprett_database()
db.slett_gamle_registreringer()   # F48: sletter registreringer eldre enn 5 år hver gang API-et starter
opprett_henvendelse_database()