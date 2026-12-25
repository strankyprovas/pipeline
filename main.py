import argparse
import csv
import os
import random
import subprocess
import sys
import time
from scraper import (
    discover_website,
    discover_website_detail,
    search_restaurants,
    search_businesses,
    copy_stock_photos,
    check_website,
    slugify,
    slugify_sk,
    scrape_email_from_website,
    scrape_email_from_facebook,
    find_facebook_via_google,
    _is_facebook_url,
    check_mx,
    extract_city,
)
from industries import get_industry, list_industries, market_of
from generator import save_demo
from website_analyzer import assess_website
import hashlib
from ai_email import generate_ai_email, generate_assistant_email, generate_eshop_web_email
from instituce import je_instituce, je_zahranicni, je_cizi_stranka
from obor import nesedi_obor
from kampan import asistent_zapnut, vyber_kampan, jen_asistent, velky_hrac, varianta_asistenta, kampan_eshopu, ESHOP_WEB_VARIANTA
from eshop_stav import ohodnot_eshop
from gmail_draft import create_draft

# ─── Dávkový push na GitHub Pages ────────────────────────────────────────────
# GitHub Pages zvládne jen ~10 buildů/hodinu. Častější push → "Page build
# failed" a dema zůstanou nedostupná (404). Proto pushujeme max 1× za 10 min.
_PUSH_MIN_INTERVAL = 600  # sekund


def _maybe_push(demos_dir: str, force: bool = False) -> None:
    """Pushne nacommitovaná dema, ale nejvýš jednou za _PUSH_MIN_INTERVAL."""
    import subprocess as _sp
    stamp = os.path.join(demos_dir, ".last_push")
    now = time.time()
    if not force and os.path.exists(stamp):
        if now - os.path.getmtime(stamp) < _PUSH_MIN_INTERVAL:
            return
    ahead = _sp.run(["git", "-C", demos_dir, "log", "origin/master..HEAD", "--oneline"],
                    capture_output=True, text=True).stdout.strip()
    if not ahead:
        return
    res = _sp.run(["git", "-C", demos_dir, "push", "origin", "master"],
                  capture_output=True, text=True)
    if res.returncode == 0:
        print(f"  🚀 Pushnuto {len(ahead.splitlines())} dem na GitHub Pages", flush=True)
        open(stamp, "w").close()
    else:
        print(f"  ⚠️  Push selhal: {res.stderr.strip()[:150]}", flush=True)

# Google Sheets - načti jen pokud credentials existují
SHEETS_ENABLED = os.path.exists(os.path.join(os.path.dirname(__file__), "credentials.json"))
if SHEETS_ENABLED:
    from sheets import get_or_create_sheet, add_restaurant, is_duplicate

from config import NEVER_CONTACT_NAMES, NEVER_CONTACT_EMAILS, INDUSTRY_NAME_BLOCK

BASE_DIR = os.path.dirname(__file__)

# Každé odvětví má vlastní demos adresář (= vlastní GitHub repo / GitHub Pages)
INDUSTRY_DEMOS_DIR = {
    "restaurace":  os.path.join(BASE_DIR, "demos"),
    "kavarna":     os.path.join(BASE_DIR, "demos-kavarny"),
    "pekarna":     os.path.join(BASE_DIR, "demos-pekarna"),
    "kvetinarstvi":os.path.join(BASE_DIR, "demos-kvetinarstvi"),
    "penzion":     os.path.join(BASE_DIR, "demos-penziony"),
    "kadernictvi": os.path.join(BASE_DIR, "demos-kadernictvi"),
    "kosmetika":   os.path.join(BASE_DIR, "demos-kosmetika"),
    "autoservis":  os.path.join(BASE_DIR, "demos-autoservis"),
    "masaze":      os.path.join(BASE_DIR, "demos-masaze"),
    "zubni":       os.path.join(BASE_DIR, "demos-zubni"),
    "psycholog":   os.path.join(BASE_DIR, "demos-psycholog"),
    # fyzioterapie: vlastni repo strankyprovas/fyzioterapie (od 14. 12. 2026)
    "fyzioterapie": os.path.join(BASE_DIR, "demos-fyzioterapie"),
    "elektrikari":  os.path.join(BASE_DIR, "demos-elektrikari"),
    # 15. 10. 2026: logoped/vyziva/kouc sdili repo psycholog, veterinar vlastni
    "logoped":   os.path.join(BASE_DIR, "demos-logoped"),
    "vyziva":    os.path.join(BASE_DIR, "demos-vyziva"),
    "kouc":      os.path.join(BASE_DIR, "demos-kouc"),
    "veterinar": os.path.join(BASE_DIR, "demos-veterinar"),
    # 4. 12. 2026: Slovensko — vlastní repo strankyprovas/psycholog-sk
    "psycholog_sk": os.path.join(BASE_DIR, "demos-psycholog-sk"),
    "masaze_sk": os.path.join(BASE_DIR, "demos-masaze-sk"),
    "kvetinarstvi_sk": os.path.join(BASE_DIR, "demos-kvetinarstvi-sk"),
    # 12. 12. 2026: Francie — repa strankyprovas/elektrikar-fr, kvetinarstvi-fr, masaze-fr
    "elektrikar_fr": os.path.join(BASE_DIR, "demos-elektrikar-fr"),
    "kvetinarstvi_fr": os.path.join(BASE_DIR, "demos-kvetinarstvi-fr"),
    "masaze_fr": os.path.join(BASE_DIR, "demos-masaze-fr"),
    # 14. 12. 2026: Švédsko — repa strankyprovas/elektrikar-se, kvetinarstvi-se, masaze-se
    "elektrikar_se": os.path.join(BASE_DIR, "demos-elektrikar-se"),
    "kvetinarstvi_se": os.path.join(BASE_DIR, "demos-kvetinarstvi-se"),
    "masaze_se": os.path.join(BASE_DIR, "demos-masaze-se"),
    # 15. 12. 2026: Finsko — repa strankyprovas/elektrikar-fi, kvetinarstvi-fi, masaze-fi
    "elektrikar_fi": os.path.join(BASE_DIR, "demos-elektrikar-fi"),
    "kvetinarstvi_fi": os.path.join(BASE_DIR, "demos-kvetinarstvi-fi"),
    "masaze_fi": os.path.join(BASE_DIR, "demos-masaze-fi"),
    # 4. 12. 2026: obor `eshop` tu záměrně NENÍ — má jen kampaň „asistent“,
    # demo se pro něj nikdy nevyrábí a žádný demo repozitář nemá (kampan.py).
}

