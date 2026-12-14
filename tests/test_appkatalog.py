"""Tester for F26: appkatalog med samtykke."""
import sys
import tempfile
import unittest
from pathlib import Path

from sqlmodel import create_engine

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402
from backend.appkatalog import (  # noqa: E402
    STANDARD_APPER, fjern_app, godkjente_tilganger, har_tilgang,
    installerte_apper, legg_til_app,
)
from backend.models import Firma  # noqa: E402


class TestAppkatalog(unittest.TestCase):
    def setUp(self):
        # Egen testdatabase, så den ekte app.db ikke røres
        self.mappe = tempfile.TemporaryDirectory()
        self.ekte_engine = db.engine
        db.engine = create_engine(f"sqlite:///{(Path(self.mappe.name) / 'test.db').as_posix()}")
        db.opprett_database()
        with db.ny_session() as s:
            a, b = Firma(navn="Firma A"), Firma(navn="Firma B")
            s.add_all([a, b])
            s.commit()
            self.firma_a, self.firma_b = a.id, b.id

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def test_nytt_firma_far_standardappene(self):
        self.assertEqual(installerte_apper(self.firma_a), list(STANDARD_APPER))

    def test_fjernet_app_forsvinner_og_mister_tilgang(self):
        installerte_apper(self.firma_a)
        fjern_app(self.firma_a, "registreringer")
        self.assertNotIn("registreringer", installerte_apper(self.firma_a))
        self.assertFalse(har_tilgang(self.firma_a, "registreringer", "registreringer"))

    def test_alle_apper_fjernet_kommer_ikke_tilbake_av_seg_selv(self):
        for app_id in installerte_apper(self.firma_a):
            fjern_app(self.firma_a, app_id)
        self.assertEqual(installerte_apper(self.firma_a), [])

    def test_paakrevd_tilgang_maa_godkjennes(self):
        with self.assertRaises(ValueError):
            legg_til_app(self.firma_a, "registreringer", {"svar_fra_kontoret"})

    def test_valgfri_tilgang_kan_avslaas(self):
        legg_til_app(self.firma_a, "registreringer", {"registreringer"})
        self.assertTrue(har_tilgang(self.firma_a, "registreringer", "registreringer"))
        self.assertFalse(har_tilgang(self.firma_a, "registreringer", "svar_fra_kontoret"))

    def test_samtykke_kan_endres(self):
        legg_til_app(self.firma_a, "kontorstatus", {"alle_jobber", "kalde_henvendelser"})
        legg_til_app(self.firma_a, "kontorstatus", {"alle_jobber"})
        self.assertEqual(godkjente_tilganger(self.firma_a, "kontorstatus"), {"alle_jobber"})

    def test_firmaenes_valg_holdes_adskilt(self):
        installerte_apper(self.firma_a)
        installerte_apper(self.firma_b)
        fjern_app(self.firma_a, "kontorstatus")
        self.assertNotIn("kontorstatus", installerte_apper(self.firma_a))
        self.assertIn("kontorstatus", installerte_apper(self.firma_b))

    def test_ukjent_app_avvises(self):
        with self.assertRaises(KeyError):
            legg_til_app(self.firma_a, "finnes_ikke", set())


if __name__ == "__main__":
    unittest.main()