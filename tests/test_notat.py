import asyncio
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import flet as ft  # noqa: E402

from notat import TALE_HJELP, Notat, bygg_notat  # noqa: E402

# Skjermene tegnes uten en ekte side i testene
ft.Control.update = lambda self: None


async def _ingen_fokus(self):
    pass


ft.TextField.focus = _ingen_fokus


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


def knapper(seksjon):
    """(skriv, mikrofon) i raden øverst."""
    rad = seksjon.controls[0].controls
    return rad[0], next(k for k in rad if k.data == "mikrofon")


def synlige_tekster(seksjon) -> list[str]:
    return [t.value for t in finn(seksjon, ft.Text) if t.visible]


class TestNotat(unittest.TestCase):
    def test_nytt_notat_er_tomt(self):
        self.assertTrue(Notat().er_tomt())

    def test_bare_mellomrom_regnes_som_tomt(self):
        self.assertTrue(Notat(tekst="   ").er_tomt())

    def test_tekst_er_ikke_tomt(self):
        self.assertFalse(Notat(tekst="Byttet filter").er_tomt())


class TestNotatSkjerm(unittest.TestCase):
    def test_skrivefelt_skjult_til_man_trykker_skriv(self):
        seksjon = bygg_notat(Notat())
        self.assertEqual(finn(seksjon, ft.TextField), [])

        skriv, _ = knapper(seksjon)
        skriv.on_click(None)
        self.assertEqual(len(finn(seksjon, ft.TextField)), 1)

    def test_tekst_lagres_i_notatet(self):
        notat = Notat()
        seksjon = bygg_notat(notat)
        knapper(seksjon)[0].on_click(None)
        felt = finn(seksjon, ft.TextField)[0]
        felt.value = "Kunden vil ha nytt tilbud"
        felt.on_change(type("E", (), {"control": felt})())
        self.assertEqual(notat.tekst, "Kunden vil ha nytt tilbud")

    def test_mikrofon_apner_tekstfelt_med_hjelp_om_tastaturet(self):
        seksjon = bygg_notat(Notat())
        _, mikrofon = knapper(seksjon)
        asyncio.run(mikrofon.on_click(None))
        self.assertEqual(len(finn(seksjon, ft.TextField)), 1)
        self.assertIn(TALE_HJELP, synlige_tekster(seksjon))

    def test_eksisterende_tekst_vises_med_en_gang(self):
        seksjon = bygg_notat(Notat(tekst="Ringte på to ganger"))
        self.assertEqual(finn(seksjon, ft.TextField)[0].value, "Ringte på to ganger")

    def test_bilde_knappen_kan_sta_forst_i_raden(self):
        bilde = ft.Container(data="bilde")
        seksjon = bygg_notat(Notat(), foran=bilde)
        self.assertIs(seksjon.controls[0].controls[0], bilde)


if __name__ == "__main__":
    unittest.main()
