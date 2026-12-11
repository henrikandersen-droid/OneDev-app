"""F13 Legge til bilde.
En «Bilde»-knapp der håndverkeren kan ta et bilde med kameraet eller
velge fra galleriet (f.eks. av skaden eller det ferdige arbeidet),
og se bildene som små forhåndsvisninger før registreringen sendes.

Kameraet bruker flet-camera, som virker på Android, iOS og i nettleser
(flet run --web). I vanlig PC-vindu kan man bare velge fra galleriet.
Bildene lagres foreløpig bare i minnet, ikke sendt noe sted.

Kan kjøres alene for testing:  python app/bilde.py
"""

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import flet as ft

from hjem import BAKGRUNN, MORK, ORANSJE

try:
    import flet_camera as ftc
except ImportError:  # appen skal virke selv om pakken mangler
    ftc = None

TILLATTE_ENDELSER = {".jpg", ".jpeg", ".png", ".heic", ".webp"}
MAKS_STORRELSE_MB = 10
MAKS_ANTALL = 5


@dataclass
class Bilde:
    navn: str
    sti: str | None  # filsti når bildet er valgt fra galleriet på PC
    storrelse: int  # bytes
    data: bytes | None = None  # selve bildet når det er tatt med kameraet


def sjekk_bilde(navn: str, storrelse: int) -> str | None:
    """Returnerer en feilmelding hvis bildet ikke kan brukes, ellers None."""
    if Path(navn).suffix.lower() not in TILLATTE_ENDELSER:
        return f"{navn}: bare bilder (jpg, png, heic, webp) kan legges til"
    if storrelse > MAKS_STORRELSE_MB * 1024 * 1024:
        return f"{navn}: bildet er større enn {MAKS_STORRELSE_MB} MB"
    return None


def legg_til_bilder(bilder: list[Bilde], nye: list[Bilde]) -> list[str]:
    """Legger gyldige bilder til i listen og returnerer feilmeldinger for resten."""
    feil = []
    for bilde in nye:
        melding = sjekk_bilde(bilde.navn, bilde.storrelse)
        if melding:
            feil.append(melding)
        elif bilde.sti and any(b.sti == bilde.sti for b in bilder):
            continue  # samme bilde er valgt fra før
        elif len(bilder) >= MAKS_ANTALL:
            feil.append(f"Du kan legge til maks {MAKS_ANTALL} bilder")
            break
        else:
            bilder.append(bilde)
    return feil


def bilde_fra_kamera(data: bytes, naa: datetime | None = None) -> Bilde:
    """Lager et Bilde av bytene kameraet returnerer."""
    navn = f"bilde_{(naa or datetime.now()):%Y%m%d_%H%M%S}.jpg"
    return Bilde(navn, None, len(data), data)


def kamera_tilgjengelig(page: ft.Page) -> bool:
    """Kameraet virker bare på mobil og i nettleser."""
    return ftc is not None and (
        page.web or page.platform in (ft.PagePlatform.ANDROID, ft.PagePlatform.IOS)
    )


# ---------- utseende ----------

def bilde_knapp(antall: int, on_click) -> ft.Container:
    """Den hvite «Bilde»-knappen fra prototypen, med antall valgte bilder."""
    ikon = ft.Icon(ft.Icons.PHOTO_CAMERA_OUTLINED, color=MORK, size=28)
    if antall:
        ikon = ft.Stack(
            [
                ikon,
                ft.Container(
                    content=ft.Text(str(antall), size=14, color=MORK,  # F37: minst 14 px tekst
                                    weight=ft.FontWeight.BOLD),
                    bgcolor=ORANSJE, width=22, height=22, border_radius=11,  # F37: større merke
                    alignment=ft.Alignment.CENTER, right=-10, top=-8,
                ),
            ],
            width=38, height=32,
        )
    return ft.Container(
        content=ft.Column(
            [ikon, ft.Text("Bilde", size=14, weight=ft.FontWeight.W_600, color=MORK)],
            spacing=4,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        bgcolor="white",
        width=96,
        height=96,
        border_radius=18,
        on_click=on_click,
    )


def forhandsvisning(bilde: Bilde, on_fjern) -> ft.Stack:
    """Et lite bilde med et kryss for å fjerne det."""
    return ft.Stack(
        [
            ft.Image(src=bilde.data or bilde.sti, width=88, height=88,  # F37: større bilde
                     fit=ft.BoxFit.COVER, border_radius=12),
            # F37: krysset var 22x22 px. Nå er trykkflaten 44x44 px (lett å treffe
            # med hansker), med en synlig rund knapp på 28 px øverst i hjørnet.
            ft.Container(
                content=ft.Container(
                    content=ft.Icon(ft.Icons.CLOSE, size=18, color="white"),
                    bgcolor=MORK, width=28, height=28, border_radius=14,
                    alignment=ft.Alignment.CENTER,
                ),
                width=44, height=44, alignment=ft.Alignment.TOP_RIGHT,
                padding=4, right=0, top=0,
                on_click=lambda e: on_fjern(bilde),
                tooltip=f"Fjern {bilde.navn}",
            ),
        ],
        width=88,
        height=88,
    )


def valg_meny(kamera_ok: bool, on_kamera, on_galleri) -> ft.BottomSheet:
    """Menyen som kommer opp når man trykker «Bilde»."""
    return ft.BottomSheet(
        content=ft.Container(
            content=ft.Column(
                [
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.PHOTO_CAMERA, color=ORANSJE),
                        title=ft.Text("Ta bilde", weight=ft.FontWeight.BOLD),
                        subtitle=None if kamera_ok else ft.Text(
                            "Kamera virker på mobil og i nettleser"),
                        disabled=not kamera_ok,
                        on_click=on_kamera,
                    ),
                    ft.ListTile(
                        leading=ft.Icon(ft.Icons.PHOTO_LIBRARY, color=ORANSJE),
                        title=ft.Text("Velg fra galleriet", weight=ft.FontWeight.BOLD),
                        on_click=on_galleri,
                    ),
                ],
                tight=True,
            ),
            padding=ft.Padding.symmetric(vertical=10),
        ),
    )


