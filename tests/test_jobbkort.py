import sys
import unittest
from datetime import date, datetime, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from jobbkort import bygg_jobbkort  # noqa: E402
from models import Job  # noqa: E402


def lag_jobb(status: str = "pågår") -> Job:
    return Job("J-1", "Test AS", "Storgata 1, 0155 Oslo",
               datetime.combine(date.today(), time(10)), "Service", status)


class TestJobbkort(unittest.TestCase):
    def test_registrer_er_av_for_ferdig_jobb(self):
        kort = bygg_jobbkort(lag_jobb("ferdig"), 1, 1, lambda: None, lambda j: None)
        self.assertTrue(kort.controls[-1].disabled)

    def test_registrer_er_pa_for_jobb_som_pagar(self):
        kort = bygg_jobbkort(lag_jobb("pågår"), 1, 1, lambda: None, lambda j: None)
        self.assertFalse(kort.controls[-1].disabled)

    def test_registrer_sender_med_riktig_jobb(self):
        mottatt = []
        jobb = lag_jobb()
        kort = bygg_jobbkort(jobb, 1, 1, lambda: None, mottatt.append)
        kort.controls[-1].on_click(None)
        self.assertEqual(mottatt, [jobb])


if __name__ == "__main__":
    unittest.main()
