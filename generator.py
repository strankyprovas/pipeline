"""
Generátor demo stránek – používá master šablonu z template/index.html
"""
import os
import random
from urllib.parse import quote_plus
from industries import get_industry, market_of

# Skloňování měst do lokálu (pro "v [město]" ve větě)
CITY_LOCATIVE = {
    "Praha":              "Praze",
    "Brno":               "Brně",
    "Ostrava":            "Ostravě",
    "Plzeň":              "Plzni",
    "Liberec":            "Liberci",
    "Olomouc":            "Olomouci",
    "České Budějovice":   "Českých Budějovicích",
    "Hradec Králové":     "Hradci Králové",
    "Pardubice":          "Pardubicích",
    "Zlín":               "Zlíně",
    "Kladno":             "Kladně",
    "Most":               "Mostě",
}

TEMPLATE_DIR = os.path.join(os.path.dirname(__file__), "template")
TEMPLATE_PATH = os.path.join(TEMPLATE_DIR, "index.html")

# Mapování odvětví → HTML šablona
INDUSTRY_TEMPLATES = {
    "restaurace":   "index.html",
    "kavarna":      "kavarna.html",
    "pekarna":      "pekarna.html",
    "kvetinarstvi": "kvetinarstvi.html",
    "penzion":      "penzion.html",
    "kadernictvi":  "kadernictvi.html",
    "zubni":        "zubni.html",
    "kosmetika":    "kosmetika.html",
    "autoservis":   "autoservis.html",
    "masaze":       "masaze.html",
    "psycholog":    "psycholog.html",
    # 24. 9. 2026: fyzioterapie — pribuzny obor masazi (odezva 1,1 %).
    # 14. 12. 2026: vlastni sablona. Do te doby jela na masaze.html a
    # fyzioterapeut v ukazce videl lavove kameny a „zkusene maserky“
    # (stiznost Mon Fyzio). Vzhled je stejny, texty a cenik fyzioterapeuticke.
    "fyzioterapie": "fyzioterapie.html",
    # 1. 10. 2026: elektrikari — prvni remeslo na test (sablona odvozena z autoservisu).
    "elektrikari": "elektrikari.html",
    # 15. 10. 2026: nove obory — logoped/vyziva/kouc jedou na sablone psychologa,
    # veterinar na sablone zubni (ordinace).
    "logoped": "psycholog.html",
    "vyziva": "psycholog.html",
    "kouc": "psycholog.html",
    "veterinar": "zubni.html",
    # 4. 12. 2026: Slovensko — slovenský překlad šablony psychologa.
    "psycholog_sk": "psycholog_sk.html",
    # 7. 12. 2026: další slovenské obory (překlad masaze-retro a kvetinarstvi).
    "masaze_sk": "masaze_sk.html",
    "kvetinarstvi_sk": "kvetinarstvi_sk.html",
    # 12. 12. 2026: Francie — francouzské překlady (elektrikari, kvetinarstvi_sk, masaze_sk).
    "elektrikar_fr": "elektrikar_fr.html",
    "kvetinarstvi_fr": "kvetinarstvi_fr.html",
    "masaze_fr": "masaze_fr.html",
    # 14. 12. 2026: Švédsko — švédské překlady francouzských šablon.
    "elektrikar_se": "elektrikar_se.html",
    "kvetinarstvi_se": "kvetinarstvi_se.html",
    "masaze_se": "masaze_se.html",
    # 15. 12. 2026: Finsko — finské překlady švédských šablon.
    "elektrikar_fi": "elektrikar_fi.html",
    "kvetinarstvi_fi": "kvetinarstvi_fi.html",
    "masaze_fi": "masaze_fi.html",
}

# A/B test šablon pro masáže (14. 9. 2026). Tři varianty; kterou kontakt
# dostane, určuje otisk jeho e-mailu — deterministicky, takže opakovaný běh
# vygeneruje stejnému podniku stejnou variantu a nevznikne mišmaš.
# Varianta se propisuje do Sheetu (sloupec „AB Varianta"), viz ai_email.py.
AB_TEMPLATES = {
    # 24. 11. 2026: A/B test masáží UKONČEN — vítěz "retro" (2,2 % vs klasik
    # 0,9 %, ultra 1,6 % na malém vzorku; report 1. 11.). Jede jen retro,
    # název varianty se dál zapisuje kvůli kontinuitě měření.
    "masaze": [
        ("retro",  "masaze-retro.html"),
    ],
    # 18. 9. 2026: květinářství — obor s nejvyšší odezvou (2,0 %), druhá
    # varianta „botanická retro" (papír/lahvová/bordó, Cormorant).
    "kvetinarstvi": [
        ("klasik", "kvetinarstvi.html"),
        ("retro",  "kvetinarstvi-retro.html"),
    ],
}


def pick_ab_template(industry: str, seed: str):
    """Vrátí (nazev_varianty, soubor) pro obory v A/B testu, jinak None."""
    varianty = AB_TEMPLATES.get(industry)
    if not varianty:
        return None
    import hashlib
    i = int(hashlib.md5((seed or "").lower().encode("utf-8")).hexdigest(), 16) % len(varianty)
    return varianty[i]


