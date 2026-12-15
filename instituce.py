"""Filtr institucí: školy, nemocnice, úřady, univerzity, neziskovky.

Vyhledávání podle oboru (hlavně logoped, psycholog, fyzioterapie) vrací i školy
a nemocniční pracoviště. O webu tam nerozhoduje ten, komu mail přijde, takže je
to promarněný mail — a instituce ho spíš označí jako spam, což kazí
doručitelnost i pro ostatní. 28. 11. 2026 takhle odešla nabídka ZŠ a MŠ
Ostřešany, logopedii FN Motol a Ústřední vojenské nemocnici.

Raději vyřadit o pár firem víc než poslat nabídku škole.
"""
import re
import unicodedata

# Doména končí na… (instituce s vlastní doménou)
_DOMENY_KONEC = (
    ".gov.cz", ".edu", "fnmotol.cz", "uvn.cz", "fnbrno.cz", "fnol.cz", "fnhk.cz",
    "fnplzen.cz", "fno.cz", "vfn.cz", "ikem.cz", "fnusa.cz", "ftn.cz", "bulovka.cz",
    "fnkv.cz", "homolka.cz", "nemlib.cz", "cuni.cz", "muni.cz", "vut.cz", "vutbr.cz",
    "upol.cz", "cvut.cz", "zcu.cz", "osu.cz", "vsb.cz", "utb.cz", "jcu.cz", "ujep.cz",
    "justice.cz", "policie.cz", "pcr.cz", "army.cz", "mvcr.cz", "charita.cz",
)
# Kdekoli v doméně
_DOMENY_OBSAHUJE = ("nemocnice", "nemocnic", "hospital", "fakultni", "gymnazium",
                    "univerzita", "charita", "diakonie", "hasici")
# Začátek domény: zsostresany.cz, mschyne.cz, zus-…, mesto-…, obec…
_DOMENA_ZACATEK = re.compile(
    r"^(zs|ms|zsms|mszs|zsamszs|zus|sos|sou|gym|skola|skolka|skolni|materska|ddm|"
    r"mesto|mestys|obec|ou|mu|urad|kraj)[a-z0-9-]{3,}\."
)
# Zkratky jako samostatná slova v názvu podniku
_NAZEV_SLOVA = re.compile(
    r"\b(zs|zus|ddm|ppp|fnmh|zsams|msazs)\b"
)
# „MŠ“ a „FN“ jsou i běžné zkratky firem (MS Elektro s.r.o.), proto platí jen
# na začátku názvu a jen když nejde o obchodní společnost.
_NAZEV_ZACATEK = re.compile(r"^(ms|fn|sos|sou|vos|spc|svp) ")
_FIRMA = re.compile(r"\b(s r o|spol|a s|v o s|k s)\b")
_NAZEV_OBSAHUJE = (
    "zakladni skola", "materska skola", "stredni skola", "zakladni umelecka",
    "gymnazium", "univerzita", "fakulta ", "fakultni", "nemocnice", "hospital",
    "mestsky urad", "obecni urad", "krajsky urad", "urad prace", "ministerstvo",
    "magistrat", "pedagogicko", "pedagogicke centrum", "detsky domov",
    "dum deti", "ustav socialni", "socialnich sluzeb", "armad", "vojensk",
    "policie", "hasicsk", "charita", "diakonie", "prispevkova organizace",
)

# ── Slovensko ────────────────────────────────────────────────────────────────
# Platí JEN při market="sk" (česká větev se nemění). České seznamy výš se pro
# slovenský trh uplatní také — velká část slov je stejná (univerzita,
# ministerstvo, gymnazium, materska skola, mestsky urad, charita…).
_SK_DOMENY_KONEC = (
    ".gov.sk", ".edu.sk", "minv.sk", "uniba.sk", "upjs.sk", "ukf.sk", "umb.sk",
    "truni.sk", "unipo.sk", "tuke.sk", "stuba.sk", "uniza.sk", "ku.sk", "ucm.sk",
    "tnuni.sk", "euba.sk", "szu.sk", "uvlf.sk", "sav.sk", "unm.sk", "unb.sk",
    "nou.sk", "nusch.sk", "charita.sk", "upsvr.sk", "vucpo.sk", "vucke.sk",
)
_SK_DOMENY_OBSAHUJE = ("nemocnica", "poliklinika", "fnsp", "cpppap", "upsvar",
                       "diakonia", "vuc.sk")
