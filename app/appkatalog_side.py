"""F26: Appkatalog-siden i OneDev-huben.
Admin ser alle appene i katalogen, legger dem til via et samtykkebilde,
og kan endre tilganger eller fjerne appen igjen."""
import sys
from pathlib import Path

import flet as ft

sys.path.append(str(Path(__file__).resolve().parent.parent))
from backend.appkatalog import (  # noqa: E402
    KATALOG, fjern_app, godkjente_tilganger, installerte_apper, legg_til_app,
)

FEIL_FARGE = "#B42318"
GRONN = "#D9F2E3"


def bygg_appkatalog(page, firma_id, on_endret):
    """on_endret kalles etter hver endring, så huben kan oppdatere menyen."""
    liste = ft.Column(spacing=12)

    def tegn():
        installert = installerte_apper(firma_id)
        liste.controls.clear()
        for app in KATALOG:
            liste.controls.append(app_kort(app, app.id in installert))
        page.update()

    def app_kort(app, er_installert):
        if er_installert:
            knapper = ft.Row([
                ft.OutlinedButton("Endre tilganger", on_click=lambda e: apne_samtykke(app, True)),
                ft.TextButton("Fjern", on_click=lambda e: bekreft_fjern(app),
                              style=ft.ButtonStyle(color=FEIL_FARGE)),
            ])
            merke = ft.Container(ft.Text("Lagt til", weight=ft.FontWeight.BOLD),
                                 bgcolor=GRONN, padding=8, border_radius=8)
        else:
            knapper = ft.Row([
                ft.FilledButton("Legg til", on_click=lambda e: apne_samtykke(app, False)),
            ])
            merke = ft.Container()

        return ft.Container(
            content=ft.Column([
                ft.Row([ft.Text(app.navn, size=18, weight=ft.FontWeight.BOLD, expand=True), merke]),
                ft.Text(app.beskrivelse, color="#666666"),
                knapper,
            ]),
            bgcolor="white", padding=16, border_radius=12,
        )

    def apne_samtykke(app, er_installert):
        allerede = godkjente_tilganger(firma_id, app.id) if er_installert else set()
        bokser = {}
        rader = []
        for t in app.tilganger:
            boks = ft.Checkbox(
                label=t.tekst + (" (påkrevd)" if t.paakrevd else " (valgfri)"),
                value=True if t.paakrevd else (t.navn in allerede if er_installert else False),
                disabled=t.paakrevd,  # påkrevde kan ikke slås av, appen virker ikke uten
            )
            bokser[t.navn] = boks
            rader.append(boks)

        feil = ft.Text("", color=FEIL_FARGE)

        def godkjenn(e):
            valgt = {navn for navn, boks in bokser.items() if boks.value}
            try:
                legg_til_app(firma_id, app.id, valgt)
            except ValueError as ex:
                feil.value = str(ex)
                page.update()
                return
            page.pop_dialog()
            tegn()
            on_endret()

        page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text(("Tilganger for " if er_installert else "Legg til ") + app.navn),
            content=ft.Column(
                [ft.Text(app.navn + " ber om tilgang til:")] + rader + [
                    ft.Text("Påkrevde tilganger trengs for at appen skal virke. "
                            "Valgfrie kan du slå av og endre senere.", size=12, color="#666666"),
                    feil,
                ],
                tight=True, width=420,
            ),
            actions=[
                ft.TextButton("Avbryt", on_click=lambda e: page.pop_dialog()),
                ft.FilledButton("Godkjenn", on_click=godkjenn),
            ],
        ))

    def bekreft_fjern(app):
        def ja(e):
            fjern_app(firma_id, app.id)
            page.pop_dialog()
            tegn()
            on_endret()

        page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Text("Fjerne " + app.navn + "?"),
            content=ft.Text("Appen forsvinner fra huben og mister alle tilganger. "
                            "Du kan legge den til igjen senere."),
            actions=[
                ft.TextButton("Avbryt", on_click=lambda e: page.pop_dialog()),
                ft.FilledButton("Fjern", on_click=ja,
                                style=ft.ButtonStyle(bgcolor=FEIL_FARGE, color="white")),
            ],
        ))

    installert = installerte_apper(firma_id)
    for app in KATALOG:
        liste.controls.append(app_kort(app, app.id in installert))

    return ft.Column(
        [
            ft.Text("Appkatalog", size=24, weight=ft.FontWeight.BOLD),
            ft.Text("Velg hvilke apper firmaet bruker, og hva hver app får tilgang til."),
            liste,
        ],
        scroll=ft.ScrollMode.AUTO,
    )