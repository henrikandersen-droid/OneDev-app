import json
import urllib.error
import urllib.parse
import urllib.request

API_URL = "https://ws.geonorge.no/adresser/v1/sok"


def finn_koordinater(adresse: str) -> tuple[float, float] | None:
    """Gjør om en adresse til (breddegrad, lengdegrad).
    Returnerer None hvis adressen ikke finnes eller API-et ikke svarer."""
    # Sikkerhet: HTTPS + URL-koding av adressen
    url = API_URL + "?" + urllib.parse.urlencode({"sok": adresse, "treffPerSide": 1})
    try:
        # Sikkerhet: tidsavbrudd så appen ikke henger seg opp
        with urllib.request.urlopen(url, timeout=5) as svar:
            data = json.load(svar)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
        return None  # Feilhåndtering:Ingen krasj/nedtidpå  nettet/API-et svikter

    adresser = data.get("adresser", [])
    if not adresser:
        return None  # Adressen eksisterer ikke 

    punkt = adresser[0]["representasjonspunkt"]
    return punkt["lat"], punkt["lon"]


if __name__ == "__main__":
    print(finn_koordinater("Storgata 12, 0155 Oslo"))
    print(finn_koordinater("Denne adressen finnes ikke 999"))