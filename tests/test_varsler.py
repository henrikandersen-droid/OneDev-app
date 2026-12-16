"""F49: Varsler viser uleste svar fra kontoret til den innloggede montøren."""
import sys
import tempfile
import unittest
from datetime import date, time
from pathlib import Path

from sqlmodel import create_engine

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402
from backend.models import Bruker, Firma, HvaSkjedde, Jobb, Kunde  # noqa: E402
from backend.varsler import (  # noqa: E402
    antall_nye_varsler, merk_varsler_som_lest, nye_varsler, varsler_tekst,
)


class TestVarsler(unittest.TestCase):
    def setUp(self):
        # Egen testdatabase, så den ekte app.db ikke røres
        self.mappe = tempfile.TemporaryDirectory()
        self.ekte_engine = db.engine
        db.engine = create_engine(f"sqlite:///{(Path(self.mappe.name) / 'test.db').as_posix()}")
        db.opprett_database()

        # Ola og Kari har hver sin jobb og hver sin registrering.
        with db.ny_session() as s:
            firma = Firma(navn="Testfirma")
            s.add(firma)
            s.commit()
            ola = Bruker(firma_id=firma.id, navn="Ola")
            kari = Bruker(firma_id=firma.id, navn="Kari")
            kunde = Kunde(firma_id=firma.id, navn="Per Hansen", gateadresse="Kirkegata 4")
            s.add_all([ola, kari, kunde])
            s.commit()
            jobb_ola = Jobb(montor_id=ola.id, kunde_id=kunde.id, dato=date.today(),
                            starttid=time(8, 0), sluttid=time(9, 0), oppdrag="Service")
            jobb_kari = Jobb(montor_id=kari.id, kunde_id=kunde.id, dato=date.today(),
                             starttid=time(10, 0), sluttid=time(11, 0), oppdrag="Service")
            s.add_all([jobb_ola, jobb_kari])
            s.commit()
            self.ola, self.kari = ola.id, kari.id
            jobb_ola_id, jobb_kari_id = jobb_ola.id, jobb_kari.id

        self.reg_ola = db.lagre_registrering(jobb_ola_id, self.ola, HvaSkjedde.FERDIG).id
        self.reg_kari = db.lagre_registrering(jobb_kari_id, self.kari, HvaSkjedde.FERDIG).id

    def tearDown(self):
        db.engine.dispose()
        db.engine = self.ekte_engine
        self.mappe.cleanup()

    def test_ingen_varsler_uten_svar(self):
        self.assertEqual(antall_nye_varsler(self.ola), 0)

    def test_svar_fra_kontoret_blir_varsel(self):
        db.lagre_kontor_svar(self.reg_ola, "Ny tid er booket")
        varsler = nye_varsler(self.ola)
        self.assertEqual(len(varsler), 1)
        svar, reg = varsler[0]
        self.assertEqual(svar.tekst, "Ny tid er booket")
        self.assertEqual(reg.jobb.kunde.navn, "Per Hansen")   # kunden kan vises på kortet

    def test_ser_bare_egne_varsler(self):
        db.lagre_kontor_svar(self.reg_kari, "Ring kunden")
        self.assertEqual(antall_nye_varsler(self.ola), 0)
        self.assertEqual(antall_nye_varsler(self.kari), 1)

    def test_merk_som_lest(self):
        db.lagre_kontor_svar(self.reg_ola, "Ny tid er booket")
        db.lagre_kontor_svar(self.reg_ola, "Kunden har betalt")
        self.assertEqual(merk_varsler_som_lest(self.ola), 2)
        self.assertEqual(antall_nye_varsler(self.ola), 0)

    def test_tekst_under_varsler(self):
        self.assertEqual(varsler_tekst(0), "Ingen nye varsler")
        self.assertEqual(varsler_tekst(1), "1 nytt svar fra kontoret")
        self.assertEqual(varsler_tekst(3), "3 nye svar fra kontoret")


if __name__ == "__main__":
    unittest.main()