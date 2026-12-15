#!/usr/bin/env python3
"""Testy švédské větve (značka Hemsidor för dig, obory elektrikar_se,
kvetinarstvi_se, masaze_se).

Čisté jednotkové testy: žádná síť, žádný Gmail, žádné Sheety, žádné SMTP.
Odesílání se zkouší proti falešnému Gmailu, falešné tabulce a falešnému SMTP
(pomůcky z test_slovensko.py).

Spuštění:  python3 test_svedsko.py        (kód 0 = vše v pořádku)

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
SCHRANKA = "kontakt@hemsidorfordig.se"
OBORY = ("elektrikar_se", "kvetinarstvi_se", "masaze_se")
REPA = {"elektrikar_se": "elektrikar-se", "kvetinarstvi_se": "kvetinarstvi-se", "masaze_se": "masaze-se"}

CESKE_ZNAKY = re.compile(r"[ěščřžýůťďňĚŠČŘŽÝŮŤĎŇ]")
# Francouzské znaky a slova, která ve švédském textu nemají co dělat.
FR_ZNAKY = re.compile(r"[èêàçùœûîôÈÊÀÇŒ«»]")
FR_SLOVA = re.compile(r"\b(vous|nous|votre|notre|avec|pour les|rendez-vous|devis|avis|"
                      r"bien-être|fleuriste|électricien|à partir)\b", re.I)
ZNACKY = re.compile(r"RESTAURANT_[A-Z_]+|PHOTO_\d|GOOGLE_MAPS_EMBED|GALLERY_PHOTOS_JS|SPECIAL_IMAGE")

FIRMA = {
    "name": "Elfirma Lindqvist AB",
    "email": "info@elfirma-lindqvist.se",
    "website": "",
    "category": "bez_webu",
    "industry": "elektrikar_se",
    "slug": "elfirma-lindqvist-ab",
    "contact_source": "osm",
}
DEMO = "https://strankyprovas.github.io/elektrikar-se/elfirma-lindqvist-ab/"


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
    KLICE = ("SE_ENABLED", "SE_FOLLOWUPS_ENABLED", "M365_SE_USER", "M365_SE_PASSWORD",
             "M365_SE_REPLY_TO", "SE_DAILY_CAP", "FR_ENABLED", "M365_FR_PASSWORD")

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
        ok(market_of(o) == "se", f"market_of({o}) má být se")
        ind = get_industry(o)
        for klic in ("search_query", "osm_filter", "taglines", "subtitles", "about_texts", "about_short",
                     "se_for_vem", "se_sokte", "se_foretag", "se_references"):
            ok(ind.get(klic), f"{o}: chybí {klic}")
        texty = " ".join(ind["taglines"] + ind["subtitles"] + ind["about_texts"] + ind["about_short"]
                         + [ind["email_problem_no_web"], ind["email_problem_bad_web"], ind["email_cta"]])
        ok(not CESKE_ZNAKY.search(texty), f"{o}: texty oboru obsahují české znaky")
        ok(not FR_ZNAKY.search(texty) and not FR_SLOVA.search(texty), f"{o}: texty oboru obsahují francouzštinu")
        ok(o in config.INDUSTRY_NAME_BLOCK, f"{o}: chybí blokovaná slova v názvu")
    ok(INDUSTRIES["elektrikar_se"]["osm_filter"] == INDUSTRIES["elektrikar_fr"]["osm_filter"], "OSM filtr elektrikářů")
    ok(INDUSTRIES["kvetinarstvi_se"]["osm_filter"] == '["shop"="florist"]', "OSM filtr květinářství")
    ok(INDUSTRIES["masaze_se"]["osm_filter"] == '["shop"="massage"]', "OSM filtr masáží")
    # ostatní trhy beze změny
    ok(market_of("elektrikar_fr") == "fr" and market_of("masaze_sk") == "sk" and market_of("masaze") == "cz"
       and market_of("") == "cz", "market_of ostatních trhů se změnil")
    ok(config.SE_SENDER_EMAIL == SCHRANKA, "odesílací schránka Švédska")
    ok(config.SE_SENDER_COMPANY == "Hemsidor för dig", "značka Švédska")
    ok(config.SE_SENDER_WEBSITE == "https://hemsidorfordig.se", "web Švédska")
    ok(config.SE_SENDER_LEGAL == "StránkyProVás, IČO 23572400", "právní identita odesílatele (bez názvu země)")


# ── 2. Šablony a generátor ───────────────────────────────────────────────────
def t_sablony():
    import generator
    for o in OBORY:
        soubor = f"{o}.html"
        ok(generator.INDUSTRY_TEMPLATES.get(o) == soubor, f"generator: {o} má mít šablonu {soubor}")
        cesta = os.path.join(ROOT, "template", soubor)
        ok(os.path.exists(cesta), f"chybí template/{soubor}")
        ok(generator.get_template_path(o, "x")[0] == cesta, f"get_template_path({o}) nevrací švédskou šablonu")
        se = _zdroj(f"template/{soubor}")
        fr = _zdroj(f"template/{o[:-3]}_fr.html")
        ok('<html lang="sv">' in se, f"{soubor}: chybí lang=sv")
        ok(sorted(ZNACKY.findall(se)) == sorted(ZNACKY.findall(fr)), f"{soubor}: zástupné značky se liší od _fr")
        tagy = lambda t: re.findall(r"</?[a-zA-Z0-9]+", t)
        ok(tagy(se) == tagy(fr), f"{soubor}: struktura HTML se liší od _fr")
        css = lambda t: re.findall(r"<style.*?</style>", t, re.S)
        ok(css(se) == css(fr), f"{soubor}: CSS se liší od _fr")
        # viditelné texty (bez CSS a skriptů) nesmí být francouzsky ani česky
        telo = re.sub(r"<(style|script).*?</\1>", "", se, flags=re.S)
        texty = " | ".join(re.findall(r">([^<>]+)<", telo)
                           + re.findall(r'(?:alt|title|placeholder|aria-label|content)="([^"]+)"', telo))
        ok(not FR_ZNAKY.search(texty), f"{soubor}: francouzské znaky {sorted(set(FR_ZNAKY.findall(texty)))}")
        ok(not FR_SLOVA.search(texty), f"{soubor}: francouzská slova {sorted(set(FR_SLOVA.findall(texty)))}")
        ok(not CESKE_ZNAKY.search(texty), f"{soubor}: české znaky {sorted(set(CESKE_ZNAKY.findall(texty)))}")
        for zakazane in ("sitespourvous", "Sites Pour Vous", "strankyprovas.cz", "StránkyProVás", "strankyprevas",
                         "€", " Kč", "+420", "+33", "admin/", "track/d.php", "script.google.com", ".fr"):
            ok(zakazane not in se, f"{soubor}: obsahuje '{zakazane}'")
        ok('href="https://hemsidorfordig.se">Hemsidor för dig</a>' in se, f"{soubor}: patička neodkazuje na hemsidorfordig.se")
        ok(f"mailto:{SCHRANKA}?subject=Hemsida" in se, f"{soubor}: tlačítko nevede na švédskou schránku")
        # vygenerované demo: vyplněné značky, bez beaconu, bez admin/
        firma = dict(FIRMA, industry=o, address="Storgatan 12, 722 11 Västerås, Sverige", city="Västerås",
                     city_real="Västerås", local_photos=["/x/photo_1.jpg", "/x/photo_2.jpg"],
                     rating=4.8, reviews_count=120)
        html = generator.generate_demo(firma)
        ok(not ZNACKY.search(html), f"{o}: v demu zůstaly nevyplněné značky {sorted(set(ZNACKY.findall(html)))[:5]}")
        ok(FIRMA["name"] in html and "Västerås" in html, f"{o}: demo neobsahuje název / město")
        ok(not CESKE_ZNAKY.search(re.sub(r"<(style|script).*?</\1>|<!--.*?-->", "", html, flags=re.S)),
           f"{o}: vygenerované demo obsahuje české znaky")
        bez_tel = generator.generate_demo(dict(firma, phone="", email=""))
        ok("070-123 45 67" in bez_tel and "+420" not in bez_tel and "01 23 45 67 89" not in bez_tel,
           f"{o}: výchozí telefon v demu má být švédský")
    ok("kr" in _zdroj("template/elektrikar_se.html") and "ROT-avdrag" in _zdroj("template/elektrikar_se.html"),
       "elektrikar_se: ceník v korunách a ROT-avdrag")
    ok("friskvård" in _zdroj("template/masaze_se.html") and "Presentkort" in _zdroj("template/masaze_se.html"),
       "masaze_se: friskvård a presentkort")
    # save_demo: bez beaconu návštěv a bez složky admin/
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        cesta = generator.save_demo(dict(FIRMA, city="Västerås", address="Storgatan 12, Västerås"), d)
        html = open(cesta, encoding="utf-8").read()
        ok("track/d.php" not in html and "script.google.com" not in html, "švédské demo nesmí mít beacon návštěv")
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
    from email_template import generate_email, generate_followup_se
    from industries import get_industry

    def zaklad(text, co):
        ok(not BEZ_CASTKY.search(text), f"{co}: v mailu nemá být žádná částka: {BEZ_CASTKY.findall(text)}")
        ok("Matyáš Vrba" in text and "Hemsidor för dig" in text, f"{co}: chybí odesílatel")
        ok("(StránkyProVás, IČO 23572400)" in text and "Tjeckien" not in text and "tjeckisk" not in text.lower(),
           f"{co}: právní identita odesílatele bez názvu země")
        ok(SCHRANKA in text and "https://hemsidorfordig.se" in text, f"{co}: chybí adresa a web odesílatele")
        ok("Svara STOPP" in text and f"skriv till {SCHRANKA}" in text, f"{co}: chybí odhlášení (STOPP + adresa)")
        ok("Du får det här mejlet eftersom" in text, f"{co}: chybí zdroj adresy")
        ok(text.startswith("Hej,"), f"{co}: oslovení")
        ok("—" not in text and "\n- " not in text, f"{co}: pomlčky")
        ok(".cz" not in text and not re.search(r"\b(telefonsamtal|kort samtal|ett samtal|ringa|ringer)\b", text.lower()),
           f"{co}: česká doména nebo nabídka hovoru")
        ok(" Ni " not in text and " Er " not in text, f"{co}: vykání")
        ok(not CESKE_ZNAKY.search(text.replace("Matyáš", "").replace("Kryštof", "").replace("StránkyProVás", "").replace("IČO", "")),
           f"{co}: české znaky v textu")
        ok(not FR_ZNAKY.search(text) and not FR_SLOVA.search(text), f"{co}: francouzština v textu")
        ok("+420" not in text and "797" not in text, f"{co}: telefon v mailu být nemá")

    for o in OBORY:
        f = dict(FIRMA, industry=o)
        m = generate_email(f, demo_url=DEMO, city="Västerås")
        ok(m["subject"] == f"{FIRMA['name']} – jag har gjort ett förslag på hemsida", f"{o}: předmět: {m['subject']}")
        ok(m["framing"] == "se" and m["ab_variant"] == "se", f"{o}: framing")
        zaklad(m["body"], f"{o} první mail")
        ok(DEMO in m["body"] and f'href="{DEMO}"' in m["html_body"], f"{o}: odkaz na ukázku")
        ok(f"Jag tittade på {FIRMA['name']} i Västerås och" in m["body"], f"{o}: název a město v úvodu")
        ok(get_industry(o)["se_references"] not in m["body"], f"{o}: v mailu nemají být české reference")
        ok(f"gjort moderna hemsidor åt {get_industry(o)['se_for_vem']}." in m["body"], f"{o}: úvod bez země")
        poradi = [m["body"].find(x) for x in ("Vad som är problemet i dag\n• ", "Så löser vi det\n• ",
                                              "Vad du får ut av det\n• ", f"\n→ {DEMO}\n",
                                              "Jag berättar gärna mer.", "https://hemsidorfordig.se/")]
        ok(-1 not in poradi and poradi == sorted(poradi), f"{o}: stavba mailu jako u českého: {poradi}")
        ok(m["body"].count("\n• ") >= 9, f"{o}: odrážky problém / řešení / přínos")
        ok("<strong>Så löser vi det</strong>" in m["html_body"], f"{o}: nadpisy v HTML")
        ok("på den öppna kartan OpenStreetMap" in m["body"], f"{o}: zdroj adresy OSM")
        ok(not BEZ_CASTKY.search(m["html_body"]) and "Svara STOPP" in m["html_body"]
           and "Avsändare: Matyáš Vrba" in m["html_body"], f"{o}: HTML verze: částka / odhlášení / odesílatel")
        ok("pixel" not in m["html_body"].lower() and "<img" not in m["html_body"], f"{o}: v mailu nemá být pixel")
    # varianta „špatný web“ a zdroj „web“
    m = generate_email(dict(FIRMA, category="spatny_web", website="https://www.elfirma-lindqvist.se/",
                            contact_source="web"), demo_url=DEMO, city="Västerås")
    ok(m["subject"].endswith("– jag har gjort ett förslag på ny hemsida"), f"předmět (špatný web): {m['subject']}")
    ok("Jag tittade på din hemsida elfirma-lindqvist.se och" in m["body"], "špatný web: doména v textu")
    ok("Vad som räknas för en hemsida i dag\n• " in m["body"] and "inte helt anpassad för mobilen" not in m["body"],
       "špatný web bez nálezů: jen obecné věty")
    mm = generate_email(dict(FIRMA, category="spatny_web", website="https://www.elfirma-lindqvist.se/",
                             reasons=["❌ Chybí viewport meta tag"]), demo_url=DEMO, city="Västerås")
    ok("hemsidan elfirma-lindqvist.se är inte helt anpassad för mobilen" in mm["body"]
       and "Vad som är problemet i dag" in mm["body"], "špatný web s nálezem: tvrzení o mobilu")
    ok("på företagets hemsida" in m["body"], "špatný web: zdroj adresy web")
    zaklad(m["body"], "špatný web")
    # bez města a s neznámým zdrojem
    m = generate_email(dict(FIRMA, contact_source=""), demo_url=DEMO, city="")
    ok(f"Jag tittade på {FIRMA['name']} och tänkte" in m["body"], "věta bez města")
    ok("i offentliga källor" in m["body"], "obecný zdroj adresy")
    # připomínky
    for final in (False, True):
        s, plain, html = generate_followup_se(FIRMA["name"], DEMO, final=final)
        co = "poslední zpráva" if final else "1. připomínka"
        ok(FIRMA["name"] in s, f"{co}: předmět bez názvu")
        zaklad(plain, co)
        ok(DEMO in plain and f'href="{DEMO}"' in html, f"{co}: odkaz na ukázku")
    ok("ligger kvar" in generate_followup_se("X", DEMO)[0], "předmět 1. připomínky")
    ok("sista mejlet" in generate_followup_se("X", DEMO, final=True)[0], "předmět poslední zprávy")
    ok(not BEZ_CASTKY.search(generate_followup_se("X", DEMO)[1]), "1. připomínka nemá uvádět cenu")
    # francouzský a český mail beze změny trhu
    fr = generate_email(dict(FIRMA, industry="elektrikar_fr"), demo_url=DEMO, city="Angers")
    ok(fr["framing"] == "fr" and fr["body"].startswith("Bonjour,") and "hemsid" not in fr["body"], "francouzský mail se změnil")
    ok(et.se_subject("X", "bez_webu") != et.fr_subject("X", "bez_webu"), "předměty trhů se musí lišit")


def t_ai_a_draft():
    import ai_email
    from gmail_draft import build_draft_message
    stary = ai_email.ANTHROPIC_API_KEY
    try:
        ai_email.ANTHROPIC_API_KEY = "x"   # i s klíčem musí jít pevná šablona
        m = ai_email.generate_ai_email(dict(FIRMA), demo_url=DEMO, city="Västerås")
    finally:
        ai_email.ANTHROPIC_API_KEY = stary
    ok(m["framing"] == "se" and "Så löser vi det" in m["body"], "AI personalizace má být pro Švédsko vypnutá")
    msg = build_draft_message(FIRMA["email"], m["subject"], m["body"], m["html_body"], market="se")
    ok(msg["X-SPV-Market"] == "se", "draft má nést hlavičku trhu se")
    ok(msg["Reply-To"] is None, "švédský draft nemá mít české Reply-To")
    import kampan
    ok(kampan.vyber_kampan("elektrikar_se", "bez_webu", FIRMA["email"]) == "web", "kampaň pro Švédsko = web")
    ok(kampan.vyber_kampan("masaze_se", "ok", FIRMA["email"]) == "", "web v pořádku → švédský podnik se přeskočí")


# ── 5. Přepínače a odesílací schránka ────────────────────────────────────────
def t_prepinace():
    import send_drafts as sd
    import followups_se
    with _Env():
        ok(not sd.se_zapnuto(), "bez SE_ENABLED má být Švédsko vypnuté")
        ok(sd._se_account() is None, "bez SE_ENABLED nemá existovat švédský účet")
        ok(not followups_se.followupy_zapnute(), "připomínky bez přepínačů mají být vypnuté")
        ok(sd._se_user() == SCHRANKA, "výchozí švédská schránka")
    with _Env(M365_SE_PASSWORD="tajne"):
        ok(sd._se_account() is None, "heslo bez SE_ENABLED nestačí")
    for hodnota in ("false", "1", "yes", ""):
        with _Env(SE_ENABLED=hodnota, M365_SE_PASSWORD="tajne"):
            ok(not sd.se_zapnuto() and sd._se_account() is None, f"SE_ENABLED={hodnota!r} nesmí zapnout")
    with _Env(SE_ENABLED="true"):
        ok(sd.se_zapnuto() and sd._se_account() is None, "SE_ENABLED bez hesla = žádný účet")
        ok(not followups_se.followupy_zapnute(), "připomínky chtějí i SE_FOLLOWUPS_ENABLED")
    with _Env(SE_ENABLED="True", M365_SE_PASSWORD="tajne"):
        ok(sd._se_account() == (SCHRANKA, "tajne"), "účet se zapnutým přepínačem")
    with _Env(SE_FOLLOWUPS_ENABLED="true"):
        ok(not followups_se.followupy_zapnute(), "SE_FOLLOWUPS_ENABLED bez SE_ENABLED nestačí")
    with _Env(SE_ENABLED="true", SE_FOLLOWUPS_ENABLED="true"):
        ok(followups_se.followupy_zapnute(), "oba přepínače = připomínky zapnuté")
    with _Env(FR_ENABLED="true", M365_FR_PASSWORD="x"):
        ok(not sd.se_zapnuto() and sd._se_account() is None, "FR_ENABLED nesmí zapnout Švédsko")
    ok(SCHRANKA in sd.VLASTNI_ADRESY, "švédská schránka má být mezi vlastními adresami")
    # rozpoznání trhu
    ok(sd.urci_trh("se") == "se" and sd.urci_trh("SE ") == "se", "trh podle hlavičky")
    ok(sd.urci_trh("", "Elfirma X – jag har gjort ett förslag på hemsida") == "se", "trh podle předmětu")
    ok(sd.urci_trh("", "", DEMO) == "se", "trh podle dema")
    ok(sd.urci_trh("", "", "https://strankyprovas.github.io/elektrikar-fr/x/") == "fr"
       and sd.urci_trh("", "", "https://strankyprovas.github.io/masaze-sk/x/") == "sk"
       and sd.urci_trh("", "", "https://strankyprovas.github.io/masaze/x/") == "cz", "ostatní trhy podle dema")
    ok(sd.odvetvi_z_dema(DEMO, "se") == "elektrikar_se", "odvětví z dema")
    ok(sd.odvetvi_z_dema("", "se") == "neznamy_se" and sd.odvetvi_z_dema("", "fr") == "neznamy_fr"
       and sd.odvetvi_z_dema("") == "neznamy_sk", "odvětví bez dema")
    ok(sd._je_outreach("Elfirma X – jag har gjort ett förslag på ny hemsida", "se"), "švédský outreach podle předmětu")
    ok(not sd._je_outreach("Re: Elfirma X – jag har gjort ett förslag på hemsida", "se"), "odpověď není outreach")
    ok(sd._nazev_z_predmetu("Elfirma X – jag har gjort ett förslag på hemsida", "se") == "Elfirma X", "název z předmětu")
    # švédská schránka nikdy v české rotaci
    with _Env():
        stare = {k: os.environ.get(k) for k in ("M365_ACCOUNTS", "M365_SMTP_USER", "M365_SMTP_PASS")}
        try:
            os.environ["M365_ACCOUNTS"] = f"a@stranky-pro-vas.cz:h1|{SCHRANKA}:h2"
            os.environ.pop("M365_SMTP_USER", None)
            os.environ.pop("M365_SMTP_PASS", None)
            sd._M365_ACCOUNTS = None
            ucty = [u for u, _ in sd._m365_accounts()]
            ok(SCHRANKA not in ucty and "a@stranky-pro-vas.cz" in ucty, f"švédská schránka v české rotaci: {ucty}")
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
    m = generate_email(dict(FIRMA), demo_url=DEMO, city="Västerås")
    surova = build_draft_message(FIRMA["email"], m["subject"], m["body"], m["html_body"], market="se").as_bytes()
    z = sd._priprav_se_zpravu(message_from_bytes(surova), SCHRANKA, "")
    ok(z["From"].endswith(f"<{SCHRANKA}>"), f"From švédského mailu: {z['From']}")
    ok(z["Reply-To"] is None and z["X-SPV-Market"] is None, "Reply-To / interní hlavička")
    ok(z["List-Unsubscribe"] == f"<mailto:{SCHRANKA}?subject=STOPP>", f"List-Unsubscribe: {z['List-Unsubscribe']}")


# ── 6. Odesílání proti falešnému světu ───────────────────────────────────────
def t_send_beh():
    from datetime import datetime
    import test_slovensko as ts
    from email_template import generate_email
    from gmail_draft import build_draft_message

    def se_draft(to, nazev=FIRMA["name"], market="se", predmet=None, obor="elektrikar_se"):
        f = dict(FIRMA, name=nazev, email=to, industry=obor)
        m = generate_email(f, demo_url=DEMO, city="Västerås")
        return build_draft_message(to, predmet or m["subject"], m["body"], m["html_body"], market=market).as_bytes()

    def cz_draft(to, nazev="Kavárna U Mostu"):
        demo = "https://strankyprovas.github.io/kavarny/kavarna-u-mostu/"
        return build_draft_message(to, f"{nazev} – připravil jsem vám ukázku webu",
                                   f"Dobrý den,\n{demo}\n", f'<p>Dobrý den, <a href="{demo}">{demo}</a></p>').as_bytes()

    CZ_ENV = {"M365_ACCOUNTS": "a@stranky-pro-vas.cz:h1", "M365_SMTP_USER": "b@stranky-pro-vas.cz",
              "M365_SMTP_PASS": "h0", "M365_REPLY_TO": "b@stranky-pro-vas.cz"}
    CESKE_UCTY = {"a@stranky-pro-vas.cz", "b@stranky-pro-vas.cz"}
    ARGY = ["--delay", "0", "--jitter", "0", "--limit", "50", "--daily-cap", "90", "--se-daily-cap", "10"]
    dnes = datetime.now().strftime("%d.%m.%Y") + " 08:00"
    PRIJ = "info@elfirma-lindqvist.se"

    def beh(drafty, se_env, argv=ARGY, **k):
        with _Env(**se_env):
            return ts._beh(drafty, CZ_ENV, argv, **k)

    def komu(log):
        return [(u, m["To"]) for u, m in log]

    ZAP = {"SE_ENABLED": "true", "M365_SE_PASSWORD": "tajne-se"}

    # A) SE_ENABLED chybí (i když heslo je) → švédský draft zůstane, český odejde
    g, log, zap, out = beh({"cz1": cz_draft("kavarna@umostu.cz"), "se1": se_draft(PRIJ)}, {"M365_SE_PASSWORD": "tajne-se"})
    ok([t for _, t in komu(log)] == ["kavarna@umostu.cz"] and all(u in CESKE_UCTY for u, _ in log),
       f"A: bez SE_ENABLED smí odejít jen český draft: {komu(log)}")
    ok("se1" in g.drafty and "se1" not in g.smazane, "A: švédský draft bez přepínače musí zůstat v konceptech")
    ok("SE_ENABLED není true" in out, "A: v logu má být důvod ponechání")
    ok(not g.odeslano_gmailem, "A: nic nesmí odejít přes Gmail")
    # A2) přepínač zapnutý, heslo chybí
    g, log, zap, out = beh({"se1": se_draft(PRIJ)}, {"SE_ENABLED": "true"})
    ok(not log and "se1" in g.drafty and "chybí M365_SE_PASSWORD" in out, "A2: bez hesla nesmí odejít nic")

    # B) zapnuto → švédský draft jde švédskou schránkou, český českou
    g, log, zap, out = beh({"cz1": cz_draft("kavarna@umostu.cz"), "se1": se_draft(PRIJ)}, ZAP)
    se_log = [(u, m) for u, m in log if m["To"] == PRIJ]
    cz_log = [(u, m) for u, m in log if m["To"] != PRIJ]
    ok(len(se_log) == 1 and se_log[0][0] == SCHRANKA, f"B: švédský draft má jít švédskou schránkou: {komu(log)}")
    ok(len(cz_log) == 1 and cz_log[0][0] in CESKE_UCTY, f"B: český draft českou schránkou: {komu(log)}")
    if se_log:
        m = se_log[0][1]
        ok(m["From"].endswith(f"<{SCHRANKA}>"), f"B: From: {m['From']}")
        ok(m["Reply-To"] is None and m["X-SPV-Market"] is None, "B: Reply-To / interní hlavička")
        ok(m["List-Unsubscribe"] == f"<mailto:{SCHRANKA}?subject=STOPP>", "B: List-Unsubscribe")
    ok((PRIJ, "elektrikar_se") in zap, f"B: zápis do Sheetu má nést odvětví: {zap}")
    ok(not g.drafty and not g.odeslano_gmailem, "B: drafty se mají smazat, nic Gmailem")
    ok("Švédsko: odesláno 1" in out, "B: řádek hlášení o Švédsku")

    # C) švédský strop vyčerpán → švédský zůstane, český jede; do českého stropu se nepočítá
    se_radky = [{"Email": f"p{i}@firma{i}.se", "Stav": "osloveno", "Datum emailu": dnes, "Odvětví": "masaze_se"}
                for i in range(10)]
    g, log, zap, out = beh({"cz1": cz_draft("kavarna@umostu.cz"), "se1": se_draft(PRIJ)}, ZAP, sheet_radky=se_radky)
    ok([t for _, t in komu(log)] == ["kavarna@umostu.cz"] and "se1" in g.drafty, f"C: vyčerpaný švédský strop: {komu(log)}")
    ok("z toho dnes: 0" in out and "švédský denní strop 10 vyčerpán" in out, "C: stropy se nesmí míchat")
    # C2) strop platí i uvnitř běhu; 0 = neposílat
    g, log, zap, out = beh({f"se{i}": se_draft(f"p{i}@firma{i}.se", f"Elfirma {i}") for i in range(5)}, ZAP,
                           ["--delay", "0", "--jitter", "0", "--se-daily-cap", "2"])
    ok(len(log) == 2 and len(g.drafty) == 3, f"C2: mají odejít právě 2 švédské maily, odešlo {len(log)}")
    g, log, zap, out = beh({"se1": se_draft(PRIJ)}, ZAP, ["--delay", "0", "--se-daily-cap", "0"])
    ok(not log and "se1" in g.drafty, "C2: strop 0 nemá poslat nic")
    # C3) výchozí strop je stejný jako francouzský
    src = _zdroj("send_drafts.py")
    ok('os.environ.get("SE_DAILY_CAP") or 10' in src and 'os.environ.get("FR_DAILY_CAP") or 10' in src,
       "výchozí švédský strop má být 10 jako francouzský")

    # D) český strop vyčerpán, švédský ne → odejde jen švédský
    cz_radky = [{"Email": f"c{i}@firma{i}.cz", "Stav": "osloveno", "Datum emailu": dnes, "Odvětví": "kavarna"}
                for i in range(3)]
    g, log, zap, out = beh({"cz1": cz_draft("kavarna@umostu.cz"), "se1": se_draft(PRIJ)}, ZAP,
                           ["--delay", "0", "--jitter", "0", "--daily-cap", "3", "--se-daily-cap", "10"],
                           sheet_radky=cz_radky)
    ok(komu(log) == [(SCHRANKA, PRIJ)] and "cz1" in g.drafty, f"D: má odejít jen švédský: {komu(log)}")

    # E) hlavička chybí, ale předmět / demo je švédské → nikdy českou schránkou
    bez_hl = se_draft(PRIJ, market="cz")
    g, log, zap, out = beh({"se1": bez_hl}, {})
    ok(not log and "se1" in g.drafty and not g.odeslano_gmailem, "E: švédský draft bez hlavičky nesmí odejít česky")
    g, log, zap, out = beh({"se1": bez_hl}, ZAP)
    ok(komu(log) == [(SCHRANKA, PRIJ)], f"E: bez hlavičky má jít švédskou schránkou: {komu(log)}")
    jiny = se_draft(PRIJ, market="cz", predmet="Förslag på hemsida")
    g, log, zap, out = beh({"se1": jiny}, {})
    ok(not log and "se1" in g.drafty and not g.odeslano_gmailem, "E: draft poznaný jen podle dema nesmí odejít česky")
    g, log, zap, out = beh({"se1": jiny}, ZAP)
    ok(komu(log) == [(SCHRANKA, PRIJ)], f"E: draft poznaný podle dema: {komu(log)}")

    # F) filtry: cizí domény a instituce se mažou, .se a .nu / .com projdou
    g, log, zap, out = beh({
        "ok_se": se_draft(PRIJ),
        "ok_nu": se_draft("info@blommor-test.nu", "Blomsterhörnan", obor="kvetinarstvi_se"),
        "no": se_draft("post@elektriker-test.no", "Elektriker Oslo"),
        "cz": se_draft("info@elektro-test.cz", "Elektro Brno"),
        "kommun": se_draft("info@gmail.com", "Västerås kommun"),
        "skola": se_draft("rektor@gymnasiet-test.se", "Elteknik Väst"),
    }, ZAP)
    prijemci = sorted(t for _, t in komu(log))
    ok(prijemci == sorted([PRIJ, "info@blommor-test.nu"]), f"F: odejít mají jen švédské firmy: {prijemci}")
    ok(set(g.smazane) >= {"no", "cz", "kommun", "skola"}, f"F: cizí domény a instituce se mají smazat: {g.smazane}")
    ok(all(u == SCHRANKA for u, _ in log), "F: vše švédskou schránkou")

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

    # H) švédská schránka odmítne přihlášení → švédské zůstanou, český odejde
    g, log, zap, out = beh({"se1": se_draft(PRIJ), "se2": se_draft("p2@firma2.se", "Elfirma 2"),
                            "cz1": cz_draft("kavarna@umostu.cz")}, ZAP, smtp_chyba_pro=(SCHRANKA,))
    ok({"se1", "se2"} <= set(g.drafty) and [t for _, t in komu(log)] == ["kavarna@umostu.cz"],
       f"H: po chybě přihlášení mají švédské drafty zůstat a český odejít: {komu(log)}")

    # I) dry-run a vlastní adresa
    g, log, zap, out = beh({"se1": se_draft(PRIJ)}, ZAP, ARGY + ["--dry-run"])
    ok(not log and "se1" in g.drafty and "[SE]" in out, "I: dry-run")
    g, log, zap, out = beh({"se1": se_draft(SCHRANKA)}, ZAP)
    ok(not log, "I: na vlastní švédskou schránku se nesmí odesílat")

    # J) francouzský draft nikdy švédskou schránkou a naopak
    fr = generate_email(dict(FIRMA, industry="elektrikar_fr", email="contact@elec-test.fr"),
                        demo_url="https://strankyprovas.github.io/elektrikar-fr/elec-test/", city="Angers")
    fr_draft = build_draft_message("contact@elec-test.fr", fr["subject"], fr["body"], fr["html_body"], market="fr").as_bytes()
    g, log, zap, out = beh({"fr1": fr_draft, "se1": se_draft(PRIJ)}, ZAP)
    ok(komu(log) == [(SCHRANKA, PRIJ)] and "fr1" in g.drafty, f"J: francouzský draft má zůstat (FR vypnuto): {komu(log)}")


# ── 7. Připomínky ────────────────────────────────────────────────────────────
def t_followupy():
    from datetime import datetime, timedelta
    import config
    import followups_se as fs
    from check_followups import _bez_slovenskych
    ted = datetime(2026, 12, 20, 10, 0)

    def radek(email, obor, stav, pred_dny, odp="", sloupec="Datum emailu"):
        return {"Název": "Elfirma " + email.split("@")[0], "Email": email, "Odvětví": obor, "Stav": stav,
                "Odpověděl": odp, "Demo URL": DEMO, sloupec: (ted - timedelta(days=pred_dny)).strftime("%d.%m.%Y %H:%M")}

    zaznamy = [
        radek("a@a.se", "elektrikar_se", "osloveno", 6),
        radek("b@b.se", "masaze_se", "osloveno", 2),            # moc brzy
        radek("c@c.se", "kvetinarstvi_se", "osloveno", 40),     # moc staré
        radek("d@d.se", "elektrikar_se", "osloveno", 8, odp="ano"),
        radek("e@e.fr", "elektrikar_fr", "osloveno", 6),
        radek("f@f.cz", "elektrikari", "osloveno", 6),
        radek("g@g.se", "masaze_se", "follow_up_odesl", 12, sloupec="Datum follow-up"),
    ]
    k1 = fs.kandidati_se(zaznamy, ted=ted)
    ok([k["email"] for k in k1] == ["a@a.se"], f"1. připomínka: {[k['email'] for k in k1]}")
    k2 = fs.kandidati_se(zaznamy, final=True, ted=ted)
    ok([k["email"] for k in k2] == ["g@g.se"], f"poslední zpráva: {[k['email'] for k in k2]}")
    stare = fs.NEVER_CONTACT_EMAILS
    try:
        fs.NEVER_CONTACT_EMAILS = list(stare) + ["a@a.se"]
        ok(not fs.kandidati_se(zaznamy, ted=ted), "odhlášený kontakt nesmí být kandidát")
    finally:
        fs.NEVER_CONTACT_EMAILS = stare
    # česká cesta švédské řádky nevidí (a francouzská je nevezme: jiný trh)
    import io
    import contextlib
    with contextlib.redirect_stdout(io.StringIO()):
        ceske = _bez_slovenskych(zaznamy)
    ok([r["Email"] for r in ceske] == ["f@f.cz"], f"česká cesta má vidět jen český řádek: {[r['Email'] for r in ceske]}")
    import followups_fr
    ok(not [k for k in followups_fr.kandidati_fr(zaznamy, ted=ted) if k["email"].endswith(".se")],
       "francouzské připomínky nesmí vzít švédský kontakt")
    # zpráva
    for final in (False, True):
        msg = fs.sestav_zpravu(k1[0], SCHRANKA, final=final)
        ok(msg["From"].endswith(f"<{SCHRANKA}>") and msg["To"] == "a@a.se", f"hlavičky připomínky: {msg['From']}")
        ok(msg["List-Unsubscribe"] == f"<mailto:{SCHRANKA}?subject=STOPP>", "List-Unsubscribe připomínky")
        ok(msg["Reply-To"] is None, "připomínka bez Reply-To")
        telo = msg.get_payload()[0].get_payload(decode=True).decode("utf-8")
        ok("Svara STOPP" in telo and "Avsändare: Matyáš Vrba" in telo and "Du får det här mejlet" in telo,
           "připomínka nese odhlášení, odesílatele a zdroj adresy")
    # bez přepínačů se nestane nic
    with _Env(SE_ENABLED="true"):
        ok(fs.spust(None, zaznamy, send=True) == 0, "připomínky bez SE_FOLLOWUPS_ENABLED nemají dělat nic")
    with _Env():
        ok(fs.spust(None, zaznamy, send=True) == 0, "připomínky bez přepínačů nemají dělat nic")


# ── 8. Instituce, domény, weby ───────────────────────────────────────────────
def t_instituce():
    from instituce import je_instituce, je_zahranicni
    for nazev, email in [("Västerås kommun", "info@gmail.com"), ("Region Västmanland", ""),
                         ("Rudbeckianska gymnasiet", "x@vasteras.se"), ("Vårdcentralen Oxbacken", ""),
                         ("Svenska kyrkan Västerås", ""), ("Elteknik", "info@regionhalland.se"),
                         ("Elteknik", "rektor@hogskolan-test.se"), ("Elteknik", "info@polisen.se"),
                         ("Brf Solgläntan bostadsrättsförening", ""), ("Karolinska universitetssjukhuset", "")]:
        ok(je_instituce(nazev, email, market="se"), f"instituce nepoznána: {nazev} / {email}")
    for nazev, email in [("Elfirma Lindqvist AB", "info@elfirma-lindqvist.se"), ("Blomsterhörnan", "hej@blomsterhornan.se"),
                         ("Massage & Friskvård i Lund", "boka@massagelund.se"), ("Regionbygg El AB", "info@regionbygg.se"),
                         ("Skolgatans Blommor", "info@skolgatansblommor.se"), ("Kommunalarbetarnas El", "")]:
        ok(not je_instituce(nazev, email, market="se"), f"firma označena za instituci: {nazev} → {je_instituce(nazev, email, market='se')}")
    ok(not je_instituce("Västerås kommun", "", market="cz"), "švédská pravidla nesmí platit pro český trh")
    ok(not je_zahranicni("info@firma.se", market="se"), ".se je ve Švédsku doma")
    ok(not je_zahranicni("info@firma.nu", market="se") and not je_zahranicni("info@firma.com", market="se"),
       ".nu a .com mají projít")
    for d in ("no", "dk", "fi", "cz", "de", "fr"):
        ok(je_zahranicni(f"info@firma.{d}", market="se"), f".{d} je pro Švédsko cizina")
    ok(je_zahranicni("info@firma.se") and je_zahranicni("info@firma.se", market="fr")
       and je_zahranicni("info@firma.se", market="sk"), ".se má zůstat cizinou pro CZ/FR/SK")
    # web oznamuje konec
    src = _zdroj("website_analyzer.py")
    for fraze in ("verksamheten har upphört", "stängt för gott", "tar inte emot nya kunder"):
        ok(fraze in src, f"website_analyzer: chybí švédská fráze '{fraze}'")


# ── 9. Hledání: města, OSM, fotky ────────────────────────────────────────────
def t_hledani():
    import mesta_se
    import run_all_cities
    import scraper
    mesta = mesta_se.load_cities_se()
    ok(150 <= len(mesta) <= 300, f"švédských měst má být 150–300, je {len(mesta)}")
    ok(len(set(mesta)) == len(mesta), "švédská města obsahují duplicity")
    ok(all(m in mesta for m in ("Stockholm", "Göteborg", "Malmö")), "tři velkoměsta v seznamu být mají")
    ok(mesta[:4] == ["Stockholm", "Göteborg", "Malmö", "Uppsala"] and all(m in mesta for m in ("Västerås", "Örebro", "Jönköping", "Umeå", "Ängelholm", "Åmål")),
       "pořadí a diakritika (å/ä/ö)")
    ok(not any(re.search(r"[^A-Za-zÅÄÖåäöé \-]", m) for m in mesta), "podezřelé znaky v názvech měst")
    info = mesta_se.nacti_mesta()
    ok(all(i["lat"] is not None and 55.2 <= i["lat"] <= 69.1 and 10.9 <= i["lon"] <= 24.2 for i in info.values()),
       "souřadnice mimo Švédsko")
    ok(all(i["lan"].endswith(" län") for i in info.values()), "každé město má mít län")
    ok(run_all_cities.cities_for("elektrikar_se") == mesta, "cities_for pro švédský obor")
    ok(run_all_cities.cities_for("elektrikar_fr")[0] == "Angers", "francouzský seznam se nesmí změnit")
    bb = mesta_se.bbox_mesta("Västerås")
    ok(bb and bb[0] < 59.6099 < bb[2] and bb[1] < 16.5448 < bb[3] and 0.1 < bb[2] - bb[0] < 0.15,
       f"výřez Västerås: {bb}")
    ok(mesta_se.bbox_mesta("Neexistující") is None, "neznámé město nemá výřez")
    ok("telia.com" in mesta_se.SE_FREEMAILY and "gmail.com" in mesta_se.SE_FREEMAILY, "švédské freemaily")
    # Nominatim: jen Švédsko; město ze seznamu se sítě neptá
    p = scraper._nominatim_params("Västerås", "se")
    ok(p.get("countrycodes") == "se" and p["q"] == "Västerås, Sverige", f"Nominatim pro Švédsko: {p}")
    ok(scraper._nominatim_params("Angers", "fr")["countrycodes"] == "fr"
       and scraper._nominatim_params("Brno") == {"q": "Brno, Czech Republic", "format": "json", "limit": 1},
       "Nominatim ostatních trhů se změnil")
    volani = []
    puvodni = scraper.requests.get

    class R:
        def json(self):
            return [{"boundingbox": ["59.0", "59.1", "17.0", "17.1"]}]
    try:
        scraper.requests.get = lambda url, params=None, **k: (volani.append(params), R())[1]
        ok(scraper._get_city_bbox("Västerås", "se") == bb and not volani, "město ze seznamu se nemá ptát Nominatimu")
        ok(scraper._get_city_bbox("Lillby", "se") == (59.0, 17.0, 59.1, 17.1) and volani
           and volani[0].get("countrycodes") == "se", "město mimo seznam: Nominatim omezený na Švédsko")
        adresy = []
        scraper.requests.get = lambda url, **k: adresy.append(url)
        ok(scraper.discover_website_detail("Elfirma Test", "Västerås", "", "", market="se") == ("", "nenalezeno")
           and not adresy, "švédský web se nemá dohledávat přes vyhledávače")
    finally:
        scraper.requests.get = puvodni
    ok(scraper._find_contact_urls("", "https://firma.se", "firma.se", market="se")
       == ["https://firma.se/kontakt", "https://firma.se/kontakta-oss", "https://firma.se/om-oss"], "švédské kontaktní cesty")
    ok(scraper.slugify_sk("Blomsterhörnan i Ängelholm – Åsa & Örjan") == "blomsterhornan-i-angelholm-asa-orjan", "slug s å/ä/ö")
    for o, slozka in (("elektrikar_se", "elektrikari"), ("kvetinarstvi_se", "kvetinarstvi"), ("masaze_se", "masaze")):
        ok(scraper.STOCK_PHOTOS_ALIAS.get(o) == slozka, f"fotky {o} mají jít z {slozka}")
        ok(os.path.isdir(os.path.join(scraper.STOCK_PHOTOS_DIR, slozka)), f"chybí stock_photos/{slozka}")
    # main.py: žádný katalog pro Švédsko, zdroj adresy se nese dál
    src = _zdroj("main.py")
    ok('elif market == "se":' in src and "katalog_se" not in src, "Švédsko nemá mít katalogový zdroj")
    ok('if market in ("fr", "se", "fi"):\n            row["contact_source"] = contact_source' in src, "contact_source pro Švédsko")
    ok(not os.path.exists(os.path.join(ROOT, "katalog_se.py")), "katalog_se.py vzniknout neměl")


# ── 10. Workflow a pomocné skripty ───────────────────────────────────────────
def t_workflow():
    wf = _zdroj(".github/workflows/daily_pipeline.yml")
    ok("SE_ENABLED: ${{ vars.SE_ENABLED }}" in wf, "daily_pipeline: chybí proměnná SE_ENABLED")
    ok('if [ "${SE_ENABLED:-}" = "true" ]; then' in wf, "daily_pipeline: švédský slot má být za přepínačem")
    for o, repo in REPA.items():
        ok(f"'{o}':" in wf and f"('{repo}'," in wf and f"'demos-{repo}')" in wf, f"daily_pipeline: klon repa pro {o}")
        ok(wf.count(f"'{o}':'demos-{repo}'") == 2, f"daily_pipeline: push a ověření dem pro {o}")
        ok(len(re.findall(rf'SE_OBORY=\'[^\']*"{o}"', wf)) >= 2, f"daily_pipeline: {o} má jet aspoň ve dvou dvojicích")
    ok(re.search(r"'elektrikar_se':\s+\('elektrikar-se',\s+'demos-elektrikar-se'\)", wf), "klon elektrikar-se")
    ok("url = f'https://github.com/strankyprovas/{repo}.git'" in wf, "adresa klonu")
    # rotace: každý den právě dva různé švédské obory
    m = re.search(r'if \[ "\$\{SE_ENABLED:-\}" = "true" \]; then\n\s+case "\$\(date -u \+%u\)" in\n(.*?)esac', wf, re.S)
    ok(bool(m), "daily_pipeline: blok švédské rotace nenalezen")
    if m:
        dny = {}
        for vzor, obory in re.findall(r"^\s*([0-9|*]+)\) SE_OBORY='([^']*)' ;;", m.group(1), re.M):
            dvojice = re.findall(r'"([a-z_]+)"', obory)
            for d in (range(1, 8) if vzor == "*" else [int(x) for x in vzor.split("|")]):
                dny.setdefault(d, dvojice)
        ok(sorted(dny) == list(range(1, 8)), f"rotace nepokrývá celý týden: {sorted(dny)}")
        ok(all(len(set(v)) == 2 and set(v) <= set(OBORY) for v in dny.values()), f"každý den dva různé obory: {dny}")
        pocty = {o: sum(o in v for v in dny.values()) for o in OBORY}
        ok(all(4 <= p <= 5 for p in pocty.values()), f"každý obor 4–5× týdně: {pocty}")
    ok("endsWith(matrix.industry, '_se')) && 30" in wf, "švédské obory mají mít nejvýš 30 minut")
    ok("!endsWith(matrix.industry, '_se')" in wf, "švédské obory nepotřebují Chromium")
    ok('== *_se ]]; then' in wf and wf.count("--target 5 --max-total 7") == 4, "švédský slot po 7 demech")
    ok("x.endswith(('_sk','_fr'))" in wf, "švédské obory se řadí za slovenské a francouzské")
    # vložení do matice (stejný výraz jako ve workflow)
    import json
    for matice, cekam in (['["masaze_sk","kvetinarstvi_sk","masaze_fr","elektrikar_fr","masaze","psycholog"]', 4],
                          ['["masaze","psycholog"]', 0], ['["eshop","masaze"]', 0]):
        mm = json.loads(matice)
        i = sum(1 for x in mm if x.endswith(("_sk", "_fr")))
        ok(i == cekam, f"pozice švédských oborů v matici {matice}: {i}")
    sd = _zdroj(".github/workflows/send_drafts.yml")
    ok("SE_ENABLED: ${{ vars.SE_ENABLED }}" in sd and f"M365_SE_USER: {SCHRANKA}" in sd
       and "M365_SE_PASSWORD: ${{ secrets.M365_SE_PASSWORD }}" in sd, "send_drafts.yml: švédská schránka")
    ok("--fr-daily-cap 10 --se-daily-cap 10" in sd, "send_drafts.yml: švédský strop stejný jako francouzský")
    fu = _zdroj(".github/workflows/follow_ups.yml")
    ok("SE_FOLLOWUPS_ENABLED: ${{ vars.SE_FOLLOWUPS_ENABLED }}" in fu and "SE_ENABLED: ${{ vars.SE_ENABLED }}" in fu
       and "M365_SE_PASSWORD: ${{ secrets.M365_SE_PASSWORD }}" in fu, "follow_ups.yml: švédské přepínače")
    td = _zdroj(".github/workflows/test_dorucitelnosti.yml")
    ok("jen_se:" in td and "--jen-se" in td and "M365_SE_PASSWORD: ${{ secrets.M365_SE_PASSWORD }}" in td,
       "test_dorucitelnosti.yml: vstup jen_se")
    ok('"--jen-se"' in _zdroj("test_dorucitelnosti.py"), "test_dorucitelnosti.py: přepínač --jen-se")
    oz = _zdroj(".github/workflows/odpoved_zeme.yml")
    ok("options: [fr, sk, se, fi]" in oz and "M365_SE_PASSWORD: ${{ secrets.M365_SE_PASSWORD }}" in oz,
       "odpoved_zeme.yml: volba se")
    for soubor in (".github/workflows/daily_pipeline.yml", ".github/workflows/send_drafts.yml",
                   ".github/workflows/follow_ups.yml"):
        ok("SE_ENABLED: 'true'" not in _zdroj(soubor) and "SE_ENABLED: true" not in _zdroj(soubor),
           f"{soubor}: SE_ENABLED nesmí být natvrdo zapnuté")
    import odpoved_zeme as o
    msg, od = o.sestav("se", "a@b.se", "Re: Förslag på hemsida", "Hej,\n\ntack för svaret.\n\nMatyáš", "abc@host")
    ok(od == SCHRANKA and SCHRANKA in msg["From"], f"odpověď ze švédské schránky: {od}")
    ok(o.SCHRANKY["se"][2] == "M365_SE_PASSWORD", "odpoved_zeme: secret švédské schránky")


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
