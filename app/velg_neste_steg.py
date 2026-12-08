"""
Brukerhistorie (F8):
    Som håndverker vil jeg velge neste steg (Ring fredag / Ny avtale / Ingenting mer),
    slik at kontoret vet hva de skal gjøre.

Akseptansekriterier:
    1. Tre valg vises
    2. «Registrer» er grå til noe er valgt
    3. Hele registreringen tar maks 4 trykk fra jobbkortet

Kjør alene:      flet run app/velg_neste_steg.py
Kjør i appen:    flet run app/main.py   (main.py kaller vis_velg_neste_steg)
"""

import json
import time
import urllib.request

import flet as ft

# Valgene håndverkeren kan gjøre (tekst, ikon).
HVA_SKJEDDE = [("Ferdig", "✅"), ("Ikke hjemme", "🚪"), ("Ring tilbake", "📞")]
NESTE_STEG = [("Ring fredag", "📅"), ("Ny avtale", "🔁"), ("Ingenting mer", "✔️")]

# Testjobb (oppdiktet kunde, ingen ekte persondata)
JOBB = {"id": 2, "nr": 2, "av": 5, "kunde": "Kari Nordmann", "adresse": "Storgata 12",
        "oppdrag": "Bytte vindu, kjøkken", "tid": "10:00-11:30"}

SERVER = "http://localhost:8000/api/registrer"

# Farger
BG = "#f5f5f4"
INK = "#1c1917"
MUTED = "#78716c"
KORT = "#ffffff"
LINJE = "#e7e5e4"
ACCENT = "#f59e0b"
ACCENT_SKYGGE = "#b45309"
AMBER = "#d97706"
GROENN = "#16a34a"
ROED = "#dc2626"
VALGT_BG = "#fffbeb"
GRAA_KNAPP = "#d6d3d1"
GRAA_TEKST = "#a8a29e"


