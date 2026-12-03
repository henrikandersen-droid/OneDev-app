import sys
from pathlib import Path

import flet as ft

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.seed import ferske_testdata
from hjem import BAKGRUNN, bygg_hjem
from models import Job


def main(page: ft.Page):
    page.title = "OneDev Felt"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.bgcolor = BAKGRUNN
    page.padding = 20

    def apne_jobb(jobb: Job):
        # F6: her skal jobbkortet åpnes. Til da vises en kort melding.
        page.show_dialog(ft.SnackBar(
            ft.Text(f"Du trykket på {jobb.kunde}. Jobbkortet kommer i F6.")
        ))

    page.add(bygg_hjem("Ola", apne_jobb))

if __name__ == "__main__":
    ferske_testdata()
    ft.run(main)