# cppba.sk, cpppap-nitra.sk, scpp…, mesto-…, obec…
_SK_DOMENA_ZACATEK = re.compile(
    r"^(cpp|cppp|cpppap|scpp|cspp|szs)[a-z0-9-]{2,}\.sk$"
)
_SK_NAZEV_SLOVA = re.compile(
    r"\b(cpp|cppp|cpppap|scpp|cspp|fnsp|nsp|upsvar|upsvr|dss|cdr|vuc|szs)\b"
)
_SK_NAZEV_ZACATEK = re.compile(r"^(obec|mesto|mestska cast|fn|ms|ss) ")
_SK_NAZEV_OBSAHUJE = (
    "zakladna skola", "stredna skola", "stredna odborna", "spojena skola",
    "zakladna umelecka", "skola ", "skolsky", "skolske ",
    "nemocnica", "poliklinika", "fakultna", "liecebna", "psychiatricka liecebna",
    "obecny urad", "okresny urad", "urad prace", "urad verejneho",
    "samospravny kraj", "mestsky urad", "magistrat",
    "centrum pedagogicko", "pedagogicko psychologick", "centrum poradenstva a prevencie",
    "specialnopedagogick", "specialno pedagogick", "specialne pedagogick",
    "centrum pre deti a rodiny", "detsky domov", "domov socialnych", "socialnych sluzieb",
    "zariadenie socialnych", "centrum socialnych", "vyskumny ustav",
    "policajn", "policia", "hasicsk", "ozbrojen", "vazensk", "justicn",
    "diakonia", "rozpoctova organizacia", "neziskova organizacia",
    # 4. 12. 2026: první běh pustil „Psychosociálne centrum mestská príspevková
    # org." a „Súkromné centrum špeciálno-pedagogického poradenstva".
    "prispevkova org", "rozpoctova org", "pedagogickeho poradenstva",
    "specialno-pedagogick",
)


# ── Francie ──────────────────────────────────────────────────────────────────
# Platí JEN při market="fr" (česká ani slovenská větev se nemění).
_FR_DOMENY_KONEC = (".gouv.fr", ".edu", "ameli.fr", "urssaf.fr", "francetravail.fr",
                    "pole-emploi.fr", "caf.fr", "laposte.fr", "sncf.fr", "aphp.fr",
                    "cma-france.fr", "cci.fr", "croix-rouge.fr")
_FR_DOMENY_OBSAHUJE = ("mairie", "hopital", "hopitaux", "clinique", "universite",
                       "lycee", "college-", "ehpad", "prefecture", "departement",
                       "agglo", "metropole", "ccas")
# ac-rennes.fr, univ-lyon1.fr, chu-angers.fr, ville-xy.fr, mairie-xy.fr
_FR_DOMENA_ZACATEK = re.compile(
    r"^(ac|univ|chu|chru|ville|mairie|sdis|ghu|ght)-[a-z0-9-]{2,}\.fr$"
)
_FR_NAZEV_SLOVA = re.compile(
    r"(chu|chru|ccas|ehpad|sdis|caf|cpam|ime|esat|crous|greta|afpa|cfa)"
)
_FR_NAZEV_ZACATEK = re.compile(r"^(mairie|commune|ville|lycee|college|ecole|hopital|clinique) ")
_FR_NAZEV_OBSAHUJE = (
    "mairie de", "hotel de ville", "communaute de communes", "communaute d agglomeration",
    "conseil departemental", "conseil regional", "prefecture", "sous prefecture",
    "ecole primaire", "ecole maternelle", "ecole elementaire", "groupe scolaire",
    "lycee ", "college ", "universite", "faculte", "institut universitaire",
    "centre hospitalier", "hopital", "hopitaux", "polyclinique", "maison de retraite",
    "maison de sante", "centre communal", "centre social", "office de tourisme",
    "chambre de metiers", "chambre de commerce", "chambre d agriculture",
    "gendarmerie", "police nationale", "police municipale", "sapeurs pompiers",
    "france travail", "pole emploi", "mission locale", "croix rouge", "secours populaire",
    "secours catholique", "restos du coeur", "etablissement public", "service public",
    "association ", "fondation ",
)


