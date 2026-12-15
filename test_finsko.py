#!/usr/bin/env python3
"""Testy finské větve (značka Verkkosivut sinulle, obory elektrikar_fi,
kvetinarstvi_fi, masaze_fi).

Čisté jednotkové testy: žádná síť, žádný Gmail, žádné Sheety, žádné SMTP.
Odesílání se zkouší proti falešnému Gmailu, falešné tabulce a falešnému SMTP
(pomůcky z test_slovensko.py).

Spuštění:  python3 test_finsko.py        (kód 0 = vše v pořádku)

Části, které potřebují balíčky nenainstalované v daném prostředí, se přeskočí
a vypíšou se jako PŘESKOČENO — nepočítají se jako úspěch.
"""
import os
import re
import sys

CHYBY = []
OK = 0
PRESKOCENO = []

ROOT = os.path.dirname(os.path.abspath(__file__))
SCHRANKA = "info@verkkosivutsinulle.fi"
OBORY = ("elektrikar_fi", "kvetinarstvi_fi", "masaze_fi")
REPA = {"elektrikar_fi": "elektrikar-fi", "kvetinarstvi_fi": "kvetinarstvi-fi", "masaze_fi": "masaze-fi"}

# š a ž finština v přejatých slovech používá, proto tu nejsou.
CESKE_ZNAKY = re.compile(r"[ěčřýůťďňĚČŘÝŮŤĎŇ]")
# Francouzské a švédské znaky a slova, která ve finském textu nemají co dělat.
FR_ZNAKY = re.compile(r"[èêàçùœûîôÈÊÀÇŒ«»]")
FR_SLOVA = re.compile(r"\b(vous|nous|votre|notre|avec|pour les|rendez-vous|devis|avis|"
                      r"bien-être|fleuriste|électricien|à partir)\b", re.I)
SE_SLOVA = re.compile(r"\b(och|är|för|jag|hemsida|hemsidan|inte|från|vill|eller|mejl|omdömen|"
                      r"stängt|elektriker|blommor|massage|kr)\b", re.I)
ZNACKY = re.compile(r"RESTAURANT_[A-Z_]+|PHOTO_\d|GOOGLE_MAPS_EMBED|GALLERY_PHOTOS_JS|SPECIAL_IMAGE")

FIRMA = {
    "name": "Sähköpalvelu Virtanen Oy",
    "email": "info@sahkopalvelu-virtanen.fi",
    "website": "",
    "category": "bez_webu",
    "industry": "elektrikar_fi",
    "slug": "sahkopalvelu-virtanen-oy",
    "contact_source": "osm",
}
DEMO = "https://strankyprovas.github.io/elektrikar-fi/sahkopalvelu-virtanen-oy/"


def ok(podminka, popis):
    global OK
    if podminka:
        OK += 1
    else:
        CHYBY.append(popis)
        print("✗", popis)


def sekce(nazev, fn):
    try:
        fn()
    except ImportError as e:
        PRESKOCENO.append(f"{nazev}: chybí balíček ({e})")
    except Exception as e:  # pád testu je chyba, ne přeskočení
        import traceback
        traceback.print_exc()
        CHYBY.append(f"{nazev}: výjimka {type(e).__name__}: {e}")


def _zdroj(cesta):
    with open(os.path.join(ROOT, cesta), encoding="utf-8") as f:
        return f.read()


class _Env:
    """Dočasně nastaví proměnné prostředí a po skončení vrátí původní stav."""
    KLICE = ("FI_ENABLED", "FI_FOLLOWUPS_ENABLED", "M365_FI_USER", "M365_FI_PASSWORD",
             "M365_FI_REPLY_TO", "FI_DAILY_CAP", "FR_ENABLED", "M365_FR_PASSWORD", "SE_ENABLED", "M365_SE_PASSWORD")

    def __init__(self, **nove):
        self.nove = nove

    def __enter__(self):
        self.stare = {k: os.environ.get(k) for k in self.KLICE}
        for k in self.KLICE:
            os.environ.pop(k, None)
        os.environ.update(self.nove)

    def __exit__(self, *a):
        for k, v in self.stare.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        return False


# ── 1. Trh, obory, konfigurace ───────────────────────────────────────────────
def t_trh():
    import config
    from industries import INDUSTRIES, get_industry, market_of
    for o in OBORY:
        ok(o in INDUSTRIES, f"chybí obor {o}")
        ok(market_of(o) == "fi", f"market_of({o}) má být fi")
        ind = get_industry(o)
        for klic in ("search_query", "osm_filter", "taglines", "subtitles", "about_texts", "about_short",
                     "fi_for_vem", "fi_sokte", "fi_foretag", "fi_references"):
            ok(ind.get(klic), f"{o}: chybí {klic}")
        texty = " ".join(ind["taglines"] + ind["subtitles"] + ind["about_texts"] + ind["about_short"]
                         + [ind["email_problem_no_web"], ind["email_problem_bad_web"], ind["email_cta"]])
        ok(not CESKE_ZNAKY.search(texty), f"{o}: texty oboru obsahují české znaky")
        ok(not FR_ZNAKY.search(texty) and not FR_SLOVA.search(texty), f"{o}: texty oboru obsahují francouzštinu")
        ok(not SE_SLOVA.search(texty) and "å" not in texty.lower(), f"{o}: texty oboru obsahují švédštinu")
        ok(o in config.INDUSTRY_NAME_BLOCK, f"{o}: chybí blokovaná slova v názvu")
    ok(INDUSTRIES["elektrikar_fi"]["osm_filter"] == INDUSTRIES["elektrikar_fr"]["osm_filter"], "OSM filtr elektrikářů")
    ok(INDUSTRIES["kvetinarstvi_fi"]["osm_filter"] == '["shop"="florist"]', "OSM filtr květinářství")
    ok(INDUSTRIES["masaze_fi"]["osm_filter"] == '["shop"="massage"]', "OSM filtr masáží")
    # ostatní trhy beze změny
    ok(market_of("elektrikar_fr") == "fr" and market_of("masaze_sk") == "sk" and market_of("masaze") == "cz"
       and market_of("elektrikar_se") == "se"
       and market_of("") == "cz", "market_of ostatních trhů se změnil")
    ok(config.FI_SENDER_EMAIL == SCHRANKA, "odesílací schránka Finska")
    ok(config.FI_SENDER_COMPANY == "Verkkosivut sinulle", "značka Finska")
    ok(config.FI_SENDER_WEBSITE == "https://verkkosivutsinulle.fi", "web Finska")
    ok(config.FI_SENDER_LEGAL == "StránkyProVás, IČO 23572400", "právní identita odesílatele (bez názvu země)")


