"""
Slovenský katalog firem – obdoba firmy_scraper.py pro trh "sk".

Zdroj: Zlaté stránky (zlatestranky.sk). Výpis hledání podle města
    https://www.zlatestranky.sk/firmy/<město>/q_<dotaz>/<strana>/
obsahuje u každé firmy rovnou název, adresu, telefon, e-mail i web, takže
stačí obyčejné `requests` a jeden dotaz na 20 firem – žádný prohlížeč,
žádné detaily (detail firmy nemá nic, co by ve výpisu chybělo).

robots.txt (ověřeno 4. 12. 2026): cesty /firmy/…/q_…/ zakázané nejsou
(Disallow má jen /api/, /content/, /edsp/, *.aspx, parametry ?f_= ?sort=
?view= apod.; hledání má jen „Noindex“). Před prvním dotazem se robots.txt
čte znovu a když by cestu zakázal, katalog nevrátí nic.

⚠️ Katalog výsledky ROZŠIŘUJE o okolí a pak o celé Slovensko (hledání ve
Stupavě vrací hlavně Bratislavu). Bere se proto jen firma, která má v adrese
přímo hledané město; listování končí na první straně bez takové firmy.

Použití:
    from katalog_sk import search_businesses_katalog_sk
    firmy = search_businesses_katalog_sk("Košice", "psycholog_sk", max_results=20)
"""

import html
import logging
import re
import time
import unicodedata
from typing import Optional
from urllib.parse import quote, urlsplit

logger = logging.getLogger(__name__)

KATALOG_BASE = "https://www.zlatestranky.sk"
# Popisný, ale obecný – stejná značka jako u OSM dotazů ve scraper.py.
KATALOG_UA = "Mozilla/5.0 (compatible; StrankyProVas/1.0 outreach-pipeline)"
KATALOG_PAUZA = 1.5      # sekundy mezi dotazy
KATALOG_MAX_STRAN = 4    # stran na jeden dotaz (20 firem na stranu)
KATALOG_NA_STRANU = 20

# Hledané výrazy podle oboru (zkouší se postupně, firmy se slučují).
KATALOG_SK_DOTAZY = {
    "psycholog_sk": ["psychológ", "psychoterapia", "psychologické poradenstvo"],
    "masaze_sk": ["masáže", "masážny salón"],
    "kvetinarstvi_sk": ["kvetinárstvo", "kvety"],
}

# Sociální sítě nejsou web firmy; Facebook se ukládá zvlášť.
_SOCIALNI = ("facebook.", "instagram.", "linkedin.", "twitter.", "tiktok.", "youtube.")
# Katalogy a rezervační systémy nejsou web firmy.
_CIZI_DOMENY = ("zlatestranky.sk", "azet.sk", "google.", "bookio", "reservio",
                "reservanto", "booking.com", "airbnb", "zoznam.sk")

_RE_POLOZKA = re.compile(r'<li class="results-list__item">')
_RE_NAZEV = re.compile(r'class="rd-item__title[^"]*"[^>]*>(.*?)</a>', re.S)
_RE_ID = re.compile(r'data-listing-id="([^"]+)"')
_RE_POLOHA = re.compile(r"data-location='\{\"lat\":(-?[\d.]+),\"lng\":(-?[\d.]+)\}'")
_RE_ADRESA = re.compile(r'rd-item__contact--address".*?<span>(.*?)</span>', re.S)
_RE_OBEC = re.compile(r'<meta content="([^"]*)" itemprop="addressLocality"')
# Telefon je buď odkaz tel:, nebo schovaný za tlačítkem „Zobraziť číslo“ (v HTML ale je).
_RE_TEL = re.compile(r'rd-item__contact--phone"[^>]*>.*?class="[^"]*phone-value[^"]*"[^>]*>(.*?)</', re.S)
_RE_MAIL = re.compile(r'href="mailto:([^"?]+)')
_RE_WEB = re.compile(r'rd-item__contact--web">\s*<a href="([^"]+)"', re.S)
_RE_ODKAZ = re.compile(r'<a href="(https?://[^"]+)"')
_RE_STRANA = re.compile(r'<li[^>]*><a href="[^"]*/(\d+)/"[^>]*>\d+</a></li>')
_RE_EMAIL_OK = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")


