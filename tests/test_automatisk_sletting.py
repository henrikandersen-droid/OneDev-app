"""F48: Registreringer eldre enn 5 år slettes automatisk, sammen med svar og feilmeldinger."""
import sys
import tempfile
import unittest
from datetime import date, datetime, time, timezone
from pathlib import Path

from sqlmodel import create_engine

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402
from backend.models import (  # noqa: E402
    Bruker, Feilmelding, Firma, HvaSkjedde, Jobb, KontorSvar, Kunde, Registrering,
)

# Fast "nå"-tidspunkt i testene, så de gir samme svar hver gang.
NAA = datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc)   # grensen blir 16.12.2021 kl. 12


class TestAutomatiskSletting(unittest.TestCase):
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
            ola = Bruker(firma_id=firma.id, navn="Ola")
            kunde = Kunde(firma_id=firma.id, navn="Testkunde AS", gateadresse="Testveien 1")
            s.add_all([ola, kunde])
            s.commit()
            jobb = Jobb(montor_id=ola.id, kunde_id=kunde.id, dato=date.today(),
                        starttid=time(8, 0), sluttid=time(9, 0), oppdrag="Service")
            s.add(jobb)
            s.commit()
            self.jobb_id, self.ola = jobb.id, ola.id

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def lag_registrering(self, tidspunkt: datetime) -> int:
        """Lagrer en registrering og later som den ble gjort på et gitt tidspunkt."""
        reg_id = db.lagre_registrering(self.jobb_id, self.ola, HvaSkjedde.FERDIG).id
        with db.ny_session() as s:
            reg = s.get(Registrering, reg_id)
            reg.tidspunkt = tidspunkt
            s.add(reg)
            s.commit()
        return reg_id

    def finnes(self, modell, id_: int) -> bool:
        with db.ny_session() as s:
            return s.get(modell, id_) is not None

    def test_gammel_slettes_og_ny_beholdes(self):
        gammel = self.lag_registrering(datetime(2020, 1, 1, tzinfo=timezone.utc))
        ny = self.lag_registrering(datetime(2025, 6, 1, tzinfo=timezone.utc))

        self.assertEqual(db.slett_gamle_registreringer(NAA), 1)
        self.assertFalse(self.finnes(Registrering, gammel))
        self.assertTrue(self.finnes(Registrering, ny))

    def test_akkurat_under_5_aar_beholdes(self):
        like_under = self.lag_registrering(datetime(2021, 12, 17, tzinfo=timezone.utc))
        like_over = self.lag_registrering(datetime(2021, 12, 15, tzinfo=timezone.utc))

        self.assertEqual(db.slett_gamle_registreringer(NAA), 1)
        self.assertTrue(self.finnes(Registrering, like_under))
        self.assertFalse(self.finnes(Registrering, like_over))

    def test_svar_og_feilmeldinger_slettes_med(self):
        gammel = self.lag_registrering(datetime(2020, 1, 1, tzinfo=timezone.utc))
        ny = self.lag_registrering(datetime(2025, 6, 1, tzinfo=timezone.utc))
        gammelt_svar = db.lagre_kontor_svar(gammel, "Ny tid er booket").id
        nytt_svar = db.lagre_kontor_svar(ny, "Ny tid er booket").id
        gammel_feil = db.meld_feil(gammel, self.ola, "Feil kunde").id
        ny_feil = db.meld_feil(ny, self.ola, "Feil kunde").id

        db.slett_gamle_registreringer(NAA)

        self.assertFalse(self.finnes(KontorSvar, gammelt_svar))
        self.assertFalse(self.finnes(Feilmelding, gammel_feil))
        self.assertTrue(self.finnes(KontorSvar, nytt_svar))
        self.assertTrue(self.finnes(Feilmelding, ny_feil))

    def test_ingenting_aa_slette(self):
        self.assertEqual(db.slett_gamle_registreringer(NAA), 0)

    def test_nye_registreringer_slettes_ikke_uten_dato(self):
        # Uten dato brukes dagens tid. En registrering fra i dag skal aldri slettes.
        reg = db.lagre_registrering(self.jobb_id, self.ola, HvaSkjedde.FERDIG).id
        self.assertEqual(db.slett_gamle_registreringer(), 0)
        self.assertTrue(self.finnes(Registrering, reg))


if __name__ == "__main__":
    unittest.main()