# ── 2. Šablony a generátor ───────────────────────────────────────────────────
def t_sablony():
    import generator
    for o in OBORY:
        soubor = f"{o}.html"
        ok(generator.INDUSTRY_TEMPLATES.get(o) == soubor, f"generator: {o} má mít šablonu {soubor}")
        cesta = os.path.join(ROOT, "template", soubor)
        ok(os.path.exists(cesta), f"chybí template/{soubor}")
        ok(generator.get_template_path(o, "x")[0] == cesta, f"get_template_path({o}) nevrací finskou šablonu")
        se = _zdroj(f"template/{soubor}")
        sv = _zdroj(f"template/{o[:-3]}_se.html")
        fr = _zdroj(f"template/{o[:-3]}_fr.html")
        ok('<html lang="fi">' in se, f"{soubor}: chybí lang=fi")
        ok(sorted(ZNACKY.findall(se)) == sorted(ZNACKY.findall(fr)), f"{soubor}: zástupné značky se liší od _fr")
        tagy = lambda t: re.findall(r"</?[a-zA-Z0-9]+", t)
        ok(tagy(se) == tagy(fr), f"{soubor}: struktura HTML se liší od _fr")
        css = lambda t: re.findall(r"<style.*?</style>", t, re.S)
        ok(css(se) == css(fr), f"{soubor}: CSS se liší od _fr")
        ok(tagy(se) == tagy(sv) and sorted(ZNACKY.findall(se)) == sorted(ZNACKY.findall(sv)),
           f"{soubor}: struktura nebo značky se liší od _se")
        # viditelné texty (bez CSS a skriptů) nesmí být francouzsky ani česky
        telo = re.sub(r"<(style|script).*?</\1>", "", se, flags=re.S)
        texty = " | ".join(re.findall(r">([^<>]+)<", telo)
                           + re.findall(r'(?:alt|title|placeholder|aria-label|content)="([^"]+)"', telo))
        ok(not FR_ZNAKY.search(texty), f"{soubor}: francouzské znaky {sorted(set(FR_ZNAKY.findall(texty)))}")
        ok(not FR_SLOVA.search(texty), f"{soubor}: francouzská slova {sorted(set(FR_SLOVA.findall(texty)))}")
        ok(not CESKE_ZNAKY.search(texty), f"{soubor}: české znaky {sorted(set(CESKE_ZNAKY.findall(texty)))}")
        ok(not SE_SLOVA.search(texty) and "å" not in texty.lower(),
           f"{soubor}: švédská slova {sorted(set(SE_SLOVA.findall(texty)))}")
        for zakazane in ("sitespourvous", "Sites Pour Vous", "strankyprovas.cz", "StránkyProVás", "strankyprevas",
                         "hemsidorfordig", "Hemsidor för dig", "kr/tim", " Kč", "+420", "+33", "+46", "admin/", "track/d.php",
                         "script.google.com", ".fr"):
            ok(zakazane not in se, f"{soubor}: obsahuje '{zakazane}'")
        ok(not re.search(r"\d kr\b", se), f"{soubor}: ceny ve švédských korunách")
        ok('href="https://verkkosivutsinulle.fi">Verkkosivut sinulle</a>' in se, f"{soubor}: patička neodkazuje na verkkosivutsinulle.fi")
        ok(f"mailto:{SCHRANKA}?subject=Kotisivut" in se, f"{soubor}: tlačítko nevede na finskou schránku")
        # vygenerované demo: vyplněné značky, bez beaconu, bez admin/
        firma = dict(FIRMA, industry=o, address="Hämeenkatu 12, 33100 Tampere, Suomi", city="Jyväskylä",
                     city_real="Jyväskylä", local_photos=["/x/photo_1.jpg", "/x/photo_2.jpg"],
                     rating=4.8, reviews_count=120)
        html = generator.generate_demo(firma)
        ok(not ZNACKY.search(html), f"{o}: v demu zůstaly nevyplněné značky {sorted(set(ZNACKY.findall(html)))[:5]}")
        ok(FIRMA["name"] in html and "Jyväskylä" in html, f"{o}: demo neobsahuje název / město")
        ok(not CESKE_ZNAKY.search(re.sub(r"<(style|script).*?</\1>|<!--.*?-->", "", html, flags=re.S)),
           f"{o}: vygenerované demo obsahuje české znaky")
        bez_tel = generator.generate_demo(dict(firma, phone="", email=""))
        ok("040 123 4567" in bez_tel and "+420" not in bez_tel and "01 23 45 67 89" not in bez_tel
           and "070-123 45 67" not in bez_tel, f"{o}: výchozí telefon v demu má být finský")
    ok("€" in _zdroj("template/elektrikar_fi.html") and "kotitalousvähennyst" in _zdroj("template/elektrikar_fi.html"),
       "elektrikar_fi: ceník v eurech a kotitalousvähennys")
    ok("hyvinvointia" in _zdroj("template/masaze_fi.html") and "Lahjakortti" in _zdroj("template/masaze_fi.html"),
       "masaze_fi: hyvinvointi a lahjakortti")
    # save_demo: bez beaconu návštěv a bez složky admin/
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        cesta = generator.save_demo(dict(FIRMA, city="Tampere", address="Hämeenkatu 12, Tampere"), d)
        html = open(cesta, encoding="utf-8").read()
        ok("track/d.php" not in html and "script.google.com" not in html, "finské demo nesmí mít beacon návštěv")
        soubory = [os.path.relpath(os.path.join(r, f), d) for r, _, fs in os.walk(d) for f in fs]
        ok(soubory == [os.path.join(FIRMA["slug"], "index.html")], f"demo má být jen index.html: {soubory}")
        ok(not any("admin" in s for s in soubory), "demo nesmí obsahovat admin/")


# ── 3. Adresy ukázek a složky ────────────────────────────────────────────────
def t_adresy():
    # main.py se kvůli závislostem (gspread, Google API) neimportuje — čte se zdroj.
    src = _zdroj("main.py")
    for o, repo in REPA.items():
        ok(f'"{o}": "https://strankyprovas.github.io/{repo}",' in src, f"main.py: Pages URL pro {o} má končit {repo}")
        ok(f'"{o}": os.path.join(BASE_DIR, "demos-{repo}"),' in src, f"main.py: složka dem pro {o}")
    try:
        import main
    except ImportError as e:
        PRESKOCENO.append(f"adresy (import main): chybí balíček ({e})")
        return
    for o, repo in REPA.items():
        ok(main.INDUSTRY_PAGES_URL[o].endswith("/" + repo), f"INDUSTRY_PAGES_URL[{o}]")
        ok(main.INDUSTRY_DEMOS_DIR[o].endswith("demos-" + repo), f"INDUSTRY_DEMOS_DIR[{o}]")


# ── 4. Maily ─────────────────────────────────────────────────────────────────
# 15. 12. 2026: cena v zahraničních mailech není (jako v českém mailu).
BEZ_CASTKY = re.compile(r"€|\bkr\b|Kč|\bEUR\b|\bSEK\b|249|349|3\s?990")


