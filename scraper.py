import requests
import os
import re
import shutil
import time

# Adresář se stock fotkami (stažit jednou přes setup_stock_photos.py)
STOCK_PHOTOS_DIR = os.path.join(os.path.dirname(__file__), "stock_photos")

# User-Agent pro Nominatim (povinný dle ToS)
_OSM_HEADERS = {"User-Agent": "StrankyProVas/1.0 outreach-pipeline"}


def _nominatim_params(city: str, market: str = "cz") -> dict:
    """Parametry dotazu na Nominatim. Pro market="sk" hledá jen na Slovensku
    (jinak by „Trnava“ nebo „Košice“ trefily stejnojmenné české obce)."""
    if market == "sk":
        return {"q": f"{city}, Slovakia", "countrycodes": "sk", "format": "json", "limit": 1}
    if market == "fr":
        return {"q": f"{city}, France", "countrycodes": "fr", "format": "json", "limit": 1}
    if market == "se":
        return {"q": f"{city}, Sverige", "countrycodes": "se", "format": "json", "limit": 1}
    if market == "fi":
        return {"q": f"{city}, Suomi", "countrycodes": "fi", "format": "json", "limit": 1}
    return {"q": f"{city}, Czech Republic", "format": "json", "limit": 1}


def _get_city_bbox(city: str, market: str = "cz") -> tuple[float, float, float, float] | None:
    """Nominatim → bounding box pro město v ČR (market="sk": na Slovensku). Vrátí (south, west, north, east)."""
    if market == "fr":
        # Francie: střed města je v cities_list_fr.txt (katalog_fr.py), takže se
        # Nominatimu neptáme a nehrozí záměna stejnojmenných obcí. Dotaz níž
        # zůstává jen jako záloha pro město mimo seznam (ruční spuštění).
        try:
            from katalog_fr import bbox_mesta
            _bb = bbox_mesta(city)
            if _bb:
                return _bb
        except Exception as e:
            print(f"  ⚠️  Výřez města '{city}' ze seznamu se nepodařil: {e}")
    if market == "se":
        # Švédsko stejně: střed města je v cities_list_se.txt (mesta_se.py).
        # Nominatim by pro název města často vrátil celou kommun (v Norrlandu
        # tisíce km²) a dotaz na Overpass by byl zbytečně obří. Dotaz níž je
        # záloha pro město mimo seznam (ruční spuštění), omezená na Švédsko.
        try:
            from mesta_se import bbox_mesta as _bbox_se
            _bb = _bbox_se(city)
            if _bb:
                return _bb
        except Exception as e:
            print(f"  ⚠️  Výřez města '{city}' ze seznamu se nepodařil: {e}")
    if market == "fi":
        # Finsko stejně: střed města je v cities_list_fi.txt (mesta_fi.py).
        # Finské obce jsou rozlohou obrovské (Rovaniemi 8 000 km²), Nominatim by
        # vrátil celou obec. Dotaz níž je záloha pro město mimo seznam.
        try:
            from mesta_fi import bbox_mesta as _bbox_fi
            _bb = _bbox_fi(city)
            if _bb:
                return _bb
        except Exception as e:
            print(f"  ⚠️  Výřez města '{city}' ze seznamu se nepodařil: {e}")
    url = "https://nominatim.openstreetmap.org/search"
    params = _nominatim_params(city, market)
    try:
        resp = requests.get(url, params=params, headers=_OSM_HEADERS, timeout=10)
        data = resp.json()
        if data:
            bb = data[0]["boundingbox"]  # [south, north, west, east]
            return float(bb[0]), float(bb[2]), float(bb[1]), float(bb[3])
    except Exception as e:
        print(f"  ⚠️  Nominatim error pro '{city}': {e}")
    return None


