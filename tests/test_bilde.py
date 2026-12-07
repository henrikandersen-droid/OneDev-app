import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from bilde import (MAKS_ANTALL, MAKS_STORRELSE_MB, Bilde, bilde_knapp,  # noqa: E402
                   bygg_bilder, legg_til_bilder, sjekk_bilde)

MB = 1024 * 1024


def lag_bilde(navn: str = "skade.jpg", storrelse: int = 2 * MB) -> Bilde:
    return Bilde(navn, f"C:/bilder/{navn}", storrelse)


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


class TestSkjerm(unittest.TestCase):
    def test_knappen_heter_bilde(self):
        knapp = bilde_knapp(0, None)
        tekster = [c.value for c in knapp.content.controls if hasattr(c, "value")]
        self.assertIn("Bilde", tekster)

    def test_forhandsvisning_for_hvert_bilde(self):
        bilder = [lag_bilde("a.jpg"), lag_bilde("b.jpg")]
        seksjon = bygg_bilder(bilder)
        rad = seksjon.controls[0]
        self.assertEqual(len(rad.controls), 1 + len(bilder))  # knapp + bilder


if __name__ == "__main__":
    unittest.main()