def t_maily():
    import email_template as et
    from email_template import generate_email, generate_followup_fi
    from industries import get_industry

    def zaklad(text, co):
        ok(not BEZ_CASTKY.search(text), f"{co}: v mailu nemá být žádná částka: {BEZ_CASTKY.findall(text)}")
        ok("Matyáš Vrba" in text and "Verkkosivut sinulle" in text, f"{co}: chybí odesílatel")
        ok("(StránkyProVás, IČO 23572400)" in text and "tšek" not in text.lower(),
           f"{co}: právní identita odesílatele bez názvu země")
        ok(SCHRANKA in text and "https://verkkosivutsinulle.fi" in text, f"{co}: chybí adresa a web odesílatele")
        ok("vastatkaa tähän viestiin LOPETA" in text and f"kirjoittakaa osoitteeseen {SCHRANKA}" in text,
           f"{co}: chybí odhlášení (LOPETA + adresa)")
        ok("Tämä on markkinointiviesti." in text and "Se ei maksa mitään." in text, f"{co}: označení nabídky / bezplatné odhlášení")
        ok("Saatte tämän viestin, koska" in text, f"{co}: chybí zdroj adresy")
        ok(text.startswith("Hei,"), f"{co}: oslovení")
        ok("—" not in text and "\n- " not in text, f"{co}: pomlčky")
        ok(".cz" not in text and not re.search(r"\b(puhelu|puhelun|puhelua|soittaa|soitan|soitto)\b", text.lower()),
           f"{co}: česká doména nebo nabídka hovoru")
        ok(not re.search(r"\b(sinä|sinun|sinulle|sinut|sinua)\b", text.replace("Verkkosivut sinulle", "")), f"{co}: tykání (mail má vykat)")
        ok(not CESKE_ZNAKY.search(text.replace("Matyáš", "").replace("Kryštof", "").replace("StránkyProVás", "").replace("IČO", "")),
           f"{co}: české znaky v textu")
        ok(not FR_ZNAKY.search(text) and not FR_SLOVA.search(text), f"{co}: francouzština v textu")
        ok(not SE_SLOVA.search(text) and "å" not in text.lower(), f"{co}: švédština v textu")
        ok("+420" not in text and "797" not in text, f"{co}: telefon v mailu být nemá")

    for o in OBORY:
        f = dict(FIRMA, industry=o)
        m = generate_email(f, demo_url=DEMO, city="Tampere")
        ok(m["subject"] == f"{FIRMA['name']} – tein ehdotuksen kotisivuista", f"{o}: předmět: {m['subject']}")
        ok(m["framing"] == "fi" and m["ab_variant"] == "fi", f"{o}: framing")
        zaklad(m["body"], f"{o} první mail")
        ok(DEMO in m["body"] and f'href="{DEMO}"' in m["html_body"], f"{o}: odkaz na ukázku")
        ok(f"Tutustuin toimintaanne ({FIRMA['name']}, Tampere) ja" in m["body"], f"{o}: název a město v úvodu")
        ok(get_industry(o)["fi_references"] not in m["body"], f"{o}: v mailu nemají být české reference")
        ok(f"moderneja kotisivuja {get_industry(o)['fi_for_vem']}." in m["body"], f"{o}: úvod bez země")
        poradi = [m["body"].find(x) for x in ("Mikä on nyt ongelmana\n• ", "Näin ratkaisemme sen\n• ",
                                              "Mitä hyötyä siitä on\n• ", f"\n→ {DEMO}\n",
                                              "Kerron mielelläni lisää.", "https://verkkosivutsinulle.fi/")]
        ok(-1 not in poradi and poradi == sorted(poradi), f"{o}: stavba mailu jako u českého: {poradi}")
        ok(m["body"].count("\n• ") >= 9, f"{o}: odrážky problém / řešení / přínos")
        ok("<strong>Näin ratkaisemme sen</strong>" in m["html_body"], f"{o}: nadpisy v HTML")
        ok("avoimessa OpenStreetMap-kartassa" in m["body"], f"{o}: zdroj adresy OSM")
        ok(not BEZ_CASTKY.search(m["html_body"]) and "viestiin LOPETA" in m["html_body"]
           and "Lähettäjä: Matyáš Vrba" in m["html_body"], f"{o}: HTML verze nemá cenu / odhlášení / odesílatele")
        ok("pixel" not in m["html_body"].lower() and "<img" not in m["html_body"], f"{o}: v mailu nemá být pixel")
    # varianta „špatný web“ a zdroj „web“
    m = generate_email(dict(FIRMA, category="spatny_web", website="https://www.sahkopalvelu-virtanen.fi/",
                            contact_source="web"), demo_url=DEMO, city="Tampere")
    ok(m["subject"].endswith("– tein ehdotuksen uusista kotisivuista"), f"předmět (špatný web): {m['subject']}")
    ok("Tutustuin kotisivuihinne osoitteessa sahkopalvelu-virtanen.fi ja" in m["body"], "špatný web: doména v textu")
    ok("Mihin kotisivuissa nykyään kiinnitetään huomiota\n• " in m["body"] and "ei toimi kunnolla puhelimella" not in m["body"],
       "špatný web bez nálezů: jen obecné věty")
    mm = generate_email(dict(FIRMA, category="spatny_web", website="https://www.sahkopalvelu-virtanen.fi/",
                             reasons=["❌ Chybí viewport meta tag"]), demo_url=DEMO, city="Tampere")
    ok("sivusto sahkopalvelu-virtanen.fi ei toimi kunnolla puhelimella" in mm["body"]
       and "Mikä on nyt ongelmana" in mm["body"], "špatný web s nálezem: tvrzení o mobilu")
    ok("on nähtävillä yrityksenne kotisivuilla." in m["body"], "špatný web: zdroj adresy web")
    zaklad(m["body"], "špatný web")
    # bez města a s neznámým zdrojem
    m = generate_email(dict(FIRMA, contact_source=""), demo_url=DEMO, city="")
    ok(f"Tutustuin toimintaanne ({FIRMA['name']}) ja" in m["body"], "věta bez města")
    ok("julkisissa lähteissä" in m["body"], "obecný zdroj adresy")
    # připomínky
    for final in (False, True):
        s, plain, html = generate_followup_fi(FIRMA["name"], DEMO, final=final)
        co = "poslední zpráva" if final else "1. připomínka"
        ok(FIRMA["name"] in s, f"{co}: předmět bez názvu")
        zaklad(plain, co)
        ok(DEMO in plain and f'href="{DEMO}"' in html, f"{co}: odkaz na ukázku")
    ok("on yhä nähtävillä" in generate_followup_fi("X", DEMO)[0], "předmět 1. připomínky")
    ok("viimeinen viesti" in generate_followup_fi("X", DEMO, final=True)[0], "předmět poslední zprávy")
    ok(not BEZ_CASTKY.search(generate_followup_fi("X", DEMO)[1]), "1. připomínka nemá uvádět cenu")
    # francouzský a český mail beze změny trhu
    fr = generate_email(dict(FIRMA, industry="elektrikar_fr"), demo_url=DEMO, city="Angers")
    ok(fr["framing"] == "fr" and fr["body"].startswith("Bonjour,") and "kotisivu" not in fr["body"], "francouzský mail se změnil")
    sv = generate_email(dict(FIRMA, industry="elektrikar_se"), demo_url=DEMO, city="Västerås")
    ok(sv["framing"] == "se" and sv["body"].startswith("Hej,") and "kotisivu" not in sv["body"], "švédský mail se změnil")
    ok(len({et.fi_subject("X", "bez_webu"), et.se_subject("X", "bez_webu"), et.fr_subject("X", "bez_webu")}) == 3,
       "předměty trhů se musí lišit")


def t_ai_a_draft():
    import ai_email
    from gmail_draft import build_draft_message
    stary = ai_email.ANTHROPIC_API_KEY
    try:
        ai_email.ANTHROPIC_API_KEY = "x"   # i s klíčem musí jít pevná šablona
        m = ai_email.generate_ai_email(dict(FIRMA), demo_url=DEMO, city="Tampere")
    finally:
        ai_email.ANTHROPIC_API_KEY = stary
    ok(m["framing"] == "fi" and "Näin ratkaisemme sen" in m["body"], "AI personalizace má být pro Finsko vypnutá")
    msg = build_draft_message(FIRMA["email"], m["subject"], m["body"], m["html_body"], market="fi")
    ok(msg["X-SPV-Market"] == "fi", "draft má nést hlavičku trhu fi")
    ok(msg["Reply-To"] is None, "finský draft nemá mít české Reply-To")
    import kampan
    ok(kampan.vyber_kampan("elektrikar_fi", "bez_webu", FIRMA["email"]) == "web", "kampaň pro Finsko = web")
    ok(kampan.vyber_kampan("masaze_fi", "ok", FIRMA["email"]) == "", "web v pořádku → finský podnik se přeskočí")


