"""F7 Tale eller tekst på «Hva skjedde?».
Håndverkeren kan holde inne den røde knappen for å spille inn en
talemelding (som i prototypen), eller trykke «Skriv» for å skrive
hva som skjedde. Begge deler er valgfritt.

Talemeldingen spilles inn med flet-audio-recorder og lagres som en
lydfil lokalt (gjøres ikke om til tekst, og sendes ikke noe sted).
"""

import tempfile
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import flet as ft

from hjem import MORK

try:
    import flet_audio_recorder as far
except ImportError:  # appen skal virke selv om pakken mangler
    far = None

ROD = "#DC2626"
MIN_SEKUNDER = 0.7  # kortere enn dette regnes som et feiltrykk
TALEMAPPE = Path(tempfile.gettempdir()) / "onedev_tale"


@dataclass
class Notat:
    tekst: str = ""
    talemelding: str | None = None  # filsti (eller nettleser-lenke på web)
    sekunder: float = 0.0

    def er_tomt(self) -> bool:
        return not self.tekst.strip() and self.talemelding is None


def varighet_tekst(sekunder: float) -> str:
    """7.4 -> '0:07'"""
    s = round(sekunder)
    return f"{s // 60}:{s % 60:02d}"


def ny_lydfil(naa: datetime | None = None) -> str:
    TALEMAPPE.mkdir(parents=True, exist_ok=True)
    return str(TALEMAPPE / f"tale_{(naa or datetime.now()):%Y%m%d_%H%M%S}.wav")


def tale_tilgjengelig() -> bool:
    return far is not None


# ---------- utseende ----------

def skriv_knapp(aktiv: bool, on_click) -> ft.Container:
    farge = MORK
    return ft.Container(
        content=ft.Column(
            [ft.Icon(ft.Icons.EDIT_OUTLINED, color=farge, size=28),
             ft.Text("Skriv", size=14, weight=ft.FontWeight.W_600, color=farge)],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor="#FFF4E0" if aktiv else "white",
        width=96,
        height=96,
        border_radius=18,
        on_click=on_click,
    )


def mikrofon_innhold(lytter: bool, tilgjengelig: bool = True) -> ft.Row:
    if not tilgjengelig:
        tittel, under = "Tale er ikke tilgjengelig", "Bruk «Skriv» i stedet"
    elif lytter:
        tittel, under = "Lytter …", "Slipp når du er ferdig"
    else:
        tittel, under = "Hold inne for å snakke", "Spill inn en talemelding"
    return ft.Row(
        [
            ft.Container(
                content=ft.Icon(ft.Icons.MIC, color=ROD, size=28),
                bgcolor="white", width=56, height=56, border_radius=28,
                alignment=ft.Alignment.CENTER,
            ),
            ft.Column(
                [ft.Text(tittel, size=17, weight=ft.FontWeight.BOLD, color="white"),
                 ft.Text(under, size=13, color="#FFD5D5")],
                spacing=0, expand=True,
                alignment=ft.MainAxisAlignment.CENTER,
            ),
            ft.Icon(ft.Icons.GRAPHIC_EQ, color="white", size=30, visible=lytter),
        ],
        spacing=14,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )


def talemelding_rad(notat: Notat, on_fjern) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.MIC, color=ROD),
                ft.Text(f"Talemelding · {varighet_tekst(notat.sekunder)}",
                        size=15, weight=ft.FontWeight.W_600, expand=True),
                ft.IconButton(ft.Icons.CLOSE, tooltip="Slett talemeldingen",
                              on_click=lambda e: on_fjern()),
            ],
        ),
        bgcolor="white",
        padding=ft.Padding.only(left=16, right=4, top=4, bottom=4),
        border_radius=18,
    )


# ---------- logikk ----------

def bygg_notat(notat: Notat, on_endret=None,
               foran: ft.Control | None = None) -> ft.Column:
    """Skriv-knapp, mikrofonknapp og eventuell talemelding. `notat` oppdateres direkte.
    `foran` legges først i samme rad (brukes til Bilde-knappen)."""
    seksjon = ft.Column(spacing=10,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    tilstand = {"skriver": bool(notat.tekst), "lytter": False, "start": 0.0,
                "opptaker": None}
    melding = ft.Text("", size=14, color="#B42318", visible=False)

    def tekst_endret(e):
        notat.tekst = e.control.value or ""
        if on_endret:
            on_endret(notat)

    tekstfelt = ft.TextField(
        label="Skriv hva som skjedde (valgfritt)",
        value=notat.tekst,
        multiline=True,
        min_lines=2,
        max_lines=5,
        bgcolor="white",
        on_change=tekst_endret,
    )

    mikrofon = ft.Container(
        content=mikrofon_innhold(False, tale_tilgjengelig()),
        bgcolor=ROD if tale_tilgjengelig() else "#BDBDBD",
        height=96,
        border_radius=18,
        padding=ft.Padding.symmetric(horizontal=20),
        alignment=ft.Alignment.CENTER_LEFT,
        expand=True,
    )

    def vis_melding(tekst: str):
        melding.value = tekst
        melding.visible = bool(tekst)

    def tegn():
        rad = [*([foran] if foran is not None else []),
               skriv_knapp(tilstand["skriver"], bytt_skriv),
               ft.GestureDetector(content=mikrofon, expand=True,
                                  mouse_cursor=ft.MouseCursor.CLICK,
                                  on_long_press_start=start_opptak,
                                  on_long_press_end=stopp_opptak)]
        seksjon.controls = [
            ft.Row(rad, spacing=10),
            *([talemelding_rad(notat, fjern_tale)] if notat.talemelding else []),
            *([tekstfelt] if tilstand["skriver"] else []),
            melding,
        ]

    def oppdater():
        tegn()
        seksjon.update()
        if on_endret:
            on_endret(notat)

    def bytt_skriv(e):
        tilstand["skriver"] = not tilstand["skriver"]
        oppdater()

    def fjern_tale():
        notat.talemelding, notat.sekunder = None, 0.0
        oppdater()

    async def start_opptak(e):
        if not tale_tilgjengelig() or tilstand["lytter"]:
            return
        if tilstand["opptaker"] is None:
            tilstand["opptaker"] = far.AudioRecorder()
        opptaker = tilstand["opptaker"]
        if not await opptaker.has_permission():
            vis_melding("Appen fikk ikke tilgang til mikrofonen.")
            oppdater()
            return
        web = seksjon.page.web
        startet = await opptaker.start_recording(None if web else ny_lydfil())
        if not startet:
            vis_melding("Klarte ikke å starte opptaket.")
            oppdater()
            return
        tilstand["lytter"], tilstand["start"] = True, time.monotonic()
        vis_melding("")
        mikrofon.content = mikrofon_innhold(True)
        oppdater()

    async def stopp_opptak(e):
        if not tilstand["lytter"]:
            return
        tilstand["lytter"] = False
        sekunder = time.monotonic() - tilstand["start"]
        sti = await tilstand["opptaker"].stop_recording()
        mikrofon.content = mikrofon_innhold(False)
        if sekunder < MIN_SEKUNDER or not sti:
            vis_melding("Hold knappen inne mens du snakker.")
        else:
            notat.talemelding, notat.sekunder = sti, sekunder
        oppdater()

    tegn()
    return seksjon
