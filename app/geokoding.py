import json
import re
import urllib.error
import urllib.parse
import urllib.request

API_URL = "https://ws.geonorge.no/adresser/v1/sok"


def finn_koordinater(adresse: str) -> tuple[float, float] | None:
    """Gjør om en adresse til (breddegrad, lengdegrad).
    Returnerer None hvis adressen ikke finnes eller API-et ikke svarer."""
    gate = adresse.split(",")[0].strip()
    postnummer = re.search(r"\b\d{4}\b", adresse)

    if postnummer:
        # Søk på gate + nummer, men bare innenfor postnummeret. Ellers velger
        # Kartverket første treff i hele Norge (Storgata 12 ga Elverum, ikke Oslo).
        sok_liste = [{"sok": gate, "postnummer": postnummer.group()}]
    else:
        # Uten postnummer: prøv hele adressen, deretter bare gate + nummer
        sok_liste = [{"sok": adresse}, {"sok": gate}]

    for parametre in sok_liste:
        # Sikkerhet: HTTPS + URL-koding av adressen
        url = API_URL + "?" + urllib.parse.urlencode({**parametre, "treffPerSide": 1})
        try:
            # Sikkerhet: tidsavbrudd så appen ikke henger
            with urllib.request.urlopen(url, timeout=5) as svar:
                data = json.load(svar)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            return None  # Nett/API nede – ingen vits å prøve igjen

        adresser = data.get("adresser", [])
        if adresser:
            punkt = adresser[0]["representasjonspunkt"]
            return punkt["lat"], punkt["lon"]

    return None  # Ikke funnet med noen av søkene


# Gjør at filen kan kjøres alene for testing
if __name__ == "__main__":
    print(finn_koordinater("Storgata 12, 0155 Oslo"))
    print(finn_koordinater("Thorvald Meyers gate 40, 0555 Oslo"))
    print(finn_koordinater("Denne adressen finnes ikke 999"))