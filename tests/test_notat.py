import sys
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import flet as ft  # noqa: E402

import notat as notat_modul  # noqa: E402
from notat import Notat, bygg_notat, mikrofon_innhold, ny_lydfil, varighet_tekst  # noqa: E402

# Skjermene tegnes uten en ekte side i testene
ft.Control.update = lambda self: None


def finn(kontroll, type_):
    """Alle kontroller av en type, uansett hvor dypt de ligger."""
    funnet = [kontroll] if isinstance(kontroll, type_) else []
    barn = []
    for navn in ("controls", "content"):
        verdi = getattr(kontroll, navn, None)
        if isinstance(verdi, list):
            barn += verdi
        elif isinstance(verdi, ft.Control):
            barn.append(verdi)
    for b in barn:
        funnet += finn(b, type_)
    return funnet


def tekster(kontroll) -> list[str]:
    return [t.value for t in finn(kontroll, ft.Text)]


class TestNotat(unittest.TestCase):
    def test_nytt_notat_er_tomt(self):
        self.assertTrue(Notat().er_tomt())

    def test_bare_mellomrom_regnes_som_tomt(self):
        self.assertTrue(Notat(tekst="   ").er_tomt())

    def test_tekst_eller_tale_er_ikke_tomt(self):
        self.assertFalse(Notat(tekst="Byttet filter").er_tomt())
        self.assertFalse(Notat(talemelding="tale.wav", sekunder=4).er_tomt())

    def test_varighet_vises_som_minutter_og_sekunder(self):
        self.assertEqual(varighet_tekst(7.4), "0:07")
        self.assertEqual(varighet_tekst(75), "1:15")

    def test_lydfil_far_tidspunkt_i_navnet(self):
        sti = ny_lydfil(datetime(2026, 12, 7, 9, 5, 3))
        self.assertTrue(sti.endswith("tale_20261207_090503.wav"))


class TestNotatSkjerm(unittest.TestCase):
    def test_skrivefelt_skjult_til_man_trykker_skriv(self):
        seksjon = bygg_notat(Notat())
        self.assertEqual(finn(seksjon, ft.TextField), [])

        skriv = finn(seksjon, ft.Row)[0].controls[0]
        skriv.on_click(None)
        self.assertEqual(len(finn(seksjon, ft.TextField)), 1)

    def test_tekst_lagres_i_notatet(self):
        notat = Notat()
        seksjon = bygg_notat(notat)
        finn(seksjon, ft.Row)[0].controls[0].on_click(None)
        felt = finn(seksjon, ft.TextField)[0]
        felt.value = "Kunden vil ha nytt tilbud"
        felt.on_change(type("E", (), {"control": felt})())
        self.assertEqual(notat.tekst, "Kunden vil ha nytt tilbud")

    def test_mikrofon_har_hold_inne(self):
        seksjon = bygg_notat(Notat())
        self.assertEqual(len(finn(seksjon, ft.GestureDetector)), 1)
        self.assertIn("Hold inne for å snakke", tekster(seksjon))

    def test_talemelding_vises_og_kan_slettes(self):
        notat = Notat(talemelding="tale.wav", sekunder=7)
        seksjon = bygg_notat(notat)
        self.assertIn("Talemelding · 0:07", tekster(seksjon))

        finn(seksjon, ft.IconButton)[0].on_click(None)
        self.assertTrue(notat.er_tomt())
        self.assertNotIn("Talemelding · 0:07", tekster(seksjon))

    def test_lytter_viser_slipp_tekst(self):
        self.assertIn("Slipp når du er ferdig", tekster(mikrofon_innhold(True)))

    def test_uten_opptakspakke_henvises_til_skriv(self):
        lagret = notat_modul.far
        notat_modul.far = None
        try:
            seksjon = bygg_notat(Notat())
            self.assertIn("Tale er ikke tilgjengelig", tekster(seksjon))
        finally:
            notat_modul.far = lagret


if __name__ == "__main__":
    unittest.main()