def search_businesses(city="Praha", num_results=10, osm_filter='["amenity"="restaurant"]', market="cz", **kwargs) -> list[dict]:
    """
    Hledá podniky přes Overpass API (OpenStreetMap). Zdarma, bez API klíče.
    osm_filter: OSM tag filter, např. '["amenity"="restaurant"]' nebo '["shop"="hairdresser"]'
    """
    bbox = _get_city_bbox(city, market)
    if not bbox:
        print(f"  ⚠️  Nepodařilo se najít bbox pro město '{city}'")
        return []

    s, w, n, e = bbox
    # Požadujeme 2× více než chceme – po deduplikaci jich bude méně
    limit = max(num_results * 2, 120)

    query = f"""
[out:json][timeout:40];
(
  node{osm_filter}({s},{w},{n},{e});
  way{osm_filter}({s},{w},{n},{e});
);
out body center {limit};
"""
    # Záložní Overpass servery – zkusíme postupně.
    # ⚠️ User-Agent je POVINNÝ: bez něj vrací overpass-api.de 406 Not Acceptable.
    overpass_servers = [
        "https://overpass-api.de/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
        "https://overpass.osm.ch/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass.private.coffee/api/interpreter",
    ]
    data = None
    empty_ok = False  # server odpověděl korektně, jen tam nic není (řídké obory/malé obce)
    # 28. 11. 2026: jen 1 kolo a kratší timeout. Z GitHub runnerů Overpass selhal
    # v 310 z 379 měst (403/502/504) a čekání na něj ubíralo čas na města.
    # openstreetmap.fr vyřazen, vrací runnerům trvale 403.
    for attempt in range(1):
        for server in overpass_servers:
            try:
                resp = requests.post(server, data=query,
                                     headers=_OSM_HEADERS, timeout=30)
                if resp.status_code == 200 and resp.content:
                    candidate = resp.json()
                    if candidate.get("elements"):
                        data = candidate
                        break
                    empty_ok = True
                    continue
                print(f"  ⚠️  Overpass {server.split('/')[2]}: {resp.status_code}")
            except Exception as e:
                print(f"  ⚠️  Overpass {server.split('/')[2]}: {str(e)[:60]}")
        if data is not None or empty_ok:
            break
        if attempt == 0:
            time.sleep(5)
    if data is None:
        if not empty_ok:
            print("  ❌ Všechny Overpass servery selhaly")
        return []

    results = []
    seen_names: set[str] = set()

    for el in data.get("elements", []):
        tags = el.get("tags", {})
        name = tags.get("name", "").strip()
        if not name or name.lower() in seen_names:
            continue
        seen_names.add(name.lower())

        # Souřadnice
        if el["type"] == "node":
            lat, lon = el.get("lat", 0.0), el.get("lon", 0.0)
        else:
            center = el.get("center", {})
            lat, lon = center.get("lat", 0.0), center.get("lon", 0.0)

        # Adresa
        street      = tags.get("addr:street", "")
        housenumber = tags.get("addr:housenumber", "")
        city_tag    = tags.get("addr:city", city)
        postcode    = tags.get("addr:postcode", "")

        addr_parts = []
        if street and housenumber:
            addr_parts.append(f"{street} {housenumber}")
        elif street:
            addr_parts.append(street)
        if postcode and city_tag:
            addr_parts.append(f"{postcode} {city_tag}")
        elif city_tag:
            addr_parts.append(city_tag)
        addr_parts.append({"sk": "Slovensko", "fr": "France", "se": "Sverige", "fi": "Suomi"}.get(market, "Česká republika"))
        address = ", ".join(filter(None, addr_parts))

        # Telefon
        phone = (
            tags.get("phone") or tags.get("contact:phone") or
            tags.get("contact:mobile") or tags.get("mobile") or ""
        )
        if phone:
            phone = phone.split(";")[0].strip()

        # Web
        website = (
            tags.get("website") or tags.get("contact:website") or tags.get("url") or ""
        )
        if website and not website.startswith("http"):
            website = "https://" + website

        # Facebook a email přímo z OSM
        facebook = tags.get("contact:facebook") or tags.get("facebook") or ""
        contact_email = tags.get("email") or tags.get("contact:email") or ""

        results.append({
            "name": name,
            "address": address,
            "phone": phone,
            "website": website,
            "facebook": facebook,
            "contact_email": contact_email,
            "lat": lat,
            "lon": lon,
            "city_real": city_tag or city,
        })
        if market in ("fr", "se", "fi") and contact_email:
            # Francouzský, švédský i finský mail uvádí, odkud adresu máme
            # (email_template.fr_mentions / se_uppgifter / fi_tiedot).
            results[-1]["contact_source"] = "osm"

        if len(results) >= num_results:
            break

    return results


def search_restaurants(city="Praha", num_results=10):
    """Zpětná kompatibilita – volá search_businesses pro restaurace."""
    return search_businesses(city=city, num_results=num_results, osm_filter='["amenity"="restaurant"]')


def extract_city(data: dict) -> str:
    """Extrahuje město z OSM dat (city_real) nebo z adresy jako fallback."""
    if isinstance(data, dict):
        if "city_real" in data:
            return data["city_real"]
        address = data.get("address", "") or data.get("formatted_address", "")
        parts = [p.strip() for p in address.split(",")]
        if len(parts) >= 2:
            city_part = parts[-2]
            city_part = re.sub(r"^\d{3}\s?\d{2}\s*", "", city_part).split("-")[0].strip()
            if city_part:
                return city_part
    return ""


STOCK_PHOTOS_ALIAS = {
    "psycholog_sk": "psycholog",
    "masaze_sk": "masaze",
    "kvetinarstvi_sk": "kvetinarstvi",
    # Francie: stejné fotky jako český protějšek.
    "elektrikar_fr": "elektrikari",
    "kvetinarstvi_fr": "kvetinarstvi",
    "masaze_fr": "masaze",
    # Švédsko: totéž.
    "elektrikar_se": "elektrikari",
    "kvetinarstvi_se": "kvetinarstvi",
    "masaze_se": "masaze",
    # Finsko: totéž.
    "elektrikar_fi": "elektrikari",
    "kvetinarstvi_fi": "kvetinarstvi",
    "masaze_fi": "masaze",
}


