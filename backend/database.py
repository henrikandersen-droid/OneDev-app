"""
Databasekobling og funksjoner for Tommeltrykk.

Alt appen trenger for å hente og lagre data går via funksjonene her,
slik at resten av koden aldri trenger å vite hvilken database som brukes.
"""

import os
from pathlib import Path
from datetime import date, datetime, timedelta, timezone

from dotenv import load_dotenv
from sqlalchemy.orm import selectinload
from sqlmodel import Session, SQLModel, create_engine, select

from .models import (
    Bruker,
    HvaSkjedde,
    Jobb,
    JobbStatus,
    KontorSvar,
    Registrering,
    Videre,
    naa,
)

load_dotenv()

# Leses fra .env hvis den finnes, ellers brukes en lokal SQLite-fil.
# Når dere senere bytter til PostgreSQL, endrer dere bare DATABASE_URL i .env.
# app.db ligger alltid i prosjektmappen, uansett hvilken mappe appen eller API-et startes fra.
PROSJEKTMAPPE = Path(__file__).resolve().parent.parent
DATABASE_URL = os.getenv(
    "DATABASE_URL", f"sqlite:///{(PROSJEKTMAPPE / 'app.db').as_posix()}"
)

# check_same_thread=False trengs fordi API-et kan bruke SQLite fra flere tråder.
_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, echo=False, connect_args=_connect_args)

ANGRE_SEKUNDER = 5


def opprett_database() -> None:
    """Lager alle tabellene hvis de ikke finnes fra før."""
    SQLModel.metadata.create_all(engine)


def ny_session() -> Session:
    return Session(engine)


def hent_bruker(bruker_id: int) -> Bruker | None:
    with ny_session() as s:
        return s.get(Bruker, bruker_id)
    

def hent_bruker_med_firma(bruker_id: int) -> Bruker | None:          # ← NY
    """Henter brukeren sammen med firmaet (til profilsiden)."""
    with ny_session() as s:
        sporring = (
            select(Bruker)
            .where(Bruker.id == bruker_id)
            .options(selectinload(Bruker.firma))
        )
        return s.exec(sporring).first()


def hent_dagens_jobber(bruker_id: int, dato: date | None = None) -> list[Jobb]:
    """Dagsplanen for en montør, sortert i rekkefølge. Kunden lastes med."""
    dato = dato or date.today()
    with ny_session() as s:
        sporring = (
            select(Jobb)
            .where(Jobb.montor_id == bruker_id, Jobb.dato == dato)
            .order_by(Jobb.rekkefolge)
            .options(selectinload(Jobb.kunde), selectinload(Jobb.registreringer))
        )
        return list(s.exec(sporring).all())

def hent_alle_jobber(bruker_id: int) -> list[Jobb]:
    """Alle jobbene til en montør (alle datoer), sortert etter dato og tid. Kunden lastes med."""
    with ny_session() as s:
        sporring = (
            select(Jobb)
            .where(Jobb.montor_id == bruker_id)
            .order_by(Jobb.dato, Jobb.starttid)
            .options(selectinload(Jobb.kunde))
        )
        return list(s.exec(sporring).all())

def hent_jobb(jobb_id: int) -> Jobb | None:
    with ny_session() as s:
        sporring = (
            select(Jobb)
            .where(Jobb.id == jobb_id)
            .options(
                selectinload(Jobb.kunde),
                selectinload(Jobb.montor),
                selectinload(Jobb.registreringer),
            )
        )
        return s.exec(sporring).first()


def lagre_registrering(
    jobb_id: int,
    bruker_id: int,
    hva_skjedde: HvaSkjedde,
    videre: Videre = Videre.INGENTING_MER,
    videre_tidspunkt=None,
    tekst: str | None = None,
    sekunder_brukt: int | None = None,
) -> Registrering:
    """Lagrer et tommeltrykk og oppdaterer status på jobben."""
    with ny_session() as s:
        jobb = s.get(Jobb, jobb_id)
        if jobb is None:
            raise ValueError(f"Fant ingen jobb med id {jobb_id}")

        reg = Registrering(
            jobb_id=jobb_id,
            bruker_id=bruker_id,
            hva_skjedde=hva_skjedde,
            videre=videre,
            videre_tidspunkt=videre_tidspunkt,
            tekst=tekst,
            sekunder_brukt=sekunder_brukt,
        )
        s.add(reg)

        # Krever det noe mer, flagges jobben for oppfølging hos kontoret.
        if videre == Videre.INGENTING_MER:
            jobb.status = JobbStatus.REGISTRERT
        else:
            jobb.status = JobbStatus.OPPFOLGING
        s.add(jobb)

        _sett_neste_jobb_som_naa(s, jobb)

        s.commit()
        s.refresh(reg)
        return reg


def angre_registrering(registrering_id: int, bruker_id: int) -> bool:
    """
    Sletter en registrering hvis den tilhører brukeren og er yngre enn ANGRE_SEKUNDER.
    Returnerer True hvis den ble angret.
    """
    with ny_session() as s:
        reg = s.get(Registrering, registrering_id)
        if reg is None or reg.bruker_id != bruker_id:
            return False

        tidspunkt = reg.tidspunkt
        if tidspunkt.tzinfo is None:          # SQLite gir tilbake uten tidssone
            tidspunkt = tidspunkt.replace(tzinfo=timezone.utc)
        if naa() - tidspunkt > timedelta(seconds=ANGRE_SEKUNDER):
            return False

        jobb = s.get(Jobb, reg.jobb_id)
        s.delete(reg)
        if jobb is not None:
            # Jobben som ble satt til «nå» etter registreringen, går tilbake til planlagt.
            for annen in s.exec(
                select(Jobb).where(
                    Jobb.montor_id == jobb.montor_id,
                    Jobb.dato == jobb.dato,
                    Jobb.status == JobbStatus.NAA,
                    Jobb.id != jobb.id,
                )
            ).all():
                annen.status = JobbStatus.PLANLAGT
                s.add(annen)
            jobb.status = JobbStatus.NAA
            s.add(jobb)
        s.commit()
        return True


