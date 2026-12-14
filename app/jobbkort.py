"""F6 Åpne jobbkort.
Viser en jobb med kunde, adresse, tid og type fylt ut automatisk,
og en knapp for å registrere hva som skjedde (F7)."""

import flet as ft

from hanske import maal, stor_knapp, tilbake_knapp
from hjem import BAKGRUNN, MORK, ORANSJE
from job_service import JobService
from models import Job


def info_rad(ikon, tittel: str, verdi: str) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(ikon, color=ORANSJE, size=26),
                ft.Column(
                    [
                        ft.Text(tittel, size=14, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
                        ft.Text(verdi, size=18, weight=ft.FontWeight.W_600),
                    ],
                    spacing=2,
                    expand=True,
                ),
            ],
            spacing=14,
        ),
        bgcolor="white",
        padding=ft.Padding.symmetric(horizontal=18, vertical=12),
        border_radius=18,
    )


def bygg_jobbkort(jobb: Job, nummer: int, antall: int,
                  on_tilbake, on_registrer) -> ft.Column:
    etikett = {"pågår": "NÅ: ", "ferdig": "FERDIG: "}.get(jobb.status, "")

    topp = ft.Container(
        content=ft.Column(
            [
                ft.Text(f"{etikett}JOBB {nummer} AV {antall}", size=14,
                        color=ORANSJE, weight=ft.FontWeight.BOLD),
                ft.Text(jobb.kunde, size=26, color="white",
                        weight=ft.FontWeight.BOLD),
                ft.Text(f"{jobb.id} · {jobb.status}", size=16, color="#DDDDDD"),
            ],
            spacing=6,
        ),
        bgcolor=MORK,
        padding=18,
        border_radius=22,
    )

    # F35: stor knapp som er lett å treffe med hansker
    registrer_knapp = stor_knapp(
        "Registrer",
        ft.Icons.TOUCH_APP,
        bgcolor=ORANSJE,
        color=MORK,
        # En ferdig jobb kan ikke registreres på nytt
        disabled=jobb.status == "ferdig",
        on_click=lambda e: on_registrer(jobb),
    )

    return ft.Column(
        [
            tilbake_knapp(lambda e: on_tilbake()),
            topp,
            info_rad(ft.Icons.LOCATION_ON, "Adresse", jobb.adresse),
            info_rad(ft.Icons.SCHEDULE, "Tidspunkt", f"{jobb.tidspunkt:%H:%M}"),
            info_rad(ft.Icons.BUILD, "Oppdrag", jobb.type),
            registrer_knapp,
        ],
        # Kortene over knappen er bare tekst, så de kan stå tett
        spacing=12,
        # F35: med store knapper kan siden bli høyere enn skjermen
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )


# Gjør at filen kan kjøres alene for testing
def main(page: ft.Page):
    page.title = "OneDev Felt – Jobbkort"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BAKGRUNN
    page.padding = 20

    jobber = JobService().hent_dagens_jobber()
    page.add(bygg_jobbkort(
        jobber[0], 1, len(jobber),
        on_tilbake=lambda: print("Tilbake"),
        on_registrer=lambda j: print(f"Registrer {j.id}"),
    ))


if __name__ == "__main__":
    ft.run(main)