def send_til_kontoret(data: dict) -> bool:
    """Sender registreringen til tommeltrykk sin app.py. True hvis det gikk bra."""
    try:
        forespørsel = urllib.request.Request(
            SERVER,
            data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(forespørsel, timeout=2)
        return True
    except OSError:  # serveren kjører ikke
        return False


# ---------- byggeklosser som ligner prototypen ----------

def overskrift(tekst):
    return ft.Text(tekst, size=28, weight=ft.FontWeight.BOLD, color=INK)


def dempet(tekst):
    return ft.Text(tekst, size=16, color=MUTED)


def tilbake_knapp(on_click):
    return ft.Container(ft.Text(" Tilbake", size=16, color=MUTED),
                        on_click=on_click, padding=ft.Padding.symmetric(vertical=4))


def stor_knapp(tekst, on_click, aktiv=True):
    """Stor oransje knapp med «3D»-skygge. Grå og uten klikk når den ikke er aktiv."""
    return ft.Container(
        content=ft.Text(tekst, size=24, weight=ft.FontWeight.W_800,
                        color=INK if aktiv else GRAA_TEKST),
        alignment=ft.Alignment.CENTER,
        height=72,
        border_radius=20,
        bgcolor=ACCENT if aktiv else GRAA_KNAPP,
        shadow=ft.BoxShadow(blur_radius=0, color=ACCENT_SKYGGE, offset=ft.Offset(0, 4))
        if aktiv else None,
        on_click=on_click if aktiv else None,
        ink=aktiv,
    )


def valg_kort(tekst, ikon, on_click, valgt=False):
    """Hvitt kort med ikon. Valgt kort får svart ramme og lys gul bakgrunn."""
    return ft.Container(
        content=ft.Row([
            ft.Container(ft.Text(ikon, size=30), width=40, alignment=ft.Alignment.CENTER),
            ft.Text(tekst, size=22, weight=ft.FontWeight.BOLD, color=INK),
        ], spacing=16),
        bgcolor=VALGT_BG if valgt else KORT,
        border=ft.Border.all(3, INK if valgt else ft.Colors.TRANSPARENT),
        border_radius=20,
        padding=18,
        height=76,
        on_click=on_click,
        ink=True,
    )


def felt(etikett, verdi):
    return ft.Container(
        content=ft.Column([
            ft.Text(etikett.upper(), size=13, color=MUTED),
            ft.Text(verdi, size=20, weight=ft.FontWeight.W_600, color=INK),
        ], spacing=2),
        padding=ft.Padding.symmetric(vertical=12),
        border=ft.Border.only(bottom=ft.BorderSide(1, LINJE)),
    )


def vis_velg_neste_steg(page: ft.Page):
    """Tegner flyten jobbkort → hva skjedde → hva videre → grønn hake på siden."""
    tilstand = {"antall_trykk": 0, "hva_skjedde": None, "neste_steg": None,
                "registrer_trykket": None}

    # Innholdet fyller hele appskjermen (ingen telefonramme, det er mobilen selv)
    page.bgcolor = BG
    page.theme_mode = ft.ThemeMode.LIGHT  # lys, som prototypen (ellers blir tekst hvit i mørk modus)
    innhold = ft.Column(spacing=12, expand=True,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
    page.add(ft.SafeArea(ft.Container(innhold, padding=ft.Padding.only(left=8, right=8, bottom=16)),
                         expand=True))

    def tegn(*kontroller):
        innhold.controls = list(kontroller)
        page.update()

    def trykk():
        tilstand["antall_trykk"] += 1

    def bunn(knapp):
        # Skyver knappen ned til bunnen av skjermen
        return ft.Container(knapp, expand=True, alignment=ft.Alignment.BOTTOM_CENTER)

    # ---------- skjerm 1: jobbkort ----------
    def vis_jobbkort(e=None):
        def registrer_trykket(e):
            trykk()  # trykk 1
            if tilstand["registrer_trykket"] is None:
                tilstand["registrer_trykket"] = time.monotonic()
            vis_hva_skjedde()

        tegn(
            ft.Text(f'NÅ: JOBB {JOBB["nr"]} AV {JOBB["av"]}', size=14,
                    weight=ft.FontWeight.W_800, color=AMBER),
            overskrift(JOBB["kunde"]),
            felt("Adresse", JOBB["adresse"]),
            felt("Oppdrag", JOBB["oppdrag"]),
            felt("Tidsrom", JOBB["tid"]),
            bunn(stor_knapp("👍 Registrer", registrer_trykket)),
        )

    # ---------- skjerm 2: hva skjedde? ----------
    def vis_hva_skjedde(e=None):
        def velg(valg):
            trykk()  # trykk 2
            tilstand["hva_skjedde"] = valg
            tilstand["neste_steg"] = None  # ingenting valgt når neste skjerm åpnes
            vis_neste_steg()

        mikrofon = ft.Container(
            content=ft.Row([ft.Text("🎙️", size=26),
                            ft.Text("Hold inne for å snakke", size=18,
                                    weight=ft.FontWeight.W_600, color="#ffffff")],
                           alignment=ft.MainAxisAlignment.CENTER, spacing=12),
            bgcolor=INK, border_radius=20, height=76,
            on_long_press=lambda e: velg("Talemelding"),  # simulert tale, som i prototypen
        )
        tegn(
            tilbake_knapp(vis_jobbkort),
            overskrift("Hva skjedde?"),
            dempet(f'{JOBB["kunde"]} · {JOBB["oppdrag"]}'),
            *[valg_kort(t, i, lambda e, t=t: velg(t)) for t, i in HVA_SKJEDDE],
            bunn(mikrofon),
        )

    # ---------- skjerm 3: hva skjer videre? (denne brukerhistorien) ----------
    def vis_neste_steg(e=None):
        def velg(valg):
            trykk()  # trykk 3
            tilstand["neste_steg"] = valg
            vis_neste_steg()  # tegner på nytt: valgt kort får ramme, knappen blir oransje

        valgt = tilstand["neste_steg"]
        tegn(
            tilbake_knapp(vis_hva_skjedde),
            overskrift("Hva skjer videre?"),
            dempet(f'{JOBB["kunde"]}: {tilstand["hva_skjedde"]}'),
            # Kriterium 1: tre valg vises (bare ett kan være valgt)
            *[valg_kort(t, i, lambda e, t=t: velg(t), valgt=(t == valgt))
              for t, i in NESTE_STEG],
            # Kriterium 2: «Registrer» er grå til noe er valgt
            bunn(stor_knapp("Registrer", lambda e: registrer(), aktiv=valgt is not None)),
        )

    def registrer():
        trykk()  # trykk 4
        sekunder = time.monotonic() - (tilstand["registrer_trykket"] or time.monotonic())
        data = {
            "jobb_id": JOBB["id"],
            "kunde": JOBB["kunde"],
            "hva_skjedde": tilstand["hva_skjedde"],
            "hva_videre": tilstand["neste_steg"],
            "antall_trykk": tilstand["antall_trykk"],
            "sek_registrer_til_hake": f"{sekunder:.1f}",
        }
        vis_ferdig(data, sekunder, send_til_kontoret(data))

    # ---------- skjerm 4: grønn hake ----------
    def vis_ferdig(data, sekunder, sendt):
        def start_på_nytt(e):
            tilstand.update(antall_trykk=0, hva_skjedde=None, neste_steg=None,
                            registrer_trykket=None)
            vis_jobbkort()

        tegn(
            ft.Container(expand=True),
            ft.Row([ft.Container(
                ft.Icon(ft.Icons.CHECK_ROUNDED, color="#ffffff", size=90),
                width=150, height=150, bgcolor=GROENN,
                shape=ft.BoxShape.CIRCLE, alignment=ft.Alignment.CENTER,
            )], alignment=ft.MainAxisAlignment.CENTER),
            ft.Text(f"Registrert på {max(1, round(sekunder))} sek", size=30,
                    weight=ft.FontWeight.W_800, color=INK, text_align=ft.TextAlign.CENTER),
            ft.Text(f'{data["hva_skjedde"]} → {data["hva_videre"]} · {data["antall_trykk"]} trykk',
                    size=16, color=MUTED, text_align=ft.TextAlign.CENTER),
            ft.Text("Kontoret er oppdatert – ingen trenger å ringe." if sendt
                    else "Fikk ikke kontakt med kontoret (kjører app.py?)",
                    size=16, color=MUTED if sendt else ROED,
                    text_align=ft.TextAlign.CENTER),
            ft.Container(height=40),
            stor_knapp("Neste jobb ›", start_på_nytt),
            ft.Container(expand=True),
        )

    vis_jobbkort()


def main(page: ft.Page):
    page.title = "OneDev Felt – Velg neste steg"
    page.window.width = 390   # omtrent mobilstørrelse når den kjøres på PC
    page.window.height = 800
    vis_velg_neste_steg(page)


if __name__ == "__main__":
    ft.run(main)
