import flet as ft


def main(page: ft.Page):
    page.title = "OneDev Felt"
    page.add(ft.Text("OneDev Felt", size=28, weight=ft.FontWeight.BOLD))


ft.run(main)