# ---------- logikk på skjermen ----------

async def apne_kamera(page: ft.Page, on_tatt):
    """Viser kameraet i et vindu. on_tatt(Bilde) kalles når bildet er tatt."""
    kamera = ftc.Camera(expand=True)
    melding = ft.Text("", color="#B42318")

    def lukk(e=None):
        page.pop_dialog()

    async def ta_bilde(e):
        try:
            data = await kamera.take_picture()
        except Exception:
            melding.value = "Klarte ikke å ta bildet. Prøv igjen."
            melding.update()
            return
        lukk()
        on_tatt(bilde_fra_kamera(data))

    page.show_dialog(ft.AlertDialog(
        modal=True,
        title=ft.Text("Ta bilde"),
        content=ft.Column(
            [ft.Container(kamera, width=320, height=420, border_radius=18,
                          bgcolor=MORK, clip_behavior=ft.ClipBehavior.HARD_EDGE),
             melding],
            tight=True,
        ),
        actions=[
            ft.TextButton("Avbryt", on_click=lukk),
            ft.Button("Ta bilde", icon=ft.Icons.CAMERA, bgcolor=ORANSJE,
                      color=MORK, on_click=ta_bilde),
        ],
    ))

    try:
        kameraer = await kamera.get_available_cameras()
        if not kameraer:
            raise RuntimeError("ingen kamera")
        # Bruk kameraet på baksiden av telefonen hvis det finnes
        bak = next((k for k in kameraer
                    if k.lens_direction == ftc.CameraLensDirection.BACK), kameraer[0])
        await kamera.initialize(bak, ftc.ResolutionPreset.HIGH, enable_audio=False)
    except Exception:
        melding.value = "Fant ikke noe kamera, eller appen fikk ikke tilgang."
        melding.update()


def bygg_bilder(bilder: list[Bilde], on_endret=None,
                knapp_plass: ft.Container | None = None) -> ft.Column:
    """Bilde-knapp + forhåndsvisninger. `bilder` oppdateres direkte.
    Med `knapp_plass` tegnes knappen der i stedet (f.eks. ved siden av
    Skriv og mikrofonen), og seksjonen viser bare bildene."""
    seksjon = ft.Column(spacing=10)
    feilmelding = ft.Text("", size=14, color="#B42318", visible=False)

    def tegn():
        knapp = bilde_knapp(len(bilder), vis_meny)
        forhandsvisninger = [forhandsvisning(b, fjern) for b in bilder]
        if knapp_plass is not None:
            knapp.width = None  # like bred som Skriv og Snakk ved siden av
            knapp_plass.content = knapp
            rad = ft.Row(forhandsvisninger, spacing=10, wrap=True,
                         visible=bool(bilder))
        else:
            rad = ft.Row([knapp, *forhandsvisninger], spacing=10, wrap=True)
        seksjon.controls = [rad, feilmelding]

    def oppdater():
        tegn()
        seksjon.update()
        if knapp_plass is not None:
            knapp_plass.update()
        if on_endret:
            on_endret(bilder)

    def legg_til(nye: list[Bilde]):
        feil = legg_til_bilder(bilder, nye)
        feilmelding.value = "\n".join(feil)
        feilmelding.visible = bool(feil)
        oppdater()

    def fjern(bilde: Bilde):
        bilder.remove(bilde)
        feilmelding.visible = False
        oppdater()

    async def fra_galleri(e):
        seksjon.page.pop_dialog()
        filer = await ft.FilePicker().pick_files(
            dialog_title="Velg bilde",
            file_type=ft.FilePickerFileType.IMAGE,
            allow_multiple=True,
            with_data=seksjon.page.web,  # i nettleser finnes ingen filsti
        )
        if filer:  # tom liste = brukeren avbrøt
            legg_til([Bilde(f.name, f.path, f.size, f.bytes) for f in filer])

    async def fra_kamera(e):
        seksjon.page.pop_dialog()
        await apne_kamera(seksjon.page, lambda b: legg_til([b]))

    def vis_meny(e):
        page = seksjon.page
        page.show_dialog(valg_meny(kamera_tilgjengelig(page), fra_kamera, fra_galleri))

    tegn()
    return seksjon


# Gjør at filen kan kjøres alene for testing
def main(page: ft.Page):
    page.title = "OneDev Felt – Legg til bilde"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BAKGRUNN
    page.padding = 20

    bilder: list[Bilde] = []
    page.add(
        ft.Text("Legg til bilde", size=30, weight=ft.FontWeight.BOLD),
        ft.Text("Ta bilde av skaden eller det ferdige arbeidet.",
                size=16, color="#666666"),  # F37: mørkere grå, kontrast 5.1:1 (krav 4.5:1)
        bygg_bilder(bilder, on_endret=lambda b: print(f"{len(b)} bilde(r) valgt")),
    )


if __name__ == "__main__":
    ft.run(main)
