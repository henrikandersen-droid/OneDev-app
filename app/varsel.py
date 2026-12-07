"F28 del 2 av 4: Her legger vi til varsling på når montøren drar fra kunden med en skjer ilustrasjon/simulering"
"GPS virker ikke på pcen så vi simulerer posijonen med knapper mann trykker på "

import flet as ft 

from avstand import GRENSE_METER, avstand_meter, skal_varsle
from geokoding import finn_koordinater
from job_service import JobService
from posisjon import Posisjonslager

def main(page: ft.Page):
    page.title = "F28 – Varsel når jeg drar fra kunden"
    page.theme_mode = ft.ThemeMode.LIGHT

    jobb = JobService().hent_neste_jobb()
    if jobb is None:
        page.add(ft.Text("Ingen jobber i dag"))
        return

    kunde_pos = finn_koordinater(jobb.adresse)  # bare adressen sendes, ikke kundenavnet
    deling_pa = Posisjonslager().deling_på       # bryteren fra F15
    tilstand = {
        "har_vaert_der": False,
        "registrert": jobb.status == "ferdig",
        "varslet": False,
    }

    avstand_tekst = ft.Text("Avstand til kunden: –")
    status_tekst = ft.Text()

    def oppdater_status():
        status_tekst.value = (
            f"Posisjonsdeling: {'på' if deling_pa else 'av'} · "
            f"Registrert: {'ja' if tilstand['registrert'] else 'nei'}"
        )

    def registrer_naa(e):
        tilstand["registrert"] = True
        page.pop_dialog()
        oppdater_status()
        page.show_dialog(ft.SnackBar(ft.Text("Jobbkortet kobles på i neste steg")))
        page.update()

    def senere(e):
        page.pop_dialog()

    def vis_varsel():
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Du har ikke registrert jobben"),
            content=ft.Text(f"{jobb.kunde}\n{jobb.adresse}"),
            actions=[
                ft.TextButton("Senere", on_click=senere),
                ft.Button("Registrer nå", on_click=registrer_naa),
            ],
        ))

    def ny_posisjon(min_pos):
        if kunde_pos is None:
            avstand_tekst.value = "Fant ikke kundens adresse"
            page.update()
            return
        meter = avstand_meter(*kunde_pos, *min_pos)
        avstand_tekst.value = f"Avstand til kunden: {meter:.0f} m"
        if meter <= GRENSE_METER:
            tilstand["har_vaert_der"] = True
            tilstand["varslet"] = False  # nytt besøk kan gi nytt varsel
        if not tilstand["varslet"] and skal_varsle(
            kunde_pos, min_pos, tilstand["har_vaert_der"],
            tilstand["registrert"], deling_pa,
        ):
            tilstand["varslet"] = True  # varsle bare én gang
            vis_varsel()
        page.update()

    def hos_kunden(e):
        if kunde_pos:
            ny_posisjon(kunde_pos)

    def kjorer_bort(e):
        if kunde_pos:
            ny_posisjon((kunde_pos[0] + 0.005, kunde_pos[1]))  # ca. 550 m unna

    oppdater_status()
    page.add(
        ft.Text("Neste jobb", size=20, weight=ft.FontWeight.BOLD),
        ft.Text(f"{jobb.kunde} – {jobb.adresse}"),
        status_tekst,
        avstand_tekst,
        ft.Divider(),
        ft.Text("Simulering (GPS virker ikke på PC):"),
        ft.Button("1. Jeg er hos kunden", on_click=hos_kunden),
        ft.Button("2. Jeg kjører bort", on_click=kjorer_bort),
    )


if __name__ == "__main__":
    ft.run(main)