# ── 5. Přepínače a odesílací schránka ────────────────────────────────────────
def t_prepinace():
    import send_drafts as sd
    import followups_fi
    with _Env():
        ok(not sd.fi_zapnuto(), "bez FI_ENABLED má být Finsko vypnuté")
        ok(sd._fi_account() is None, "bez FI_ENABLED nemá existovat finský účet")
        ok(not followups_fi.followupy_zapnute(), "připomínky bez přepínačů mají být vypnuté")
        ok(sd._fi_user() == SCHRANKA, "výchozí finská schránka")
    with _Env(M365_FI_PASSWORD="tajne"):
        ok(sd._fi_account() is None, "heslo bez FI_ENABLED nestačí")
    for hodnota in ("false", "1", "yes", ""):
        with _Env(FI_ENABLED=hodnota, M365_FI_PASSWORD="tajne"):
            ok(not sd.fi_zapnuto() and sd._fi_account() is None, f"FI_ENABLED={hodnota!r} nesmí zapnout")
    with _Env(FI_ENABLED="true"):
        ok(sd.fi_zapnuto() and sd._fi_account() is None, "FI_ENABLED bez hesla = žádný účet")
        ok(not followups_fi.followupy_zapnute(), "připomínky chtějí i FI_FOLLOWUPS_ENABLED")
    with _Env(FI_ENABLED="True", M365_FI_PASSWORD="tajne"):
        ok(sd._fi_account() == (SCHRANKA, "tajne"), "účet se zapnutým přepínačem")
    with _Env(FI_FOLLOWUPS_ENABLED="true"):
        ok(not followups_fi.followupy_zapnute(), "FI_FOLLOWUPS_ENABLED bez FI_ENABLED nestačí")
    with _Env(FI_ENABLED="true", FI_FOLLOWUPS_ENABLED="true"):
        ok(followups_fi.followupy_zapnute(), "oba přepínače = připomínky zapnuté")
    with _Env(FR_ENABLED="true", M365_FR_PASSWORD="x", SE_ENABLED="true", M365_SE_PASSWORD="y"):
        ok(not sd.fi_zapnuto() and sd._fi_account() is None, "FR_ENABLED ani FI_ENABLED nesmí zapnout Finsko")
        ok(sd._se_account() == ("kontakt@hemsidorfordig.se", "y"), "švédský účet se nesmí změnit")
    ok(SCHRANKA in sd.VLASTNI_ADRESY, "finská schránka má být mezi vlastními adresami")
    # rozpoznání trhu
    ok(sd.urci_trh("fi") == "fi" and sd.urci_trh("FI ") == "fi", "trh podle hlavičky")
    ok(sd.urci_trh("", "Sähkö X – tein ehdotuksen kotisivuista") == "fi", "trh podle předmětu")
    ok(sd.urci_trh("", "", DEMO) == "fi", "trh podle dema")
    ok(sd.urci_trh("", "", "https://strankyprovas.github.io/elektrikar-fr/x/") == "fr"
       and sd.urci_trh("", "", "https://strankyprovas.github.io/masaze-sk/x/") == "sk"
       and sd.urci_trh("", "", "https://strankyprovas.github.io/masaze-se/x/") == "se"
       and sd.urci_trh("", "Elfirma X – jag har gjort ett förslag på hemsida") == "se"
       and sd.urci_trh("", "", "https://strankyprovas.github.io/masaze/x/") == "cz", "ostatní trhy podle dema")
    ok(sd.odvetvi_z_dema(DEMO, "fi") == "elektrikar_fi", "odvětví z dema")
    ok(sd.odvetvi_z_dema("", "fi") == "neznamy_fi" and sd.odvetvi_z_dema("", "se") == "neznamy_se"
       and sd.odvetvi_z_dema("", "fr") == "neznamy_fr"
       and sd.odvetvi_z_dema("") == "neznamy_sk", "odvětví bez dema")
    ok(sd._je_outreach("Sähkö X – tein ehdotuksen uusista kotisivuista", "fi"), "finský outreach podle předmětu")
    ok(not sd._je_outreach("Re: Sähkö X – tein ehdotuksen kotisivuista", "fi"), "odpověď není outreach")
    ok(sd._nazev_z_predmetu("Sähkö X – tein ehdotuksen kotisivuista", "fi") == "Sähkö X", "název z předmětu")
    # finská schránka nikdy v české rotaci
    with _Env():
        stare = {k: os.environ.get(k) for k in ("M365_ACCOUNTS", "M365_SMTP_USER", "M365_SMTP_PASS")}
        try:
            os.environ["M365_ACCOUNTS"] = f"a@stranky-pro-vas.cz:h1|{SCHRANKA}:h2"
            os.environ.pop("M365_SMTP_USER", None)
            os.environ.pop("M365_SMTP_PASS", None)
            sd._M365_ACCOUNTS = None
            ucty = [u for u, _ in sd._m365_accounts()]
            ok(SCHRANKA not in ucty and "a@stranky-pro-vas.cz" in ucty, f"finská schránka v české rotaci: {ucty}")
        finally:
            sd._M365_ACCOUNTS = None
            for k, v in stare.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
    # úprava zprávy před odesláním
    from email import message_from_bytes
    from email_template import generate_email
    from gmail_draft import build_draft_message
    m = generate_email(dict(FIRMA), demo_url=DEMO, city="Tampere")
    surova = build_draft_message(FIRMA["email"], m["subject"], m["body"], m["html_body"], market="fi").as_bytes()
    z = sd._priprav_fi_zpravu(message_from_bytes(surova), SCHRANKA, "")
    ok(z["From"].endswith(f"<{SCHRANKA}>"), f"From finského mailu: {z['From']}")
    ok(z["Reply-To"] is None and z["X-SPV-Market"] is None, "Reply-To / interní hlavička")
    ok(z["List-Unsubscribe"] == f"<mailto:{SCHRANKA}?subject=LOPETA>", f"List-Unsubscribe: {z['List-Unsubscribe']}")


