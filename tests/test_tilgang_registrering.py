"""F45: En montør kan bare registrere på sine egne jobber."""
import sys
import tempfile
import unittest
from datetime import date, time
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import create_engine

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import api  # noqa: E402
from backend import database as db  # noqa: E402
from backend.models import Bruker, Firma, HvaSkjedde, Jobb, JobbStatus, Kunde  # noqa: E402


class TestTilgangRegistrering(unittest.TestCase):
    def setUp(self):
        # Egen testdatabase, så den ekte app.db ikke røres
        self.mappe = tempfile.TemporaryDirectory()
        self.ekte_engine = db.engine
        db.engine = create_engine(f"sqlite:///{(Path(self.mappe.name) / 'test.db').as_posix()}")
        db.opprett_database()

        # Ola har en jobb. Kari er en annen montør i samme firma.
        with db.ny_session() as s:
            firma = Firma(navn="Testfirma")
            s.add(firma)
            s.commit()
            ola = Bruker(firma_id=firma.id, navn="Ola")
            kari = Bruker(firma_id=firma.id, navn="Kari")
            kunde = Kunde(firma_id=firma.id, navn="Testkunde AS", gateadresse="Testveien 1")
            s.add_all([ola, kari, kunde])
            s.commit()
            jobb = Jobb(montor_id=ola.id, kunde_id=kunde.id, dato=date.today(),
                        starttid=time(8, 0), sluttid=time(9, 0), oppdrag="Service")
            s.add(jobb)
            s.commit()
            self.jobb_id, self.ola, self.kari = jobb.id, ola.id, kari.id

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def jobbstatus(self):
        with db.ny_session() as s:
            return s.get(Jobb, self.jobb_id).status

    def test_montor_kan_registrere_paa_egen_jobb(self):
        reg = db.lagre_registrering(self.jobb_id, self.ola, HvaSkjedde.FERDIG)
        self.assertIsNotNone(reg.id)

    def test_annen_montor_kan_ikke_registrere(self):
        with self.assertRaises(PermissionError):
            db.lagre_registrering(self.jobb_id, self.kari, HvaSkjedde.FERDIG)
        self.assertEqual(self.jobbstatus(), JobbStatus.PLANLAGT)   # jobben er ikke endret

    def test_api_svarer_403_paa_andres_jobb(self):
        with TestClient(api.app) as klient:
            svar = klient.post("/registreringer", json={
                "jobb_id": self.jobb_id,
                "bruker_id": self.kari,
                "hva_skjedde": "ferdig",
            })
        self.assertEqual(svar.status_code, 403)
        self.assertEqual(self.jobbstatus(), JobbStatus.PLANLAGT)

    def test_api_godtar_egen_jobb(self):
        with TestClient(api.app) as klient:
            svar = klient.post("/registreringer", json={
                "jobb_id": self.jobb_id,
                "bruker_id": self.ola,
                "hva_skjedde": "ferdig",
            })
        self.assertEqual(svar.status_code, 200)


if __name__ == "__main__":
    unittest.main()