def hent_hendelser(bruker_id: int, dato: date | None = None) -> list[Registrering]:
    """Alt montøren har registrert i dag, nyeste først."""
    dato = dato or date.today()
    with ny_session() as s:
        sporring = (
            select(Registrering)
            .join(Jobb)
            .where(Registrering.bruker_id == bruker_id, Jobb.dato == dato)
            .order_by(Registrering.tidspunkt.desc())
            .options(selectinload(Registrering.jobb).selectinload(Jobb.kunde))
        )
        return list(s.exec(sporring).all())


# ---------------------------------------------------------------------------
# Kontor
# ---------------------------------------------------------------------------
def hent_apne_oppfolginger(firma_id: int) -> list[Jobb]:
    """Jobber i firmaet som venter på oppfølging fra kontoret (alle datoer)."""
    with ny_session() as s:
        sporring = (
            select(Jobb)
            .join(Bruker, Jobb.montor_id == Bruker.id)
            .where(Bruker.firma_id == firma_id, Jobb.status == JobbStatus.OPPFOLGING)
            .options(selectinload(Jobb.kunde), selectinload(Jobb.registreringer))
        )
        return list(s.exec(sporring).all())


def marker_fulgt_opp(jobb_id: int) -> None:
    """Kontoret har fulgt opp. Endrer bare jobber som faktisk venter på oppfølging."""
    with ny_session() as s:
        jobb = s.get(Jobb, jobb_id)
        if jobb is not None and jobb.status == JobbStatus.OPPFOLGING:
            jobb.status = JobbStatus.REGISTRERT
            s.add(jobb)
            s.commit()

def hent_kontorstatus(firma_id: int, dato: date | None = None) -> list[Jobb]:
    """Alle jobbene i firmaet for en dag - det kontoret ser."""
    dato = dato or date.today()
    with ny_session() as s:
        sporring = (
            select(Jobb)
            .join(Bruker, Jobb.montor_id == Bruker.id)
            .where(Bruker.firma_id == firma_id, Jobb.dato == dato)
            .order_by(Jobb.montor_id, Jobb.rekkefolge)
            .options(
                selectinload(Jobb.kunde),
                selectinload(Jobb.montor),
                selectinload(Jobb.registreringer),
            )
        )
        return list(s.exec(sporring).all())


# ---------------------------------------------------------------------------
# Svar fra kontoret (F22)
# ---------------------------------------------------------------------------

def lagre_kontor_svar(registrering_id: int, tekst: str) -> KontorSvar:
    """Kontoret svarer på en registrering, f.eks. «Ny tid er booket»."""
    with ny_session() as s:
        if s.get(Registrering, registrering_id) is None:
            raise ValueError(f"Fant ingen registrering med id {registrering_id}")

        svar = KontorSvar(registrering_id=registrering_id, tekst=tekst.strip())
        s.add(svar)
        s.commit()
        s.refresh(svar)
        return svar


def hent_svar_til_montor(bruker_id: int) -> list[tuple[KontorSvar, Registrering]]:
    """Alle svar kontoret har sendt til en montør, nyeste først.
    Registreringen (med jobb og kunde) følger med, så appen kan vise hvilken kunde svaret gjelder."""
    with ny_session() as s:
        sporring = (
            select(KontorSvar, Registrering)
            .join(Registrering, KontorSvar.registrering_id == Registrering.id)
            .where(Registrering.bruker_id == bruker_id)
            .order_by(KontorSvar.tidspunkt.desc())
            .options(selectinload(Registrering.jobb).selectinload(Jobb.kunde))
        )
        return list(s.exec(sporring).all())


def marker_svar_som_lest(svar_ider: list[int]) -> None:
    """Montøren har sett disse svarene, så de vises ikke som nye lenger."""
    with ny_session() as s:
        for svar_id in svar_ider:
            svar = s.get(KontorSvar, svar_id)
            if svar is not None and not svar.lest:
                svar.lest = True
                s.add(svar)
        s.commit()


# ---------------------------------------------------------------------------
# Hjelpefunksjoner
# ---------------------------------------------------------------------------

def lokal_tid(tidspunkt: datetime) -> datetime:
    """
    Gjør et lagret tidspunkt (UTC) om til lokal tid på maskinen, for visning.
    SQLite tar ikke vare på tidssonen, så vi legger UTC på igjen først.
    """
    if tidspunkt.tzinfo is None:
        tidspunkt = tidspunkt.replace(tzinfo=timezone.utc)
    return tidspunkt.astimezone()


def _sett_neste_jobb_som_naa(s: Session, ferdig_jobb: Jobb) -> None:
    """Når en jobb registreres, blir neste planlagte jobb samme dag «nå»."""
    neste = s.exec(
        select(Jobb)
        .where(
            Jobb.montor_id == ferdig_jobb.montor_id,
            Jobb.dato == ferdig_jobb.dato,
            Jobb.rekkefolge > ferdig_jobb.rekkefolge,
            Jobb.status == JobbStatus.PLANLAGT,
        )
        .order_by(Jobb.rekkefolge)
    ).first()
    if neste is not None:
        neste.status = JobbStatus.NAA
        s.add(neste)