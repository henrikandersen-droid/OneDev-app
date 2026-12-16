"""
Databasekobling og funksjoner for Tommeltrykk.

Alt appen trenger for å hente og lagre data går via funksjonene her,
slik at resten av koden aldri trenger å vite hvilken database som brukes.
"""
import hashlib
import hmac
import os
import secrets
from pathlib import Path
from datetime import date, datetime, time, timedelta, timezone
from dotenv import load_dotenv
from sqlalchemy.orm import selectinload
from sqlmodel import Session, SQLModel, create_engine, select

from .models import (
    Bruker,
    Feilmelding,
    HvaSkjedde,
    Jobb,
    JobbStatus,
    KontorSvar,
    Registrering,
    Videre,
    naa,
)
from .models import Kunde, Rolle  # F23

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


# Innlogging (F14)

def lag_passord_hash(passord: str, salt: str) -> str:
    """Gjør passordet om til en hash (samme metode som F14 brukte)."""
    return hashlib.pbkdf2_hmac(
        "sha256", passord.encode("utf-8"), bytes.fromhex(salt), 200_000
    ).hex()


def sett_passord(bruker: Bruker, passord: str) -> None:
    """Gir brukeren et nytt passord. Bare hashen og saltet lagres."""
    bruker.salt = secrets.token_hex(16)
    bruker.passord_hash = lag_passord_hash(passord, bruker.salt)


def logg_inn(brukernavn: str, passord: str) -> Bruker | None:
    """
    Sjekker brukernavn og passord. Returnerer brukeren hvis det stemmer,
    ellers None. Brukere som ikke lenger er ansatt (aktiv=False), slipper ikke inn.
    """
    with ny_session() as s:
        bruker = s.exec(
            select(Bruker).where(Bruker.brukernavn == brukernavn.strip().lower())
        ).first()

    if bruker is None or not bruker.aktiv or not bruker.passord_hash:
        return None

    riktig = hmac.compare_digest(
        lag_passord_hash(passord, bruker.salt), bruker.passord_hash
    )
    return bruker if riktig else None

# Montør

def tell_registreringer(bruker_id: int) -> int:
    """Hvor mange jobbregistreringer som er lagret om brukeren (til Mine data)."""
    with ny_session() as s:
        return len(s.exec(select(Registrering.id).where(Registrering.bruker_id == bruker_id)).all())

def hent_bruker(bruker_id: int) -> Bruker | None:
    with ny_session() as s:
        return s.get(Bruker, bruker_id)
    
def hent_bruker_med_firma(bruker_id: int) -> Bruker | None:        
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
    
def hent_mine_registreringer(bruker_id: int) -> list[Registrering]:
    """Alle jobbregistreringene til brukeren, nyeste først (til Mine data)."""
    with ny_session() as s:
        sporring = (
            select(Registrering)
            .where(Registrering.bruker_id == bruker_id)
            .order_by(Registrering.tidspunkt.desc())
            .options(selectinload(Registrering.jobb).selectinload(Jobb.kunde))
        )
        return list(s.exec(sporring).all())


def meld_feil(registrering_id: int, bruker_id: int, tekst: str) -> Feilmelding:
    """Lagrer at montøren mener en registrering er feil, så kontoret kan rette den."""
    tekst = tekst.strip()[:500]        # ingen tomme eller veldig lange meldinger
    if not tekst:
        raise ValueError("Skriv hva som er feil.")
    with ny_session() as s:
        melding = Feilmelding(registrering_id=registrering_id, bruker_id=bruker_id, tekst=tekst)
        s.add(melding)
        s.commit()
        s.refresh(melding)
        return melding


def hent_meldte_feil(bruker_id: int) -> set[int]:
    """Id-ene til registreringene brukeren har meldt feil på."""
    with ny_session() as s:
        return set(s.exec(select(Feilmelding.registrering_id)
                          .where(Feilmelding.bruker_id == bruker_id)).all())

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


