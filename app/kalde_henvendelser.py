"""F24 Varsel om kalde henvendelser.
En oppfølging er «kald» når fristen er passert uten at kontoret har fulgt opp:
- «Ring fredag» fra F9: fristen er fredag kl. 09
- ellers: 24 timer etter registreringen
Viser bare kundenavn og frist (ikke telefon eller notater) – dataminimering."""

from datetime import datetime, timedelta, timezone

import flet as ft

import job_service  # noqa: F401 – gjør backend/ tilgjengelig
from backend import database as db

FIRMA_ID = 1                      # fra testdataene, byttes når innlogging er på plass
FRIST_UTEN_AVTALE = timedelta(hours=24)
RØD = "#B42318"


def _utc(t: datetime) -> datetime:
    return t if t.tzinfo else t.replace(tzinfo=timezone.utc)   # SQLite mister tidssonen


def finn_kalde(jobber, naa: datetime | None = None) -> list[tuple]:
    """(jobb, frist) for jobbene der fristen er passert, eldste først."""
    naa = naa or datetime.now(timezone.utc)
    kalde = []
    for jobb in jobber:
        if not jobb.registreringer:
            continue
        siste = max(jobb.registreringer, key=lambda r: _utc(r.tidspunkt))
        frist = (_utc(siste.videre_tidspunkt) if siste.videre_tidspunkt
                 else _utc(siste.tidspunkt) + FRIST_UTEN_AVTALE)
        if naa > frist:
            kalde.append((jobb, frist))
    return sorted(kalde, key=lambda par: par[1])


def bygg_kald_varsel(firma_id: int = FIRMA_ID) -> ft.Container:
    """Rød boks med kalde oppfølginger. Skjuler seg selv når lista er tom."""
    kalde = finn_kalde(db.hent_apne_oppfolginger(firma_id))
    tittel = ft.Text(weight=ft.FontWeight.BOLD, color=RØD)
    rader = ft.Column(spacing=6)
    boks = ft.Container(
        content=ft.Column([ft.Row([ft.Icon(ft.Icons.WARNING_AMBER_ROUNDED, color=RØD), tittel]),
                           rader], spacing=8),
        bgcolor="#FDECEC", border=ft.Border.all(1, "#F5C2C0"),
        padding=15, border_radius=12,
    )

    def oppdater_tittel():
        tittel.value = f"{len(rader.controls)} oppfølging(er) har passert fristen"
        boks.visible = len(rader.controls) > 0

    def fulgt_opp(rad, jobb_id):
        db.marker_fulgt_opp(jobb_id)
        rader.controls.remove(rad)
        oppdater_tittel()
        boks.update()

    for jobb, frist in kalde:
        rad = ft.Row()
        rad.controls = [
            ft.Column([ft.Text(jobb.kunde.navn, weight=ft.FontWeight.BOLD),
                       ft.Text(f"Frist {frist.astimezone():%d.%m kl. %H:%M}",
                               size=14, color="#526174")], spacing=2, expand=True),  # F37: minst 14 px tekst
            ft.OutlinedButton("Fulgt opp", icon=ft.Icons.CHECK,
                              on_click=lambda e, r=rad, j=jobb.id: fulgt_opp(r, j)),
        ]
        rader.controls.append(rad)

    oppdater_tittel()
    return boks