# ── Švédsko ──────────────────────────────────────────────────────────────────
# Platí JEN při market="se" (česká, slovenská ani francouzská větev se nemění).
_SE_DOMENY_KONEC = ("regeringen.se", "riksdagen.se", "skatteverket.se", "polisen.se",
                    "forsakringskassan.se", "arbetsformedlingen.se", "svenskakyrkan.se",
                    "1177.se", "folktandvarden.se", "rodakorset.se", "redcross.se",
                    "lansstyrelsen.se", "postnord.se", "sj.se", "trafikverket.se",
                    "migrationsverket.se", "kronofogden.se", ".edu")
_SE_DOMENY_OBSAHUJE = ("kommun", "landsting", "sjukhus", "vardcentral", "halsocentral",
                       "universitet", "hogskola", "gymnasi", "folktandvard", "bibliotek",
                       "forsamling", "pastorat", "raddningstjanst")
# regionstockholm.se, regionhalland.se, region-gavleborg.se (ne „regionbygg“:
# za „region“ musí být rovnou název kraje, proto výčet nejčastějších tvarů)
_SE_DOMENA_ZACATEK = re.compile(
    r"^(region-?(stockholm|uppsala|sormland|ostergotland|jonkopings?lan|jkpg|kronoberg|"
    r"kalmar|gotland|blekinge|skane|halland|varmland|orebrolan|vastmanland|dalarna|"
    r"gavleborg|vasternorrland|jamtlandharjedalen|jh|vasterbotten|norrbotten)|vgregion|"
    r"lg|ltu|liu|lnu|slu|kth|hb|hig|his|hkr|mdu|miun|umu|oru|kau|gu|su|uu|lu)\.se$"
)
_SE_NAZEV_SLOVA = re.compile(r"\b(svt|sr|csn|smhi|msb)\b")
_SE_NAZEV_ZACATEK = re.compile(
    r"^(region|kommun|landsting|lansstyrelsen|polisen|forskola|forskolan|skola|skolan|"
    r"gymnasium|gymnasiet|sjukhus|sjukhuset|vardcentral|vardcentralen|bibliotek|biblioteket) "
)
_SE_NAZEV_OBSAHUJE = (
    " kommun ", "kommunhus", "stadshus", "landsting", "lansstyrelse", "kommunalforbund",
    "grundskola", "gymnasieskola", "gymnasium ", "gymnasiet ", "forskola ", "folkhogskola", "hogskola",
    "universitet", "komvux", "kulturskola", "sjukhus", "lasarett", "vardcentral",
    "halsocentral", "folktandvard", "aldreboende", "vard och omsorgsboende", "hemtjanst",
    "bibliotek", "svenska kyrkan", "forsamling", "pastorat", "polisen", "raddningstjanst",
    "arbetsformedlingen", "forsakringskassan", "skatteverket", "migrationsverket",
    "roda korset", "stadsmission", "fralsningsarmen", "ideell forening", "idrottsforening",
    "bostadsrattsforening", "hembygdsforening", "stiftelsen ", "myndighet",
)


# ── Finsko ───────────────────────────────────────────────────────────────────
# Platí JEN při market="fi" (ostatní větve se nemění). Pozor na krátká slova:
# „kunta“ a „koulu“ se v doménách NEHLEDAJÍ, protože by chytla i běžné firmy
# (kuntohoito, kuntosali, koulutettu hieroja).
_FI_DOMENY_KONEC = ("valtioneuvosto.fi", "eduskunta.fi", "gov.fi", "suomi.fi", "vero.fi",
                    "poliisi.fi", "kela.fi", "te-palvelut.fi", "tyomarkkinatori.fi",
                    "evl.fi", "ort.fi", "punainenristi.fi", "redcross.fi", "posti.fi",
                    "vr.fi", "migri.fi", "ely-keskus.fi", "avi.fi", "traficom.fi",
                    "tukes.fi", "thl.fi", "hus.fi", "pirha.fi", "varha.fi", "pohde.fi",
                    "keusote.fi", "luvn.fi", "siunsote.fi", "hyvaks.fi", "soite.fi",
                    "lapha.fi", "kymenhva.fi", "ekhva.fi", "paijatha.fi", "omahame.fi",
                    "hel.fi", "espoo.fi", "vantaa.fi", "tampere.fi", "turku.fi", "ouka.fi",
                    "jyvaskyla.fi", "lahti.fi", "kuopio.fi", "pori.fi", ".edu")
