"""Která kampaň komu: web (ukázka webu + mail) nebo asistent (e-mailový asistent).

Stav od 4. 12. 2026 (dřív se všechny české obory dělily 50/50 podle e-mailu):

  * asistent jde JEN dvěma cílovkám, kterým chodí hodně opakovaných dotazů:
      - ubytování (obor `penzion`), ale jen podnikům, které mají web v pořádku
        (ty se dřív přeskakovaly); penzion bez webu / se špatným webem dostává
        dál ukázku webu jako před rozdělením,
      - malé e-shopy (obor `eshop`): vždy asistent, demo se nikdy nevyrábí
        a kvalita webu se neřeší (e-shop web z podstaty má);
  * všechny ostatní české obory mají zase 100 % kampaň „web“;
  * slovenské obory (`*_sk`) mají vždy jen „web“, asistent slovensky neexistuje.

25. 12. 2026: kampaň „asistent“ VYPNUTA (991 mailů, 2 odpovědi = 0,2 %, weby
mají 2 %). Zapnout zpět jde proměnnou ASISTENT_ENABLED=true. Bez ní nevzniká
ani neodchází žádný nový mail ani připomínka asistenta. E-shopy (obor `eshop`)
navíc vypíná repo proměnná ESHOP_ENABLED.

Modul je záměrně bez závislostí (žádná síť, Gmail ani Sheet), aby šel testovat.
"""
import os
import re
import unicodedata

from industries import market_of

# obor → varianta asistentského mailu (zapisuje se do sloupce „AB Varianta“)
ASISTENT_VARIANTY = {
    "penzion": "asistent-ubyt",
    "eshop": "asistent-eshop",
}

# Obory, které mají JEN asistenta: žádné demo, žádný demo repozitář.
JEN_ASISTENT = frozenset({"eshop"})

# 6. 12. 2026: druhá kampaň pro e-shopy. Obchod se zastaralým webem (viz
# eshop_stav.py) nedostane asistenta, ale nabídku nového e-shopu na Shopify.
# Zapíná se proměnnou repozitáře ESHOP_WEB_ENABLED=true; bez ní jde všem
# e-shopům dál asistent.
ESHOP_WEB_VARIANTA = "eshop-web"


def kampan_eshopu(duvody: dict, moderni: str = "", povoleno: bool = False) -> str:
    """"eshop-web" pro zastaralý obchod (když je kampaň zapnutá), jinak "asistent"."""
    from eshop_stav import stoji_za_osloveni
    if povoleno and not moderni and stoji_za_osloveni(duvody or {}):
        return ESHOP_WEB_VARIANTA
    return "asistent"

SPATNE_WEBY = ("bez_webu", "spatny_web")


def asistent_zapnut() -> bool:
    return os.environ.get("ASISTENT_ENABLED", "").strip().lower() == "true"


def varianta_asistenta(industry: str) -> str:
    """'asistent-ubyt' / 'asistent-eshop', nebo "" když obor asistenta nemá."""
    if market_of(industry) != "cz":   # Slovensko, Francie, Švédsko i Finsko: asistent neexistuje
        return ""
    return ASISTENT_VARIANTY.get(str(industry or "").strip().lower(), "")


def jen_asistent(industry: str) -> bool:
    """True pro obor bez dem (asistent-only): nic se negeneruje ani nepushuje."""
    return str(industry or "").strip().lower() in JEN_ASISTENT


def vyber_kampan(industry: str, category: str, email: str = "") -> str:
    """Vrátí "web", "asistent", nebo "" (= neoslovovat, přeskočit).

    category je verdikt analýzy webu: bez_webu / spatny_web / ok_web / zavreno.
    `email` už výběr neovlivňuje (dřívější 50/50 dělení podle md5 e-mailu je
    zrušené); parametr zůstává, aby šlo dělení případně vrátit beze změny volání.
    """
    category = str(category or "").strip().lower()
    if category == "zavreno":
        return ""
    if jen_asistent(industry) and market_of(industry) == "cz":
        return "asistent"
    if category in SPATNE_WEBY:
        return "web"
    # Web je v pořádku: jen ubytování dostane asistenta, ostatní se přeskakují.
    if asistent_zapnut() and varianta_asistenta(industry) and not jen_asistent(industry):
        return "asistent"
    return ""


