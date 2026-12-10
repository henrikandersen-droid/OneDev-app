"""F15 Styre posisjonsdeling – skjermer (Flet 1.x).

Laget etter Figma-skjermene «Mine data», «Mine data – Posisjon»,
«Slettefrister» og «Dette ser kontoret om deg».

* posisjon_skjerm()   – skjermen «Posisjon», med bryter for deling
* posisjon_kort()     – Posisjon-raden på «Mine data» (til F16)
* slettefrist_rad()   – Posisjon-raden på «Slettefrister» (til F16)
* sist_slettet_boks() – den grønne boksen nederst på «Slettefrister»

Kjør alene for å teste:  flet run app/posisjonsdeling.py
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Callable

import flet as ft

from geolokasjon import hent_posisjon_hvis_tillatt, lag_geolocator
from posisjon import SLETTES_ETTER_DAGER, Posisjonslager, sist_slettet_tekst, tid_tekst

# Farger fra Figma
BG = "#F7F6F3"
KORT = "#FFFFFF"
TEKST = "#111827"
GRÅ = "#4B5563"  # F37: mørkere grå, kontrast 6.7:1 (krav 4.5:1)
GRØNN = "#15803D"  # F37: grønn tekst hadde 3:1, nå 4.6:1
GRØNN_LYS = "#DCFCE7"
BLÅ = "#1E3A8A"
BLÅ_LYS = "#DBEAFE"
RØD = "#DC2626"
ORANSJE = "#F5A00F"

TRYKKHØYDE = 64  # store trykkflater for hansker (F35)


def _ikon(ikon, farge: str = GRØNN, bakgrunn: str = GRØNN_LYS) -> ft.Container:
    return ft.Container(content=ft.Icon(ikon, color=farge, size=20), bgcolor=bakgrunn,
                        border_radius=10, width=40, height=40,
                        alignment=ft.Alignment.CENTER)


def _kort(innhold: ft.Control, on_click=None) -> ft.Container:
    return ft.Container(content=innhold, bgcolor=KORT, border_radius=16, padding=16,
                        on_click=on_click)


def _merke(tekst: str, farge: str, bakgrunn: str) -> ft.Container:
    return ft.Container(content=ft.Text(tekst, color=farge, size=14,  # F37: minst 14 px tekst
                                        weight=ft.FontWeight.BOLD),
                        bgcolor=bakgrunn, border_radius=8,
                        padding=ft.Padding.symmetric(vertical=4, horizontal=10))


# ---------------------------------------------------------------------------
# Skjermen «Posisjon»
# ---------------------------------------------------------------------------

def posisjon_skjerm(page: ft.Page, lager: Posisjonslager,
                    on_tilbake: Callable | None = None) -> ft.Column:
    """Hele skjermen. Tegner seg selv på nytt når noe endres."""
    kolonne = ft.Column(spacing=12, scroll=ft.ScrollMode.AUTO, expand=True)
    bekreft_sletting = {"venter": False}

    def tegn():
        kolonne.controls = _innhold()
        page.update()

    def bytt_deling(e):
        lager.sett_deling(e.control.value)
        tegn()

    def slett_alle(_):
        if not bekreft_sletting["venter"]:
            bekreft_sletting["venter"] = True     # første trykk: be om bekreftelse
        else:
            bekreft_sletting["venter"] = False
            lager.slett_alle()
        tegn()

    def _innhold() -> list[ft.Control]:
        på = lager.deling_på
        c: list[ft.Control] = []
        if on_tilbake:
            c.append(ft.TextButton("‹ Tilbake", on_click=lambda _: on_tilbake(),
                                   style=ft.ButtonStyle(color=TEKST)))
        c += [
            ft.Text("Posisjon", size=30, weight=ft.FontWeight.BOLD, color=TEKST),
            ft.Text(f"{lager.antall()} punkter · kun ved «Registrer» · "
                    f"slettes etter {SLETTES_ETTER_DAGER} dager", color=GRÅ),
        ]

        # Bryteren – det nye i F15
        c.append(_kort(ft.Column([
            ft.Row([
                _ikon(ft.Icons.LOCATION_ON_OUTLINED if på else ft.Icons.LOCATION_OFF_OUTLINED,
                      GRØNN if på else GRÅ, GRØNN_LYS if på else "#F3F4F6"),
                ft.Column([
                    ft.Text("Del posisjon ved registrering", size=16,
                            weight=ft.FontWeight.BOLD, color=TEKST),
                    ft.Text("På" if på else "Av – ingen posisjon lagres",
                            color=GRØNN if på else GRÅ, size=14),  # F37: minst 14 px tekst
                ], spacing=2, expand=True),
                ft.Switch(value=på, on_change=bytt_deling, active_color=GRØNN),
            ], height=TRYKKHØYDE),
            ft.Text("Posisjonen lagres bare i øyeblikket du trykker «Registrer», "
                    "som bevis på at jobben er gjort på stedet. Den spores aldri "
                    "mellom jobbene.", color=GRÅ, size=14),  # F37: minst 14 px tekst
        ], spacing=8)))

        # Den blå boksen fra «Dette ser kontoret om deg»
        c.append(ft.Container(content=ft.Row([
            ft.Icon(ft.Icons.SHIELD_OUTLINED, color=BLÅ),
            ft.Column([
                ft.Text("Kontoret ser status på jobbene dine", color=BLÅ,
                        weight=ft.FontWeight.BOLD),
                ft.Text("– ikke hvor du er.", color=BLÅ),
            ], spacing=0, expand=True),
        ]), bgcolor=BLÅ_LYS, border_radius=16, padding=16))

        # Listen over punkter, nyeste først
        punkter = lager.punkter()
        if not punkter:
            c.append(_kort(ft.Text("Ingen lagrede posisjonspunkter.", color=GRÅ)))
            return c
        for p in punkter:
            c.append(_kort(ft.Row([
                _ikon(ft.Icons.LOCATION_ON_OUTLINED),
                ft.Column([
                    ft.Text(f"Registrert hos {p.kunde}", weight=ft.FontWeight.BOLD,
                            color=TEKST),
                    ft.Text(tid_tekst(p.tid), color=GRÅ, size=14),  # F37: minst 14 px tekst
                ], spacing=2, expand=True),
            ])))
        venter = bekreft_sletting["venter"]
        c.append(ft.Container(
            content=ft.Text("Trykk igjen for å slette alle punktene" if venter
                            else "Slett alle posisjonspunkter",
                            color=KORT if venter else RØD, weight=ft.FontWeight.BOLD),
            bgcolor=RØD if venter else None, border=ft.Border.all(1, RØD),
            border_radius=16, height=TRYKKHØYDE, alignment=ft.Alignment.CENTER,
            on_click=slett_alle,
        ))
        return c

    kolonne.controls = _innhold()
    return kolonne


# ---------------------------------------------------------------------------
# Komponenter til «Mine data» og «Slettefrister» (F16)
# ---------------------------------------------------------------------------

def posisjon_kort(lager: Posisjonslager, on_click: Callable | None = None) -> ft.Container:
    """Posisjon-raden på «Mine data», med fremdriftslinje mot neste sletting."""
    dager = lager.dager_til_eldste_slettes()
    linjer: list[ft.Control] = [
        ft.Row([
            ft.Text("Posisjon", size=17, weight=ft.FontWeight.BOLD, color=TEKST),
            _merke(str(lager.antall()), GRÅ, "#F3F4F6"),
        ]),
        ft.Text("Kun i øyeblikket du trykker «Registrer»" if lager.deling_på
                else "Deling er slått av", color=TEKST if lager.deling_på else GRÅ),
        ft.Text(f"Slettes automatisk etter {SLETTES_ETTER_DAGER} dager", color=GRÅ, size=14),  # F37: minst 14 px tekst
    ]
    if dager is not None:
        linjer += [
            ft.ProgressBar(value=(SLETTES_ETTER_DAGER - dager) / SLETTES_ETTER_DAGER,
                           color=GRØNN, bgcolor="#E5E7EB", bar_height=6, border_radius=3),
            ft.Text(f"Eldste punkt slettes om {dager} {'dag' if dager == 1 else 'dager'}",
                    color=GRØNN, size=14),  # F37: minst 14 px tekst
        ]
    return _kort(ft.Row([
        _ikon(ft.Icons.LOCATION_ON_OUTLINED),
        ft.Column(linjer, spacing=4, expand=True),
        ft.Icon(ft.Icons.CHEVRON_RIGHT, color=GRÅ),
    ], vertical_alignment=ft.CrossAxisAlignment.START),
        on_click=(lambda _: on_click()) if on_click else None)


def slettefrist_rad() -> ft.Container:
    return _kort(ft.Row([
        _ikon(ft.Icons.LOCATION_ON_OUTLINED),
        ft.Text("Posisjon", weight=ft.FontWeight.BOLD, color=TEKST, expand=True),
        _merke(f"{SLETTES_ETTER_DAGER} dager", GRØNN, GRØNN_LYS),
    ]))


def sist_slettet_boks(lager: Posisjonslager) -> ft.Control:
    tekst = sist_slettet_tekst(lager.sist_slettet)
    if tekst is None:
        return ft.Container()
    return ft.Container(content=ft.Row([
        ft.Icon(ft.Icons.CHECK_CIRCLE, color=GRØNN),
        ft.Column([ft.Text("Sist slettet automatisk", color=GRØNN, weight=ft.FontWeight.BOLD),
                   ft.Text(tekst, color=GRØNN)], spacing=0, expand=True),
    ]), bgcolor=GRØNN_LYS, border_radius=16, padding=16)


# ---------------------------------------------------------------------------
# Demo: kjør F15 alene
# ---------------------------------------------------------------------------

DEMO_KUNDER = ["Kari Nordmann", "Ali Rahman", "Ingrid Berg", "Jonas Lie"]


def fyll_testdata(lager: Posisjonslager) -> None:
    """Samme punkter som Figma-skjermen «Posisjon», pluss to gamle som slettes."""
    if lager.antall():
        return
    nå = datetime.now()
    for kunde, dager_siden, kl in [
        ("Ola Nilsen", 33, "08:55"), ("Kari Nordmann", 32, "10:40"),  # eldre enn 30 dager
        ("Ola Nilsen", 26, "08:55"), ("Kari Nordmann", 6, "10:40"),
        ("Mona Sæther", 1, "13:02"), ("Johan Dale", 1, "15:10"),
        ("Per Hansen", 0, "09:25"), ("Kari Nordmann", 0, "11:30"),
    ]:
        h, m = map(int, kl.split(":"))
        t = (nå - timedelta(days=dager_siden)).replace(hour=h, minute=m, second=0)
        lager.lagre_ved_registrering(kunde, (59.91, 10.75), nå=t)


def main(page: ft.Page):
    page.title = "F15 – Posisjonsdeling"
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.LIGHT
    page.window.width = 426
    page.window.height = 898
    page.padding = 20

    geo = lag_geolocator()
    lager = Posisjonslager("posisjon_data.json")
    fyll_testdata(lager)
    lager.slett_gamle()          # automatisk sletting ved oppstart
    teller = {"i": 0}

    def vis_oversikt():
        async def registrer(_):
            kunde = DEMO_KUNDER[teller["i"] % len(DEMO_KUNDER)]
            teller["i"] += 1
            før = lager.antall()
            await hent_posisjon_hvis_tillatt(geo, lager, kunde)
            lagret = lager.antall() > før
            page.show_dialog(ft.SnackBar(ft.Text(
                f"Registrert hos {kunde}. "
                + ("Posisjon lagret." if lagret else "Ingen posisjon lagret."))))
            vis_oversikt()

        page.controls.clear()
        page.add(ft.Column([
            ft.Text("Mine data", size=30, weight=ft.FontWeight.BOLD, color=TEKST),
            posisjon_kort(lager, on_click=vis_posisjon),
            ft.Text("Slettefrister", size=20, weight=ft.FontWeight.BOLD, color=TEKST),
            slettefrist_rad(),
            sist_slettet_boks(lager),
            ft.Container(height=20),
            ft.Container(
                content=ft.Row([ft.Icon(ft.Icons.THUMB_UP, color=TEKST),
                                ft.Text("Test: trykk «Registrer»", size=18,
                                        weight=ft.FontWeight.BOLD, color=TEKST)],
                               alignment=ft.MainAxisAlignment.CENTER),
                bgcolor=ORANSJE, border_radius=18, height=TRYKKHØYDE, on_click=registrer,
            ),
        ], spacing=12, scroll=ft.ScrollMode.AUTO, expand=True))

    def vis_posisjon():
        page.controls.clear()
        page.add(posisjon_skjerm(page, lager, on_tilbake=vis_oversikt))

    vis_oversikt()


if __name__ == "__main__":
    ft.run(main)
