"""F34 Måle tid: «Tidsbruk» på Min side.
Viser hvor lang tid registreringene tar denne uka, sammenlignet med uka før.
Ingenting dukker opp av seg selv: montøren går inn hit selv, og under
brukertesten kan teamet se på tallene sammen med testpersonen.

Tiden måles allerede i registreringsflyten (registrering_flyt.py lagrer
`sekunder_brukt`), så denne siden bare leser og regner ut.
"""

import sys
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

import flet as ft

from hjem import MORK, ORANSJE

# Gjør backend/ tilgjengelig når siden startes fra app-mappen.
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend import database as db  # noqa: E402

GRA = "#666666"  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
GRONN = "#15803D"  # F37: grønn tekst hadde 3:1 på lys grønn, nå 4.6:1
GRONN_BAKGRUNN = "#DCFCE7"
ROD = "#B42318"
ROD_BAKGRUNN = "#FEE4E2"
NOYTRAL_BAKGRUNN = "#F1F1F1"
ANTALL_SISTE = 10  # hvor mange registreringer som vises i listen


@dataclass
class Uke:
    mandag: date
    antall: int = 0
    totalt_sek: int = 0

    @property
    def snitt_sek(self) -> int | None:
        return round(self.totalt_sek / self.antall) if self.antall else None


# ---------- utregning ----------

def mandag_i_uka(dag: date) -> date:
    return dag - timedelta(days=dag.weekday())


def ukenummer(dag: date) -> int:
    return dag.isocalendar().week


def registreringsdato(reg) -> date:
    return db.lokal_tid(reg.tidspunkt).date()


def oppsummer_uke(registreringer, mandag: date) -> Uke:
    """Teller bare registreringer der tiden er målt."""
    uke = Uke(mandag)
    for reg in registreringer:
        if reg.sekunder_brukt and mandag <= registreringsdato(reg) < mandag + timedelta(days=7):
            uke.antall += 1
            uke.totalt_sek += reg.sekunder_brukt
    return uke


def sammenlign(denne: Uke, forrige: Uke) -> tuple[str, str]:
    """Returnerer (tekst, «raskere» | «tregere» | «likt» | «ingen»)."""
    if denne.snitt_sek is None:
        return "Ingen registreringer denne uka ennå.", "ingen"
    if forrige.snitt_sek is None:
        return "Ingen registreringer forrige uke å sammenligne med.", "ingen"
    forskjell = forrige.snitt_sek - denne.snitt_sek
    if forskjell > 0:
        return f"{forskjell} sek raskere per registrering enn forrige uke", "raskere"
    if forskjell < 0:
        return f"{-forskjell} sek tregere per registrering enn forrige uke", "tregere"
    return "Like raskt som forrige uke", "likt"


def varighet(sekunder: int | None) -> str:
    """75 -> '1 min 15 sek', 38 -> '38 sek'"""
    if sekunder is None:
        return "–"
    minutter, sek = divmod(sekunder, 60)
    return f"{minutter} min {sek} sek" if minutter else f"{sek} sek"


# ---------- utseende ----------

def uke_kort(tittel: str, uke: Uke, uthevet: bool) -> ft.Container:
    return ft.Container(
        content=ft.Column(
            [
                ft.Text(tittel.upper(), size=14, weight=ft.FontWeight.W_600,  # F37: minst 14 px tekst
                        color=ORANSJE if uthevet else GRA),
                ft.Text(varighet(uke.snitt_sek), size=26, weight=ft.FontWeight.BOLD,
                        color="white" if uthevet else MORK),
                ft.Text("i snitt", size=14, color="#BBBBBB" if uthevet else GRA),  # F37: minst 14 px tekst (lys grå bare på mørkt kort, 9:1)
                ft.Text(f"{uke.antall} registreringer", size=14,
                        color="white" if uthevet else MORK),
            ],
            spacing=2,
        ),
        bgcolor=MORK if uthevet else "white",
        padding=16,
        border_radius=18,
        expand=True,
    )


def sammenligning_boks(tekst: str, retning: str) -> ft.Container:
    ikon, farge, bakgrunn = {
        "raskere": (ft.Icons.TRENDING_DOWN, GRONN, GRONN_BAKGRUNN),
        "tregere": (ft.Icons.TRENDING_UP, ROD, ROD_BAKGRUNN),
    }.get(retning, (ft.Icons.INFO_OUTLINE, GRA, NOYTRAL_BAKGRUNN))
    return ft.Container(
        content=ft.Row(
            [ft.Icon(ikon, color=farge),
             ft.Text(tekst, size=15, weight=ft.FontWeight.W_600, color=farge, expand=True)],
            spacing=10,
        ),
        bgcolor=bakgrunn,
        padding=14,
        border_radius=14,
        data=retning,
    )


def registrering_rad(reg) -> ft.Container:
    tid = db.lokal_tid(reg.tidspunkt)
    return ft.Container(
        content=ft.Row(
            [
                ft.Column(
                    [ft.Text(reg.jobb.kunde.navn, size=15, weight=ft.FontWeight.W_600),
                     ft.Text(f"{tid:%d.%m} kl. {tid:%H:%M}", size=14, color=GRA)],  # F37: minst 14 px tekst
                    spacing=0, expand=True,
                ),
                ft.Text(varighet(reg.sekunder_brukt), size=15, weight=ft.FontWeight.BOLD),
            ],
        ),
        bgcolor="white",
        padding=ft.Padding.symmetric(horizontal=16, vertical=10),
        border_radius=14,
    )


def tidsbruk_side(registreringer, on_tilbake, idag: date | None = None) -> ft.Column:
    """Selve siden. Tar imot registreringene, så den kan testes uten database."""
    idag = idag or date.today()
    mandag = mandag_i_uka(idag)
    denne = oppsummer_uke(registreringer, mandag)
    forrige = oppsummer_uke(registreringer, mandag - timedelta(days=7))
    tekst, retning = sammenlign(denne, forrige)
    malte = [r for r in registreringer if r.sekunder_brukt][:ANTALL_SISTE]

    return ft.Column(
        [
            ft.TextButton("Tilbake", icon=ft.Icons.ARROW_BACK,
                          on_click=lambda e: on_tilbake()),
            ft.Text("Tidsbruk", size=30, weight=ft.FontWeight.BOLD),
            ft.Text("Hvor lang tid registreringene dine tar", size=15, color=GRA),
            ft.Row(
                [uke_kort(f"Denne uka (uke {ukenummer(idag)})", denne, uthevet=True),
                 uke_kort(f"Forrige uke (uke {ukenummer(mandag - timedelta(days=1))})",
                          forrige, uthevet=False)],
                spacing=10,
            ),
            sammenligning_boks(tekst, retning),
            ft.Text("Siste registreringer", size=18, weight=ft.FontWeight.BOLD),
            *([registrering_rad(r) for r in malte] or
              [ft.Text("Ingen registreringer med målt tid ennå.", size=14, color=GRA)]),
            ft.Text("Tiden måles fra du trykker «Registrer» på jobbkortet til "
                    "registreringen er lagret. Bare du ser denne siden.",
                    size=14, color="#4B5563"),  # F37: lys grå hadde bare 2.5:1, nå 6.7:1 / F37: minst 14 px tekst
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
        expand=True,
    )


def bygg_tidsbruk(bruker_id: int, on_tilbake) -> ft.Column:
    """Henter registreringene til brukeren fra databasen og viser siden."""
    return tidsbruk_side(db.hent_mine_registreringer(bruker_id), on_tilbake)
