"""
F23: Sjefen legger inn dagens jobber for hver håndverker.

Skjemaet sender jobben til API-et (POST /dagsplan). Jobben lagres i samme
tabell som håndverkerens «Dagens jobber» i appen leser fra, så den vises der.
Under skjemaet ser sjefen dagsplanen for valgt håndverker og dato.
"""
import json
from datetime import date
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import flet as ft

API = "http://127.0.0.1:8000"


def _hent(sti: str):
    try:
        with urlopen(f"{API}{sti}") as svar:
            return json.loads(svar.read().decode("utf-8"))
    except URLError as feil:
        print(f"Kunne ikke hente {sti}:", feil)
        return None


def _send(sti: str, data: dict) -> tuple[bool, str]:
    """Sender data til API-et. Gir (gikk_bra, melding)."""
    foresporsel = Request(
        f"{API}{sti}",
        data=json.dumps(data).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(foresporsel) as svar:
            return True, json.loads(svar.read().decode("utf-8"))["melding"]
    except HTTPError as feil:
        try:
            detalj = json.loads(feil.read().decode("utf-8"))["detail"]
        except Exception:
            detalj = str(feil)
        if isinstance(detalj, list):   # valideringsfeil fra FastAPI (f.eks. feil datoformat)
            detalj = "Sjekk dato (ÅÅÅÅ-MM-DD) og klokkeslett (TT:MM)."
        return False, detalj
    except URLError:
        return False, "Kunne ikke koble til API-et."


def bygg_dagsplan_skjema(page: ft.Page) -> ft.Container:
    montorer = _hent("/montorer") or []
    kunder = _hent("/kunder") or []

    velg_montor = ft.Dropdown(
        label="Håndverker",
        width=250,
        options=[ft.DropdownOption(key=str(m["id"]), text=m["navn"]) for m in montorer],
        value=str(montorer[0]["id"]) if montorer else None,
    )
    velg_kunde = ft.Dropdown(
        label="Kunde",
        width=250,
        options=[
            ft.DropdownOption(key=str(k["id"]), text=f"{k['navn']} – {k['adresse']}")
            for k in kunder
        ],
    )
    dato = ft.TextField(label="Dato (ÅÅÅÅ-MM-DD)", value=date.today().isoformat(), width=180)
    starttid = ft.TextField(label="Fra (TT:MM)", value="08:00", width=120)
    sluttid = ft.TextField(label="Til (TT:MM)", value="09:00", width=120)
    oppdrag = ft.TextField(label="Oppdrag", hint_text="F.eks. «Bytte vindu, kjøkken»", expand=True)
    melding = ft.Text("")
    plan = ft.Column(spacing=6)

    def vis_plan(e=None):
        plan.controls.clear()
        if not velg_montor.value:
            plan.controls.append(ft.Text("Ingen håndverkere funnet. Kjører API-et?"))
        else:
            jobber = _hent(f"/dagsplan/{velg_montor.value}?dato={dato.value.strip()}")
            if jobber is None:
                plan.controls.append(ft.Text("Kunne ikke hente dagsplanen."))
            elif not jobber:
                plan.controls.append(ft.Text("Ingen jobber denne dagen ennå."))
            for j in jobber or []:
                plan.controls.append(
                    ft.Text(f"{j['rekkefolge']}. {j['starttid']}–{j['sluttid']}  "
                            f"{j['kunde']}  ·  {j['oppdrag']}  ({j['status']})")
                )
        page.update()

    def legg_til(e):
        if not (velg_montor.value and velg_kunde.value and oppdrag.value.strip()):
            melding.value, melding.color = "Velg håndverker og kunde, og skriv oppdrag.", "red"
            page.update()
            return
        ok, tekst = _send("/dagsplan", {
            "montor_id": int(velg_montor.value),
            "kunde_id": int(velg_kunde.value),
            "dato": dato.value.strip(),
            "starttid": starttid.value.strip(),
            "sluttid": sluttid.value.strip(),
            "oppdrag": oppdrag.value.strip(),
        })
        melding.value, melding.color = tekst, ("green" if ok else "red")
        if ok:
            oppdrag.value = ""
        vis_plan()

    velg_montor.on_select = vis_plan
    dato.on_submit = vis_plan

    innhold = ft.Column(
        [
            ft.Text("Legg inn dagsplan", size=20, weight=ft.FontWeight.BOLD, color="#183153"),
            ft.Row([velg_montor, velg_kunde, dato], wrap=True),
            ft.Row([starttid, sluttid, oppdrag]),
            ft.Row([ft.Button("Legg til", on_click=legg_til), melding]),
            ft.Divider(),
            ft.Text("Dagsplan for valgt håndverker", weight=ft.FontWeight.BOLD),
            plan,
        ],
        spacing=10,
    )
    vis_plan()
    return ft.Container(content=innhold, bgcolor="white", padding=15, border_radius=12)
