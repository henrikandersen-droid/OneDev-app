"""Tester for F44: bytte passord."""
import sys
import tempfile
import unittest
from pathlib import Path

from sqlmodel import create_engine

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402
from backend.models import Bruker, Firma  # noqa: E402
from backend.passord import bytt_passord, sjekk_nytt_passord  # noqa: E402


class TestPassordregler(unittest.TestCase):
    def test_godkjent(self):
        self.assertIsNone(sjekk_nytt_passord("1234", "nyttpass1", "nyttpass1"))

    def test_for_kort(self):
        self.assertIn("minst", sjekk_nytt_passord("1234", "kort", "kort"))

    def test_ikke_like(self):
        self.assertIn("ikke like", sjekk_nytt_passord("1234", "nyttpass1", "nyttpass2"))

    def test_samme_som_gammelt(self):
        self.assertIn("forskjellig", sjekk_nytt_passord("gammelt12", "gammelt12", "gammelt12"))

    def test_tomt_felt(self):
        self.assertIn("Fyll ut", sjekk_nytt_passord("", "nyttpass1", "nyttpass1"))


class TestByttPassord(unittest.TestCase):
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
            bruker = Bruker(firma_id=firma.id, navn="Ola Test", brukernavn="olatest")
            db.sett_passord(bruker, "1234")
            s.add(bruker)
            s.commit()
            self.bruker_id = bruker.id

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def test_bytt_og_logg_inn_med_nytt(self):
        self.assertIsNone(bytt_passord(self.bruker_id, "1234", "nyttpass1", "nyttpass1"))
        self.assertIsNotNone(db.logg_inn("olatest", "nyttpass1"))
        self.assertIsNone(db.logg_inn("olatest", "1234"))

    def test_feil_gammelt_passord(self):
        self.assertIn("feil", bytt_passord(self.bruker_id, "galt", "nyttpass1", "nyttpass1"))
        self.assertIsNotNone(db.logg_inn("olatest", "1234"))   # uendret

    def test_passordet_lagres_ikke_i_klartekst(self):
        bytt_passord(self.bruker_id, "1234", "nyttpass1", "nyttpass1")
        with db.ny_session() as s:
            bruker = s.get(Bruker, self.bruker_id)
            self.assertNotIn("nyttpass1", bruker.passord_hash)


if __name__ == "__main__":
    unittest.main()