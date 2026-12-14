"""F35 Store knapper for hansker – «Hanskemodus».

Montøren har ofte hansker på. Da treffer man dårlig på små knapper.
I Profil kan man slå «Hanskemodus» av og på. Den er PÅ som standard,
og valget huskes til neste gang appen åpnes (lagres i hanskemodus.json).

Alle knapper i appen henter målene sine fra maal(), så de følger valget.

Mål (i Flet-punkter, ca. 1 punkt = 1 dp på telefonen):
- trykk_min:   minste høyde/bredde på noe man trykker på.
               Hanskemodus: 80 (ca. 1,3 cm). Vanlig: 48 (Googles anbefaling).
               Begge er over kravet på 44 i WCAG 2.5.5.
- hovedknapp:  høyden på den viktigste knappen på en side (f.eks. «Registrer»).
- avstand_min: minste avstand mellom to knapper, så man ikke treffer feil.
"""

import json
from dataclasses import dataclass
from pathlib import Path

import flet as ft

# Filen der valget lagres (i prosjektmappen, ved siden av app/).
INNSTILLING_FIL = Path(__file__).resolve().parent.parent / "hanskemodus.json"

STANDARD_PA = True   # hanskemodus er på hvis man ikke har valgt noe


@dataclass(frozen=True)
class Maal:
    trykk_min: int
    hovedknapp: int
    avstand_min: int
    knapp_tekst: int     # tekststørrelse på knapper
    knapp_ikon: int      # ikonstørrelse på knapper
    meny_ikon: int       # ikonstørrelse i menyen nederst
    meny_tekst: int      # tekststørrelse i menyen nederst (liten, så den får
                         # plass på én linje også på smale telefoner)


HANSKER = Maal(trykk_min=80, hovedknapp=96, avstand_min=16,
               knapp_tekst=24, knapp_ikon=36, meny_ikon=36, meny_tekst=13)
VANLIG = Maal(trykk_min=48, hovedknapp=56, avstand_min=8,
              knapp_tekst=16, knapp_ikon=24, meny_ikon=28, meny_tekst=13)

_valg: dict = {}   # husker valget mens appen kjører


def er_pa() -> bool:
    """Er hanskemodus slått på?"""
    if "pa" not in _valg:
        try:
            _valg["pa"] = bool(json.loads(INNSTILLING_FIL.read_text(
                encoding="utf-8"))["hanskemodus"])
        except (OSError, ValueError, KeyError, TypeError):
            _valg["pa"] = STANDARD_PA
    return _valg["pa"]


def sett_pa(pa: bool) -> None:
    """Slår hanskemodus av eller på, og lagrer valget."""
    _valg["pa"] = bool(pa)
    try:
        INNSTILLING_FIL.write_text(json.dumps({"hanskemodus": bool(pa)}),
                                   encoding="utf-8")
    except OSError:
        pass   # valget gjelder likevel så lenge appen er åpen


def glem_valg() -> None:
    """Leser valget fra filen på nytt neste gang (brukes i testene)."""
    _valg.clear()


def maal() -> Maal:
    """Målene som gjelder nå."""
    return HANSKER if er_pa() else VANLIG


def stor_knapp(tekst: str, ikon, on_click, bgcolor: str, color: str,
               disabled: bool = False) -> ft.Button:
    """Hovedknapp på en side: full bredde, høy og med stor tekst."""
    m = maal()
    return ft.Button(
        content=ft.Text(tekst, size=m.knapp_tekst, weight=ft.FontWeight.BOLD),
        icon=ikon,
        bgcolor=bgcolor,
        color=color,
        height=m.hovedknapp,
        width=float("inf"),
        disabled=disabled,
        style=ft.ButtonStyle(
            icon_size=m.knapp_ikon,
            shape=ft.RoundedRectangleBorder(radius=18),
        ),
        on_click=on_click,
    )


def tilbake_knapp(on_click) -> ft.TextButton:
    """«Tilbake» øverst på en side."""
    m = maal()
    return ft.TextButton(
        content=ft.Text("Tilbake", size=m.knapp_tekst, weight=ft.FontWeight.W_600),
        icon=ft.Icons.ARROW_BACK,
        height=m.trykk_min,
        min_width=m.trykk_min * 2,
        style=ft.ButtonStyle(
            icon_size=m.knapp_ikon,
            padding=ft.Padding.symmetric(horizontal=16),
        ),
        on_click=on_click,
    )


def ikon_knapp(ikon, tooltip: str, url: str | None = None,
               on_click=None) -> ft.IconButton:
    """Ikon-knapp (f.eks. veibeskrivelse) med riktig trykkflate."""
    m = maal()
    return ft.IconButton(
        icon=ikon,
        tooltip=tooltip,
        url=url,
        on_click=on_click,
        icon_size=m.knapp_ikon,
        width=m.trykk_min,
        height=m.trykk_min,
        size_constraints=ft.BoxConstraints(min_width=m.trykk_min,
                                           min_height=m.trykk_min),
    )
