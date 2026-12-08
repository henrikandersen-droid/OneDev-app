"""F22: Montøren ser svar fra kontoret i appen, f.eks. «Ny tid er booket».
Montøren kan ringe kunden eller få veibeskrivelse rett fra svaret."""
import sys
from datetime import date
from pathlib import Path

import flet as ft

# Gjør backend/ tilgjengelig når appen startes fra app-mappen (samme som job_service.py).
sys.path.append(str(Path(__file__).resolve().parent.parent))

from backend import database as db
from backend.models import HvaSkjedde, Videre
from hjem import MORK, ORANSJE
from veibeskrivelse import lag_veibeskrivelse_url

# Ola (fra testdataene). Byttes ut når vi får innlogging.
STANDARD_MONTOR_ID = 1

# Samme tekster som montøren valgte i registreringen
HVA_SKJEDDE_TEKST = {
    HvaSkjedde.FERDIG: "Ferdig",
    HvaSkjedde.IKKE_HJEMME: "Ikke hjemme",
    HvaSkjedde.RING_TILBAKE: "Ring tilbake",
}
VIDERE_TEKST = {
    Videre.INGENTING_MER: "Ingenting mer",
    Videre.RING_KUNDEN: "Ring kunden",
    Videre.NY_AVTALE: "Ny avtale",
}


def full_adresse(kunde) -> str:
    """Gateadresse med postnummer og sted, hvis vi har det."""
    adresse = kunde.gateadresse
    if kunde.postnummer or kunde.sted:
        adresse += f", {kunde.postnummer or ''} {kunde.sted or ''}".rstrip()
    return adresse


def svar_kort(svar, registrering) -> ft.Container:
    """Ett svar: hva montøren registrerte, teksten fra kontoret, kunden og knapper."""
    kunde = registrering.jobb.kunde
    tid = db.lokal_tid(svar.tidspunkt).strftime("%d.%m kl. %H:%M")
    registrert = (f"Du registrerte: {HVA_SKJEDDE_TEKST[registrering.hva_skjedde]}"
                  f". Neste steg: {VIDERE_TEKST[registrering.videre]}")

    knapper = []
    if kunde.telefon:
        # Åpner telefonappen med nummeret ferdig utfylt
        knapper.append(ft.Button(
            "Ring kunden", icon=ft.Icons.PHONE,
            bgcolor=ORANSJE, color=MORK,
            url=f"tel:{kunde.telefon.replace(' ', '')}",
        ))
    # F3: åpner Google Maps med kjørerute til kunden
    knapper.append(ft.OutlinedButton(
        "Veibeskrivelse", icon=ft.Icons.DIRECTIONS,
        url=lag_veibeskrivelse_url(full_adresse(kunde)),
    ))

    innhold = [
        ft.Row(
            [
                ft.Icon(ft.Icons.MARK_CHAT_READ_OUTLINED, color=ORANSJE, size=20),
                ft.Text(f"FRA KONTORET · {tid}", size=13, color="#777777",
                        weight=ft.FontWeight.BOLD),
            ],
            spacing=8,
        ),
        ft.Text(svar.tekst, size=20, weight=ft.FontWeight.BOLD),
        ft.Text(registrert, size=14, color="#777777"),
        ft.Text(kunde.navn, size=16, weight=ft.FontWeight.W_600),
        ft.Text(full_adresse(kunde) + (f" · {kunde.telefon}" if kunde.telefon else ""),
                size=14, color="#777777"),
        ft.Row(knapper, spacing=10, wrap=True),
    ]
    if not kunde.telefon:
        innhold.append(ft.Text("Kunden har ikke telefonnummer registrert",
                               size=14, color="#777777"))

    if not svar.lest:
        # Ulest svar: oransje «NY»-merke og oransje kant
        innhold[0].controls.append(ft.Container(
            ft.Text("NY", size=12, color=MORK, weight=ft.FontWeight.BOLD),
            bgcolor=ORANSJE, padding=ft.Padding.symmetric(horizontal=8, vertical=2),
            border_radius=8,
        ))

    return ft.Container(
        content=ft.Column(innhold, spacing=6),
        bgcolor="white",
        padding=18,
        border_radius=18,
        border=None if svar.lest else ft.Border.all(2, ORANSJE),
    )


def overskrift(tekst: str) -> ft.Text:
    return ft.Text(tekst, size=14, color="#777777", weight=ft.FontWeight.BOLD)


def bygg_svar_fra_kontoret(bruker_id: int = STANDARD_MONTOR_ID) -> ft.Column:
    """Siden «Hendelser»: alle svar fra kontoret til montøren, delt i «I dag» og «Tidligere»."""
    db.opprett_database()
    alle_svar = db.hent_svar_til_montor(bruker_id)   # nyeste først

    innhold = [ft.Text("Svar fra kontoret", size=26, weight=ft.FontWeight.BOLD)]
    nye = sum(1 for s, r in alle_svar if not s.lest)
    if nye:
        innhold.append(ft.Text(f"{nye} nye svar", size=16, color=ORANSJE,
                               weight=ft.FontWeight.BOLD))
    if not alle_svar:
        innhold.append(ft.Text("Ingen svar fra kontoret ennå.", size=16, color="#777777"))
        return ft.Column(innhold, spacing=12, scroll=ft.ScrollMode.AUTO)

    i_dag = [(s, r) for s, r in alle_svar if db.lokal_tid(s.tidspunkt).date() == date.today()]
    tidligere = [(s, r) for s, r in alle_svar if db.lokal_tid(s.tidspunkt).date() != date.today()]

    if i_dag:
        innhold.append(overskrift("I DAG"))
        innhold += [svar_kort(s, r) for s, r in i_dag]
    if tidligere:
        innhold.append(overskrift("TIDLIGERE"))
        innhold += [svar_kort(s, r) for s, r in tidligere]

    # Svarene er nå vist, så neste gang er de ikke nye lenger
    db.marker_svar_som_lest([s.id for s, r in alle_svar if not s.lest])

    return ft.Column(innhold, spacing=12, scroll=ft.ScrollMode.AUTO)


def main(page: ft.Page):
    page.title = "F22 - Svar fra kontoret"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = "#F4F4F4"
    page.padding = 20
    page.add(bygg_svar_fra_kontoret())


if __name__ == "__main__":
    ft.run(main)
