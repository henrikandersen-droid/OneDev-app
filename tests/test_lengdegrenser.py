"""F46: API-et avviser for lang tekst med 422, og ingenting lagres."""
import sys
import tempfile
import unittest
from datetime import date, time
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import create_engine, select

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import api  # noqa: E402
from backend import database as db  # noqa: E402
from backend.models import (  # noqa: E402
    Bruker, Firma, HvaSkjedde, Jobb, KontorSvar, Kunde, Rolle,
)


class TestLengdegrenser(unittest.TestCase):
    def setUp(self):
        # Egen testdatabase, så den ekte app.db ikke røres
        self.mappe = tempfile.TemporaryDirectory()
        self.ekte_engine = db.engine
        db.engine = create_engine(f"sqlite:///{(Path(self.mappe.name) / 'test.db').as_posix()}")
        db.opprett_database()

        with db.ny_session() as s:
            firma = Firma(navn="Testfirma")
            s.add(firma)
            s.commit()
            ola = Bruker(firma_id=firma.id, navn="Ola", rolle=Rolle.MONTOR)
            kunde = Kunde(firma_id=firma.id, navn="Per Hansen", gateadresse="Testveien 1")
            s.add_all([ola, kunde])
            s.commit()
            jobb = Jobb(montor_id=ola.id, kunde_id=kunde.id, dato=date.today(),
                        starttid=time(8, 0), sluttid=time(9, 0), oppdrag="Service")
            s.add(jobb)
            s.commit()
            self.ola, self.kunde, self.jobb_id = ola.id, kunde.id, jobb.id

        self.reg_id = db.lagre_registrering(self.jobb_id, self.ola, HvaSkjedde.FERDIG).id
        self.klient = TestClient(api.app)

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def antall_svar(self):
        with db.ny_session() as s:
            return len(s.exec(select(KontorSvar)).all())

    def test_vanlig_svar_virker(self):
        svar = self.klient.post(f"/registreringer/{self.reg_id}/svar", json={"tekst": "Ny tid er booket"})
        self.assertEqual(svar.status_code, 200)
        self.assertEqual(self.antall_svar(), 1)

    def test_for_langt_svar_avvises(self):
        svar = self.klient.post(f"/registreringer/{self.reg_id}/svar",
                                json={"tekst": "a" * (api.MAKS_TEKST + 1)})
        self.assertEqual(svar.status_code, 422)
        self.assertEqual(self.antall_svar(), 0)

    def test_for_lang_henvendelse_avvises(self):
        # Avvises før noe skrives til databasen
        svar = self.klient.post("/henvendelser", json={
            "kunde": "Per", "telefon": "12345678",
            "beskrivelse": "a" * (api.MAKS_TEKST + 1),
        })
        self.assertEqual(svar.status_code, 422)

    def test_for_langt_telefonnummer_avvises(self):
        svar = self.klient.post("/henvendelser", json={
            "kunde": "Per", "telefon": "1" * (api.MAKS_TELEFON + 1), "beskrivelse": "Lekkasje",
        })
        self.assertEqual(svar.status_code, 422)

    def test_for_langt_oppdrag_i_dagsplan_avvises(self):
        svar = self.klient.post("/dagsplan", json={
            "montor_id": self.ola, "kunde_id": self.kunde, "dato": date.today().isoformat(),
            "starttid": "10:00", "sluttid": "11:00", "oppdrag": "a" * (api.MAKS_OPPDRAG + 1),
        })
        self.assertEqual(svar.status_code, 422)
        with db.ny_session() as s:
            self.assertEqual(len(s.exec(select(Jobb)).all()), 1)   # bare jobben fra setUp


if __name__ == "__main__":
    unittest.main()