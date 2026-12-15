"""F18: Registrere uten nett.

Montøren skal kunne registrere en jobb selv om telefonen ikke har nett
(kjeller, landet, tunnel). Da gjør appen slik:

1. Registreringen prøves sendt til kontoret (API-et i api.py) med en gang.
2. Har vi ikke nett, lagres den i en kø i en fil på telefonen.
   Montøren får beskjed om at den er lagret og sendes senere.
3. Appen prøver å sende køen på nytt med jevne mellomrom.
   Når nettet er tilbake, sendes alt i riktig rekkefølge, og køen tømmes.

Ingenting går tapt om appen lukkes, fordi køen ligger i en fil.
Registreringen lagres også i databasen med en gang (registrering_flyt.py),
så telleren på hjemsiden og «Angre» (F10) virker uten nett.
Angrer montøren, tas registreringen ut av køen igjen.
Hver registrering får en egen «lokal_id», så den samme registreringen
aldri legges i køen to ganger.
"""

import json
import os
import threading
import uuid
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

API_URL = os.getenv("ONEDEV_API_URL", "http://127.0.0.1:8000")

# Filen køen lagres i. Ligger i prosjektmappen og er lagt i .gitignore.
STANDARD_KOFIL = Path(__file__).resolve().parent.parent / "registrering_ko.json"

# Hvor lenge vi venter på svar før vi regner det som «ikke nett».
TIDSAVBRUDD_SEKUNDER = 3

SENDT = "sendt"
LAGRET_LOKALT = "lagret_lokalt"


class IkkeNett(Exception):
    """Kontoret kunne ikke nås (ingen nett, eller serveren svarer ikke)."""


class Avvist(Exception):
    """Kontoret svarte, men godtar ikke registreringen (f.eks. feil i dataene).
    Den kan aldri bli sendt, så den tas ut av køen i stedet for å stoppe den."""


def send_til_api(registrering: dict) -> None:
    """Sender én registrering til API-et. Kaster IkkeNett hvis det ikke går."""
    foresporsel = Request(
        f"{API_URL}/registreringer",
        data=json.dumps(registrering).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urlopen(foresporsel, timeout=TIDSAVBRUDD_SEKUNDER) as svar:
            svar.read()
    except HTTPError as feil:
        if 400 <= feil.code < 500 and feil.code not in (408, 429):
            # Feil i selve registreringen. Å prøve igjen hjelper ikke.
            raise Avvist(f"Serveren svarte {feil.code}") from feil
        # Serveren svarte med en feil (f.eks. 500). Vi prøver igjen senere.
        raise IkkeNett(f"Serveren svarte {feil.code}") from feil
    except (URLError, TimeoutError, ConnectionError, OSError) as feil:
        raise IkkeNett(str(feil)) from feil


class RegistreringsKo:
    """Lagrer registreringer på telefonen til de kan sendes.

    send_funksjon: funksjonen som sender én registrering. Den skal kaste
                   IkkeNett når det ikke er nett. Kan byttes ut i tester.
    """

    def __init__(self, kofil: Path | str = STANDARD_KOFIL, send_funksjon=send_til_api):
        self.kofil = Path(kofil)
        self.send = send_funksjon
        self._las = threading.Lock()    # så to ting ikke skriver til filen samtidig
        self.har_nett = True            # hva vi visste sist vi prøvde å sende

    # --- Fil -----------------------------------------------------------------

    def _les(self) -> list[dict]:
        if not self.kofil.exists():
            return []
        try:
            return json.loads(self.kofil.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            # Ødelagt fil: ta vare på den, så ingenting går tapt for godt.
            self.kofil.replace(self.kofil.with_suffix(".odelagt.json"))
            return []

    def _skriv(self, ko: list[dict]) -> None:
        # Skriver først til en midlertidig fil og bytter så om.
        # Da blir køen aldri halvskrevet om appen krasjer midt i.
        midlertidig = self.kofil.with_suffix(".tmp")
        midlertidig.write_text(json.dumps(ko, ensure_ascii=False, indent=2),
                               encoding="utf-8")
        os.replace(midlertidig, self.kofil)

    # --- Det appen bruker ----------------------------------------------------

    def ventende(self) -> list[dict]:
        """Registreringene som ennå ikke er sendt, eldste først."""
        with self._las:
            return self._les()

    def antall_ventende(self) -> int:
        return len(self.ventende())

    def registrer(self, registrering: dict) -> str:
        """Prøver å sende med en gang. Uten nett legges den i køen.

        Returnerer SENDT eller LAGRET_LOKALT.
        """
        registrering = dict(registrering)
        registrering.setdefault("lokal_id", str(uuid.uuid4()))
        registrering.setdefault("registrert", datetime.now().isoformat(timespec="seconds"))

        with self._las:
            ko = self._les()
            if any(r["lokal_id"] == registrering["lokal_id"] for r in ko):
                return LAGRET_LOKALT        # ligger der allerede

            # Står det noe i kø fra før, må det sendes først (riktig rekkefølge).
            self.har_nett = True        # vet ikke ennå – prøv på nytt
            if not ko:
                try:
                    self.send(registrering)
                    self.har_nett = True
                    return SENDT
                except Avvist as feil:
                    print("Kontoret avviste registreringen:", feil)
                    return SENDT        # kom fram, men ble ikke godtatt
                except IkkeNett:
                    self.har_nett = False

            ko.append(registrering)
            self._skriv(ko)
            if not self.har_nett:
                return LAGRET_LOKALT    # vi prøvde akkurat nå, og det var ikke nett

        # Det lå noe i kø fra før. Kanskje nettet er tilbake: prøv å tømme køen.
        self.send_ventende()
        if any(r["lokal_id"] == registrering["lokal_id"] for r in self.ventende()):
            return LAGRET_LOKALT
        return SENDT

    def send_ventende(self) -> int:
        """Sender alt som ligger i køen, eldste først.

        Stopper ved første feil, så rekkefølgen beholdes.
        Returnerer hvor mange som ble sendt nå.
        """
        sendt = 0
        with self._las:
            ko = self._les()
            while ko:
                try:
                    self.send(ko[0])
                except Avvist as feil:
                    print("Kontoret avviste registreringen:", feil)
                    ko.pop(0)            # kan aldri sendes, så den skal ikke stoppe køen
                    self._skriv(ko)
                    continue
                except IkkeNett:
                    self.har_nett = False
                    break
                ko.pop(0)
                sendt += 1
                self._skriv(ko)      # lagre etter hver, så ingenting sendes to ganger
            else:
                self.har_nett = True
        return sendt

    def fjern(self, lokal_id: str) -> bool:
        """Tar en registrering ut av køen (når montøren angrer, F10).
        Returnerer True hvis den lå i køen."""
        with self._las:
            ko = self._les()
            igjen = [r for r in ko if r.get("lokal_id") != lokal_id]
            if len(igjen) == len(ko):
                return False
            self._skriv(igjen)
            return True
