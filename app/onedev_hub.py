"""F25: Vise feltappen i OneDev-huben.
Huben samler appene på ett sted med meny til venstre.
Feltappen vises i en telefonramme med de samme skjermene som main.py."""
import json
import urllib.request
from datetime import date

import flet as ft

from job_service import JobService
from dagens_jobber import bygg_dagens_jobber
from hjem import BAKGRUNN, MORK, bygg_hjem
from jobbkort import bygg_jobbkort
from meny import bygg_meny
from profil import bygg_profil
from registrering_flyt import bygg_registrering
from kalde_henvendelser import bygg_kald_varsel

TELEFON_BREDDE = 390
TELEFON_HOYDE = 720
API_URL = "http://127.0.0.1:8000/registreringer"
STATUS_FARGER = {
    "planlagt": "#DCE6F1",
    "pågår": "#FFF0CC",
    "ferdig": "#D9F2E3",
}


def plassholder(tittel, tekst):
    return ft.Column([
        ft.Text(tittel, size=24, weight=ft.FontWeight.BOLD),
        ft.Text(tekst, size=16, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
    ])


# ---------- Feltappen (F25) ----------

def bygg_feltapp(page):
    innhold = ft.Container(expand=True, padding=16)
    meny = ft.Container()
    valgt = {"side": "hjem"}

    def vis(side):
        valgt["side"] = side
        if side == "hjem":
            innhold.content = bygg_hjem("Ola", apne_jobb)
        elif side == "dagsplan":
            innhold.content = bygg_dagens_jobber(apne_jobb)
        elif side == "registrer":
            neste = JobService().hent_neste_jobb()
            if neste is None:
                innhold.content = plassholder("Registrer", "Ingen jobber i dag.")
            else:
                innhold.content = lag_jobbkort(neste, "hjem")
        elif side == "profil":
            innhold.content = bygg_profil()
        else:
            innhold.content = plassholder(side.capitalize(), "Kommer senere.")
        meny.content = bygg_meny(side, vis)
        page.update()

    def lag_jobbkort(jobb, tilbake_til):
        jobber = JobService().hent_dagens_jobber()
        nummer = jobber.index(jobb) + 1 if jobb in jobber else 0
        return bygg_jobbkort(
            jobb, nummer, len(jobber),
            on_tilbake=lambda: vis(tilbake_til),
            on_registrer=registrer,
        )

    def apne_jobb(jobb):
        innhold.content = lag_jobbkort(jobb, valgt["side"])
        page.update()

    def registrer(jobb):
        innhold.content = bygg_registrering(
            page, jobb,
            on_avbryt=lambda: apne_jobb(jobb),
            on_ferdig=lambda: vis("hjem"),
        )
        page.update()

    innhold.content = bygg_hjem("Ola", apne_jobb)
    meny.content = bygg_meny("hjem", vis)

    telefon = ft.Container(
        content=ft.Column([innhold, meny], expand=True, spacing=0),
        width=TELEFON_BREDDE,
        height=TELEFON_HOYDE,
        bgcolor=BAKGRUNN,
        border=ft.Border.all(8, MORK),
        border_radius=36,
        clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
    )

    return ft.Column(
        [
            ft.Text("Feltappen", size=24, weight=ft.FontWeight.BOLD),
            ft.Text("Slik montøren ser appen på telefonen."),
            telefon,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
    )


# ---------- Kontorstatus (F21) ----------

def bygg_kontorstatus():
    jobber = JobService().hent_dagens_jobber()

    def tell(status):
        return sum(1 for j in jobber if j.status == status)

    def kort(tittel, antall, farge):
        return ft.Container(
            content=ft.Column([
                ft.Text(tittel),
                ft.Text(str(antall), size=26, weight=ft.FontWeight.BOLD),
            ]),
            bgcolor=farge, padding=16, border_radius=12, expand=True,
        )

    liste = ft.Column(spacing=8)
    for j in jobber:
        tekst = j.tidspunkt.strftime("%H:%M") + "  " + j.kunde + " - " + j.adresse
        merke = ft.Container(
            ft.Text(j.status, weight=ft.FontWeight.BOLD),
            bgcolor=STATUS_FARGER.get(j.status, "#E5E7EB"),
            padding=8, border_radius=8,
        )
        rad = ft.Row([ft.Text(tekst, expand=True), merke])
        liste.controls.append(
            ft.Container(rad, bgcolor="white", padding=12, border_radius=10)
        )

    tall = ft.Row([
        kort("Planlagt", tell("planlagt"), "#DCE6F1"),
        kort("Pågår", tell("pågår"), "#FFF0CC"),
        kort("Ferdig", tell("ferdig"), "#D9F2E3"),
    ])

    return ft.Column(
        [
            ft.Text("Kontorstatus", size=24, weight=ft.FontWeight.BOLD),
            ft.Text("Dagens jobber " + date.today().strftime("%d.%m.%Y")),
            bygg_kald_varsel(),          # F24
            tall,
            liste,
        ],
        scroll=ft.ScrollMode.AUTO,
    )


# ---------- Registreringer fra feltet (F27) ----------

def bygg_registreringer():
    try:
        with urllib.request.urlopen(API_URL, timeout=3) as svar:
            registreringer = json.load(svar)
    except Exception:
        return plassholder(
            "Registreringer",
            "Får ikke kontakt med API-et. Start det med: uvicorn api:app",
        )

    if not registreringer:
        return plassholder("Registreringer", "Ingen registreringer ennå.")

    kolonne = ft.Column(scroll=ft.ScrollMode.AUTO)
    kolonne.controls.append(
        ft.Text("Registreringer", size=24, weight=ft.FontWeight.BOLD)
    )
    for r in registreringer:
        tekst = r["kunde"] + " - " + r["status"] + " - neste: " + r["neste_handling"]
        kolonne.controls.append(
            ft.Container(ft.Text(tekst), bgcolor="white", padding=12, border_radius=10)
        )
    return kolonne


# ---------- Selve huben ----------

def main(page: ft.Page):
    page.title = "OneDev-huben"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F5F6FA"
    page.padding = 0

    visning = ft.Container(expand=True, padding=24, alignment=ft.Alignment.TOP_CENTER)

    def velg_app(e):
        valg = e.control.selected_index
        if valg == 0:
            visning.content = bygg_feltapp(page)
        elif valg == 1:
            visning.content = bygg_kontorstatus()
        else:
            visning.content = bygg_registreringer()
        page.update()

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        destinations=[
            ft.NavigationRailDestination(icon=ft.Icons.PHONE_ANDROID, label="Feltappen"),
            ft.NavigationRailDestination(icon=ft.Icons.DASHBOARD_OUTLINED, label="Kontorstatus"),
            ft.NavigationRailDestination(icon=ft.Icons.INBOX_OUTLINED, label="Registreringer"),
        ],
        on_change=velg_app,
    )

    visning.content = bygg_feltapp(page)
    page.add(ft.Row([rail, ft.VerticalDivider(width=1), visning], expand=True))


if __name__ == "__main__":
    ft.run(main)