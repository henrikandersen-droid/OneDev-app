"""F13 Legge til bilde.
En «Bilde»-knapp som lar håndverkeren velge ett eller flere bilder
(f.eks. av skaden eller det ferdige arbeidet) og se dem som små
forhåndsvisninger før registreringen sendes.

Bildene lagres foreløpig bare i minnet (filsti), ikke sendt noe sted.
Kan kjøres alene for testing:  python app/bilde.py
"""

from dataclasses import dataclass
from pathlib import Path

import flet as ft

from hjem import BAKGRUNN, MORK, ORANSJE

TILLATTE_ENDELSER = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
MAKS_STORRELSE_MB = 10
MAKS_ANTALL = 5


@dataclass
class Bilde:
    navn: str
    sti: str
    storrelse: int  # bytes


def sjekk_bilde(navn: str, storrelse: int) -> str | None:
    """Returnerer en feilmelding hvis bildet ikke kan brukes, ellers None."""
    if Path(navn).suffix.lower() not in TILLATTE_ENDELSER:
        return f"{navn}: bare bilder (jpg, png, heic, webp) kan legges til"
    if storrelse > MAKS_STORRELSE_MB * 1024 * 1024:
        return f"{navn}: bildet er større enn {MAKS_STORRELSE_MB} MB"
    return None


def legg_til_bilder(bilder: list[Bilde], nye: list[Bilde]) -> list[str]:
    """Legger gyldige bilder til i listen og returnerer feilmeldinger for resten."""
    feil = []
    for bilde in nye:
        melding = sjekk_bilde(bilde.navn, bilde.storrelse)
        if melding:
            feil.append(melding)
        elif any(b.sti == bilde.sti for b in bilder):
            continue  # samme bilde er valgt fra før
        elif len(bilder) >= MAKS_ANTALL:
            feil.append(f"Du kan legge til maks {MAKS_ANTALL} bilder")
            break
        else:
            bilder.append(bilde)
    return feil


def bilde_knapp(antall: int, on_click) -> ft.Container:
    """Den hvite «Bilde»-knappen fra prototypen, med antall valgte bilder."""
    ikon = ft.Icon(ft.Icons.PHOTO_CAMERA_OUTLINED, color=MORK, size=28)
    if antall:
        ikon = ft.Stack(
            [
                ikon,
                ft.Container(
                    content=ft.Text(str(antall), size=11, color=MORK,
                                    weight=ft.FontWeight.BOLD),
                    bgcolor=ORANSJE, width=18, height=18, border_radius=9,
                    alignment=ft.Alignment.CENTER, right=-8, top=-6,
                ),
            ],
            width=34, height=30,
        )
    return ft.Container(
        content=ft.Column(
            [ikon, ft.Text("Bilde", size=14, weight=ft.FontWeight.W_600, color=MORK)],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor="white",
        width=96,
        height=96,
        border_radius=18,
        on_click=on_click,
    )


def forhandsvisning(bilde: Bilde, on_fjern) -> ft.Stack:
    """Et lite bilde med et kryss for å fjerne det."""
    return ft.Stack(
        [
            ft.Image(src=bilde.sti, width=72, height=72, fit=ft.BoxFit.COVER,
                     border_radius=12),
            ft.Container(
                content=ft.Icon(ft.Icons.CLOSE, size=14, color="white"),
                bgcolor=MORK, width=22, height=22, border_radius=11,
                alignment=ft.Alignment.CENTER, right=0, top=0,
                on_click=lambda e: on_fjern(bilde),
                tooltip=f"Fjern {bilde.navn}",
            ),
        ],
        width=72,
        height=72,
    )


def bygg_bilder(bilder: list[Bilde], on_endret=None) -> ft.Column:
    """Bilde-knapp + forhåndsvisninger. `bilder` oppdateres direkte."""
    seksjon = ft.Column(spacing=10)
    feilmelding = ft.Text("", size=14, color="#B42318", visible=False)

    def tegn():
        seksjon.controls = [
            ft.Row([bilde_knapp(len(bilder), velg),
                    *[forhandsvisning(b, fjern) for b in bilder]],
                   spacing=10, wrap=True),
            feilmelding,
        ]

    def oppdater():
        tegn()
        seksjon.update()
        if on_endret:
            on_endret(bilder)

    def fjern(bilde: Bilde):
        bilder.remove(bilde)
        feilmelding.visible = False
        oppdater()

    async def velg(e):
        filer = await ft.FilePicker().pick_files(
            dialog_title="Velg bilde",
            file_type=ft.FilePickerFileType.IMAGE,
            allow_multiple=True,
        )
        if not filer:
            return  # brukeren avbrøt
        nye = [Bilde(f.name, f.path, f.size) for f in filer if f.path]
        feil = legg_til_bilder(bilder, nye)
        feilmelding.value = "\n".join(feil)
        feilmelding.visible = bool(feil)
        oppdater()

    tegn()
    return seksjon


# Gjør at filen kan kjøres alene for testing
def main(page: ft.Page):
    page.title = "OneDev Felt – Legg til bilde"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BAKGRUNN
    page.padding = 20

    bilder: list[Bilde] = []
    page.add(
        ft.Text("Legg til bilde", size=30, weight=ft.FontWeight.BOLD),
        ft.Text("Ta med bilde av skaden eller det ferdige arbeidet.",
                size=16, color="#777777"),
        bygg_bilder(bilder, on_endret=lambda b: print(f"{len(b)} bilde(r) valgt")),
    )


if __name__ == "__main__":
    ft.run(main)
