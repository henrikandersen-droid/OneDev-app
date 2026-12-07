import sys
import unittest
from datetime import date, datetime, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from job_service import JobService  # noqa: E402
from models import Job  # noqa: E402


def lag_tjeneste(*jobber: Job) -> JobService:
    tjeneste = JobService()
    tjeneste._jobber = list(jobber)
    return tjeneste


def kl(t: int, m: int = 0) -> datetime:
    return datetime.combine(date.today(), time(t, m))


class TestNesteJobb(unittest.TestCase):
    def test_testdata_gir_jobben_som_pagar(self):
                # Jobbene hentes nå fra databasen, så testdataene må finnes først.
        from backend.seed import ferske_testdata
        ferske_testdata()
        self.assertEqual(JobService().hent_neste_jobb().kunde, "Per Hansen")

    def test_tar_forste_ikke_ferdige_etter_tid(self):
        t = lag_tjeneste(
            Job("B", "B", "x", kl(12), "Service"),
            Job("A", "A", "x", kl(8), "Service", "ferdig"),
            Job("C", "C", "x", kl(10), "Service"),
        )
        self.assertEqual(t.hent_neste_jobb().id, "C")

    def test_ingen_neste_nar_alt_er_ferdig(self):
        t = lag_tjeneste(Job("A", "A", "x", kl(8), "Service", "ferdig"))
        self.assertIsNone(t.hent_neste_jobb())

    def test_ingen_neste_uten_jobber(self):
        self.assertIsNone(lag_tjeneste().hent_neste_jobb())


if __name__ == "__main__":
    unittest.main()
