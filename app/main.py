import flet as ft

from hjem import BAKGRUNN, bygg_hjem
from models import Job


def main(page: ft.Page):
    page.title = "OneDev Felt"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BAKGRUNN
    page.padding = 20

    def apne_jobb(jobb: Job):
        # F6: her skal jobbkortet åpnes
        print(f"Åpner jobb {jobb.id}")

    page.add(bygg_hjem("Ola", apne_jobb))


ft.run(main)
