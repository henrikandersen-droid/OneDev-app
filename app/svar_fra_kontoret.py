"""F22: Montøren ser svar fra kontoret i appen, f.eks. «Ny tid er booket»."""
import sys
from pathlib import Path

import flet as ft

# Gjør backend/ tilgjengelig når appen startes fra app-mappen (samme som job_service.py).
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend import database as db

# Ola (fra testdataene). Byttes ut når vi får innlogging.
STANDARD_MONTOR_ID = 1


def svar_kort(svar, registrering) -> ft.Container:
    """Ett svar: kunden, teksten fra kontoret og når det ble sendt."""
    kunde = registrering.jobb.kunde.navn
    tid = db.lokal_tid(svar.tidspunkt).strftime("%d.%m kl. %H:%M")
    return ft.Container(
        content=ft.Column(
            [
                ft.Text(kunde, size=14, color="#777777"),
                ft.Text(svar.tekst, size=18, weight=ft.FontWeight.BOLD),
                ft.Text(tid, size=13, color="#777777"),
            ],
            spacing=4,
        ),
        bgcolor="white",
        padding=16,
        border_radius=16,
    )


def bygg_svar_fra_kontoret(bruker_id: int = STANDARD_MONTOR_ID) -> ft.Column:
    """Siden «Hendelser»: alle svar fra kontoret til montøren, nyeste først."""
    db.opprett_database()
    alle_svar = db.hent_svar_til_montor(bruker_id)

    innhold = [ft.Text("Svar fra kontoret", size=26, weight=ft.FontWeight.BOLD)]
    if not alle_svar:
        innhold.append(ft.Text("Ingen svar fra kontoret ennå.", size=16, color="#777777"))
    else:
        innhold += [svar_kort(svar, reg) for svar, reg in alle_svar]

    return ft.Column(innhold, spacing=12, scroll=ft.ScrollMode.AUTO)


def main(page: ft.Page):
    page.title = "F22 – Svar fra kontoret"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F4F4"
    page.padding = 20
    page.add(bygg_svar_fra_kontoret())


if __name__ == "__main__":
    ft.run(main)
