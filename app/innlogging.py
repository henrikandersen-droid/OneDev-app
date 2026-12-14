import sys
from pathlib import Path

import flet as ft

sys.path.append(str(Path(__file__).resolve().parent.parent))   # NY: så backend/ finnes
from backend import database as db   # ENDRET: brukerne hentes fra app-databasen


# NY: husker hvem som er logget inn, og hvilken app som skal starte etterpå
_okt = {"bruker": None, "app": None}

# Testbrukere fra seed.py, så man slipper å skrive inn brukernavn og passord.
# Sett TESTBRUKERE = [] før appen tas i bruk på ordentlig.
TESTBRUKERE = [("Ola", "ola"), ("Tor", "tor"), ("Lise", "lise")]
TESTPASSORD = "1234"


def testknapper(brukernavn: ft.TextField, passord: ft.TextField, logg_inn) -> ft.Column:
    """Knapper som fyller inn en testbruker og logger inn med en gang."""
    def velg(navn: str):
        brukernavn.value = navn
        passord.value = TESTPASSORD
        logg_inn(None)

    return ft.Column(
        [
            ft.Text("Logg inn som testbruker", size=14, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
            ft.Row(
                [ft.OutlinedButton(tekst, width=92, on_click=lambda e, b=bruker: velg(b))
                 for tekst, bruker in TESTBRUKERE],
                alignment=ft.MainAxisAlignment.CENTER,
                spacing=12,
            ),
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        visible=bool(TESTBRUKERE),
    )


def innlogget_bruker_id() -> int:            # NY: brukes av job_service.py
    bruker = _okt["bruker"]
    return bruker.id if bruker else 1


def innlogget_fornavn() -> str:              # NY: brukes av main.py (Hjem)
    bruker = _okt["bruker"]
    return bruker.navn.split()[0] if bruker else "Ola"


def main(page: ft.Page):
    page.controls.clear()                    # NY: tom side (viktig ved logg ut)
    _okt["bruker"] = None                    # NY
    page.title = "OneDevOS - Logg inn"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F4F4"
    page.padding = 30
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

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

    melding = ft.Text(color="#B42318")  # F37: feilmelding i mørkere rød, 6:1

    def logg_inn(e):
        bruker = db.logg_inn(                # ENDRET: var bruker_service.logg_inn
            brukernavn.value.strip(),
            passord.value or ""
        )

        if bruker and _okt["app"]:           # NY: start appen som denne brukeren
            _okt["bruker"] = bruker
            page.controls.clear()
            page.horizontal_alignment = ft.CrossAxisAlignment.START
            _okt["app"](page)
            return

        if bruker:
            melding.value = f"Velkommen, {bruker.navn}!"   # ENDRET: bruker.navn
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
                testknapper(brukernavn, passord, logg_inn),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=20,
        )
    )


def logg_ut(page: ft.Page):                  # NY: brukes av profil.py
    main(page)
    page.show_dialog(ft.SnackBar(ft.Text("Du er logget ut.")))


def med_innlogging(app_main):                # NY: brukes av main.py
    def start(page: ft.Page):
        _okt["app"] = app_main
        main(page)
    return start


if __name__ == "__main__":
    ft.run(main)