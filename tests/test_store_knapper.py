"""F35 Store knapper for hansker – «Hanskemodus».

Sjekker at knappene er store nok når hanskemodus er på, at de blir
vanlige når den er av, og at valget huskes til neste gang appen åpnes.
"""
import sys
import tempfile
import unittest
from datetime import date, datetime, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import flet as ft  # noqa: E402

import hanske  # noqa: E402
from dagens_jobber import jobb_kort  # noqa: E402
from hanske import HANSKER, VANLIG  # noqa: E402
from jobbkort import bygg_jobbkort  # noqa: E402
from meny import MENYVALG, bygg_meny  # noqa: E402
from models import Job  # noqa: E402
from profil import hanskemodus_kort, mine_data_side, profil_side, valg_kort  # noqa: E402
from velg_neste_steg import stor_knapp as steg_stor_knapp  # noqa: E402
from velg_neste_steg import tilbake_knapp as steg_tilbake  # noqa: E402
from hva_skjedde import bygg_hva_skjedde, valg_boks  # noqa: E402
from registrering_flyt import bygg_registrering  # noqa: E402

PROFIL = {"navn": "Ola Hansen", "telefon": "1", "rolle": "Montør", "firma": "X"}


def lag_jobb(status: str = "pågår") -> Job:
    return Job("J-1", "Test AS", "Storgata 1, 0155 Oslo",
               datetime.combine(date.today(), time(10)), "Service", status)


def lag_jobbkort(status: str = "pågår") -> ft.Column:
    return bygg_jobbkort(lag_jobb(status), 1, 1, lambda: None, lambda j: None)


class MedEgenInnstillingsfil(unittest.TestCase):
    """Hver test får sin egen, tomme innstillingsfil."""

    def setUp(self):
        self._mappe = tempfile.TemporaryDirectory()
        self._gammel = hanske.INNSTILLING_FIL
        hanske.INNSTILLING_FIL = Path(self._mappe.name) / "hanskemodus.json"
        hanske.glem_valg()

    def tearDown(self):
        hanske.INNSTILLING_FIL = self._gammel
        hanske.glem_valg()
        self._mappe.cleanup()


class TestMalene(unittest.TestCase):
    def test_hanskemaal_er_store_nok(self):
        # WCAG 2.5.5 krever 44, Google anbefaler 48. Med hansker vil vi ha mer.
        self.assertGreaterEqual(HANSKER.trykk_min, 76)
        self.assertGreaterEqual(HANSKER.hovedknapp, HANSKER.trykk_min)
        self.assertGreaterEqual(HANSKER.avstand_min, 8)

    def test_vanlige_maal_folger_likevel_kravene(self):
        self.assertGreaterEqual(VANLIG.trykk_min, 44)

    def test_hanskemaal_er_storre_enn_vanlige(self):
        self.assertGreater(HANSKER.trykk_min, VANLIG.trykk_min)
        self.assertGreater(HANSKER.hovedknapp, VANLIG.hovedknapp)
        self.assertGreater(HANSKER.knapp_tekst, VANLIG.knapp_tekst)


class TestValget(MedEgenInnstillingsfil):
    def test_hanskemodus_er_pa_som_standard(self):
        self.assertTrue(hanske.er_pa())
        self.assertEqual(hanske.maal(), HANSKER)

    def test_kan_sla_av(self):
        hanske.sett_pa(False)
        self.assertFalse(hanske.er_pa())
        self.assertEqual(hanske.maal(), VANLIG)

    def test_valget_huskes_neste_gang(self):
        hanske.sett_pa(False)
        hanske.glem_valg()          # som om appen startes på nytt
        self.assertFalse(hanske.er_pa())
        hanske.sett_pa(True)
        hanske.glem_valg()
        self.assertTrue(hanske.er_pa())

    def test_odelagt_fil_gir_standard(self):
        hanske.INNSTILLING_FIL.write_text("ikke json", encoding="utf-8")
        self.assertTrue(hanske.er_pa())


