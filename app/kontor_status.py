from datetime import date

import flet as ft

from job_service import JobService


STATUS_FARGER = {
    "planlagt": "#DCE6F1",
    "pågår": "#FFF0CC",
    "ferdig": "#D9F2E3",
}


def main(page: ft.Page):
    page.title = "OneDevOS – Kontoroversikt"
    page.bgcolor = "#F5F6FA"
    page.padding = 25
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = ft.ScrollMode.AUTO

    jobber = JobService().hent_dagens_jobber()

    ferdige = sum(1 for jobb in jobber if jobb.status == "ferdig")
    pagaende = sum(1 for jobb in jobber if jobb.status == "pågår")
    planlagte = sum(1 for jobb in jobber if jobb.status == "planlagt")

    def status_kort(tittel, antall, farge):
        return ft.Container(
            content=ft.Column(
                [
                    ft.Text(tittel, size=14, color="#526174"),
                    ft.Text(str(antall), size=28, weight=ft.FontWeight.BOLD),
                ],
                spacing=5,
            ),
            bgcolor=farge,
            padding=20,
            border_radius=12,
            expand=True,
        )

    jobbliste = ft.Column(spacing=10)

    for jobb in jobber:
        jobbliste.controls.append(
            ft.Container(
                content=ft.Row(
                    [
                        ft.Column(
                            [
                                ft.Text(
                                    f"{jobb.tidspunkt:%H:%M}",
                                    weight=ft.FontWeight.BOLD,
                                ),
                                ft.Text(jobb.kunde, size=16),
                                ft.Text(jobb.adresse, size=14),  # F37: minst 14 px tekst
                                ft.Text(jobb.type, size=14),  # F37: minst 14 px tekst
                            ],
                            spacing=4,
                            expand=True,
                        ),
                        ft.Container(
                            content=ft.Text(
                                jobb.status,
                                weight=ft.FontWeight.BOLD,
                            ),
                            bgcolor=STATUS_FARGER.get(
                                jobb.status, "#E5E7EB"
                            ),
                            padding=10,
                            border_radius=8,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                ),
                bgcolor="white",
                padding=15,
                border_radius=12,
            )
        )

    page.add(
        ft.Text(
            "OneDevOS – Kontoroversikt",
            size=28,
            weight=ft.FontWeight.BOLD,
            color="#183153",
        ),
        ft.Text(
            f"Dagens jobber · {date.today():%d.%m.%Y}",
            size=16,
            color="#526174",
        ),
        ft.Row(
            [
                status_kort("Totalt", len(jobber), "#E5EAF2"),
                status_kort("Planlagt", planlagte, "#DCE6F1"),
                status_kort("Pågår", pagaende, "#FFF0CC"),
                status_kort("Ferdig", ferdige, "#D9F2E3"),
            ],
            spacing=12,
        ),
        ft.Divider(),
        ft.Text("Alle dagens jobber", size=20, weight=ft.FontWeight.BOLD),
        jobbliste,
    )


ft.run(main)
