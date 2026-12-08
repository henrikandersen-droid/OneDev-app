"""F22: Kontoret sender svar, og montøren ser det."""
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
from backend.models import Bruker, Firma, HvaSkjedde, Jobb, Kunde, Videre  # noqa: E402


class TestSvarFraKontoret(unittest.TestCase):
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
            bruker = Bruker(firma_id=firma.id, navn="Ola")
            kunde = Kunde(firma_id=firma.id, navn="Testkunde AS", gateadresse="Testveien 1")
            s.add_all([bruker, kunde])
            s.commit()
            jobb = Jobb(montor_id=bruker.id, kunde_id=kunde.id, dato=date.today(),
                        starttid=time(8, 0), sluttid=time(9, 0), oppdrag="Service")
            s.add(jobb)
            s.commit()
            self.bruker_id = bruker.id
            jobb_id = jobb.id

        reg = db.lagre_registrering(jobb_id, self.bruker_id, HvaSkjedde.IKKE_HJEMME, Videre.NY_AVTALE)
        self.reg_id = reg.id

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def test_kontoret_sender_svar_og_montoren_ser_det(self):
        with TestClient(api.app) as klient:
            svar = klient.post(f"/registreringer/{self.reg_id}/svar",
                               json={"tekst": "Ny tid er booket"})
            self.assertEqual(svar.status_code, 200)

            # Huben ser svaret på registreringen
            registreringer = klient.get("/registreringer").json()
            self.assertEqual(registreringer[0]["svar"], "Ny tid er booket")

        # Appen ser svaret
        alle_svar = db.hent_svar_til_montor(self.bruker_id)
        self.assertEqual(len(alle_svar), 1)
        svar, registrering = alle_svar[0]
        self.assertEqual(svar.tekst, "Ny tid er booket")
        self.assertEqual(registrering.jobb.kunde.navn, "Testkunde AS")

    def test_nytt_svar_er_ulest_til_montoren_har_sett_det(self):
        svar = db.lagre_kontor_svar(self.reg_id, "Ny tid er booket")
        self.assertFalse(svar.lest)

        db.marker_svar_som_lest([svar.id])

        lagret, _ = db.hent_svar_til_montor(self.bruker_id)[0]
        self.assertTrue(lagret.lest)

    def test_tomt_svar_gir_400(self):
        with TestClient(api.app) as klient:
            svar = klient.post(f"/registreringer/{self.reg_id}/svar", json={"tekst": "  "})
        self.assertEqual(svar.status_code, 400)

    def test_ukjent_registrering_gir_404(self):
        with TestClient(api.app) as klient:
            svar = klient.post("/registreringer/9999/svar", json={"tekst": "Hei"})
        self.assertEqual(svar.status_code, 404)


if __name__ == "__main__":
    unittest.main()
