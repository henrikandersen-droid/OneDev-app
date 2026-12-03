"""
F19: Hindre dobbelregistrering.

Sjekker om en kunde eller adresse allerede finnes, selv om den er skrevet
litt annerledes. Disse regnes for eksempel som like:

    «Hansen Bygg AS»  og  «hansen bygg»
    «Storgata 12»     og  «Storgt. 12, 0155 Oslo»

Den tåler også små skrivefeil:

    «Hansen Bygg»     og  «Hansn Bygg»
    «Storgata 12»     og  «Storgte 12»
"""

from dataclasses import asdict, is_dataclass
from difflib import SequenceMatcher

# Ord som fjernes fra kundenavn, fordi de ikke sier noe om hvem kunden er.
SELSKAPSFORMER = ["as", "asa", "ans", "da", "enk"]

# Ulike måter å skrive «gate» og «vei» på.
GATE_OG_VEI = {
    "gaten": "gate",
    "gata": "gate",
    "gt": "gate",
    "veien": "vei",
    "vegen": "vei",
    "veg": "vei",
    "vn": "vei",
}

# Hvor like to navn må være for å regnes som «nesten like» (0 = helt ulike, 1 = helt like).
# 0.9 fanger én manglende eller ekstra bokstav, men ikke navn som er reelt forskjellige
# (f.eks. «Berg Rør» og «Bergen Rør»).
LIKHETSGRENSE = 0.9

# --- Sikkerhet ---------------------------------------------------------------

# Lengre tekst enn dette blir kuttet før sammenligning.
MAKS_LENGDE = 200

# Det eneste advarselen trenger å vise. Alt annet (telefon, kontaktperson,
# beskrivelse) blir fjernet før treffene sendes tilbake (dataminimering).
TRYGGE_FELT = ["id", "kunde", "adresse", "opprettet", "tidspunkt"]


def bare_trygge_felt(henvendelse):
    """Lager en kopi av henvendelsen med bare feltene i TRYGGE_FELT."""
    trygg = {}
    for felt in TRYGGE_FELT:
        if felt in henvendelse:
            trygg[felt] = henvendelse[felt]
    return trygg


# --- Sammenligning -----------------------------------------------------------

def del_opp_i_ord(tekst):
    """«Storgt. 12, Oslo» → ["storgt", "12", "oslo"]"""
    tekst = tekst[:MAKS_LENGDE]          # sikkerhet: bare de første 200 tegnene
    tekst = tekst.lower()
    tekst = tekst.replace("a/s", "as")
    tekst = tekst.replace("&", " og ")
    for tegn in [".", ",", "-", "/"]:
        tekst = tekst.replace(tegn, " ")
    return tekst.split()


def normaliser_kunde(navn):
    """«Hansen Bygg AS» → «hansen bygg»"""
    ord_uten_selskapsform = []
    for ord in del_opp_i_ord(navn):
        if ord not in SELSKAPSFORMER:
            ord_uten_selskapsform.append(ord)
    return " ".join(ord_uten_selskapsform)


def normaliser_adresse(adresse):
    """«Storgt. 12 B, 0155 Oslo» → «storgate12b»"""
    gateadresse = adresse.split(",")[0]   # bare det som står før kommaet

    resultat = ""
    for ord in del_opp_i_ord(gateadresse):
        for skrivemate, riktig in GATE_OG_VEI.items():
            if ord.endswith(skrivemate):
                ord = ord[: -len(skrivemate)] + riktig
                break
        resultat += ord
    return resultat


# --- Nesten lik (skrivefeil) -------------------------------------------------

def ligner(a, b):
    """
    Er to normaliserte tekster like, eller nesten like?
    «hansen bygg» og «hansn bygg» → True
    """
    if a == "" or b == "":
        return False
    if a == b:
        return True
    likhet = SequenceMatcher(None, a, b).ratio()   # et tall mellom 0 og 1
    return likhet >= LIKHETSGRENSE


def del_adresse(normalisert):
    """
    Deler en normalisert adresse i gatenavn og husnummer.
    «storgate12b» → («storgate», «12b»)
    """
    gate = ""
    nummer = ""
    for tegn in normalisert:
        if nummer == "" and not tegn.isdigit():
            gate += tegn
        else:
            nummer += tegn
    return gate, nummer


def adresse_ligner(a, b):
    """
    Husnummeret må være HELT likt («12» og «14» er ulike adresser),
    men gatenavnet kan ha en liten skrivefeil.
    """
    gate_a, nummer_a = del_adresse(a)
    gate_b, nummer_b = del_adresse(b)
    if nummer_a != nummer_b:
        return False
    return ligner(gate_a, gate_b)


def finn_duplikater(kunde, adresse, eksisterende):
    """
    Går gjennom alle eksisterende henvendelser og finner de som har
    samme (eller nesten samme) kunde eller adresse som den nye.

    «eksisterende» kan være ordbøker (fra databasen/API-et) eller
    dataclass-objekter som Job fra app/models.py – begge fungerer.

    Treffene er alltid ordbøker, og inneholder bare feltene i TRYGGE_FELT.
    """
    ny_kunde = normaliser_kunde(kunde)
    ny_adresse = normaliser_adresse(adresse)

    kunde_treff = []
    adresse_treff = []

    for henvendelse in eksisterende:
        if is_dataclass(henvendelse):
            henvendelse = asdict(henvendelse)   # Job → ordbok, så .get() virker

        gammel_kunde = normaliser_kunde(henvendelse.get("kunde") or "")
        gammel_adresse = normaliser_adresse(henvendelse.get("adresse") or "")

        if ligner(ny_kunde, gammel_kunde):
            kunde_treff.append(bare_trygge_felt(henvendelse))

        if ny_adresse != "" and adresse_ligner(ny_adresse, gammel_adresse):
            adresse_treff.append(bare_trygge_felt(henvendelse))

    return {"kunde_treff": kunde_treff, "adresse_treff": adresse_treff}