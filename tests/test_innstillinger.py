"""Tester for F44: innstillingene lagres og leses riktig."""
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from avstand import skal_varsle  # noqa: E402
from innstillinger_lager import Innstillinger  # noqa: E402

KUNDE = (59.9139, 10.7522)
CA_300_M_UNNA = (59.9166, 10.7522)


class TestInnstillinger(unittest.TestCase):
    def test_standardverdier(self):
        inn = Innstillinger(fil=None)
        self.assertTrue(inn.hent("varsel_naar_jeg_drar"))
        self.assertEqual(inn.hent("varsel_avstand_meter"), 200)

    def test_valgene_huskes_til_neste_gang(self):
        with TemporaryDirectory() as mappe:
            fil = Path(mappe) / "innstillinger.json"
            inn = Innstillinger(fil)
            inn.sett("varsel_naar_jeg_drar", False)
            inn.sett("varsel_avstand_meter", 500)
            ny = Innstillinger(fil)
            self.assertFalse(ny.hent("varsel_naar_jeg_drar"))
            self.assertEqual(ny.hent("varsel_avstand_meter"), 500)

    def test_odelagt_fil_gir_standardverdier(self):
        with TemporaryDirectory() as mappe:
            fil = Path(mappe) / "innstillinger.json"
            fil.write_text("{ikke json", encoding="utf-8")
            self.assertTrue(Innstillinger(fil).hent("varsel_naar_jeg_drar"))

    def test_ugyldig_avstand_i_fil_ignoreres(self):
        with TemporaryDirectory() as mappe:
            fil = Path(mappe) / "innstillinger.json"
            fil.write_text('{"varsel_avstand_meter": 9999}', encoding="utf-8")
            self.assertEqual(Innstillinger(fil).hent("varsel_avstand_meter"), 200)

    def test_ugyldig_avstand_avvises(self):
        with self.assertRaises(ValueError):
            Innstillinger(fil=None).sett("varsel_avstand_meter", 50)

    def test_ukjent_innstilling_avvises(self):
        with self.assertRaises(KeyError):
            Innstillinger(fil=None).sett("finnes_ikke", True)


class TestAvstandForVarsel(unittest.TestCase):
    def test_300_m_gir_varsel_med_200_m_grense(self):
        self.assertTrue(skal_varsle(KUNDE, CA_300_M_UNNA, True, False, True, grense=200))

    def test_300_m_gir_ikke_varsel_med_500_m_grense(self):
        self.assertFalse(skal_varsle(KUNDE, CA_300_M_UNNA, True, False, True, grense=500))

    def test_standardgrense_er_uendret(self):
        self.assertTrue(skal_varsle(KUNDE, CA_300_M_UNNA, True, False, True))


if __name__ == "__main__":
    unittest.main()