def copy_stock_photos(industry: str, save_dir: str, max_photos: int = 5) -> list[str]:
    """
    Zkopíruje generické stock fotky pro odvětví do adresáře dema.
    Stock fotky musí být předem staženy přes setup_stock_photos.py.
    """
    # Slovenské obory sdílí fotky s českým protějškem (psycholog_sk → psycholog).
    industry = STOCK_PHOTOS_ALIAS.get(industry, industry)
    ind_dir = os.path.join(STOCK_PHOTOS_DIR, industry)
    # Fallback na restaurace pokud odvětví nemá vlastní fotky
    if not os.path.isdir(ind_dir):
        ind_dir = os.path.join(STOCK_PHOTOS_DIR, "restaurace")
    if not os.path.isdir(ind_dir):
        print(f"  ⚠️  Stock fotky nenalezeny – spusť setup_stock_photos.py")
        return []

    os.makedirs(save_dir, exist_ok=True)
    paths = []
    for i in range(1, max_photos + 1):
        src = os.path.join(ind_dir, f"photo_{i}.jpg")
        if os.path.exists(src):
            dst = os.path.join(save_dir, f"photo_{i}.jpg")
            shutil.copy2(src, dst)
            paths.append(dst)
    return paths


# Alias pro zpětnou kompatibilitu (voláno z main.py)
def download_photos(photo_references, save_dir, max_photos=5, industry="restaurace"):
    """Zpětná kompatibilita – ignoruje photo_references, kopíruje stock fotky."""
    return copy_stock_photos(industry, save_dir, max_photos)


def check_website(url):
    if not url:
        return False
    try:
        resp = requests.get(
            url,
            timeout=8,
            headers={"User-Agent": "Mozilla/5.0"},
            allow_redirects=True,
        )
        return resp.status_code < 400
    except:
        return False


def get_pagespeed_score(url):
    # PageSpeed Insights API – zdarma i bez klíče (nižší rate limit)
    api_url = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
    params = {"url": url, "strategy": "mobile"}
    try:
        resp = requests.get(api_url, params=params, timeout=30)
        data = resp.json()
        score = (
            data.get("lighthouseResult", {})
            .get("categories", {})
            .get("performance", {})
            .get("score", 0)
        )
        return int(score * 100)
    except Exception as e:
        print(f"  PageSpeed error: {e}")
        return 0


def download_photos(photo_references, save_dir, max_photos=5):
    os.makedirs(save_dir, exist_ok=True)
    paths = []
    for i, ref in enumerate(photo_references[:max_photos]):
        url = f"https://maps.googleapis.com/maps/api/place/photo?maxwidth=1400&photo_reference={ref}&key={API_KEY}"
        try:
            resp = requests.get(url, timeout=15)
            if resp.status_code == 200:
                path = os.path.join(save_dir, f"photo_{i+1}.jpg")
                with open(path, "wb") as f:
                    f.write(resp.content)
                paths.append(path)
                print(f"  Fotka {i+1} stažena")
        except Exception as e:
            print(f"  Chyba stahování fotky {i+1}: {e}")
    return paths


# Facebook User-Agent – napodobuje běžný prohlížeč
_FB_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "cs-CZ,cs;q=0.9,en;q=0.8",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}


def _is_facebook_url(url: str) -> bool:
    return bool(url and "facebook.com" in url.lower())


def scrape_email_from_facebook(fb_url: str) -> str:
    """
    Hledá email na Facebook stránce podniku.
    Zkouší mobilní verzi (m.facebook.com) – jednodušší HTML, méně blokování.
    """
    if not fb_url:
        return ""

    # Převeď na mobilní verzi Facebook
    mobile_url = re.sub(r'https?://(www\.)?facebook\.com', 'https://m.facebook.com', fb_url)
    mobile_url = mobile_url.split("?")[0].rstrip("/")

    urls_to_try = [
        mobile_url + "/about",
        mobile_url,
        fb_url.split("?")[0].rstrip("/") + "/about",
    ]

    fb_junk = ["facebook.com", "fb.com", "tfbnw.net", "meta.com",
               "sentry", "example", "domain", "fbcdn.net"]

    for url in urls_to_try:
        try:
            resp = requests.get(url, timeout=10, headers=_FB_HEADERS, allow_redirects=True)
            if resp.status_code >= 400:
                continue
            html = resp.text

            # 1. JSON data – Facebook vkládá kontaktní info jako "email":"..."
            json_emails = re.findall(
                r'"email"\s*:\s*"([a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,})"',
                html
            )
            for e in json_emails:
                if not any(j in e.lower() for j in fb_junk):
                    return e

            # 2. Obecný regex
            all_emails = re.findall(
                r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}',
                html
            )
            for e in all_emails:
                if not any(j in e.lower() for j in fb_junk):
                    return e

        except Exception:
            continue

    return ""


