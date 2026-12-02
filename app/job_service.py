from datetime import date, datetime, time, timedelta
from models import Job


class JobService:
    """Henter jobber. Nå: testdata. Senere: API fra F27 (Mahnoor)."""

    def __init__(self):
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