# ── Velcí hráči a tržiště (obor eshop) ───────────────────────────────────────
# Asistent míří na malé obchody, kde poštu vyřizuje majitel. Řetězci nebo
# tržišti je nabídka k ničemu a mail skončí na infolince.
# Značky se porovnávají s celým slovem v názvu a s celým štítkem domény
# (alza.cz, m.alza.cz ano; „palzacek.cz“ ne).
VELCI_HRACI = frozenset({
    # elektronika a všeobecné obchody
    "alza", "mall", "datart", "czc", "electroworld", "euronics", "planeo", "mironet",
    "tsbohemia", "mobilpohotovost", "istyle", "kasa", "smarty", "exasoft", "xzone",
    # tržiště, srovnávače, bazary
    "heureka", "zbozi", "allegro", "amazon", "ebay", "aliexpress", "temu", "shein",
    "glami", "favi", "biano", "srovname", "hledejceny", "bazos", "sbazar", "aukro",
    "vinted", "hyperinzerce",
    # řetězce
    "kaufland", "lidl", "tesco", "billa", "makro", "ikea", "jysk", "xxxlutz", "moebelix",
    "sconto", "hornbach", "obi", "bauhaus", "baumax", "unihobby", "uni hobby",
    "mountfield", "decathlon", "sportisimo", "hervis", "intersport", "footshop", "ccc",
    "deichmann", "humanic", "pepco", "sinsay", "takko", "new yorker", "zalando",
    "aboutyou", "bonprix", "answear", "zoot", "astratex", "trenyrkarna", "dedoles",
    # drogerie, parfumerie, lékárny
    "dm", "rossmann", "notino", "douglas", "sephora", "vivantis", "drmax", "dr max",
    "benu", "pilulka",
    # potraviny s rozvozem
    "rohlik", "kosik", "wolt", "foodora", "damejidlo", "dame jidlo",
    # dům, knihy, hračky, zvířata, hudba
    "tescoma", "4home", "bonami", "siko", "martinus", "knihydobrovsky", "megaknihy",
    "kosmas", "pompo", "sparkys", "feedo", "zoohit", "zooplus", "superzoo", "muziker",
    "alensa", "lentiamo", "eyerim", "4camping",
    # další řetězce a velké značky, které vrátila živá zkouška Firmy.cz (4. 12. 2026)
    "sevt", "eta", "insportline", "rugvista", "primagas", "sportega", "tiens",
    # dopravci, operátoři a platformy pro e-shopy (nejsou obchod)
    "zasilkovna", "packeta", "ppl", "dpd", "gls", "ceska posta", "balikovna", "o2",
    "t mobile", "tmobile", "vodafone", "shoptet", "upgates", "webareal", "fastcentrik",
    "shopify", "eshop rychle",
})
# Značky, které jsou zároveň běžné slovo nebo jméno (Albert Novák, Jan Baťa,
# „Expert na kola“) — vyřazuje se jen podle DOMÉNY (albert.cz), ne podle názvu.
VELCI_JEN_DOMENA = frozenset({
    "albert", "penny", "globus", "bata", "okay", "expert", "action", "kik", "tedi",
    "hm", "zara", "reserved", "teta", "luxor", "dobrovsky", "dracik", "bambule",
    "husky", "hannah", "hudy", "kika", "asko", "dek", "ptacek", "nay", "queens",
    "apple", "samsung", "xiaomi", "lego", "tchibo", "nespresso", "fler", "etsy",
    "bolt", "kiwi", "sazka", "booking", "jrc",
})

# Právní a rozsahové znaky velké firmy v názvu.
_VELKA_FIRMA = re.compile(r"\b(a s|akciova spolecnost|group|holding|international|"
                          r"hypermarket|supermarket)\b")
# Co mezi e-shopy nepatří, i když to dotaz „internetový obchod“ vrací:
# ti, kdo e-shopy vyrábějí, hostují a propagují, a výdejny/dopravci.
_NENI_OBCHOD = re.compile(
    r"\b(tvorba|vyroba) (webu|www|web|eshopu|e shopu|internetovych)|"
    r"\b(webdesign|web design|webhosting|hosting|seo|ppc|marketing|reklamni agentura|"
    r"digitalni agentura|agency|agentura|software|softwar|soft|systems|solutions|"
    r"webovy vyvojar|vyvoj aplikaci|pronajem eshopu|webnode|"
    r"vydejni misto|vydejna|vydejni box|zasilkov|kuryr|logisti|fulfillment|"
    r"srovnavac|katalog firem|bazar|zastavarna|autobazar|realit)"
)


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


_VELCI_NORM = frozenset(_norm(v) for v in VELCI_HRACI)
_VELCI_JEDNOSLOVNI = frozenset(v for v in _VELCI_NORM if " " not in v)
_VELCI_VICESLOVNI = tuple(v for v in _VELCI_NORM if " " in v)
_FREEMAILY = frozenset({
    "gmail.com", "googlemail.com", "seznam.cz", "email.cz", "centrum.cz", "volny.cz",
    "post.cz", "atlas.cz", "yahoo.com", "hotmail.com", "outlook.com", "live.com",
    "icloud.com", "me.com", "tiscali.cz", "quick.cz", "azet.cz",
})


def _domena(adresa: str) -> str:
    """'https://www.alza.cz/x' i 'info@alza.cz' → 'alza.cz'."""
    a = (adresa or "").strip().lower()
    if "@" in a and "/" not in a:
        a = a.rsplit("@", 1)[1]
    a = re.sub(r"^[a-z]+://", "", a).split("/")[0].split("?")[0].split(":")[0]
    return a[4:] if a.startswith("www.") else a


def velky_hrac(nazev: str = "", email: str = "", web: str = "") -> str:
    """Důvod, proč firmu v oboru eshop neoslovit (velký hráč, tržiště, není
    obchod), nebo "" když je to malý obchod, který oslovit chceme."""
    n = _norm(nazev)
    slova = set(n.split())
    hit = next((v for v in _VELCI_JEDNOSLOVNI if v in slova), "")
    if not hit:
        hit = next((v for v in _VELCI_VICESLOVNI if re.search(r"\b" + re.escape(v) + r"\b", n)), "")
    if hit:
        return f"velký hráč / tržiště ({hit})"
    for adresa in (web, email):
        d = _domena(adresa)
        if not d or d in _FREEMAILY:
            continue
        stitky = d.split(".")[:-1]          # bez koncovky (.cz, .com)
        for st in stitky:
            kusy = set(re.split(r"[^a-z0-9]+", st)) | {st}
            hit = next((v for v in _VELCI_JEDNOSLOVNI if v in kusy), "")
            if not hit:
                hit = next((v for v in _VELCI_VICESLOVNI if v.replace(" ", "") == st
                            or v.replace(" ", "-") == st), "")
            if not hit and st in VELCI_JEN_DOMENA:
                hit = st
            if hit:
                return f"velký hráč / tržiště (doména {d})"
    m = _VELKA_FIRMA.search(n)
    if m:
        return f"velká firma podle názvu ({m.group(1)})"
    m = _NENI_OBCHOD.search(n)
    if m:
        return f"není obchod ({m.group(0).strip()})"
    return ""
