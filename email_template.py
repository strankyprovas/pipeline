"""
Nový long-form cold email template (styl Vegeranda).
Struktura: intro → problémy → řešení → přínosy → demo → CTA (cena se v mailu neuvádí)
"""
import random
import hashlib
try:
    from config import PIXEL_BASE_URL
except ImportError:
    PIXEL_BASE_URL = ""
from industries import get_industry, market_of


def _tracking_pixel_html(slug: str) -> str:
    if not PIXEL_BASE_URL or not slug:
        return ""
    return f'<img src="{PIXEL_BASE_URL}?slug={slug}" width="1" height="1" style="border:0;overflow:hidden" alt="">'


def _click_tracking_url(slug: str, demo_url: str) -> str:
    if not PIXEL_BASE_URL or not slug or not demo_url:
        return demo_url
    from urllib.parse import urlencode
    return f"{PIXEL_BASE_URL}?{urlencode({'slug': slug, 'redirect': demo_url})}"


from config import SENDER_NAME  # jediný zdroj pravdy
SENDER_COMPANY = "StránkyProVás"
SENDER_WEBSITE = "https://strankyprovas.cz"
from config import SENDER_EMAIL  # jediný zdroj pravdy

PORTFOLIO_BY_INDUSTRY = {
    # Jen reálné klientské domény – odkaz na strankyprovas.github.io/... vypadal
    # jako testovací a v cold mailu spíš ubližoval než pomáhal.
    "restaurace":   "piavarestaurace.cz a padthairestaurace.cz, aktuálně připravujeme web pro graselhaus.cz",
    "kavarna":      "piavarestaurace.cz (kavárna/bistro) a padthairestaurace.cz",
    "pekarna":      "dortycvikov.cz (cukrárna) a piavarestaurace.cz",
    "kvetinarstvi": "bylinarstvimedunka.cz a dortycvikov.cz",
    "penzion":      "penzionlada.cz a piavarestaurace.cz",
    "kadernictvi":  "bylinarstvimedunka.cz a dortycvikov.cz",
    "kosmetika":    "bylinarstvimedunka.cz a petrakovalska.cz",
    "autoservis":   "sekventcar.cz a sojkafinance.cz",
    "masaze":       "lymfanelle.cz a petrakovalska.cz",
    "fyzioterapie": "lymfanelle.cz a petrakovalska.cz",
    "elektrikari":  "sekventcar.cz a sojkafinance.cz",
    "zubni":        "proeste.cz a psychologiejurakova.cz",
    "psycholog":    "avis-terapie.cz, psychologiejurakova.cz a terapiepolacek.cz",
    "logoped":      "avis-terapie.cz a terapiepolacek.cz",
    "vyziva":       "bylinarstvimedunka.cz a petrakovalska.cz",
    "kouc":         "avis-terapie.cz a terapiepolacek.cz",
    "veterinar":    "proeste.cz a zubni-lipovec.cz",
}
# Fallback pro zpětnou kompatibilitu
PORTFOLIO = PORTFOLIO_BY_INDUSTRY["restaurace"]

# Věta s referencemi do těla mailu. U oborů se silnými živými klienty jmenujeme
# spokojené zákazníky konkrétně (schváleno 6. 9. 2026) — reference prodává líp
# než výčet domén. Ostatní obory mají obecnou větu s portfoliem.
REFERENCE_SENTENCE_BY_INDUSTRY = {
    "psycholog": (
        "Weby pro terapeuty jsou naše hlavní parketa — mezi naše spokojené klienty patří "
        "psychoterapeutka Iva Semíková (avis-terapie.cz), psycholožka Petra Juráková "
        "(psychologiejurakova.cz) a psychoterapeut Martin Poláček (terapiepolacek.cz). "
        "Všechny tři weby jsou živé, klidně se podívejte."
    ),
    "masaze": (
        "Mezi naše spokojené klienty patří třeba Lymfanelle — lymfodrenáže v Brně "
        "(lymfanelle.cz) — a Petra Kovalská, akupunktura a TCM v Ostravě (petrakovalska.cz)."
    ),
    "penzion": (
        "Čerstvě jsme spustili web Penzionu Lada (penzionlada.cz) a kompletní ukázku "
        "penzionu s pokoji, ceníkem i virtuálními prohlídkami najdete v našem portfoliu."
    ),
}

# Oborové podstránky na strankyprovas.cz — malý odkaz „kde najdete víc" u podpisu.
# Kavárny patří pod /restaurace/ (podstránka je pokrývá), psychologové mají
# vlastní /terapeuti/ (od 6. 9. 2026), zbytek oborů spadá pod obecné /sluzby/.
SUBPAGE_BY_INDUSTRY = {
    "restaurace": ("https://strankyprovas.cz/restaurace/", "restaurace a kavárny"),
    "kavarna":    ("https://strankyprovas.cz/restaurace/", "kavárny a restaurace"),
    "masaze":     ("https://strankyprovas.cz/masaze/",     "masáže a terapie"),
    # 14. 12. 2026: fyzioterapeutům neposílat odkaz „pro masáže“.
    "fyzioterapie": ("https://strankyprovas.cz/terapeuti/", "terapeuty a fyzioterapeuty"),
    "psycholog":  ("https://strankyprovas.cz/terapeuti/",  "psychology a terapeuty"),
    "penzion":    ("https://strankyprovas.cz/penziony/",   "penziony a ubytování"),
    "pekarna":    ("https://strankyprovas.cz/restaurace/",  "kavárny a cukrárny"),
    "elektrikari": ("https://strankyprovas.cz/sluzby/",     "řemesla a služby"),
    "logoped":    ("https://strankyprovas.cz/terapeuti/",  "terapeuty a poradce"),
    "vyziva":     ("https://strankyprovas.cz/terapeuti/",  "terapeuty a poradce"),
    "kouc":       ("https://strankyprovas.cz/terapeuti/",  "terapeuty a poradce"),
}
SUBPAGE_DEFAULT = ("https://strankyprovas.cz/sluzby/", "řemesla a služby")


# Stránka s referencemi (strankyprovas.cz/reference/, od 9. 12. 2026) umí
# z adresy otevřít rovnou jeden obor: /reference/#terapie ukáže jen terapeuty
# a masáže. Každý obor tak dostane odkaz na hotové weby sobě nejbližší.
# Obor bez vlastní skupiny (zubní, veterinář…) dostane celý přehled.
REFERENCE_URL = "https://strankyprovas.cz/reference/"
REFERENCE_GROUP_BY_INDUSTRY = {
    "restaurace": "restaurace", "kavarna": "restaurace", "pekarna": "restaurace",
    "masaze": "terapie", "fyzioterapie": "terapie", "psycholog": "terapie",
    "logoped": "terapie", "vyziva": "terapie", "kouc": "terapie",
    "penzion": "ubytovani",
    "elektrikari": "sluzby", "kvetinarstvi": "sluzby", "autoservis": "sluzby",
    "kadernictvi": "sluzby", "kosmetika": "sluzby",
}


def industry_reference_url(industry_key):
    """Adresa referencí vyfiltrovaná na obor nejbližší příjemci."""
    skupina = REFERENCE_GROUP_BY_INDUSTRY.get(industry_key)
    return f"{REFERENCE_URL}#{skupina}" if skupina else REFERENCE_URL


def industry_subpage(industry_key):
    """Vrátí (url, popisek) oborové podstránky pro daný obor."""
    return SUBPAGE_BY_INDUSTRY.get(industry_key, SUBPAGE_DEFAULT)

CITY_LOCATIVE = {
    "Praha":                 "Praze",
    "Brno":                  "Brně",
    "Ostrava":               "Ostravě",
    "Plzeň":                 "Plzni",
    "Liberec":               "Liberci",
    "Olomouc":               "Olomouci",
    "České Budějovice":      "Českých Budějovicích",
    "Hradec Králové":        "Hradci Králové",
    "Pardubice":             "Pardubicích",
    "Zlín":                  "Zlíně",
    "Kladno":                "Kladně",
    "Most":                  "Mostě",
    "Frýdek-Místek":         "Frýdku-Místku",
    "Karviná":               "Karviné",
    "Havířov":               "Havířově",
    "Opava":                 "Opavě",
    "Jihlava":               "Jihlavě",
    "Ústí nad Labem":        "Ústí nad Labem",
    "Teplice":               "Teplicích",
    "Chomutov":              "Chomutově",
    "Děčín":                 "Děčíně",
    "Přerov":                "Přerově",
    "Třebíč":                "Třebíči",
    "Znojmo":                "Znojmě",
    "Prostějov":             "Prostějově",
    "Šumperk":               "Šumperku",
    "Kroměříž":              "Kroměříži",
    "Vsetín":                "Vsetíně",
    "Uherské Hradiště":      "Uherském Hradišti",
    "Hodonín":               "Hodoníně",
    "Vyškov":                "Vyškově",
    "Blansko":               "Blansku",
    "Bruntál":               "Bruntálu",
    "Nový Jičín":            "Novém Jičíně",
    "Kopřivnice":            "Kopřivnici",
    "Třinec":                "Třinci",
    "Orlová":                "Orlové",
    "Bohumín":               "Bohumíně",
    "Krnov":                 "Krnově",
    "Náchod":                "Náchodě",
    "Trutnov":               "Trutnově",
    "Jičín":                 "Jičíně",
    "Chrudim":               "Chrudimi",
    "Svitavy":               "Svitavách",
    "Litomyšl":              "Litomyšli",
    "Kolín":                 "Kolíně",
    "Kutná Hora":            "Kutné Hoře",
    "Mladá Boleslav":        "Mladé Boleslavi",
    "Příbram":               "Příbrami",
    "Mělník":                "Mělníku",
    "Beroun":                "Berouně",
    "Benešov":               "Benešově",
    "Rakovník":              "Rakovníku",
    "Písek":                 "Písku",
    "Tábor":                 "Táboře",
    "Strakonice":            "Strakonicích",
    "Prachatice":            "Prachaticích",
    "Klatovy":               "Klatovech",
    "Domažlice":             "Domažlicích",
    "Rokycany":              "Rokycanech",
    "Sokolov":               "Sokolově",
    "Cheb":                  "Chebu",
    "Mariánské Lázně":       "Mariánských Lázních",
    "Karlovy Vary":          "Karlových Varech",
    "Litoměřice":            "Litoměřicích",
    "Louny":                 "Lounech",
    "Česká Lípa":            "České Lípě",
    "Jablonec nad Nisou":    "Jablonci nad Nisou",
    "Turnov":                "Turnově",
    "Semily":                "Semilech",
    "Rychnov nad Kněžnou":   "Rychnově nad Kněžnou",
    "Dvůr Králové nad Labem":"Dvoře Králové nad Labem",
    "Broumov":               "Broumově",
    "Nové Město na Moravě":  "Novém Městě na Moravě",
    "Havlíčkův Brod":        "Havlíčkově Brodě",
    "Pelhřimov":             "Pelhřimově",
    "Jindřichův Hradec":     "Jindřichově Hradci",
    "Český Krumlov":         "Českém Krumlově",
    "Hustopeče":             "Hustopečích",
    "Mikulov":               "Mikulově",
    "Břeclav":               "Břeclavi",
    "Boskovice":             "Boskovicích",
    "Ivančice":              "Ivančicích",
    "Rosice":                "Rosicích",
    "Kuřim":                 "Kuřimi",
}

