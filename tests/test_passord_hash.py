"""F47: Sterkere lagring av passord (600 000 runder), og gamle hasher oppgraderes ved innlogging."""
import secrets
import sys
import tempfile
import unittest
from pathlib import Path

from sqlmodel import create_engine, select

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402
from backend.models import Bruker, Firma  # noqa: E402
from backend.passord import bytt_passord  # noqa: E402

PASSORD = "hemmelig123"


class TestPassordHash(unittest.TestCase):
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
            self.firma_id = firma.id

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def lag_bruker(self, brukernavn: str, gammel_hash: bool = False) -> int:
        """Lager en bruker. Med gammel_hash=True lagres passordet slik det ble før F47."""
        with db.ny_session() as s:
            bruker = Bruker(firma_id=self.firma_id, navn=brukernavn, brukernavn=brukernavn)
            if gammel_hash:
                bruker.salt = secrets.token_hex(16)
                bruker.passord_hash = db.lag_passord_hash(PASSORD, bruker.salt, db.GAMLE_ITERASJONER)
            else:
                db.sett_passord(bruker, PASSORD)
            s.add(bruker)
            s.commit()
            return bruker.id

    def hent(self, bruker_id: int) -> Bruker:
        with db.ny_session() as s:
            return s.get(Bruker, bruker_id)

    def test_nytt_passord_bruker_600000_runder(self):
        bruker = self.hent(self.lag_bruker("ola"))
        self.assertEqual(bruker.passord_hash,
                         db.lag_passord_hash(PASSORD, bruker.salt, 600_000))

    def test_riktig_passord_slipper_inn(self):
        self.lag_bruker("ola")
        self.assertIsNotNone(db.logg_inn("ola", PASSORD))

    def test_feil_passord_slipper_ikke_inn(self):
        self.lag_bruker("ola")
        self.assertIsNone(db.logg_inn("ola", "feil-passord"))

    def test_gammel_hash_virker_og_oppgraderes(self):
        bruker_id = self.lag_bruker("kari", gammel_hash=True)
        gammel = self.hent(bruker_id).passord_hash

        self.assertIsNotNone(db.logg_inn("kari", PASSORD))

        bruker = self.hent(bruker_id)
        self.assertNotEqual(bruker.passord_hash, gammel)          # ny hash er lagret
        self.assertFalse(db.har_gammel_hash(bruker, PASSORD))     # og den er sterk
        self.assertIsNotNone(db.logg_inn("kari", PASSORD))        # passordet virker fortsatt

    def test_feil_passord_oppgraderer_ikke_gammel_hash(self):
        bruker_id = self.lag_bruker("kari", gammel_hash=True)
        gammel = self.hent(bruker_id).passord_hash
        self.assertIsNone(db.logg_inn("kari", "feil-passord"))
        self.assertEqual(self.hent(bruker_id).passord_hash, gammel)

    def test_bytt_passord_virker_med_gammel_hash(self):
        bruker_id = self.lag_bruker("kari", gammel_hash=True)
        self.assertIsNone(bytt_passord(bruker_id, PASSORD, "nyttpassord1", "nyttpassord1"))
        self.assertIsNotNone(db.logg_inn("kari", "nyttpassord1"))


if __name__ == "__main__":
    unittest.main()