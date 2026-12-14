"""F16 Mine data, oversikten over alt Tommeltrykk lagrer om montøren.

Laget etter Figma-skjermen «Mine data». Viser hva som lagres, hvorfor og hvor lenge,
og gir montøren mulighet til å se, laste ned og be om sletting av dataene sine.

* Profil og Jobbregistreringer hentes fra databasen (backend/).
* Posisjon bruker Posisjonslager og skjermene fra F15 (posisjonsdeling.py).
* Bilder og talemeldinger lagres ikke ennå, så de viser 0.
* Last ned og be om sletting (F16, Raymond) bruker backend/mine_data.py.
"""

import sys
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path

import flet as ft

from hanske import maal, tilbake_knapp

sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402
from backend.mine_data import (  # noqa: E402
    apen_sletteforesporsel, be_om_sletting as lagre_sletteforesporsel, lagre_mine_data,
)
from posisjon import Posisjonslager  # noqa: E402
from posisjonsdeling import (  # noqa: E402
    posisjon_kort, posisjon_skjerm, sist_slettet_boks, slettefrist_rad,
)

TEKST = "#111827"
GRA = "#4B5563"  # F37: mørkere grå, kontrast 6.7:1 (krav 4.5:1)
ROD = "#C0392B"
MERKE_BAKGRUNN = "#F3F4F6"

# Hva skjedde → tekst og farger (tekst, tekstfarge, bakgrunn)
HVA_SKJEDDE_VISNING = {
    "ferdig": ("Ferdig", "#15803D", "#DCFCE7"),
    "ikke_hjemme": ("Ikke hjemme", "#B45309", "#FEF3C7"),
    "ring_tilbake": ("Ring tilbake", "#1D4ED8", "#DBEAFE"),
}
VIDERE_VISNING = {
    "ingenting_mer": "Ingenting mer",
    "ring_kunden": "Ring kunden",
    "ny_avtale": "Ny avtale",
}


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
        content=ft.Text(str(antall), size=14, color=GRA, weight=ft.FontWeight.BOLD),  # F37: minst 14 px tekst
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
                        ft.Text(liten_tekst, size=14, color="#4B5563"),  # F37: lys grå hadde bare 2.5:1, nå 6.7:1 / F37: minst 14 px tekst
                    ],
                    spacing=2, expand=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color="#767676"),  # F37: pil-ikon, kontrast 4:1 (krav 3:1)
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
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color="#767676"),  # F37: pil-ikon, kontrast 4:1 (krav 3:1)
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


def dato_tekst(dag: date) -> str:
    """«I dag», «I går» eller «08.12.2026»."""
    if dag == date.today():
        return "I dag"
    if dag == date.today() - timedelta(days=1):
        return "I går"
    return dag.strftime("%d.%m.%Y")


LAGRES_I_AR = 5


def slettes_dato(tidspunkt) -> date:
    """Datoen registreringen slettes: 5 år etter at den ble lagret."""
    dag = db.lokal_tid(tidspunkt).date()
    try:
        return dag.replace(year=dag.year + LAGRES_I_AR)
    except ValueError:                             # 29. februar i et skuddår
        return dag.replace(year=dag.year + LAGRES_I_AR, day=28)