def _text(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", "", s or ""))).strip()


def _bez_diakritiky(s: str) -> str:
    s = unicodedata.normalize("NFKD", (s or "").lower())
    return re.sub(r"\s+", " ", "".join(c for c in s if not unicodedata.combining(c))).strip()


def je_v_meste(obec: str, city: str) -> bool:
    """Leží firma přímo v hledaném městě? („Košice - Staré Mesto“ patří ke Košicím,
    „Košická Belá“ ne.)"""
    o, c = _bez_diakritiky(obec), _bez_diakritiky(city)
    if not o or not c:
        return False
    return o == c or bool(re.match(re.escape(c) + r"\s*[-–,(]", o))


def katalog_url(city: str, dotaz: str, strana: int = 1) -> str:
    """Adresa výpisu: mezery jako „+“, diakritika v UTF-8 procentech."""
    def kus(s):
        return quote(s.strip().replace(" ", "+"), safe="+")
    return f"{KATALOG_BASE}/firmy/{kus(city)}/q_{kus(dotaz)}/{int(strana)}/"


def _web_a_facebook(blok: str):
    """Vrátí (web, facebook) z jedné položky výpisu."""
    web, fb = None, None
    m = _RE_WEB.search(blok)
    kandidati = [m.group(1)] if m else []
    for url in kandidati:
        url = html.unescape(url).strip()
        if not url.startswith("http"):
            url = "https://" + url.lstrip("/")
        casti = urlsplit(url)
        host = (casti.hostname or "").lower()
        if not host:
            continue
        if "facebook." in host:
            fb = fb or url
            continue
        if any(x in host for x in _SOCIALNI + _CIZI_DOMENY):
            continue
        web = f"{casti.scheme}://{casti.netloc}{casti.path}".rstrip("/")
        break
    if not fb:
        for url in _RE_ODKAZ.findall(blok):
            url = html.unescape(url)
            if "facebook." in (urlsplit(url).hostname or "").lower():
                fb = url
                break
    return web, fb


def parse_vypis(stranka: str) -> list[dict]:
    """Rozebere HTML jedné strany výpisu na firmy (formát jako firmy_scraper +
    `city_real` a interní `_id`). Čistá funkce – bez sítě."""
    firmy = []
    for blok in _RE_POLOZKA.split(stranka)[1:]:
        m = _RE_NAZEV.search(blok)
        name = _text(m.group(1)) if m else ""
        if not name:
            continue
        m = _RE_ADRESA.search(blok)
        address = _text(m.group(1)) if m else ""
        m = _RE_OBEC.search(blok)
        obec = _text(m.group(1)) if m else ""
        m = _RE_TEL.search(blok)
        phone = _text(m.group(1)) if m else None
        email = None
        for kandidat in _RE_MAIL.findall(blok):
            kandidat = _text(kandidat).lower()
            if _RE_EMAIL_OK.match(kandidat):
                email = kandidat
                break
        web, fb = _web_a_facebook(blok)
        lat = lon = None
        m = _RE_POLOHA.search(blok)
        if m:
            lat, lon = float(m.group(1)), float(m.group(2))
        m = _RE_ID.search(blok)
        firmy.append({
            "name": name,
            "address": address,
            "phone": phone,
            "website": web,
            "email": email,
            "facebook": fb,
            "contact_email": email,
            "lat": lat,
            "lon": lon,
            "rating": None,
            "reviews_count": 0,
            "price_level": None,
            "opening_hours": None,
            "city_real": obec,
            "_id": m.group(1) if m else None,
        })
    return firmy


def parse_pocet_stran(stranka: str) -> int:
    """Nejvyšší číslo strany ze stránkování (1, když stránkování chybí)."""
    i = stranka.find('class="pagination')
    if i < 0:
        return 1
    cisla = [int(x) for x in _RE_STRANA.findall(stranka[i:i + 6000])]
    return max(cisla + [1])


_robots_cache: Optional[bool] = None


def _robots_povoluje(session) -> bool:
    """Přečte robots.txt (jednou za běh). Při chybě nebo zákazu vrací False."""
    global _robots_cache
    if _robots_cache is not None:
        return _robots_cache
    from urllib.robotparser import RobotFileParser
    try:
        r = session.get(f"{KATALOG_BASE}/robots.txt", timeout=20)
        r.raise_for_status()
        rp = RobotFileParser()
        rp.parse(r.text.lstrip("﻿").splitlines())
        _robots_cache = rp.can_fetch(KATALOG_UA, katalog_url("Bratislava", "psychológ", 1))
    except Exception as e:
        logger.warning(f"Zlaté stránky: robots.txt se nepodařilo načíst ({e}) – katalog přeskakuji")
        _robots_cache = False
    time.sleep(KATALOG_PAUZA)
    return _robots_cache


def search_businesses_katalog_sk(
    city: str,
    industry: str = "psycholog_sk",
    max_results: int = 20,
    check_details: bool = True,
    skip_names: Optional[set] = None,
    _stahni=None,
) -> list[dict]:
    """
    Prohledá Zlaté stránky a vrátí firmy ve formátu, který čeká main.py
    (stejné klíče jako firmy_scraper.search_businesses_firmy_sync, navíc
    `city_real` = obec z adresy).

    skip_names: názvy malými písmeny, které už jsou v databázi – přeskočí se
    a listuje se dál, dokud se nenasbírá max_results NOVÝCH firem.
    check_details: jen kvůli shodnému rozhraní; detaily se nenavštěvují.
    _stahni: náhradní funkce url -> html (pro testy bez sítě).
    """
    dotazy = KATALOG_SK_DOTAZY.get(industry)
    if not dotazy:
        logger.warning(f"Zlaté stránky: pro obor {industry} nejsou hledané výrazy")
        return []

    if _stahni is None:
        import requests
        session = requests.Session()
        session.headers.update({"User-Agent": KATALOG_UA, "Accept-Language": "sk,cs;q=0.8"})
        if not _robots_povoluje(session):
            print("  ⚠️  Zlaté stránky: robots.txt přístup nepovoluje – přeskakuji", flush=True)
            return []
        prvni = [True]

        def _stahni(url):
            if not prvni[0]:
                time.sleep(KATALOG_PAUZA)
            prvni[0] = False
            r = session.get(url, timeout=30)
            r.raise_for_status()
            r.encoding = "utf-8"
            return r.text

    zname = skip_names or set()
    videno_id: set = set()
    videno_nazvy: set = set()
    businesses: list[dict] = []
    preskoceno_znamych = 0
    dotazu = 0

    for dotaz in dotazy:
        if len(businesses) >= max_results:
            break
        stran = 1
        strana = 1
        while strana <= min(stran, KATALOG_MAX_STRAN) and len(businesses) < max_results:
            try:
                stranka = _stahni(katalog_url(city, dotaz, strana))
                dotazu += 1
            except Exception as e:
                logger.warning(f"Zlaté stránky {city}/{dotaz}/{strana}: {e}")
                break
            if strana == 1:
                stran = parse_pocet_stran(stranka)
            polozky = parse_vypis(stranka)
            v_meste = 0
            for biz in polozky:
                if not je_v_meste(biz["city_real"], city):
                    continue
                v_meste += 1
                klic = biz["name"].lower()
                if (biz["_id"] and biz["_id"] in videno_id) or klic in videno_nazvy:
                    continue
                if biz["_id"]:
                    videno_id.add(biz["_id"])
                videno_nazvy.add(klic)
                if klic in zname:
                    preskoceno_znamych += 1
                    continue
                if len(businesses) >= max_results:
                    break
                # Městské části („Košice - Staré Mesto“) se píšou jako město.
                biz["city_real"] = city
                businesses.append(biz)
            # Strana bez jediné firmy z města = dál už je jen okolí / celé Slovensko.
            if not polozky or v_meste == 0:
                break
            strana += 1

    logger.info(f"Zlaté stránky {industry}/{city}: {dotazu} dotazů, {len(businesses)} firem")
    if preskoceno_znamych:
        print(f"  Zlaté stránky: {preskoceno_znamych} už známých firem přeskočeno ve výpisu, "
              f"nových {len(businesses)}", flush=True)

    for b in businesses:
        b.pop("_id", None)
    return businesses


# ─── CLI test ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    mesto = sys.argv[1] if len(sys.argv) > 1 else "Bratislava"
    obor = sys.argv[2] if len(sys.argv) > 2 else "psycholog_sk"
    limit = int(sys.argv[3]) if len(sys.argv) > 3 else 10
    vysledky = search_businesses_katalog_sk(mesto, obor, max_results=limit)
    print(f"\n✅ Nalezeno {len(vysledky)} podniků v {mesto} ({obor}):\n")
    for b in vysledky:
        print(f"  {b['name']}")
        print(f"    Adresa: {b.get('address', '')}")
        print(f"    Web:    {b.get('website') or '–'}")
        print(f"    Email:  {b.get('email') or '–'}")
        print(f"    Tel:    {b.get('phone') or '–'}")
