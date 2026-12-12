"""
Francouzský katalog firem – obdoba katalog_sk.py pro trh "fr".

Proč to není opis slovenského katalogu
--------------------------------------
Francouzské obdoby Firmy.cz / Zlatých stránek (PagesJaunes apod.) roboty
blokují, takže se NEPOUŽÍVAJÍ. Veřejné registry firem (API Recherche
d'entreprises, annuaire-entreprises.data.gouv.fr) e-maily neobsahují. Pro
Francii proto platí:

  * fleuristes (kvetinarstvi_fr) a massage bien-être (masaze_fr): jediný čistý
    zdroj je OpenStreetMap (main.py → scraper.search_businesses) a vlastní web
    podniku, ze kterého se e-mail dohledá. Tenhle modul pro ně nevrací nic.
  * électriciens (elektrikar_fr): navíc otevřená data ADEME „Liste des
    entreprises RGE“ (data.ademe.fr, Licence Ouverte 2.0). Každý záznam nese
    název, adresu, telefon, E-MAIL a web firmy. Elektrikáře v nich poznáme podle
    certifikačního orgánu Qualifelec nebo podle názvu (…ELEC…, ÉLECTRICITÉ).

⚠️ RGE je ve výchozím stavu VYPNUTÉ (FR_RGE_ENABLED). Rozhraní je oficiální,
dokumentované a určené ke strojovému čtení, jenže robots.txt na data.ademe.fr
říká „Disallow: /“ pro všechny roboty (12. 12. 2026). Jestli plošný zákaz pro
vyhledávače platí i pro čtení otevřených dat přes jejich vlastní API, musí
rozhodnout majitel: zapíná se repo proměnnou FR_RGE_ENABLED=true. Bez ní se
na data.ademe.fr nepošle jediný dotaz a elektrikáři jedou jen z OSM.

Města
-----
cities_list_fr.txt má na řádku „Město;šířka;délka;département“. Souřadnice
středu obce slouží hledání v okolí (RGE do RGE_RAYON_KM km, OSM výřez), takže
není potřeba Nominatim a nehrozí záměna stejnojmenných obcí.

Použití:
    from katalog_fr import search_businesses_katalog_fr
    firmy = search_businesses_katalog_fr("Angers", "elektrikar_fr", max_results=20)
"""

import logging
import math
import os
import re
import time
import unicodedata
from datetime import date
from typing import Optional
from urllib.parse import urlencode, urlsplit

logger = logging.getLogger(__name__)

RGE_API = ("https://data.ademe.fr/data-fair/api/v1/datasets/"
           "liste-des-entreprises-rge-2/lines")
# Popisný, ale obecný – stejný styl jako u OSM dotazů a slovenského katalogu.
KATALOG_UA = "Mozilla/5.0 (compatible; SitesPourVous/1.0 outreach-pipeline)"
KATALOG_PAUZA = 1.5      # sekundy mezi dotazy
RGE_RAYON_KM = 15        # okruh kolem středu města
RGE_MAX_RADKU = 600      # řádků na jeden dotaz (firma má často víc kvalifikací)
RGE_POLE = ("siret,nom_entreprise,adresse,code_postal,commune,latitude,longitude,"
            "telephone,email,site_internet,organisme,lien_date_fin")

# Obory, pro které má katalog zdroj s e-maily. Ostatní *_fr jedou jen z OSM.
KATALOG_FR_ZDROJE = {
    "elektrikar_fr": "rge",
}

CITIES_LIST_FR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cities_list_fr.txt")

_RE_EMAIL_OK = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
# Elektrikář podle názvu: ELEC / ÉLEC na začátku slova nebo jako přípona
# (PLURIELEC, CSA ELEC, ELECTRICITE GENERALE). „SELECT“, „ELECTION“ ne.
_RE_ELEC = re.compile(r"(\bELEC|ELEC\b|ELECTRI|ELECTRO)")
_RE_NE_ELEC = re.compile(r"\b(SELECT\w*|ELECTION\w*|ELECTROMENAGER\w*)\b")

