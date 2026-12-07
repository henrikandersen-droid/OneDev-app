from job_service import JobService


class BrukerJobber:

    TILDELTE_JOBBER = {
        "ola": ["J-101", "J-102", "J-103"],
        "kari": ["J-104", "J-105"],
    }

    def __init__(self):
        self.job_service = JobService()

    def hent_dagens_jobber(self, brukernavn):
        alle_jobber = self.job_service.hent_dagens_jobber()

        tildelte_ider = self.TILDELTE_JOBBER.get(brukernavn, [])

        return [
            jobb for jobb in alle_jobber
            if jobb.id in tildelte_ider
        ]

    def hent_neste_jobb(self, brukernavn):
        jobber = self.hent_dagens_jobber(brukernavn)

        for jobb in jobber:
            if jobb.status == "pågår":
                return jobb

        for jobb in jobber:
            if jobb.status != "ferdig":
                return jobb

        return None