class TestHanskemodusPa(MedEgenInnstillingsfil):
    def test_registrer_er_stor(self):
        knapp = lag_jobbkort().controls[-1]
        self.assertGreaterEqual(knapp.height, HANSKER.hovedknapp)
        self.assertEqual(knapp.width, float("inf"))
        self.assertGreaterEqual(knapp.content.size, HANSKER.knapp_tekst)

    def test_tilbake_er_stor(self):
        tilbake = lag_jobbkort().controls[0]
        self.assertGreaterEqual(tilbake.height, HANSKER.trykk_min)

    def test_alle_menyknapper_er_store_nok(self):
        knapper = bygg_meny("hjem", lambda navn: None).content.controls
        self.assertEqual(len(knapper), len(MENYVALG))
        for (navn, _, _), knapp in zip(MENYVALG, knapper):
            with self.subTest(knapp=navn):
                if navn == "registrer":
                    sirkel = knapp.content.controls[0]
                    self.assertGreaterEqual(sirkel.width, HANSKER.trykk_min)
                else:
                    self.assertGreaterEqual(knapp.height, HANSKER.trykk_min)

    def test_veibeskrivelse_og_jobbrad(self):
        rad = jobb_kort(lag_jobb(), lambda j: None).content
        self.assertGreaterEqual(rad.trailing.width, HANSKER.trykk_min)
        self.assertGreaterEqual(rad.min_height, HANSKER.trykk_min)

    def test_profil_og_steg(self):
        self.assertGreaterEqual(
            valg_kort(ft.Icons.PERSON, "Mine data", lambda e: None).min_height,
            HANSKER.trykk_min)
        self.assertGreaterEqual(
            mine_data_side(PROFIL, lambda e: None).controls[0].height,
            HANSKER.trykk_min)
        self.assertGreaterEqual(steg_tilbake(lambda e: None).height,
                                HANSKER.trykk_min)


class TestRegistreringMedHansker(MedEgenInnstillingsfil):
    """F7/F8-skjermene som «Registrer» åpner, følger også hanskemodus."""

    def test_hva_skjedde_valg_er_store(self):
        boks = valg_boks("Ferdig", ft.Icons.CHECK, "Utført", lambda e: None)
        self.assertGreaterEqual(boks.min_height, HANSKER.trykk_min)

    def test_hva_skjedde_tilbake_er_stor(self):
        skjerm = bygg_hva_skjedde(lag_jobb(), lambda: None, lambda t: None)
        self.assertGreaterEqual(skjerm.controls[0].height, HANSKER.trykk_min)

    def test_neste_steg_registrer_er_stor(self):
        self.assertGreaterEqual(steg_stor_knapp("Registrer", None).height,
                                HANSKER.hovedknapp)

    def test_registrer_apner_hva_skjedde(self):
        flate = bygg_registrering(None, lag_jobb(), lambda: None, lambda: None)
        tekster = [c.value for c in flate.content.controls if isinstance(c, ft.Text)]
        self.assertIn("Hva skjedde?", tekster)

    def test_tilbake_fra_hva_skjedde_avbryter(self):
        avbrutt = []
        flate = bygg_registrering(None, lag_jobb(), lambda: avbrutt.append(1),
                                  lambda: None)
        flate.content.controls[0].on_click(None)
        self.assertEqual(avbrutt, [1])


class TestHanskemodusAv(MedEgenInnstillingsfil):
    def setUp(self):
        super().setUp()
        hanske.sett_pa(False)

    def test_registrer_blir_vanlig(self):
        knapp = lag_jobbkort().controls[-1]
        self.assertEqual(knapp.height, VANLIG.hovedknapp)
        self.assertEqual(knapp.content.size, VANLIG.knapp_tekst)

    def test_meny_blir_vanlig(self):
        knapp = bygg_meny("hjem", lambda navn: None).content.controls[0]
        self.assertEqual(knapp.height, VANLIG.trykk_min)

    def test_knappene_virker_fortsatt(self):
        valgt = []
        for knapp in bygg_meny("hjem", valgt.append).content.controls:
            knapp.on_click(None)
        self.assertEqual(valgt, [navn for navn, _, _ in MENYVALG])


class TestBryterIProfil(MedEgenInnstillingsfil):
    def test_profil_har_hanskemodus_kort(self):
        side = profil_side(PROFIL, lambda e: None)
        titler = [c.content.controls[1].controls[0].value
                  for c in side.controls
                  if isinstance(c, ft.Container) and isinstance(c.content, ft.Row)]
        self.assertIn("Hanskemodus", titler)

    def test_bryteren_viser_valget(self):
        bryter = hanskemodus_kort(lambda: None).content.controls[-1]
        self.assertIsInstance(bryter, ft.Switch)
        self.assertTrue(bryter.value)

    def test_trykk_pa_kortet_slar_av_og_pa(self):
        endret = []
        kort = hanskemodus_kort(lambda: endret.append(1))
        kort.on_click(None)
        self.assertFalse(hanske.er_pa())
        self.assertEqual(endret, [1])
        hanskemodus_kort(lambda: None).content.controls[-1].on_change(None)
        self.assertTrue(hanske.er_pa())

    def test_kortet_er_stort_nok(self):
        self.assertGreaterEqual(hanskemodus_kort(lambda: None).min_height,
                                HANSKER.trykk_min)


if __name__ == "__main__":
    unittest.main()
