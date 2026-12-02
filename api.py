from fastapi import FastAPI
from pydantic import BaseModel
from datetime import datetime
import sqlite3

app = FastAPI(title="OneDevOS API")


def opprett_database():
    tilkobling = sqlite3.connect("onedevos.db")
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


class Jobbregistrering(BaseModel):
    kunde: str
    adresse: str
    jobb: str
    status: str
    neste_handling: str


@app.get("/")
def hjem():
    return {"melding": "OneDevOS API kjører"}


@app.post("/registreringer")
def opprett_registrering(registrering: Jobbregistrering):
    tilkobling = sqlite3.connect("onedevos.db")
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
    tilkobling = sqlite3.connect("onedevos.db")
    tilkobling.row_factory = sqlite3.Row
    peker = tilkobling.cursor()

    peker.execute("SELECT * FROM registreringer ORDER BY id")
    resultat = [dict(rad) for rad in peker.fetchall()]

    tilkobling.close()

    return resultat

opprett_database()
