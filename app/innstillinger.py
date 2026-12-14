"""F44: Innstillinger-siden. Åpnes fra Profil.

- Personvern: viser til Mine data, der posisjonsdeling styres (F15/F42)
- Varsel når jeg drar fra kunden, og hvor langt unna (F28)
- Konto: bytt passord
- Om appen
"""
import sys
from pathlib import Path

import flet as ft

from hjem import MORK
from innstillinger_lager import AVSTANDER, Innstillinger
from innlogging import innlogget_bruker_id

# Gjør backend/ tilgjengelig når siden startes fra app-mappen.
sys.path.append(str(Path(__file__).resolve().parent.parent))
from backend.passord import MIN_LENGDE, bytt_passord  # noqa: E402

GRA_TEKST = "#666666"  # F37: kontrast 5.1:1
VERSJON = "Prototype, sprint 3"


def kort(innhold) -> ft.Container:
    """Hvitt kort, likt kortene på Profil."""
    return ft.Container(content=innhold, bgcolor="white", padding=16, border_radius=18)


def tekster(tittel: str, undertekst: str) -> ft.Column:
    return ft.Column(
        [
            ft.Text(tittel, size=17, color=MORK, weight=ft.FontWeight.W_600),
            ft.Text(undertekst, size=14, color=GRA_TEKST),
        ],
        spacing=2,
        expand=True,
    )


def bryter_kort(tittel: str, undertekst: str, verdi: bool, on_change) -> ft.Container:
    """Tekst til venstre og en bryter til høyre."""
    return kort(ft.Row([tekster(tittel, undertekst),
                        ft.Switch(value=verdi, on_change=on_change)], spacing=14))


def overskrift(tekst: str) -> ft.Text:
    return ft.Text(tekst, size=15, color=GRA_TEKST, weight=ft.FontWeight.W_600)


def apne_bytt_passord(page: ft.Page, bruker_id: int) -> None:
    """Viser et vindu der montøren bytter passord (F44)."""
    def passordfelt(etikett: str) -> ft.TextField:
        return ft.TextField(label=etikett, password=True, can_reveal_password=True)

    gammelt = passordfelt("Nåværende passord")
    nytt = passordfelt(f"Nytt passord (minst {MIN_LENGDE} tegn)")
    gjenta = passordfelt("Gjenta nytt passord")
    feilmelding = ft.Text("", color="#B42318", size=14)  # F37: rød med kontrast 6:1

    def lagre(e):
        feil = bytt_passord(bruker_id, gammelt.value or "", nytt.value or "",
                            gjenta.value or "")
        if feil:
            feilmelding.value = feil
            gammelt.value = nytt.value = gjenta.value = ""   # passord blir ikke liggende
            page.update()
            return
        page.pop_dialog()
        page.show_dialog(ft.SnackBar(ft.Text("Passordet er byttet")))

    page.show_dialog(ft.AlertDialog(
        title=ft.Text("Bytt passord"),
        content=ft.Column([gammelt, nytt, gjenta, feilmelding], tight=True, spacing=10),
        actions=[
            ft.TextButton("Avbryt", on_click=lambda e: page.pop_dialog()),
            ft.Button("Lagre", on_click=lagre),
        ],
    ))


def bygg_innstillinger(on_tilbake, innstillinger: Innstillinger | None = None) -> ft.Column:
    innstillinger = innstillinger or Innstillinger()

    def endre_varsel(e):
        innstillinger.sett("varsel_naar_jeg_drar", e.control.value)
        velg_avstand.disabled = not e.control.value   # avstanden betyr bare noe når varselet er på
        velg_avstand.update()

    def endre_avstand(e):
        innstillinger.sett("varsel_avstand_meter", int(e.control.value))

    velg_avstand = ft.Dropdown(
        value=str(innstillinger.hent("varsel_avstand_meter")),
        options=[ft.DropdownOption(key=str(m), text=f"{m} m") for m in AVSTANDER],
        width=120,
        disabled=not innstillinger.hent("varsel_naar_jeg_drar"),
    )
    velg_avstand.on_select = endre_avstand

    return ft.Column(
        [
            ft.TextButton("Tilbake", icon=ft.Icons.ARROW_BACK,
                          on_click=lambda e: on_tilbake()),
            ft.Text("Innstillinger", size=30, weight=ft.FontWeight.BOLD),

            overskrift("Personvern"),
            kort(tekster("Posisjon og dine data",
                         "Styres under Profil → Mine data")),

            overskrift("Varsler"),
            bryter_kort("Varsel når jeg drar fra kunden",
                        "Påminnelse hvis jobben ikke er registrert",
                        innstillinger.hent("varsel_naar_jeg_drar"), endre_varsel),
            kort(ft.Row([tekster("Avstand før varsel",
                                 "Hvor langt unna kunden du kan være"),
                         velg_avstand], spacing=14)),

            overskrift("Konto"),
            ft.Container(
                content=ft.Row([tekster("Bytt passord", "Du må oppgi det gamle passordet"),
                                ft.Icon(ft.Icons.CHEVRON_RIGHT, color="#767676")],
                               spacing=14),
                bgcolor="white", padding=16, border_radius=18,
                on_click=lambda e: apne_bytt_passord(e.page, innlogget_bruker_id()),
            ),

            overskrift("Om appen"),
            kort(ft.Column(
                [
                    ft.Text("OneDev Felt", size=17, color=MORK, weight=ft.FontWeight.W_600),
                    ft.Text(VERSJON, size=14, color=GRA_TEKST),
                    ft.Text("Laget av Team Svovel, PRO203 Smidig prosjekt, "
                            "Høyskolen Kristiania", size=14, color=GRA_TEKST),
                    ft.Text("Se hva appen lagrer om deg under Profil → Mine data.",
                            size=14, color=GRA_TEKST),
                ],
                spacing=4,
            )),
        ],
        spacing=12,
        scroll=ft.ScrollMode.AUTO,
    )