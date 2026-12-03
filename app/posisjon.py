"""F15 Styre posisjonsdeling – logikken.

Reglene fra Figma («Mine data», «Posisjon», «Slettefrister»):
  * Posisjon lagres KUN i øyeblikket montøren trykker «Registrer».
  * Montøren kan slå deling av. Da lagres ingen posisjon i det hele tatt.
  * Punkter slettes automatisk etter 30 dager.
  * Kontoret ser status på jobbene – ikke hvor montøren er.

Denne filen har ingen avhengighet til Flet, så den kan testes alene.
Lagringen er en JSON-fil inntil databasen (F20) er klar. Da bytter dere bare
ut `_last()` og `_lagre()`.
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

SLETTES_ETTER_DAGER = 30
UKEDAGER = ["Man", "Tir", "Ons", "Tor", "Fre", "Lør", "Søn"]


@dataclass
class Punkt:
    id: int
    kunde: str
    tidspunkt: str          # ISO-format, f.eks. "2026-12-01T11:30:00"
    breddegrad: float
    lengdegrad: float

    @property
    def tid(self) -> datetime:
        return datetime.fromisoformat(self.tidspunkt)


class Posisjonslager:
    def __init__(self, fil: str | Path | None = "posisjon_data.json"):
        """fil=None gir et lager som bare ligger i minnet (brukes i tester)."""
        self.fil = Path(fil) if fil else None
        self.deling_på = True
        self._punkter: list[Punkt] = []
        self.sist_slettet: dict | None = None   # {"tidspunkt": iso, "antall": n}
        self._last()

    # ---------- lagring (byttes ut når F20 er ferdig) ----------

    def _last(self) -> None:
        if not self.fil or not self.fil.exists():
            return
        data = json.loads(self.fil.read_text(encoding="utf-8"))
        self.deling_på = data.get("deling_på", True)
        self._punkter = [Punkt(**p) for p in data.get("punkter", [])]
        self.sist_slettet = data.get("sist_slettet")

    def _lagre(self) -> None:
        if not self.fil:
            return
        self.fil.write_text(json.dumps({
            "deling_på": self.deling_på,
            "punkter": [asdict(p) for p in self._punkter],
            "sist_slettet": self.sist_slettet,
        }, ensure_ascii=False, indent=2), encoding="utf-8")

    # ---------- innstillingen ----------

    def sett_deling(self, på: bool) -> None:
        self.deling_på = på
        self._lagre()

    # ---------- registrering ----------

    def lagre_ved_registrering(
        self,
        kunde: str,
        posisjon: tuple[float, float] | None,
        nå: datetime | None = None,
    ) -> Punkt | None:
        """Kalles av registreringsflyten (F7–F9) når montøren trykker «Registrer».

        Returnerer None, og lagrer ingenting, hvis deling er av eller
        posisjonen ikke kunne hentes. Registreringen skal fungere uansett.
        """
        if not self.deling_på or posisjon is None:
            return None
        nå = nå or datetime.now()
        punkt = Punkt(
            id=max((p.id for p in self._punkter), default=0) + 1,
            kunde=kunde,
            tidspunkt=nå.replace(microsecond=0).isoformat(),
            breddegrad=posisjon[0],
            lengdegrad=posisjon[1],
        )
        self._punkter.append(punkt)
        self._lagre()
        return punkt

    # ---------- visning ----------

    def punkter(self) -> list[Punkt]:
        """Nyeste først, som i Figma-skjermen «Posisjon»."""
        return sorted(self._punkter, key=lambda p: p.tid, reverse=True)

    def antall(self) -> int:
        return len(self._punkter)

    def dager_til_eldste_slettes(self, nå: datetime | None = None) -> int | None:
        """Til teksten «Eldste punkt slettes om 4 dager» på «Mine data»."""
        if not self._punkter:
            return None
        nå = nå or datetime.now()
        eldste = min(p.tid for p in self._punkter)
        frist = eldste + timedelta(days=SLETTES_ETTER_DAGER)
        return max(0, (frist.date() - nå.date()).days)

    # ---------- sletting ----------

    def slett_gamle(self, nå: datetime | None = None) -> int:
        """Automatisk sletting av punkter eldre enn 30 dager.

        Kjør ved oppstart av appen og gjerne én gang i døgnet (Figma: kl. 03:00).
        """
        nå = nå or datetime.now()
        grense = nå - timedelta(days=SLETTES_ETTER_DAGER)
        før = len(self._punkter)
        self._punkter = [p for p in self._punkter if p.tid >= grense]
        slettet = før - len(self._punkter)
        if slettet:
            self.sist_slettet = {"tidspunkt": nå.replace(microsecond=0).isoformat(),
                                 "antall": slettet}
        self._lagre()
        return slettet

    def slett_alle(self) -> int:
        """Montøren sletter alle punktene sine selv."""
        antall = len(self._punkter)
        self._punkter = []
        self._lagre()
        return antall


# ---------- hjelpere for tekst ----------

def tid_tekst(t: datetime, nå: datetime | None = None, med_kl: bool = False) -> str:
    """«I dag 11:30», «I går 15:10» eller «Man 24.11 10:40», som i Figma.

    med_kl=True gir «I går kl. 03:00» (brukes på Slettefrister).
    """
    nå = nå or datetime.now()
    dager = (nå.date() - t.date()).days
    klokke = ("kl. " if med_kl else "") + t.strftime("%H:%M")
    if dager == 0:
        return f"I dag {klokke}"
    if dager == 1:
        return f"I går {klokke}"
    return f"{UKEDAGER[t.weekday()]} {t.strftime('%d.%m')} {klokke}"


def sist_slettet_tekst(sist: dict | None, nå: datetime | None = None) -> str | None:
    """«I går kl. 03:00 · 2 posisjonspunkter» til Slettefrister-skjermen."""
    if not sist:
        return None
    når = tid_tekst(datetime.fromisoformat(sist["tidspunkt"]), nå, med_kl=True)
    ord_ = "posisjonspunkt" if sist["antall"] == 1 else "posisjonspunkter"
    return f"{når} · {sist['antall']} {ord_}"
