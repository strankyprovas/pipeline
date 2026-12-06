"""Testy kampaně eshop-web: hodnocení obchodu, výběr kampaně, text mailu, připomínky."""
from eshop_stav import ohodnot_html, stoji_za_osloveni
from kampan import kampan_eshopu, ESHOP_WEB_VARIANTA
from ai_email import generate_eshop_web_email

chyby = 0
def ok(podm, popis):
    global chyby
    if not podm:
        chyby += 1
        print("  ✗", popis)

VYPLN = "<p>zboží</p>" * 400
stary = "<html><head><title>Obchod</title></head><body>" + VYPLN + "&copy; 2016 Obchod</body></html>"
mobilni = stary.replace("<head>", '<head><meta name="viewport" content="width=device-width">')
shoptet = mobilni.replace("</body>", '<script src="https://cdn.myshoptet.com/x.js"></script></body>')

h = ohodnot_html(stary)
ok(h["duvody"].get("mobil") and h["duvody"].get("paticka") == "2016", "starý obchod: mobil + patička")
ok(stoji_za_osloveni(h["duvody"]), "starý obchod stojí za oslovení")
h2 = ohodnot_html(mobilni)
ok("mobil" not in h2["duvody"] and not stoji_za_osloveni(h2["duvody"]), "jen stará patička nestačí")
ok(ohodnot_html(shoptet)["moderni"] == "shoptet", "Shoptet je moderní")
ok(ohodnot_html("<html><body>redirect</body></html>")["duvody"] == {}, "krátká odpověď: nic netvrdit")
ok(ohodnot_html(mobilni, https_ok=False)["duvody"].get("https"), "bez HTTPS")
ok(not stoji_za_osloveni(ohodnot_html(mobilni, doba=9)["duvody"]), "jen pomalost nestačí")
ok(ohodnot_html(mobilni + "osCommerce")["duvody"].get("system") == "osCommerce", "starý systém")

ok(kampan_eshopu(h["duvody"], povoleno=True) == ESHOP_WEB_VARIANTA, "zapnuto + zastaralý → eshop-web")
ok(kampan_eshopu(h["duvody"], povoleno=False) == "asistent", "vypnuto → asistent")
ok(kampan_eshopu({}, povoleno=True) == "asistent", "bez nedostatků → asistent")
ok(kampan_eshopu(h["duvody"], moderni="shoptet", povoleno=True) == "asistent", "moderní → asistent")

m = generate_eshop_web_email({"name": "Pilník", "website": "https://www.pilnik.cz/x"}, h["duvody"])
ok(m["subject"] == "pilnik.cz: na mobilu přicházíte o objednávky", "předmět podle hlavního důvodu")
ok("váš obchod pilnik.cz" in m["body"] and "rok 2016" in m["body"], "doména a druhý důvod v textu")
ok("po celé České republice" in m["body"] and "Kryštof" not in m["body"], "agenturní hlas")
ok("<br>• " in m["html_body"], "odrážky v HTML na řádcích")
ok("20 000 Kč" in m["body"] and "odhlásit" in m["body"], "cena a odhlášení")
ok('href="https://strankyprovas.cz/eshopy/"' in m["html_body"], "odkaz jako anchor")
ok("—" not in m["body"] and "797" not in m["body"], "bez pomlčky a telefonu")
ok(m["ab_variant"] == "eshop-web", "varianta do Sheetu")
m2 = generate_eshop_web_email({"name": "X", "website": ""}, {"https": True})
ok(m2["subject"].startswith("Váš e-shop: ") and "Nezabezpečeno" in m2["subject"] and "narazili na váš obchod a " in m2["body"], "bez domény, https")
try:
    generate_eshop_web_email({"name": "X"}, {"paticka": "2015"}); ok(False, "bez důvodu má spadnout")
except ValueError:
    pass

try:
    from check_followups import make_followup_body, make_followup2_body
except ImportError as e:
    print(f"  – připomínky: chybí balíček ({e})")
else:
    k = {"name": "Pilník", "demo_url": "", "opened": False, "framing": "eshop-web", "email": "a@b.cz"}
    s1, p1, h1 = make_followup_body(k)
    s2, p2, _ = make_followup2_body(k)
    ok("e-shop" in s1 and "demo" not in (s1 + p1).lower() and "asistent" not in p1, "1. připomínka je k e-shopu")
    ok("Poslední" in s2 and "asistent" not in p2 and "stáhneme" not in p2, "2. připomínka je k e-shopu")
    ok("<a href" in h1, "odkaz v připomínce")

print("CHYB:", chyby)
raise SystemExit(1 if chyby else 0)
