"""

Brukerhistorie (F8):
    Som håndverker vil jeg velge neste steg (Ring fredag / Ny avtale / Ingenting mer),
    slik at kontoret vet hva de skal gjøre.

Akseptansekriterier:
    1. Tre valg vises
    2. «Registrer» er grå til noe er valgt
    3. Hele registreringen tar maks 4 trykk fra jobbkortet

Utseendet følger tommeltrykk-prototypen (static/index.html): lys bakgrunn, store
oransje knapper, hvite valgkort med ikon, svart ramme rundt valgt kort og grønn hake.

Kjør alene:      flet run app/velg_neste_steg.py
Kjør i appen:    flet run app/main.py   (main.py kaller vis_velg_neste_steg)

Jobben hentes fra JobService (F1), og registreringen sendes til gruppens API (F27):
    uvicorn api:app --reload        (fra rotmappen, i et eget terminalvindu)
Uten API-et virker skjermene som vanlig, men kvitteringen sier at kontoret ikke fikk
beskjed. Kontoret ser registreringen i hub.py.
"""

import json
import time
import urllib.request
from datetime import datetime, time as klokkeslett, timedelta, timezone
from urllib.error import URLError

import flet as ft

from job_service import JobService
from models import Job
from backend import database as db
from backend.models import HvaSkjedde, Videre
from job_service import STANDARD_MONTOR_ID

# Valgene håndverkeren kan gjøre (tekst, ikon). Endre her hvis dere vil ha andre valg.
HVA_SKJEDDE = [("Ferdig", "✅"), ("Ikke hjemme", "🚪"), ("Ring tilbake", "📞")]
NESTE_STEG = [("Ring fredag", "📅"), ("Ny avtale", "🔁"), ("Ingenting mer", "✔️")]

# Samme adresse som hub.py bruker (127.0.0.1, ikke localhost: på Windows tar localhost ca. 2 sek ekstra)
API_URL = "http://127.0.0.1:8000/registreringer"

# Farger fra prototypen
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


def hent_naavaerende_jobb(registrerte: set[str]) -> tuple[Job | None, int, int]:
    """Første jobb i dag som ikke er ferdig eller registrert, og nummeret (nr, av)."""
    jobber = JobService().hent_dagens_jobber()
    for nr, jobb in enumerate(jobber, start=1):
        if jobb.status != "ferdig" and jobb.id not in registrerte:
            return jobb, nr, len(jobber)
    return None, 0, len(jobber)


def lag_registrering(jobb: Job, hva_skjedde: str, neste_steg: str) -> dict:
    """Bygger data med samme felt som Jobbregistrering i api.py."""
    return {
        "kunde": jobb.kunde,
        "adresse": jobb.adresse,
        "jobb": f"{jobb.id} – {jobb.type}",
        "status": hva_skjedde,
        "neste_handling": neste_steg,
    }


