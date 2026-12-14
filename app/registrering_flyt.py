"""Registreringsflyten: F7 hva skjedde -> F8 hva skjer videre -> kvittering med angre (F10).
Bruker skjermene til Lina (F7) og Aya (F8). Brukes av huben (F25)."""
import asyncio
import time

import flet as ft

from job_service import JobService
from backend import database as db
from backend.database import ANGRE_SEKUNDER
from backend.models import HvaSkjedde, Videre
from hanske import maal
from hva_skjedde import bygg_hva_skjedde
from notat import Notat  # F7/F13: tekst eller tale (via tastaturet) på Hva skjedde?
from velg_neste_steg import NESTE_STEG, dempet, overskrift
from velg_neste_steg import stor_knapp, tilbake_knapp, valg_kort
from innlogging import innlogget_bruker_id

"""
MONTOR_ID = 1
"""

from geolokasjon import hent_posisjon_hvis_tillatt, lag_geolocator
from posisjon import Posisjonslager

_geo = {"geolocator": None}   # lages én gang, første gang noen registrerer


async def lagre_posisjon(kunde: str):
    """F42: Lagrer posisjonen KUN når montøren trykker «Registrer», og bare hvis
    deling er slått på. Går det ikke å hente posisjon, lagres ingenting."""
    print("F42: registrering for", kunde, "– deling på:", Posisjonslager().deling_på)   
    if _geo["geolocator"] is None:
        _geo["geolocator"] = lag_geolocator()
    try:                                                                                 
        print("F42: posisjon fra PC:", await _geo["geolocator"].get_current_position())  
    except Exception as feil:                                                            
        print("F42: feil:", feil)                                                        
    await hent_posisjon_hvis_tillatt(_geo["geolocator"], Posisjonslager(), kunde)


TIL_HVA_SKJEDDE = {
    "Ferdig": HvaSkjedde.FERDIG,
    "Ikke hjemme": HvaSkjedde.IKKE_HJEMME,
    "Ring tilbake": HvaSkjedde.RING_TILBAKE,
}
TIL_VIDERE = {
    "Ring fredag": Videre.RING_KUNDEN,
    "Ny avtale": Videre.NY_AVTALE,
    "Ingenting mer": Videre.INGENTING_MER,
}


def bygg_registrering(page, jobb, on_avbryt, on_ferdig):
    montor_id = innlogget_bruker_id()   # den som er logget inn (F14)
    flate = ft.Container(expand=True)
    tilstand = {"hva_skjedde": None, "neste_steg": None, "start": time.monotonic(),
                # F7/F13: bilder og tekst fra Hva skjedde? (beholdes om man går tilbake)
                "bilder": [], "notat": Notat()}

    def tegn(innhold):
        flate.content = innhold
        page.update()

    # ---------- F7: Hva skjedde? (Lina) ----------
    def hva_skjedde_skjerm():
        return bygg_hva_skjedde(jobb, on_tilbake=on_avbryt, on_valgt=valgt_hendelse,
                                # F7/F13: Bilde, Skriv og mikrofon nederst på skjermen
                                bilder=tilstand["bilder"], notat=tilstand["notat"])

    def valgt_hendelse(hendelse):
        tilstand["hva_skjedde"] = hendelse
        tilstand["neste_steg"] = None
        vis_neste_steg()

    # ---------- F8: Hva skjer videre? (Aya) ----------
    def vis_neste_steg():
        valgt = tilstand["neste_steg"]

        def velg(tekst):
            tilstand["neste_steg"] = tekst
            vis_neste_steg()

        kort = []
        for t, i in NESTE_STEG:
            kort.append(valg_kort(t, i, lambda e, t=t: velg(t), valgt=(t == valgt)))

        tegn(ft.Column(
            [
                tilbake_knapp(lambda e: tegn(hva_skjedde_skjerm())),
                overskrift("Hva skjer videre?"),
                dempet(jobb.kunde + ": " + tilstand["hva_skjedde"]),
                *kort,
                stor_knapp("Registrer", lambda e: registrer(), aktiv=valgt is not None),
            ],
            spacing=12,
        ))

    # ---------- lagre ----------
    def registrer():
        sekunder = max(1, round(time.monotonic() - tilstand["start"]))
        jobb_id = int(jobb.id.split("-")[1])
        reg = db.lagre_registrering(
            jobb_id,
            montor_id,
            TIL_HVA_SKJEDDE[tilstand["hva_skjedde"]],
            TIL_VIDERE[tilstand["neste_steg"]],
            sekunder_brukt=sekunder,
            # F7: det montøren skrev eller sa (via tastaturet). Bildene (F13)
            # lagres ikke ennå, fordi databasen ikke har et felt for dem.
            tekst=tilstand["notat"].tekst.strip() or None,
        )
        # Appen og API-et bruker samme database, så kontoret ser registreringen
        # i huben uten at vi sender den til API-et i tillegg.
        page.run_task(lagre_posisjon, jobb.kunde)
        vis_kvittering(reg.id, sekunder)

    # ---------- kvittering med angre (F10) ----------
    def vis_kvittering(reg_id, sekunder):
        ferdig = {"stopp": False}
        nedtelling = ft.Text("Du kan angre i " + str(ANGRE_SEKUNDER) + " sek")

        def angre(e):
            ferdig["stopp"] = True
            if db.angre_registrering(reg_id, montor_id):
                page.show_dialog(ft.SnackBar(ft.Text("Registreringen er angret")))
                tegn(hva_skjedde_skjerm())
            else:
                angre_knapp.visible = False
                page.show_dialog(ft.SnackBar(ft.Text("For sent å angre")))
                page.update()

        def neste(e):
            ferdig["stopp"] = True
            on_ferdig()

        # F35: stor nok til å treffes med hansker
        angre_knapp = ft.OutlinedButton(
            content=ft.Text("Angre", size=maal().knapp_tekst),
            height=maal().trykk_min, width=200, on_click=angre)

        tegn(ft.Column(
            [
                ft.Icon(ft.Icons.CHECK_CIRCLE, color="#15803D", size=96),  # F37: grønt ikon, kontrast 4.6:1
                ft.Text("Registrert på " + str(sekunder) + " sek",
                        size=26, weight=ft.FontWeight.BOLD),
                ft.Text(tilstand["hva_skjedde"] + " -> " + tilstand["neste_steg"]),
                nedtelling,
                angre_knapp,
                stor_knapp("Neste jobb", neste),
            ],
            spacing=14,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        ))

        async def tell_ned():
            for sek in range(ANGRE_SEKUNDER - 1, -1, -1):
                await asyncio.sleep(1)
                if ferdig["stopp"]:
                    return
                nedtelling.value = "Du kan angre i " + str(sek) + " sek"
                page.update()
            angre_knapp.visible = False
            nedtelling.value = "Registreringen er lagret"
            page.update()

        page.run_task(tell_ned)

    flate.content = hva_skjedde_skjerm()
    return flate