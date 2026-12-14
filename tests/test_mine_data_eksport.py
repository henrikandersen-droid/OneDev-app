"""Tester for F16: laste ned og be om sletting av egne data."""
import json
import sys
import tempfile
import unittest
from datetime import date, time
from pathlib import Path

from sqlmodel import create_engine

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402
from backend.mine_data import (  # noqa: E402
    apen_sletteforesporsel, be_om_sletting, lagre_mine_data, samle_mine_data,
)
from backend.models import Bruker, Firma, HvaSkjedde, Jobb, Kunde  # noqa: E402


class TestMineData(unittest.TestCase):
    def setUp(self):
        # Egen testdatabase, så den ekte app.db ikke røres
        self.mappe = tempfile.TemporaryDirectory()
        self.ekte_engine = db.engine
        db.engine = create_engine(f"sqlite:///{(Path(self.mappe.name) / 'test.db').as_posix()}")
        db.opprett_database()
        with db.ny_session() as s:
            firma = Firma(navn="Test AS")
            s.add(firma)
            s.commit()
            ola = Bruker(firma_id=firma.id, navn="Ola", brukernavn="ola")
            kari = Bruker(firma_id=firma.id, navn="Kari", brukernavn="kari")
            db.sett_passord(ola, "hemmelig123")
            kunde = Kunde(firma_id=firma.id, navn="Per", gateadresse="Kirkeveien 4")
            s.add_all([ola, kari, kunde])
            s.commit()
            self.ola, self.kari = ola.id, kari.id
            jobb = Jobb(montor_id=ola.id, kunde_id=kunde.id, dato=date.today(),
                        starttid=time(8), sluttid=time(9), oppdrag="Bytte vindu")
            s.add(jobb)
            s.commit()
            self.jobb = jobb.id
        db.lagre_registrering(self.jobb, self.ola, HvaSkjedde.FERDIG)

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def test_eksport_har_profil_og_registreringer(self):
        data = samle_mine_data(self.ola)
        self.assertEqual(data["profil"]["navn"], "Ola")
        self.assertEqual(len(data["jobbregistreringer"]), 1)
        self.assertEqual(data["jobbregistreringer"][0]["kunde"], "Per")

    def test_eksport_har_aldri_passord(self):
        tekst = json.dumps(samle_mine_data(self.ola))
        self.assertNotIn("passord", tekst)
        self.assertNotIn("salt", tekst)

    def test_eksport_har_bare_egne_data(self):
        self.assertEqual(samle_mine_data(self.kari)["jobbregistreringer"], [])

    def test_eksport_tar_med_posisjon(self):
        data = samle_mine_data(self.ola, posisjon={"deling_på": False, "punkter": []})
        self.assertFalse(data["posisjon"]["deling_på"])

    def test_lagre_lager_json_fil(self):
        fil = lagre_mine_data(self.ola, self.mappe.name)
        self.assertTrue(fil.exists())
        self.assertEqual(json.loads(fil.read_text(encoding="utf-8"))["profil"]["navn"], "Ola")

    def test_ukjent_bruker_gir_feil(self):
        with self.assertRaises(KeyError):
            samle_mine_data(9999)

    def test_sletting_lagres(self):
        self.assertIsNone(apen_sletteforesporsel(self.ola))
        be_om_sletting(self.ola)
        self.assertIsNotNone(apen_sletteforesporsel(self.ola))
        self.assertIsNone(apen_sletteforesporsel(self.kari))

    def test_sletting_blir_ikke_dobbel(self):
        forste = be_om_sletting(self.ola)
        andre = be_om_sletting(self.ola)
        self.assertEqual(forste.id, andre.id)


if __name__ == "__main__":
    unittest.main()