INDUSTRY_PAGES_URL = {
    "restaurace":  "https://strankyprovas.github.io/restaurace",
    "kavarna":     "https://strankyprovas.github.io/kavarny",
    "pekarna":     "https://strankyprovas.github.io/pekarna",
    "kvetinarstvi":"https://strankyprovas.github.io/kvetinarstvi",
    "penzion":     "https://strankyprovas.github.io/penzion",
    "kadernictvi": "https://strankyprovas.github.io/kadernictvi",
    "kosmetika":   "https://strankyprovas.github.io/kosmetika",
    "autoservis":  "https://strankyprovas.github.io/autoservis",
    "masaze":      "https://strankyprovas.github.io/masaze",
    "zubni":       "https://strankyprovas.github.io/zubni",
    "psycholog":   "https://strankyprovas.github.io/psycholog",
    # 14. 12. 2026: vlastní repo strankyprovas/fyzioterapie (dřív /masaze/ v adrese)
    "fyzioterapie": "https://strankyprovas.github.io/fyzioterapie",
    "elektrikari":  "https://strankyprovas.github.io/elektrikari",
    "logoped":   "https://strankyprovas.github.io/psycholog",
    "vyziva":    "https://strankyprovas.github.io/psycholog",
    "kouc":      "https://strankyprovas.github.io/psycholog",
    "veterinar": "https://strankyprovas.github.io/veterinar",
    "psycholog_sk": "https://strankyprovas.github.io/psycholog-sk",
    "masaze_sk": "https://strankyprovas.github.io/masaze-sk",
    "kvetinarstvi_sk": "https://strankyprovas.github.io/kvetinarstvi-sk",
    "elektrikar_fr": "https://strankyprovas.github.io/elektrikar-fr",
    "kvetinarstvi_fr": "https://strankyprovas.github.io/kvetinarstvi-fr",
    "masaze_fr": "https://strankyprovas.github.io/masaze-fr",
    "elektrikar_se": "https://strankyprovas.github.io/elektrikar-se",
    "kvetinarstvi_se": "https://strankyprovas.github.io/kvetinarstvi-se",
    "masaze_se": "https://strankyprovas.github.io/masaze-se",
    "elektrikar_fi": "https://strankyprovas.github.io/elektrikar-fi",
    "kvetinarstvi_fi": "https://strankyprovas.github.io/kvetinarstvi-fi",
    "masaze_fi": "https://strankyprovas.github.io/masaze-fi",
}

DEMOS_DIR = os.path.join(BASE_DIR, "demos")   # default (restaurace)
OUTPUT_DIR = os.path.join(BASE_DIR, "output")
CSV_PATH = os.path.join(OUTPUT_DIR, "restaurants.csv")

os.makedirs(OUTPUT_DIR, exist_ok=True)

# Kolik restaurací načteme najednou (max 60 = 3 stránky Places API)
BATCH_SIZE = 60

class _BezFirmyCz(Exception):
    """Vnitřní signál: pro tenhle trh se Firmy.cz nepoužívá."""