def find_facebook_via_google(name: str, city: str) -> str:
    """
    Hledá Facebook stránku restaurace přes DuckDuckGo.
    Vrátí URL Facebook stránky nebo prázdný string.
    """
    query = f'site:facebook.com "{name}" {city}'
    search_url = f"https://duckduckgo.com/html/?q={requests.utils.quote(query)}"
    try:
        resp = requests.get(
            search_url, timeout=10,
            headers={**_FB_HEADERS, "Accept-Language": "cs-CZ,cs;q=0.9"},
        )
        fb_urls = re.findall(
            r'https://(?:www\.)?facebook\.com/(?:pages/)?[a-zA-Z0-9._/\-]{3,}',
            resp.text
        )
        junk = ["/search", "/share", "/login", "/help", "/policies",
                "/groups", "/events", "/marketplace", "/watch"]
        for url in fb_urls:
            url = url.split("?")[0].rstrip("/")
            if not any(j in url for j in junk) and len(url) > 28:
                return url
    except Exception:
        pass
    return ""


# Domény restauračních skupin – info@ zde neposílat
GROUP_DOMAINS = {
    "zatisigroup.cz", "ambi.cz", "kolkovna.cz", "pytloun-restaurants.cz",
    "ambiente.cz", "cresci.cz", "mujrestaurant.cz",
}

# Domény volných emailových poskytovatelů
FREE_MAIL_DOMAINS = {
    "gmail.com", "seznam.cz", "centrum.cz", "email.cz", "volny.cz",
    "yahoo.com", "outlook.com", "hotmail.com", "atlas.cz", "post.cz",
}

# Generické local party – negativní signál pro skupinové/hotelové weby
GENERIC_LOCALS = {"info", "kontakt", "recepce", "rezervace", "office",
                  "contact", "reception", "booking", "hello", "mail"}


def _score_email(email: str, website_domain: str, is_mailto: bool, html: str) -> int:
    """Vrátí skóre emailu. Vyšší = lepší kandidát pro oslovení."""
    email_l = email.lower()
    local, _, domain = email_l.partition("@")
    score = 0

    # Filtr – technické false-positive a template domény
    junk = ["example", "domain", "sentry", "wix", "schema",
            ".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".ico",
            ".pdf", ".mp4", ".mp3", ".woff", ".ttf", ".eot",
            "mysite.com", "wixsite.com", "squarespace.com", "weebly.com",
            "webnode.cz", "webnode.com", "strikingly.com"]
    if any(j in email_l for j in junk):
        return -999

    # Doména emailu odpovídá doméně webu → velmi dobrý signál
    if website_domain and (domain == website_domain or domain.endswith("." + website_domain)):
        score += 30

    # Volný emailový poskytovatel → špatný signál (cizí osoba / soukromý kontakt)
    if domain in FREE_MAIL_DOMAINS:
        score -= 50

    # Generický local part u skupinové nebo velké domény → špatný signál
    if local in GENERIC_LOCALS and (domain in GROUP_DOMAINS or website_domain in GROUP_DOMAINS):
        score -= 30

    # Local part vypadá jako jméno (obsahuje tečku jako jan.novak) → dobrý signál
    if "." in local and local.replace(".", "").isalpha():
        score += 20

    # Email je viditelný jako mailto: link → dobrý signál
    if is_mailto:
        score += 10

    return score


# Klíčová slova v URL která naznačují kontaktní stránku
_CONTACT_KEYWORDS = [
    "kontakt", "contact", "kontakty", "contacts",
    "o-nas", "o-nás", "about", "reach", "napiste",
    "napište", "write", "kde-jsme", "kde-najdete",
]


def _fetch_html(url: str, timeout: int = 8) -> str:
    """Stáhne HTML stránky, vrátí prázdný string při chybě."""
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": "Mozilla/5.0"},
            allow_redirects=True,
        )
        return resp.text if resp.status_code < 400 else ""
    except Exception:
        return ""


def _extract_emails(html: str, website_domain: str) -> tuple[set, set]:
    """Vrátí (všechny emaily, emaily z mailto: linků) z HTML."""
    mailto = set(re.findall(
        r'mailto:([a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,})',
        html, re.IGNORECASE
    ))
    all_emails = set(re.findall(
        r'[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}',
        html
    ))
    return all_emails, mailto