# Velké skupiny a sítě: o webu nerozhoduje pobočka a mail by šel na centrálu.
_SKUPINY = ("eiffage", "vinci", "spie", "cegelec", "equans", "ineo", "bouygues",
            "engie", "enedis", "edf", "snef", "citeos", "circet", "sygmatel",
            "fauche", "avipur", "voltalis", "dalkia", "idex")

# Francouzské freemaily: doména mailu u nich neříká nic o webu ani o skupině.
FR_FREEMAILY = {
    "gmail.com", "googlemail.com", "orange.fr", "wanadoo.fr", "free.fr", "sfr.fr",
    "laposte.net", "neuf.fr", "bbox.fr", "hotmail.fr", "hotmail.com", "outlook.fr",
    "outlook.com", "live.fr", "live.com", "yahoo.fr", "yahoo.com", "ymail.com",
    "icloud.com", "me.com", "aol.com", "aol.fr", "gmx.fr", "gmx.com", "msn.com",
    "numericable.fr", "club-internet.fr", "aliceadsl.fr", "cegetel.net",
    "nordnet.fr", "voila.fr", "9online.fr", "dbmail.com", "protonmail.com",
    "proton.me", "orange.com", "sfr.com", "bouyguestelecom.fr",
}

# Sociální sítě a katalogy nejsou web firmy.
_NE_WEB = ("facebook.", "instagram.", "linkedin.", "twitter.", "tiktok.", "youtube.",
           "pagesjaunes.", "google.", "societe.com", "qualifelec.", "qualibat.",
           "france-renov.", "ademe.fr")

# Právní formy na začátku/konci názvu se v ukázce ani v mailu neuvádějí.
_FORMY = {"SARL", "SAS", "SASU", "EURL", "EIRL", "EI", "SA", "SNC", "SCOP", "ETS",
          "STE", "SOCIETE", "ENTREPRISE", "ENT", "S.A.R.L", "S.A.S", "E.U.R.L"}
# Slova, kterým v registru chybí diakritika (názvy jsou velkými písmeny bez ní).
_DIAKRITIKA = {
    "ELECTRICITE": "Électricité", "ELECTRICIEN": "Électricien", "ELECTRIQUE": "Électrique",
    "ELECTRIQUES": "Électriques", "ELECTRICIENS": "Électriciens", "ELECTRO": "Électro",
    "GENERALE": "Générale", "GENERAL": "Général", "ENERGIE": "Énergie",
    "ENERGIES": "Énergies", "RENOVATION": "Rénovation", "DEPANNAGE": "Dépannage",
    "DEPANNAGES": "Dépannages", "FRERES": "Frères", "PERE": "Père", "GENIE": "Génie",
    "BATIMENT": "Bâtiment", "SOCIETE": "Société", "ETABLISSEMENTS": "Établissements",
    "RESEAUX": "Réseaux", "SECURITE": "Sécurité", "TELECOM": "Télécom",
}
_MALA = {"de", "du", "des", "la", "le", "les", "et", "en", "sur", "sous", "aux", "au",
         "d", "l", "lès", "lez", "a"}