def process_restaurants(city="Praha", target=5, used_domains: set | None = None, industry="restaurace"):
    """
    Prochází restaurace dokud nevygeneruje `target` hotových demo+draft.
    used_domains: sdílená množina domén emailů napříč voláními (pro multi-city dedup).
    """
    if used_domains is None:
        used_domains = set()

    ind = get_industry(industry)
    ind_name = ind.get("name_cs", industry)
    # "cz" nebo "sk" — slovenský trh hledá na Slovensku, nepoužívá Firmy.cz,
    # má obrácený filtr domén, slovenské texty a značí drafty hlavičkou.
    market = market_of(industry)

    # Obor jen s kampaní „asistent“ (eshop): žádné demo, žádný demo adresář,
    # žádný git. Všechno, co s demy pracuje, se pro něj níž přeskakuje.
    bez_dema = jen_asistent(industry)
    demos_dir = INDUSTRY_DEMOS_DIR.get(industry, DEMOS_DIR)
    pages_base = INDUSTRY_PAGES_URL.get(industry, "https://strankyprovas.github.io/restaurace")
    if not bez_dema:
        os.makedirs(demos_dir, exist_ok=True)

    print(f"\n🎯 Cíl: {target} hotových {'draftů' if bez_dema else 'demo+draft'} v {city} (odvětví: {ind_name})")
    print(f"🔍 Načítám podniky...\n")

    # Načti velký batch najednou přes Overpass API (zdarma)
    osm_filter = ind.get("osm_filter", '["amenity"="restaurant"]')
    if osm_filter:
        places = search_businesses(
            city=city,
            num_results=BATCH_SIZE,
            osm_filter=osm_filter,
            **({"market": market} if market != "cz" else {}),
        )
        print(f"  Nalezeno {len(places)} podniků k prověření (OSM)\n")
    else:
        # Obor bez použitelného OSM tagu (e-shopy). Prázdný filtr se do
        # Overpassu poslat NESMÍ — vrátil by všechny body ve městě.
        places = []
        print(f"  OSM se pro obor {industry} nepoužívá (nemá vhodný tag)\n")


    # Připoj Google Sheet
    sheet = None
    sheet_emails: set = set()   # in-memory cache – čteme sheet jen jednou
    sheet_names: set = set()
    if SHEETS_ENABLED:
        print("📊 Připojuji Google Sheet...")
        sheet = get_or_create_sheet()
        # Načti existující záznamy do paměti (1 read namísto read-per-business)
        try:
            from sheets import _retry
            all_values = _retry(sheet.get_all_values)
            # Řádek 0 = hlavička, řádky 1+ = data; Název=sl.0, Email=sl.3
            for row_vals in all_values[1:]:
                if len(row_vals) > 3 and row_vals[3]:
                    sheet_emails.add(row_vals[3].lower())
                if len(row_vals) > 0 and row_vals[0]:
                    sheet_names.add(row_vals[0].lower())
            print(f"  Cache: {len(sheet_emails)} emailů, {len(sheet_names)} názvů\n")
        except Exception as e:
            print(f"  ⚠️  Cache selhala ({e}), pokračuji bez cache\n")

    # Firmy.cz až PO načtení databáze: známé firmy se přeskočí už ve výpisu
    # a hledání pokračuje na další stránky, místo aby vracelo pořád totéž.
    # Doplň výsledky z Firmy.cz (lepší pokrytí emailů/telefonů)
    try:
        if market != "cz":
            # Firmy.cz je český katalog — pro slovenský trh se nepoužívá vůbec.
            raise _BezFirmyCz()
        from firmy_scraper import search_businesses_firmy_sync
        # Vyšší limit kvůli zaplněné databázi – hodně nálezů se přeskočí jako duplicity
        firmy_limit = min(30, max(target * 5, 20))
        print(f"  🔍 Firmy.cz: načítám až {firmy_limit} podniků...", flush=True)
        firmy_places = search_businesses_firmy_sync(city, industry, max_results=firmy_limit,
                                                    skip_names=sheet_names)
        print(f"  Firmy.cz: {len(firmy_places)} podniků\n", flush=True)
        # Firmy.cz PRVNÍ – mají přímé emaily, zpracujeme je dřív než OSM
        places = firmy_places + places
    except _BezFirmyCz:
        if market == "fr":
            # Francouzská obdoba: katalog_fr.py (otevřená data RGE pro elektrikáře;
            # květinářství a masáže katalog s e-maily nemají a jedou jen z OSM).
            try:
                from katalog_fr import search_businesses_katalog_fr
                katalog_limit = min(30, max(target * 5, 20))
                print(f"  🔍 Katalog FR: načítám až {katalog_limit} podniků...", flush=True)
                katalog_places = search_businesses_katalog_fr(city, industry, max_results=katalog_limit,
                                                              skip_names=sheet_names)
                print(f"  Katalog FR: {len(katalog_places)} podniků\n", flush=True)
                places = katalog_places + places
            except Exception as e:
                import traceback
                print(f"  ⚠️  Katalog FR selhal: {e} (pokračuji jen s OSM)", flush=True)
                traceback.print_exc()
        elif market == "se":
            # Švédsko: žádný katalog, kontakty jen z OSM (záměrně; viz zadání
            # větve — veřejný rejstřík s e-maily, který by šlo slušně číst, není).
            pass
        elif market == "fi":
            # Finsko stejně jako Švédsko: žádný katalog, kontakty jen z OSM.
            pass
        else:
            # Slovenská obdoba Firmy.cz: Zlaté stránky (katalog_sk.py), stejný tvar dat.
            try:
                from katalog_sk import search_businesses_katalog_sk
                katalog_limit = min(30, max(target * 5, 20))
                print(f"  🔍 Zlaté stránky: načítám až {katalog_limit} podniků...", flush=True)
                katalog_places = search_businesses_katalog_sk(city, industry, max_results=katalog_limit,
                                                              skip_names=sheet_names)
                print(f"  Zlaté stránky: {len(katalog_places)} podniků\n", flush=True)
                # Katalog PRVNÍ – má přímé e-maily, OSM až za ním
                places = katalog_places + places
            except Exception as e:
                import traceback
                print(f"  ⚠️  Zlaté stránky selhaly: {e} (pokračuji jen s OSM)", flush=True)
                traceback.print_exc()
    except Exception as e:
        import traceback
        print(f"  ⚠️  Firmy.cz scraping selhal: {e}", flush=True)
        traceback.print_exc()

    _katalog = {"cz": "Firmy.cz", "fr": "katalog FR"}.get(market, "Zlaté stránky")
    if market in ("se", "fi"):
        print(f"  Celkem {len(places)} podniků k prověření (jen OSM)\n", flush=True)
    else:
        print(f"  Celkem {len(places)} podniků k prověření (OSM + {_katalog})\n", flush=True)

    results = []
    demos_done = 0
    checked = 0

    for place in places:
        if demos_done >= target:
            break

        checked += 1
        place_id = place.get("place_id")
        name = place.get("name", "Neznámá restaurace")
        print(f"[{checked}/{len(places)}] {name}  (dema: {demos_done}/{target})")

        # Vyloučené podniky (již mají web od StránkyProVás)
        name_lower = name.lower()
        if any(excl in name_lower for excl in NEVER_CONTACT_NAMES):
            print(f"  🚫 Vyloučeno (náš klient) – přeskakuji\n")
            continue

        # Název neodpovídá cílenému oboru → šum ze scraperu, neoslovovat
        # (fotografka v penzionovém běhu = jistá negativní reakce)
        _blocked_words = INDUSTRY_NAME_BLOCK.get(industry, ())
        _hit = next((w for w in _blocked_words if w in name_lower), None)
        if _hit:
            print(f"  🚫 Název obsahuje '{_hit}' – neodpovídá oboru {industry}, přeskakuji\n")
            continue

        # Firma podle názvu/webu patří do jiného oboru (fulltext katalogu
        # přimíchává truhlářství k penzionům, ORL k logopedům apod.)
        _duvod_obor = nesedi_obor(industry, name, place.get("website", "") or "")
        if _duvod_obor:
            print(f"  🚫 Nepatří do oboru {industry}: {_duvod_obor} – přeskakuji\n")
            continue

        # E-shopy: velcí hráči, tržiště a firmy, které obchodem nejsou
        # (agentury, výdejny) — asistent míří na malé obchody s majitelem u pošty.
        if industry == "eshop":
            _duvod_velky = velky_hrac(name, place.get("contact_email", "") or "",
                                      place.get("website", "") or "")
            if _duvod_velky:
                print(f"  🏬 Neoslovujeme – {_duvod_velky}\n")
                continue

        # OSM data – vše je už v place dict (žádný druhý API call)
        website       = place.get("website", "")
        if website and je_cizi_stranka(website):
            # Zápis na webu obce nebo v katalogu není web podniku.
            print(f"  ↪️  Adresa je podstránka obce/katalogu, ne vlastní web: {website}")
            website = ""
        address       = place.get("address", "")
        phone         = place.get("phone", "")
        city_real     = place.get("city_real", city)
        lat           = place.get("lat", 0.0)
        lon           = place.get("lon", 0.0)
        # Generické hodnocení – demo stránka, nikdo to neověřuje
        rating        = round(random.uniform(4.6, 4.9), 1)
        reviews_count = random.randint(80, 220)
        price_level   = 0
        opening_hours = []

        # 1. Hledej email – různé zdroje podle toho co máme
        email = ""
        fb_page_url = place.get("facebook", "")  # Facebook přímo z OSM tagů
        # Odkud e-mail je (Francie, Švédsko a Finsko: mail to příjemci říká).
        contact_source = place.get("contact_source", "")
        if market in ("fr", "se", "fi"):
            # Francie, Švédsko i Finsko: Facebook roboty blokuje → nečteme ho vůbec
            # a ruční kontakty „přes Facebook“ nezakládáme.
            fb_page_url = ""
            if website and _is_facebook_url(website):
                website = ""

        # Email přímo z OSM tagů (nejrychlejší)
        osm_email = place.get("contact_email", "")
        if osm_email:
            print(f"  📧 Email z OSM: {osm_email}")
            email = osm_email
            contact_source = contact_source or "osm"

        if not email:
            if website and _is_facebook_url(website):
                # Web v OSM je Facebook stránka
                print(f"  📘 Facebook web: {website}")
                fb_page_url = fb_page_url or website
                email = scrape_email_from_facebook(website)
                if email:
                    print(f"  📧 Email z Facebooku: {email}")
            elif website:
                # Normální web – homepage + kontaktní podstránky
                email = scrape_email_from_website(
                    website, **({"market": market} if market in ("fr", "se", "fi") else {}))
                if email:
                    print(f"  📧 Email z webu: {email}")
                    contact_source = "web"

        # Fallback: zkus email z FB stránky (OSM tag)
        if not email and fb_page_url:
            email = scrape_email_from_facebook(fb_page_url)
            if email:
                print(f"  📧 Email z Facebooku (OSM): {email}")

        # Poslední záchrana: DuckDuckGo hledání Facebooku (přeskakujeme – nespolehlivé a pomalé)
        # if not email and not fb_page_url:
        #     fb_page_url = find_facebook_via_google(name, city)

        if not email:
            # Facebook nalezen ale bez emailu – ulož do Sheetu pro manuální oslovení
            if fb_page_url and bez_dema:
                # Ruční oslovení přes Facebook stojí na demu — obor bez dem ho nemá.
                print(f"  📧 Email nenalezen (jen Facebook) – přeskakuji\n")
            elif fb_page_url:
                print(f"  📘 Email nenalezen, mám Facebook – ukládám do Sheetu pro ruční kontakt")
                slug = slugify(name) if market == "cz" else slugify_sk(name)
                demo_photos_dir = os.path.join(demos_dir, slug, "photos")
                print(f"  📸 Kopíruji stock fotky...")
                local_photos = copy_stock_photos(industry, demo_photos_dir, max_photos=5)
                fb_row = {
                    "name": name, "address": address, "phone": phone,
                    "email": "", "website": fb_page_url, "rating": rating,
                    "reviews_count": reviews_count, "pagespeed": 0,
                    "category": "bez_webu", "reasons": [], "slug": slug,
                    "city": city, "city_real": city_real, "demo_path": "",
                    "local_photos": local_photos,
                    "fb_page_url": fb_page_url,
                    "status_override": "manual",
                    "note": "Bez emailu – kontaktovat přes Facebook",
                    "industry": industry,
                }
                print(f"  🎨 Generuji demo stránku...")
                demo_path = save_demo(fb_row, demos_dir)
                demo_url = f"{pages_base}/{slug}/"
                print(f"  ✅ Demo: {demo_path}")
                if sheet:
                    add_restaurant(sheet, {**fb_row, "demo_url": demo_url})
                    print(f"  📊 Uloženo do Sheetu (stav: manual – kontaktuj přes FB)\n")
            else:
                print(f"  📧 Email ani Facebook nenalezeny – přeskakuji\n")
            continue

        # 1a2. Tvrdě vyloučené adresy (klienti, opt-out, dřívější špatné zacílení)
        if email.lower() in {e.lower() for e in NEVER_CONTACT_EMAILS}:
            print(f"  🚫 Adresa {email} je na seznamu NIKDY NEKONTAKTOVAT – přeskakuji\n")
            continue

        # 1a3. Instituce (školy, nemocnice, úřady) – o webu tam nerozhoduje
        # příjemce mailu a nabídku spíš nahlásí jako spam.
        _duvod_inst = je_instituce(name, email, website, market=market)
        if _duvod_inst:
            print(f"  🏛️  Instituce, neoslovujeme – {_duvod_inst}\n")
            continue

        # 1a3b. E-shopy: totéž co výš, teď i podle dohledaného e-mailu
        if industry == "eshop":
            _duvod_velky = velky_hrac(name, email, website)
            if _duvod_velky:
                print(f"  🏬 Neoslovujeme – {_duvod_velky}\n")
                continue

        # 1a4. Zahraniční doména – český mail tam nedává smysl
        # (slovenský trh obráceně: .sk je doma, .cz se přeskakuje)
        _zahr = je_zahranicni(email, website, market=market)
        if _zahr:
            print(f"  🌍 Zahraniční doména ({_zahr}) – přeskakuji\n")
            continue

        # 1b. MX kontrola – doména musí přijímat poštu
        if not check_mx(email):
            print(f"  ❌ Doména {email.split('@')[1]} nemá MX záznam – přeskakuji\n")
            continue

        # 1c. Deduplikace domény (v rámci celého běhu)
        # Sdílené free domény (gmail, seznam atd.) NEVYLUČUJEME – každý zákazník je jiný
        _SHARED_DOMAINS = {
            "gmail.com", "googlemail.com", "seznam.cz", "email.cz", "centrum.cz",
            "volny.cz", "post.cz", "atlas.cz", "yahoo.com", "yahoo.co.uk",
            "hotmail.com", "hotmail.cz", "outlook.com", "live.com", "icloud.com",
            "me.com", "tiscali.cz", "quick.cz", "azet.cz",
            # slovenské freemaily (v české větvi je .sk vyřazené už dřív jako zahraniční)
            "azet.sk", "zoznam.sk", "centrum.sk", "post.sk", "pobox.sk", "atlas.sk",
        }
        if market == "fr":
            # francouzské freemaily (orange.fr, wanadoo.fr, free.fr, laposte.net…)
            from katalog_fr import FR_FREEMAILY
            _SHARED_DOMAINS = _SHARED_DOMAINS | FR_FREEMAILY
        if market == "se":
            # švédské freemaily a adresy od operátorů (telia.com, bredband.net…)
            from mesta_se import SE_FREEMAILY
            _SHARED_DOMAINS = _SHARED_DOMAINS | SE_FREEMAILY
        if market == "fi":
            # finské freemaily a adresy od operátorů (elisanet.fi, kolumbus.fi…)
            from mesta_fi import FI_FREEMAILY
            _SHARED_DOMAINS = _SHARED_DOMAINS | FI_FREEMAILY
        email_domain = email.split("@")[1].lower()
        if email_domain not in _SHARED_DOMAINS:
            if email_domain in used_domains:
                print(f"  ⏭️  Doména {email_domain} již použita v tomto běhu – přeskakuji\n")
                continue
            used_domains.add(email_domain)

        # 2. Duplikát v DB? (kontrola z in-memory cache – žádné Sheets čtení)
        if email.lower() in sheet_emails or name.lower() in sheet_names:
            print(f"  ⏭️  Již v databázi – přeskakuji\n")
            continue

        # 3. Analyzuj web
        quality_score = 0
        reasons = []

        # Pokud byl email scraped přímo z webu, víme že web existuje –
        # nemusíme volat check_website znovu (byl reachable před chvílí)
        email_scraped_from_website = bool(website and not _is_facebook_url(website) and email)

        eshop_duvody = {}
        if bez_dema:
            # E-shop web z podstaty má a jeho kvalita se neřeší (demo se
            # nenabízí). Hlídá se jen, že obchod ještě žije: adresa z katalogu
            # u webu, který už neodpovídá, bývá zrušený obchod.
            category = "eshop"
            if website and not _is_facebook_url(website):
                print(f"  🌐 Web: {website}")
                if osm_email and not check_website(website):
                    print(f"  ❌ Web nereaguje – obchod nejspíš skončil, přeskakuji\n")
                    continue
                # 6. 12. 2026: zastaralý obchod dostane místo asistenta nabídku
                # nového e-shopu (kampaň eshop-web, zapíná ESHOP_WEB_ENABLED).
                if os.environ.get("ESHOP_WEB_ENABLED", "").strip().lower() == "true":
                    _stav = ohodnot_eshop(website)
                    if _stav.get("chyba"):
                        print(f"    ℹ️  Stav obchodu se nepodařilo zjistit ({_stav['chyba']})")
                    elif _stav.get("moderni"):
                        print(f"    ✅ Moderní platforma ({_stav['moderni']})")
                    else:
                        eshop_duvody = _stav.get("duvody") or {}
                        print(f"    🔎 Nedostatky obchodu: {eshop_duvody or 'žádné'}")
        elif website and not _is_facebook_url(website):
            print(f"  🌐 Web: {website}")
            alive = email_scraped_from_website or check_website(website)
            if alive:
                quality_score, category, reasons = assess_website(website)
                for r in reasons:
                    print(f"    {r}")
                if category == "zavreno":
                    print(f"  ⛔ Web hlásí ukončený provoz – přeskakuji\n")
                    continue
            else:
                # Web je v OSM ale nereaguje → přeskočíme, NECHCEME poslat
                # email "nemáte web" podnikům, kteří web mají (jen je dočasně down)
                print(f"  ❌ Web nereaguje – přeskakuji (neposíláme špatný email)\n")
                continue
        else:
            # Web v OSM není (nebo je to jen Facebook) → zkusíme email doménu
            _FREE_DOMAINS = {
                "gmail.com", "googlemail.com", "seznam.cz", "email.cz", "centrum.cz",
                "volny.cz", "post.cz", "atlas.cz", "yahoo.com", "yahoo.co.uk",
                "hotmail.com", "hotmail.cz", "outlook.com", "live.com", "icloud.com",
                "me.com", "tiscali.cz", "quick.cz", "azet.cz",
                # slovenské freemaily (v české větvi je .sk vyřazené už dřív jako zahraniční)
                "azet.sk", "zoznam.sk", "centrum.sk", "post.sk", "pobox.sk", "atlas.sk",
            }
            if market == "fr":
                from katalog_fr import FR_FREEMAILY
                _FREE_DOMAINS = _FREE_DOMAINS | FR_FREEMAILY
            if market == "se":
                from mesta_se import SE_FREEMAILY
                _FREE_DOMAINS = _FREE_DOMAINS | SE_FREEMAILY
            if market == "fi":
                from mesta_fi import FI_FREEMAILY
                _FREE_DOMAINS = _FREE_DOMAINS | FI_FREEMAILY
            email_domain_check = email.split("@")[1].lower() if "@" in email else ""
            if email_domain_check and email_domain_check not in _FREE_DOMAINS:
                # Custom doména → velká šance, že doménové jméno = jejich web
                candidate = f"https://{email_domain_check}"
                candidate_www = f"https://www.{email_domain_check}"
                found_via_domain = None
                for candidate_url in [candidate, candidate_www]:
                    if check_website(candidate_url):
                        found_via_domain = candidate_url
                        break
                if found_via_domain:
                    print(f"  🌐 Web nalezen přes email doménu: {found_via_domain}")
                    website = found_via_domain
                    quality_score, category, reasons = assess_website(website)
                    for r in reasons:
                        print(f"    {r}")
                    if category == "zavreno":
                        print(f"  ⛔ Web hlásí ukončený provoz – přeskakuji\n")
                        continue
                else:
                    # Custom doména nereaguje → web je nefunkční nebo expirovaný
                    # Perfektní lead: posíláme jim demo jako "bez_webu"
                    print(f"  🚫 Bez webu / nefunkční web ({email_domain_check})")
                    category = "bez_webu"
            else:
                # Volná emailová služba (gmail atd.) a web není v OSM.
                # 24. 9. 2026: OSM data jsou děravá — spousta podniků web MÁ,
                # jen ho v OSM nemá vyplněný. "Nemáte web" u podniku s webem
                # spolehlivě naštve (Dvorek, KytiMiti…), proto web nejdřív
                # aktivně dohledáme (FB odkaz → DuckDuckGo → katalogy).
                nalezeny, _stav_webu = discover_website_detail(
                    name, city_real or city,
                    website if (website and _is_facebook_url(website)) else "", phone,
                    **({"market": market} if market != "cz" else {}))
                if _stav_webu == "nejiste":
                    # Web se stejným názvem, ale bez jejich města i telefonu: nevíme,
                    # jestli je jejich. Nepsat ani „váš web je zastaralý", ani „nemáte web".
                    print(f"  ❔ Nejistý web ({nalezeny}) – název sedí, město ani telefon ne – přeskakuji\n")
                    continue
                if nalezeny:
                    print(f"  🔎 Web dohledán mimo OSM: {nalezeny}")
                    website = nalezeny
                    quality_score, category, reasons = assess_website(website)
                    for r in reasons:
                        print(f"    {r}")
                    if category == "zavreno":
                        print(f"  ⛔ Web hlásí ukončený provoz – přeskakuji\n")
                        continue
                else:
                    print(f"  🚫 Bez webu (free email doména, dohledání bez výsledku)")
                    category = "bez_webu"

        slug = slugify(name) if market == "cz" else slugify_sk(name)

        row = {
            "name": name,
            "address": address,
            "phone": phone,
            "email": email,
            "website": website,
            "rating": rating,
            "reviews_count": reviews_count,
            "pagespeed": quality_score,
            "category": category,
            "reasons": reasons,
            "slug": slug,
            "city": city,
            "city_real": city_real,
            "lat": lat,
            "lon": lon,
            "price_level": price_level,
            "opening_hours": opening_hours,
            "demo_path": "",
            "industry": industry,
        }
        if market in ("fr", "se", "fi"):
            row["contact_source"] = contact_source

        # 4. Která kampaň (kampan.py):
        #    web      = špatný/žádný web → demo + draft (všechny obory kromě eshopu)
        #    asistent = ubytování s webem v pořádku, a každý e-shop → jen draft
        #    ""       = web je v pořádku a obor asistenta nemá → přeskočit
        _campaign = vyber_kampan(industry, category, email)
        if (_campaign == "asistent" and industry == "eshop"
                and kampan_eshopu(eshop_duvody, povoleno=True) == ESHOP_WEB_VARIANTA):
            print(f"  🛒 Kampaň: eshop-web (nabídka nového e-shopu, bez dema)")
            _ed = {}
            try:
                _ed = generate_eshop_web_email(row, eshop_duvody)
                create_draft(to_email=email, subject=_ed["subject"], body_plain=_ed["body"], body_html=_ed["html_body"])
                print(f"  📨 Gmail draft (eshop-web) vytvořen")
            except Exception as e:
                print(f"  ⚠️  Draft (eshop-web) selhal: {e}")
            from datetime import datetime as _dt, timedelta as _td
            _fud = (_dt.now() + _td(days=5)).strftime("%Y-%m-%d")
            if sheet:
                add_restaurant(sheet, {**row, "demo_url": "", "ab_variant": ESHOP_WEB_VARIANTA, "industry": industry, "follow_up_due": _fud})
            sheet_emails.add(email.lower()); sheet_names.add(name.lower())
            demos_done += 1
            row["draft_done"] = True
            results.append(row)
            print(f"  🎯 Hotovo: {demos_done}/{target}\n")
            continue
        if _campaign == "asistent" and not asistent_zapnut():
            print("  ⏭️  Kampaň asistent je vypnutá — přeskakuji")
            continue
        if _campaign == "asistent":
            print(f"  🤖 Kampaň: asistent (e-mailový asistent, bez dema)")
            _ed = {}
            try:
                _ed = generate_assistant_email(row, city=city_real)
                create_draft(to_email=email, subject=_ed["subject"], body_plain=_ed["body"], body_html=_ed["html_body"])
                print(f"  📨 Gmail draft (asistent, varianta {_ed.get('ab_variant')}) vytvořen")
            except Exception as e:
                print(f"  ⚠️  Draft (asistent) selhal: {e}")
            from datetime import datetime as _dt, timedelta as _td
            _fud = (_dt.now() + _td(days=5)).strftime("%Y-%m-%d")
            if sheet:
                add_restaurant(sheet, {**row, "demo_url": "", "ab_variant": _ed.get("ab_variant") or varianta_asistenta(industry) or "asistent", "industry": industry, "follow_up_due": _fud})
            sheet_emails.add(email.lower()); sheet_names.add(name.lower())
            demos_done += 1
            # Draft bez dema: run_all_cities podle toho počítá strop --max-total.
            row["draft_done"] = True
            results.append(row)
            print(f"  🎯 Hotovo: {demos_done}/{target}\n")
            continue

        if _campaign == "web":
            print(f"  📸 Kopíruji stock fotky...")
            demo_photos_dir = os.path.join(demos_dir, slug, "photos")
            local_photos = copy_stock_photos(industry, demo_photos_dir, max_photos=5)

            print(f"  🎨 Generuji demo stránku...")
            row["local_photos"] = local_photos
            demo_path = save_demo(row, demos_dir)
            row["demo_path"] = demo_path
            demo_url = f"{pages_base}/{slug}/"
            print(f"  ✅ Demo: {demo_path}")

            # Commitni demo hned, ale PUSHUJ JEN DÁVKOVĚ.
            # ⚠️ GitHub Pages má limit ~10 buildů/hod – push po každém demu
            # limit překročí a buildy začnou selhávat ("Page build failed"),
            # takže odkazy zůstanou 404. Push řeší _maybe_push() níže.
            try:
                subprocess.run(["git", "-C", demos_dir, "add", slug], check=True, capture_output=True)
                subprocess.run(["git", "-C", demos_dir, "commit", "-m", f"Demo: {slug}"], check=True, capture_output=True)
            except subprocess.CalledProcessError as e:
                print(f"  ⚠️  Commit dema selhal: {e}")
            _maybe_push(demos_dir)

            # Gmail draft
            ab_variant = ""
            try:
                email_data = generate_ai_email(row, demo_url=demo_url, city=city_real)
                ab_variant = email_data.get("ab_variant", "")
                # A/B test ŠABLON (masáže, od 14. 9. 2026): do sloupce jde
                # varianta šablony (klasik/retro/ultra) místo písmene předmětu.
                # Test předmětů má vítěze (A: 4,1 % ▲, report 1. 9.), takže
                # jednu dimenzi zafixujeme a sloupec uvolníme pro druhou —
                # jinak by 3×3 kombinace rozdrobily vzorek na nic.
                if row.get("sablona_varianta"):
                    ab_variant = row["sablona_varianta"]
                create_draft(
                    to_email=email,
                    subject=email_data["subject"],
                    body_plain=email_data["body"],
                    body_html=email_data["html_body"],
                    **({"market": market} if market != "cz" else {}),
                )
                print(f"  📨 Gmail draft vytvořen (varianta: {ab_variant})")
            except Exception as e:
                print(f"  ⚠️  Draft se nepodařilo vytvořit: {e}")

            # Google Sheet – follow_up_due = 5 dní od teď
            from datetime import datetime, timedelta
            follow_up_due = (datetime.now() + timedelta(days=5)).strftime("%Y-%m-%d")
            if sheet:
                add_restaurant(sheet, {**row, "demo_url": demo_url, "ab_variant": ab_variant, "industry": industry, "follow_up_due": follow_up_due})
            # Aktualizuj in-memory cache
            sheet_emails.add(email.lower())
            sheet_names.add(name.lower())

            demos_done += 1
            print(f"  🎯 Hotovo: {demos_done}/{target}\n")

        else:
            print(f"  ✓ Web je OK – přeskakuji\n")

        results.append(row)

    # Souhrn
    print(f"\n{'='*50}")
    if demos_done >= target:
        print(f"✅ Hotovo! Vygenerováno {demos_done} demo+draft.")
    else:
        print(f"⚠️  Dosaženo konce výsledků. Hotovo {demos_done}/{target} demo+draft.")
        print(f"   (Zkus jiné město nebo větší oblast.)")

    print(f"\n📊 Prověřeno celkem: {checked} restaurací")
    print(f"🎨 Demos+drafty:     {demos_done}")
    print(f"📁 Demo stránky:     {DEMOS_DIR}")

    # Ulož CSV
    fieldnames = ["name", "address", "phone", "email", "website", "rating",
                  "reviews_count", "pagespeed", "category", "slug", "demo_path"]
    with open(CSV_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in results:
            writer.writerow({k: r.get(k, "") for k in fieldnames})

    # Auto push na GitHub Pages.
    # Každé demo se commituje hned po vygenerování (viz výše), takže tady už
    # obvykle není co commitovat – dřívější `commit --check=True` proto po každém
    # městě vypsal "GitHub push selhal", ačkoli šlo jen o "nothing to commit".
    # 5. 8. 2026 takových falešných hlášek bylo 15 na běh a schovaly se v nich
    # tři skutečné 403 z pushe pozice. Commitujeme proto jen zbytky a push
    # necháme na dávkovači, který hlídá limit buildů GitHub Pages.
    if demos_done > 0 and not bez_dema:
        print(f"\n🚀 Nahrávám dema na GitHub Pages...")
        subprocess.run(["git", "-C", demos_dir, "add", "."], check=False)
        zbytky = subprocess.run(["git", "-C", demos_dir, "diff", "--cached", "--quiet"])
        if zbytky.returncode != 0:
            subprocess.run(["git", "-C", demos_dir, "commit",
                            "-m", f"Nová dema: {city} ({demos_done} {ind_name})"],
                           check=False, capture_output=True)
        _maybe_push(demos_dir)

    return results


if __name__ == "__main__":
    _industries_list = ", ".join(list_industries())
    parser = argparse.ArgumentParser(description="Business outreach pipeline")
    parser.add_argument("city", nargs="?", default="Praha",
                        help="Město (default: Praha)")
    parser.add_argument("target", nargs="?", type=int, default=5,
                        help="Počet hotových demo+draft (default: 5)")
    parser.add_argument("--cities", type=str, default="",
                        help="Čárkou oddělený seznam měst, např. Praha,Brno,Ostrava")
    parser.add_argument("--target", dest="target_flag", type=int, default=None,
                        help="Počet hotových demo+draft na město (override positional)")
    parser.add_argument("--industry", type=str, default="restaurace",
                        help=f"Odvětví (default: restaurace). Možnosti: {_industries_list}")
    args = parser.parse_args()

    target = args.target_flag if args.target_flag is not None else args.target
    industry = args.industry
    used_domains: set = set()

    if args.cities:
        cities = [c.strip() for c in args.cities.split(",") if c.strip()]
        for c in cities:
            process_restaurants(city=c, target=target, used_domains=used_domains, industry=industry)
    else:
        process_restaurants(city=args.city, target=target, used_domains=used_domains, industry=industry)
