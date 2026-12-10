"""F16 Mine data, oversikten over alt Tommeltrykk lagrer om montøren.

Laget etter Figma-skjermen «Mine data». Viser hva som lagres, hvorfor og hvor lenge,
og gir montøren mulighet til å se, laste ned og be om sletting av dataene sine.

* Profil og Jobbregistreringer hentes fra databasen (backend/).
* Posisjon bruker Posisjonslager og skjermene fra F15 (posisjonsdeling.py).
* Bilder og talemeldinger lagres ikke ennå, så de viser 0.
"""

import sys
from pathlib import Path

import flet as ft

from hanske import maal, tilbake_knapp

sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402
from posisjon import Posisjonslager  # noqa: E402
from posisjonsdeling import (  # noqa: E402
    posisjon_kort, posisjon_skjerm, sist_slettet_boks, slettefrist_rad,
)

TEKST = "#111827"
GRA = "#6B7280"
ROD = "#C0392B"
MERKE_BAKGRUNN = "#F3F4F6"


# --- Byggeklosser ------------------------------------------------------------

def ikon_boks(ikon, farge: str, bakgrunn: str) -> ft.Container:
    return ft.Container(
        content=ft.Icon(ikon, color=farge, size=22),
        width=44, height=44, bgcolor=bakgrunn, border_radius=12,
        alignment=ft.Alignment.CENTER,
    )


def merke(antall: int) -> ft.Container:
    """Den lille grå boksen med tallet ved siden av overskriften."""
    return ft.Container(
        content=ft.Text(str(antall), size=13, color=GRA, weight=ft.FontWeight.BOLD),
        bgcolor=MERKE_BAKGRUNN, border_radius=8,
        padding=ft.Padding.symmetric(horizontal=8, vertical=2),
    )


def data_kort(ikon, farge, bakgrunn, tittel: str, tekst: str, liten_tekst: str,
              on_click, antall: int | None = None) -> ft.Container:
    """Et kort på «Mine data»: ikon, tittel (+ antall), forklaring og pil."""
    overskrift = [ft.Text(tittel, size=17, weight=ft.FontWeight.BOLD, color=TEKST)]
    if antall is not None:
        overskrift.append(merke(antall))

    return ft.Container(
        content=ft.Row(
            [
                ikon_boks(ikon, farge, bakgrunn),
                ft.Column(
                    [
                        ft.Row(overskrift, spacing=8),
                        ft.Text(tekst, size=15, color=GRA),
                        ft.Text(liten_tekst, size=13, color="#9CA3AF"),
                    ],
                    spacing=2, expand=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color="#BBBBBB"),
            ],
            spacing=14,
        ),
        bgcolor="white", padding=16, border_radius=18, on_click=on_click,
        min_height=maal().trykk_min + 16,   # F35: lett å treffe med hansker
    )


def lenke_kort(tittel: str, on_click) -> ft.Container:
    """Enkle kort nederst: Slettefrister, Hvem har sett dataene dine osv."""
    return ft.Container(
        content=ft.Row(
            [
                ft.Text(tittel, size=16, weight=ft.FontWeight.W_600, color=TEKST, expand=True),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color="#BBBBBB"),
            ]
        ),
        bgcolor="white", padding=ft.Padding.symmetric(horizontal=16, vertical=18),
        border_radius=16, on_click=on_click,
        min_height=maal().trykk_min,        # F35
    )


def frist_rad(tittel: str, frist: str) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                ft.Text(tittel, size=16, weight=ft.FontWeight.BOLD, color=TEKST, expand=True),
                ft.Text(frist, size=14, color=GRA),
            ]
        ),
        bgcolor="white", padding=16, border_radius=16,
    )


def melding(page: ft.Page, tekst: str):
    page.show_dialog(ft.SnackBar(ft.Text(tekst)))


# --- Hele Mine data-delen ----------------------------------------------------