def _find_contact_urls(html: str, base_url: str, website_domain: str, market: str = "cz") -> list[str]:
    """Najde URL kontaktních podstránek na webu (max 3)."""
    # Nejdřív zkus standardní cesty
    standard_paths = [
        "/kontakt", "/contact", "/kontakty", "/contacts",
        "/o-nas", "/about", "/kde-jsme",
    ]
    if market == "fr":
        # Francouzské weby: kontakt a povinné „mentions légales“ (bývá tam e-mail).
        standard_paths = ["/contact", "/mentions-legales", "/nous-contacter"]
    if market == "se":
        # Švédské weby: „Kontakt“ / „Kontakta oss“ / „Om oss“.
        standard_paths = ["/kontakt", "/kontakta-oss", "/om-oss"]
    if market == "fi":
        # Finské weby: „Yhteystiedot“ / „Ota yhteyttä“ / „Yritys“.
        standard_paths = ["/yhteystiedot", "/ota-yhteytta", "/yritys"]
    base = base_url.rstrip("/")
    candidates = [base + path for path in standard_paths]

    # Pak hledej v odkazech na stránce
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', html, re.IGNORECASE)
    for href in hrefs:
        href_l = href.lower()
        if any(kw in href_l for kw in _CONTACT_KEYWORDS):
            # Absolutní nebo relativní URL
            if href.startswith("http"):
                if website_domain in href:
                    candidates.append(href)
            elif href.startswith("/"):
                candidates.append(base + href)

    # Deduplikuj, zachovej pořadí, max 3
    seen = set()
    result = []
    for c in candidates:
        c = c.split("?")[0].split("#")[0]  # odstraň query string a fragment
        if c not in seen:
            seen.add(c)
            result.append(c)
        if len(result) >= 3:
            break
    return result


def scrape_email_from_website(url: str, market: str = "cz") -> str:
    """
    Vybere nejlepší kontaktní email z webu pomocí scoringu.
    Prochází homepage + až 3 kontaktní podstránky.
    market="fr" / "se" / "fi": zkouší francouzské / švédské / finské kontaktní
    cesty; výchozí chování se nemění.
    """
    if not url:
        return ""

    website_domain = re.sub(r"^https?://(www\.)?", "", url).split("/")[0].lower()

    # 1. Načti homepage
    homepage_html = _fetch_html(url)
    if not homepage_html:
        return ""

    all_emails: set = set()
    mailto_emails: set = set()

    emails, mailtos = _extract_emails(homepage_html, website_domain)
    all_emails |= emails
    mailto_emails |= mailtos

    # 2. Najdi a načti kontaktní podstránky (jen pokud homepage nemá dobrý email)
    homepage_best = _best_email(all_emails, mailto_emails, website_domain)
    if not homepage_best or homepage_best[1] < 30:
        contact_urls = _find_contact_urls(homepage_html, url, website_domain,
                                          **({"market": market} if market != "cz" else {}))
        for contact_url in contact_urls:
            html = _fetch_html(contact_url, timeout=6)
            if html:
                e, m = _extract_emails(html, website_domain)
                all_emails |= e
                mailto_emails |= m

    # 3. Vyber nejlepší email ze všech stránek
    best_email, best_score = _best_email(all_emails, mailto_emails, website_domain)
    return best_email if best_score >= 0 else ""


def _best_email(all_emails: set, mailto_emails: set, website_domain: str) -> tuple[str, int]:
    """Vrátí (nejlepší email, jeho skóre) ze sady emailů."""
    best_email = ""
    best_score = -1
    mailto_lower = {e.lower() for e in mailto_emails}
    for email in all_emails:
        is_mailto = email.lower() in mailto_lower
        score = _score_email(email, website_domain, is_mailto, "")
        if score > best_score:
            best_score = score
            best_email = email
    return best_email, best_score


def check_mx(email: str) -> bool:
    """Ověří, že doména emailu má MX záznam (přijímá poštu)."""
    if not email or "@" not in email:
        return False
    domain = email.split("@")[1]
    try:
        import dns.resolver
        dns.resolver.resolve(domain, "MX")
        return True
    except Exception:
        return False


def slugify(name):
    slug = name.lower()
    replacements = {
        "č": "c", "š": "s", "ž": "z", "ě": "e", "ř": "r",
        "ů": "u", "ú": "u", "á": "a", "í": "i", "ý": "y",
        "ó": "o", "ď": "d", "ť": "t", "ň": "n",
    }
    for k, v in replacements.items():
        slug = slug.replace(k, v)
    slug = re.sub(r"[^a-z0-9]", "-", slug)
    slug = re.sub(r"-+", "-", slug).strip("-")
    return slug


def slugify_sk(name):
    """Slug pro slovenské názvy: nejdřív odstraní veškerou diakritiku
    (ľ, ĺ, ŕ, ä, ô, é… — ty české slugify() nezná a udělalo by z nich pomlčky),
    pak použije stejná pravidla jako slugify(). Česká větev volá dál slugify()."""
    import unicodedata
    # Francouzské slitky NFKD nerozloží (cœur → c-ur); slovenština je nemá.
    name = (name or "").replace("œ", "oe").replace("Œ", "Oe").replace("æ", "ae").replace("Æ", "Ae")
    bez = "".join(c for c in unicodedata.normalize("NFKD", name or "")
                  if not unicodedata.combining(c))
    return slugify(bez)


