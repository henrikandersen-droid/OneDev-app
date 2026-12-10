
import flet as ft
import requests
from app.job_service import JobService


API_URL = "http://172.26.94.107:8000/registreringer"


def main(page: ft.Page):
    page.title = "OneDevOS - Taleregistrering"
    page.padding = 20
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = ft.ScrollMode.AUTO

    jobber = JobService().hent_dagens_jobber()

    status = ft.Text("Velg en jobb fra listen nedenfor.")

    kunde = ft.TextField(label="Kunde", read_only=True)
    adresse = ft.TextField(label="Adresse", read_only=True)
    jobb_type = ft.TextField(label="Jobb", read_only=True)

    tekstfelt = ft.TextField(
        label="Hva skjedde på jobben?",
        multiline=True,
        min_lines=4,
        max_lines=8,
        hint_text="Trykk på mikrofonknappen for å diktere tekst.",
    )

    neste_handling = ft.TextField(
        label="Neste handling",
        value="Ingen",
    )

    def velg_jobb(e):
        valgt_id = e.control.value

        valgt = next(
            (j for j in jobber if str(j.id) == str(valgt_id)),
            None,
        )

        if valgt is None:
            status.value = "Fant ikke den valgte jobben."
        else:
            kunde.value = valgt.kunde
            adresse.value = valgt.adresse
            jobb_type.value = valgt.type
            status.value = f"Valgt jobb: {valgt.kunde}"

            print("VALGT JOBB:", valgt.id, valgt.kunde)

        page.update()

    valgt_jobb = ft.Dropdown(
        label="Velg dagens jobb",
        options=[
            ft.dropdown.Option(
                key=str(jobb.id),
                text=f"{jobb.kunde} – {jobb.type}",
            )
            for jobb in jobber
        ],
        width=400,
        on_select=velg_jobb,
    )

    def apne_tastatur(e):
        tekstfelt.focus()
        status.value = (
            "Trykk på mikrofonen på iPhone-tastaturet "
            "og begynn å snakke."
        )
        page.update()

    mikrofon_knapp = ft.Button(
        content=ft.Row(
            [
                ft.Icon(ft.Icons.MIC, size=26),
                ft.Text("Trykk for å snakke", size=16),
            ],
            alignment=ft.MainAxisAlignment.CENTER,
        ),
        on_click=apne_tastatur,
        bgcolor="#176B45",
        color="white",
    )

    def lagre_registrering(e):
        if not valgt_jobb.value:
            status.value = "Velg en jobb først."
            page.update()
            return

        if not tekstfelt.value or not tekstfelt.value.strip():
            status.value = "Dikter eller skriv hva som skjedde først."
            page.update()
            return

        valgt = next(
            (j for j in jobber if str(j.id) == str(valgt_jobb.value)),
            None,
        )

        if valgt is None:
            status.value = "Fant ikke den valgte jobben."
            page.update()
            return

        data = {
            "kunde": valgt.kunde,
            "adresse": valgt.adresse,
            "jobb": valgt.type,
            "status": valgt.status,
            "neste_handling": neste_handling.value or "Ingen",
            "hva_skjedde": tekstfelt.value.strip(),
        }

        try:
            print("DATA SENDT TIL API:", data)

            svar = requests.post(
                API_URL,
                json=data,
                timeout=10,
            )

            print("API STATUS:", svar.status_code)
            print("API SVAR:", svar.text)

            svar.raise_for_status()
            status.value = "Registreringen er lagret!"

        except requests.RequestException as feil:
            print("LAGRINGSFEIL:", feil)

            if feil.response is not None:
                print("FEILSVAR:", feil.response.text)

            status.value = f"Kunne ikke lagre: {feil}"

        page.update()

    lagre_knapp = ft.Button(
        content="Lagre registrering",
        on_click=lagre_registrering,
        bgcolor="#176B45",
        color="white",
    )

    page.add(
        ft.Column(
            [
                ft.Text(
                    "Registrer med tale",
                    size=26,
                    weight=ft.FontWeight.BOLD,
                ),
                status,
                valgt_jobb,
                kunde,
                adresse,
                jobb_type,
                mikrofon_knapp,
                tekstfelt,
                neste_handling,
                ft.Text(
                    "Du kan redigere teksten før du lagrer.",
                    size=14,  # F37: minst 14 px tekst
                    color="#4B5563",  # F37: grå tekst hadde 2.4:1, nå 6.7:1
                ),
                lagre_knapp,
            ],
            spacing=15,
        )
    )


if __name__ == "__main__":
    ft.run(main)
