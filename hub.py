import flet as ft
import json
from urllib.request import Request, urlopen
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

    def send_svar(registrering_id, tekstfelt):
        """F22: Sender svaret fra kontoret til API-et."""
        if not tekstfelt.value or not tekstfelt.value.strip():
            return
        data = json.dumps({"tekst": tekstfelt.value}).encode("utf-8")
        foresporsel = Request(
            f"{API_URL}/{registrering_id}/svar",
            data=data,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(foresporsel):
                pass
        except URLError as feil:
            print("Kunne ikke sende svar:", feil)
            return
        vis_registreringer()  # last listen på nytt, så svaret vises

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
                                # F22: svar til montøren
                                ft.Text(
                                    f"Svar sendt: {registrering['svar']}",
                                    color="green",
                                ) if registrering.get("svar") else ft.Text(
                                    "Ikke svart ennå", color="#777777"
                                ),
                                lag_svarfelt(registrering["id"]),
                            ],
                            spacing=8,
                        ),
                        bgcolor="white",
                        padding=15,
                        border_radius=12,
                    )
                )

        page.update()

    def lag_svarfelt(registrering_id):
        """F22: Tekstfelt og knapp for å svare montøren."""
        tekstfelt = ft.TextField(
            hint_text="Skriv svar, f.eks. «Ny tid er booket»",
            expand=True,
        )
        return ft.Row(
            [
                tekstfelt,
                ft.Button(
                    "Send svar",
                    on_click=lambda e: send_svar(registrering_id, tekstfelt),
                ),
            ]
        )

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