def city_in_locative(city: str) -> str:
    """Vrátí 'v {město v lokálu}', nebo prázdný řetězec, když pád neznáme.

    Slovník pokrývá ~90 měst, ale pipeline projíždí přes 2 000 obcí. Dřív se
    u neznámého města vracel 1. pád ("v Benátky nad Jizerou"), což je v mailu
    klientovi vidět. Skloňovat česká jména obcí heuristikou je nespolehlivé
    (Klatovy→Klatovech, Kopřivnice→Kopřivnici, Benátky→Benátkách), proto radši
    vrátíme prázdno a volající větu složí bez zmínky o městě.
    """
    loc = CITY_LOCATIVE.get(city)
    return f"v {loc}" if loc else ""


def pick_subject(name, category) -> tuple:
    """Vrátí (předmět, varianta A/B/C) – aby šlo v Sheetu vyhodnotit, co funguje.

    `get_subject()` níž vrací jen text, takže se do Sheetu zapisovala prázdná
    varianta a A/B test nešel vyhodnotit ("Gmail draft vytvořen (varianta: )").
    """
    subjects = _subject_variants(name, category)
    # Vážení dle reportu 19. 9. 2026 (reports/outreach-2026-09-19.md, ~1 940
    # mailů na variantu): C 2,6 % ≈ A 2,4 % (intervaly se překrývají — remíza),
    # B 1,9 % konzistentně třetí v obou reportech. A navíc vede v proklicích
    # na demo (110 vs 56). Proto A a C rovnocenně, B jen udržovací vzorek.
    i = random.choices(range(len(subjects)), weights=[42, 16, 42][:len(subjects)])[0]
    return subjects[i], "ABC"[i] if i < 3 else str(i)


def _rating_note(restaurant: dict, category: str) -> str:
    """Věta o hodnocení na Googlu — VYPNUTO 7. 9. 2026.

    Scrapovaná hodnocení se opakovaně přiřadila jinému podniku (Lele Flowers
    dostala cizí 4,6/133, salon Adelaid neplatné 4,9/130, Psychoterapie Jičín
    si stěžoval na „špatné údaje" — tři stížnosti během jediného dne).
    Špatné číslo v prvním mailu spolehlivě zabije důvěru; dokud nebude párování
    hodnocení na správnou entitu spolehlivé, věta se do mailů NEPŘIDÁVÁ.
    """
    return ""
    try:
        rating = float(restaurant.get("rating") or 0)
        reviews = int(restaurant.get("reviews_count") or 0)
    except (TypeError, ValueError):
        return ""
    if rating < 4.3 or reviews < 15:
        return ""
    r = f"{rating:.1f}".replace(".", ",")
    if category == "bez_webu":
        return (f" Všiml jsem si, že na Googlu máte {r} z {reviews} hodnocení – "
                f"to je skvělá vizitka, kterou ale nemáte kde pořádně ukázat.")
    return (f" Všiml jsem si, že na Googlu máte {r} z {reviews} hodnocení – "
            f"to je skvělá vizitka, kterou by web měl mnohem víc prodávat.")


def _subject_variants(name, category):
    if category == "bez_webu":
        subjects = [
            f"{name} – připravil jsem vám ukázku webu",
            "Váš nový web je hotový – podívejte se",
            "Zákazníci vás hledají na Googlu a nenajdou vás",
        ]
    else:
        subjects = [
            f"{name} – připravil jsem vám ukázku nového webu",
            "Váš nový web je hotový – podívejte se",
            "Zákazníci vás hledají na Googlu – co najdou?",
        ]
    return subjects


def get_subject(name, category):
    """Zpětně kompatibilní obal – vrací jen text předmětu."""
    return pick_subject(name, category)[0]


