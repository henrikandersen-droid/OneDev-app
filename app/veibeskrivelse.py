import urllib.parse

GOOGLE_MAPS_DIR = "https://www.google.com/maps/dir/"


def lag_veibeskrivelse_url(adresse: str) -> str:
    """Lager en Google Maps-lenke med kjørerute fra der montøren er til adressen."""
    # Sikkerhet: URL-koder adressen, så æøå og komma ikke ødelegger lenken
    parametere = urllib.parse.urlencode({
        "api": 1,                 # Påkrevd av Google
        "destination": adresse,   # Bare adressen, ikke kundenavnet (personvern)
        "travelmode": "driving",
    })
    return f"{GOOGLE_MAPS_DIR}?{parametere}"


# Gjør at filen kan kjøres alene for testing
if __name__ == "__main__":
    print(lag_veibeskrivelse_url("Storgata 12, 0155 Oslo"))