# ── 6. Odesílání proti falešnému světu ───────────────────────────────────────
def t_send_beh():
    from datetime import datetime
    import test_slovensko as ts
    from email_template import generate_email
    from gmail_draft import build_draft_message

    def se_draft(to, nazev=FIRMA["name"], market="fi", predmet=None, obor="elektrikar_fi"):
        f = dict(FIRMA, name=nazev, email=to, industry=obor)
        m = generate_email(f, demo_url=DEMO, city="Tampere")
        return build_draft_message(to, predmet or m["subject"], m["body"], m["html_body"], market=market).as_bytes()

    def cz_draft(to, nazev="Kavárna U Mostu"):
        demo = "https://strankyprovas.github.io/kavarny/kavarna-u-mostu/"
        return build_draft_message(to, f"{nazev} – připravil jsem vám ukázku webu",
                                   f"Dobrý den,\n{demo}\n", f'<p>Dobrý den, <a href="{demo}">{demo}</a></p>').as_bytes()

    CZ_ENV = {"M365_ACCOUNTS": "a@stranky-pro-vas.cz:h1", "M365_SMTP_USER": "b@stranky-pro-vas.cz",
              "M365_SMTP_PASS": "h0", "M365_REPLY_TO": "b@stranky-pro-vas.cz"}
    CESKE_UCTY = {"a@stranky-pro-vas.cz", "b@stranky-pro-vas.cz"}
    ARGY = ["--delay", "0", "--jitter", "0", "--limit", "50", "--daily-cap", "90", "--fi-daily-cap", "10"]
    dnes = datetime.now().strftime("%d.%m.%Y") + " 08:00"
    PRIJ = "info@sahkopalvelu-virtanen.fi"

    def beh(drafty, se_env, argv=ARGY, **k):
        with _Env(**se_env):
            return ts._beh(drafty, CZ_ENV, argv, **k)

    def komu(log):
        return [(u, m["To"]) for u, m in log]

    ZAP = {"FI_ENABLED": "true", "M365_FI_PASSWORD": "tajne-fi"}

    # A) FI_ENABLED chybí (i když heslo je) → finský draft zůstane, český odejde
    g, log, zap, out = beh({"cz1": cz_draft("kavarna@umostu.cz"), "se1": se_draft(PRIJ)}, {"M365_FI_PASSWORD": "tajne-fi"})
    ok([t for _, t in komu(log)] == ["kavarna@umostu.cz"] and all(u in CESKE_UCTY for u, _ in log),
       f"A: bez FI_ENABLED smí odejít jen český draft: {komu(log)}")
    ok("se1" in g.drafty and "se1" not in g.smazane, "A: finský draft bez přepínače musí zůstat v konceptech")
    ok("FI_ENABLED není true" in out, "A: v logu má být důvod ponechání")
    ok(not g.odeslano_gmailem, "A: nic nesmí odejít přes Gmail")
    # A2) přepínač zapnutý, heslo chybí
    g, log, zap, out = beh({"se1": se_draft(PRIJ)}, {"FI_ENABLED": "true"})
    ok(not log and "se1" in g.drafty and "chybí M365_FI_PASSWORD" in out, "A2: bez hesla nesmí odejít nic")

    # B) zapnuto → finský draft jde finskou schránkou, český českou
    g, log, zap, out = beh({"cz1": cz_draft("kavarna@umostu.cz"), "se1": se_draft(PRIJ)}, ZAP)
    se_log = [(u, m) for u, m in log if m["To"] == PRIJ]
    cz_log = [(u, m) for u, m in log if m["To"] != PRIJ]
    ok(len(se_log) == 1 and se_log[0][0] == SCHRANKA, f"B: finský draft má jít finskou schránkou: {komu(log)}")
    ok(len(cz_log) == 1 and cz_log[0][0] in CESKE_UCTY, f"B: český draft českou schránkou: {komu(log)}")
    if se_log:
        m = se_log[0][1]
        ok(m["From"].endswith(f"<{SCHRANKA}>"), f"B: From: {m['From']}")
        ok(m["Reply-To"] is None and m["X-SPV-Market"] is None, "B: Reply-To / interní hlavička")
        ok(m["List-Unsubscribe"] == f"<mailto:{SCHRANKA}?subject=LOPETA>", "B: List-Unsubscribe")
    ok((PRIJ, "elektrikar_fi") in zap, f"B: zápis do Sheetu má nést odvětví: {zap}")
    ok(not g.drafty and not g.odeslano_gmailem, "B: drafty se mají smazat, nic Gmailem")
    ok("Finsko: odesláno 1" in out, "B: řádek hlášení o Finsku")

    # C) finský strop vyčerpán → finský zůstane, český jede; do českého stropu se nepočítá
    se_radky = [{"Email": f"p{i}@firma{i}.fi", "Stav": "osloveno", "Datum emailu": dnes, "Odvětví": "masaze_fi"}
                for i in range(10)]
    g, log, zap, out = beh({"cz1": cz_draft("kavarna@umostu.cz"), "se1": se_draft(PRIJ)}, ZAP, sheet_radky=se_radky)
    ok([t for _, t in komu(log)] == ["kavarna@umostu.cz"] and "se1" in g.drafty, f"C: vyčerpaný finský strop: {komu(log)}")
    ok("z toho dnes: 0" in out and "finský denní strop 10 vyčerpán" in out, "C: stropy se nesmí míchat")
    # C2) strop platí i uvnitř běhu; 0 = neposílat
    g, log, zap, out = beh({f"se{i}": se_draft(f"p{i}@firma{i}.fi", f"Sähkö {i}") for i in range(5)}, ZAP,
                           ["--delay", "0", "--jitter", "0", "--fi-daily-cap", "2"])
    ok(len(log) == 2 and len(g.drafty) == 3, f"C2: mají odejít právě 2 finské maily, odešlo {len(log)}")
    g, log, zap, out = beh({"se1": se_draft(PRIJ)}, ZAP, ["--delay", "0", "--fi-daily-cap", "0"])
    ok(not log and "se1" in g.drafty, "C2: strop 0 nemá poslat nic")
    # C3) výchozí strop je stejný jako francouzský
    src = _zdroj("send_drafts.py")
    ok('os.environ.get("FI_DAILY_CAP") or 10' in src and 'os.environ.get("FR_DAILY_CAP") or 10' in src
       and 'os.environ.get("SE_DAILY_CAP") or 10' in src, "výchozí finský strop má být 10 jako francouzský a švédský")

    # D) český strop vyčerpán, finský ne → odejde jen finský
    cz_radky = [{"Email": f"c{i}@firma{i}.cz", "Stav": "osloveno", "Datum emailu": dnes, "Odvětví": "kavarna"}
                for i in range(3)]
    g, log, zap, out = beh({"cz1": cz_draft("kavarna@umostu.cz"), "se1": se_draft(PRIJ)}, ZAP,
                           ["--delay", "0", "--jitter", "0", "--daily-cap", "3", "--fi-daily-cap", "10"],
                           sheet_radky=cz_radky)
    ok(komu(log) == [(SCHRANKA, PRIJ)] and "cz1" in g.drafty, f"D: má odejít jen finský: {komu(log)}")

    # E) hlavička chybí, ale předmět / demo je finské → nikdy českou schránkou
    bez_hl = se_draft(PRIJ, market="cz")
    g, log, zap, out = beh({"se1": bez_hl}, {})
    ok(not log and "se1" in g.drafty and not g.odeslano_gmailem, "E: finský draft bez hlavičky nesmí odejít česky")
    g, log, zap, out = beh({"se1": bez_hl}, ZAP)
    ok(komu(log) == [(SCHRANKA, PRIJ)], f"E: bez hlavičky má jít finskou schránkou: {komu(log)}")
    jiny = se_draft(PRIJ, market="cz", predmet="Ehdotus kotisivuista")
    g, log, zap, out = beh({"se1": jiny}, {})
    ok(not log and "se1" in g.drafty and not g.odeslano_gmailem, "E: draft poznaný jen podle dema nesmí odejít česky")
    g, log, zap, out = beh({"se1": jiny}, ZAP)
    ok(komu(log) == [(SCHRANKA, PRIJ)], f"E: draft poznaný podle dema: {komu(log)}")

    # F) filtry: cizí domény a instituce se mažou, .fi, .ax a .com projdou
    g, log, zap, out = beh({
        "ok_fi": se_draft(PRIJ),
        "ok_com": se_draft("info@kukka-testi.com", "Kukkakauppa Ruusu", obor="kvetinarstvi_fi"),
        "ok_ax": se_draft("info@el-test.ax", "Ålands El"),
        "se": se_draft("info@elfirma-test.se", "Elfirma Haparanda"),
        "ee": se_draft("info@elekter-test.ee", "Elekter Tallinn"),
        "cz": se_draft("info@elektro-test.cz", "Elektro Brno"),
        "kaupunki": se_draft("info@gmail.com", "Tampereen kaupunki"),
        "opisto": se_draft("rehtori@ammattiopisto-testi.fi", "Sähkötekniikka Länsi"),
    }, ZAP)
    prijemci = sorted(t for _, t in komu(log))
    ok(prijemci == sorted([PRIJ, "info@kukka-testi.com", "info@el-test.ax"]), f"F: odejít mají jen finské firmy: {prijemci}")
    ok(set(g.smazane) >= {"se", "ee", "cz", "kaupunki", "opisto"}, f"F: cizí domény a instituce se mají smazat: {g.smazane}")
    ok(all(u == SCHRANKA for u, _ in log), "F: vše finskou schránkou")

    # G) odhlášený kontakt (NEVER_CONTACT_EMAILS) → draft se maže
    import config
    import send_drafts as sd
    stare = sd.NEVER_CONTACT_EMAILS
    try:
        sd.NEVER_CONTACT_EMAILS = list(stare) + [PRIJ]
        g, log, zap, out = beh({"se1": se_draft(PRIJ)}, ZAP)
    finally:
        sd.NEVER_CONTACT_EMAILS = stare
    ok(not log and "se1" in g.smazane and "Odhlášený kontakt" in out, "G: odhlášený kontakt nesmí dostat nic")

    # H) finská schránka odmítne přihlášení → finské zůstanou, český odejde
    g, log, zap, out = beh({"se1": se_draft(PRIJ), "se2": se_draft("p2@firma2.fi", "Sähkö 2"),
                            "cz1": cz_draft("kavarna@umostu.cz")}, ZAP, smtp_chyba_pro=(SCHRANKA,))
    ok({"se1", "se2"} <= set(g.drafty) and [t for _, t in komu(log)] == ["kavarna@umostu.cz"],
       f"H: po chybě přihlášení mají finské drafty zůstat a český odejít: {komu(log)}")

    # I) dry-run a vlastní adresa
    g, log, zap, out = beh({"se1": se_draft(PRIJ)}, ZAP, ARGY + ["--dry-run"])
    ok(not log and "se1" in g.drafty and "[FI]" in out, "I: dry-run")
    g, log, zap, out = beh({"se1": se_draft(SCHRANKA)}, ZAP)
    ok(not log, "I: na vlastní finskou schránku se nesmí odesílat")

    # J) francouzský ani švédský draft nikdy finskou schránkou a naopak
    fr = generate_email(dict(FIRMA, industry="elektrikar_fr", email="contact@elec-test.fr"),
                        demo_url="https://strankyprovas.github.io/elektrikar-fr/elec-test/", city="Angers")
    fr_draft = build_draft_message("contact@elec-test.fr", fr["subject"], fr["body"], fr["html_body"], market="fr").as_bytes()
    sv = generate_email(dict(FIRMA, industry="elektrikar_se", email="info@elfirma-test.se"),
                        demo_url="https://strankyprovas.github.io/elektrikar-se/elfirma-test/", city="Västerås")
    sv_draft = build_draft_message("info@elfirma-test.se", sv["subject"], sv["body"], sv["html_body"], market="se").as_bytes()
    g, log, zap, out = beh({"fr1": fr_draft, "sv1": sv_draft, "se1": se_draft(PRIJ)}, ZAP)
    ok(komu(log) == [(SCHRANKA, PRIJ)] and "fr1" in g.drafty and "sv1" in g.drafty,
       f"J: francouzský a švédský draft mají zůstat (FR a SE vypnuto): {komu(log)}")
    # švédský draft se zapnutým Švédskem jde švédskou schránkou, finský zůstane (FI vypnuto)
    g, log, zap, out = beh({"sv1": sv_draft, "se1": se_draft(PRIJ)}, {"SE_ENABLED": "true", "M365_SE_PASSWORD": "tajne-se"})
    ok(komu(log) == [("kontakt@hemsidorfordig.se", "info@elfirma-test.se")] and "se1" in g.drafty,
       f"J: se zapnutým jen Švédskem má odejít jen švédský draft: {komu(log)}")