# Odvětvové texty pro šablonu
INDUSTRY_TEXTS = {
    "pekarna": {
        "co_delate": "pečete a prodáváte pečivo",
        "zakaznici": "zákazníky a stálé odběratele",
        "co_web_ukaze": "nabídku pečiva, otevírací dobu a to, co pečete vlastníma rukama",
        "problemy_bez_webu": [
            "lidé hledají pekárnu v okolí online – přes Google a mapy – a bez webu na vás jednoduše nenarazí",
            "bez vlastního webu neukážete to hlavní: co pečete, z čeho a v kolik hodin je to čerstvé",
            "katalogy vás sice zobrazí, ale sortiment, otevírací dobu ani objednávky na zakázku tam nemáte pod kontrolou",
            "Google a AI vyhledávače dávají přednost pekárnám s vlastním webem před těmi jen v katalozích",
        ],
        "reseni": [
            "postavíme moderní jednoduchý web, který hned ukáže: co pečete, kdy máte čerstvo a kde vás najdou",
            "přidáme přehledné bloky: nabídka pečiva a zákusků, fotky výrobků, otevírací doba, kontakt a mapa",
            "web bude rychlý, plně funkční na mobilu a nastavíme lokální SEO, aby vás Google bral jako hlavní výsledek pro dotazy v okolí",
        ],
        "prinosy": [
            "víc zákazníků, kteří vás cíleně najdou a přijdou – ne jen ti, co jdou náhodou kolem",
            "méně opakujících se dotazů na sortiment, otevírací dobu nebo objednávky na zakázku",
            "pevný online základ pro sezónní nabídky – vánoční cukroví, velikonoční pečivo, dorty na objednávku",
        ],
    },
    "kvetinarstvi": {
        "co_delate": "vážete a prodáváte květiny",
        "zakaznici": "zákazníky a klienty",
        "co_web_ukaze": "ukázky vazeb, nabídku a otevírací dobu",
        "problemy_bez_webu": [
            "květiny se vybírají očima – bez webu s fotkami vašich vazeb nemá zákazník podle čeho se rozhodnout",
            "svatební a smuteční vazba se objednává dopředu, a lidé k tomu hledají někoho, kdo působí důvěryhodně",
            "katalogy vás sice zobrazí, ale vaši práci, styl a fotky tam neukážete",
            "Google a AI vyhledávače upřednostňují květinářství s vlastním webem",
        ],
        "reseni": [
            "postavíme moderní web, kde bude vaše práce vidět na první pohled – galerie vazeb a aranžmá",
            "přidáme přehledné bloky: nabídka a sortiment, svatební a smuteční vazba, otevírací doba, kontakt a mapa",
            "web bude rychlý, plně funkční na mobilu a nastavíme lokální SEO, aby vás Google bral jako hlavní výsledek pro dotazy v okolí",
        ],
        "prinosy": [
            "víc zákazníků, kteří si vás najdou podle vašich fotek – a přijdou rovnou s konkrétní představou",
            "víc objednávek na svatby a větší zakázky, kde se rozhoduje podle ukázek práce",
            "pevný online základ pro sezónní špičky – Valentýn, Dušičky, Den matek, svatební sezóna",
        ],
    },
    "restaurace": {
        "co_delate": "vaři a servírujete jídlo",
        "zakaznici": "hosty a strávníky",
        "co_web_ukaze": "jídelní lístek, denní menu, provozní dobu a atmosféru restaurace",
        "problemy_bez_webu": [
            "většina lidí dnes hledá restauraci online ještě před příchodem – přes Google, mapy nebo Instagram",
            "bez vlastního webu vám uniká spousta zákazníků, kteří přejdou ke konkurenci s vlastní stránkou",
            "katalogy a portály vás sice ukazují, ale na vlastní stránce máte menu, atmosféru a rezervace pod kontrolou",
            "Google a nové AI vyhledávače upřednostňují restaurace s vlastním webem před těmi, co jsou jen v katalozích",
        ],
        "reseni": [
            "postavíme moderní jednoduchý web, který za pár vteřin ukáže: co vaříte, jaká je atmosféra a jak se k vám dostat",
            "přidáme přehledné bloky: jídelní lístek / denní menu, fotky jídel a interiéru, otevírací doba, kontakt a mapa",
            "web bude rychlý, plně funkční na mobilu a nastavíme lokální SEO, aby vás Google bral jako hlavní výsledek pro dotazy v okolí",
        ],
        "prinosy": [
            "víc hostů, kteří vás cíleně vyhledají a přijdou – ne jen náhodné kolemjdoucí",
            "méně opakujících se dotazů na menu, otevírací dobu nebo parkoviště – vše bude přehledně na webu",
            "pevný online základ, na kterém se dá stavět: sezónní nabídky, akce, rezervace",
        ],
    },
    "kavarna": {
        "co_delate": "provozujete kavárnu",
        "zakaznici": "hosty a zákazníky",
        "co_web_ukaze": "nabídku kávy a dortů, otevírací dobu a atmosféru kavárny",
        "problemy_bez_webu": [
            "lidé dnes hledají kavárny online – přes Google, mapy nebo Instagram – a bez webu vás jednoduše přehlédnou",
            "bez vlastního webu neukazujete to nejdůležitější: atmosféru, nabídku a proč si vybrat právě vás",
            "katalogy vás sice zobrazují, ale na vlastním webu máte nabídku, fotky a otevírací dobu pod kontrolou",
            "Google a AI vyhledávače upřednostňují kavárny s vlastním webem před těmi bez stránek",
        ],
        "reseni": [
            "postavíme moderní web, který rychle ukáže: kavárna, co nabízíte, jaká je atmosféra a kde vás najít",
            "přidáme přehledné bloky: nabídka kávy a zákusků, fotky interiéru, otevírací doba a kontakt",
            "technicky rychlý, responzivní pro mobil, lokální SEO pro dotazy jako 'kavárna [město]'",
        ],
        "prinosy": [
            "víc zákazníků, kteří vás najdou při hledání kavárny v okolí",
            "lepší první dojem – lidé přijdou připraveni, když viděli fotky a nabídku předem",
            "pevný základ pro propagaci sezónních specialit a akcí",
        ],
    },
    "penzion": {
        "co_delate": "provozujete penzion",
        "zakaznici": "hosty a turisty",
        "co_web_ukaze": "pokoje, ceny, polohu a vybavení penzionu",
        "problemy_bez_webu": [
            "většina turistů dnes hledá ubytování online – přes Google, Booking nebo mapy",
            "bez vlastního webu závisíte výhradně na portálech jako Booking, které si berou vysoké provize",
            "vlastní web snižuje závislost na portálech a přináší přímé rezervace zdarma",
            "Google a AI vyhledávače upřednostňují ubytování s vlastní stránkou před těmi bez ní",
        ],
        "reseni": [
            "postavíme web, který za pár vteřin ukáže: penzion, pokoje, ceny a jak rezervovat přímo u vás",
            "přidáme fotogalerii pokojů a společných prostor, ceník, dostupnost a kontaktní formulář",
            "lokální SEO pro dotazy jako 'penzion [město]' nebo 'ubytování [region]'",
        ],
        "prinosy": [
            "přímé rezervace bez provizí portálům – ušetříte 15–20 % z každé rezervace",
            "víc turistů, kteří vás najdou přes Google při plánování výletu",
            "profesionální první dojem, který pomůže obsadit i zbývající termíny",
        ],
    },
    "kadernictvi": {
        "co_delate": "provozujete kadeřnictví",
        "zakaznici": "klienty",
        "co_web_ukaze": "nabídku služeb, ceník a možnost objednání",
        "problemy_bez_webu": [
            "nové klientky hledají kadeřnictví přes Google nebo mapy – bez webu vás snadno přehlédnou",
            "bez vlastního webu neukazujete ceník, práce ani jak se objednat – vše závisí na doporučeních",
            "vlastní web buduje důvěru a ukazuje vaši práci ještě před první návštěvou",
        ],
        "reseni": [
            "postavíme moderní web s ceníkem, fotkami práce a tlačítkem pro objednání",
            "přidáme přehled služeb, galerii střihů a barvení, otevírací dobu a kontakt",
            "lokální SEO pro dotazy jako 'kadeřnictví [město]'",
        ],
        "prinosy": [
            "víc nových klientek, které vás najdou přes Google",
            "méně telefonátů s dotazy na ceník a volné termíny",
            "profesionální prezentace, která přitáhne klientky s vyšším rozpočtem",
        ],
    },
    "kosmetika": {
        "co_delate": "provozujete kosmetický salon",
        "zakaznici": "klientky",
        "co_web_ukaze": "nabídku procedur, ceník a možnost objednání",
        "problemy_bez_webu": [
            "nové klientky hledají kosmetiku přes Google nebo Instagram – bez webu vás snadno přehlédnou",
            "bez vlastního webu není kde ukázat ceník, procedury ani výsledky vaší práce",
            "vlastní web buduje důvěru a ukazuje profesionalitu ještě před první návštěvou",
        ],
        "reseni": [
            "postavíme web s ceníkem procedur, fotkami výsledků a možností objednání",
            "přidáme přehled služeb, fotogalerii, otevírací dobu a kontakt",
            "lokální SEO pro dotazy jako 'kosmetika [město]' nebo 'kosmetický salon [město]'",
        ],
        "prinosy": [
            "víc nových klientek, které vás najdou při hledání kosmetiky v okolí",
            "profesionální prezentace, která odliší váš salon od konkurence",
            "méně dotazů na ceník – vše přehledně na webu",
        ],
    },
    "autoservis": {
        "co_delate": "provozujete autoservis",
        "zakaznici": "zákazníky",
        "co_web_ukaze": "nabídku služeb, ceník a kontakty pro objednání",
        "problemy_bez_webu": [
            "motoristé dnes hledají autoservis přes Google nebo mapy – bez webu vás snadno přehlédnou",
            "bez vlastního webu nevíte, že vaši zákazníci hledají konkrétní služby: STK, pneu, klima servis...",
            "vlastní web ukazuje, co všechno děláte, a přináší zákazníky z celého okolí",
        ],
        "reseni": [
            "postavíme web s přehledem služeb, ceníkem a kontaktem pro objednání termínu",
            "přidáme sekce pro hlavní služby: servis, diagnostika, STK, pneuservis, klimatizace",
            "lokální SEO pro dotazy jako 'autoservis [město]' nebo konkrétní služby",
        ],
        "prinosy": [
            "víc zákazníků z okolí, kteří hledají konkrétní service a najdou vás přes Google",
            "méně telefonátů s dotazy na ceny a dostupnost",
            "pevný základ pro propagaci sezónních akcí (přezutí, STK akce atd.)",
        ],
    },
    "masaze": {
        "co_delate": "provozujete masážní salon",
        "zakaznici": "klienty",
        "co_web_ukaze": "nabídku masáží, ceník a objednání online",
        "problemy_bez_webu": [
            "noví klienti hledají masáže přes Google nebo mapy – bez webu vás snadno přehlédnou",
            "bez vlastního webu není kde ukázat druhy masáží, ceník a proč si vybrat právě vás",
            "vlastní web buduje důvěru a přináší klienty, kteří vás aktivně hledají",
        ],
        "reseni": [
            "postavíme web s přehledem masáží, ceníkem a možností online objednání",
            "přidáme fotky prostředí, otevírací dobu a jednoduché info o vašem přístupu",
            "lokální SEO pro dotazy jako 'masáže [město]'",
        ],
        "prinosy": [
            "víc nových klientů, kteří vás najdou při hledání masáží v okolí",
            "profesionální prezentace, která odliší váš salon od konkurence",
            "méně dotazů na ceny a volné termíny – vše na webu",
        ],
    },
    "fyzioterapie": {
        "co_delate": "provozujete fyzioterapeutickou praxi",
        "zakaznici": "pacienty",
        "co_web_ukaze": "vaše specializace, ceník a jak se objednat",
        "problemy_bez_webu": [
            "pacienti hledají fyzioterapeuta přes Google a doporučení – bez webu si vás nemají kde ověřit",
            "bez vlastního webu není kde ukázat specializace, metody a proč si vybrat právě vás",
            "vlastní web buduje důvěru — u terapie, kam pacient chodí opakovaně, rozhoduje",
        ],
        "reseni": [
            "postavíme web s přehledem terapií, specializacemi a možností objednání",
            "přidáme váš profesní příběh, certifikace a fotky pracoviště",
            "lokální SEO pro dotazy jako 'fyzioterapie [město]' nebo 'rehabilitace [město]'",
        ],
        "prinosy": [
            "víc pacientů, kteří vás najdou při hledání fyzioterapie v okolí",
            "profesionální prezentace, která odliší vaši praxi od konkurence",
            "méně dotazů na ceny, metody a volné termíny – vše na webu",
        ],
    },
    "logoped": {
        "co_delate": "provozujete logopedickou praxi",
        "zakaznici": "klienty",
        "co_web_ukaze": "vaše služby, přístup a jak se objednat",
        "problemy_bez_webu": [
            "rodiče hledají logopeda přes Google a doporučení – bez webu si vás nemají kde ověřit",
            "bez vlastního webu není kde ukázat váš přístup, specializaci a jak terapie probíhá",
            "vlastní web buduje důvěru — u péče o děti rozhoduje první dojem",
        ],
        "reseni": [
            "postavíme web s popisem terapií, vaším přístupem a možností objednání",
            "přidáme informace pro rodiče — jak probíhá první návštěva a jak doma pomoci",
            "lokální SEO pro dotazy jako 'logopedie [město]' nebo 'logoped pro děti [město]'",
        ],
        "prinosy": [
            "víc klientů, kteří vás najdou při hledání logopeda v okolí",
            "profesionální prezentace, která buduje důvěru rodičů ještě před objednáním",
            "méně dotazů na průběh a ceny – vše na webu",
        ],
    },
    "vyziva": {
        "co_delate": "poskytujete výživové poradenství",
        "zakaznici": "klienty",
        "co_web_ukaze": "váš přístup, služby a výsledky klientů",
        "problemy_bez_webu": [
            "klienti hledají výživového poradce přes Google a sociální sítě – bez webu vás snadno přehlédnou",
            "bez vlastního webu není kde ukázat váš přístup, výsledky a proč si vybrat právě vás",
            "vlastní web buduje důvěru — u služby postavené na osobní spolupráci rozhoduje",
        ],
        "reseni": [
            "postavíme web s popisem spolupráce, ceníkem a možností objednání konzultace",
            "přidáme váš příběh, certifikace a ohlasy klientů",
            "lokální SEO pro dotazy jako 'výživový poradce [město]' nebo 'hubnutí [město]'",
        ],
        "prinosy": [
            "víc klientů, kteří vás najdou při hledání výživového poradenství",
            "profesionální prezentace, která odliší vaši praxi od internetových diet",
            "méně dotazů na průběh a ceny – vše na webu",
        ],
    },
    "kouc": {
        "co_delate": "působíte jako kouč",
        "zakaznici": "klienty",
        "co_web_ukaze": "váš příběh, metodu a reference",
        "problemy_bez_webu": [
            "klienti si kouče vybírají online – bez webu si vás nemají kde ověřit",
            "bez vlastního webu není kde ukázat vaši osobnost, metodu a reference",
            "vlastní web buduje důvěru — u koučinku si klient kupuje především vás",
        ],
        "reseni": [
            "postavíme web s vaším příběhem, popisem spolupráce a referencemi",
            "přidáme možnost objednat si nezávazný úvodní rozhovor",
            "lokální SEO pro dotazy jako 'kouč [město]' nebo 'životní kouč [město]'",
        ],
        "prinosy": [
            "víc klientů, kteří vás najdou a osloví napřímo",
            "profesionální prezentace, která odliší vás od samozvaných koučů",
            "web prodává vaši důvěryhodnost 24 hodin denně",
        ],
    },
    "veterinar": {
        "co_delate": "provozujete veterinární ordinaci",
        "zakaznici": "majitele zvířat",
        "co_web_ukaze": "vaše služby, ordinační hodiny a kontakt",
        "problemy_bez_webu": [
            "majitelé zvířat hledají veterináře přes Google a mapy – bez webu vás snadno přehlédnou",
            "bez vlastního webu nejsou nikde spolehlivě vidět ordinační hodiny, pohotovost a kontakt",
            "vlastní web buduje důvěru — majitel svěřuje do vašich rukou člena rodiny",
        ],
        "reseni": [
            "postavíme web se službami, ordinačními hodinami a jasným kontaktem",
            "přidáme informace o pohotovosti, očkování a preventivní péči",
            "lokální SEO pro dotazy jako 'veterinář [město]' nebo 'veterina [město]'",
        ],
        "prinosy": [
            "víc klientů, kteří vás najdou při hledání veterináře v okolí",
            "méně telefonátů s dotazy na hodiny a ceny – vše na webu",
            "profesionální prezentace, která odliší vaši ordinaci",
        ],
    },
    "elektrikari": {
        "co_delate": "provozujete elektrikářskou firmu",
        "zakaznici": "zákazníky",
        "co_web_ukaze": "vaše služby, reference a kontakt",
        "problemy_bez_webu": [
            "zákazníci hledají elektrikáře přes Google a doporučení – bez webu si vás nemají kde ověřit",
            "bez vlastního webu není kde ukázat reference, fotky z realizací a proč si vybrat právě vás",
            "vlastní web buduje důvěru — u řemesla, kde si zákazník pouští cizího člověka domů, rozhoduje",
        ],
        "reseni": [
            "postavíme web s přehledem služeb, referencemi a poptávkovým formulářem",
            "přidáme fotky z vašich realizací a oblast, kde působíte",
            "lokální SEO pro dotazy jako 'elektrikář [město]' nebo 'elektroinstalace [město]'",
        ],
        "prinosy": [
            "víc poptávek od zákazníků, kteří vás najdou při hledání elektrikáře v okolí",
            "profesionální prezentace, která odliší vaši firmu od konkurence",
            "méně telefonátů s dotazy – zákazník pošle poptávku rovnou z webu",
        ],
    },
    "zubni": {
        "co_delate": "provozujete zubní ordinaci",
        "zakaznici": "pacienty",
        "co_web_ukaze": "nabídku zubních služeb, ceník a objednání",
        "problemy_bez_webu": [
            "noví pacienti hledají zubaře přes Google nebo mapy – bez webu vás snadno přehlédnou",
            "bez vlastního webu není kde ukázat nabídku ošetření, ceník a jak se objednat",
            "vlastní web buduje důvěru a ukazuje přístup ordinace ještě před první návštěvou",
        ],
        "reseni": [
            "postavíme web s přehledem služeb, ceníkem a kontaktem pro objednání",
            "přidáme základní info o ordinaci, ošetřeních a jak se objednat online nebo telefonicky",
            "lokální SEO pro dotazy jako 'zubař [město]' nebo 'zubní ordinace [město]'",
        ],
        "prinosy": [
            "víc nových pacientů, kteří vás najdou přes Google při hledání zubaře v okolí",
            "méně telefonátů s dotazy na přijímání nových pacientů a ceník",
            "profesionální prezentace, která buduje důvěru ještě před první návštěvou",
        ],
    },
    "psycholog": {
        "co_delate": "provozujete psychologickou poradnu",
        "zakaznici": "klienty",
        "co_web_ukaze": "nabídku služeb, přístup a jak se objednat",
        "problemy_bez_webu": [
            "noví klienti hledají psychologa přes Google nebo doporučení – bez webu vás snadno přehlédnou",
            "bez vlastního webu není kde ukázat váš přístup, specializaci a jak funguje spolupráce",
            "vlastní web buduje důvěru a ukazuje, že jste profesionálové, ještě před prvním kontaktem",
        ],
        "reseni": [
            "postavíme web s popisem vašeho přístupu, specializace a jak probíhá první sezení",
            "přidáme info o formátu spolupráce, ceníku a jak se objednat",
            "lokální SEO pro dotazy jako 'psycholog [město]' nebo 'psychologická poradna [město]'",
        ],
        "prinosy": [
            "víc klientů, kteří vás najdou přes Google při hledání psychologické pomoci",
            "profesionální první dojem, který buduje důvěru ještě před prvním telefonátem",
            "jasná prezentace přístupu a specializace, která přitáhne klienty, se kterými chcete pracovat",
        ],
    },
}


