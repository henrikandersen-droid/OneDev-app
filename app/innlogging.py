import flet as ft

from bruker_service import BrukerService


def main(page: ft.Page):
    page.title = "OneDevOS – Logg inn"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F4F4"
    page.padding = 30
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    bruker_service = BrukerService()

    brukernavn = ft.TextField(
        label="Brukernavn",
        width=300,
        prefix_icon=ft.Icons.PERSON
    )

    passord = ft.TextField(
        label="Passord",
        password=True,
        can_reveal_password=True,
        width=300,
        prefix_icon=ft.Icons.LOCK
    )

    melding = ft.Text(color="red")

    def logg_inn(e):
        bruker = bruker_service.logg_inn(
            brukernavn.value.strip(),
            passord.value
        )

        if bruker:
            melding.value = f"Velkommen, {bruker['navn']}!"
            melding.color = "green"
        else:
            melding.value = "Feil brukernavn eller passord."

        page.update()

    page.add(
        ft.Column(
            [
                ft.Text(
                    "OneDevOS",
                    size=32,
                    weight=ft.FontWeight.BOLD
                ),
                ft.Text("Logg inn på din bruker", size=18),
                brukernavn,
                passord,
                ft.Button(
                    "Logg inn",
                    width=300,
                    on_click=logg_inn
                ),
                melding,
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
        )
    )


if __name__ == "__main__":
    ft.run(main)
