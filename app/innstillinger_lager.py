"""F44: Lagrer montørens innstillinger i en liten fil, så de huskes til neste gang.

Bare innstillinger som ikke finnes andre steder ligger her. Posisjonsdeling
ligger fortsatt i Posisjonslager (F15/F42), så vi ikke har to brytere for det samme.
"""
import json
from pathlib import Path

AVSTANDER = (100, 200, 500)  # meter man kan velge for varselet (F28)

STANDARD = {
    "varsel_naar_jeg_drar": True,   # F28: varsel hvis jeg drar fra kunden uten å registrere
    "varsel_avstand_meter": 200,    # F28: hvor langt unna før varselet kommer
    
}


def gyldig(navn: str, verdi) -> bool:
    """Sjekker at verdien passer til innstillingen."""
    if navn == "varsel_avstand_meter":
        return verdi in AVSTANDER
    return isinstance(verdi, bool)


class Innstillinger:
    def __init__(self, fil: str | Path | None = "innstillinger.json"):
        """fil=None gir innstillinger som bare ligger i minnet (brukes i tester)."""
        self.fil = Path(fil) if fil else None
        self._verdier = dict(STANDARD)
        self._last()

    def _last(self) -> None:
        if not self.fil or not self.fil.exists():
            return
        try:
            data = json.loads(self.fil.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return  # ødelagt fil: bruk standardverdiene
        for navn in STANDARD:
            if navn in data and gyldig(navn, data[navn]):
                self._verdier[navn] = data[navn]

    def _lagre(self) -> None:
        if self.fil:
            self.fil.write_text(json.dumps(self._verdier, indent=2), encoding="utf-8")

    def hent(self, navn: str):
        return self._verdier[navn]

    def sett(self, navn: str, verdi) -> None:
        if navn not in STANDARD:
            raise KeyError(f"Ukjent innstilling: {navn}")
        if not gyldig(navn, verdi):
            raise ValueError(f"Ugyldig verdi for {navn}: {verdi}")
        self._verdier[navn] = verdi
        self._lagre()