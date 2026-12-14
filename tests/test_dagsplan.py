"""F23: Sjefen legger inn dagens jobber for hver håndverker."""
import sys
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient
from sqlmodel import create_engine

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import api  # noqa: E402
from backend import database as db  # noqa: E402
from backend.models import Bruker, Firma, Kunde, Rolle  # noqa: E402


class TestDagsplan(unittest.TestCase):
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
            s.refresh(firma)
            ola = Bruker(firma_id=firma.id, navn="Ola", rolle=Rolle.MONTOR)
            kari = Bruker(firma_id=firma.id, navn="Kari", rolle=Rolle.MONTOR)
            tor = Bruker(firma_id=firma.id, navn="Tor", rolle=Rolle.SJEF)
            kunde = Kunde(firma_id=firma.id, navn="Per Hansen", gateadresse="Kirkeveien 4")
            s.add_all([ola, kari, tor, kunde])
            s.commit()
            self.ola, self.kari, self.tor, self.kunde = ola.id, kari.id, tor.id, kunde.id

        self.klient = TestClient(api.app)
        self.i_dag = date.today().isoformat()

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def legg_inn(self, montor_id, starttid, sluttid, oppdrag, dato=None):
        return self.klient.post("/dagsplan", json={
            "montor_id": montor_id, "kunde_id": self.kunde, "dato": dato or self.i_dag,
            "starttid": starttid, "sluttid": sluttid, "oppdrag": oppdrag,
        })

    def test_to_jobber_kommer_tilbake_i_riktig_rekkefolge(self):
        # Legges inn i «feil» rekkefølge, men skal sorteres etter klokkeslett
        self.assertEqual(self.legg_inn(self.ola, "13:00", "14:00", "Service").status_code, 200)
        self.assertEqual(self.legg_inn(self.ola, "08:00", "09:00", "Bytte vindu").status_code, 200)

        plan = self.klient.get(f"/dagsplan/{self.ola}").json()
        self.assertEqual([j["oppdrag"] for j in plan], ["Bytte vindu", "Service"])
        self.assertEqual([j["rekkefolge"] for j in plan], [1, 2])
        self.assertEqual(plan[0]["kunde"], "Per Hansen")
        self.assertEqual(plan[0]["status"], "planlagt")

    def test_annen_montor_ser_ikke_jobbene(self):
        self.legg_inn(self.ola, "08:00", "09:00", "Bytte vindu")
        self.assertEqual(self.klient.get(f"/dagsplan/{self.kari}").json(), [])

    def test_jobben_vises_i_montorens_dagens_jobber(self):
        # Samme funksjon som «Dagens jobber» i appen bruker (via JobService)
        self.legg_inn(self.ola, "08:00", "09:00", "Bytte vindu")
        self.assertEqual([j.oppdrag for j in db.hent_alle_jobber(self.ola)], ["Bytte vindu"])

    def test_annen_dato_vises_ikke_i_dag(self):
        i_morgen = (date.today() + timedelta(days=1)).isoformat()
        self.legg_inn(self.ola, "08:00", "09:00", "Befaring", dato=i_morgen)
        self.assertEqual(self.klient.get(f"/dagsplan/{self.ola}").json(), [])
        self.assertEqual(len(self.klient.get(f"/dagsplan/{self.ola}?dato={i_morgen}").json()), 1)

    def test_bare_montorer_kan_velges(self):
        navn = [m["navn"] for m in self.klient.get("/montorer").json()]
        self.assertEqual(navn, ["Kari", "Ola"])
        self.assertEqual(self.legg_inn(self.tor, "08:00", "09:00", "Service").status_code, 404)

    def test_feil_gir_400_eller_404(self):
        self.assertEqual(self.legg_inn(self.ola, "10:00", "09:00", "Service").status_code, 400)
        self.assertEqual(self.legg_inn(self.ola, "08:00", "09:00", "   ").status_code, 400)
        self.assertEqual(self.legg_inn(9999, "08:00", "09:00", "Service").status_code, 404)
        self.assertEqual(self.klient.get("/dagsplan/9999").status_code, 404)


if __name__ == "__main__":
    unittest.main()
