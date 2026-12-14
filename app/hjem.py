from datetime import datetime

import flet as ft

from job_service import JobService
from models import Job

MORK = "#1F1D1B"
ORANSJE = "#F5A623"
BAKGRUNN = "#F4F4F4"


def hilsen(naa: datetime | None = None) -> str:
    time = (naa or datetime.now()).hour
    if time < 10:
        return "God morgen,"
    if time < 18:
        return "God dag,"
    return "God kveld,"


def neste_jobb_kort(jobb: Job | None, nummer: int, antall: int,
                    on_apne_jobb) -> ft.Container:
    if jobb is None:
        return ft.Container(
            content=ft.Column(
                [
                    ft.Text("FERDIG FOR I DAG", size=14, color=ORANSJE,
                            weight=ft.FontWeight.BOLD),
                    ft.Text("Ingen flere jobber i dag", size=24,
                            color="white", weight=ft.FontWeight.BOLD),
                ],
                spacing=6,
            ),
            bgcolor=MORK,
            padding=22,
            border_radius=22,
        )

    etikett = "NÅ" if jobb.status == "pågår" else "NESTE"
    gate = jobb.adresse.split(",")[0]
    return ft.Container(
        content=ft.Row(
            [
                ft.Column(
                    [
                        ft.Text(f"{etikett}: JOBB {nummer} AV {antall}",
                                size=14, color=ORANSJE,
                                weight=ft.FontWeight.BOLD),
                        ft.Text(jobb.kunde, size=24, color="white",
                                weight=ft.FontWeight.BOLD),
                        ft.Text(f"{gate} · {jobb.tidspunkt:%H:%M} · {jobb.type}",
                                size=16, color="#DDDDDD"),
                    ],
                    spacing=6,
                    expand=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color="white"),
            ],
        ),
        bgcolor=MORK,
        padding=22,
        border_radius=22,
        # F35: hele kortet er én stor knapp, lett å treffe med hansker
        on_click=lambda e: on_apne_jobb(jobb),
    )

def fremdrift(ferdige: int, antall: int) -> ft.Column:
    """«Dagens fremdrift» med en oransje linje som fylles når jobber registreres."""
    andel = ferdige / antall if antall else 0
    return ft.Column(
        [
            ft.Row(
                [
                    ft.Text("Dagens fremdrift", size=15, color="#777777"),
                    ft.Text(f"{ferdige} av {antall} jobber", size=15, color="#777777"),
                ],
                alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            ),
            ft.ProgressBar(value=andel, color=ORANSJE, bgcolor="#E5E5E5",
                           bar_height=8, border_radius=4),
        ],
        spacing=6,
    )

def tall_boks(antall: int, tekst: str) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [
                ft.Text(str(antall), size=32, weight=ft.FontWeight.BOLD),
                ft.Text(tekst, size=16, weight=ft.FontWeight.W_600),
            ],
            spacing=4,
        ),
        bgcolor="white",
        padding=18,
        border_radius=18,
        expand=True,
    )


def bygg_hjem(navn: str, on_apne_jobb, tjeneste: JobService | None = None,
              naa: datetime | None = None) -> ft.Column:
    tjeneste = tjeneste or JobService()
    jobber = tjeneste.hent_dagens_jobber()
    neste = tjeneste.hent_neste_jobb()

    igjen = sum(1 for j in jobber if j.status != "ferdig")
    ferdige = len(jobber) - igjen
    nummer = jobber.index(neste) + 1 if neste else 0

    return ft.Column(
        [
            ft.Text(hilsen(naa), size=18, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
            ft.Text(f"{navn} 👋", size=30, weight=ft.FontWeight.BOLD),
            fremdrift(ferdige, len(jobber)),
            neste_jobb_kort(neste, nummer, len(jobber), on_apne_jobb),
            ft.Row(
                [
                    tall_boks(igjen, "jobber igjen i dag"),
                    tall_boks(ferdige, "registrert i dag"),
                ],
                spacing=12,
            ),
        ],
        spacing=14,
    )


def main(page: ft.Page):
    page.title = "OneDev Felt – Hjem"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BAKGRUNN
    page.padding = 20

    def apne_jobb(jobb: Job):
        # F6: her skal jobbkortet åpnes
        print(f"Åpner jobb {jobb.id}")

    page.add(bygg_hjem("Ola", apne_jobb))


if __name__ == "__main__":
    ft.run(main)
