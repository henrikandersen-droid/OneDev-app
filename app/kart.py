import flet as ft
import flet_map as ftm

from geokoding import finn_koordinater
from job_service import JobService
from models import Job

OSLO = (59.91, 10.75)  # Reserve hvis ingen adresser blir funnet


def beregn_zoom(punkter: list[tuple[float, float]]) -> float:
    """Velger zoom slik at alle markørene blir synlige."""
    lats = [p[0] for p in punkter]
    lons = [p[1] for p in punkter]
    spenn = max(max(lats) - min(lats), max(lons) - min(lons))
    # Tett samlet = zoom inn, spredt = zoom ut
    if spenn < 0.02:
        return 14
    if spenn < 0.05:
        return 13
    if spenn < 0.1:
        return 12
    if spenn < 0.2:
        return 11
    return 10


def bygg_kart() -> ft.Column:
    info = ft.Text("Trykk på en markør for å se jobben", size=16)

    def vis_info(job: Job):
        info.value = f"{job.tidspunkt:%H:%M}  {job.kunde} – {job.adresse}"
        info.update()

    markorer = []
    punkter = []
    ikke_funnet = []

    for job in JobService().hent_dagens_jobber():
        # Personvern: bare adressen sendes til API-et, ikke kundenavnet
        koordinater = finn_koordinater(job.adresse)
        if koordinater is None:
            ikke_funnet.append(job.kunde)
            continue
        punkter.append(koordinater)
        markorer.append(
            ftm.Marker(
                coordinates=ftm.MapLatitudeLongitude(*koordinater),
                width=48,
                height=48,
                content=ft.IconButton(
                    icon=ft.Icons.LOCATION_ON,
                    icon_color=ft.Colors.RED,
                    icon_size=36,
                    tooltip=job.kunde,
                    # j=job gjør at hver markør husker sin egen jobb
                    on_click=lambda e, j=job: vis_info(j),
                ),
            )
        )

    # Sentrer kartet midt mellom alle jobbene
    if punkter:
        senter = (sum(p[0] for p in punkter) / len(punkter),
                  sum(p[1] for p in punkter) / len(punkter))
        zoom = beregn_zoom(punkter)
    else:
        senter, zoom = OSLO, 11

    kart = ftm.Map(
        expand=True,
        initial_center=ftm.MapLatitudeLongitude(*senter),
        initial_zoom=zoom,
        layers=[
            # Bakgrunnskart fra OpenStreetMap (user agent kreves for å ikke bli blokkert)
            ftm.TileLayer(
                url_template="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
                user_agent_package_name="no.kristiania.pro203.onedevfelt",
            ),
            ftm.MarkerLayer(markers=markorer),
            # Kreditering som OpenStreetMap-lisensen krever
            ftm.RichAttribution(
                attributions=[ftm.TextSourceAttribution(text="OpenStreetMap contributors")]
            ),
        ],
    )

    kontroller = [
        ft.Text("Dagens jobber på kart", size=24, weight=ft.FontWeight.BOLD),
        kart,
        info,
    ]
    # Vis advarsel i stedet for å krasje hvis en adresse ikke ble funnet
    if ikke_funnet:
        kontroller.append(ft.Text(f"Fant ikke adressen for: {', '.join(ikke_funnet)}",
                                  color="#B45309"))  # F37: advarsel hadde 2:1, nå 4.6:1

    return ft.Column(expand=True, controls=kontroller)


def main(page: ft.Page):
    page.title = "Kart"
    page.add(bygg_kart())


# Gjør at filen kan kjøres alene for testing
if __name__ == "__main__":
    ft.run(main)
