"""Profil-siden: hvem som er logget inn, og valg for Mine data, Innstillinger,
Varsler og Logg ut. «Mine data» åpner en side med opplysningene om brukeren.

Opplysningene hentes fra databasen (backend/).
"""

import sys
from pathlib import Path

import flet as ft

from hanske import er_pa, maal, sett_pa, tilbake_knapp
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
                    content=ft.Icon(ikon, color=ikon_farge, size=maal().knapp_ikon - 4),
                    width=48,
                    height=48,
                    bgcolor=ikon_bakgrunn,
                    border_radius=10,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(tekster, spacing=2, expand=True,
                          alignment=ft.MainAxisAlignment.CENTER),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color="#767676") if pil else ft.Container(),  # F37: pil-ikon, kontrast 4:1 (krav 3:1)
            ],
            spacing=14,
        ),
        bgcolor="white",
        padding=16,
        border_radius=18,
        # F35: hele kortet er en stor knapp, lett å treffe med hansker
        min_height=maal().trykk_min + 16,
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


def hanskemodus_kort(on_endret) -> ft.Container:
    """F35: Bryter for «Hanskemodus» (store knapper). Hele kortet kan trykkes på."""
    m = maal()

    def bytt(e=None):
        sett_pa(not er_pa())
        on_endret()

    bryter = ft.Switch(value=er_pa(), active_color=ORANSJE,
                       on_change=lambda e: bytt(),
                       scale=1.3 if er_pa() else 1.0)

    return ft.Container(
        content=ft.Row(
            [
                ft.Container(
                    content=ft.Icon(ft.Icons.BACK_HAND_OUTLINED, color=MORK,
                                    size=m.knapp_ikon - 4),
                    width=48,
                    height=48,
                    bgcolor=GRA_BAKGRUNN,
                    border_radius=10,
                    alignment=ft.Alignment.CENTER,
                ),
                ft.Column(
                    [
                        ft.Text("Hanskemodus", size=17, color=MORK,
                                weight=ft.FontWeight.W_600),
                        ft.Text("Store knapper for hansker",
                                size=14, color=GRA_TEKST),
                    ],
                    spacing=2,
                    expand=True,
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                bryter,
            ],
            spacing=14,
        ),
        bgcolor="white",
        padding=16,
        border_radius=18,
        min_height=m.trykk_min + 16,
        on_click=bytt,
    )


# --- Sidene ------------------------------------------------------------------

def melding(e, tekst: str):
    """Viser en kort melding nederst på skjermen."""
    e.page.show_dialog(ft.SnackBar(ft.Text(tekst)))


def profil_side(profil: dict, on_mine_data, on_tidsbruk=None,
                on_innstillinger=None, on_hanskemodus=lambda: None) -> ft.Column:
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
            hanskemodus_kort(on_hanskemodus),
            valg_kort(ft.Icons.SETTINGS_OUTLINED, "Innstillinger",
                      on_innstillinger or (lambda e: melding(e, "Innstillinger kommer senere."))),  # F44
            valg_kort(ft.Icons.NOTIFICATIONS_NONE, "Varsler",
                      lambda e: melding(e, "Varsler kommer senere.")),
            valg_kort(ft.Icons.LOGOUT, "Logg ut",
                      lambda e: logg_ut(e.page),
                      ikon_farge=ROD, tekst_farge=ROD, pil=False),
        ],
        spacing=12,
        # F35: med store knapper kan siden bli høyere enn skjermen
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )


def mine_data_side(profil: dict, on_tilbake) -> ft.Column:
    """Mine data – Profil: opplysningene som er lagret om brukeren."""
    return ft.Column(
        [
            tilbake_knapp(on_tilbake),
            ft.Text("Profil", size=30, weight=ft.FontWeight.BOLD),
            ft.Text("Lagres så lenge du er ansatt", size=15, color=GRA_TEKST),
            info_kort("Navn", profil["navn"]),
            info_kort("Telefon", profil["telefon"]),
            info_kort("Rolle", profil["rolle"]),
            info_kort("Firma", profil["firma"]),
        ],
        spacing=10,
    )


def bygg_profil(bruker_id: int | None = None,
                on_hanskemodus=None) -> ft.Container:
    """
    Hele Profil-delen. Bytter selv mellom Profil, Mine data og profilopplysningene,
    så main.py bare trenger å vise den.

    on_hanskemodus: kalles når hanskemodus slås av/på, så main.py kan
    tegne hele appen (også menyen) på nytt med de nye knappestørrelsene.
    """
    bruker_id = bruker_id or innlogget_bruker_id()   # den som er logget inn (F14)
    profil = hent_profil(bruker_id)
    side = ft.Container(expand=True)

    def hanskemodus_endret():
        if on_hanskemodus:
            on_hanskemodus()
        else:
            vis_profil(True)

    def vis_profil(e=None):
        side.content = profil_side(profil, on_mine_data=vis_mine_data,
                                   on_tidsbruk=vis_tidsbruk,  # F34
                                   on_innstillinger=vis_innstillinger,  # F44
                                   on_hanskemodus=hanskemodus_endret)  # F35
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