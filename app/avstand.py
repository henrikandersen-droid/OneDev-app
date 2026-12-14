"F28 - Oppgave 28 skal varsle når en montør drar fra kunden uten å ha registrert jobben"

import math

GRENSE_METER = 200  # hvor langt montøren kan gå fra kunden før vi varsler


def avstand_meter(lat1, lon1, lat2, lon2):
    "Avstand mellom to punkter i meter (Haversine-formelen)"
    r = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def skal_varsle(kunde_pos, min_pos, har_vaert_der, registrert, deling_pa,
                grense=GRENSE_METER):
    """True hvis montøren har dratt fra kunden uten å registrere.
    grense: avstanden i meter, kan endres i Innstillinger (F44)."""
    if not deling_pa or registrert or not har_vaert_der:
        return False
    if kunde_pos is None or min_pos is None:
        return False  # mangler posisjon, så vi varsler ikke
    return avstand_meter(*kunde_pos, *min_pos) > grense


if __name__ == "__main__":
    kunde = (59.9139, 10.7522)
    print(skal_varsle(kunde, (59.9140, 10.7523), True, False, True))   # False: står hos kunden
    print(skal_varsle(kunde, (59.9200, 10.7600), True, False, True))   # True: dro uten å registrere
    print(skal_varsle(kunde, (59.9200, 10.7600), True, True, True))    # False: allerede registrert
    print(skal_varsle(kunde, (59.9200, 10.7600), True, False, False))  # False: posisjonsdeling av