# ─────────────────────────────────────────────────────────────────────────────
# SLOVENSKO (testovací kampaň od 12/2026) — značka StránkyPreVás
# Texty jsou schválně jiné než české: krátké, bez odrážek a pomlček, psané
# jako od jednoho člověka. Žádné A/B varianty (malý objem, není z čeho měřit),
# žádný tracking pixel (nová schránka, doručitelnost má přednost) a žádná AI
# personalizace (prompty jsou české; cizí jazyk v mailu je nejhorší možná chyba).
# ─────────────────────────────────────────────────────────────────────────────
from config import SK_SENDER_COMPANY, SK_SENDER_WEBSITE

# Cena na slovenském webu: 249 € ročně se vším (doména, hosting, úpravy),
# nic předem. Česká AI varianta mailu cenu uvádí (500 Kč měsíčně se vším),
# slovenský mail ji uvádí stejně, jen přepočtenou na slovenskou nabídku.
SK_CENA_VETA = ("Celé to stojí 249 € ročne, v cene je doména, hosting aj všetky "
                "úpravy a vopred sa neplatí nič.")

# Jedna věta na konci každého slovenského mailu (odhlášení).
SK_ODHLASENIE = ("Ak si neželáte, aby som vám ešte písal, stačí odpovedať na "
                 "tento e-mail a viac sa neozvem.")

SK_PODPIS = ("Matyáš Vrba", SK_SENDER_COMPANY, SK_SENDER_WEBSITE.replace("https://", ""))

# Reálné klientské weby (české) jako reference.
SK_REFERENCIE = "avis-terapie.cz alebo terapiepolacek.cz"

# Město v lokálu VČETNĚ předložky (v/vo/na). Neznámé město = věta bez města,
# stejně jako v české větvi (skloňovat heuristikou je nespolehlivé).
SK_CITY_LOCATIVE = {
    "Bratislava": "v Bratislave", "Košice": "v Košiciach", "Prešov": "v Prešove",
    "Žilina": "v Žiline", "Nitra": "v Nitre", "Banská Bystrica": "v Banskej Bystrici",
    "Trnava": "v Trnave", "Trenčín": "v Trenčíne", "Martin": "v Martine",
    "Poprad": "v Poprade", "Prievidza": "v Prievidzi", "Zvolen": "vo Zvolene",
    "Považská Bystrica": "v Považskej Bystrici", "Nové Zámky": "v Nových Zámkoch",
    "Michalovce": "v Michalovciach", "Spišská Nová Ves": "v Spišskej Novej Vsi",
    "Komárno": "v Komárne", "Levice": "v Leviciach", "Humenné": "v Humennom",
    "Bardejov": "v Bardejove", "Liptovský Mikuláš": "v Liptovskom Mikuláši",
    "Lučenec": "v Lučenci", "Piešťany": "v Piešťanoch", "Ružomberok": "v Ružomberku",
    "Topoľčany": "v Topoľčanoch", "Trebišov": "v Trebišove", "Čadca": "v Čadci",
    "Dubnica nad Váhom": "v Dubnici nad Váhom", "Rimavská Sobota": "v Rimavskej Sobote",
    "Partizánske": "v Partizánskom", "Pezinok": "v Pezinku",
    "Vranov nad Topľou": "vo Vranove nad Topľou", "Dunajská Streda": "v Dunajskej Strede",
    "Šaľa": "v Šali", "Hlohovec": "v Hlohovci", "Brezno": "v Brezne",
    "Senica": "v Senici", "Nové Mesto nad Váhom": "v Novom Meste nad Váhom",
    "Snina": "v Snine", "Senec": "v Senci", "Rožňava": "v Rožňave",
    "Žiar nad Hronom": "v Žiari nad Hronom", "Dolný Kubín": "v Dolnom Kubíne",
    "Bánovce nad Bebravou": "v Bánovciach nad Bebravou", "Púchov": "v Púchove",
    "Malacky": "v Malackách", "Handlová": "v Handlovej", "Kežmarok": "v Kežmarku",
    "Stará Ľubovňa": "v Starej Ľubovni", "Sereď": "v Seredi",
    "Kysucké Nové Mesto": "v Kysuckom Novom Meste", "Galanta": "v Galante",
    "Skalica": "v Skalici", "Detva": "v Detve", "Levoča": "v Levoči",
    "Šamorín": "v Šamoríne", "Sabinov": "v Sabinove", "Revúca": "v Revúcej",
    "Veľký Krtíš": "vo Veľkom Krtíši", "Myjava": "na Myjave",
    "Zlaté Moravce": "v Zlatých Moravciach", "Bytča": "v Bytči",
    "Moldava nad Bodvou": "v Moldave nad Bodvou", "Svidník": "vo Svidníku",
    "Stupava": "v Stupave", "Holíč": "v Holíči", "Nová Dubnica": "v Novej Dubnici",
    "Fiľakovo": "vo Fiľakove", "Štúrovo": "v Štúrove", "Kolárovo": "v Kolárove",
    "Šurany": "v Šuranoch", "Banská Štiavnica": "v Banskej Štiavnici",
    "Tvrdošín": "v Tvrdošíne", "Stropkov": "v Stropkove",
    "Veľké Kapušany": "vo Veľkých Kapušanoch", "Modra": "v Modre",
    "Krompachy": "v Krompachoch", "Vráble": "vo Vrábľoch",
    "Námestovo": "v Námestove", "Trstená": "v Trstenej",
}


def sk_subject(name, category) -> str:
    """Předmět slovenského mailu. Tvar „Název – pripravil som…“ je záměrný:
    send_drafts.py podle něj pozná strojový slovenský outreach a vytáhne název."""
    if category == "bez_webu":
        return f"{name} – pripravil som vám ukážku webu"
    return f"{name} – pripravil som vám ukážku nového webu"


def generate_email_sk(restaurant, demo_url="", city=""):
    """Slovenský oslovovací mail (obory *_sk). Oborová slova bere z industries
    (sk_pre_koho, sk_hladanie, sk_podnik, sk_k_nemu, sk_referencie). Dvě varianty podle kategorie:
    bez_webu / spatny_web. Vrací stejný slovník jako generate_email()."""
    import html as _html

    name = restaurant.get("name", "")
    website = restaurant.get("website", "")
    category = restaurant.get("category", "bez_webu")
    domain = website.replace("https://", "").replace("http://", "").rstrip("/") if website else ""
    if domain.startswith("www."):
        domain = domain[4:]
    kde = SK_CITY_LOCATIVE.get(city or "", "")

    subject = sk_subject(name, category)

    ind = get_industry(restaurant.get("industry", "psycholog_sk"))
    pre_koho = ind.get("sk_pre_koho", "pre psychológov a terapeutov")
    hladanie = ind.get("sk_hladanie", "psychológov")
    podnik = ind.get("sk_podnik", "vašu prax")
    k_nemu = ind.get("sk_k_nemu", "k nej")
    referencie = ind.get("sk_referencie", SK_REFERENCIE)

    uvod = (f"volám sa Matyáš a robím weby {pre_koho}. "
            f"Pri hľadaní {hladanie}{' ' + kde if kde else ''} som narazil na {podnik} ({name})")
    if category == "bez_webu":
        odstavec1 = (f"{uvod} a vlastný web som {k_nemu} nikde nenašiel. "
                     f"Skúsil som vám preto pripraviť ukážku, ako by mohol vyzerať:")
        po_ukazke = ("Texty aj fotky sú zatiaľ len ilustračné, vymenil by som ich za vaše. "
                     "Ak web máte a ja som ho len prehliadol, ospravedlňujem sa a pokojne ma opravte.")
    else:
        odstavec1 = (f"{uvod} a pozrel som si váš web {domain}. Myslím, že by mu pomohla "
                     f"modernejšia podoba, hlavne aby sa dobre čítal na mobile a rýchlo sa načítal. "
                     f"Skúsil som vám preto pripraviť ukážku, ako by mohol vyzerať nový:")
        po_ukazke = "Texty aj fotky sú zatiaľ len ilustračné, použil by som vaše."

    reference = (f"Doteraz som robil weby hlavne v Česku, napríklad {referencie}, "
                 f"a teraz začínam aj na Slovensku. {SK_CENA_VETA}")
    cta = "Ak by vás to zaujalo, stačí odpísať na tento e-mail a dohodneme sa na ďalšom."
    podpis_plain = f"S pozdravom\n{SK_PODPIS[0]}\n{SK_PODPIS[1]}, {SK_PODPIS[2]}"

    casti = ["Dobrý deň,", odstavec1]
    if demo_url:
        casti.append(demo_url)
    casti += [po_ukazke, reference, cta, podpis_plain, SK_ODHLASENIE]
    body = "\n\n".join(casti)

    e = _html.escape
    demo_html = f'<p><a href="{e(demo_url, quote=True)}">{e(demo_url)}</a></p>\n' if demo_url else ""
    html_body = (
        '<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.7; color: #222; max-width: 680px;">\n'
        f"<p>Dobrý deň,</p>\n"
        f"<p>{e(odstavec1)}</p>\n"
        f"{demo_html}"
        f"<p>{e(po_ukazke)}</p>\n"
        f"<p>{e(reference)}</p>\n"
        f"<p>{e(cta)}</p>\n"
        f'<p style="margin-top:24px;">S pozdravom<br>{e(SK_PODPIS[0])}<br>'
        f'{e(SK_PODPIS[1])}, <a href="{SK_SENDER_WEBSITE}">{e(SK_PODPIS[2])}</a></p>\n'
        f'<p style="font-size:12px;color:#9a9a9a;margin-top:18px;border-top:1px solid #eee;padding-top:12px;">{e(SK_ODHLASENIE)}</p>\n'
        "</div>"
    )

    return {"subject": subject, "body": body, "html_body": html_body, "to_name": name,
            "ab_variant": "sk", "framing": "sk"}


