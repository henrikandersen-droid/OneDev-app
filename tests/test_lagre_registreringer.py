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
from backend.models import Bruker, Firma, Jobb, Kunde  # noqa: E402


class TestLagreRegistreringer(unittest.TestCase):
    def setUp(self):
        # Bruker en egen testdatabase, så den ekte app.db ikke røres
        self.mappe = tempfile.TemporaryDirectory()
        self.ekte_engine = db.engine
        db.engine = create_engine(f"sqlite:///{(Path(self.mappe.name) / 'test.db').as_posix()}")
        db.opprett_database()

        # en jobb å registrere på
        with db.ny_session() as s:
            firma = Firma(navn="Testfirma")
            s.add(firma)
            s.commit()
            s.refresh(firma)
            bruker = Bruker(firma_id=firma.id, navn="Ola")
            kunde = Kunde(firma_id=firma.id, navn="Testkunde AS", gateadresse="Testveien 1")
            s.add_all([bruker, kunde])
            s.commit()
            jobb = Jobb(montor_id=bruker.id, kunde_id=kunde.id, dato=date.today(),
                        starttid=time(8, 0), sluttid=time(9, 0), oppdrag="Service")
            s.add(jobb)
            s.commit()
            self.jobb_id, self.bruker_id = jobb.id, bruker.id

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def test_databasen_ligger_i_prosjektmappen(self):
        self.assertEqual(Path(self.ekte_engine.url.database),
                         Path(api.__file__).resolve().parent / "app.db")

    def test_registrering_finnes_etter_ny_oppstart(self):
        with TestClient(api.app) as klient:
            svar = klient.post("/registreringer", json={
                "jobb_id": self.jobb_id,
                "bruker_id": self.bruker_id,
                "hva_skjedde": "ferdig",
                "videre": "ring_kunden",
            })
            self.assertEqual(svar.status_code, 200)

        # Ny klient og ny oppstart av tabellene, som når API-et startes på nytt
        db.opprett_database()
        with TestClient(api.app) as klient:
            registreringer = klient.get("/registreringer").json()

        self.assertEqual(len(registreringer), 1)
        self.assertEqual(registreringer[0]["kunde"], "Testkunde AS")
        self.assertEqual(registreringer[0]["neste_handling"], "ring_kunden")

    def test_ukjent_jobb_gir_404(self):
        with TestClient(api.app) as klient:
            svar = klient.post("/registreringer", json={
                "jobb_id": 9999, "bruker_id": self.bruker_id, "hva_skjedde": "ferdig"})
        self.assertEqual(svar.status_code, 404)

    def test_f18_samme_registrering_lagres_ikke_to_ganger(self):
        # Appen har lagret den selv (uten nett), og sender den senere med id-en.
        reg = db.lagre_registrering(self.jobb_id, self.bruker_id, "ferdig")
        with TestClient(api.app) as klient:
            svar = klient.post("/registreringer", json={
                "registrering_id": reg.id, "jobb_id": self.jobb_id,
                "bruker_id": self.bruker_id, "hva_skjedde": "ferdig"})
            self.assertEqual(svar.status_code, 200)
            self.assertEqual(len(klient.get("/registreringer").json()), 1)


if __name__ == "__main__":
    unittest.main()