_FI_DOMENY_OBSAHUJE = ("kaupunki", "seurakunta", "seurakunnat", "sairaala", "terveyskeskus",
                       "terveysasema", "hyvinvointialue", "yliopisto", "ammattikorkeakoulu",
                       "ammattiopisto", "kansalaisopisto", "kirjasto", "pelastuslaitos",
                       "forsamling", "sjukhus")
# vysoké školy a univerzity (helsinki.fi je univerzita, město má hel.fi)
_FI_DOMENA_ZACATEK = re.compile(
    r"^(helsinki|aalto|tuni|utu|oulu|uef|jyu|abo|uwasa|lut|ulapland|hanken|uniarts|"
    r"metropolia|laurea|haaga-helia|tamk|turkuamk|oamk|savonia|jamk|xamk|seamk|vamk|"
    r"novia|arcada|hamk|lab|karelia|centria|samk|lapinamk|kamk|diak|humak)\.fi$"
)
_FI_NAZEV_SLOVA = re.compile(r"\b(yle|kela|thl|tukes)\b")
_FI_NAZEV_ZACATEK = re.compile(
    r"^(hyvinvointialue|poliisi|kirjasto|paivakoti|peruskoulu|koulu|lukio|sairaala|"
    r"terveyskeskus|terveysasema|seurakunta) "
)
_FI_NAZEV_OBSAHUJE = (
    " kaupunki ", " kunta ", "kaupungintalo", "kunnantalo", "kuntayhtyma", "hyvinvointialue",
    "peruskoulu", " koulu ", "lukio", "ammattiopisto", "ammattikorkeakoulu", "yliopisto",
    "kansalaisopisto", "musiikkiopisto", "paivakoti", "sairaala", "terveyskeskus",
    "terveysasema", "hammashoitola", "palvelukeskus", "vanhainkoti", "kotihoito",
    "kirjasto", "seurakunta", "seurakunn", "poliisi", "pelastuslaitos",
    "te toimisto", "tyollisyyspalvelut", "verohallinto", "maahanmuuttovirasto",
    "punainen risti", "pelastusarmeija", " ry ", " rf ", "saatio", "asunto oy", "as oy",
    "kiinteisto oy", "urheiluseura", "kotiseutuyhdistys", "yhdistys ", "virasto",
    "viranomainen",
)