def bygg_mine_data(page: ft.Page, bruker_id: int, on_tilbake, on_profil) -> ft.Container:
    """
    Mine data med undersidene Posisjon og Slettefrister.
    on_tilbake: går tilbake til Profil.  on_profil: åpner profilopplysningene.
    """
    lager = Posisjonslager()
    lager.slett_gamle()                       # automatisk sletting etter 30 dager
    side = ft.Container(expand=True)

    def vis(innhold):
        side.content = innhold
        page.update()

    # -- undersider --
    def vis_posisjon():
        vis(posisjon_skjerm(page, lager, on_tilbake=vis_oversikt))

    def vis_slettefrister(e=None):
        vis(ft.Column(
            [
                tilbake_knapp(lambda e: vis_oversikt()),
                ft.Text("Slettefrister", size=30, weight=ft.FontWeight.BOLD, color=TEKST),
                ft.Text("Så lenge lagres dataene dine.", size=15, color=GRA),
                frist_rad("Profil", "Så lenge du er ansatt"),
                frist_rad("Jobbregistreringer", "5 år"),
                slettefrist_rad(),
                frist_rad("Bilder", "90 dager"),
                frist_rad("Talemeldinger", "Rett etter omgjøring"),
                sist_slettet_boks(lager),
            ],
            spacing=10, scroll=ft.ScrollMode.AUTO, expand=True,
        ))

    def be_om_sletting(e):
        def send(e):
            page.pop_dialog()
            melding(page, "Forespørselen er sendt til kontoret.")

        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Be om sletting?"),
            content=ft.Text("Kontoret får beskjed om at du vil ha dataene dine slettet. "
                            "Noe må likevel lagres så lenge du er ansatt."),
            actions=[
                ft.TextButton("Avbryt", on_click=lambda e: page.pop_dialog()),
                ft.TextButton("Send", on_click=send),
            ],
        ))

    def kommer_senere(tekst):
        return lambda e: melding(page, f"{tekst} kommer senere.")

    # -- oversikten --
    def vis_oversikt(e=None):
        registreringer = db.tell_registreringer(bruker_id)

        vis(ft.Column(
            [
                tilbake_knapp(lambda e: on_tilbake()),
                ft.Text("Mine data", size=30, weight=ft.FontWeight.BOLD, color=TEKST),
                ft.Text("Alt Tommeltrykk lagrer om deg – hvorfor og hvor lenge.",
                        size=15, color=GRA),
                data_kort(ft.Icons.PERSON_OUTLINE, "#2F6FED", "#E6EEFF",
                          "Profil", "Navn, telefon, rolle og firma",
                          "Så lenge du er ansatt · synlig for kontoret",
                          on_click=lambda e: on_profil()),
                data_kort(ft.Icons.ASSIGNMENT_OUTLINED, "#D97706", "#FDF0DC",
                          "Jobbregistreringer", "Hva skjedde, hva skjer videre, tidspunkt",
                          "Lagres i 5 år · synlig for kontoret",
                          on_click=kommer_senere("Listen over registreringer"),
                          antall=registreringer),
                posisjon_kort(lager, on_click=vis_posisjon),
                data_kort(ft.Icons.PHOTO_CAMERA_OUTLINED, "#7C3AED", "#EDE7FB",
                          "Bilder", "Bilder av utført arbeid", "Slettes etter 90 dager",
                          on_click=kommer_senere("Bilder"), antall=0),
                data_kort(ft.Icons.MIC_NONE, "#DC2626", "#FBE4E4",
                          "Talemeldinger", "Slettes rett etter omgjøring til tekst",
                          "0 lagrede lydfiler",
                          on_click=kommer_senere("Talemeldinger"), antall=0),
                ft.Container(
                    content=ft.Row(
                        [ft.Icon(ft.Icons.DOWNLOAD, color="white"),
                         ft.Text("Last ned mine data", size=17, color="white",
                                 weight=ft.FontWeight.BOLD)],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    bgcolor=TEKST, height=maal().hovedknapp, border_radius=16,
                    on_click=kommer_senere("Nedlasting"),
                ),
                ft.TextButton(
                    content=ft.Text("Be om sletting av mine data", color=ROD,
                                    weight=ft.FontWeight.W_600),
                    height=maal().trykk_min,        # F35
                    on_click=be_om_sletting,
                ),
                lenke_kort("Slettefrister", vis_slettefrister),
                lenke_kort("Hvem har sett dataene dine", kommer_senere("Tilgangsloggen")),
                lenke_kort("Dette ser kontoret om deg", kommer_senere("Denne siden")),
            ],
            spacing=12, scroll=ft.ScrollMode.AUTO, expand=True,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
        ))

    vis_oversikt()
    return side