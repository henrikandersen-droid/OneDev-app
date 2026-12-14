"""Profil-siden: hvem som er logget inn, og valg for Mine data, Innstillinger,
Varsler og Logg ut. «Mine data» åpner en side med opplysningene om brukeren.

Opplysningene hentes fra databasen (backend/).
"""

import sys
from pathlib import Path

import flet as ft

from hjem import MORK, ORANSJE

# Gjør backend/ tilgjengelig når siden startes fra app-mappen.
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402
from innlogging import innlogget_bruker_id, logg_ut  # noqa: E402
from mine_data import bygg_mine_data  # noqa: E402
from tidsbruk import bygg_tidsbruk  # noqa: E402  F34: Tidsbruk-siden
from innstillinger import bygg_innstillinger  # noqa: E402  F44: Innstillinger-siden

GRA_TEKST = "#666666"  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
ROD = "#D92D20"
BLA = "#2F6FED"
BLA_BAKGRUNN = "#E6EEFF"
GRA_BAKGRUNN = "#F1F1F1"

ROLLENAVN = {"montor": "Montør", "kontor": "Kontor", "sjef": "Sjef"}


def initialer(navn: str) -> str:
    """«Ola Hansen» → «OH»"""
    deler = navn.split()
    return "".join(d[0] for d in deler[:2]).upper()


def hent_profil(bruker_id: int) -> dict:
    """Henter navn, telefon, rolle og firma fra databasen."""
    bruker = db.hent_bruker_med_firma(bruker_id)
    if bruker is None:
        return {"navn": "Ukjent bruker", "telefon": "", "rolle": "", "firma": ""}
    return {
        "navn": bruker.navn,
        "telefon": bruker.telefon or "",
        "rolle": ROLLENAVN.get(bruker.rolle.value, bruker.rolle.value),
        "firma": bruker.firma.navn if bruker.firma else "",
    }


# --- Byggeklosser ------------------------------------------------------------

def avatar(navn: str) -> ft.Container:
    """Rund, oransje sirkel med initialene."""
    return ft.Container(
        content=ft.Text(initialer(navn), size=26, color=MORK,  # F37: hvit på oransje hadde 2:1, mørk tekst gir 5.3:1
                        weight=ft.FontWeight.BOLD),
        width=72,
        height=72,
        shape=ft.BoxShape.CIRCLE,
        alignment=ft.Alignment.CENTER,
        gradient=ft.LinearGradient(
            begin=ft.Alignment.TOP_CENTER,
            end=ft.Alignment.BOTTOM_CENTER,
            colors=[ORANSJE, "#EA6A10"],
        ),
    )


def valg_kort(ikon, tittel: str, on_click, undertekst: str | None = None,
              ikon_farge=MORK, ikon_bakgrunn=GRA_BAKGRUNN,
              tekst_farge=MORK, pil: bool = True) -> ft.Container:
    """Et hvitt kort med ikon, tekst og pil til høyre."""
    tekster = [ft.Text(tittel, size=17, color=tekst_farge, weight=ft.FontWeight.W_600)]
    if undertekst:
        tekster.append(ft.Text(undertekst, size=14, color=GRA_TEKST))

    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Icon(ikon, color=ikon_farge, size=22),
                    width=40,
                    height=40,
                    bgcolor=ikon_bakgrunn,
                    border_radius=10,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(tekster, spacing=2, expand=True),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color="#767676") if pil else ft.Container(),  # F37: pil-ikon, kontrast 4:1 (krav 3:1)
            ],
            spacing=14,
        ),
        bgcolor="white",
        padding=16,
        border_radius=18,
        on_click=on_click,
    )


def info_kort(etikett: str, verdi: str) -> ft.Container:
    """Et hvitt kort med liten overskrift og verdi (brukes på Mine data)."""
    return ft.Container(
        content=ft.Column(
            [
                ft.Text(etikett.upper(), size=14, color=GRA_TEKST, weight=ft.FontWeight.W_600),  # F37: minst 14 px tekst
                ft.Text(verdi, size=18, weight=ft.FontWeight.W_600),
            ],
            spacing=2,
        ),
        bgcolor="white",
        padding=ft.Padding.symmetric(horizontal=16, vertical=12),
        border_radius=16,
    )