"""
Databasekobling og funksjoner for Tommeltrykk.

Alt appen trenger for å hente og lagre data går via funksjonene her,
slik at resten av koden aldri trenger å vite hvilken database som brukes.
"""
import hashlib
import hmac
import os
import secrets
from pathlib import Path
from datetime import date, datetime, time, timedelta, timezone
from dotenv import load_dotenv
from sqlalchemy.orm import selectinload
from sqlmodel import Session, SQLModel, create_engine, select

from .models import (
    Bruker,
    Feilmelding,
    HvaSkjedde,
    Jobb,
    JobbStatus,
    KontorSvar,
    Registrering,
    Videre,
    naa,
)
from .models import Kunde, Rolle  # F23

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


# Innlogging (F14)

def lag_passord_hash(passord: str, salt: str) -> str:
    """Gjør passordet om til en hash (samme metode som F14 brukte)."""
    return hashlib.pbkdf2_hmac(
        "sha256", passord.encode("utf-8"), bytes.fromhex(salt), 200_000
    ).hex()


def sett_passord(bruker: Bruker, passord: str) -> None:
    """Gir brukeren et nytt passord. Bare hashen og saltet lagres."""
    bruker.salt = secrets.token_hex(16)
    bruker.passord_hash = lag_passord_hash(passord, bruker.salt)


def logg_inn(brukernavn: str, passord: str) -> Bruker | None:
    """
    Sjekker brukernavn og passord. Returnerer brukeren hvis det stemmer,
    ellers None. Brukere som ikke lenger er ansatt (aktiv=False), slipper ikke inn.
    """
    with ny_session() as s:
        bruker = s.exec(
            select(Bruker).where(Bruker.brukernavn == brukernavn.strip().lower())
        ).first()

    if bruker is None or not bruker.aktiv or not bruker.passord_hash:
        return None

    riktig = hmac.compare_digest(
        lag_passord_hash(passord, bruker.salt), bruker.passord_hash
    )
    return bruker if riktig else None

# Montør

def tell_registreringer(bruker_id: int) -> int:
    """Hvor mange jobbregistreringer som er lagret om brukeren (til Mine data)."""
    with ny_session() as s:
        return len(s.exec(select(Registrering.id).where(Registrering.bruker_id == bruker_id)).all())

def hent_bruker(bruker_id: int) -> Bruker | None:
    with ny_session() as s:
        return s.get(Bruker, bruker_id)
    
def hent_bruker_med_firma(bruker_id: int) -> Bruker | None:        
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
    
def hent_mine_registreringer(bruker_id: int) -> list[Registrering]:
    """Alle jobbregistreringene til brukeren, nyeste først (til Mine data)."""
    with ny_session() as s:
        sporring = (
            select(Registrering)
            .where(Registrering.bruker_id == bruker_id)
            .order_by(Registrering.tidspunkt.desc())
            .options(selectinload(Registrering.jobb).selectinload(Jobb.kunde))
        )
        return list(s.exec(sporring).all())


def meld_feil(registrering_id: int, bruker_id: int, tekst: str) -> Feilmelding:
    """Lagrer at montøren mener en registrering er feil, så kontoret kan rette den."""
    tekst = tekst.strip()[:500]        # ingen tomme eller veldig lange meldinger
    if not tekst:
        raise ValueError("Skriv hva som er feil.")
    with ny_session() as s:
        melding = Feilmelding(registrering_id=registrering_id, bruker_id=bruker_id, tekst=tekst)
        s.add(melding)
        s.commit()
        s.refresh(melding)
        return melding


def hent_meldte_feil(bruker_id: int) -> set[int]:
    """Id-ene til registreringene brukeren har meldt feil på."""
    with ny_session() as s:
        return set(s.exec(select(Feilmelding.registrering_id)
                          .where(Feilmelding.bruker_id == bruker_id)).all())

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

        # F45: bare montøren som har jobben, kan registrere på den.
        # Ellers kunne hvem som helst sende "ferdig" på en annens jobb via API-et.
        if jobb.montor_id != bruker_id:
            raise PermissionError(f"Bruker {bruker_id} har ikke tilgang til jobb {jobb_id}")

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
        # Svar fra kontoret og feilmeldinger hører til registreringen, så de slettes også.
        for svar in s.exec(select(KontorSvar).where(KontorSvar.registrering_id == reg.id)).all():
            s.delete(svar)
        for melding in s.exec(select(Feilmelding).where(Feilmelding.registrering_id == reg.id)).all():
            s.delete(melding)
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


