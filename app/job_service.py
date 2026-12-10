import sys
from datetime import date, datetime, time, timedelta
from models import Job
from innlogging import innlogget_bruker_id

from pathlib import Path

# Gjør backend/ tilgjengelig når appen startes fra app-mappen.
# append (ikke insert) så «models» over fortsatt er app/models.py.
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend import database as db

# Databasen og appen bruker ulike navn på statusene.
STATUS_FRA_DATABASE = {
    "planlagt": "planlagt",
    "naa": "pågår",
    "registrert": "ferdig",
    "oppfolging": "ferdig",   # jobben er gjort, men kontoret må følge opp
}


def til_job(jobb) -> Job:
    """Gjør om en jobb fra databasen (backend) til en Job som skjermene bruker."""
    kunde = jobb.kunde
    adresse = kunde.gateadresse
    if kunde.postnummer or kunde.sted:
        adresse += f", {kunde.postnummer or ''} {kunde.sted or ''}".rstrip()

    return Job(
        id=f"J-{jobb.id}",
        kunde=kunde.navn,
        adresse=adresse,
        tidspunkt=datetime.combine(jobb.dato, jobb.starttid),
        type=jobb.oppdrag,
        status=STATUS_FRA_DATABASE[jobb.status.value],
    )

class JobService:
    """Henter jobber fra databasen (backend/). 
    Senere: API fra F27 (Mahnoor).

    def __init__(self, montor_id: int = STANDARD_MONTOR_ID):
        db.opprett_database()
        self._jobber = [til_job(j) for j in db.hent_alle_jobber(montor_id)]
        
        
        idag = date.today()
        imorgen = idag + timedelta(days=1)
        self._jobber = [
            Job("J-103", "Berg Rør AS", "Thorvald Meyers gate 40, 0555 Oslo",
                datetime.combine(idag, time(13, 0)), "Reparasjon"),
            Job("J-101", "Hansen Bygg AS", "Storgata 12, 0155 Oslo",
                datetime.combine(idag, time(8, 0)), "Befaring", "ferdig"),
            Job("J-102", "Nilsen Eiendom", "Bogstadveien 27, 0355 Oslo",
                datetime.combine(idag, time(10, 30)), "Montering", "pågår"),
            Job("J-104", "Lie Renhold", "Grønland 18, 0188 Oslo",
                datetime.combine(idag, time(15, 15)), "Service"),
            # Jobb i morgen – skal IKKE vises i dag (tester filteret)
            Job("J-105", "Tveit Snekkeri", "Kirkeveien 64, 0364 Oslo",
                datetime.combine(imorgen, time(9, 0)), "Befaring"),
        ]
        """
    
    def __init__(self, montor_id: int | None = None):
        montor_id = montor_id or innlogget_bruker_id()   # den som er logget inn (F14)
        db.opprett_database()   # lager tabellene hvis de mangler, så appen ikke krasjer
        self._jobber = [til_job(j) for j in db.hent_alle_jobber(montor_id)]
        
    def hent_dagens_jobber(self, dag: date | None = None) -> list[Job]:
        dag = dag or date.today()
        jobber = [j for j in self._jobber if j.tidspunkt.date() == dag]
        return sorted(jobber, key=lambda j: j.tidspunkt)

    def hent_neste_jobb(self, dag: date | None = None) -> Job | None:
        """Jobben som pågår nå, ellers den første som ikke er ferdig."""
        jobber = self.hent_dagens_jobber(dag)
        for jobb in jobber:
            if jobb.status == "pågår":
                return jobb
        for jobb in jobber:
            if jobb.status != "ferdig":
                return jobb
        return None
