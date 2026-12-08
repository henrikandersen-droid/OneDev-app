from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime
import sqlite3
from pathlib import Path

app = FastAPI(title="OneDevOS API")

# Databasen ligger alltid ved siden av api.py, uansett hvilken mappe API-et startes fra.
# Da finner API-et de samme registreringene igjen etter omstart.
DB_FIL = Path(__file__).resolve().parent / "onedevos.db"


def opprett_database():
    tilkobling = sqlite3.connect(DB_FIL)
    peker = tilkobling.cursor()

    peker.execute("""
        CREATE TABLE IF NOT EXISTS registreringer (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kunde TEXT,
            adresse TEXT,
            jobb TEXT,
            status TEXT,
            neste_handling TEXT,
            opprettet TEXT
        )
    """)

    tilkobling.commit()
    tilkobling.close()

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
    kunde: str
    adresse: str
    jobb: str
    status: str
    neste_handling: str


class NyHenvendelse(BaseModel):
    kunde: str
    kontaktperson: str = ""
    telefon: str
    beskrivelse: str


@app.get("/")
def hjem():
    return {"melding": "OneDevOS API kjører"}


@app.post("/registreringer")
def opprett_registrering(registrering: Jobbregistrering):
    tilkobling = sqlite3.connect(DB_FIL)
    peker = tilkobling.cursor()

    opprettet = datetime.now().isoformat()

    peker.execute("""
        INSERT INTO registreringer
        (kunde, adresse, jobb, status, neste_handling, opprettet)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        registrering.kunde,
        registrering.adresse,
        registrering.jobb,
        registrering.status,
        registrering.neste_handling,
        opprettet
    ))

    registrering_id = peker.lastrowid

    tilkobling.commit()
    tilkobling.close()

    return {
        "melding": "Registrering lagret",
        "registrering": {
            "id": registrering_id,
            "kunde": registrering.kunde,
            "adresse": registrering.adresse,
            "jobb": registrering.jobb,
            "status": registrering.status,
            "neste_handling": registrering.neste_handling,
            "opprettet": opprettet
        }
    }

@app.get("/registreringer")
def hent_registreringer():
    tilkobling = sqlite3.connect(DB_FIL)
    tilkobling.row_factory = sqlite3.Row
    peker = tilkobling.cursor()

    peker.execute("SELECT * FROM registreringer ORDER BY id")
    resultat = [dict(rad) for rad in peker.fetchall()]

    tilkobling.close()

    return resultat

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


opprett_database()
opprett_henvendelse_database()
