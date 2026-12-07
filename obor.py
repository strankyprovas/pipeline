"""Kontrola, že nalezená firma do cíleného oboru opravdu patří.

Vyhledávání v katalogu je fulltextové, takže u malých měst doplní výsledky
čímkoli, co má dotaz někde v popisu. Do penzionového běhu se tak dostalo
truhlářství a kovářství, mezi logopedy poradenská s.r.o. a ORL ordinace,
mezi fyzioterapeuty neurolog. Mail „děláme weby pro logopedy“ poslaný firmě
z jiného oboru nemá šanci na odpověď a kazí pověst odesílací domény.

Použití:
    from obor import nesedi_obor
    duvod = nesedi_obor("penzion", "Lubomír Roman - Truhlářství")
    if duvod: přeskočit

Pravidla jsou záměrně opatrná: živnostník uvedený jen jménem projde vždy.
Vyřazuje se jen to, co je podle názvu zjevně jiný obor.
"""
import re
import unicodedata


def _norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


# Řemeslo/obor → kmeny slov, podle kterých se pozná v názvu (bez diakritiky).
# Kmeny jsou volené tak, aby nechytaly příjmení (Kovář, Truhlář, Malíř).
OBORY_SLOVA = {
    "masaze":       ("masaz", "maser", "massage", "wellness", "relax"),
    "fyzioterapie": ("fyzio", "rehabilit", "reha", "physio", "terapie", "terapeut"),
    "psycholog":    ("psycholog", "psychoterap", "terapie", "terapeut", "poradna", "kouc"),
    "logoped":      ("logoped",),
    # Slovensko: kmeny psychologa platí i tam (psycholog, psychoterap, terapeut,
    # poradna = poradňa); navíc jen slovenský tvar „terapia“. Je záměrně
    # v SLABA, takže u českých oborů nikdy nikoho nevyřadí.
    "psycholog_sk": ("terapia",),
    "zubni":        ("zubni", "stomatolog", "dent", "zubar", "dentaln", "hygien"),
    "kvetinarstvi": ("kvetin", "kvety", "floris", "zahradnictvi", "flower", "vazarna"),
    "pekarna":      ("pekar", "pecivo", "cukrar"),
    "kavarna":      ("kavarn", "cafe", "caffe", "kava", "coffee", "espresso", "bistro", "cukrar"),
    "penzion":      ("penzion", "pension", "ubytovani", "apartman", "chata", "chalupa",
                     "hotel", "hostel", "pokoje", "privat"),
    "restaurace":   ("restaurace", "restaurant", "hospoda", "hostinec", "pizzer", "jidelna"),
    "elektrikari":  ("elektr", "revize"),
    "kosmetika":    ("kosmeti", "pedikur", "manikur", "nehtov"),
    "kadernictvi":  ("kadernic", "holicstvi", "barber"),
    "veterinar":    ("veterin",),
    "autoservis":   ("autoservis", "pneuservis", "autoopravna", "autoskola", "autodoprava", "autodil"),
    # obory, které neoslovujeme vůbec, ale katalog je do výsledků přimíchává
    "remesla":      ("truhlarstvi", "kovarstvi", "zamecnictvi", "klempirstvi", "tesarstvi",
                     "pokryvac", "instalaterstvi", "malirstvi", "podlahar", "kamenictvi",
                     "stavebni", "stavebniny", "zelezarstvi"),
    "lekari":       ("neurolog", "ortoped", "gynekolog", "kardiolog", "dermatolog",
                     "otolaryngo", "urolog", "interna", "pediatr", "lekarna", "optika"),
    # 6. 12. 2026: Raw Gym dostal nabídku pro fyzioterapeuty, osobní trenér
    # pro maséry. Kdo má v názvu i „masáže“ nebo „fyzio“, projde dál.
    "fitness":      ("gym", "fitness", "posilovn", "crossfit", "osobni trener", "fitko"),
    "kancelar":     ("ucetnictvi", "ucetni", "reality", "realitni", "advokat", "notar",
                     "pojist", "danov"),
    "ostatni":      ("tattoo", "fotograf", "fotoatelier", "photo", "potraviny", "vecerka",
                     "vinoteka", "obecni urad", "mestsky urad"),
}

