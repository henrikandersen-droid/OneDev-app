import flet as ft

from bruker_service import BrukerService
from bruker_jobber import BrukerJobber
from hjem import bygg_hjem
from models import Job


def main(page: ft.Page):
    page.title = "OneDevOS"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F4F4"
    page.padding = 20

    bruker_service = BrukerService()
    bruker_jobber = BrukerJobber()

    brukernavn = ft.TextField(
        label="Brukernavn",
        width=300,
        prefix_icon=ft.Icons.PERSON,
    )

    passord = ft.TextField(
        label="Passord",
        password=True,
        can_reveal_password=True,
        width=300,
        prefix_icon=ft.Icons.LOCK,
    )

    melding = ft.Text(color="#B42318")  # F37: feilmelding i mørkere rød, 6:1

    def vis_hjem(bruker):

        def apne_jobb(jobb: Job):
            melding.value = f"Du valgte {jobb.kunde}"
            melding.color = "green"
            page.add(melding)
            page.update()

        jobber = bruker_jobber.hent_dagens_jobber(
            bruker["brukernavn"]
        )

        neste = next(
            (j for j in jobber if j.status == "pågår"),
            None
        )

        if neste is None:
            neste = next(
                (j for j in jobber if j.status != "ferdig"),
                None
            )

        class PersonligJobbService:
            def hent_dagens_jobber(self):
                return jobber

            def hent_neste_jobb(self):
                return neste

        page.clean()

        page.add(
            ft.Text(
                f"Logget inn som {bruker['navn']}",
                size=16,
            ),
            bygg_hjem(
                bruker["navn"],
                apne_jobb,
                tjeneste=PersonligJobbService(),
            ),
        )

    def logg_inn(e):
        bruker = bruker_service.logg_inn(
            brukernavn.value.strip(),
            passord.value or "",
        )

        if bruker:
            melding.value = ""
            vis_hjem(bruker)
        else:
            melding.value = "Feil brukernavn eller passord."
            page.update()

    page.add(
        ft.Column(
            [
                ft.Text(
                    "OneDevOS",
                    size=32,
                    weight=ft.FontWeight.BOLD,
                ),
                ft.Text("Logg inn på din bruker", size=18),
                brukernavn,
                passord,
                ft.Button(
                    "Logg inn",
                    width=300,
                    on_click=logg_inn,
                ),
                melding,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
        )
    )


if __name__ == "__main__":
    ft.run(main)