# ─── DOHLEDÁNÍ WEBU MIMO OSM (24. 9. 2026) ───────────────────────────────────
# OSM u spousty podniků web nemá vyplněný → dřív rovnou "bez_webu" a mail
# "zákazníci vás nenajdou" — podniky S webem to spolehlivě naštvalo (Dvorek,
# KytiMiti, Mirovská…). Před zařazením do bez_webu proto web aktivně hledáme:
# 1) odkaz na FB stránce, 2) DuckDuckGo (bez API klíče), 3) z katalogového
# profilu (firmy.cz apod.) vytáhneme odkaz na web.

_KATALOGY = (
    "firmy.cz", "zlatestranky.cz", "najisto.cz", "zivefirmy.cz", "idatabaze.cz",
    "mapy.cz", "menicka.cz", "restu.cz", "sluzby.cz", "podnikatel.cz", "ares.cz",
)
_NIKDY_WEB = (
    "facebook.com", "fb.com", "instagram.com", "google.", "seznam.cz", "youtube.",
    "tripadvisor.", "booking.com", "wolt.com", "foodora.cz", "damejidlo.cz",
    "linkedin.com", "twitter.com", "x.com", "tiktok.com", "wikipedia.org",
    "duckduckgo.com", "heureka.cz", "aukro.cz",
)


