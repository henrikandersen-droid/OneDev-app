import sys
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import api  # noqa: E402


REGISTRERING = {
    "kunde": "Testkunde AS",
    "adresse": "Testveien 1, 0001 Oslo",
    "jobb": "J-999 – Service",
    "status": "Ferdig",
    "neste_handling": "Ring fredag",
}


class TestLagreRegistreringer(unittest.TestCase):
    def setUp(self):
        # Bruk en egen testdatabase, så den ekte databasen ikke røres
        self.mappe = tempfile.TemporaryDirectory()
        self.ekte_db = api.DB_FIL
        api.DB_FIL = Path(self.mappe.name) / "test.db"
        api.opprett_database()

    def tearDown(self):
        api.DB_FIL = self.ekte_db
        self.mappe.cleanup()

    def test_databasen_ligger_ved_siden_av_api(self):
        self.assertEqual(self.ekte_db, Path(api.__file__).resolve().parent / "onedevos.db")

    def test_registrering_finnes_etter_ny_oppstart(self):
        with TestClient(api.app) as klient:
            svar = klient.post("/registreringer", json=REGISTRERING)
            self.assertEqual(svar.status_code, 200)

        # Ny klient og ny oppstart av tabellen, som når API-et startes på nytt
        api.opprett_database()
        with TestClient(api.app) as klient:
            registreringer = klient.get("/registreringer").json()

        self.assertEqual(len(registreringer), 1)
        self.assertEqual(registreringer[0]["kunde"], "Testkunde AS")
        self.assertEqual(registreringer[0]["neste_handling"], "Ring fredag")


if __name__ == "__main__":
    unittest.main()
