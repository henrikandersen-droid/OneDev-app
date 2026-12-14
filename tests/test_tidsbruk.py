import sys
import unittest
from datetime import date, datetime
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import flet as ft  # noqa: E402

from tidsbruk import (mandag_i_uka, oppsummer_uke, sammenlign, tidsbruk_side,  # noqa: E402
                      varighet, Uke)

# Onsdag i uke 50 (2026)
IDAG = date(2026, 12, 9)
DENNE_MANDAG = date(2026, 12, 7)
FORRIGE_MANDAG = date(2026, 11, 30)


def reg(dag: date, sekunder: int | None, kunde: str = "Kari Nordmann"):
    """En falsk registrering med samme felt som den ekte (lagret midt på dagen i UTC)."""
    return SimpleNamespace(
        tidspunkt=datetime(dag.year, dag.month, dag.day, 11, 0),
        sekunder_brukt=sekunder,
        jobb=SimpleNamespace(kunde=SimpleNamespace(navn=kunde)),
    )


def alle_tekster(kontroll) -> list[str]:
    tekster = [kontroll.value] if isinstance(kontroll, ft.Text) else []
    for navn in ("controls", "content"):
        verdi = getattr(kontroll, navn, None)
        for barn in (verdi if isinstance(verdi, list) else [verdi] if verdi else []):
            if isinstance(barn, ft.Control):
                tekster += alle_tekster(barn)
    return tekster


class TestUtregning(unittest.TestCase):
    def test_mandag_i_uka(self):
        self.assertEqual(mandag_i_uka(IDAG), DENNE_MANDAG)
        self.assertEqual(mandag_i_uka(DENNE_MANDAG), DENNE_MANDAG)
        self.assertEqual(mandag_i_uka(date(2026, 12, 13)), DENNE_MANDAG)  # søndag

    def test_oppsummer_teller_bare_riktig_uke(self):
        regs = [reg(IDAG, 30), reg(DENNE_MANDAG, 50),
                reg(date(2026, 12, 6), 99),       # søndag forrige uke
                reg(date(2026, 12, 14), 99)]      # mandag neste uke
        uke = oppsummer_uke(regs, DENNE_MANDAG)
        self.assertEqual((uke.antall, uke.totalt_sek, uke.snitt_sek), (2, 80, 40))

    def test_registreringer_uten_malt_tid_telles_ikke(self):
        uke = oppsummer_uke([reg(IDAG, None), reg(IDAG, 20)], DENNE_MANDAG)
        self.assertEqual((uke.antall, uke.snitt_sek), (1, 20))

    def test_tom_uke_har_ingen_snitt(self):
        self.assertIsNone(Uke(DENNE_MANDAG).snitt_sek)

    def test_raskere_enn_forrige_uke(self):
        tekst, retning = sammenlign(Uke(DENNE_MANDAG, 2, 76), Uke(FORRIGE_MANDAG, 2, 104))
        self.assertEqual(retning, "raskere")
        self.assertIn("14 sek raskere", tekst)

    def test_tregere_enn_forrige_uke(self):
        _, retning = sammenlign(Uke(DENNE_MANDAG, 1, 60), Uke(FORRIGE_MANDAG, 1, 40))
        self.assertEqual(retning, "tregere")

    def test_ingen_forrige_uke(self):
        tekst, retning = sammenlign(Uke(DENNE_MANDAG, 1, 60), Uke(FORRIGE_MANDAG))
        self.assertEqual(retning, "ingen")
        self.assertIn("forrige uke", tekst)

    def test_varighet(self):
        self.assertEqual(varighet(38), "38 sek")
        self.assertEqual(varighet(75), "1 min 15 sek")
        self.assertEqual(varighet(None), "–")


class TestTidsbrukSide(unittest.TestCase):
    def test_viser_begge_uker_og_sammenligning(self):
        regs = [reg(IDAG, 30), reg(FORRIGE_MANDAG, 44)]
        side = tidsbruk_side(regs, on_tilbake=lambda: None, idag=IDAG)
        tekster = alle_tekster(side)
        self.assertIn("DENNE UKA (UKE 50)", tekster)
        self.assertIn("FORRIGE UKE (UKE 49)", tekster)
        self.assertIn("14 sek raskere per registrering enn forrige uke", tekster)

    def test_listen_viser_kunde_og_tid(self):
        side = tidsbruk_side([reg(IDAG, 38, "Per Hansen")], lambda: None, idag=IDAG)
        tekster = alle_tekster(side)
        self.assertIn("Per Hansen", tekster)
        self.assertIn("38 sek", tekster)

    def test_uten_registreringer(self):
        side = tidsbruk_side([], lambda: None, idag=IDAG)
        self.assertIn("Ingen registreringer med målt tid ennå.", alle_tekster(side))

    def test_tilbake(self):
        trykket = []
        side = tidsbruk_side([], lambda: trykket.append(True), idag=IDAG)
        side.controls[0].on_click(None)
        self.assertEqual(trykket, [True])


if __name__ == "__main__":
    unittest.main()