# Co se k cílenému oboru smí v názvu objevit, aniž by šlo o cizí firmu.
# Obor `eshop` tu záměrně není: e-shop prodává cokoli, takže podle oborových
# slov v názvu ho posoudit nejde. Šum u něj řeší kampan.velky_hrac()
# (velcí hráči, tržiště, agentury a výrobci e-shopů).
PRIBUZNE = {
    "masaze":       {"masaze", "fyzioterapie"},
    "fyzioterapie": {"fyzioterapie", "masaze"},
    "psycholog":    {"psycholog"},
    "logoped":      {"logoped"},
    "psycholog_sk": {"psycholog", "psycholog_sk"},
    # Slovenské tvary (masážny, kvetinárstvo, kvety) mají po odstranění
    # diakritiky stejné kmeny jako české, vlastní slova nepotřebují.
    "masaze_sk":       {"masaze", "fyzioterapie"},
    "kvetinarstvi_sk": {"kvetinarstvi"},
    "zubni":        {"zubni"},
    "kvetinarstvi": {"kvetinarstvi"},
    "pekarna":      {"pekarna", "kavarna"},
    "kavarna":      {"kavarna", "pekarna", "restaurace"},
    "penzion":      {"penzion", "restaurace"},
    "restaurace":   {"restaurace", "kavarna", "penzion"},
    "elektrikari":  {"elektrikari"},
    "kosmetika":    {"kosmetika", "kadernictvi", "masaze"},
    "kadernictvi":  {"kadernictvi", "kosmetika"},
    "veterinar":    {"veterinar"},
    "autoservis":   {"autoservis"},
}

# Obecná slova: jako doklad vlastního oboru stačí, ale cizí obor z nich
# poznat nejde („Terapie Renée“ může být fyzioterapie stejně jako psychoterapie).
SLABA = {"terapia", "terapie", "terapeut", "poradna", "kouc", "relax", "wellness", "reha",
         "revize", "kava", "chata", "chalupa", "privat", "pokoje", "dent", "bistro"}

# Obory, kde podniká člověk pod svým jménem. Firma (s.r.o., a.s.) bez jediného
# oborového slova v názvu ani v adrese webu tam skoro vždy patří jinam.
OSOBNI_PRAXE = {"logoped", "psycholog", "psycholog_sk", "fyzioterapie", "zubni"}
_FIRMA = re.compile(r"\b(s r o|sro|spol s r o|a s|corporation|group|holding)\b")
# U lékařských oborů je titul sám o sobě dostatečný signál.
_TITUL_LEKAR = re.compile(r"\b(mudr|mddr)\b")


def _ma(text: str, kmeny) -> str:
    for k in kmeny:
        if re.search(r"\b" + re.escape(k), text):
            return k
    return ""


def nesedi_obor(industry: str, nazev: str, web: str = "") -> str:
    """Vrátí důvod, proč firma do oboru nepatří, nebo prázdný řetězec."""
    povolene = PRIBUZNE.get(industry)
    if not povolene:
        return ""
    n = _norm(nazev)
    w = _norm(re.sub(r"^https?://(www\.)?", "", (web or "").lower()).split("/")[0])

    vlastni = ""
    for obor in povolene:
        vlastni = _ma(n, OBORY_SLOVA[obor]) or _ma(w, OBORY_SLOVA[obor])
        if vlastni:
            break
    if vlastni:
        return ""

    for obor, kmeny in OBORY_SLOVA.items():
        if obor in povolene:
            continue
        hit = _ma(n, [k for k in kmeny if k not in SLABA])
        if hit:
            return f"název ukazuje na jiný obor ({hit})"

    if industry in OSOBNI_PRAXE and _FIRMA.search(n):
        if industry == "zubni" and _TITUL_LEKAR.search(n):
            return ""
        return "firma bez oborového slova v názvu i webu"
    return ""
