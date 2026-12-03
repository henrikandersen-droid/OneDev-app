"""
Fyller databasen med testdata fra prototypen.
Alle navn, adresser og telefonnumre er oppdiktet.

Kjør fra prosjektmappen:
  python -m backend.seed               (legger inn data hvis databasen er tom)
  python -m backend.seed --nullstill   (sletter alt og starter på nytt)
"""

import sys
from datetime import date, time

from sqlmodel import SQLModel, select

from .database import engine, ny_session, opprett_database
from .models import Bruker, Firma, Jobb, JobbStatus, Kunde, Rolle


def nullstill() -> None:
    """Sletter alle tabeller og lager dem på nytt (virker for både SQLite og PostgreSQL)."""
    SQLModel.metadata.drop_all(engine)
    print("Databasen er tømt.")


def fyll_testdata() -> None:
    opprett_database()

    with ny_session() as s:
        if s.exec(select(Firma)).first() is not None:
            print("Databasen har allerede data. Bruk --nullstill for å starte på nytt.")
            return

        firma = Firma(navn="Hansen Bygg AS")
        s.add(firma)
        s.commit()
        s.refresh(firma)

        # --- Brukere ---
        ola = Bruker(firma_id=firma.id, navn="Ola Hansen", telefon="+47 900 00 001", rolle=Rolle.MONTOR)
        tor = Bruker(firma_id=firma.id, navn="Tor", telefon="+47 900 00 002", rolle=Rolle.SJEF)
        lise = Bruker(firma_id=firma.id, navn="Lise", telefon="+47 900 00 003", rolle=Rolle.KONTOR)
        s.add_all([ola, tor, lise])

        # --- Kunder ---
        per = Kunde(firma_id=firma.id, navn="Per Hansen", gateadresse="Kirkeveien 4")
        kari = Kunde(firma_id=firma.id, navn="Kari Nordmann", telefon="+47 912 34 567", gateadresse="Storgata 12")
        ali = Kunde(firma_id=firma.id, navn="Ali Rahman", telefon="+47 934 56 789", gateadresse="Parkveien 7")
        ingrid = Kunde(firma_id=firma.id, navn="Ingrid Berg", gateadresse="Fjordgata 21")
        jonas = Kunde(firma_id=firma.id, navn="Jonas Lie", gateadresse="Sagveien 3")
        s.add_all([per, kari, ali, ingrid, jonas])
        s.commit()

        # --- Dagens jobber for Ola ---
        i_dag = date.today()
        jobber = [
            (per, time(8, 0), time(9, 30), "Montere dørhåndtak", JobbStatus.NAA),
            (kari, time(10, 0), time(11, 30), "Bytte vindu, kjøkken", JobbStatus.PLANLAGT),
            (ali, time(12, 30), time(13, 30), "Tette lekkasje under vask", JobbStatus.PLANLAGT),
            (ingrid, time(14, 0), time(14, 45), "Befaring bad", JobbStatus.PLANLAGT),
            (jonas, time(15, 15), time(16, 0), "Skifte terskel", JobbStatus.PLANLAGT),
        ]
        for nr, (kunde, start, slutt, oppdrag, status) in enumerate(jobber, start=1):
            s.add(Jobb(
                montor_id=ola.id,
                kunde_id=kunde.id,
                opprettet_av_id=tor.id,
                dato=i_dag,
                starttid=start,
                sluttid=slutt,
                oppdrag=oppdrag,
                rekkefolge=nr,
                status=status,
            ))
        s.commit()

    print("Testdata lagt inn: Hansen Bygg AS, 3 brukere, 5 kunder og 5 jobber i dag.")
    print("Brukere: Ola (id 1, montør), Tor (id 2, sjef), Lise (id 3, kontor).")


def ferske_testdata() -> None:
    """
    For utvikling: sørger for at det alltid finnes testjobber med DAGENS dato.

    - Tom database          → legger inn testdata
    - Jobber fra i dag      → gjør ingenting (det du har registrert i dag beholdes)
    - Bare gamle jobber     → sletter alt og lager ferske testdata

    OBS: Sletter hele databasen når dagen er ny. Bruk bare med testdata.
    """
    fyll_testdata()

    with ny_session() as s:
        jobber_i_dag = s.exec(select(Jobb).where(Jobb.dato == date.today())).first()

    if jobber_i_dag is None:
        print("Testdataene er fra en tidligere dag – lager ferske.")
        nullstill()
        fyll_testdata()


if __name__ == "__main__":
    if "--nullstill" in sys.argv:
        nullstill()
    fyll_testdata()