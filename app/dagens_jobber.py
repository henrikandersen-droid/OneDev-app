from datetime import date

import flet as ft

from hanske import ikon_knapp, maal
from job_service import JobService
from models import Job
from veibeskrivelse import lag_veibeskrivelse_url

STATUS_IKON = {
    "planlagt": ft.Icons.SCHEDULE,
    "pågår": ft.Icons.TIMELAPSE,
    "ferdig": ft.Icons.CHECK_CIRCLE,
}


def jobb_kort(job: Job, on_click) -> ft.Card:
    return ft.Card(
        content=ft.ListTile(
            leading=ft.Icon(STATUS_IKON.get(job.status, ft.Icons.WORK)),
            title=ft.Text(f"{job.tidspunkt:%H:%M}  {job.kunde}",
                          weight=ft.FontWeight.BOLD),
            subtitle=ft.Text(f"{job.adresse}\n{job.type} · {job.status}"),
            is_three_line=True,
            # F3: knapp som åpner Google Maps med kjørerute til kunden
            # F35: større trykkflate, så den kan brukes med hansker
            trailing=ikon_knapp(
                ft.Icons.DIRECTIONS,
                tooltip="Veibeskrivelse",
                url=lag_veibeskrivelse_url(job.adresse),
            ),
            min_height=maal().trykk_min + 24,
            on_click=lambda e: on_click(job),
        )
    )


def bygg_dagens_jobber(on_apne_jobb, tjeneste: JobService | None = None) -> ft.Column:
    tjeneste = tjeneste or JobService()
    jobber = JobService().hent_dagens_jobber()

    if jobber:
        innhold = ft.ListView(
            expand=True,
            spacing=maal().avstand_min,
            controls=[jobb_kort(j, on_apne_jobb) for j in jobber],
        )
    else:
        innhold = ft.Text("Ingen jobber i dag", size=18)

    return ft.Column(
        expand=True,
        controls=[
            ft.Text("Dagens jobber", size=24, weight=ft.FontWeight.BOLD),
            ft.Text(f"{date.today():%d.%m.%Y} · {len(jobber)} jobber"),
            innhold,
        ],
    )


def main(page: ft.Page):
    page.title = "Dagens jobber"

    def apne_jobb(job: Job):
        # F6 (Lina): her skal jobbkortet åpnes
        print(f"Åpner jobb {job.id}")

    page.add(bygg_dagens_jobber(apne_jobb))


# Gjør at filen kan kjøres alene for testing
if __name__ == "__main__":
    ft.run(main)