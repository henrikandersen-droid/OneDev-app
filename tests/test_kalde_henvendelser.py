import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace as S

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))
from kalde_henvendelser import finn_kalde  # noqa: E402

NAA = datetime(2026, 12, 7, 12, tzinfo=timezone.utc)


def jobb(registrert, frist=None):
    return S(id=1, registreringer=[S(tidspunkt=registrert, videre_tidspunkt=frist)])


class TestKalde(unittest.TestCase):
    def test_frist_passert_er_kald(self):
        self.assertEqual(len(finn_kalde([jobb(NAA - timedelta(hours=3), NAA - timedelta(hours=1))], NAA)), 1)

    def test_frist_ikke_passert_er_ikke_kald(self):
        self.assertEqual(finn_kalde([jobb(NAA - timedelta(hours=3), NAA + timedelta(hours=1))], NAA), [])

    def test_uten_frist_kald_etter_24_timer(self):
        self.assertEqual(len(finn_kalde([jobb(NAA - timedelta(hours=25))], NAA)), 1)

    def test_uten_frist_ikke_kald_for_24_timer(self):
        self.assertEqual(finn_kalde([jobb(NAA - timedelta(hours=23))], NAA), [])


if __name__ == "__main__":
    unittest.main()