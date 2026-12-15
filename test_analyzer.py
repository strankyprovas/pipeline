"""python3 test_analyzer.py — koho analyzátor webů pustí k oslovení a co mu mail tvrdí.

Vzniklo 15. 12. 2026 po odpovědi z Florance Znojmo: měsíc starý web s online
objednávkami dostal mail „váš web není přizpůsobený pro mobily“.
"""
import sys
from unittest import mock

import website_analyzer as wa
from email_template import generate_email, nalezy_webu, problemy_webu

ok = 0
chyby = []


def over(podminka, popis):
    global ok
    if podminka:
        ok += 1
    else:
        chyby.append(popis)


def posud(html):
    odp = mock.Mock(text=html)
    with mock.patch.object(wa.requests, "get", return_value=odp), \
         mock.patch.object(wa, "ANTHROPIC_API_KEY", ""):
        return wa.assess_website("https://example.cz")


# Zjednodušená podoba úvodní stránky floranceznojmo.cz z 15. 12. 2026: ručně psaný
# web bez Google Fonts a bez frameworku, s košíkem. Původně vyšel na 60 bodů.
FLORANCE = """<!doctype html><html lang="cs"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<link rel="alternate" hreflang="cs" href="/"><link rel="alternate" hreflang="en" href="/en/">
<meta property="og:title" content="Květinářství"><script type="application/ld+json">{"@type":"Florist"}</script>
<link rel="stylesheet" href="/css/app.css"><script type="module" src="/js/app.js"></script></head><body>
<a href="/kosik/">Košík</a><img src="/images/kytice.webp" loading="lazy" alt="">
<button>Do košíku</button></body></html>"""

STARY = """<html><head><title>Květinářství U Růže</title></head><body>
<center><font size="4">Vítejte na našich stránkách</font></center>
<table><tr><td>a</td><td>b</td><td>c</td><td>d</td></tr></table>
<script src="js/jquery-1.8.3.min.js"></script>
<p>Copyright 2014</p></body></html>"""

# Běžný starší web: viewport má, jinak nic moderního, rok v patičce 2021.
PRUMERNY = """<html><head><meta name="viewport" content="width=device-width">
<title>Kadeřnictví Jana</title><link rel="stylesheet" href="style.css"></head><body>
<h1>Kadeřnictví Jana</h1><p>Objednávky na telefonu 777 000 000.</p>
<footer>© 2021 Kadeřnictví Jana</footer></body></html>"""

# Moderní web bez košíku: značky nového webu mají samy stačit.
NOVY = """<!doctype html><html lang="cs"><head><meta name="viewport" content="width=device-width, initial-scale=1">
<meta property="og:title" content="Truhlářství Dub"><script type="application/ld+json">{}</script>
<link rel="alternate" hreflang="cs" href="/"><script type="module" src="/app.js"></script></head><body>
<img src="/a.webp" loading="lazy" srcset="/a-2x.webp 2x"><footer>© 2026 Truhlářství Dub</footer></body></html>"""

# 1) Koho oslovit
s, verdikt, duvody = posud(FLORANCE)
over(verdikt == "ok_web", f"Florance Znojmo má být ok_web, je {verdikt} ({s})")
over(any(d.startswith(wa.ZNACKA_OBJEDNAVEK) for d in duvody), "Florance: nenalezeny online objednávky")
over(any("Známky nového webu" in d for d in duvody), "Florance: nenalezeny známky nového webu")

s, verdikt, _ = posud(STARY)
over(verdikt == "spatny_web", f"starý web má být spatny_web, je {verdikt} ({s})")
s, verdikt, duvody = posud(PRUMERNY)
over(verdikt == "spatny_web", f"průměrný starší web má zůstat spatny_web, je {verdikt} ({s})")
over(not any("Známky nového webu" in d for d in duvody), "průměrný web nemá mít známky nového webu")
s, verdikt, _ = posud(NOVY)
over(verdikt == "ok_web", f"nový web bez košíku má být ok_web, je {verdikt} ({s})")

