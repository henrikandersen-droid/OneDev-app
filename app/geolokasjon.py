"""F15: Henter telefonens posisjon med flet-geolocator (Flet 1.x).

Brukes bare når montøren trykker «Registrer» og deling er slått på.
Alle feil (ingen tillatelse, ingen GPS, kjører på PC) gir None, slik at
registreringen aldri stopper på grunn av posisjon.

Geolocator er en "service" i Flet 1.x. Lag den én gang inne i main():

    geo = lag_geolocator()
"""

from __future__ import annotations

import flet_geolocator as ftg

from posisjon import Posisjonslager


def lag_geolocator() -> ftg.Geolocator:
    """Må kalles inne i main(page), da registreres den automatisk på siden."""
    return ftg.Geolocator(
        configuration=ftg.GeolocatorConfiguration(
            accuracy=ftg.GeolocatorPositionAccuracy.HIGH
        )
    )


async def hent_posisjon(geo: ftg.Geolocator) -> tuple[float, float] | None:
    try:
        status = await geo.request_permission()
        if status in (ftg.GeolocatorPermissionStatus.DENIED,
                      ftg.GeolocatorPermissionStatus.DENIED_FOREVER):
            return None
        pos = await geo.get_current_position()
        if pos is None or pos.latitude is None or pos.longitude is None:
            return None
        return (pos.latitude, pos.longitude)
    except Exception:
        return None


async def hent_posisjon_hvis_tillatt(geo: ftg.Geolocator, lager: Posisjonslager,
                                     kunde: str) -> None:
    """Det registreringsflyten (F7–F9) skal kalle når det trykkes «Registrer».

    Eksempel i en async on_click:
        await hent_posisjon_hvis_tillatt(geo, lager, jobb.kunde)

    Spør ikke engang telefonen om posisjon hvis deling er av.
    """
    if not lager.deling_på:
        return
    lager.lagre_ved_registrering(kunde, await hent_posisjon(geo))