def get_template_path(industry: str, seed: str = ""):
    ab = pick_ab_template(industry, seed)
    if ab:
        nazev, filename = ab
        path = os.path.join(TEMPLATE_DIR, filename)
        if os.path.exists(path):
            return path, nazev
        # šablona varianty chybí → spadnout na základní, ať se výroba nezastaví
    filename = INDUSTRY_TEMPLATES.get(industry, "index.html")
    path = os.path.join(TEMPLATE_DIR, filename)
    # Fallback na restauraci pokud šablona ještě neexistuje
    if not os.path.exists(path):
        path = TEMPLATE_PATH
    return path, ""

TAGLINES = [
    "Kde každé jídlo vypráví příběh",
    "Chutě, které nezapomenete",
    "Poctivá kuchyně, přátelská atmosféra",
    "Tradiční kuchyně s moderním šmrncem",
    "Vítejte u nás – jako doma",
    "Kde se snoubí chuť a atmosféra",
    "Gastronomie s duší",
    "Vaše oblíbené místo u stolu",
]

SUBTITLES = [
    "Přijďte ochutnat autentické chutě připravené s láskou a čerstvými surovinami.",
    "Čerstvé suroviny od lokálních farmářů, recepty plné vášně a péče.",
    "Každý pokrm je výsledkem let zkušeností a lásky ke gastronomii.",
    "Nabízíme víc než jen jídlo – nabízíme zážitek, na který se nezapomíná.",
]

ABOUT_TEXTS = [
    "Jsme rodinný podnik s vášní pro dobré jídlo a pohostinnost. Každý den připravujeme čerstvá jídla z lokálních surovin a věříme, že dobrý oběd nebo večeře je víc než jen jídlo – je to zážitek, který spojuje lidi.",
    "Naše restaurace vznikla z lásky k poctivé kuchyni. Používáme suroviny od lokálních farmářů a každý recept je výsledkem let zkušeností. Přijďte ochutnat, co to opravdu znamená dobré jídlo.",
    "V naší kuchyni se snoubí tradice s moderním přístupem. Každý pokrm připravujeme s maximální péčí a důrazem na kvalitu surovin. Těšíme se na vás u nás!",
    "Věříme, že nejlepší restaurace je ta, do které se hosté rádi vracejí. Proto se soustředíme na čerstvost, chuť a přátelskou atmosféru, která vás provází od vstupu až po odchod.",
]

ABOUT_SHORT = [
    "Poctivá kuchyně s důrazem na čerstvé suroviny a přátelskou atmosféru.",
    "Rodinná restaurace s láskou k dobrému jídlu.",
    "Moderní kuchyně s tradicí a duší.",
]


