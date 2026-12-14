"""F10: Angre registrering de første 5 sekundene.
Bruker angre_registrering() fra backend (F20, Sebastien), som sjekker
at det er egen registrering og at det har gått under 5 sekunder.
Kobles inn i kvitteringen til F8 (Aya) når den er merget."""
import asyncio

import flet as ft

import job_service  # gjør backend/ tilgjengelig
from backend import database as db
from backend.database import ANGRE_SEKUNDER
from backend.models import HvaSkjedde, JobbStatus

MONTOR_ID = 1  # Ola, til vi har innlogging


def main(page: ft.Page):
    page.title = "F10 – Angre registrering"
    page.theme_mode = ft.ThemeMode.LIGHT

    def finn_aktiv_jobb():
        for jobb in db.hent_dagens_jobber(MONTOR_ID):
            if jobb.status == JobbStatus.NAA:
                return jobb
        return None

    def vis_start():
        page.controls.clear()
        jobb = finn_aktiv_jobb()
        if jobb is None:
            page.add(ft.Text("Ingen jobb å registrere"))
        else:
            page.add(
                ft.Text("Jobb nå", size=20, weight=ft.FontWeight.BOLD),
                ft.Text(f"{jobb.kunde.navn} – {jobb.oppdrag}"),
                ft.Button("Registrer «Ferdig»", on_click=lambda e: registrer(jobb.id)),
            )
        page.update()

    def registrer(jobb_id):
        reg = db.lagre_registrering(jobb_id, MONTOR_ID, HvaSkjedde.FERDIG)
        vis_kvittering(reg.id)

    def vis_kvittering(reg_id):
        tilstand = {"ferdig": False}
        nedtelling_tekst = ft.Text(f"Du kan angre i {ANGRE_SEKUNDER} sek")

        def angre(e):
            tilstand["ferdig"] = True
            if db.angre_registrering(reg_id, MONTOR_ID):
                page.show_dialog(ft.SnackBar(ft.Text("Registreringen er angret")))
                vis_start()
            else:
                page.show_dialog(ft.SnackBar(ft.Text("For sent å angre")))
                angre_knapp.visible = False
                page.update()

        angre_knapp = ft.OutlinedButton("Angre", on_click=angre)

        page.controls.clear()
        page.add(
            ft.Icon(ft.Icons.CHECK_CIRCLE, color="#15803D", size=64),  # F37: grønt ikon hadde 2.5:1, nå 4.6:1
            ft.Text("Registrert", size=20, weight=ft.FontWeight.BOLD),
            nedtelling_tekst,
            angre_knapp,
            ft.TextButton("Til neste jobb", on_click=lambda e: vis_start()),
        )
        page.update()

        async def nedtelling():
            for sek in range(ANGRE_SEKUNDER - 1, -1, -1):
                await asyncio.sleep(1)
                if tilstand["ferdig"]:
                    return  # allerede angret
                nedtelling_tekst.value = f"Du kan angre i {sek} sek"
                page.update()
            angre_knapp.visible = False
            nedtelling_tekst.value = "Registreringen er lagret"
            page.update()

        page.run_task(nedtelling)

    vis_start()


if __name__ == "__main__":
    ft.run(main)