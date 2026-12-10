"""Menyen nederst i appen: Hjem, Dagsplan, Registrer, Hendelser og Profil.

Den markerte knappen er mørk, skarp og har uthevet tekst. De andre er grå
og svakere (litt gjennomsiktige), så det er tydelig hvilken side man er på.
«Registrer» i midten er en stor, oransje rund knapp.
"""

import flet as ft

from hjem import MORK, ORANSJE

GRA = "#666666"  # F37: mørkere grå, kontrast 5.7:1 (krav 4.5:1)

# Hvor synlige knappene er: den valgte er helt skarp, de andre blir svakere.
SYNLIG_VALGT = 1.0
SYNLIG_IKKE_VALGT = 1.0  # F37: 35 % synlig grå ga ca. 1.4:1. Valgt side vises med mørk farge og fet tekst

# Myk overgang når man bytter side (i millisekunder).
OVERGANG = ft.Animation(200, ft.AnimationCurve.EASE_OUT)

# (navn, ikon, tekst) – i den rekkefølgen de vises
MENYVALG = [
    ("hjem", ft.Icons.HOME_OUTLINED, "Hjem"),
    ("dagsplan", ft.Icons.ASSIGNMENT_OUTLINED, "Dagsplan"),
    ("registrer", ft.Icons.THUMB_UP_OUTLINED, "Registrer"),
    ("hendelser", ft.Icons.HISTORY, "Hendelser"),
    ("profil", ft.Icons.PERSON_OUTLINE, "Profil"),
]


def vanlig_knapp(navn: str, ikon, tekst: str, valgt: bool, on_velg) -> ft.Container:
    """En vanlig menyknapp: ikon med tekst under."""
    farge = MORK if valgt else GRA
    return ft.Container(
        content=ft.Column(
            [
                ft.Icon(ikon, color=farge, size=28),
                ft.Text(tekst, size=13, color=farge,  # F37: beholdt 13 px, med 14 px fikk ikke «Hendelser» plass på én linje
                        weight=ft.FontWeight.BOLD if valgt else ft.FontWeight.W_500),
            ],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            tight=True,
        ),
        expand=True,
        padding=ft.Padding.symmetric(vertical=8),
        opacity=SYNLIG_VALGT if valgt else SYNLIG_IKKE_VALGT,
        animate_opacity=OVERGANG,
        on_click=lambda e: on_velg(navn),
    )


def registrer_knapp(valgt: bool, on_velg) -> ft.Container:
    """Den store, oransje knappen i midten."""
    return ft.Container(
        content=ft.Column(
            [
                ft.Container(
                    content=ft.Icon(ft.Icons.THUMB_UP_OUTLINED, color=MORK, size=30),
                    width=64,
                    height=64,
                    bgcolor=ORANSJE,
                    shape=ft.BoxShape.CIRCLE,
                    alignment=ft.Alignment.CENTER,
                    shadow=ft.BoxShadow(blur_radius=18, color="#66F5A623",
                                        offset=ft.Offset(0, 4)),
                ),
                ft.Text("Registrer", size=13, color=MORK if valgt else GRA,  # F37: beholdt 13 px, som de andre menytekstene
                        weight=ft.FontWeight.BOLD if valgt else ft.FontWeight.W_500),
            ],
            spacing=2,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            tight=True,
        ),
        expand=True,
        offset=ft.Offset(0, -0.25),   # løfter knappen litt opp over menyen
        opacity=SYNLIG_VALGT if valgt else SYNLIG_IKKE_VALGT,
        animate_opacity=OVERGANG,
        on_click=lambda e: on_velg("registrer"),
    )


def bygg_meny(valgt: str, on_velg) -> ft.Container:
    """
    Lager menyen.

    valgt:   navnet på siden som vises nå, f.eks. "hjem"
    on_velg: funksjon som kalles med navnet når man trykker på en knapp
    """
    knapper = []
    for navn, ikon, tekst in MENYVALG:
        if navn == "registrer":
            knapper.append(registrer_knapp(valgt == navn, on_velg))
        else:
            knapper.append(vanlig_knapp(navn, ikon, tekst, valgt == navn, on_velg))

    return ft.Container(
        content=ft.Row(knapper, vertical_alignment=ft.CrossAxisAlignment.END),
        bgcolor="white",
        padding=ft.Padding.only(left=8, right=8, top=6, bottom=10),
        border=ft.Border.only(top=ft.BorderSide(1, "#E6E6E6")),
    )