def send_til_kontoret(registrering: dict) -> bool:
    """Sender registreringen til API-et (POST /registreringer). True hvis det gikk bra."""
    try:
        forespørsel = urllib.request.Request(
            API_URL,
            data=json.dumps(registrering).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(forespørsel, timeout=2):
            return True
    except (URLError, OSError) as feil:  # API-et kjører ikke, eller svarte med feil
        print("Kunne ikke sende registrering:", feil)
        return False

# F9: knappetekstene i appen -> verdiene databasen bruker
TIL_HVA_SKJEDDE = {"Ferdig": HvaSkjedde.FERDIG, "Ikke hjemme": HvaSkjedde.IKKE_HJEMME,
                   "Ring tilbake": HvaSkjedde.RING_TILBAKE}
TIL_VIDERE = {"Ring fredag": Videre.RING_KUNDEN, "Ny avtale": Videre.NY_AVTALE,
              "Ingenting mer": Videre.INGENTING_MER}


def neste_fredag_kl_9() -> datetime:
    """Fristen for «Ring fredag» (brukes av F24). Lagres i UTC, som resten av backend."""
    idag = datetime.now()
    dager = (4 - idag.weekday()) % 7 or 7          # 4 = fredag. Er det fredag i dag: neste uke
    fredag = datetime.combine(idag.date() + timedelta(days=dager), klokkeslett(9))
    return fredag.astimezone().astimezone(timezone.utc)


def lagre_lokalt(jobb: Job, hva_skjedde: str, neste_steg: str, sekunder: float):
    """F9: Lagrer registreringen i databasen. Kaster feil hvis det ikke gikk."""
    return db.lagre_registrering(
        jobb_id=int(jobb.id.removeprefix("J-")),       # "J-3" -> 3
        bruker_id=STANDARD_MONTOR_ID,
        hva_skjedde=TIL_HVA_SKJEDDE[hva_skjedde],
        videre=TIL_VIDERE[neste_steg],
        videre_tidspunkt=neste_fredag_kl_9() if neste_steg == "Ring fredag" else None,
        sekunder_brukt=max(1, round(sekunder)),
    )


# ---------- byggeklosser som ligner prototypen ----------

def overskrift(tekst):
    return ft.Text(tekst, size=28, weight=ft.FontWeight.BOLD, color=INK)


def dempet(tekst):
    return ft.Text(tekst, size=16, color=MUTED)


def tilbake_knapp(on_click):
    return ft.Container(ft.Text("‹ Tilbake", size=16, color=MUTED),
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
                "registrer_trykket": None, "jobb": None,
                "registrerte": set()}  # jobb-id-er som er registrert i denne økta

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
        jobb, nr, antall = hent_naavaerende_jobb(tilstand["registrerte"])
        tilstand["jobb"] = jobb
        if jobb is None:
            tegn(overskrift("Ingen flere jobber i dag"),
                 dempet(f"Alle {antall} jobber er ferdige."))
            return

        def registrer_trykket(e):
            trykk()  # trykk 1
            if tilstand["registrer_trykket"] is None:
                tilstand["registrer_trykket"] = time.monotonic()
            vis_hva_skjedde()

        tegn(
            ft.Text(f"NÅ: JOBB {nr} AV {antall}", size=14,
                    weight=ft.FontWeight.W_800, color=AMBER),
            overskrift(jobb.kunde),
            felt("Adresse", jobb.adresse),
            felt("Oppdrag", jobb.type),
            felt("Tidspunkt", f"{jobb.tidspunkt:%H:%M}"),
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
            dempet(f'{tilstand["jobb"].kunde} · {tilstand["jobb"].type}'),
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
            dempet(f'{tilstand["jobb"].kunde}: {tilstand["hva_skjedde"]}'),
            # Kriterium 1: tre valg vises (bare ett kan være valgt)
            *[valg_kort(t, i, lambda e, t=t: velg(t), valgt=(t == valgt))
              for t, i in NESTE_STEG],
            # Kriterium 2: «Registrer» er grå til noe er valgt
            bunn(stor_knapp("Registrer", lambda e: registrer(), aktiv=valgt is not None)),
        )

    def registrer():
        trykk()  # trykk 4
        sekunder = time.monotonic() - (tilstand["registrer_trykket"] or time.monotonic())
        jobb = tilstand["jobb"]

        # F9: lagre først – den grønne haken vises bare hvis lagringen lyktes
        try:
            reg = lagre_lokalt(jobb, tilstand["hva_skjedde"], tilstand["neste_steg"], sekunder)
        except Exception as feil:
            print("Lagring feilet:", type(feil).__name__)   # ingen kundedata i loggen
            tilstand["antall_trykk"] -= 1                     # trykket telles ikke
            page.show_dialog(ft.SnackBar(ft.Text("Kunne ikke lagre. Prøv igjen."),
                                        bgcolor=ROED))
            return

        tilstand["reg_id"] = reg.id                           # F10 trenger denne for «Angre»
        tilstand["registrerte"].add(jobb.id)
        registrering = lag_registrering(jobb, tilstand["hva_skjedde"], tilstand["neste_steg"])
        status = vis_ferdig(registrering, sekunder)

        def send():
            sendt = send_til_kontoret(registrering)
            status.value = ("Kontoret er oppdatert – ingen trenger å ringe." if sendt
                            else "Fikk ikke kontakt med kontoret (kjører API-et?)")
            status.color = MUTED if sendt else ROED
            page.update()

        page.run_thread(send)

    # ---------- skjerm 4: grønn hake ----------
    def vis_ferdig(data, sekunder):
        status = ft.Text("Lagret · sender til kontoret …", size=16, color=MUTED,
                         text_align=ft.TextAlign.CENTER)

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
            ft.Text(f'{data["status"]} → {data["neste_handling"]} · {tilstand["antall_trykk"]} trykk',
                    size=16, color=MUTED, text_align=ft.TextAlign.CENTER),
            status,
            ft.Container(height=40),
            stor_knapp("Neste jobb ›", start_på_nytt),
            ft.Container(expand=True),
        )
        return status

    vis_jobbkort()


def main(page: ft.Page):
    page.title = "OneDev Felt – Velg neste steg"
    page.window.width = 390   # omtrent mobilstørrelse når den kjøres på PC
    page.window.height = 800
    vis_velg_neste_steg(page)


if __name__ == "__main__":
    ft.run(main)
