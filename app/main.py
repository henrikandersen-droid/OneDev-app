import sys
from pathlib import Path

import flet as ft

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.seed import ferske_testdata
from hjem import BAKGRUNN, bygg_hjem
from models import Job
from dagens_jobber import bygg_dagens_jobber
from job_service import JobService
from svar_fra_kontoret import bygg_svar_fra_kontoret
from jobbkort import bygg_jobbkort
from meny import bygg_meny
from profil import bygg_profil
from innlogging import innlogget_fornavn, med_innlogging
from registrering_flyt import bygg_registrering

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
        )
        page.update()
        
    page.add(ft.Column([innhold, meny], expand=True, spacing=0))
    vis("hjem")

if __name__ == "__main__":
    ferske_testdata()
    ft.run(med_innlogging(main))