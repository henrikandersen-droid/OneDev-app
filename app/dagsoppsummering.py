import flet as ft

from app.job_service import JobService


def bygg_dagsoppsummering(tjeneste=None):
    tjeneste = tjeneste or JobService()

    jobber = tjeneste.hent_dagens_jobber()

    totalt = len(jobber)
    ferdige = sum(1 for jobb in jobber if jobb.status == "ferdig")
    gjenstaar = totalt - ferdige

    if gjenstaar == 0:
        melding = "Alt er registrert! Du er ferdig for i dag."
        farge = "green"
    else:
        melding = f"Du har {gjenstaar} jobber som ikke er ferdig registrert."
        farge = "#B45309"  # F37: hvit tekst på oransje hadde 2:1, nå 5:1

    return ft.Column(
        [
            ft.Text(
                "Dagsoppsummering",
                size=28,
                weight=ft.FontWeight.BOLD,
            ),
            ft.Text(f"Totalt antall jobber: {totalt}", size=20),
            ft.Text(f"Ferdige jobber: {ferdige}", size=20),
            ft.Text(f"Jobber som gjenstår: {gjenstaar}", size=20),
            ft.Container(
                content=ft.Text(
                    melding,
                    color="white",
                    weight=ft.FontWeight.BOLD,
                ),
                bgcolor=farge,
                padding=15,
                border_radius=12,
            ),
        ],
        spacing=15,
    )


def main(page: ft.Page):
    page.title = "Dagsoppsummering"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F4F4"
    page.padding = 20

    page.add(bygg_dagsoppsummering())


if __name__ == "__main__":
    ft.run(main)