def _normalizuj(s: str) -> str:
    import unicodedata
    s = unicodedata.normalize("NFKD", s.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _jmeno_sedi(html: str, name: str) -> bool:
    """Stránka patří podniku, když obsahuje podstatné tokeny jeho názvu."""
    stop = {"restaurace", "kavarna", "penzion", "salon", "studio", "masaze",
            "kadernictvi", "pekarna", "kvetinarstvi", "bar", "cafe", "u", "na", "v",
            "podnik", "firma", "shop", "obchod", "hotel", "cukrarna", "bistro"}
    tokeny = [tk for tk in _normalizuj(name).replace("-", " ").split()
              if len(tk) > 2 and tk not in stop]
    if not tokeny:
        return False
    h = _normalizuj(html[:80000])
    shody = sum(1 for tk in tokeny if tk in h)
    # Prisne: u 1-2 tokenu musi sedet vsechny, u delsich nazvu aspon 2/3.
    # Volnejsi prah drive prohlasil cizi web za shodu pres obecne slovo.
    if len(tokeny) <= 2:
        return shody == len(tokeny)
    return shody * 3 >= len(tokeny) * 2


# Slovenské katalogy, registry a zprostředkovatelské platformy: profil v nich
# NENÍ vlastní web podniku. Používá se jen při market="sk".
_KATALOGY_SK = (
    "zoznam.sk", "azet.sk", "zlatestranky.sk", "finstat.sk", "orsr.sk", "zrsr.sk",
    "edb.sk", "zivefirmy.sk", "firmy.sk", "indexpodnikatela.sk", "foaf.sk",
    "zdravoteka.sk", "topdoktor.sk", "navstevalekara.sk", "lekar.sk", "lekari.sk",
    "e-vuc.sk", "komorapsychologov.sk", "psychoterapia-sps.sk", "ipcko.sk",
    "mojpsycholog.sk", "ksebe.sk", "hedepy.sk", "opsychologii.sk", "psychologovia.sk",
    "mapy.cz", "mapy.com", "google.", "bing.com",
)


def _web_z_katalogu(profil_url: str) -> str:
    """Z katalogového profilu (firmy.cz…) zkusí vytáhnout odkaz na vlastní web."""
    try:
        html = requests.get(profil_url, timeout=8,
                            headers={"User-Agent": "Mozilla/5.0"}).text
    except Exception:
        return ""
    for m in re.finditer(r'href="(https?://[^"]+)"', html):
        u = m.group(1)
        dom = re.sub(r"^https?://(www\.)?", "", u).split("/")[0].lower()
        if any(k in dom for k in _KATALOGY) or any(n in dom for n in _NIKDY_WEB):
            continue
        if any(x in u.lower() for x in ("cookie", "policy", "podminky", ".css", ".js", ".png", ".svg")):
            continue
        return u.split("?")[0]
    return ""


def _misto_sedi(html: str, city: str, phone: str) -> bool:
    """Stránka patří podniku v daném městě: je na ní jeho telefon nebo název města.

    Samotná shoda názvu nestačí — „Studio Spirit" sedělo na cizí
    spiritcoaching.cz přes jediné slovo „spirit" (30. 11. 2026).
    """
    cisla = re.sub(r"\D", "", phone or "")[-9:]
    if len(cisla) == 9 and cisla in re.sub(r"[^0-9]", "", html[:200000]):
        return True
    # „Praha 4", „Brno-střed" → „praha", „brno"
    mesto = re.split(r"[\s\-–,/]+\d|[-–,/(]", _normalizuj(city or "").strip())[0].strip()
    mesto = re.sub(r"\s+\d+$", "", mesto)
    if len(mesto) < 3:
        return False
    # kmen bez koncovky, ať sedí i skloňování (Brno/Brně, Praha/Prahy)
    kmen = mesto[:-1] if len(mesto) >= 4 else mesto
    return kmen in _normalizuj(html[:200000])


def discover_website(name: str, city: str = "", fb_url: str = "", phone: str = "") -> str:
    """Zpětně kompatibilní obal: vrátí jen ověřený web, jinak ""."""
    url, stav = discover_website_detail(name, city, fb_url, phone)
    return url if stav == "overeno" else ""


def discover_website_detail(name: str, city: str = "", fb_url: str = "", phone: str = "",
                            market: str = "cz") -> tuple:
    """Zkusí dohledat web podniku, který v OSM web vyplněný nemá.

    Vrací (url, stav):
      "overeno"    – web nese název podniku A jeho telefon nebo město
      "nejiste"    – název sedí, ale místo ne (může jít o cizí podnik stejného jména)
      "nenalezeno" – žádný kandidát názvu neodpovídá
    """
    from urllib.parse import unquote, quote_plus

    if market == "sk":
        return _discover_website_detail_sk(name, city, fb_url, phone)
    if market == "fr":
        # Francie: web se mimo OSM / registr / doménu e-mailu NEDOHLEDÁVÁ.
        # Vyhledávače i Facebook roboty blokují a obcházet je nechceme. Mail
        # pro „bez webu“ proto říká jen „nenašel jsem“ a rovnou se omlouvá pro
        # případ, že web existuje (email_template.generate_email_fr).
        return "", "nenalezeno"
    if market == "se":
        # Švédsko stejně jako Francie: web se mimo OSM / doménu e-mailu
        # NEDOHLEDÁVÁ (email_template.generate_email_se se pro jistotu omlouvá).
        return "", "nenalezeno"
    if market == "fi":
        # Finsko totéž (email_template.generate_email_fi se pro jistotu omlouvá).
        return "", "nenalezeno"

    kandidati = []

    # 1) odkaz na FB stránce (best effort — FB často vrací login wall)
    if fb_url:
        try:
            html = requests.get(fb_url, timeout=8,
                                headers={"User-Agent": "Mozilla/5.0"}).text
            for m in re.finditer(r'https?://(?:www\.)?([a-z0-9.-]+\.[a-z]{2,})(/[^\s"\\<>]*)?', html):
                dom = m.group(1).lower()
                if any(n in dom for n in _NIKDY_WEB) or any(k in dom for k in _KATALOGY):
                    continue
                if dom.endswith((".cz", ".sk", ".eu", ".com")):
                    kandidati.append("https://" + dom)
        except Exception:
            pass

    # 2) Seznam.cz — pro české podniky nejrelevantnější a nefiltruje datacentra
    try:
        q = quote_plus(f"{name} {city}".strip())
        html = requests.get(f"https://search.seznam.cz/?q={q}", timeout=10,
                            headers={"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36"}).text
        for m in re.finditer(r'href="(https?://[^"]+)"', html):
            u = m.group(1).replace("&amp;", "&")
            dom = re.sub(r"^https?://(www\.)?", "", u).split("/")[0].lower()
            if "seznam.cz" in dom or "szn.cz" in dom or "mapy.com" in dom:
                continue
            if any(n in dom for n in _NIKDY_WEB):
                continue
            if any(k in dom for k in _KATALOGY):
                w = _web_z_katalogu(u)
                if w:
                    kandidati.append(w)
                continue
            kandidati.append(u.split("?")[0])
            if len(kandidati) >= 10:
                break
    except Exception:
        pass

    # 3) DuckDuckGo HTML — záloha (z datacenter IP často blokuje)
    try:
        q = quote_plus(f"{name} {city}".strip())
        html = requests.get(f"https://html.duckduckgo.com/html/?q={q}", timeout=10,
                            headers={"User-Agent": "Mozilla/5.0"}).text
        for m in re.finditer(r'uddg=([^&"]+)', html):
            u = unquote(m.group(1))
            dom = re.sub(r"^https?://(www\.)?", "", u).split("/")[0].lower()
            if any(n in dom for n in _NIKDY_WEB):
                continue
            if any(k in dom for k in _KATALOGY):
                # katalogový profil → zkus z něj vytáhnout web podniku
                w = _web_z_katalogu(u)
                if w:
                    kandidati.append(w)
                continue
            kandidati.append(u.split("?")[0])
            if len(kandidati) >= 8:
                break
    except Exception:
        pass

    # deduplikace pri zachovani poradi — klic je domena bez www, ale ULOZIME
    # puvodni tvar hostitele (nektere weby bez www vraci anti-bot chybu)
    videno, fronta = set(), []
    for k in kandidati:
        host = re.sub(r"^https?://", "", k).split("/")[0].lower()
        klic = host[4:] if host.startswith("www.") else host
        if klic not in videno:
            videno.add(klic)
            fronta.append("https://" + host)

    # 4) overeni: web zije a obsahuje nazev podniku (zkusime i www variantu)
    nejisty = ""
    for kandidat in fronta[:4]:
        host = kandidat.replace("https://", "")
        varianta = ("https://" + host[4:]) if host.startswith("www.") else ("https://www." + host)
        for url in (kandidat, varianta):
            try:
                resp = requests.get(url, timeout=8, allow_redirects=True,
                                    headers={"User-Agent": "Mozilla/5.0"})
                if resp.status_code < 400 and _jmeno_sedi(resp.text, name):
                    if _misto_sedi(resp.text, city, phone):
                        return url, "overeno"
                    # město/telefon bývá až na kontaktní podstránce
                    dom = re.sub(r"^https?://(www\.)?", "", url).split("/")[0].lower()
                    for kurl in _find_contact_urls(resp.text, url, dom)[:2]:
                        try:
                            kr = requests.get(kurl, timeout=6, allow_redirects=True,
                                              headers={"User-Agent": "Mozilla/5.0"})
                            if kr.status_code < 400 and _misto_sedi(kr.text, city, phone):
                                return url, "overeno"
                        except Exception:
                            continue
                    nejisty = nejisty or url
                    break
            except Exception:
                continue
    return (nejisty, "nejiste") if nejisty else ("", "nenalezeno")


def _discover_website_detail_sk(name: str, city: str = "", fb_url: str = "", phone: str = "") -> tuple:
    """Slovenská větev dohledání webu (volá se z discover_website_detail).

    Oproti české: žádný Seznam.cz ani české katalogy (pro slovenskou praxi by
    vracely šum), jen odkaz z FB stránky a DuckDuckGo; slovenské katalogy
    a platformy (_KATALOGY_SK) se za vlastní web nepovažují. Ověření je stejné:
    web musí nést název podniku A jeho město nebo telefon, jinak "nejiste"
    (a main.py takový kontakt přeskočí).
    """
    from urllib.parse import unquote, quote_plus

    katalogy = _KATALOGY + _KATALOGY_SK
    kandidati = []

    if fb_url:
        try:
            html = requests.get(fb_url, timeout=8,
                                headers={"User-Agent": "Mozilla/5.0"}).text
            for m in re.finditer(r'https?://(?:www\.)?([a-z0-9.-]+\.[a-z]{2,})(/[^\s"\\<>]*)?', html):
                dom = m.group(1).lower()
                if any(n in dom for n in _NIKDY_WEB) or any(k in dom for k in katalogy):
                    continue
                if dom.endswith((".sk", ".eu", ".com")):
                    kandidati.append("https://" + dom)
        except Exception:
            pass

    try:
        q = quote_plus(f"{name} {city}".strip())
        html = requests.get(f"https://html.duckduckgo.com/html/?q={q}", timeout=10,
                            headers={"User-Agent": "Mozilla/5.0"}).text
        for m in re.finditer(r'uddg=([^&"]+)', html):
            u = unquote(m.group(1))
            dom = re.sub(r"^https?://(www\.)?", "", u).split("/")[0].lower()
            if any(n in dom for n in _NIKDY_WEB):
                continue
            if any(k in dom for k in katalogy):
                continue
            kandidati.append(u.split("?")[0])
            if len(kandidati) >= 8:
                break
    except Exception:
        pass

    videno, fronta = set(), []
    for k in kandidati:
        host = re.sub(r"^https?://", "", k).split("/")[0].lower()
        klic = host[4:] if host.startswith("www.") else host
        if klic not in videno:
            videno.add(klic)
            fronta.append("https://" + host)

    nejisty = ""
    for kandidat in fronta[:4]:
        host = kandidat.replace("https://", "")
        varianta = ("https://" + host[4:]) if host.startswith("www.") else ("https://www." + host)
        for url in (kandidat, varianta):
            try:
                resp = requests.get(url, timeout=8, allow_redirects=True,
                                    headers={"User-Agent": "Mozilla/5.0"})
                if resp.status_code < 400 and _jmeno_sedi(resp.text, name):
                    if _misto_sedi(resp.text, city, phone):
                        return url, "overeno"
                    dom = re.sub(r"^https?://(www\.)?", "", url).split("/")[0].lower()
                    for kurl in _find_contact_urls(resp.text, url, dom)[:2]:
                        try:
                            kr = requests.get(kurl, timeout=6, allow_redirects=True,
                                              headers={"User-Agent": "Mozilla/5.0"})
                            if kr.status_code < 400 and _misto_sedi(kr.text, city, phone):
                                return url, "overeno"
                        except Exception:
                            continue
                    nejisty = nejisty or url
                    break
            except Exception:
                continue
    return (nejisty, "nejiste") if nejisty else ("", "nenalezeno")
