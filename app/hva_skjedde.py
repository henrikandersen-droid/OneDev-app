"""F7 Velge hva som skjedde.
Brukeren trykker på Ferdig, Ikke hjemme eller Ring tilbake.
Ett trykk holder: valget sendes rett videre til neste skjerm
(F8 «Hva skjer videre?»), så hele registreringen holder seg på maks 4 trykk.
Nederst kan man i tillegg legge til bilde, snakke eller skrive (valgfritt)."""

from dataclasses import dataclass
from datetime import datetime

import flet as ft

from bilde import Bilde, bygg_bilder
from hanske import maal, tilbake_knapp
from hjem import BAKGRUNN, ORANSJE
from job_service import JobService
from jobbkort import bygg_jobbkort
from models import Job
from notat import Notat, bygg_notat

# Valg: (tekst, ikon, beskrivelse, ny status på jobben)
HENDELSER = [
    ("Ferdig", ft.Icons.CHECK_CIRCLE, "Jobben er utført", "ferdig"),
    ("Ikke hjemme", ft.Icons.DOOR_FRONT_DOOR, "Kunden var ikke til stede", "planlagt"),
    ("Ring tilbake", ft.Icons.PHONE_CALLBACK, "Kunden må kontaktes igjen", "planlagt"),
]


@dataclass
class Registrering:
    jobb_id: str
    hendelse: str
    tidspunkt: datetime


def registrer_hendelse(jobb: Job, hendelse: str,
                       naa: datetime | None = None) -> Registrering:
    """Oppdaterer status på jobben og returnerer registreringen.
    Kalles når hele registreringen er ferdig (etter F8)."""
    ny_status = {tekst: status for tekst, _, _, status in HENDELSER}
    if hendelse not in ny_status:
        raise ValueError(f"Ukjent hendelse: {hendelse}")

    jobb.status = ny_status[hendelse]
    return Registrering(jobb.id, hendelse, naa or datetime.now())


def valg_boks(tekst: str, ikon, beskrivelse: str, on_click) -> ft.Container:
    return ft.Container(
        content=ft.Row(
            [
                ft.Icon(ikon, color=ORANSJE, size=30),
                ft.Column(
                    [
                        ft.Text(tekst, size=18, weight=ft.FontWeight.BOLD),
                        ft.Text(beskrivelse, size=14, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
                    ],
                    spacing=2,
                    expand=True,
                ),
                ft.Icon(ft.Icons.CHEVRON_RIGHT, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
            ],
            spacing=14,
        ),
        data=tekst,
        bgcolor="white",
        padding=18,
        border_radius=18,
        min_height=maal().trykk_min + 16,   # F35: lett å treffe med hansker
        on_click=on_click,
    )


def bygg_hva_skjedde(jobb: Job, on_tilbake, on_valgt,
                     bilder: list[Bilde] | None = None,
                     notat: Notat | None = None) -> ft.Column:
    """on_valgt(hendelse) kalles med en gang brukeren trykker på et valg.
    F13: bilder man tar eller velger havner i `bilder`, og det man
    sier eller skriver havner i `notat`, så de kan sendes med registreringen etterpå."""
    if bilder is None:
        bilder = []
    if notat is None:
        notat = Notat()
    # Bilde, Skriv og mikrofon på samme rad, som i prototypen
    bilde_plass = ft.Container()
    return ft.Column(
        [
            tilbake_knapp(lambda e: on_tilbake()),
            ft.Text(f"{jobb.kunde} · {jobb.type}", size=18, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
            ft.Text("Hva skjedde?", size=30, weight=ft.FontWeight.BOLD),
            # t=tekst gjør at hver boks husker sitt eget valg
            *[valg_boks(tekst, ikon, beskrivelse, lambda e, t=tekst: on_valgt(t))
              for tekst, ikon, beskrivelse, _ in HENDELSER],
            # Bilde, tale eller tekst nederst, som i prototypen (valgfritt)
            ft.Container(height=10),
            ft.Text("Vil du legge til bilde, snakke eller skrive? Gjør det før du velger over.",
                    size=14, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
            bygg_notat(notat, foran=bilde_plass),
            bygg_bilder(bilder, knapp_plass=bilde_plass),
        ],
        spacing=14,
        scroll=ft.ScrollMode.AUTO,  # ruller selv, så knappene nederst ikke skjules
        expand=True,
    )


# Gjør at filen kan kjøres alene for testing: jobbkort (F6) -> Hva skjedde? (F7)
def main(page: ft.Page):
    page.title = "OneDev Felt – Hva skjedde?"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BAKGRUNN
    page.padding = 20

    tjeneste = JobService()
    jobber = tjeneste.hent_dagens_jobber()

    def vis(innhold: ft.Control):
        page.controls.clear()
        page.add(innhold)

    def vis_jobbkort(jobb: Job):
        vis(bygg_jobbkort(jobb, jobber.index(jobb) + 1, len(jobber),
                          on_tilbake=lambda: print("Tilbake til hjem"),
                          on_registrer=vis_hva_skjedde))

    def vis_hva_skjedde(jobb: Job):
        bilder: list[Bilde] = []
        notat = Notat()
        vis(bygg_hva_skjedde(jobb, on_tilbake=lambda: vis_jobbkort(jobb),
                             on_valgt=lambda hendelse: valgt(jobb, hendelse, bilder, notat),
                             bilder=bilder, notat=notat))

    def valgt(jobb: Job, hendelse: str, bilder: list[Bilde], notat: Notat):
        # Her åpnes F8 «Hva skjer videre?» når den er koblet på
        tekst = "" if notat.er_tomt() else " og tekst"
        page.show_dialog(ft.SnackBar(
            ft.Text(f"Valgt: {hendelse} med {len(bilder)} bilde(r){tekst}. "
                    "Neste skjerm (F8) kommer her.")
        ))
        vis_jobbkort(jobb)

    # Start på neste jobb som ikke er ferdig
    vis_jobbkort(tjeneste.hent_neste_jobb() or jobber[0])


if __name__ == "__main__":
    # Jobbene kommer fra databasen (F20): sørg for testjobber med dagens dato
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from backend.seed import ferske_testdata
    ferske_testdata()
    ft.run(main)