# ─────────────────────────────────────────────────────────────────────────────
# FRANCIE (připravená větev od 12/2026) — značka Sites Pour Vous
# Stejný přístup jako Slovensko: krátké texty psané jako od jednoho člověka,
# bez A/B variant, bez tracking pixelu a bez AI personalizace. Vykání.
#
# Povinné náležitosti podle francouzských pravidel pro obchodní sdělení
# (CNIL, čl. L.34-5 CPCE; oslovujeme podnikatele v souvislosti s jejich
# profesí) nese KAŽDÝ mail včetně obou připomínek, viz fr_mentions():
#   1. kdo píše (jméno, značka, kdo za ní stojí, e-mail, web),
#   2. jednoduché bezplatné odhlášení — odpovědí „STOP“ na mail (stejný
#      princip jako u české a slovenské větve: odhlášení odpovědí),
#   3. odkud adresu máme (veřejně dostupný údaj o podniku).
# ─────────────────────────────────────────────────────────────────────────────
from config import (FR_SENDER_COMPANY, FR_SENDER_EMAIL, FR_SENDER_LEGAL,
                    FR_SENDER_WEBSITE)

# Cena francouzské nabídky: 349 € ročně se vším.
FR_PRIX = ("Le site coûte 349 € par an, tout compris : nom de domaine, "
           "hébergement et modifications. Vous ne payez rien avant la mise en ligne.")
FR_PRIX_RAPPEL = ("Pour rappel, le site coûte 349 € par an, nom de domaine, "
                  "hébergement et modifications compris.")

FR_SIGNATURE = ("Matyáš Vrba", FR_SENDER_COMPANY, FR_SENDER_WEBSITE.replace("https://", ""))

# Odkud adresu máme — podle zdroje kontaktu (main.py: contact_source).
# Neznámý zdroj (např. připomínka z tabulky) = obecná věta.
FR_SOURCES = {
    "rge": "dans l'annuaire public des professionnels RGE (données ouvertes de l'ADEME)",
    "osm": "sur la carte publique OpenStreetMap",
    "web": "sur le site internet de votre entreprise",
}
FR_SOURCE_DEFAUT = ("dans des sources publiques (annuaire professionnel ou "
                    "site internet de votre entreprise)")

# Reálné klientské weby (české) jako reference.
FR_REFERENCES = "elektrodudak.cz"


def fr_a_ville(city: str) -> str:
    """„à Angers“, „au Mans“, „aux Sables-d'Olonne“, „à La Rochelle“.
    Prázdné město = prázdný řetězec (věta se pak obejde bez místa)."""
    c = (city or "").strip()
    if not c:
        return ""
    if c.startswith("Le "):
        return "au " + c[3:]
    if c.startswith("Les "):
        return "aux " + c[4:]
    return "à " + c


def fr_mentions(source: str = "") -> str:
    """Povinná patička francouzského mailu: zdroj adresy, odhlášení, odesílatel."""
    ou = FR_SOURCES.get((source or "").strip().lower(), FR_SOURCE_DEFAUT)
    return (
        f"Vous recevez ce message parce que l'adresse e-mail de votre entreprise est "
        f"publiée {ou}. Je l'utilise uniquement pour vous proposer ce service, en lien "
        f"avec votre activité professionnelle. Pour ne plus recevoir de message de ma "
        f"part, répondez simplement « STOP » à cet e-mail : c'est gratuit, je supprimerai "
        f"vos coordonnées et je ne vous écrirai plus. "
        f"Expéditeur : {FR_SIGNATURE[0]}, {FR_SENDER_COMPANY} ({FR_SENDER_LEGAL}), "
        f"{FR_SENDER_EMAIL}, {FR_SENDER_WEBSITE}"
    )


def fr_subject(name, category) -> str:
    """Předmět francouzského mailu. Tvar „Název – je vous ai préparé une
    maquette…“ je záměrný: send_drafts.py podle něj pozná strojový francouzský
    outreach a vytáhne název."""
    if category == "bez_webu":
        return f"{name} – je vous ai préparé une maquette de site internet"
    return f"{name} – je vous ai préparé une maquette de nouveau site"


def _fr_assemble(odstavce, demo_url, source):
    """Z odstavců složí (plain, html). Odstavec None = místo pro odkaz na ukázku."""
    import html as _html
    e = _html.escape
    podpis_plain = (f"Bien cordialement,\n{FR_SIGNATURE[0]}\n"
                    f"{FR_SIGNATURE[1]}, {FR_SIGNATURE[2]}\n{FR_SENDER_EMAIL}")
    mentions = fr_mentions(source)
    casti, html_casti = ["Bonjour,"], ["<p>Bonjour,</p>\n"]
    for o in odstavce:
        if o is None:
            if demo_url:
                casti.append(demo_url)
                html_casti.append(f'<p><a href="{e(demo_url, quote=True)}">{e(demo_url)}</a></p>\n')
            continue
        casti.append(o)
        html_casti.append(f"<p>{e(o)}</p>\n")
    casti += [podpis_plain, mentions]
    body = "\n\n".join(casti)
    html_body = (
        '<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.7; color: #222; max-width: 680px;">\n'
        + "".join(html_casti)
        + f'<p style="margin-top:24px;">Bien cordialement,<br>{e(FR_SIGNATURE[0])}<br>'
          f'{e(FR_SIGNATURE[1])}, <a href="{FR_SENDER_WEBSITE}">{e(FR_SIGNATURE[2])}</a><br>'
          f'{e(FR_SENDER_EMAIL)}</p>\n'
        + f'<p style="font-size:12px;color:#9a9a9a;margin-top:18px;border-top:1px solid #eee;padding-top:12px;">{e(mentions)}</p>\n'
        + "</div>"
    )
    return body, html_body


def generate_email_fr(restaurant, demo_url="", city=""):
    """Francouzský oslovovací mail (obory *_fr). Oborová slova bere z industries
    (fr_pour_qui, fr_recherche, fr_entreprise, fr_son_nom, fr_references). Dvě
    varianty podle kategorie: bez_webu / spatny_web. Vrací stejný slovník jako
    generate_email()."""
    name = restaurant.get("name", "")
    website = restaurant.get("website", "")
    category = restaurant.get("category", "bez_webu")
    domain = website.replace("https://", "").replace("http://", "").rstrip("/") if website else ""
    if domain.startswith("www."):
        domain = domain[4:]
    ou = fr_a_ville(city)

    ind = get_industry(restaurant.get("industry", "elektrikar_fr"))
    pour_qui = ind.get("fr_pour_qui", "pour les artisans et les indépendants")
    recherche = ind.get("fr_recherche", "des professionnels")
    entreprise = ind.get("fr_entreprise", "votre entreprise")
    son_nom = ind.get("fr_son_nom", "à son nom")
    references = ind.get("fr_references", FR_REFERENCES)

    intro = (f"Je m'appelle Matyáš et je crée des sites internet {pour_qui}. "
             f"En cherchant {recherche}{' ' + ou + ' et aux alentours' if ou else ''}, "
             f"je suis tombé sur {entreprise} ({name})")
    if category == "bez_webu":
        p1 = (f"{intro} et je n'ai pas trouvé de site internet {son_nom}. Je me suis donc "
              f"permis de préparer une maquette pour vous montrer à quoi il pourrait ressembler :")
        p2 = ("Les textes et les photos sont pour l'instant des exemples, je les remplacerais "
              "par les vôtres. Si vous avez déjà un site et qu'il m'a échappé, je vous prie de "
              "m'excuser, n'hésitez pas à me le signaler.")
    else:
        p1 = (f"{intro} et j'ai regardé votre site {domain}. Je pense qu'une version plus "
              f"moderne lui ferait du bien, surtout pour qu'il soit agréable à lire sur un "
              f"téléphone et qu'il se charge vite. Je me suis donc permis de préparer une "
              f"maquette pour vous montrer à quoi pourrait ressembler le nouveau :")
        p2 = ("Les textes et les photos sont pour l'instant des exemples, je les remplacerais "
              "par les vôtres.")
    p3 = (f"Je suis installé en République tchèque, où j'ai réalisé la plupart de mes sites "
          f"jusqu'ici, par exemple {references}, et je commence maintenant à travailler avec "
          f"des professionnels en France. {FR_PRIX}")
    p4 = ("Si cela vous intéresse, il suffit de répondre à cet e-mail et nous verrons "
          "la suite ensemble.")

    body, html_body = _fr_assemble([p1, None, p2, p3, p4], demo_url,
                                   restaurant.get("contact_source", ""))
    return {"subject": fr_subject(name, category), "body": body, "html_body": html_body,
            "to_name": name, "ab_variant": "fr", "framing": "fr"}


def generate_followup_fr(name, demo_url, final=False, source=""):
    """Francouzská připomínka: final=False první (po ~5 dnech), final=True druhá
    a poslední („dernier message“). Vrací (subject, plain, html) jako
    check_followups.make_followup_body()."""
    if not final:
        subject = f"{name} – votre maquette de site est toujours en ligne"
        odstavce = [
            (f"Il y a quelques jours, je vous ai envoyé une maquette de site internet "
             f"préparée pour {name}. Je voulais simplement m'assurer que mon message ne "
             f"s'était pas perdu. La maquette est toujours visible ici :"),
            None,
            ("Si vous avez des questions ou si cela vous intéresse, il suffit de répondre "
             "à cet e-mail. Et si ce n'est pas le bon moment, aucun souci : dites-le-moi "
             "et je ne vous relancerai plus."),
            FR_PRIX_RAPPEL,
        ]
    else:
        subject = f"{name} – dernier message au sujet de votre maquette"
        odstavce = [
            (f"Il y a quelque temps, je vous ai envoyé une maquette de site internet pour "
             f"{name}, puis un rappel. Comme je n'ai pas eu de réponse, j'imagine que ce "
             f"n'est pas d'actualité pour vous, et c'est tout à fait normal."),
            ("Je préfère simplement vous prévenir que je ne garderai pas la maquette en "
             "ligne indéfiniment. Si vous souhaitez y jeter un dernier coup d'œil, la voici :"),
            None,
            ("Si le sujet vous intéresse plus tard, écrivez-moi et je la remettrai en ligne. "
             "Sinon, ceci est mon dernier message : je ne vous écrirai plus."),
        ]
    plain, html = _fr_assemble(odstavce, demo_url, source)
    return subject, plain, html


# ─────────────────────────────────────────────────────────────────────────────
# ŠVÉDSKO (připravená větev od 12/2026) — značka Hemsidor för dig
# Stejný přístup jako Francie: krátké texty psané jako od jednoho člověka,
# bez A/B variant, bez tracking pixelu a bez AI personalizace. Tykání („du“),
# ve švédské obchodní poště běžné.
#
# Náležitosti podle švédského zákona o marketingu (marknadsföringslagen
# 19–20 §§) nese KAŽDÝ mail včetně obou připomínek, viz se_uppgifter():
#   1. kdo píše (jméno, značka, kdo za ní stojí, e-mail, web),
#   2. platná adresa pro bezplatné odhlášení — odpověď „STOPP“ na mail nebo
#      zpráva na adresu schránky, která je v patičce vypsaná,
#   3. odkud adresu máme (veřejně dostupný údaj o podniku).
# ─────────────────────────────────────────────────────────────────────────────
from config import (SE_SENDER_COMPANY, SE_SENDER_EMAIL, SE_SENDER_LEGAL,
                    SE_SENDER_WEBSITE)