# ── 7. Připomínky ────────────────────────────────────────────────────────────
def t_followupy():
    from datetime import datetime, timedelta
    import config
    import followups_fi as fs
    from check_followups import _bez_slovenskych
    ted = datetime(2026, 12, 20, 10, 0)

    def radek(email, obor, stav, pred_dny, odp="", sloupec="Datum emailu"):
        return {"Název": "Sähkö " + email.split("@")[0], "Email": email, "Odvětví": obor, "Stav": stav,
                "Odpověděl": odp, "Demo URL": DEMO, sloupec: (ted - timedelta(days=pred_dny)).strftime("%d.%m.%Y %H:%M")}

    zaznamy = [
        radek("a@a.fi", "elektrikar_fi", "osloveno", 6),
        radek("b@b.fi", "masaze_fi", "osloveno", 2),            # moc brzy
        radek("c@c.fi", "kvetinarstvi_fi", "osloveno", 40),     # moc staré
        radek("d@d.fi", "elektrikar_fi", "osloveno", 8, odp="ano"),
        radek("e@e.fr", "elektrikar_fr", "osloveno", 6),
        radek("h@h.se", "elektrikar_se", "osloveno", 6),
        radek("f@f.cz", "elektrikari", "osloveno", 6),
        radek("g@g.fi", "masaze_fi", "follow_up_odesl", 12, sloupec="Datum follow-up"),
    ]
    k1 = fs.kandidati_fi(zaznamy, ted=ted)
    ok([k["email"] for k in k1] == ["a@a.fi"], f"1. připomínka: {[k['email'] for k in k1]}")
    k2 = fs.kandidati_fi(zaznamy, final=True, ted=ted)
    ok([k["email"] for k in k2] == ["g@g.fi"], f"poslední zpráva: {[k['email'] for k in k2]}")
    stare = fs.NEVER_CONTACT_EMAILS
    try:
        fs.NEVER_CONTACT_EMAILS = list(stare) + ["a@a.fi"]
        ok(not fs.kandidati_fi(zaznamy, ted=ted), "odhlášený kontakt nesmí být kandidát")
    finally:
        fs.NEVER_CONTACT_EMAILS = stare
    # česká cesta finské řádky nevidí (a francouzská je nevezme: jiný trh)
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        ceske = _bez_slovenskych(zaznamy)
    ok([r["Email"] for r in ceske] == ["f@f.cz"], f"česká cesta má vidět jen český řádek: {[r['Email'] for r in ceske]}")
    import followups_fr
    import followups_se
    ok(not [k for k in followups_fr.kandidati_fr(zaznamy, ted=ted) if k["email"].endswith(".fi")],
       "francouzské připomínky nesmí vzít finský kontakt")
    ok([k["email"] for k in followups_se.kandidati_se(zaznamy, ted=ted)] == ["h@h.se"],
       "švédské připomínky mají vzít jen švédský kontakt")
    # zpráva
    for final in (False, True):
        msg = fs.sestav_zpravu(k1[0], SCHRANKA, final=final)
        ok(msg["From"].endswith(f"<{SCHRANKA}>") and msg["To"] == "a@a.fi", f"hlavičky připomínky: {msg['From']}")
        ok(msg["List-Unsubscribe"] == f"<mailto:{SCHRANKA}?subject=LOPETA>", "List-Unsubscribe připomínky")
        ok(msg["Reply-To"] is None, "připomínka bez Reply-To")
        telo = msg.get_payload()[0].get_payload(decode=True).decode("utf-8")
        ok("viestiin LOPETA" in telo and "Lähettäjä: Matyáš Vrba" in telo and "Saatte tämän viestin" in telo,
           "připomínka nese odhlášení, odesílatele a zdroj adresy")
    # bez přepínačů se nestane nic
    with _Env(FI_ENABLED="true"):
        ok(fs.spust(None, zaznamy, send=True) == 0, "připomínky bez FI_FOLLOWUPS_ENABLED nemají dělat nic")
    with _Env():
        ok(fs.spust(None, zaznamy, send=True) == 0, "připomínky bez přepínačů nemají dělat nic")


