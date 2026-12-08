import sys
import unittest
from datetime import date, datetime, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

import flet as ft  # noqa: E402

from hva_skjedde import bygg_hva_skjedde, registrer_hendelse  # noqa: E402
from models import Job  # noqa: E402


def lag_jobb(status: str = "pågår") -> Job:
    return Job("J-1", "Test AS", "Storgata 1, 0155 Oslo",
               datetime.combine(date.today(), time(10)), "Service", status)


def valg_bokser(skjerm: ft.Column) -> list[ft.Container]:
    return [c for c in skjerm.controls if isinstance(c, ft.Container) and c.data]


class TestRegistrerHendelse(unittest.TestCase):
    def test_ferdig_setter_status_ferdig(self):
        jobb = lag_jobb()
        registrer_hendelse(jobb, "Ferdig")
        self.assertEqual(jobb.status, "ferdig")

    def test_ikke_hjemme_setter_status_planlagt(self):
        jobb = lag_jobb()
        registrer_hendelse(jobb, "Ikke hjemme")
        self.assertEqual(jobb.status, "planlagt")

    def test_ring_tilbake_setter_status_planlagt(self):
        jobb = lag_jobb()
        registrer_hendelse(jobb, "Ring tilbake")
        self.assertEqual(jobb.status, "planlagt")

    def test_registrering_lagrer_jobb_og_tid(self):
        naa = datetime(2026, 12, 3, 11, 45)
        r = registrer_hendelse(lag_jobb(), "Ferdig", naa)
        self.assertEqual((r.jobb_id, r.hendelse, r.tidspunkt), ("J-1", "Ferdig", naa))

    def test_ukjent_hendelse_gir_feil(self):
        jobb = lag_jobb()
        with self.assertRaises(ValueError):
            registrer_hendelse(jobb, "Noe annet")
        self.assertEqual(jobb.status, "pågår")  # uendret


class TestHvaSkjeddeSkjerm(unittest.TestCase):
    def test_tre_valg_vises(self):
        skjerm = bygg_hva_skjedde(lag_jobb(), lambda: None, lambda h: None)
        self.assertEqual([b.data for b in valg_bokser(skjerm)],
                         ["Ferdig", "Ikke hjemme", "Ring tilbake"])

    def test_ett_trykk_sender_valget_videre(self):
        mottatt = []
        skjerm = bygg_hva_skjedde(lag_jobb(), lambda: None, mottatt.append)
        valg_bokser(skjerm)[1].on_click(None)
        self.assertEqual(mottatt, ["Ikke hjemme"])

    def test_valg_endrer_ikke_status_for_registreringen_er_ferdig(self):
        jobb = lag_jobb()
        skjerm = bygg_hva_skjedde(jobb, lambda: None, lambda h: None)
        valg_bokser(skjerm)[0].on_click(None)
        self.assertEqual(jobb.status, "pågår")


if __name__ == "__main__":
    unittest.main()