# Cena švédské nabídky: 3 990 kr ročně se vším.
SE_PRIS = ("Hemsidan kostar 3 990 kr per år och då ingår allt: domän, webbhotell "
           "och ändringar. Du betalar ingenting förrän sidan är publicerad.")
SE_PRIS_PAMINNELSE = ("Hemsidan kostar som sagt 3 990 kr per år, och då ingår domän, "
                      "webbhotell och ändringar.")

SE_SIGNATURE = ("Matyáš Vrba", SE_SENDER_COMPANY, SE_SENDER_WEBSITE.replace("https://", ""))

# Odkud adresu máme — podle zdroje kontaktu (main.py: contact_source).
# Neznámý zdroj (např. připomínka z tabulky) = obecná věta.
SE_SOURCES = {
    "osm": "på den öppna kartan OpenStreetMap",
    "web": "på företagets hemsida",
}
SE_SOURCE_DEFAULT = "i offentliga källor (den öppna kartan OpenStreetMap eller företagets egen hemsida)"

# Reálné klientské weby (české) jako reference.
SE_REFERENCES = "elektrodudak.cz"


def se_uppgifter(source: str = "") -> str:
    """Patička švédského mailu: zdroj adresy, odhlášení, odesílatel."""
    var = SE_SOURCES.get((source or "").strip().lower(), SE_SOURCE_DEFAULT)
    return (
        f"Du får det här mejlet eftersom företagets e-postadress finns publicerad {var}. "
        f"Jag använder den bara för att berätta om den här tjänsten, som rör din "
        f"verksamhet. Vill du inte ha fler mejl från mig? Svara STOPP på det här mejlet "
        f"eller skriv till {SE_SENDER_EMAIL}, så tar jag bort dina uppgifter och hör inte "
        f"av mig igen. Det kostar ingenting. "
        f"Avsändare: {SE_SIGNATURE[0]}, {SE_SENDER_COMPANY} ({SE_SENDER_LEGAL}), "
        f"{SE_SENDER_EMAIL}, {SE_SENDER_WEBSITE}"
    )


def se_subject(name, category) -> str:
    """Předmět švédského mailu. Tvar „Název – jag har gjort ett förslag på…“
    je záměrný: send_drafts.py podle něj pozná strojový švédský outreach
    a vytáhne název."""
    if category == "bez_webu":
        return f"{name} – jag har gjort ett förslag på hemsida"
    return f"{name} – jag har gjort ett förslag på ny hemsida"


def _se_assemble(odstavce, demo_url, source):
    """Z odstavců složí (plain, html). Odstavec None = místo pro odkaz na ukázku."""
    import html as _html
    e = _html.escape
    podpis_plain = (f"Vänliga hälsningar\n{SE_SIGNATURE[0]}\n"
                    f"{SE_SIGNATURE[1]}, {SE_SIGNATURE[2]}\n{SE_SENDER_EMAIL}")
    uppgifter = se_uppgifter(source)
    casti, html_casti = ["Hej,"], ["<p>Hej,</p>\n"]
    for o in odstavce:
        if o is None:
            if demo_url:
                casti.append(demo_url)
                html_casti.append(f'<p><a href="{e(demo_url, quote=True)}">{e(demo_url)}</a></p>\n')
            continue
        casti.append(o)
        html_casti.append(f"<p>{e(o)}</p>\n")
    casti += [podpis_plain, uppgifter]
    body = "\n\n".join(casti)
    html_body = (
        '<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.7; color: #222; max-width: 680px;">\n'
        + "".join(html_casti)
        + f'<p style="margin-top:24px;">Vänliga hälsningar<br>{e(SE_SIGNATURE[0])}<br>'
          f'{e(SE_SIGNATURE[1])}, <a href="{SE_SENDER_WEBSITE}">{e(SE_SIGNATURE[2])}</a><br>'
          f'{e(SE_SENDER_EMAIL)}</p>\n'
        + f'<p style="font-size:12px;color:#9a9a9a;margin-top:18px;border-top:1px solid #eee;padding-top:12px;">{e(uppgifter)}</p>\n'
        + "</div>"
    )
    return body, html_body


def generate_email_se(restaurant, demo_url="", city=""):
    """Švédský oslovovací mail (obory *_se). Oborová slova bere z industries
    (se_for_vem, se_sokte, se_foretag, se_references). Dvě varianty podle
    kategorie: bez_webu / spatny_web. Vrací stejný slovník jako generate_email()."""
    name = restaurant.get("name", "")
    website = restaurant.get("website", "")
    category = restaurant.get("category", "bez_webu")
    domain = website.replace("https://", "").replace("http://", "").rstrip("/") if website else ""
    if domain.startswith("www."):
        domain = domain[4:]
    mesto = (city or "").strip()

    ind = get_industry(restaurant.get("industry", "elektrikar_se"))
    for_vem = ind.get("se_for_vem", "småföretag")
    sokte = ind.get("se_sokte", "företag")
    foretag = ind.get("se_foretag", "ditt företag")
    references = ind.get("se_references", SE_REFERENCES)

    intro = (f"Jag heter Matyáš och gör hemsidor åt {for_vem}. "
             f"När jag letade efter {sokte}{' i ' + mesto + ' med omnejd' if mesto else ''} "
             f"hittade jag {foretag} ({name})")
    if category == "bez_webu":
        p1 = (f"{intro}, men ingen hemsida. Jag har därför gjort ett förslag på hur "
              f"en sådan skulle kunna se ut:")
        p2 = ("Texterna och bilderna är bara exempel än så länge, dem byter jag ut mot "
              "dina egna. Om du redan har en hemsida som jag har missat ber jag om ursäkt, "
              "säg gärna till i så fall.")
    else:
        p1 = (f"{intro} och tittade på hemsidan {domain}. Jag tror att den skulle må bra "
              f"av en modernare version, framför allt så att den blir lätt att läsa i "
              f"mobilen och laddar snabbt. Jag har därför gjort ett förslag på hur en ny "
              f"skulle kunna se ut:")
        p2 = ("Texterna och bilderna är bara exempel än så länge, dem byter jag ut mot "
              "dina egna.")
    p3 = (f"Jag håller till i Tjeckien, där jag har gjort de flesta av mina hemsidor "
          f"hittills, till exempel {references}, och har nu börjat jobba med företag "
          f"i Sverige. {SE_PRIS}")
    p4 = ("Låter det intressant räcker det att svara på det här mejlet, så tar vi "
          "det därifrån.")

    body, html_body = _se_assemble([p1, None, p2, p3, p4], demo_url,
                                   restaurant.get("contact_source", ""))
    return {"subject": se_subject(name, category), "body": body, "html_body": html_body,
            "to_name": name, "ab_variant": "se", "framing": "se"}


def generate_followup_se(name, demo_url, final=False, source=""):
    """Švédská připomínka: final=False první (po ~5 dnech), final=True druhá
    a poslední („sista mejlet“). Vrací (subject, plain, html) jako
    check_followups.make_followup_body()."""
    if not final:
        subject = f"{name} – förslaget på hemsida ligger kvar"
        odstavce = [
            (f"För några dagar sedan skickade jag ett förslag på hemsida som jag har "
             f"gjort åt {name}. Jag vill bara försäkra mig om att mejlet inte har "
             f"kommit bort. Förslaget ligger kvar här:"),
            None,
            ("Har du frågor eller är intresserad räcker det att svara på det här mejlet. "
             "Och passar det inte just nu är det helt okej, säg bara till så hör jag "
             "inte av mig igen."),
            SE_PRIS_PAMINNELSE,
        ]
    else:
        subject = f"{name} – sista mejlet om förslaget på hemsida"
        odstavce = [
            (f"För ett tag sedan skickade jag ett förslag på hemsida åt {name} och "
             f"sedan en påminnelse. Eftersom jag inte har fått något svar utgår jag "
             f"från att det inte är aktuellt just nu, och det är helt i sin ordning."),
            ("Jag vill bara nämna att förslaget inte kommer att ligga kvar hur länge "
             "som helst. Vill du ta en sista titt finns det här:"),
            None,
            ("Blir det aktuellt längre fram är det bara att höra av sig, så lägger jag "
             "upp det igen. Annars är det här mitt sista mejl, jag hör inte av mig fler "
             "gånger."),
        ]
    plain, html = _se_assemble(odstavce, demo_url, source)
    return subject, plain, html


def nalezy_webu(reasons):
    """Co o webu doopravdy zjistila technická analýza (website_analyzer).

    mobil = chybí viewport, web se na telefonu nepřizpůsobí
    stare = nalezené zastaralé technologie nebo starý rok v patičce
    """
    r = [str(x) for x in (reasons or [])]
    spatne = [x for x in r if x.startswith("❌")]
    return {
        "mobil": any("viewport" in x for x in spatne),
        "stare": any("viewport" not in x for x in spatne),
    }


def problemy_webu(domain, nalezy):
    """Odrážky a nadpis sekce pro podnik, který web má.

    Tvrzení o jejich webu jen tam, kde je analýza potvrdila. Jinak obecně
    platné věty, které nejdou vyvrátit jedním testem rychlosti.
    """
    if not nalezy["mobil"] and not nalezy["stare"]:
        return [
            "přes 70 % lidí dnes hledá z telefonu a rozhoduje se během pár vteřin",
            "zákazník chce hned vidět, co nabízíte, ukázky práce a jak vás kontaktovat",
            "Google a AI vyhledávače dávají přednost rychlým a přehledným webům",
        ], "Na co se dnes u webu hledí"
    body = []
    if nalezy["mobil"]:
        body.append(f"web {domain} není plně přizpůsobený pro mobily – přitom přes 70 % lidí hledá z telefonu")
    if nalezy["stare"]:
        body.append("starší design a technologie snižují pozici ve vyhledávačích Google")
    body.append("zákazník chce hned vidět, co nabízíte, a proč si vybrat právě vás")
    body.append("Google a AI vyhledávače dávají přednost moderním webům s rychlým načítáním")
    return body, "Co je teď problém"


# ─────────────────────────────────────────────────────────────────────────────
# FINSKO (připravená větev od 12/2026) — značka Verkkosivut sinulle
# Stejný přístup jako Francie a Švédsko: krátké texty psané jako od jednoho
# člověka, bez A/B variant, bez tracking pixelu a bez AI personalizace. Podniku
# se vyká v množném čísle („te“, s malým písmenem), což je ve finské obchodní
# poště neznámé firmě zdvořilý a neutrální tvar.
#
# Náležitosti podle finského zákona o službách elektronické komunikace
# (laki sähköisen viestinnän palveluista 917/2014, § 200–202) nese KAŽDÝ mail
# včetně obou připomínek, viz fi_tiedot():
#   1. kdo píše (jméno, značka, kdo za ní stojí, e-mail, web) a že jde
#      o markkinointi (obchodní sdělení musí být jako takové rozpoznatelné),
#   2. snadné a bezplatné odhlášení — odpověď „LOPETA“ na mail nebo zpráva na
#      adresu schránky, která je v patičce vypsaná,
#   3. odkud adresu máme (veřejně dostupný údaj o podniku).
# Název města se ve větě neskloňuje („alueelta Tampere lähikuntineen“): finské
# místní pády jsou nepravidelné (Tampereella × Helsingissä) a automat by je
# pletl.
# ─────────────────────────────────────────────────────────────────────────────
from config import (FI_SENDER_COMPANY, FI_SENDER_EMAIL, FI_SENDER_LEGAL,
                    FI_SENDER_WEBSITE)

