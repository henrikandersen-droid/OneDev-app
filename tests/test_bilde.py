import sys
import types
import unittest
from datetime import date, datetime, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import flet as ft  # noqa: E402

import bilde  # noqa: E402
from bilde import (MAKS_ANTALL, MAKS_STORRELSE_MB, Bilde, bilde_fra_kamera,  # noqa: E402
                   bilde_knapp, bygg_bilder, kamera_tilgjengelig, legg_til_bilder,
                   sjekk_bilde, valg_meny)
from hva_skjedde import bygg_hva_skjedde  # noqa: E402
from models import Job  # noqa: E402

MB = 1024 * 1024


def lag_bilde(navn: str = "skade.jpg", storrelse: int = 2 * MB) -> Bilde:
    return Bilde(navn, f"C:/bilder/{navn}", storrelse)


def lag_side(web=False, platform=ft.PagePlatform.WINDOWS):
    return types.SimpleNamespace(web=web, platform=platform)


class TestSjekkBilde(unittest.TestCase):
    def test_vanlige_bildetyper_godtas(self):
        for navn in ("a.jpg", "b.JPEG", "c.png", "d.heic", "e.webp"):
            self.assertIsNone(sjekk_bilde(navn, MB), navn)

    def test_andre_filtyper_avvises(self):
        self.assertIn("bare bilder", sjekk_bilde("kontrakt.pdf", MB))

    def test_for_stort_bilde_avvises(self):
        self.assertIn("større enn", sjekk_bilde("stor.jpg", (MAKS_STORRELSE_MB + 1) * MB))


class TestLeggTilBilder(unittest.TestCase):
    def test_gyldig_bilde_legges_til(self):
        bilder = []
        feil = legg_til_bilder(bilder, [lag_bilde()])
        self.assertEqual((len(bilder), feil), (1, []))

    def test_ugyldig_fil_legges_ikke_til(self):
        bilder = []
        feil = legg_til_bilder(bilder, [lag_bilde("notat.txt")])
        self.assertEqual(bilder, [])
        self.assertEqual(len(feil), 1)

    def test_samme_bilde_legges_ikke_til_to_ganger(self):
        bilder = [lag_bilde()]
        legg_til_bilder(bilder, [lag_bilde()])
        self.assertEqual(len(bilder), 1)

    def test_maks_antall_bilder(self):
        bilder = [lag_bilde(f"{i}.jpg") for i in range(MAKS_ANTALL)]
        feil = legg_til_bilder(bilder, [lag_bilde("en_til.jpg")])
        self.assertEqual(len(bilder), MAKS_ANTALL)
        self.assertIn("maks", feil[0])


class TestKamera(unittest.TestCase):
    def test_bilde_fra_kamera_far_navn_storrelse_og_data(self):
        b = bilde_fra_kamera(b"12345", datetime(2026, 12, 7, 10, 30, 5))
        self.assertEqual((b.navn, b.sti, b.storrelse, b.data),
                         ("bilde_20261207_103005.jpg", None, 5, b"12345"))

    def test_to_kamerabilder_kan_legges_til(self):
        bilder = []
        legg_til_bilder(bilder, [bilde_fra_kamera(b"a"), bilde_fra_kamera(b"b")])
        self.assertEqual(len(bilder), 2)

    def test_kamera_virker_pa_mobil_og_i_nettleser(self):
        if bilde.ftc is None:
            self.skipTest("flet-camera er ikke installert")
        self.assertTrue(kamera_tilgjengelig(lag_side(platform=ft.PagePlatform.ANDROID)))
        self.assertTrue(kamera_tilgjengelig(lag_side(platform=ft.PagePlatform.IOS)))
        self.assertTrue(kamera_tilgjengelig(lag_side(web=True)))

    def test_kamera_virker_ikke_i_pc_vindu(self):
        self.assertFalse(kamera_tilgjengelig(lag_side(platform=ft.PagePlatform.WINDOWS)))

    def test_meny_har_ta_bilde_og_galleri(self):
        meny = valg_meny(True, None, None)
        titler = [t.title.value for t in meny.content.content.controls]
        self.assertEqual(titler, ["Ta bilde", "Velg fra galleriet"])

    def test_ta_bilde_er_av_uten_kamera(self):
        meny = valg_meny(False, None, None)
        self.assertTrue(meny.content.content.controls[0].disabled)


class TestSkjerm(unittest.TestCase):
    def test_knappen_heter_bilde(self):
        knapp = bilde_knapp(0, None)
        tekster = [c.value for c in knapp.content.controls if hasattr(c, "value")]
        self.assertIn("Bilde", tekster)

    def test_forhandsvisning_for_hvert_bilde(self):
        bilder = [lag_bilde("a.jpg"), bilde_fra_kamera(b"x")]
        seksjon = bygg_bilder(bilder)
        rad = seksjon.controls[0]
        self.assertEqual(len(rad.controls), 1 + len(bilder))  # knapp + bilder

    def test_bilde_knappen_er_pa_hva_skjedde(self):
        jobb = Job("J-1", "Test AS", "Storgata 1, 0155 Oslo",
                   datetime.combine(date.today(), time(10)), "Service", "pågår")
        skjerm = bygg_hva_skjedde(jobb, lambda: None, lambda h: None)
        seksjoner = [c for c in skjerm.controls if isinstance(c, ft.Column)]
        self.assertEqual(len(seksjoner), 2)  # tale/skriv, så bildene
        # Bilde-knappen står først i raden med Skriv og mikrofonen
        knapp = seksjoner[0].controls[0].controls[0].content
        self.assertIn("Bilde", [c.value for c in knapp.content.controls
                                if hasattr(c, "value")])


if __name__ == "__main__":
    unittest.main()
