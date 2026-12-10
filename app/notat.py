"""F7 Tale eller tekst på «Hva skjedde?».
Håndverkeren kan trykke på den røde knappen for å snakke, eller trykke
«Skriv» for å skrive hva som skjedde. Begge deler er valgfritt.

Tale bruker samme metode som F11 (taleregistrering.py): tekstfeltet åpnes,
og man trykker på mikrofonen på mobiltastaturet. Telefonen gjør talen om
til tekst, så kontoret får tekst og ikke en lydfil, og appen trenger ingen
ekstra pakke for lydopptak.
"""

from dataclasses import dataclass

import flet as ft

from hjem import MORK

ROD = "#DC2626"
TALE_HJELP = "Trykk på mikrofonen på tastaturet og snakk."


@dataclass
class Notat:
    tekst: str = ""

    def er_tomt(self) -> bool:
        return not self.tekst.strip()


# ---------- utseende ----------

def skriv_knapp(aktiv: bool, on_click) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [ft.Icon(ft.Icons.EDIT_OUTLINED, color=MORK, size=28),
             ft.Text("Skriv", size=14, weight=ft.FontWeight.W_600, color=MORK)],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor="#FFF4E0" if aktiv else "white",
        height=96,
        border_radius=18,
        expand=True,
        on_click=on_click,
    )


def mikrofon_knapp(on_click) -> ft.Container:
    """Rød «Snakk»-flis, samme størrelse som Bilde og Skriv."""
    return ft.Container(
        content=ft.Column(
            [ft.Icon(ft.Icons.MIC, color="white", size=28),
             ft.Text("Snakk", size=14, weight=ft.FontWeight.W_600, color="white")],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor=ROD,
        height=96,
        border_radius=18,
        expand=True,
        data="mikrofon",
        on_click=on_click,
    )


# ---------- logikk ----------

def bygg_notat(notat: Notat, on_endret=None,
               foran: ft.Control | None = None) -> ft.Column:
    """Skriv-knapp og mikrofonknapp. `notat` oppdateres direkte.
    `foran` legges først i samme rad (brukes til Bilde-knappen)."""
    seksjon = ft.Column(spacing=10,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    tilstand = {"skriver": bool(notat.tekst)}
    hjelp = ft.Text(TALE_HJELP, size=14, color="#666666", visible=False)  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)

    def tekst_endret(e):
        notat.tekst = e.control.value or ""
        if on_endret:
            on_endret(notat)

    tekstfelt = ft.TextField(
        label="Hva skjedde? (valgfritt)",
        value=notat.tekst,
        multiline=True,
        min_lines=2,
        max_lines=5,
        bgcolor="white",
        on_change=tekst_endret,
    )

    if foran is not None:
        foran.expand = True  # tre like brede fliser: Bilde, Skriv, Snakk

    def tegn():
        seksjon.controls = [
            ft.Row([*([foran] if foran is not None else []),
                    skriv_knapp(tilstand["skriver"], bytt_skriv),
                    mikrofon_knapp(snakk)],
                   spacing=10),
            *([hjelp, tekstfelt] if tilstand["skriver"] else []),
        ]

    def oppdater():
        tegn()
        seksjon.update()

    def bytt_skriv(e):
        tilstand["skriver"] = not tilstand["skriver"]
        hjelp.visible = False
        oppdater()

    async def snakk(e):
        # Samme metode som F11: åpne tekstfeltet og tastaturet, så bruker
        # man mikrofonen på tastaturet (tale blir til tekst på telefonen)
        tilstand["skriver"] = True
        hjelp.visible = True
        oppdater()
        await tekstfelt.focus()

    tegn()
    return seksjon