# Slovo pro odhlášení: jedno, stejné v mailu, v List-Unsubscribe i v návodu
# pro ruční zápis odhlášených (send_drafts.py, followups_fi.py).
FI_ODHLASENI = "LOPETA"

# Cena finské nabídky: 349 € ročně se vším (stejná jako ve Francii).
FI_HINTA = ("Kotisivut maksavat 349 € vuodessa, ja hintaan sisältyy kaikki: verkkotunnus, "
            "ylläpito ja muutokset. Ette maksa mitään ennen kuin sivut on julkaistu.")
FI_HINTA_MUISTUTUS = ("Kotisivut maksavat edelleen 349 € vuodessa, ja hintaan sisältyvät "
                      "verkkotunnus, ylläpito ja muutokset.")

FI_SIGNATURE = ("Matyáš Vrba", FI_SENDER_COMPANY, FI_SENDER_WEBSITE.replace("https://", ""))

# Odkud adresu máme — podle zdroje kontaktu (main.py: contact_source).
# Neznámý zdroj (např. připomínka z tabulky) = obecná věta.
FI_SOURCES = {
    "osm": "avoimessa OpenStreetMap-kartassa",
    "web": "yrityksenne kotisivuilla",
}
FI_SOURCE_DEFAULT = "julkisissa lähteissä (avoimessa OpenStreetMap-kartassa tai yrityksenne omilla kotisivuilla)"

# Reálné klientské weby (české) jako reference.
FI_REFERENCES = "elektrodudak.cz"


def fi_tiedot(source: str = "") -> str:
    """Patička finského mailu: zdroj adresy, odhlášení, odesílatel."""
    missa = FI_SOURCES.get((source or "").strip().lower(), FI_SOURCE_DEFAULT)
    return (
        f"Saatte tämän viestin, koska yrityksenne sähköpostiosoite on nähtävillä {missa}. "
        f"Käytän osoitetta vain kertoakseni tästä palvelusta, joka liittyy yrityksenne "
        f"toimintaan. Tämä on markkinointiviesti. Jos ette halua minulta enempää "
        f"viestejä, vastatkaa tähän viestiin {FI_ODHLASENI} tai kirjoittakaa osoitteeseen "
        f"{FI_SENDER_EMAIL}, niin poistan tietonne enkä ota enää yhteyttä. Se ei maksa mitään. "
        f"Lähettäjä: {FI_SIGNATURE[0]}, {FI_SENDER_COMPANY} ({FI_SENDER_LEGAL}), "
        f"{FI_SENDER_EMAIL}, {FI_SENDER_WEBSITE}"
    )


def fi_subject(name, category) -> str:
    """Předmět finského mailu. Tvar „Název – tein ehdotuksen…“ je záměrný:
    send_drafts.py podle něj pozná strojový finský outreach a vytáhne název."""
    if category == "bez_webu":
        return f"{name} – tein ehdotuksen kotisivuista"
    return f"{name} – tein ehdotuksen uusista kotisivuista"


def _fi_assemble(odstavce, demo_url, source):
    """Z odstavců složí (plain, html). Odstavec None = místo pro odkaz na ukázku."""
    import html as _html
    e = _html.escape
    podpis_plain = (f"Ystävällisin terveisin\n{FI_SIGNATURE[0]}\n"
                    f"{FI_SIGNATURE[1]}, {FI_SIGNATURE[2]}\n{FI_SENDER_EMAIL}")
    tiedot = fi_tiedot(source)
    casti, html_casti = ["Hei,"], ["<p>Hei,</p>\n"]
    for o in odstavce:
        if o is None:
            if demo_url:
                casti.append(demo_url)
                html_casti.append(f'<p><a href="{e(demo_url, quote=True)}">{e(demo_url)}</a></p>\n')
            continue
        casti.append(o)
        html_casti.append(f"<p>{e(o)}</p>\n")
    casti += [podpis_plain, tiedot]
    body = "\n\n".join(casti)
    html_body = (
        '<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.7; color: #222; max-width: 680px;">\n'
        + "".join(html_casti)
        + f'<p style="margin-top:24px;">Ystävällisin terveisin<br>{e(FI_SIGNATURE[0])}<br>'
          f'{e(FI_SIGNATURE[1])}, <a href="{FI_SENDER_WEBSITE}">{e(FI_SIGNATURE[2])}</a><br>'
          f'{e(FI_SENDER_EMAIL)}</p>\n'
        + f'<p style="font-size:12px;color:#9a9a9a;margin-top:18px;border-top:1px solid #eee;padding-top:12px;">{e(tiedot)}</p>\n'
        + "</div>"
    )
    return body, html_body


def generate_email_fi(restaurant, demo_url="", city=""):
    """Finský oslovovací mail (obory *_fi). Oborová slova bere z industries
    (fi_for_vem, fi_sokte, fi_foretag, fi_references). Dvě varianty podle
    kategorie: bez_webu / spatny_web. Vrací stejný slovník jako generate_email()."""
    name = restaurant.get("name", "")
    website = restaurant.get("website", "")
    category = restaurant.get("category", "bez_webu")
    domain = website.replace("https://", "").replace("http://", "").rstrip("/") if website else ""
    if domain.startswith("www."):
        domain = domain[4:]
    mesto = (city or "").strip()

    ind = get_industry(restaurant.get("industry", "elektrikar_fi"))
    for_vem = ind.get("fi_for_vem", "pienyrityksille")
    sokte = ind.get("fi_sokte", "yrityksiä")
    foretag = ind.get("fi_foretag", "yrityksenne")
    references = ind.get("fi_references", FI_REFERENCES)

    intro = (f"Olen Matyáš ja teen kotisivuja {for_vem}. "
             f"Etsin {sokte}{' alueelta ' + mesto + ' lähikuntineen' if mesto else ''} "
             f"ja löysin {foretag} ({name})")
    if category == "bez_webu":
        p1 = (f"{intro}, mutta en löytänyt kotisivujanne. Tein siksi ehdotuksen "
              f"siitä, miltä ne voisivat näyttää:")
        p2 = ("Tekstit ja kuvat ovat toistaiseksi vain esimerkkejä, ja vaihdan ne teidän "
              "omiinne. Jos teillä on jo kotisivut ja ne jäivät minulta huomaamatta, "
              "pahoittelen. Kertokaa siinä tapauksessa, niin tiedän.")
    else:
        p1 = (f"{intro} sekä kotisivunne osoitteessa {domain}. Uskon, että sivut hyötyisivät "
              f"uudemmasta versiosta, ennen kaikkea siksi, että ne olisi helppo lukea "
              f"puhelimella ja ne latautuisivat nopeasti. Tein siksi ehdotuksen siitä, "
              f"miltä uudet sivut voisivat näyttää:")
        p2 = ("Tekstit ja kuvat ovat toistaiseksi vain esimerkkejä, ja vaihdan ne teidän "
              "omiinne.")
    p3 = (f"Toimin Tšekissä, missä olen tehnyt tähän mennessä suurimman osan "
          f"kotisivuistani, esimerkiksi {references}, ja olen nyt alkanut tehdä töitä "
          f"myös suomalaisten yritysten kanssa. {FI_HINTA}")
    p4 = ("Jos ehdotus kiinnostaa, riittää, että vastaatte tähän viestiin, niin "
          "jatketaan siitä.")

    body, html_body = _fi_assemble([p1, None, p2, p3, p4], demo_url,
                                   restaurant.get("contact_source", ""))
    return {"subject": fi_subject(name, category), "body": body, "html_body": html_body,
            "to_name": name, "ab_variant": "fi", "framing": "fi"}


def generate_followup_fi(name, demo_url, final=False, source=""):
    """Finská připomínka: final=False první (po ~5 dnech), final=True druhá
    a poslední („viimeinen viesti“). Vrací (subject, plain, html) jako
    check_followups.make_followup_body()."""
    if not final:
        subject = f"{name} – ehdotus kotisivuista on yhä nähtävillä"
        odstavce = [
            (f"Lähetin muutama päivä sitten ehdotuksen kotisivuista, jonka tein "
             f"yritykselle {name}. Haluan vain varmistaa, ettei viesti jäänyt "
             f"huomaamatta. Ehdotus on yhä nähtävillä täällä:"),
            None,
            ("Jos teillä on kysyttävää tai ehdotus kiinnostaa, riittää, että vastaatte "
             "tähän viestiin. Ja jos asia ei ole nyt ajankohtainen, sekin on täysin "
             "ymmärrettävää. Kertokaa vain, niin en ota enää yhteyttä."),
            FI_HINTA_MUISTUTUS,
        ]
    else:
        subject = f"{name} – viimeinen viesti kotisivuehdotuksesta"
        odstavce = [
            (f"Lähetin jokin aika sitten ehdotuksen kotisivuista yritykselle {name} "
             f"ja sen jälkeen muistutuksen. Koska en ole saanut vastausta, oletan, "
             f"ettei asia ole nyt ajankohtainen, ja se on täysin ymmärrettävää."),
            ("Haluan vain mainita, ettei ehdotus ole nähtävillä loputtomiin. Jos "
             "haluatte vielä vilkaista sitä, se löytyy täältä:"),
            None,
            ("Jos asia tulee ajankohtaiseksi myöhemmin, ottakaa vain yhteyttä, niin "
             "laitan ehdotuksen uudelleen esille. Muuten tämä on viimeinen viestini, "
             "enkä ota enää yhteyttä."),
        ]
    plain, html = _fi_assemble(odstavce, demo_url, source)
    return subject, plain, html


