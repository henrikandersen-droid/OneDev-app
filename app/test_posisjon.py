"""Tester for logikken i F15. Kjør: python -m unittest test_posisjon.py"""

import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from posisjon import Posisjonslager, sist_slettet_tekst, tid_tekst

NÅ = datetime(2026, 12, 1, 12, 0)  # tirsdag
POS = (59.91, 10.75)


class TestPosisjonsdeling(unittest.TestCase):
    def setUp(self):
        self.lager = Posisjonslager(fil=None)

    def test_lagrer_når_deling_er_på(self):
        punkt = self.lager.lagre_ved_registrering("Kari Nordmann", POS, nå=NÅ)
        self.assertIsNotNone(punkt)
        self.assertEqual(self.lager.antall(), 1)

    def test_lagrer_ingenting_når_deling_er_av(self):
        self.lager.sett_deling(False)
        self.assertIsNone(self.lager.lagre_ved_registrering("Kari", POS, nå=NÅ))
        self.assertEqual(self.lager.antall(), 0)

    def test_lagrer_ingenting_uten_posisjon(self):
        self.assertIsNone(self.lager.lagre_ved_registrering("Kari", None, nå=NÅ))
        self.assertEqual(self.lager.antall(), 0)

    def test_nyeste_først(self):
        self.lager.lagre_ved_registrering("Eldst", POS, nå=NÅ - timedelta(days=2))
        self.lager.lagre_ved_registrering("Nyest", POS, nå=NÅ)
        self.assertEqual(self.lager.punkter()[0].kunde, "Nyest")

    def test_sletter_punkter_eldre_enn_30_dager(self):
        self.lager.lagre_ved_registrering("Gammel", POS, nå=NÅ - timedelta(days=31))
        self.lager.lagre_ved_registrering("Ny", POS, nå=NÅ - timedelta(days=29))
        self.assertEqual(self.lager.slett_gamle(nå=NÅ), 1)
        self.assertEqual([p.kunde for p in self.lager.punkter()], ["Ny"])
        self.assertEqual(self.lager.sist_slettet["antall"], 1)

    def test_dager_til_eldste_slettes(self):
        self.assertIsNone(self.lager.dager_til_eldste_slettes(nå=NÅ))
        self.lager.lagre_ved_registrering("Kari", POS, nå=NÅ - timedelta(days=26))
        self.assertEqual(self.lager.dager_til_eldste_slettes(nå=NÅ), 4)

    def test_slett_alle(self):
        self.lager.lagre_ved_registrering("Kari", POS, nå=NÅ)
        self.lager.lagre_ved_registrering("Ali", POS, nå=NÅ)
        self.assertEqual(self.lager.slett_alle(), 2)
        self.assertEqual(self.lager.antall(), 0)

    def test_innstilling_og_punkter_huskes_i_fil(self):
        with tempfile.TemporaryDirectory() as d:
            fil = Path(d) / "data.json"
            første = Posisjonslager(fil)
            første.lagre_ved_registrering("Kari", POS, nå=NÅ)
            første.sett_deling(False)
            andre = Posisjonslager(fil)
            self.assertFalse(andre.deling_på)
            self.assertEqual(andre.antall(), 1)


class TestTekst(unittest.TestCase):
    def test_tid_tekst_som_i_figma(self):
        self.assertEqual(tid_tekst(datetime(2026, 12, 1, 11, 30), NÅ), "I dag 11:30")
        self.assertEqual(tid_tekst(datetime(2026, 11, 30, 15, 10), NÅ), "I går 15:10")
        self.assertEqual(tid_tekst(datetime(2026, 11, 23, 10, 40), NÅ), "Man 23.11 10:40")

    def test_sist_slettet_tekst(self):
        sist = {"tidspunkt": "2026-11-30T03:00:00", "antall": 2}
        self.assertEqual(sist_slettet_tekst(sist, NÅ), "I går kl. 03:00 · 2 posisjonspunkter")


if __name__ == "__main__":
    unittest.main()