def _bez_diakritiky(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def je_instituce(nazev="", email="", web="", market="cz"):
    """Vrátí důvod (text), proč jde o instituci, nebo prázdný řetězec.

    market="sk" přidá k českým pravidlům slovenská (škola, nemocnica,
    poliklinika, úrad, obec, mesto, CPP/CPPPaP…). Výchozí "cz" se chová
    přesně jako dřív.
    """
    sk = market == "sk"
    fr = market == "fr"
    se = market == "se"
    fi = market == "fi"
    domeny = []
    if "@" in (email or ""):
        domeny.append(email.rsplit("@", 1)[1].lower().strip())
    w = re.sub(r"^https?://(www\.)?", "", (web or "").lower().strip()).split("/")[0]
    if w and "facebook." not in w:
        domeny.append(w)
    for d in domeny:
        if any(d == k.lstrip(".") or d.endswith(k if k.startswith(".") else "." + k) or d == k
               for k in _DOMENY_KONEC):
            return f"doména instituce ({d})"
        if any(k in d for k in _DOMENY_OBSAHUJE):
            return f"doména instituce ({d})"
        if _DOMENA_ZACATEK.match(d):
            return f"doména školy nebo úřadu ({d})"
        if sk:
            if any(d == k.lstrip(".") or d.endswith(k if k.startswith(".") else "." + k)
                   for k in _SK_DOMENY_KONEC):
                return f"doména instituce ({d})"
            if any(k in d for k in _SK_DOMENY_OBSAHUJE):
                return f"doména instituce ({d})"
            if _SK_DOMENA_ZACATEK.match(d):
                return f"doména školy nebo úřadu ({d})"
        if fr:
            if any(d == k.lstrip(".") or d.endswith(k if k.startswith(".") else "." + k)
                   for k in _FR_DOMENY_KONEC):
                return f"doména instituce ({d})"
            if any(k in d for k in _FR_DOMENY_OBSAHUJE):
                return f"doména instituce ({d})"
            if _FR_DOMENA_ZACATEK.match(d):
                return f"doména školy nebo úřadu ({d})"
        if se:
            if any(d == k.lstrip(".") or d.endswith(k if k.startswith(".") else "." + k)
                   for k in _SE_DOMENY_KONEC):
                return f"doména instituce ({d})"
            if any(k in d for k in _SE_DOMENY_OBSAHUJE):
                return f"doména instituce ({d})"
            if _SE_DOMENA_ZACATEK.match(d):
                return f"doména školy nebo úřadu ({d})"
        if fi:
            if any(d == k.lstrip(".") or d.endswith(k if k.startswith(".") else "." + k)
                   for k in _FI_DOMENY_KONEC):
                return f"doména instituce ({d})"
            if any(k in d for k in _FI_DOMENY_OBSAHUJE):
                return f"doména instituce ({d})"
            if _FI_DOMENA_ZACATEK.match(d):
                return f"doména školy nebo úřadu ({d})"
    n = _bez_diakritiky(nazev)
    n = re.sub(r"[^a-z0-9 ]+", " ", n)
    n = re.sub(r"\s+", " ", n).strip()
    if n:
        for k in _NAZEV_OBSAHUJE:
            if k in n + " ":
                return f"název instituce („{k.strip()}“)"
        m = _NAZEV_SLOVA.search(n)
        if m:
            return f"název instituce (zkratka {m.group(1).upper()})"
        m = _NAZEV_ZACATEK.match(n)
        if m and not _FIRMA.search(n):
            return f"název instituce (zkratka {m.group(1).upper()})"
        if sk:
            for k in _SK_NAZEV_OBSAHUJE:
                if k in n + " ":
                    return f"název instituce („{k.strip()}“)"
            m = _SK_NAZEV_SLOVA.search(n)
            if m:
                return f"název instituce (zkratka {m.group(1).upper()})"
            m = _SK_NAZEV_ZACATEK.match(n)
            if m and not _FIRMA.search(n):
                return f"název instituce ({m.group(1)})"
        if fr:
            for k in _FR_NAZEV_OBSAHUJE:
                if k in n + " ":
                    return f"název instituce („{k.strip()}“)"
            m = _FR_NAZEV_SLOVA.search(n)
            if m:
                return f"název instituce (zkratka {m.group(1).upper()})"
            m = _FR_NAZEV_ZACATEK.match(n)
            if m:
                return f"název instituce ({m.group(1)})"
        if se:
            for k in _SE_NAZEV_OBSAHUJE:
                if k in " " + n + " ":
                    return f"název instituce („{k.strip()}“)"
            m = _SE_NAZEV_SLOVA.search(n)
            if m:
                return f"název instituce (zkratka {m.group(1).upper()})"
            m = _SE_NAZEV_ZACATEK.match(n + " ")
            if m:
                return f"název instituce ({m.group(1)})"
        if fi:
            for k in _FI_NAZEV_OBSAHUJE:
                if k in " " + n + " ":
                    return f"název instituce („{k.strip()}“)"
            m = _FI_NAZEV_SLOVA.search(n)
            if m:
                return f"název instituce (zkratka {m.group(1).upper()})"
            m = _FI_NAZEV_ZACATEK.match(n + " ")
            if m:
                return f"název instituce ({m.group(1)})"
    return ""


# Zahraniční domény: hledání u hranic vrací i německé, rakouské nebo polské
# podniky (30. 11. 2026 odešla česká nabídka německé ortodoncii). Český mail
# jim nic neřekne a spíš ho nahlásí jako spam.
_ZAHRANICNI_TLD = (
    ".de", ".at", ".pl", ".sk", ".hu", ".ch", ".li", ".it", ".fr", ".nl", ".be",
    ".dk", ".se", ".no", ".fi", ".es", ".pt", ".uk", ".ie", ".ua", ".ru", ".ro",
    ".si", ".hr", ".lt", ".lv", ".ee", ".bg", ".gr",
)


# Slovenský trh: totéž obráceně — .sk je doma, .cz je cizina (slovenský mail
# české firmě nedává smysl). Generické domény (.com, .eu, .net…) projdou.
_ZAHRANICNI_TLD_SK = tuple(t for t in _ZAHRANICNI_TLD if t != ".sk") + (".cz",)

# Francouzský trh: .fr je doma; .cz, .lu i ostatní národní domény jsou cizina
# (belgická, švýcarská nebo lucemburská firma není ve Francii, i když mluví
# francouzsky). Generické domény (.com, .eu, .net, .bzh, .alsace…) projdou.
_ZAHRANICNI_TLD_FR = tuple(t for t in _ZAHRANICNI_TLD if t != ".fr") + (".cz", ".lu")

# Švédský trh: .se je doma; .cz, .no, .dk, .fi i ostatní národní domény jsou
# cizina (norská nebo dánská firma u hranic není ve Švédsku). Generické domény
# (.com, .eu, .net, .nu — tu používá hodně švédských firem) projdou.
_ZAHRANICNI_TLD_SE = tuple(t for t in _ZAHRANICNI_TLD if t != ".se") + (".cz", ".ax", ".is")

# Finský trh: .fi je doma a .ax (Ålandy) také; .cz, .se, .no, .ee i ostatní
# národní domény jsou cizina. Generické domény (.com, .eu, .net…) projdou.
_ZAHRANICNI_TLD_FI = tuple(t for t in _ZAHRANICNI_TLD if t != ".fi") + (".cz", ".is")


def je_zahranicni(email="", web="", market="cz"):
    """Vrátí doménu, pokud e-mail (nebo web) leží na zahraniční národní doméně.

    market="cz" (výchozí): cizí je mj. .sk. market="sk": cizí je mj. .cz, .sk ne.
    """
    tld = {"sk": _ZAHRANICNI_TLD_SK, "fr": _ZAHRANICNI_TLD_FR,
           "se": _ZAHRANICNI_TLD_SE, "fi": _ZAHRANICNI_TLD_FI}.get(market, _ZAHRANICNI_TLD)
    domeny = []
    if "@" in (email or ""):
        domeny.append(email.rsplit("@", 1)[1].lower().strip())
    w = re.sub(r"^https?://(www\.)?", "", (web or "").lower().strip()).split("/")[0].split(":")[0]
    if w and "facebook." not in w:
        domeny.append(w)
    for d in domeny:
        if d.endswith(tld):
            return d
    return ""


# Web z OSM bývá někdy jen zápis podniku na cizí stránce — typicky web obce
# („…/obec-kozlovice/info-a-sluzby/zdravotnicka-zarizeni/rehabilitace“) nebo
# katalog firem. 6. 12. 2026 odešel fyzioterapii mail „díval jsem se na váš web
# www.kozlovice.cz/obec-kozlovice/“. Taková adresa se nebere jako web podniku
# a dohledává se dál, jako by v OSM žádný web nebyl.
_CIZI_CESTA_VZDY = re.compile(
    r"(^|[/_-])(obec|obce|mesto|mestys|mestsky-urad|obecni-urad|zdravotnicka-zarizeni|"
    r"zdravotnictvi|podnikatele|firmy-v-obci|firmy-a-sluzby|sluzby-v-obci|"
    r"adresar-firem|katalog-firem|obcan|pre-obcanov|pro-obcany)([/_-]|$)"
)
_CIZI_CESTA_HLUBOKA = re.compile(
    r"(^|[/_-])(info-a-sluzby|sluzby|firmy|organizace|instituce|spolky|katalog|adresar|"
    r"lekari|zdravotnicke|ordinace)([/_-]|$)"
)


def je_cizi_stranka(web=""):
    """True, když adresa vypadá jako podstránka obce nebo katalogu, ne vlastní web."""
    w = re.sub(r"^https?://(www\.)?", "", _bez_diakritiky(web).strip())
    if "/" not in w:
        return False
    host, cesta = w.split("/", 1)
    cesta = cesta.split("?")[0].split("#")[0].strip("/")
    if not cesta:
        return False
    if _DOMENA_ZACATEK.match(host) or _CIZI_CESTA_VZDY.search(cesta):
        return True
    # Obecná slova (služby, firmy…) rozhodují jen u hlubokých cest: vlastní web
    # má běžně „/sluzby“, obecní web „/info/sluzby/rehabilitace“.
    return cesta.count("/") >= 2 and bool(_CIZI_CESTA_HLUBOKA.search(cesta))