def generate_email(restaurant, demo_url="", city="Praha"):
    # Slovenský trh má vlastní texty; česká větev níž se ho netýká.
    if market_of(restaurant.get("industry", "")) == "sk":
        return generate_email_sk(restaurant, demo_url=demo_url, city=city)
    # Francouzský trh totéž.
    if market_of(restaurant.get("industry", "")) == "fr":
        return generate_email_fr(restaurant, demo_url=demo_url, city=city)
    # Švédský trh také.
    if market_of(restaurant.get("industry", "")) == "se":
        return generate_email_se(restaurant, demo_url=demo_url, city=city)
    # Finský trh také.
    if market_of(restaurant.get("industry", "")) == "fi":
        return generate_email_fi(restaurant, demo_url=demo_url, city=city)
    name = restaurant.get("name", "")
    website = restaurant.get("website", "")
    category = restaurant.get("category", "bez_webu")
    industry_key = restaurant.get("industry", "restaurace")
    slug = restaurant.get("slug", "")
    ind = get_industry(industry_key)
    ind_name_gen = ind.get("name_genitive_pl", "podniky")  # "restaurací", "kaváren"...
    domain = website.replace("https://", "").replace("http://", "").rstrip("/") if website else ""

    # ── A/B FRAMING (50/50, stabilní podle příjemce) ──
    # osobní = "Matyáš + Kryštof" (ich-forma) · agentura = "StránkyProVás,
    # česká agentura" (my-forma, bez jmen). Fallback kopíruje ai_email.
    _seed = (restaurant.get("email") or domain or name or "").lower()
    osobni = int(hashlib.md5(_seed.encode("utf-8")).hexdigest(), 16) % 2 == 0
    framing = "osobní" if osobni else "agentura"
    signer = SENDER_NAME if osobni else "tým StránkyProVás"
    demo_verb = "jsem rovnou připravil" if osobni else "jsme rovnou připravili"

    subject, ab_variant = pick_subject(name, category)
    rating_note = _rating_note(restaurant, category)
    texts = INDUSTRY_TEXTS.get(industry_key, INDUSTRY_TEXTS["restaurace"])
    portfolio = PORTFOLIO_BY_INDUSTRY.get(industry_key, PORTFOLIO_BY_INDUSTRY["restaurace"])
    city_loc = city_in_locative(city)

    # Intro odstavec — A/B framing: osobní (ich) vs agentura (my)
    kdo = ("jmenuju se Matyáš a s mým kamarádem Kryštofem už několik let vytváříme moderní weby"
           if osobni else
           "jsme StránkyProVás — česká agentura, která už několik let tvoří moderní weby")
    if category == "bez_webu":
        if osobni:
            intro = (
                f"Dobrý den,\n\n"
                f"{kdo} pro {ind_name_gen} v Česku. Díval jsem se na {name}{' ' + city_loc if city_loc else ''} a napadlo mě, "
                f"že byste hodně získali jednoduchým, ale moderním vlastním webem, který bude prodávat "
                f"to, co děláte skvěle – ne jen jako zápis v katalozích a na sociálních sítích, "
                f"ale jako funkční základ podnikání.{rating_note}\n\n"
                f"(Vlastní web jsem k vám nikde nedohledal — jestli ho máte a já ho "
                f"jen přehlédl, omlouvám se a klidně mě opravte; v tom případě se "
                f"můžeme pobavit spíš o jeho modernizaci.)"
            )
        else:
            intro = (
                f"Dobrý den,\n\n"
                f"{kdo} pro {ind_name_gen} v Česku. Dívali jsme se na {name}{' ' + city_loc if city_loc else ''} a napadlo nás, "
                f"že byste hodně získali jednoduchým, ale moderním vlastním webem, který bude prodávat "
                f"to, co děláte skvěle – ne jen jako zápis v katalozích a na sociálních sítích, "
                f"ale jako funkční základ podnikání.{rating_note}\n\n"
                f"(Vlastní web jsme u vás nikde nedohledali — jestli ho máte a my ho "
                f"jen přehlédli, omlouváme se a klidně nás opravte; v tom případě se "
                f"můžeme pobavit spíš o jeho modernizaci.)"
            )
    else:
        # 15. 12. 2026: o mobilech a starých technologiích píšeme jen tomu, u koho
        # to analýza opravdu našla (Florance Znojmo dostala „není pro mobily“
        # k měsíc starému webu, který v mobilním testu Googlu vychází na 91–100).
        nalezy = nalezy_webu(restaurant.get("reasons"))
        cil = ("aby lépe fungoval na mobilech, rychleji se načítal a výš se zobrazoval ve vyhledávačích"
               if nalezy["mobil"] else
               "aby na první pohled ukázal, co děláte, a přivedl vám víc zákazníků z vyhledávačů")
        if osobni:
            intro = (
                f"Dobrý den,\n\n"
                f"{kdo} pro {ind_name_gen} v Česku. Díval jsem se na váš web {domain} a napadlo mě, "
                f"že by zasloužil modernizaci – {cil}.{rating_note}"
            )
        else:
            intro = (
                f"Dobrý den,\n\n"
                f"{kdo} pro {ind_name_gen} v Česku. Dívali jsme se na váš web {domain} a napadlo nás, "
                f"že by zasloužil modernizaci – {cil}.{rating_note}"
            )

    # Sekce problémů
    if category == "bez_webu":
        problems = texts["problemy_bez_webu"]
        problems_title = "Co je teď problém"
    else:
        problems, problems_title = problemy_webu(domain, nalezy)
    problems_formatted = "\n".join(f"• {p}" for p in problems[:4])

    problems_section = f"{problems_title}\n{problems_formatted}"

    # Sekce řešení
    reseni = texts["reseni"]
    reseni_formatted = "\n".join(f"• {r}" for r in reseni)
    reseni_section = f"Jak to vyřešíme\n{reseni_formatted}"

    # Sekce přínosů
    prinosy = texts["prinosy"]
    prinosy_formatted = "\n".join(f"• {p}" for p in prinosy)
    prinosy_section = f"Co to přinese\n{prinosy_formatted}"

    # Demo odkaz
    ref_sentence = REFERENCE_SENTENCE_BY_INDUSTRY.get(
        industry_key, f"Naše poslední projekty jsou například {portfolio}.")
    ref_url = industry_reference_url(industry_key)
    ref_more = f"Další hotové weby z podobného oboru si můžete proklikat na {ref_url}"
    ref_more_html = (f'Další hotové weby z podobného oboru si můžete proklikat '
                     f'<a href="{ref_url}">v našich referencích</a>.')
    if demo_url:
        demo_section = (
            f"{ref_sentence} {ref_more}\n\n"
            f"Pro ukázku {demo_verb}, jak by nový web {name} mohl vypadat:\n"
            f"→ {demo_url}\n"
            f"Texty z ukázky jsou samozřejmě vaše, fotky vyměníme za vaše vlastní."
        )
    else:
        demo_section = f"{ref_sentence} {ref_more}"

    # CTA. Cenu do studeného mailu schválně nepíšeme (rozhodnuto 5. 8. 2026) –
    # řeší se až v odpovědi, kdy je o čem mluvit. HTML verze cta_section přebírá.
    cta_section = (
        f"{'Rád vám k tomu řeknu víc' if osobni else 'Rádi vám k tomu řekneme víc'} – hodí se vám krátký hovor v úterý nebo ve středu "
        f"dopoledne? Stačí odpovědět na tento e-mail. 🙂"
    )

    # Odkaz na oborovou podstránku (malý, u podpisu)
    sub_url, sub_label = industry_subpage(industry_key)
    subpage_note = f"Co všechno děláme pro {sub_label}, najdete na {sub_url}"

    # Podpis
    signature = f"S přátelským pozdravem,\n{signer}\n{SENDER_COMPANY} | {SENDER_WEBSITE} | IČ 23572400"

    optout = ("Pokud si další e-maily ode mě nepřejete, napište prosím „odhlásit“ a víc vás kontaktovat nebudu."
              if osobni else
              "Pokud si další e-maily od nás nepřejete, napište prosím „odhlásit“ a víc vás kontaktovat nebudeme.")

    body = "\n\n".join([
        intro,
        problems_section,
        reseni_section,
        prinosy_section,
        demo_section,
        cta_section,
        subpage_note,
        signature,
        optout,
    ])

    # HTML verze
    def to_html_block(text):
        return text.replace("•", "•").replace("\n", "<br>")

    intro_html = intro.replace("\n\n", "</p><p>").replace("\n", "<br>")

    if demo_url:
        demo_html = (
            f"{ref_sentence} {ref_more_html}<br><br>"
            f"Pro ukázku {demo_verb}, jak by nový web {name} mohl vypadat:<br>"
            # Přímý odkaz na demo – žádný redirect. Klient v dřívějším obalu přes
            # Apps Script (`_click_tracking_url`) viděl dlouhou script.google.com
            # adresu, což působilo neduvěryhodně. Otevření mailu se pořád měří
            # tracking pixelem níž; měření prokliku jsme kvůli čistému odkazu obětovali.
            f'→ <a href="{demo_url}">{demo_url}</a><br>'
            f"Texty z ukázky jsou samozřejmě vaše, fotky vyměníme za vaše vlastní."
        )
    else:
        demo_html = f"{ref_sentence} {ref_more_html}"

    pixel = _tracking_pixel_html(slug)
    html_body = f"""<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.7; color: #222; max-width: 680px;">
<p>{intro_html}</p>
<p><strong>{problems_title}</strong><br>{problems_formatted.replace(chr(10), '<br>')}</p>
<p><strong>Jak to vyřešíme</strong><br>{reseni_formatted.replace(chr(10), '<br>')}</p>
<p><strong>Co to přinese</strong><br>{prinosy_formatted.replace(chr(10), '<br>')}</p>
<p>{demo_html}</p>
<p>{cta_section.replace(chr(10)+chr(10), '</p><p>').replace(chr(10), '<br>')}</p>
<p style="font-size:13px;color:#8a8a8a;">Co všechno děláme pro {sub_label}: <a href="{sub_url}" style="color:#8f6230;">{sub_url.replace("https://", "").rstrip("/")}</a></p>
<p style="margin-top:24px;">S přátelským pozdravem,<br><strong>{signer}</strong><br>
<a href="{SENDER_WEBSITE}">{SENDER_COMPANY}</a></p>
<p style="font-size:12px;color:#9a9a9a;margin-top:18px;border-top:1px solid #eee;padding-top:12px;">StránkyProVás · IČ&nbsp;23572400 · Pokud si další e-maily nepřejete, odpovězte „odhlásit“ a víc vás kontaktovat {"nebudu" if osobni else "nebudeme"}.</p>
{pixel}
</div>"""

    return {"subject": subject, "body": body, "html_body": html_body, "to_name": name, "ab_variant": framing, "framing": framing}


def generate_followup_email(name, demo_url):
    """
    Krátký follow-up email pro podniky, které neodpověděly na první email.
    """
    subject = f"Viděl/a jste ukázku webu, {name}?"

    body = (
        f"Dobrý den,\n\n"
        f"posílám jen krátké připomenutí – před pár dny jsem vám poslal ukázku webu "
        f"pro {name}: {demo_url}\n\n"
        f"Kdyby vás to zajímalo nebo měli jakýkoliv dotaz, stačí odpovědět na tento e-mail.\n"
        f"A pokud teď není vhodná doba, klidně to nechte být – ozvat se můžete kdykoliv později.\n\n"
        f"S pozdravem,\n"
        f"{SENDER_NAME}\n"
        f"{SENDER_COMPANY}\n\n"
        f"Pokud si další e-maily ode mě nepřejete, napište prosím „odhlásit“ a víc vás kontaktovat nebudu."
    )

    html_body = (
        f'<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.7; color: #222; max-width: 680px;">'
        f"<p>Dobrý den,</p>"
        f"<p>posílám jen krátké připomenutí – před pár dny jsem vám poslal ukázku webu "
        f'pro {name}: <a href="{demo_url}">{demo_url}</a></p>'
        f"<p>Kdyby vás to zajímalo nebo měli jakýkoliv dotaz, stačí odpovědět na tento e-mail. "
        f"A pokud teď není vhodná doba, klidně to nechte být – ozvat se můžete kdykoliv později.</p>"
        f"<p>S pozdravem,<br>"
        f"<strong>{SENDER_NAME}</strong><br>"
        f'<a href="{SENDER_WEBSITE}">{SENDER_COMPANY}</a></p>'
        f'<p style="font-size:12px;color:#9a9a9a;margin-top:16px;">Pokud si další e-maily nepřejete, odpovězte „odhlásit“ a víc vás kontaktovat nebudu.</p>'
        f"</div>"
    )

    return {"subject": subject, "body": body, "html_body": html_body}


if __name__ == "__main__":
    test = {
        "name": "Kavárna U Mostu",
        "website": "",
        "category": "bez_webu",
        "industry": "kavarna",
        "slug": "kavarna-u-mostu",
    }
    result = generate_email(test, demo_url="https://strankyprovas.github.io/restaurace/kavarna-u-mostu/", city="Brno")
    print("PŘEDMĚT:", result["subject"])
    print()
    print(result["body"])