def _bez_diakritiky(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    return "".join(c for c in s if not unicodedata.combining(c))


# ─── Města ───────────────────────────────────────────────────────────────────
_mesta_cache: Optional[dict] = None


def nacti_mesta(path: str = CITIES_LIST_FR) -> dict:
    """Načte cities_list_fr.txt → {město: {"lat", "lon", "departement"}} v pořadí
    souboru. Řádek bez souřadnic (jen název) se bere také, jen bez polohy."""
    mesta: dict = {}
    with open(path, encoding="utf-8") as f:
        for radek in f:
            radek = radek.split("#", 1)[0].strip()
            if not radek:
                continue
            casti = [c.strip() for c in radek.split(";")]
            nazev = casti[0]
            if not nazev or nazev in mesta:
                continue
            info = {"lat": None, "lon": None, "departement": ""}
            try:
                info["lat"], info["lon"] = float(casti[1]), float(casti[2])
            except (IndexError, ValueError):
                pass
            if len(casti) > 3:
                info["departement"] = casti[3]
            mesta[nazev] = info
    return mesta


def _mesta() -> dict:
    global _mesta_cache
    if _mesta_cache is None:
        try:
            _mesta_cache = nacti_mesta()
        except OSError as e:
            logger.warning(f"cities_list_fr.txt se nepodařilo načíst: {e}")
            _mesta_cache = {}
    return _mesta_cache


def load_cities_fr(path: str = CITIES_LIST_FR) -> list:
    """Jen názvy měst (pro run_all_cities.py), bez duplicit, v pořadí souboru."""
    return list(nacti_mesta(path).keys())


def mesto_info(city: str) -> Optional[dict]:
    """Poloha a département města ze seznamu, nebo None pro neznámé město."""
    return _mesta().get((city or "").strip())


def bbox_mesta(city: str, km: float = 7.0):
    """Výřez (south, west, north, east) kolem středu města pro OSM dotaz.
    None, když město v seznamu není nebo nemá souřadnice."""
    info = mesto_info(city)
    if not info or info["lat"] is None or info["lon"] is None:
        return None
    dlat = km / 111.0
    dlon = km / (111.0 * max(0.2, math.cos(math.radians(info["lat"]))))
    return (round(info["lat"] - dlat, 5), round(info["lon"] - dlon, 5),
            round(info["lat"] + dlat, 5), round(info["lon"] + dlon, 5))


# ─── RGE (ADEME) ─────────────────────────────────────────────────────────────
def rge_povoleno() -> bool:
    """Zdroj RGE se smí použít jen s výslovným FR_RGE_ENABLED=true (viz úvod)."""
    return os.environ.get("FR_RGE_ENABLED", "").strip().lower() == "true"


def rge_url(lat: float, lon: float, rayon_km: float = RGE_RAYON_KM,
            size: int = RGE_MAX_RADKU) -> str:
    """Adresa dotazu: elektrikáři (Qualifelec nebo ELEC v názvu) v okruhu města."""
    dotaz = {
        "qs": "organisme:qualifelec OR nom_entreprise:(*ELEC* OR *ÉLEC*)",
        "geo_distance": f"{lon:.4f},{lat:.4f},{int(rayon_km * 1000)}",
        "select": RGE_POLE,
        "size": int(size),
    }
    return f"{RGE_API}?{urlencode(dotaz)}"


def je_elektrikar(zaznam: dict) -> bool:
    """Elektrikář: certifikace Qualifelec, nebo ELEC/ÉLECTRICITÉ v názvu firmy."""
    if (zaznam.get("organisme") or "").strip().lower() == "qualifelec":
        return True
    nazev = _bez_diakritiky(zaznam.get("nom_entreprise") or "").upper()
    return bool(_RE_ELEC.search(_RE_NE_ELEC.sub(" ", nazev)))


def je_skupina(nazev: str, email: str = "") -> str:
    """Vrátí jméno velké skupiny, ke které firma podle názvu/domény patří, nebo ""."""
    n = " " + re.sub(r"[^a-z0-9]+", " ", _bez_diakritiky(nazev).lower()) + " "
    d = (email or "").rsplit("@", 1)[-1].lower()
    for s in _SKUPINY:
        if f" {s} " in n or re.search(r"(^|[.-])" + re.escape(s) + r"([.-]|$)", d):
            return s
    return ""


def hezky_nazev(nazev: str) -> str:
    """„SARL JEROME BARRIER ELECTRICITE GENERALE“ → „Jerome Barrier Électricité
    Générale“. Registr vede názvy velkými písmeny a bez diakritiky; v mailu
    i v ukázce by to působilo jako křik. Zkratky do tří písmen a slova
    s číslicí zůstávají velkými (CSA, LM, AB2E)."""
    slova = [s for s in re.split(r"\s+", (nazev or "").strip()) if s]
    while len(slova) > 1 and slova[0].upper().strip(".") in _FORMY:
        slova.pop(0)
    while len(slova) > 1 and slova[-1].upper().strip(".") in _FORMY:
        slova.pop()
    out = []
    for i, s in enumerate(slova):
        kusy = re.split(r"([-'’&/])", s)
        nove = []
        for k in kusy:
            if not k or k in "-'’&/":
                nove.append(k)
                continue
            if k != k.upper():            # už má malá písmena → nechat
                nove.append(k)
            elif k in _DIAKRITIKA:
                nove.append(_DIAKRITIKA[k])
            elif k.lower() in _MALA and (i > 0 or len(kusy) > 1 and nove):
                nove.append(k.lower())
            elif len(k) <= 3 or any(c.isdigit() for c in k) or "." in k:
                nove.append(k)
            else:
                nove.append(k[0] + k[1:].lower())
        out.append("".join(nove))
    return " ".join(out)


def hezka_obec(obec: str) -> str:
    """„ANGERS CEDEX 2“ → „Angers“, „ST MARTIN EN HAUT“ → „St Martin en Haut“."""
    o = re.sub(r"\s+CEDEX(\s+\d+)?\s*$", "", (obec or "").strip(), flags=re.I)
    o = re.sub(r"\s+\d{1,2}$", "", o)          # „MARSEILLE 09“
    casti = []
    for i, s in enumerate(re.split(r"(\s+|-|')", o)):
        if not s.strip() or s in "-'":
            casti.append(s)
        elif i > 0 and s.lower() in _MALA:
            casti.append(s.lower())
        else:
            casti.append(s[0].upper() + s[1:].lower())
    return "".join(casti)


def normalizuj_web(url: str) -> Optional[str]:
    """Web z registru: opraví „http://https://…“, vyřadí sítě a katalogy."""
    u = (url or "").strip()
    if not u:
        return None
    u = re.sub(r"^(https?://)+(?=https?://)", "", u, flags=re.I)
    if not re.match(r"^https?://", u, flags=re.I):
        u = "https://" + u.lstrip("/")
    casti = urlsplit(u)
    host = (casti.hostname or "").lower()
    if not host or "." not in host or any(x in host for x in _NE_WEB):
        return None
    cesta = casti.path.rstrip("/")
    return f"{casti.scheme.lower()}://{host}{cesta}"


def parse_rge(data: dict, dnes: Optional[date] = None) -> list:
    """Rozebere odpověď API na firmy (formát jako katalog_sk.parse_vypis).
    Čistá funkce – bez sítě. Jedna firma = jeden SIRET (má-li víc kvalifikací,
    bere se první platná); vyřazuje propadlé kvalifikace, neelektrikáře, velké
    skupiny a záznamy bez použitelného e-mailu."""
    dnes = dnes or date.today()
    firmy, videno = [], set()
    for z in (data or {}).get("results") or []:
        siret = (z.get("siret") or "").strip()
        if not siret or siret in videno:
            continue
        konec = (z.get("lien_date_fin") or "")[:10]
        try:
            if konec and date.fromisoformat(konec) < dnes:
                continue
        except ValueError:
            pass
        if not je_elektrikar(z):
            continue
        email = (z.get("email") or "").strip().lower()
        if not _RE_EMAIL_OK.match(email):
            continue
        puvodni = (z.get("nom_entreprise") or "").strip()
        if not puvodni or je_skupina(puvodni, email):
            continue
        videno.add(siret)
        obec = hezka_obec(z.get("commune") or "")
        psc = (z.get("code_postal") or "").strip()
        ulice = (z.get("adresse") or "").strip().title()
        adresa = ", ".join(x for x in (ulice, f"{psc} {obec}".strip(), "France") if x)
        firmy.append({
            "name": hezky_nazev(puvodni),
            "address": adresa,
            "phone": (z.get("telephone") or "").strip() or None,
            "website": normalizuj_web(z.get("site_internet") or ""),
            "email": email,
            "facebook": None,
            "contact_email": email,
            "lat": z.get("latitude"),
            "lon": z.get("longitude"),
            "rating": None,
            "reviews_count": 0,
            "price_level": None,
            "opening_hours": None,
            "city_real": obec,
            "contact_source": "rge",
            "_id": siret,
        })
    # Stejná firemní doména u tří a více firem = síť poboček, ne samostatný řemeslník.
    pocty: dict = {}
    for f in firmy:
        d = f["email"].rsplit("@", 1)[-1]
        if d not in FR_FREEMAILY:
            pocty[d] = pocty.get(d, 0) + 1
    return [f for f in firmy if pocty.get(f["email"].rsplit("@", 1)[-1], 0) < 3]


def search_businesses_katalog_fr(
    city: str,
    industry: str = "elektrikar_fr",
    max_results: int = 20,
    check_details: bool = True,
    skip_names: Optional[set] = None,
    _stahni=None,
) -> list:
    """
    Vrátí firmy ve formátu, který čeká main.py (stejné klíče jako
    katalog_sk.search_businesses_katalog_sk, navíc `contact_source`).

    skip_names: názvy malými písmeny, které už jsou v databázi – přeskočí se.
    check_details: jen kvůli shodnému rozhraní.
    _stahni: náhradní funkce url -> dict (pro testy bez sítě). S ní se
    FR_RGE_ENABLED nekontroluje (test nikam nevolá).
    """
    zdroj = KATALOG_FR_ZDROJE.get(industry)
    if zdroj != "rge":
        logger.info(f"Katalog FR: obor {industry} nemá katalog s e-maily, jede jen z OSM")
        return []
    info = mesto_info(city)
    if not info or info["lat"] is None:
        logger.warning(f"Katalog FR: město {city} není v cities_list_fr.txt – přeskakuji")
        return []

    if _stahni is None:
        if not rge_povoleno():
            print("  ℹ️  RGE (ADEME) je vypnuté – zapíná se proměnnou FR_RGE_ENABLED=true",
                  flush=True)
            return []
        import requests
        session = requests.Session()
        session.headers.update({"User-Agent": KATALOG_UA, "Accept": "application/json"})

        def _stahni(url):
            r = session.get(url, timeout=30)
            r.raise_for_status()
            time.sleep(KATALOG_PAUZA)
            return r.json()

    try:
        data = _stahni(rge_url(info["lat"], info["lon"]))
    except Exception as e:
        logger.warning(f"RGE {city}: {e}")
        return []

    zname = skip_names or set()
    videno_nazvy: set = set()
    businesses: list = []
    preskoceno_znamych = 0
    for biz in parse_rge(data):
        klic = biz["name"].lower()
        if klic in videno_nazvy:
            continue
        videno_nazvy.add(klic)
        if klic in zname:
            preskoceno_znamych += 1
            continue
        if len(businesses) >= max_results:
            break
        # Jako u Slovenska: v mailu i v ukázce se píše hledané město (správně
        # napsané ze seznamu), skutečná obec zůstává v adrese.
        biz["city_real"] = city
        businesses.append(biz)

    logger.info(f"RGE {industry}/{city}: {len(businesses)} firem")
    if preskoceno_znamych:
        print(f"  RGE: {preskoceno_znamych} už známých firem přeskočeno, "
              f"nových {len(businesses)}", flush=True)
    for b in businesses:
        b.pop("_id", None)
    return businesses


# ─── CLI test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    mesto = sys.argv[1] if len(sys.argv) > 1 else "Angers"
    obor = sys.argv[2] if len(sys.argv) > 2 else "elektrikar_fr"
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    vysledky = search_businesses_katalog_fr(mesto, obor, max_results=limit)
    print(f"\n✅ Nalezeno {len(vysledky)} podniků v okolí města {mesto} ({obor}):\n")
    for b in vysledky:
        print(f"  {b['name']}")
        print(f"    Adresa: {b.get('address', '')}")
        print(f"    Web:    {b.get('website') or '–'}")
        print(f"    Email:  {b.get('email') or '–'}")
        print(f"    Tel:    {b.get('phone') or '–'}")