def registrering_kort(reg, on_meld_feil, feil_meldt: bool = False) -> ft.Container:
    """Ett kort per registrering: kunde, oppdrag, hva skjedde og hva skjer videre."""
    tid = db.lokal_tid(reg.tidspunkt)
    tekst, farge, bakgrunn = HVA_SKJEDDE_VISNING.get(
        reg.hva_skjedde.value, (reg.hva_skjedde.value, GRA, MERKE_BAKGRUNN))

    videre = VIDERE_VISNING.get(reg.videre.value, reg.videre.value)
    if reg.videre_tidspunkt:
        videre += f" · {db.lokal_tid(reg.videre_tidspunkt):%d.%m kl. %H:%M}"

    linjer = [
        ft.Row(
            [
                ft.Text(reg.jobb.kunde.navn, size=17, weight=ft.FontWeight.BOLD,
                        color=TEKST, expand=True),
                ft.Text(f"kl. {tid:%H:%M}", size=14, color=GRA),
            ]
        ),
        ft.Text(reg.jobb.oppdrag, size=14, color=GRA),
        ft.Row(
            [
                ft.Container(
                    content=ft.Text(tekst, size=14, color=farge, weight=ft.FontWeight.BOLD),  # F37: minst 14 px tekst
                    bgcolor=bakgrunn, border_radius=8,
                    padding=ft.Padding.symmetric(horizontal=8, vertical=2),
                ),
                ft.Icon(ft.Icons.ARROW_FORWARD, size=16, color=GRA),
                ft.Text(videre, size=14, color=TEKST),
            ],
            spacing=6, wrap=True,
        ),
    ]
    if reg.tekst:                                  # talemeldingen som tekst (F11)
        linjer.append(ft.Text(f"«{reg.tekst}»", size=14, italic=True, color=GRA))

    detaljer = f"Slettes {slettes_dato(reg.tidspunkt):%d.%m.%Y}"
    if reg.sekunder_brukt:
        detaljer = f"Registrert på {reg.sekunder_brukt} sek · " + detaljer

    if feil_meldt:
        knapp = ft.Text("Feil meldt til kontoret", size=14, color="#B45309",  # F37: minst 14 px tekst
                        weight=ft.FontWeight.BOLD)
    else:
        knapp = ft.TextButton(
            content=ft.Text("Meld feil", size=14, color=ROD, weight=ft.FontWeight.BOLD),  # F37: minst 14 px tekst
            on_click=lambda e: on_meld_feil(reg),
        )

    linjer.append(ft.Row(
        [ft.Text(detaljer, size=14, color="#4B5563", expand=True), knapp],  # F37: lys grå hadde bare 2.5:1, nå 6.7:1 / F37: minst 14 px tekst
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    ))

    return ft.Container(
        content=ft.Column(linjer, spacing=6),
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

    def meld_feil(reg):
        felt = ft.TextField(label="Hva er feil?", multiline=True, max_length=500,
                            autofocus=True)

        def send(e):
            if not (felt.value or "").strip():
                felt.error = "Skriv hva som er feil."
                page.update()
                return
            db.meld_feil(reg.id, bruker_id, felt.value)
            page.pop_dialog()
            melding(page, "Takk! Kontoret retter registreringen.")
            vis_registreringer()

        page.show_dialog(ft.AlertDialog(
            title=ft.Text(f"Meld feil - {reg.jobb.kunde.navn}"),
            content=felt,
            actions=[
                ft.TextButton("Avbryt", on_click=lambda e: page.pop_dialog()),
                ft.TextButton("Send", on_click=send),
            ],
        ))

    def vis_registreringer(e=None):
        registreringer = db.hent_mine_registreringer(bruker_id)
        meldt = db.hent_meldte_feil(bruker_id)
        innhold = [
            ft.TextButton("Tilbake", icon=ft.Icons.ARROW_BACK,
                          on_click=lambda e: vis_oversikt()),
            ft.Text("Jobbregistreringer", size=30, weight=ft.FontWeight.BOLD, color=TEKST),
            ft.Text("Lagres i 5 år · synlig for kontoret", size=15, color=GRA),
        ]

        if not registreringer:
            innhold.append(ft.Text("Du har ingen registreringer ennå. De dukker opp her "
                                   "når du trykker «Registrer» på en jobb.",
                                   size=15, color=GRA))

        forrige_dag = None
        for reg in registreringer:                 # nyeste først, gruppert på dag
            dag = db.lokal_tid(reg.tidspunkt).date()
            if dag != forrige_dag:
                innhold.append(ft.Text(dato_tekst(dag).upper(), size=14, color=GRA,  # F37: minst 14 px tekst
                                       weight=ft.FontWeight.BOLD))
                forrige_dag = dag
            innhold.append(registrering_kort(reg, meld_feil, reg.id in meldt))

        vis(ft.Column(innhold, spacing=10, scroll=ft.ScrollMode.AUTO, expand=True))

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

    def last_ned(e):
        """F16: Lagrer alt som er lagret om montøren som en JSON-fil i Nedlastinger."""
        posisjon = {"deling_på": lager.deling_på,
                    "punkter": [asdict(p) for p in lager.punkter()]}
        try:
            fil = lagre_mine_data(bruker_id, Path.home() / "Downloads", posisjon)
        except OSError:
            melding(page, "Kunne ikke lagre filen. Prøv igjen.")
            return
        melding(page, f"Lagret i Nedlastinger: {fil.name}")

    def be_om_sletting(e):
        def send(e):
            lagre_sletteforesporsel(bruker_id)        # F16: lagres, så kontoret kan følge opp
            page.pop_dialog()
            melding(page, "Forespørselen er sendt til kontoret.")
            vis_oversikt()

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
        sletting = apen_sletteforesporsel(bruker_id)   # F16: venter en forespørsel på kontoret?

        vis(ft.Column(
            [
                tilbake_knapp(lambda e: on_tilbake()),
                ft.Text("Mine data", size=30, weight=ft.FontWeight.BOLD, color=TEKST),
                ft.Text("Alt Tommeltrykk lagrer om deg - hvorfor og hvor lenge.",
                        size=15, color=GRA),
                data_kort(ft.Icons.PERSON_OUTLINE, "#2F6FED", "#E6EEFF",
                          "Profil", "Navn, telefon, rolle og firma",
                          "Så lenge du er ansatt · synlig for kontoret",
                          on_click=lambda e: on_profil()),
                data_kort(ft.Icons.ASSIGNMENT_OUTLINED, "#D97706", "#FDF0DC",
                          "Jobbregistreringer", "Hva skjedde, hva skjer videre, tidspunkt",
                          "Lagres i 5 år · synlig for kontoret",
                          on_click=vis_registreringer,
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
                    on_click=last_ned,                # F16
                ),
                ft.TextButton(
                    content=ft.Text("Be om sletting av mine data", color=ROD,
                                    weight=ft.FontWeight.W_600),
                    height=maal().trykk_min,        # F35
                    on_click=be_om_sletting,
                ) if sletting is None else ft.Text(   # F16: ikke send samme forespørsel to ganger
                    f"Du ba om sletting {db.lokal_tid(sletting.tidspunkt):%d.%m.%Y}. "
                    "Kontoret følger det opp.",
                    size=15, color=GRA, text_align=ft.TextAlign.CENTER,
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