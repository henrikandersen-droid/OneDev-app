"""F28: Varsel når montøren drar fra kunden – skjerm med simulering.
GPS virker ikke på PC, så vi simulerer posisjonen med knapper.
«Registrer nå» åpner jobbkortet fra F6 (Lina)."""
import flet as ft

from hanske import maal

from avstand import avstand_meter, skal_varsle
from geokoding import finn_koordinater
from job_service import JobService
from jobbkort import bygg_jobbkort
from posisjon import Posisjonslager
from innstillinger_lager import Innstillinger  # F44


def main(page: ft.Page):
    page.title = "F28 – Varsel når jeg drar fra kunden"
    page.theme_mode = ft.ThemeMode.LIGHT

    jobb = JobService().hent_neste_jobb()
    if jobb is None:
        page.add(ft.Text("Ingen jobber i dag"))
        return

    kunde_pos = finn_koordinater(jobb.adresse)  # bare adressen sendes, ikke kundenavnet
    deling_pa = Posisjonslager().deling_på       # bryteren fra F15 (Marius)
    innstillinger = Innstillinger()                     # F44: valgene fra Innstillinger
    varsel_pa = innstillinger.hent("varsel_naar_jeg_drar")
    grense = innstillinger.hent("varsel_avstand_meter")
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

    # ---------- skjermene ----------

    def vis_hovedskjerm():
        oppdater_status()
        page.controls.clear()
        page.add(
            ft.Text("Neste jobb", size=20, weight=ft.FontWeight.BOLD),
            ft.Text(f"{jobb.kunde} – {jobb.adresse}"),
            status_tekst,
            avstand_tekst,
            ft.Divider(),
            ft.Text("Simulering (GPS virker ikke på PC):"),
            ft.Button("1. Jeg er hos kunden", on_click=hos_kunden, height=maal().trykk_min),
            ft.Button("2. Jeg kjører bort", on_click=kjorer_bort, height=maal().trykk_min),
        )

    def vis_jobbkort():
        """Åpner jobbkortet fra F6 for jobben varselet gjelder."""
        jobber = JobService().hent_dagens_jobber()
        nummer = jobber.index(jobb) + 1 if jobb in jobber else 0
        page.controls.clear()
        page.add(bygg_jobbkort(
            jobb, nummer, len(jobber),
            on_tilbake=vis_hovedskjerm,
            on_registrer=jobb_registrert,
        ))
        page.update()

    # ---------- varselet ----------

    def vis_varsel():
        page.show_dialog(ft.AlertDialog(
            title=ft.Text("Du har ikke registrert jobben"),
            content=ft.Text(f"{jobb.kunde}\n{jobb.adresse}"),
            actions=[
                ft.TextButton("Senere", on_click=senere, height=maal().trykk_min),
                ft.Button("Registrer nå", on_click=registrer_naa, height=maal().trykk_min),
            ],
        ))

    def senere(e):
        page.pop_dialog()

    def registrer_naa(e):
        page.pop_dialog()
        vis_jobbkort()

    def jobb_registrert(j):
        """Kalles når montøren trykker Registrer på jobbkortet."""
        tilstand["registrert"] = True
        vis_hovedskjerm()
        page.show_dialog(ft.SnackBar(ft.Text(f"Jobben hos {j.kunde} er registrert")))
        page.update()

    # ---------- posisjon ----------

    def ny_posisjon(min_pos):
        if kunde_pos is None:
            avstand_tekst.value = "Fant ikke kundens adresse"
            page.update()
            return
        meter = avstand_meter(*kunde_pos, *min_pos)
        avstand_tekst.value = f"Avstand til kunden: {meter:.0f} m"
        if meter <= grense:
            tilstand["har_vaert_der"] = True
            tilstand["varslet"] = False  # nytt besøk kan gi nytt varsel
        if varsel_pa and not tilstand["varslet"] and skal_varsle(
            kunde_pos, min_pos, tilstand["har_vaert_der"],
            tilstand["registrert"], deling_pa, grense,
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

    vis_hovedskjerm()


if __name__ == "__main__":
    ft.run(main)