# ---------------------------------------------------------------------------
# Sjef: legge inn dagsplan (F23)
# ---------------------------------------------------------------------------

def hent_montorer(firma_id: int | None = None) -> list[Bruker]:
    """Aktive montører (håndverkere) som sjefen kan legge inn jobber for."""
    with ny_session() as s:
        sporring = select(Bruker).where(Bruker.rolle == Rolle.MONTOR, Bruker.aktiv == True)  # noqa: E712
        if firma_id is not None:
            sporring = sporring.where(Bruker.firma_id == firma_id)
        return list(s.exec(sporring.order_by(Bruker.navn)).all())


def hent_kunder(firma_id: int | None = None) -> list[Kunde]:
    """Kundene sjefen kan velge mellom når en jobb legges inn."""
    with ny_session() as s:
        sporring = select(Kunde)
        if firma_id is not None:
            sporring = sporring.where(Kunde.firma_id == firma_id)
        return list(s.exec(sporring.order_by(Kunde.navn)).all())


def legg_til_i_dagsplan(
    montor_id: int,
    kunde_id: int,
    dato: date,
    starttid: time,
    sluttid: time,
    oppdrag: str,
    opprettet_av_id: int | None = None,
) -> Jobb:
    """
    Sjefen legger en jobb inn i dagsplanen til en montør.
    Jobben havner i samme tabell som montørens «Dagens jobber» leser fra,
    så den dukker opp i appen med en gang. Rekkefølgen settes etter starttid.
    """
    oppdrag = oppdrag.strip()
    if not oppdrag:
        raise ValueError("Skriv hva jobben gjelder.")
    if sluttid <= starttid:
        raise ValueError("Sluttid må være etter starttid.")
    if dato < date.today():
        raise ValueError("Du kan ikke legge inn jobber bakover i tid.")

    with ny_session() as s:
        montor = s.get(Bruker, montor_id)
        if montor is None or montor.rolle != Rolle.MONTOR:
            raise LookupError(f"Fant ingen montør med id {montor_id}")
        kunde = s.get(Kunde, kunde_id)
        if kunde is None or kunde.firma_id != montor.firma_id:
            raise LookupError(f"Fant ingen kunde med id {kunde_id}")
        
        # Ingen dobbeltbooking: jobben kan ikke overlappe en annen jobb samme dag.
        overlapp = s.exec(
            select(Jobb).where(
                Jobb.montor_id == montor_id,
                Jobb.dato == dato,
                Jobb.starttid < sluttid,
                Jobb.sluttid > starttid,
            )
        ).first()
        if overlapp is not None:
            raise ValueError(
                f"{montor.navn} har allerede en jobb "
                f"{overlapp.starttid:%H:%M}–{overlapp.sluttid:%H:%M} denne dagen."
            )
        
        jobb = Jobb(
            montor_id=montor_id,
            kunde_id=kunde_id,
            opprettet_av_id=opprettet_av_id,
            dato=dato,
            starttid=starttid,
            sluttid=sluttid,
            oppdrag=oppdrag,
        )
        s.add(jobb)
        s.flush()

        # Nummerer dagens jobber på nytt etter klokkeslett (jobb 1 av 5 osv.)
        dagens = s.exec(
            select(Jobb)
            .where(Jobb.montor_id == montor_id, Jobb.dato == dato)
            .order_by(Jobb.starttid, Jobb.id)
        ).all()
        for nummer, j in enumerate(dagens, start=1):
            j.rekkefolge = nummer
            s.add(j)

        s.commit()
        s.refresh(jobb)
        return jobb