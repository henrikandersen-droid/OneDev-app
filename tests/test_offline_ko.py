"""F18: Registrere uten nett."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "app"))

from offline_ko import LAGRET_LOKALT, SENDT, Avvist, IkkeNett, RegistreringsKo  # noqa: E402


class LateSomServer:
    """Later som den er kontoret. Kan slås av og på som nettet."""

    def __init__(self):
        self.har_nett = True
        self.mottatt = []

    def __call__(self, registrering):
        if not self.har_nett:
            raise IkkeNett("ingen nett")
        if registrering["kunde"] == "Feil":
            raise Avvist("422")
        self.mottatt.append(registrering["kunde"])


class TestRegistrereUtenNett(unittest.TestCase):
    def setUp(self):
        self.mappe = tempfile.TemporaryDirectory()
        self.kofil = Path(self.mappe.name) / "ko.json"
        self.server = LateSomServer()
        self.ko = RegistreringsKo(self.kofil, self.server)

    def tearDown(self):
        self.mappe.cleanup()

    def test_med_nett_sendes_den_med_en_gang(self):
        self.assertEqual(self.ko.registrer({"kunde": "Per"}), SENDT)
        self.assertEqual(self.server.mottatt, ["Per"])
        self.assertEqual(self.ko.antall_ventende(), 0)

    def test_uten_nett_lagres_den_pa_telefonen(self):
        self.server.har_nett = False
        self.assertEqual(self.ko.registrer({"kunde": "Per"}), LAGRET_LOKALT)
        self.assertEqual(self.ko.antall_ventende(), 1)
        self.assertEqual(self.server.mottatt, [])

    def test_sendes_nar_nettet_er_tilbake_i_riktig_rekkefolge(self):
        self.server.har_nett = False
        self.ko.registrer({"kunde": "Per"})
        self.ko.registrer({"kunde": "Kari"})
        self.server.har_nett = True
        self.assertEqual(self.ko.send_ventende(), 2)
        self.assertEqual(self.server.mottatt, ["Per", "Kari"])
        self.assertEqual(self.ko.antall_ventende(), 0)

    def test_koen_overlever_at_appen_lukkes(self):
        self.server.har_nett = False
        self.ko.registrer({"kunde": "Per"})
        ny_app = RegistreringsKo(self.kofil, self.server)   # appen startet på nytt
        self.assertEqual(ny_app.antall_ventende(), 1)

    def test_ny_registrering_venter_bak_de_gamle(self):
        self.server.har_nett = False
        self.ko.registrer({"kunde": "Per"})
        self.server.har_nett = True
        self.assertEqual(self.ko.registrer({"kunde": "Kari"}), SENDT)
        self.assertEqual(self.server.mottatt, ["Per", "Kari"])

    def test_samme_registrering_legges_ikke_i_ko_to_ganger(self):
        self.server.har_nett = False
        self.ko.registrer({"kunde": "Per", "lokal_id": "abc"})
        self.ko.registrer({"kunde": "Per", "lokal_id": "abc"})
        self.assertEqual(self.ko.antall_ventende(), 1)

    def test_nettet_forsvinner_midt_i_sendingen(self):
        self.server.har_nett = False
        for navn in ["Per", "Kari", "Ali"]:
            self.ko.registrer({"kunde": navn})
        self.server.har_nett = True
        ekte_send = self.ko.send

        def nett_ryker_etter_forste(r):
            ekte_send(r)
            self.server.har_nett = False
        self.ko.send = nett_ryker_etter_forste
        self.assertEqual(self.ko.send_ventende(), 1)
        self.assertEqual(self.ko.antall_ventende(), 2)   # Kari og Ali venter fortsatt

    def test_angret_registrering_tas_ut_av_koen(self):
        self.server.har_nett = False
        self.ko.registrer({"kunde": "Per", "lokal_id": "abc"})
        self.ko.registrer({"kunde": "Kari", "lokal_id": "def"})
        self.assertTrue(self.ko.fjern("abc"))
        self.assertFalse(self.ko.fjern("abc"))
        self.server.har_nett = True
        self.ko.send_ventende()
        self.assertEqual(self.server.mottatt, ["Kari"])

    def test_avvist_registrering_stopper_ikke_koen(self):
        self.server.har_nett = False
        for navn in ["Per", "Feil", "Kari"]:
            self.ko.registrer({"kunde": navn})
        self.server.har_nett = True
        self.ko.send_ventende()
        self.assertEqual(self.server.mottatt, ["Per", "Kari"])
        self.assertEqual(self.ko.antall_ventende(), 0)


if __name__ == "__main__":
    unittest.main()
