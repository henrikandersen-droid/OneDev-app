import sys
from pathlib import Path

import flet as ft

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.seed import ferske_testdata

def main(page: ft.Page):
    page.title = "OneDev Felt"
    page.add(ft.Text("OneDev Felt", size=28, weight=ft.FontWeight.BOLD))

if __name__ == "__main__":
    ferske_testdata()
    ft.run(main)