def generate_demo(restaurant_data, template_path=None):
    """
    Načte šablonu dle odvětví a dosadí data podniku.
    Vrátí hotový HTML string.
    """
    if template_path is None:
        industry = restaurant_data.get("industry", "restaurace")
        template_path, ab_sablona = get_template_path(
            industry, restaurant_data.get("email", "") or restaurant_data.get("name", ""))
        # název varianty si odnáší volající přes restaurant_data
        restaurant_data["sablona_varianta"] = ab_sablona
    with open(template_path, "r", encoding="utf-8") as f:
        html = f.read()

    name        = restaurant_data.get("name", "Restaurace")
    address     = restaurant_data.get("address", "")
    phone       = restaurant_data.get("phone", "")
    email       = restaurant_data.get("email", "")
    rating      = restaurant_data.get("rating", 4.5)
    reviews     = restaurant_data.get("reviews_count", 0)
    local_photos = restaurant_data.get("local_photos", [])
    city        = restaurant_data.get("city_real", restaurant_data.get("city", "Praha"))
    city_loc    = CITY_LOCATIVE.get(city, city)  # lokál pro "v [město]"

    # Zkrácená adresa (bez PSČ a státu)
    address_short = address.split(",")[0] if address else ""

    # Zkrácený název pro navbar (max 3 slova)
    name_words = name.split()
    short_name = " ".join(name_words[:3]) if len(name_words) > 3 else name

    # Foto soubory (relativní cesty od index.html)
    photo_files = [os.path.basename(p) for p in local_photos]
    photo1 = photo_files[0] if len(photo_files) > 0 else "photo_1.jpg"
    photo2 = photo_files[1] if len(photo_files) > 1 else photo1
    photo3 = photo_files[2] if len(photo_files) > 2 else photo1
    photo4 = photo_files[3] if len(photo_files) > 3 else photo2
    photo5 = photo_files[4] if len(photo_files) > 4 else photo3

    # JS pole fotek pro marquee galerii (sdílená složka stock_photos v root repa)
    gallery_js = ",".join([f"'../stock_photos/{p}'" for p in photo_files]) if photo_files else "''"

    # Generativní texty – dle odvětví nebo fallback na restaurační texty
    industry_key = restaurant_data.get("industry", "restaurace")
    ind = get_industry(industry_key)
    tagline      = random.choice(ind.get("taglines", TAGLINES))
    subtitle     = random.choice(ind.get("subtitles", SUBTITLES))
    about        = random.choice(ind.get("about_texts", ABOUT_TEXTS))
    about_short  = random.choice(ind.get("about_short", ABOUT_SHORT))

    # Google Maps embed – zdarma, bez API klíče
    lat = restaurant_data.get("lat", 0.0)
    lon = restaurant_data.get("lon", 0.0)
    if lat and lon:
        maps_embed = f"https://maps.google.com/maps?q={lat},{lon}&output=embed"
    else:
        maps_embed = f"https://maps.google.com/maps?q={quote_plus(address)}&output=embed"

    _trh = market_of(industry_key)
    _sk = _trh == "sk"
    # Zástupné údaje, když podnik telefon/e-mail nemá (podle trhu).
    if _trh == "fr":
        _tel_vychozi, _mail_vychozi = "01 23 45 67 89", "contact@votre-site.fr"
    elif _trh == "se":
        _tel_vychozi, _mail_vychozi = "070-123 45 67", "info@dinhemsida.se"
    elif _trh == "fi":
        _tel_vychozi, _mail_vychozi = "040 123 4567", "info@yrityksesi.fi"
    elif _sk:
        _tel_vychozi = "+421 900 000 000"
        _mail_vychozi = "info@vasaprax.sk" if industry_key == "psycholog_sk" else "info@vasweb.sk"
    else:
        _tel_vychozi, _mail_vychozi = "+420 000 000 000", "info@restaurace.cz"

    # POZOR: delší/konkrétnější klíče musí být před kratšími (ABOUT_SHORT před ABOUT atd.)
    replacements = [
        ("RESTAURANT_SHORT_NAME",    short_name),
        ("RESTAURANT_ADDRESS_SHORT", address_short),
        ("RESTAURANT_ADDRESS",       address),
        ("RESTAURANT_ABOUT_SHORT",   about_short),
        ("RESTAURANT_ABOUT",         about),
        ("RESTAURANT_CITY_LOC",      city_loc),
        ("RESTAURANT_CITY",          city),
        ("RESTAURANT_NAME",          name),
        ("RESTAURANT_TAGLINE",       tagline),
        ("RESTAURANT_SUBTITLE",      subtitle),
        ("RESTAURANT_PHONE",         phone or _tel_vychozi),
        ("RESTAURANT_EMAIL",         email or _mail_vychozi),
        ("RESTAURANT_RATING",        str(rating)),
        ("RESTAURANT_REVIEWS",       str(int(reviews))),
        ("PHOTO_1",                  photo1),
        ("PHOTO_2",                  photo2),
        ("PHOTO_3",                  photo3),
        ("PHOTO_4",                  photo4),
        ("PHOTO_5",                  photo5),
        ("GALLERY_PHOTOS_JS",        gallery_js),
        ("GOOGLE_MAPS_EMBED",        maps_embed),
        ("SPECIAL_IMAGE",            f"../stock_photos/{photo_files[2]}" if len(photo_files) > 2 else f"../stock_photos/{photo1}"),
    ]

    for placeholder, value in replacements:
        html = html.replace(placeholder, value)

    return html


def pridej_beacon(html: str, slug: str) -> str:
    """Vloží před </body> neviditelný beacon návštěv (1.10.2026).

    Zapisuje do strankyprovas.cz/track/visits.log — kdo si demo otevřel,
    je teplý lead a call list ho řadí nahoru. Roboti se na serveru filtrují.
    """
    if "track/d.php" in html:
        return html
    beacon = ('<img src="https://strankyprovas.cz/track/d.php?s=%s" alt="" '
              'width="1" height="1" style="position:absolute;opacity:0" aria-hidden="true">'
              % slug)
    if "</body>" in html:
        return html.replace("</body>", beacon + "\n</body>", 1)
    return html + beacon


def save_demo(restaurant_data, demos_dir):
    """Vygeneruje demo stránku a uloží ji do demos_dir/[slug]/index.html"""
    slug = restaurant_data.get("slug", "restaurace")
    demo_dir = os.path.join(demos_dir, slug)
    os.makedirs(demo_dir, exist_ok=True)

    html = generate_demo(restaurant_data)
    # Francie: beacon návštěv se do ukázek NEVKLÁDÁ. Zapisuje, který podnik si
    # ukázku otevřel, a to je sledování, ke kterému francouzská pravidla (CNIL)
    # chtějí souhlas. Navíc by se stejně nevyužil: připomínky podle návštěv
    # (visit_followup.py) jsou jen česky.
    # Švédsko a Finsko stejně: bez beaconu (sledování bez souhlasu nechceme ani tam).
    if market_of(restaurant_data.get("industry", "")) not in ("fr", "se", "fi"):
        html = pridej_beacon(html, slug)
    index_path = os.path.join(demo_dir, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html)

    return index_path
