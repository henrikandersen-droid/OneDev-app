import flet as ft
import json
from urllib.request import urlopen
from urllib.error import URLError

from hub_dagsplan import bygg_dagsplan_skjema  # F23


API_URL = "http://127.0.0.1:8000/registreringer"


def main(page: ft.Page):
    page.title = "OneDevOS – Kontorhub"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F5F6FA"
    page.padding = 20
    page.scroll = ft.ScrollMode.AUTO

    def hent_registreringer():
        try:
            with urlopen(API_URL) as svar:
                return json.loads(svar.read().decode("utf-8"))
        except URLError as feil:
            print("Kunne ikke hente registreringer:", feil)
            return None

    def vis_registreringer(e=None):
        registreringer = hent_registreringer()
        liste.controls.clear()

        if registreringer is None:
            liste.controls.append(
                ft.Text("Kunne ikke koble til API-et.")
            )
        elif not registreringer:
            liste.controls.append(
                ft.Text("Ingen registreringer ennå.")
            )
        else:
            for registrering in registreringer:
                liste.controls.append(
                    ft.Container(
                        content=ft.Column(
                            [
                                ft.Text(
                                    registrering["kunde"],
                                    size=20,
                                    weight=ft.FontWeight.BOLD,
                                ),
                                ft.Text(
                                    f"Adresse: {registrering['adresse']}"
                                ),
                                ft.Text(
                                    f"Jobb: {registrering['jobb']}"
                                ),
                                ft.Text(
                                    f"Status: {registrering['status']}"
                                ),
                                ft.Text(
                                    f"Neste handling: {registrering['neste_handling']}"
                                ),
                                ft.Text(
                                    f"Registrert: {registrering['opprettet']}"
                                ),
                            ],
                            spacing=8,
                        ),
                        bgcolor="white",
                        padding=15,
                        border_radius=12,
                    )
                )

        page.update()

    liste = ft.Column(spacing=12)

    page.add(
        ft.Text(
            "OneDevOS",
            size=30,
            weight=ft.FontWeight.BOLD,
            color="#183153",
        ),
        bygg_dagsplan_skjema(page),  # F23: sjefen legger inn dagsplan
        ft.Text(
            "Kontorhub – Registreringer fra feltet",
            size=20,
            weight=ft.FontWeight.BOLD,
            color="#183153",
        ),
        ft.Button(
            "Oppdater registreringer",
            on_click=vis_registreringer,
        ),
        ft.Divider(),
        liste,
    )

    vis_registreringer()


ft.run(main)
