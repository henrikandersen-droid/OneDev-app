import flet as ft

from velg_neste_steg import vis_velg_neste_steg


def main(page: ft.Page):
    page.title = "OneDev Felt"
    page.add(ft.Text("OneDev Felt", size=28, weight=ft.FontWeight.BOLD))
    vis_velg_neste_steg(page)


ft.run(main)