for html, ma in [
    ('<a href="/kosik">Košík</a>', True), ('<button>Do košíku</button>', True),
    ('<link href="https://cdn.shopify.com/x.css">', True), ('<body class="woocommerce">', True),
    ('<a href="https://x.cz/cart/">Cart</a>', True), ('<a>Objednat online</a>', True),
    ('<p>Košíky z proutí pleteme na zakázku</p>', False), ('<p>Objednávky přijímáme telefonicky</p>', False),
    ('<p>cartoon, carte du jour</p>', False), ("", False), (None, False),
]:
    over(bool(wa.ma_online_objednavky(html)) == ma, f"online objednávky {html!r}: čekal jsem {ma}")
over(wa.znamky_moderniho_webu("") == [] and wa.znamky_moderniho_webu(None) == [], "prázdné HTML bez známek")

# Rok v patičce: čísla ze skriptů se nepočítají
over(wa.roky_v_paticce("© 2014 Firma") == [2014], "rok z patičky")
over(wa.roky_v_paticce("2019–2026 Firma, tel. 220 2000 111") == [2019, 2026], "rozsah let v patičce")
over(wa.roky_v_paticce("setTimeout(f,2000); width:2010px", je_paticka=False) == [], "čísla ze skriptu nejsou roky")
over(wa.roky_v_paticce("<p>Copyright &copy; 2013 Firma</p>", je_paticka=False) == [2013], "rok u © bez patičky")
over(wa.roky_v_paticce("<p>2024 © Firma</p>", je_paticka=False) == [2024], "rok před ©")
over(wa.roky_v_paticce("© 2099", je_paticka=True) == [] and wa.roky_v_paticce(None) == [], "nesmyslný rok, None")
s_, verdikt, duvody = posud('<html><head><meta name="viewport" content="x"></head><body><p>Ahoj</p>'
                            '<script>setTimeout(function(){},2000)</script></body></html>')
over(not any("Copyright rok" in d for d in duvody), "číslo 2000 ve skriptu není starý copyright")

# 2) Co mail tvrdí
bez_nalezu = nalezy_webu(["✓ Mobilní responsivita OK", "~ Žádné Google Fonts"])
over(bez_nalezu == {"mobil": False, "stare": False}, f"nálezy bez ❌: {bez_nalezu}")
over(nalezy_webu(None) == {"mobil": False, "stare": False}, "nálezy z None")
over(nalezy_webu(["❌ Chybí viewport meta – nefunguje na mobilu"]) == {"mobil": True, "stare": False}, "nález viewport")
over(nalezy_webu(["❌ Starý jQuery jquery-1.8 – zastaralý kód"]) == {"mobil": False, "stare": True}, "nález jQuery")

body, nadpis = problemy_webu("x.cz", bez_nalezu)
over(nadpis != "Co je teď problém" and not any("x.cz" in b for b in body), "bez nálezů se o jejich webu nic netvrdí")
body, nadpis = problemy_webu("x.cz", {"mobil": True, "stare": True})
over(nadpis == "Co je teď problém" and "není plně přizpůsobený" in body[0] and "starší design" in body[1],
     "s nálezy zůstávají původní tvrzení")

podnik = {"name": "Květiny Test", "website": "https://www.x.cz", "category": "spatny_web",
          "industry": "kvetinarstvi", "slug": "kvetiny-test", "email": "a@x.cz"}
for duvody, mobil in [(["✓ Mobilní responsivita OK"], False), (None, False),
                      (["❌ Chybí viewport meta – nefunguje na mobilu"], True)]:
    vysl = generate_email({**podnik, "reasons": duvody}, demo_url="https://d.cz/x", city="Brno")
    text = " ".join(str(v) for v in (vysl.values() if isinstance(vysl, dict) else vysl))
    over(("není plně přizpůsobený pro mobily" in text) == mobil, f"mail, důvody {duvody}: tvrzení o mobilech")
    over(("lépe fungoval na mobilech" in text) == mobil, f"mail, důvody {duvody}: úvod o mobilech")
    over("{problems_title}" not in text and "{cil}" not in text, "nevyplněná proměnná v mailu")

print(f"OK {ok}, chyby {len(chyby)}")
for c in chyby:
    print("  ✗", c)
sys.exit(1 if chyby else 0)
