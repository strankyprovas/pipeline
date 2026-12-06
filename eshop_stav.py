"""Jak zastaralý je e-shop: rozhoduje, komu nabídnout nový obchod (kampaň
„eshop-web“) a čím to v mailu zdůvodnit.

Vychází z ručního sběru ze září 2026 (~/Prace/eshopy-leads/analyze.py), ale
do mailu pouští jen nedostatky, které vidí zákazník obchodu a které jdou
z úvodní stránky poznat spolehlivě. Hodnocení HTML je čistá funkce bez sítě
(ohodnot_html), aby šlo testovat.
"""
import re
import time

# Moderní pronajímané platformy: přestavbu nenabízíme, obchod je v pořádku.
MODERNI = ("shoptet", "myshopify", "shopify", "upgates", "eshop-rychle",
           "webareal", "wix.com", "shopsys", "fastcentrik", "byznysweb", "mioweb")

# Systémy, které se roky nevyvíjejí.
STARE_SYSTEMY = (("oscommerce", "osCommerce"), ("zen-cart", "Zen Cart"),
                 ("zencart", "Zen Cart"), ("phpshop", "PHPshop"))

# Pořadí = priorita v mailu (první je hlavní důvod a určuje předmět).
PORADI = ("mobil", "https", "pomaly", "system", "paticka")

_UA = {"User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                     "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"}


def ohodnot_html(html: str, https_ok: bool = True, doba: float = 0.0) -> dict:
    """Vrátí {'moderni': platforma|'' , 'duvody': {klic: údaj}} pro úvodní stránku."""
    lower = (html or "").lower()
    for m in MODERNI:
        if m in lower:
            return {"moderni": m, "duvody": {}}
    duvody = {}
    # Příliš krátká odpověď bývá přesměrování skriptem nebo ochrana proti
    # robotům: z ní se chybějící viewport tvrdit nedá.
    if len(lower) > 3000 and "<body" in lower and "viewport" not in lower:
        duvody["mobil"] = True
    if not https_ok:
        duvody["https"] = True
    if doba > 6:
        duvody["pomaly"] = round(doba)
    for vzor, nazev in STARE_SYSTEMY:
        if vzor in lower:
            duvody["system"] = nazev
            break
    roky = re.findall(r"(?:©|&copy;|copyright)\D{0,20}(20[0-2][0-9])", lower)
    if roky and max(roky) <= "2022":
        duvody["paticka"] = max(roky)
    return {"moderni": "", "duvody": duvody}


def stoji_za_osloveni(duvody: dict) -> bool:
    """Nabídku nového obchodu posíláme jen s důvodem, který zákazník pozná:
    mobil, zabezpečení nebo starý systém. Pomalost a rok v patičce samy
    nestačí (jednorázový výkyv, zapomenutá patička), jen dokreslují."""
    return any(k in duvody for k in ("mobil", "https", "system"))


def ohodnot_eshop(web: str) -> dict:
    """Stáhne úvodní stránku a ohodnotí ji. Při chybě {'chyba': …}."""
    import requests
    import urllib3
    urllib3.disable_warnings()
    holy = re.sub(r"^[a-z]+://", "", (web or "").strip(), flags=re.I)
    if not holy:
        return {"chyba": "bez adresy"}

    def stahni(url):
        t0 = time.time()
        r = requests.get(url, headers=_UA, timeout=15, verify=False, allow_redirects=True)
        r.raise_for_status()
        return r, time.time() - t0

    https_ok = True
    try:
        r, doba = stahni("https://" + holy)
    except Exception:
        try:
            r, doba = stahni("http://" + holy)
        except Exception as e:
            return {"chyba": type(e).__name__}
        # „Bez HTTPS“ tvrdíme jen tehdy, když obchod opravdu zůstal na http.
        https_ok = r.url.lower().startswith("https://")
    vysledek = ohodnot_html(r.text[:600_000], https_ok=https_ok, doba=doba)
    vysledek["url"] = r.url
    return vysledek