# ── 8. Instituce, domény, weby ───────────────────────────────────────────────
def t_instituce():
    from instituce import je_instituce, je_zahranicni
    for nazev, email in [("Tampereen kaupunki", "info@gmail.com"), ("Pirkanmaan hyvinvointialue", ""),
                         ("Tampereen lyseon lukio", "x@tampere.fi"), ("Hervannan terveysasema", ""),
                         ("Tampereen seurakunnat", ""), ("Sähkötekniikka", "info@pirha.fi"),
                         ("Sähkötekniikka", "rehtori@ammattiopisto-testi.fi"), ("Sähkötekniikka", "info@poliisi.fi"),
                         ("Asunto Oy Kotipelto", ""), ("Tampereen yliopistollinen sairaala", ""),
                         ("Limingan kunta", ""), ("Hieronta", "x@tuni.fi"), ("Pispalan Moreeni ry", "")]:
        ok(je_instituce(nazev, email, market="fi"), f"instituce nepoznána: {nazev} / {email}")
    for nazev, email in [("Sähköpalvelu Virtanen Oy", "info@sahkopalvelu-virtanen.fi"), ("Kukkakauppa Ruusu", "info@kukkaruusu.fi"),
                         ("Hieronta & Hyvinvointi Lahti", "ajanvaraus@hierontalahti.fi"),
                         ("Kuntohoitola Vire", "info@kuntohoitolavire.fi"),
                         ("Koulutettu hieroja Anna Mäkinen", "anna@koulutettuhieroja-anna.fi"),
                         ("Koulukadun Kukka", "info@koulukadunkukka.fi"), ("Kaupunkisähkö Oy", ""),
                         ("Kunnan Sähkö Oy", "")]:
        ok(not je_instituce(nazev, email, market="fi"), f"firma označena za instituci: {nazev} → {je_instituce(nazev, email, market='fi')}")
    ok(not je_instituce("Tampereen kaupunki", "", market="cz") and not je_instituce("Tampereen kaupunki", "", market="se"),
       "finská pravidla nesmí platit pro jiný trh")
    ok(je_instituce("Västerås kommun", "", market="se") and not je_instituce("Västerås kommun", "", market="fi"),
       "švédská pravidla zůstávají švédská")
    ok(not je_zahranicni("info@firma.fi", market="fi"), ".fi je ve Finsku doma")
    ok(not je_zahranicni("info@firma.ax", market="fi") and not je_zahranicni("info@firma.com", market="fi"),
       ".ax a .com mají projít")
    for d in ("se", "no", "ee", "cz", "de", "fr"):
        ok(je_zahranicni(f"info@firma.{d}", market="fi"), f".{d} je pro Finsko cizina")
    ok(je_zahranicni("info@firma.fi") and je_zahranicni("info@firma.fi", market="fr")
       and je_zahranicni("info@firma.fi", market="sk") and je_zahranicni("info@firma.fi", market="se"),
       ".fi má zůstat cizinou pro CZ/FR/SK/SE")
    ok(not je_zahranicni("info@firma.se", market="se"), ".se má zůstat doma pro Švédsko")
    # web oznamuje konec
    src = _zdroj("website_analyzer.py")
    for fraze in ("toiminta on lopetettu", "suljettu pysyvästi", "emme ota uusia asiakkaita"):
        ok(fraze in src, f"website_analyzer: chybí finská fráze '{fraze}'")
    for fraze in ("verksamheten har upphört", "cessation d'activité"):
        ok(fraze in src, f"website_analyzer: zmizela fráze jiného trhu '{fraze}'")


# ── 9. Hledání: města, OSM, fotky ────────────────────────────────────────────
def t_hledani():
    import mesta_fi
    import mesta_se
    import run_all_cities
    import scraper
    mesta = mesta_fi.load_cities_fi()
    ok(120 <= len(mesta) <= 300, f"finských měst má být 120–300, je {len(mesta)}")
    ok(len(set(mesta)) == len(mesta), "finská města obsahují duplicity")
    ok(mesta[:6] == ["Helsinki", "Espoo", "Tampere", "Vantaa", "Oulu", "Turku"]
       and all(m in mesta for m in ("Jyväskylä", "Lahti", "Kuopio", "Pori", "Hämeenlinna", "Äänekoski", "Mänttä-Vilppula")),
       "pořadí a diakritika (ä/ö)")
    # finské názvy dvojjazyčných měst, ne švédské; Ålandy (jen švédsky) v seznamu nejsou
    ok("Vaasa" in mesta and "Porvoo" in mesta and not any(m in mesta for m in ("Åbo", "Vasa", "Borgå", "Helsingfors",
       "Maarianhamina", "Mariehamn")), "finské názvy měst, bez Åland")
    ok(not any(re.search(r"[^A-Za-zÅÄÖåäö \-]", m) for m in mesta), "podezřelé znaky v názvech měst")
    info = mesta_fi.nacti_mesta()
    ok(all(i["lat"] is not None and 59.7 <= i["lat"] <= 70.1 and 20.5 <= i["lon"] <= 31.6 for i in info.values()),
       "souřadnice mimo Finsko")
    MAAKUNNAT = {"Uusimaa", "Varsinais-Suomi", "Satakunta", "Kanta-Häme", "Pirkanmaa", "Päijät-Häme", "Kymenlaakso",
                 "Etelä-Karjala", "Etelä-Savo", "Pohjois-Savo", "Pohjois-Karjala", "Keski-Suomi", "Etelä-Pohjanmaa",
                 "Pohjanmaa", "Keski-Pohjanmaa", "Pohjois-Pohjanmaa", "Kainuu", "Lappi"}
    ok(all(i["maakunta"] in MAAKUNNAT for i in info.values()),
       f"neznámá maakunta: {sorted({i['maakunta'] for i in info.values()} - MAAKUNNAT)}")
    ok(run_all_cities.cities_for("elektrikar_fi") == mesta, "cities_for pro finský obor")
    ok(run_all_cities.cities_for("elektrikar_fr")[0] == "Angers"
       and run_all_cities.cities_for("elektrikar_se") == mesta_se.load_cities_se()
       and run_all_cities.cities_for("elektrikar_se")[0] == "Stockholm", "francouzský a švédský seznam se nesmí změnit")
    bb = mesta_fi.bbox_mesta("Tampere")
    ok(bb and bb[0] < 61.4978 < bb[2] and bb[1] < 23.7610 < bb[3] and 0.1 < bb[2] - bb[0] < 0.15,
       f"výřez Tampere: {bb}")
    ok(mesta_fi.bbox_mesta("Neexistující") is None, "neznámé město nemá výřez")
    ok("elisanet.fi" in mesta_fi.FI_FREEMAILY and "gmail.com" in mesta_fi.FI_FREEMAILY, "finské freemaily")
    # Nominatim: jen Finsko; město ze seznamu se sítě neptá
    p = scraper._nominatim_params("Tampere", "fi")
    ok(p.get("countrycodes") == "fi" and p["q"] == "Tampere, Suomi", f"Nominatim pro Finsko: {p}")
    ok(scraper._nominatim_params("Angers", "fr")["countrycodes"] == "fr"
       and scraper._nominatim_params("Västerås", "se")["countrycodes"] == "se"
       and scraper._nominatim_params("Brno") == {"q": "Brno, Czech Republic", "format": "json", "limit": 1},
       "Nominatim ostatních trhů se změnil")
    volani = []
    puvodni = scraper.requests.get

    class R:
        def json(self):
            return [{"boundingbox": ["61.0", "61.1", "24.0", "24.1"]}]
    try:
        scraper.requests.get = lambda url, params=None, **k: (volani.append(params), R())[1]
        ok(scraper._get_city_bbox("Tampere", "fi") == bb and not volani, "město ze seznamu se nemá ptát Nominatimu")
        ok(scraper._get_city_bbox("Pikkukylä", "fi") == (61.0, 24.0, 61.1, 24.1) and volani
           and volani[0].get("countrycodes") == "fi", "město mimo seznam: Nominatim omezený na Finsko")
        adresy = []
        scraper.requests.get = lambda url, **k: adresy.append(url)
        ok(scraper.discover_website_detail("Sähkö Testi", "Tampere", "", "", market="fi") == ("", "nenalezeno")
           and not adresy, "finský web se nemá dohledávat přes vyhledávače")
    finally:
        scraper.requests.get = puvodni
    ok(scraper._find_contact_urls("", "https://firma.fi", "firma.fi", market="fi")
       == ["https://firma.fi/yhteystiedot", "https://firma.fi/ota-yhteytta", "https://firma.fi/yritys"], "finské kontaktní cesty")
    ok(scraper._find_contact_urls("", "https://firma.se", "firma.se", market="se")
       == ["https://firma.se/kontakt", "https://firma.se/kontakta-oss", "https://firma.se/om-oss"], "švédské kontaktní cesty beze změny")
    ok(scraper.slugify_sk("Kukkakauppa Päivänsäde – Äänekoski & Öljymäki") == "kukkakauppa-paivansade-aanekoski-oljymaki", "slug s ä/ö")
    for o, slozka in (("elektrikar_fi", "elektrikari"), ("kvetinarstvi_fi", "kvetinarstvi"), ("masaze_fi", "masaze")):
        ok(scraper.STOCK_PHOTOS_ALIAS.get(o) == slozka, f"fotky {o} mají jít z {slozka}")
        ok(os.path.isdir(os.path.join(scraper.STOCK_PHOTOS_DIR, slozka)), f"chybí stock_photos/{slozka}")
    # main.py: žádný katalog pro Finsko, zdroj adresy se nese dál
    src = _zdroj("main.py")
    ok('elif market == "fi":' in src and "katalog_fi" not in src, "Finsko nemá mít katalogový zdroj")
    ok('if market in ("fr", "se", "fi"):\n            row["contact_source"] = contact_source' in src, "contact_source pro Finsko")
    ok(not os.path.exists(os.path.join(ROOT, "katalog_fi.py")), "katalog_fi.py vzniknout neměl")


