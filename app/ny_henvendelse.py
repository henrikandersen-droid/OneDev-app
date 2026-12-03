import flet as ft
import httpx


def main(page: ft.Page):
    page.title = "OneDevOS – Ny henvendelse"
    page.bgcolor = "#F5F6FA"
    page.padding = 25
    page.theme_mode = ft.ThemeMode.LIGHT
    page.scroll = ft.ScrollMode.AUTO

    kunde = ft.TextField(
        label="Kundenavn",
        hint_text="F.eks. Hansen Bygg AS",
        autofocus=True,
    )

    kontaktperson = ft.TextField(
        label="Kontaktperson",
        hint_text="Navn på kontaktperson",
    )

    telefon = ft.TextField(
        label="Telefonnummer",
        hint_text="Telefonnummer",
        keyboard_type=ft.KeyboardType.PHONE,
    )

    beskrivelse = ft.TextField(
        label="Hva gjelder henvendelsen?",
        hint_text="Skriv kort hva kunden trenger hjelp med",
        multiline=True,
        min_lines=3,
        max_lines=5,
    )

    melding = ft.Text()

    def lagre_henvendelse(e):
        if not kunde.value or not telefon.value or not beskrivelse.value:
            melding.value = "Fyll ut kundenavn, telefonnummer og beskrivelse."
            melding.color = "#B42318"

        else:
            try:
                svar = httpx.post(
                    "http://127.0.0.1:8000/henvendelser",
                    json={
                        "kunde": kunde.value,
                        "kontaktperson": kontaktperson.value or "",
                        "telefon": telefon.value,
                        "beskrivelse": beskrivelse.value,
                    },
                    timeout=5,
                )

                svar.raise_for_status()

                melding.value = "Henvendelsen er lagret!"
                melding.color = "#16803C"

                kunde.value = ""
                kontaktperson.value = ""
                telefon.value = ""
                beskrivelse.value = ""

            except httpx.RequestError:
                melding.value = "Kunne ikke kontakte serveren."
                melding.color = "#B42318"

            except httpx.HTTPStatusError:
                melding.value = "Kunne ikke lagre henvendelsen."
                melding.color = "#B42318"

        page.update()

    page.add(
        ft.Text(
            "Ny henvendelse",
            size=28,
            weight=ft.FontWeight.BOLD,
            color="#183153",
        ),
        ft.Text(
            "Registrer en ny kundehenvendelse raskt.",
            size=15,
            color="#526174",
        ),
        ft.Divider(),
        kunde,
        kontaktperson,
        telefon,
        beskrivelse,
        ft.Button(
            "Lagre henvendelse",
            on_click=lagre_henvendelse,
        ),
        melding,
    )


ft.run(main)
