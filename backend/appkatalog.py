"""F26: Appkatalog med samtykke.

Bedriften (firmaet) velger hvilke apper som skal være med i huben, og godkjenner
hva hver app får tilgang til. Påkrevde tilganger må godkjennes for at appen kan
legges til. Valgfrie tilganger kan slås av, og appen må da klare seg uten dem.
Alt lagres per firma, så bedriftenes valg holdes adskilt.
"""
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy import DateTime, UniqueConstraint
from sqlmodel import Field, SQLModel, select

from . import database as db
from .models import naa


@dataclass(frozen=True)
class Tilgang:
    navn: str          # f.eks. "registreringer"
    tekst: str         # det admin ser i samtykkebildet
    paakrevd: bool


@dataclass(frozen=True)
class App:
    id: str
    navn: str
    beskrivelse: str
    tilganger: tuple[Tilgang, ...]


KATALOG: tuple[App, ...] = (
    App("feltappen", "Feltappen", "Montøren ser dagen sin og registrerer jobber.", (
        Tilgang("jobber", "Se og oppdatere montørens egne jobber", True),
        Tilgang("registreringer", "Lagre registreringer fra feltet", True),
    )),
    App("kontorstatus", "Kontorstatus", "Kontoret ser status på dagens jobber.", (
        Tilgang("alle_jobber", "Se alle jobbene i firmaet for i dag", True),
        Tilgang("kalde_henvendelser", "Vise varsel om oppfølginger som har passert fristen", False),
    )),
    App("registreringer", "Registreringer", "Kontoret ser hva montørene har registrert.", (
        Tilgang("registreringer", "Lese registreringene fra feltet", True),
        Tilgang("svar_fra_kontoret", "Vise svar kontoret har sendt til montøren", False),
    )),
)

# Appene som er med fra start, så huben virker som før for nye firma.
STANDARD_APPER = ("feltappen", "kontorstatus", "registreringer")


class InstallertApp(SQLModel, table=True):
    """En app som et firma har lagt til i huben."""
    __table_args__ = (UniqueConstraint("firma_id", "app_id"),)
    id: int | None = Field(default=None, primary_key=True)
    firma_id: int = Field(foreign_key="firma.id", index=True)
    app_id: str
    lagt_til: datetime = Field(default_factory=naa, sa_type=DateTime(timezone=True))


class AppSamtykke(SQLModel, table=True):
    """Hvilke tilganger firmaet har godkjent for en app (samtykke)."""
    __table_args__ = (UniqueConstraint("firma_id", "app_id", "tilgang"),)
    id: int | None = Field(default=None, primary_key=True)
    firma_id: int = Field(foreign_key="firma.id", index=True)
    app_id: str
    tilgang: str
    godkjent: bool
    endret: datetime = Field(default_factory=naa, sa_type=DateTime(timezone=True))


def _sikre_tabeller() -> None:
    SQLModel.metadata.create_all(db.engine)


def finn_app(app_id: str) -> App:
    for app in KATALOG:
        if app.id == app_id:
            return app
    raise KeyError(f"Ukjent app: {app_id}")


def legg_til_app(firma_id: int, app_id: str, godkjente: set[str]) -> None:
    """Legger appen til i huben med tilgangene admin har godkjent.
    Kaster ValueError hvis en påkrevd tilgang mangler (da får appen ikke virke)."""
    app = finn_app(app_id)
    mangler = [t.tekst for t in app.tilganger if t.paakrevd and t.navn not in godkjente]
    if mangler:
        raise ValueError("Appen trenger disse tilgangene: " + "; ".join(mangler))

    _sikre_tabeller()
    with db.ny_session() as s:
        finnes = s.exec(select(InstallertApp).where(
            InstallertApp.firma_id == firma_id, InstallertApp.app_id == app_id)).first()
        if finnes is None:
            s.add(InstallertApp(firma_id=firma_id, app_id=app_id))
        for t in app.tilganger:
            rad = s.exec(select(AppSamtykke).where(
                AppSamtykke.firma_id == firma_id, AppSamtykke.app_id == app_id,
                AppSamtykke.tilgang == t.navn)).first()
            if rad is None:
                rad = AppSamtykke(firma_id=firma_id, app_id=app_id, tilgang=t.navn,
                                  godkjent=t.navn in godkjente)
            else:
                rad.godkjent = t.navn in godkjente
                rad.endret = naa()
            s.add(rad)
        s.commit()


def fjern_app(firma_id: int, app_id: str) -> None:
    """Fjerner appen fra huben og trekker tilbake alle samtykkene.
    Samtykkene settes til ikke godkjent i stedet for å slettes, så det er sporbart
    hva som var godkjent og når det ble trukket tilbake."""
    _sikre_tabeller()
    with db.ny_session() as s:
        for rad in s.exec(select(InstallertApp).where(
                InstallertApp.firma_id == firma_id, InstallertApp.app_id == app_id)).all():
            s.delete(rad)
        for rad in s.exec(select(AppSamtykke).where(
                AppSamtykke.firma_id == firma_id, AppSamtykke.app_id == app_id)).all():
            rad.godkjent = False
            rad.endret = naa()
            s.add(rad)
        s.commit()


def installerte_apper(firma_id: int) -> list[str]:
    """App-id-ene firmaet har lagt til, i katalogens rekkefølge.
    Første gang et firma åpner huben, legges standardappene til automatisk."""
    _sikre_tabeller()
    with db.ny_session() as s:
        rader = s.exec(select(InstallertApp).where(InstallertApp.firma_id == firma_id)).all()
        har_samtykker = s.exec(select(AppSamtykke).where(
            AppSamtykke.firma_id == firma_id)).first() is not None
    if not rader and not har_samtykker:
        for app_id in STANDARD_APPER:
            app = finn_app(app_id)
            legg_til_app(firma_id, app_id, {t.navn for t in app.tilganger})
        return list(STANDARD_APPER)
    ider = {r.app_id for r in rader}
    return [a.id for a in KATALOG if a.id in ider]


def godkjente_tilganger(firma_id: int, app_id: str) -> set[str]:
    _sikre_tabeller()
    with db.ny_session() as s:
        rader = s.exec(select(AppSamtykke).where(
            AppSamtykke.firma_id == firma_id, AppSamtykke.app_id == app_id,
            AppSamtykke.godkjent == True)).all()  # noqa: E712
    return {r.tilgang for r in rader}


def har_tilgang(firma_id: int, app_id: str, tilgang: str) -> bool:
    """Brukes av appene i huben før de viser noe som krever samtykke."""
    return app_id in installerte_apper(firma_id) and tilgang in godkjente_tilganger(firma_id, app_id)