# --- Sidene ------------------------------------------------------------------

def melding(e, tekst: str):
    """Viser en kort melding nederst på skjermen."""
    e.page.show_dialog(ft.SnackBar(ft.Text(tekst)))


def profil_side(profil: dict, on_mine_data, on_tidsbruk=None,
                on_innstillinger=None) -> ft.Column:
    """Profil med navn, rolle, firma og valgene under."""
    undertekst = " · ".join(d for d in (profil["rolle"], profil["firma"]) if d)

    return ft.Column(
        [
            ft.Row(
                [
                    avatar(profil["navn"]),
                    ft.Column(
                        [
                            ft.Text(profil["navn"], size=26, weight=ft.FontWeight.BOLD),
                            ft.Text(undertekst, size=15, color=GRA_TEKST),
                        ],
                        spacing=2,
                        expand=True,
                    ),
                ],
                spacing=16,
            ),
            ft.Container(height=6),
            valg_kort(ft.Icons.VERIFIED_USER_OUTLINED, "Mine data", on_mine_data,
                      undertekst="Se hva som lagres om deg",
                      ikon_farge=BLA, ikon_bakgrunn=BLA_BAKGRUNN),
            # F34: se hvor lang tid registreringene tar, denne uka mot forrige
            *([valg_kort(ft.Icons.TIMER_OUTLINED, "Tidsbruk", on_tidsbruk,
                         undertekst="Hvor lang tid registreringene tar")]
              if on_tidsbruk else []),
            valg_kort(ft.Icons.SETTINGS_OUTLINED, "Innstillinger",
                      on_innstillinger or (lambda e: melding(e, "Innstillinger kommer senere."))),  # F44
            valg_kort(ft.Icons.NOTIFICATIONS_NONE, "Varsler",
                      lambda e: melding(e, "Varsler kommer senere.")),
            valg_kort(ft.Icons.LOGOUT, "Logg ut",
                      lambda e: logg_ut(e.page),
                      ikon_farge=ROD, tekst_farge=ROD, pil=False),
        ],
        spacing=12,
    )


def mine_data_side(profil: dict, on_tilbake) -> ft.Column:
    """Mine data – Profil: opplysningene som er lagret om brukeren."""
    return ft.Column(
        [
            ft.TextButton("Tilbake", icon=ft.Icons.ARROW_BACK, on_click=on_tilbake),
            ft.Text("Profil", size=30, weight=ft.FontWeight.BOLD),
            ft.Text("Lagres så lenge du er ansatt", size=15, color=GRA_TEKST),
            info_kort("Navn", profil["navn"]),
            info_kort("Telefon", profil["telefon"]),
            info_kort("Rolle", profil["rolle"]),
            info_kort("Firma", profil["firma"]),
        ],
        spacing=10,
    )


def bygg_profil(bruker_id: int | None = None) -> ft.Container:
    """
    Hele Profil-delen. Bytter selv mellom Profil, Mine data og profilopplysningene,
    så main.py bare trenger å vise den.
    """
    bruker_id = bruker_id or innlogget_bruker_id()   # den som er logget inn (F14)
    profil = hent_profil(bruker_id)
    side = ft.Container(expand=True)

    def vis_profil(e=None):
        side.content = profil_side(profil, on_mine_data=vis_mine_data,
                                   on_tidsbruk=vis_tidsbruk,  # F34
                                   on_innstillinger=vis_innstillinger)  # F44
        if e:
            side.update()

    def vis_mine_data(e):
        side.content = bygg_mine_data(
            e.page, bruker_id,
            on_tilbake=lambda: vis_profil(True),
            on_profil=vis_opplysninger,
        )
        side.update()

    # F34: Tidsbruk-siden. «Tilbake» går til Profil.
    def vis_tidsbruk(e):
        side.content = bygg_tidsbruk(bruker_id, on_tilbake=lambda: vis_profil(True))
        side.update()

    # F44: Innstillinger-siden. «Tilbake» går til Profil.
    def vis_innstillinger(e):
        side.content = bygg_innstillinger(on_tilbake=lambda: vis_profil(True))
        side.update()

    def vis_opplysninger():
        side.content = mine_data_side(profil, on_tilbake=vis_mine_data)
        side.update()

    vis_profil()
    return side