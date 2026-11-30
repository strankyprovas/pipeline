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


def _bez_diakritiky(text):
    t = unicodedata.normalize("NFD", str(text or "").lower())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def je_instituce(nazev="", email="", web=""):
    """Vrátí důvod (text), proč jde o instituci, nebo prázdný řetězec."""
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
    return ""


# Zahraniční domény: hledání u hranic vrací i německé, rakouské nebo polské
# podniky (30. 11. 2026 odešla česká nabídka německé ortodoncii). Český mail
# jim nic neřekne a spíš ho nahlásí jako spam.
_ZAHRANICNI_TLD = (
    ".de", ".at", ".pl", ".sk", ".hu", ".ch", ".li", ".it", ".fr", ".nl", ".be",
    ".dk", ".se", ".no", ".fi", ".es", ".pt", ".uk", ".ie", ".ua", ".ru", ".ro",
    ".si", ".hr", ".lt", ".lv", ".ee", ".bg", ".gr",
)


def je_zahranicni(email="", web=""):
    """Vrátí doménu, pokud e-mail (nebo web) leží na zahraniční národní doméně."""
    domeny = []
    if "@" in (email or ""):
        domeny.append(email.rsplit("@", 1)[1].lower().strip())
    w = re.sub(r"^https?://(www\.)?", "", (web or "").lower().strip()).split("/")[0].split(":")[0]
    if w and "facebook." not in w:
        domeny.append(w)
    for d in domeny:
        if d.endswith(_ZAHRANICNI_TLD):
            return d
    return ""
