"""
Datamodellen for Tommeltrykk – kjernen.

Inneholder: Firma, Bruker, Kunde, Jobb og Registrering.
Posisjon, Bilde, Kommentar, Tilgangslogg og Sletteforespørsel
legges til senere, når kjernen fungerer.
"""

from datetime import date, datetime, time, timezone
from enum import Enum

from sqlalchemy import DateTime
from sqlmodel import Field, Relationship, SQLModel


def naa() -> datetime:
    """Nåværende tidspunkt i UTC (med tidssone - viktig for PostgreSQL senere)."""
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Faste valg (enums)
# ---------------------------------------------------------------------------

class Rolle(str, Enum):
    MONTOR = "montor"
    KONTOR = "kontor"
    SJEF = "sjef"


class JobbStatus(str, Enum):
    PLANLAGT = "planlagt"
    NAA = "naa"                    # jobben montøren er på akkurat nå
    REGISTRERT = "registrert"
    OPPFOLGING = "oppfolging"      # krever oppfølging fra kontoret


class HvaSkjedde(str, Enum):
    FERDIG = "ferdig"
    IKKE_HJEMME = "ikke_hjemme"
    RING_TILBAKE = "ring_tilbake"


class Videre(str, Enum):
    INGENTING_MER = "ingenting_mer"
    RING_KUNDEN = "ring_kunden"
    NY_AVTALE = "ny_avtale"


# ---------------------------------------------------------------------------
# Tabeller
# ---------------------------------------------------------------------------

class Firma(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    navn: str

    brukere: list["Bruker"] = Relationship(back_populates="firma")
    kunder: list["Kunde"] = Relationship(back_populates="firma")


class Bruker(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    firma_id: int = Field(foreign_key="firma.id", index=True)
    navn: str
    telefon: str | None = None
    rolle: Rolle = Rolle.MONTOR
    aktiv: bool = True             # profilen lagres så lenge personen er ansatt
    opprettet: datetime = Field(default_factory=naa, sa_type=DateTime(timezone=True))

    # Innlogging (F14). Passordet lagres aldri i klartekst – bare en hash med salt.
    brukernavn: str | None = Field(default=None, unique=True, index=True)
    passord_hash: str | None = None
    salt: str | None = None
    
    firma: Firma = Relationship(back_populates="brukere")
    jobber: list["Jobb"] = Relationship(
        back_populates="montor",
        sa_relationship_kwargs={"foreign_keys": "[Jobb.montor_id]"},
    )


class Kunde(SQLModel, table=True):
    id: int | None = Field(default=None, primary_key=True)
    firma_id: int = Field(foreign_key="firma.id", index=True)
    navn: str
    telefon: str | None = None
    gateadresse: str
    postnummer: str | None = None
    sted: str | None = None
    breddegrad: float | None = None    # for kart og veibeskrivelse
    lengdegrad: float | None = None

    firma: Firma = Relationship(back_populates="kunder")
    jobber: list["Jobb"] = Relationship(back_populates="kunde")


class Jobb(SQLModel, table=True):
    """Én linje i dagsplanen."""
    id: int | None = Field(default=None, primary_key=True)
    montor_id: int = Field(foreign_key="bruker.id", index=True)
    kunde_id: int = Field(foreign_key="kunde.id", index=True)
    opprettet_av_id: int | None = Field(default=None, foreign_key="bruker.id")

    dato: date = Field(index=True)
    starttid: time
    sluttid: time
    oppdrag: str                       # f.eks. «Bytte vindu, kjøkken»
    rekkefolge: int = 1                # jobb 2 av 5
    status: JobbStatus = JobbStatus.PLANLAGT

    montor: Bruker = Relationship(
        back_populates="jobber",
        sa_relationship_kwargs={"foreign_keys": "[Jobb.montor_id]"},
    )
    kunde: Kunde = Relationship(back_populates="jobber")
    registreringer: list["Registrering"] = Relationship(back_populates="jobb")


class Registrering(SQLModel, table=True):
    """Selve tommeltrykket. Lagres i 5 år."""
    id: int | None = Field(default=None, primary_key=True)
    jobb_id: int = Field(foreign_key="jobb.id", index=True)
    bruker_id: int = Field(foreign_key="bruker.id", index=True)
    tidspunkt: datetime = Field(default_factory=naa, sa_type=DateTime(timezone=True))

    hva_skjedde: HvaSkjedde
    videre: Videre = Videre.INGENTING_MER
    videre_tidspunkt: datetime | None = Field(
        default=None, sa_type=DateTime(timezone=True)
    )                                  # f.eks. «Ring fredag kl. 09»
    tekst: str | None = None           # talemeldingen gjort om til tekst
    sekunder_brukt: int | None = None  # «Registrert på 5 sek»

    jobb: Jobb = Relationship(back_populates="registreringer")

class KontorSvar(SQLModel, table=True):
    """F22: Et svar fra kontoret på en registrering, f.eks. «Ny tid er booket»."""
    id: int | None = Field(default=None, primary_key=True)
    registrering_id: int = Field(foreign_key="registrering.id", index=True)  # svaret gjelder denne registreringen
    tekst: str                         # f.eks. «Ny tid er booket»
    tidspunkt: datetime = Field(default_factory=naa, sa_type=DateTime(timezone=True))
    lest: bool = False                 # blir True når montøren har sett svaret
      
class Feilmelding(SQLModel, table=True):
    """
    Montøren melder fra om at en registrering er feil (retten til retting, GDPR).
    Kontoret ser på meldingen og retter registreringen.
    """
    id: int | None = Field(default=None, primary_key=True)
    registrering_id: int = Field(foreign_key="registrering.id", index=True)
    bruker_id: int = Field(foreign_key="bruker.id", index=True)
    tekst: str                         # hva montøren mener er feil
    tidspunkt: datetime = Field(default_factory=naa, sa_type=DateTime(timezone=True))