# ── 10. Workflow a pomocné skripty ───────────────────────────────────────────
def t_workflow():
    wf = _zdroj(".github/workflows/daily_pipeline.yml")
    ok("FI_ENABLED: ${{ vars.FI_ENABLED }}" in wf, "daily_pipeline: chybí proměnná FI_ENABLED")
    ok('if [ "${FI_ENABLED:-}" = "true" ]; then' in wf, "daily_pipeline: finský slot má být za přepínačem")
    for o, repo in REPA.items():
        ok(f"'{o}':" in wf and f"('{repo}'," in wf and f"'demos-{repo}')" in wf, f"daily_pipeline: klon repa pro {o}")
        ok(wf.count(f"'{o}':'demos-{repo}'") == 2, f"daily_pipeline: push a ověření dem pro {o}")
        ok(len(re.findall(rf'FI_OBORY=\'[^\']*"{o}"', wf)) >= 2, f"daily_pipeline: {o} má jet aspoň ve dvou dvojicích")
    ok(re.search(r"'elektrikar_fi':\s+\('elektrikar-fi',\s+'demos-elektrikar-fi'\)", wf), "klon elektrikar-fi")
    ok("url = f'https://github.com/strankyprovas/{repo}.git'" in wf, "adresa klonu")
    # rotace: každý den právě dva různé finské obory
    m = re.search(r'if \[ "\$\{FI_ENABLED:-\}" = "true" \]; then\n\s+case "\$\(date -u \+%u\)" in\n(.*?)esac', wf, re.S)
    ok(bool(m), "daily_pipeline: blok finské rotace nenalezen")
    if m:
        dny = {}
        for vzor, obory in re.findall(r"^\s*([0-9|*]+)\) FI_OBORY='([^']*)' ;;", m.group(1), re.M):
            dvojice = re.findall(r'"([a-z_]+)"', obory)
            for d in (range(1, 8) if vzor == "*" else [int(x) for x in vzor.split("|")]):
                dny.setdefault(d, dvojice)
        ok(sorted(dny) == list(range(1, 8)), f"rotace nepokrývá celý týden: {sorted(dny)}")
        ok(all(len(set(v)) == 2 and set(v) <= set(OBORY) for v in dny.values()), f"každý den dva různé obory: {dny}")
        pocty = {o: sum(o in v for v in dny.values()) for o in OBORY}
        ok(all(4 <= p <= 5 for p in pocty.values()), f"každý obor 4–5× týdně: {pocty}")
    ok("endsWith(matrix.industry, '_fi') || endsWith(matrix.industry, '_se')) && 30" in wf, "finské obory mají mít nejvýš 30 minut")
    ok("!endsWith(matrix.industry, '_fi')" in wf and "!endsWith(matrix.industry, '_se')" in wf, "finské obory nepotřebují Chromium")
    ok('== *_fi ]]; then' in wf and '== *_se ]]; then' in wf and wf.count("--target 5 --max-total 7") == 4, "finský slot po 7 demech")
    ok("x.endswith(('_sk','_fr','_se'))" in wf and "x.endswith(('_sk','_fr'))" in wf,
       "finské obory se řadí za slovenské, francouzské a švédské")
    # vložení do matice (stejný výraz jako ve workflow)
    import json
    for matice, cekam in (['["masaze_sk","kvetinarstvi_sk","masaze_fr","elektrikar_fr","masaze_se","elektrikar_se","masaze","psycholog"]', 6],
                          ['["masaze_sk","kvetinarstvi_sk","masaze_fr","elektrikar_fr","masaze","psycholog"]', 4],
                          ['["masaze","psycholog"]', 0], ['["eshop","masaze"]', 0]):
        mm = json.loads(matice)
        i = sum(1 for x in mm if x.endswith(("_sk", "_fr", "_se")))
        ok(i == cekam, f"pozice finských oborů v matici {matice}: {i}")
    sd = _zdroj(".github/workflows/send_drafts.yml")
    ok("FI_ENABLED: ${{ vars.FI_ENABLED }}" in sd and f"M365_FI_USER: {SCHRANKA}" in sd
       and "M365_FI_PASSWORD: ${{ secrets.M365_FI_PASSWORD }}" in sd, "send_drafts.yml: finská schránka")
    ok("--fr-daily-cap 10 --se-daily-cap 10 --fi-daily-cap 10" in sd, "send_drafts.yml: finský strop stejný jako francouzský a švédský")
    fu = _zdroj(".github/workflows/follow_ups.yml")
    ok("FI_FOLLOWUPS_ENABLED: ${{ vars.FI_FOLLOWUPS_ENABLED }}" in fu and "FI_ENABLED: ${{ vars.FI_ENABLED }}" in fu
       and "M365_FI_PASSWORD: ${{ secrets.M365_FI_PASSWORD }}" in fu, "follow_ups.yml: finské přepínače")
    td = _zdroj(".github/workflows/test_dorucitelnosti.yml")
    ok("jen_fi:" in td and "--jen-fi" in td and "M365_FI_PASSWORD: ${{ secrets.M365_FI_PASSWORD }}" in td,
       "test_dorucitelnosti.yml: vstup jen_fi")
    ok('"--jen-fi"' in _zdroj("test_dorucitelnosti.py"), "test_dorucitelnosti.py: přepínač --jen-fi")
    oz = _zdroj(".github/workflows/odpoved_zeme.yml")
    ok("options: [fr, sk, se, fi]" in oz and "M365_FI_PASSWORD: ${{ secrets.M365_FI_PASSWORD }}" in oz,
       "odpoved_zeme.yml: volba fi")
    for soubor in (".github/workflows/daily_pipeline.yml", ".github/workflows/send_drafts.yml",
                   ".github/workflows/follow_ups.yml"):
        ok("FI_ENABLED: 'true'" not in _zdroj(soubor) and "FI_ENABLED: true" not in _zdroj(soubor),
           f"{soubor}: FI_ENABLED nesmí být natvrdo zapnuté")
    import odpoved_zeme as o
    msg, od = o.sestav("fi", "a@b.fi", "Re: Ehdotus kotisivuista", "Hei,\n\nkiitos vastauksesta.\n\nMatyáš", "abc@host")
    ok(od == SCHRANKA and SCHRANKA in msg["From"], f"odpověď ze finské schránky: {od}")
    ok(o.SCHRANKY["fi"][2] == "M365_FI_PASSWORD", "odpoved_zeme: secret finské schránky")


if __name__ == "__main__":
    for nazev, fn in [
        ("trh a konfigurace", t_trh), ("šablony", t_sablony), ("adresy ukázek", t_adresy), ("maily", t_maily),
        ("AI a draft", t_ai_a_draft), ("přepínače", t_prepinace), ("odesílání – běh", t_send_beh),
        ("připomínky", t_followupy), ("instituce a domény", t_instituce), ("hledání", t_hledani),
        ("workflow", t_workflow),
    ]:
        sekce(nazev, fn)
    print(f"\n{OK} OK, {len(CHYBY)} chyb, {len(PRESKOCENO)} částí přeskočeno")
    for p in PRESKOCENO:
        print("   –", p)
    raise SystemExit(1 if CHYBY else 0)
