import asyncio
import sys
from pathlib import Path

import flet as ft

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.seed import ferske_testdata
from hjem import BAKGRUNN, MORK, ORANSJE, bygg_hjem
from models import Job
from dagens_jobber import bygg_dagens_jobber
from job_service import JobService
from svar_fra_kontoret import bygg_svar_fra_kontoret
from jobbkort import bygg_jobbkort
from meny import bygg_meny
from profil import bygg_profil
from innlogging import innlogget_fornavn, med_innlogging
from registrering_flyt import bygg_registrering
from offline_ko import RegistreringsKo

# F18: hvor ofte appen prøver å sende registreringer som venter (sekunder).
PROV_IGJEN_SEKUNDER = 10

def plassholder(tittel: str, tekst: str) -> ft.Column:
    return ft.Column(
        [
            ft.Text(tittel, size=26, weight=ft.FontWeight.BOLD),
            ft.Text(tekst, size=16, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
        ],
        spacing=8,
    )

def main(page: ft.Page):
    page.title = "OneDev Felt"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BAKGRUNN
    page.padding = 0 
    
    innhold = ft.Container(expand=True, padding=20)   # siden som vises
    meny = ft.Container()                             # menyen nederst
    valgt = {"side": "hjem"}                          # hvilken knapp som er valgt

    # F18: registreringer som venter på nett, og stripen som viser det.
    ko = RegistreringsKo()
    nett_tekst = ft.Text("", size=15, color=MORK, weight=ft.FontWeight.W_600,
                         expand=True)
    nett_stripe = ft.Container(
        content=ft.Row([ft.Icon(ft.Icons.CLOUD_OFF, color=MORK), nett_tekst],
                       spacing=10),
        bgcolor=ORANSJE,
        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
        visible=False,
    )

    def oppdater_nett_stripe() -> bool:
        """Viser stripen øverst når noe venter på å bli sendt.
        Returnerer True hvis stripen ble endret."""
        antall = ko.antall_ventende()
        for_ = (nett_stripe.visible, nett_tekst.value)
        nett_stripe.visible = antall > 0
        if antall == 1:
            nett_tekst.value = "Uten nett · 1 registrering venter. Sendes automatisk."
        else:
            nett_tekst.value = f"Uten nett · {antall} registreringer venter. Sendes automatisk."
        return for_ != (nett_stripe.visible, nett_tekst.value)
    
    def vis(side: str):
        """Viser siden som hører til knappen man trykket på."""
        valgt["side"] = side

        if side == "hjem":
            innhold.content = bygg_hjem(innlogget_fornavn(), apne_jobb)

        elif side == "dagsplan":
            innhold.content = bygg_dagens_jobber(apne_jobb)

        elif side == "registrer":
            neste = JobService().hent_neste_jobb()
            if neste is None:
                innhold.content = plassholder("Registrer", "Ingen jobber å registrere i dag.")
            else:
                innhold.content = lag_jobbkort(neste, tilbake_til="hjem")

        elif side == "hendelser":
            innhold.content = bygg_svar_fra_kontoret()

        elif side == "profil":
            # F35: når hanskemodus endres, tegnes siden og menyen på nytt
            innhold.content = bygg_profil(on_hanskemodus=lambda: vis("profil"))

        meny.content = bygg_meny(side, vis)
        page.update()

    def lag_jobbkort(jobb: Job, tilbake_til: str) -> ft.Column:
        jobber = JobService().hent_dagens_jobber()
        nummer = jobber.index(jobb) + 1 if jobb in jobber else 0
        return bygg_jobbkort(
            jobb, nummer, len(jobber),
            on_tilbake=lambda: vis(tilbake_til),
            on_registrer=registrer,
        )
    
    def apne_jobb(jobb: Job):
        """Åpner jobbkortet. «Tilbake» går til siden man kom fra."""
        innhold.content = lag_jobbkort(jobb, tilbake_til=valgt["side"])
        page.update()
        
    def registrer(jobb: Job):
        """F7 Hva skjedde → F8 Hva skjer videre → kvittering med angre (F10)."""
        innhold.content = bygg_registrering(
            page, jobb,
            on_avbryt=lambda: vis(valgt["side"]),
            on_ferdig=lambda: vis("registrer"),
            ko=ko,                                  # F18: kø når det ikke er nett
            on_ko_endret=oppdater_nett_stripe,
        )
        page.update()
        
    async def prov_a_sende_jevnlig():
        """F18: Prøver å sende det som venter, hvert 10. sekund, så lenge appen er åpen."""
        while True:
            sendt = 0
            if ko.antall_ventende() > 0:
                sendt = await asyncio.to_thread(ko.send_ventende)
            endret = oppdater_nett_stripe()
            if sendt:
                page.show_dialog(ft.SnackBar(ft.Text(
                    f"Nett igjen! {sendt} registrering(er) er sendt til kontoret.")))
            if endret or sendt:
                try:
                    page.update()
                except Exception:
                    return      # appen er lukket
            await asyncio.sleep(PROV_IGJEN_SEKUNDER)

    page.add(ft.Column([nett_stripe, innhold, meny], expand=True, spacing=0))
    oppdater_nett_stripe()
    vis("hjem")
    page.run_task(prov_a_sende_jevnlig)

if __name__ == "__main__":
    ferske_testdata()
    ft.run(med_innlogging(main))