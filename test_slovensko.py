#!/usr/bin/env python3
"""Testy slovenské větve (kampaň StránkyPreVás, obor psycholog_sk).

Čisté jednotkové testy: žádná síť, žádný Gmail, žádné Sheety, žádné SMTP.
Odesílání se zkouší proti falešnému Gmailu, falešné tabulce a falešnému SMTP.

Spuštění:  python3 test_slovensko.py        (kód 0 = vše v pořádku)

Části, které potřebují balíčky nenainstalované v daném prostředí (gspread,
google-api-python-client, anthropic, bs4…), se přeskočí a vypíšou se jako
PŘESKOČENO — nepočítají se jako úspěch.
"""
import base64
import os
import re
import sys
import time

CHYBY = []
OK = 0
PRESKOCENO = []

CESKE_ZNAKY = re.compile(r"[ěřůĚŘŮ]")
ROOT = os.path.dirname(os.path.abspath(__file__))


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
        print(f"– PŘESKOČENO {nazev}: {e}")
    except Exception as e:  # pád testu je chyba, ne přeskočení
        import traceback
        traceback.print_exc()
        CHYBY.append(f"{nazev}: výjimka {type(e).__name__}: {e}")


FIRMA = {
    "name": "Psychologická ambulancia Mgr. Jana Nováková",
    "email": "ambulancia@novakova-psycholog.sk",
    "website": "",
    "category": "bez_webu",
    "industry": "psycholog_sk",
    "slug": "psychologicka-ambulancia-mgr-jana-novakova",
}
DEMO = "https://strankyprovas.github.io/psycholog-sk/psychologicka-ambulancia-mgr-jana-novakova/"


# ── 1. Trh ───────────────────────────────────────────────────────────────────
def t_trh():
    from industries import market_of, INDUSTRIES, get_industry
    ok(market_of("psycholog_sk") == "sk", "market_of(psycholog_sk) má být sk")
    ok(market_of(" Psycholog_SK ") == "sk", "market_of má snést mezery a velká písmena")
    for k in ("psycholog", "restaurace", "", None, "sk", "skola", "psycholog-sk", "neznamy"):
        ok(market_of(k) == "cz", f"market_of({k!r}) má být cz")
    ok(market_of("neznamy_sk") == "sk", "market_of(neznamy_sk) má být sk")
    ok("psycholog_sk" in INDUSTRIES, "psycholog_sk chybí v INDUSTRIES")
    ceske = [k for k in INDUSTRIES if market_of(k) == "sk"]
    ok(ceske == ["psycholog_sk", "masaze_sk", "kvetinarstvi_sk"], f"slovenské obory nesedí: {ceske}")
    for k in ceske:
        d = get_industry(k)
        t = " ".join(str(v) if not isinstance(v, list) else " ".join(v) for v in d.values())
        ok(not CESKE_ZNAKY.search(t), f"texty oboru {k} obsahují ě/ř/ů")
        for pole in ("sk_pre_koho", "sk_hladanie", "sk_podnik", "sk_k_nemu", "sk_referencie",
                     "taglines", "subtitles", "about_texts", "about_short", "osm_filter"):
            ok(d.get(pole), f"{k} nemá {pole}")
    ind = get_industry("psycholog_sk")
    texty = " ".join(str(v) if not isinstance(v, list) else " ".join(v) for v in ind.values())
    ok(not CESKE_ZNAKY.search(texty), "texty oboru psycholog_sk obsahují ě/ř/ů")
    ok("—" not in texty, "texty oboru psycholog_sk obsahují dlouhou pomlčku")
    for klic in ("osm_filter", "taglines", "subtitles", "about_texts", "about_short"):
        ok(ind.get(klic), f"psycholog_sk nemá {klic}")


# ── 2. Filtr domén oběma směry ───────────────────────────────────────────────
def t_domeny():
    from instituce import je_zahranicni as z
    # český trh (výchozí) — beze změny
    ok(z("a@firma.sk") == "firma.sk", "CZ: .sk má být zahraniční")
    ok(z("a@firma.cz") == "", "CZ: .cz nesmí být zahraniční")
    ok(z("a@firma.de") == "firma.de", "CZ: .de má být zahraniční")
    ok(z("a@gmail.com") == "", "CZ: .com projde")
    ok(z("", "https://www.firma.sk/kontakt") == "firma.sk", "CZ: web na .sk má být zahraniční")
    # slovenský trh — obráceně
    ok(z("a@firma.sk", market="sk") == "", "SK: .sk nesmí být zahraniční")
    ok(z("a@firma.cz", market="sk") == "firma.cz", "SK: .cz má být zahraniční")
    ok(z("a@seznam.cz", market="sk") == "seznam.cz", "SK: seznam.cz má být zahraniční")
    ok(z("a@firma.de", market="sk") == "firma.de", "SK: .de má být zahraniční")
    ok(z("a@firma.hu", market="sk") == "firma.hu", "SK: .hu má být zahraniční")
    ok(z("a@firma.pl", market="sk") == "firma.pl", "SK: .pl má být zahraniční")
    for d in ("gmail.com", "firma.eu", "firma.net", "firma.org", "azet.sk", "zoznam.sk"):
        ok(z(f"a@{d}", market="sk") == "", f"SK: {d} má projít")
    ok(z("a@gmail.com", "https://www.prax.cz", market="sk") == "prax.cz", "SK: web na .cz má být zahraniční")
    ok(z("a@gmail.com", "https://www.prax.sk", market="sk") == "", "SK: web na .sk projde")


# ── 3. Instituce ─────────────────────────────────────────────────────────────
def t_instituce():
    from instituce import je_instituce as j
    vyradit = [
        ("Základná škola Mierová", "skola@zsmierova.sk", ""),
        ("Stredná odborná škola obchodu", "info@sos.sk", ""),
        ("Materská škola Slniečko", "ms@slniecko.sk", ""),
        ("Fakultná nemocnica Trnava", "sekretariat@fntt.sk", ""),
        ("Psychologická ambulancia, Nemocnica Poprad", "psycholog@gmail.com", ""),
        ("Poliklinika Tehelná – psychológ", "psycholog@gmail.com", ""),
        ("Psychiatrická liečebňa Sučany", "info@pls.sk", ""),
        ("Mestský úrad Žilina", "podatelna@zilina.sk", ""),
        ("Obecný úrad Lehota", "starosta@lehota.sk", ""),
        ("Okresný úrad Nitra", "ou@nitra.sk", ""),
        ("Úrad práce, sociálnych vecí a rodiny", "a@upsvr.gov.sk", ""),
        ("Obec Lehota", "obec@lehota.sk", ""),
        ("Mesto Trnava", "info@trnava.sk", ""),
        ("Univerzita Komenského – psychologická poradňa", "poradna@uniba.sk", ""),
        ("Ministerstvo zdravotníctva", "a@health.gov.sk", ""),
        ("Centrum pedagogicko-psychologického poradenstva a prevencie", "info@poradna.sk", ""),
        ("CPPPaP Trnava", "cpppap@gmail.com", ""),
        ("CPP Nitra", "sekretariat@gmail.com", ""),
        ("Centrum poradenstva a prevencie Senec", "senec@gmail.com", ""),
        ("Mgr. Jana Nováková", "novakova@cppnitra.sk", ""),
        ("Mgr. Jana Nováková", "novakova@nemocnicapoprad.sk", ""),
        ("Centrum pre deti a rodiny Trenčín", "cdr@gmail.com", ""),
        ("Domov sociálnych služieb Prameň", "dss@gmail.com", ""),
        ("Školský psychológ – Gymnázium Hlohovec", "psycholog@gmail.com", ""),
        ("Špeciálnopedagogická poradňa", "spp@gmail.com", ""),
    ]
    projit = [
        ("Psychologická ambulancia Mgr. Jana Nováková", "ambulancia@novakova-psycholog.sk", ""),
        ("PhDr. Ján Kováč – psychoterapia", "jan.kovac@gmail.com", "https://psychoterapia-kovac.sk"),
        ("Mensana s.r.o.", "info@mensana.sk", "https://www.mensana.sk"),
        ("Psychologické centrum Harmónia", "harmonia@azet.sk", ""),
        ("Poradňa pre vzťahy", "poradna@zoznam.sk", ""),
        ("MS Psyché s.r.o.", "info@psyche-centrum.sk", ""),
    ]
    for n, e, w in vyradit:
        ok(j(n, e, w, market="sk"), f"SK instituce: mělo se vyřadit {n} <{e}>")
    for n, e, w in projit:
        d = j(n, e, w, market="sk")
        ok(not d, f"SK instituce: nemělo se vyřadit {n} <{e}> → {d}")
    # české chování: slovenská pravidla se bez market="sk" neuplatní
    ok(j("CPP Nitra", "sekretariat@gmail.com", "") == "", "CZ: slovenská zkratka CPP nesmí vyřazovat")
    ok(j("Poliklinika Tehelná", "a@gmail.com", "") == "", "CZ: 'poliklinika' nesmí vyřazovat")
    ok(j("ZŠ a MŠ Ostřešany", "reditel@zsostresany.cz", ""), "CZ: česká škola se má vyřadit dál")


# 15. 12. 2026: v zahraničním mailu nesmí být Česko v žádném jazyce, česká
# doména ani nabídka hovoru (komunikace jen e-mailem).
BEZ_CESKA = re.compile(r"Česk|Čech|Tšek|Tjeck|tchèque|Tchéqu|Czech|\.cz\b|krátky hovor|zavolať|zavolám|zavoláme", re.I)

BEZ_CASTKY = re.compile(r"€|\bkr\b|Kč|\bEUR\b|\bSEK\b|249|349|3\s?990")


# ── 4. Texty mailů ───────────────────────────────────────────────────────────
def t_maily():
    from email_template import (generate_email, SK_ODHLASENIE, SK_CITY_LOCATIVE,
                                sk_subject)
    varianty = {
        "bez_webu": dict(FIRMA),
        "spatny_web": dict(FIRMA, category="spatny_web", website="https://www.novakova-psycholog.sk/"),
    }
    for kat, firma in varianty.items():
        for mesto in ("Trnava", "Neznáma Lehota", ""):
            m = generate_email(firma, demo_url=DEMO, city=mesto)
            telo, html, predmet = m["body"], m["html_body"], m["subject"]
            kde = f"{kat}/{mesto or '-'}"
            ok(telo.rstrip().split("\n")[-1] == SK_ODHLASENIE, f"{kde}: poslední řádek není odhlašovací věta")
            ok(SK_ODHLASENIE in html, f"{kde}: HTML nemá odhlašovací větu")
            for co, text in (("tělo", telo), ("html", html), ("předmět", predmet)):
                ok(not CESKE_ZNAKY.search(text), f"{kde}: {co} obsahuje ě/ř/ů: {CESKE_ZNAKY.findall(text)}")
                ok("—" not in text, f"{kde}: {co} obsahuje dlouhou pomlčku")
                ok(not BEZ_CESKA.search(text), f"{kde}: {co} zmiňuje Česko, českou doménu nebo hovor: {BEZ_CESKA.findall(text)}")
                ok("+420" not in text and "797 979" not in text and "797979" not in text,
                   f"{kde}: {co} obsahuje telefon")
                ok("StránkyProVás" not in text and "strankyprovas.cz" not in text,
                   f"{kde}: {co} obsahuje českou značku")
                ok("Kč" not in text, f"{kde}: {co} obsahuje Kč")
            poradi = [telo.find(x) for x in ("\n• ", "Ako to vyriešime\n• ", "Čo to prinesie\n• ", f"\n→ {DEMO}\n",
                                             "Rád vám k tomu poviem viac, stačí odpovedať na tento e-mail.",
                                             "https://strankyprevas.sk/terapeuti/")]
            ok(-1 not in poradi and poradi == sorted(poradi), f"{kde}: stavba mailu jako u českého: {poradi}")
            ok(telo.count("\n• ") >= 9 and "<strong>Ako to vyriešime</strong>" in html, f"{kde}: odrážky a nadpisy")
            ok("s kamarátom Kryštofom už niekoľko rokov robíme moderné weby pre psychológov a terapeutov." in telo,
               f"{kde}: úvod bez země")
            ok("Matyáš Vrba\nStránkyPreVás, strankyprevas.sk" in telo, f"{kde}: chybí podpis")
            ok(not BEZ_CASTKY.search(telo) and not BEZ_CASTKY.search(html), f"{kde}: v mailu nemá být žádná částka")
            ok(DEMO in telo and f'href="{DEMO}"' in html, f"{kde}: chybí odkaz na demo")
            ok(firma["name"] in telo and firma["name"] in predmet, f"{kde}: chybí název praxe")
            ok(len(telo) < 2600, f"{kde}: mail je moc dlouhý ({len(telo)} znaků)")
            ok(m.get("ab_variant") == "sk", f"{kde}: ab_variant má být 'sk'")
            ok("<img" not in html, f"{kde}: slovenský mail nemá mít tracking pixel")
            if mesto == "Trnava":
                # město je jen v úvodu varianty bez webu (stejně jako v českém mailu)
                ok(("v Trnave" in telo) == (kat == "bez_webu"), f"{kde}: město v lokálu")
            else:
                ok("Lehota" not in telo and "  " not in telo, f"{kde}: neznámé město se nemá vypisovat")
    ok("ukážku webu" in sk_subject("X", "bez_webu"), "předmět bez_webu")
    ok("ukážku nového webu" in sk_subject("X", "spatny_web"), "předmět spatny_web")
    bez = generate_email(varianty["bez_webu"], demo_url=DEMO, city="Trnava")["body"]
    spatny = generate_email(varianty["spatny_web"], demo_url=DEMO, city="Trnava")["body"]
    ok("(Vlastný web som k vám nikde nenašiel." in bez and "ospravedlňujem sa" in bez, "bez_webu: chybí věta o nenalezeném webu")
    ok("Čo je teraz problém\n• " in bez and "Na čo sa dnes pri webe hľadí\n• " in spatny, "nadpis sekce problémů podle varianty")
    s_nalezem = generate_email(dict(varianty["spatny_web"], reasons=["❌ Chybí viewport meta tag"]), demo_url=DEMO, city="Trnava")["body"]
    ok("web novakova-psycholog.sk nie je plne prispôsobený pre mobily" in s_nalezem and "Čo je teraz problém" in s_nalezem,
       "spatny_web s nálezem: tvrzení o mobilu")
    ok("nie je plne prispôsobený pre mobily" not in spatny, "spatny_web bez nálezu: netvrdit nic o mobilu")
    ok("novakova-psycholog.sk" in spatny and "www." not in spatny, "spatny_web: chybí doména webu (bez www)")
    ok("nenašiel" not in spatny, "spatny_web: nesmí tvrdit, že web nemají")
    ok(not CESKE_ZNAKY.search(" ".join(SK_CITY_LOCATIVE.values())), "lokály měst obsahují ě/ř/ů")
    # český mail se nezměnil ve své podstatě (jazyk, značka)
    cz = generate_email(dict(FIRMA, industry="psycholog"), demo_url=DEMO, city="Brno")
    ok("Dobrý den" in cz["body"] and "StránkyProVás" in cz["body"], "CZ mail má zůstat český")


def t_ai_vypnuta():
    import ai_email
    puvodni = ai_email.ANTHROPIC_API_KEY, ai_email.anthropic.Anthropic

    def _nesmi(*a, **k):
        raise AssertionError("AI se pro slovenský trh nesmí volat")
    try:
        ai_email.ANTHROPIC_API_KEY = "klic-je-nastaveny"
        ai_email.anthropic.Anthropic = _nesmi
        m = ai_email.generate_ai_email(dict(FIRMA), demo_url=DEMO, city="Trnava")
        ok("Dobrý deň" in m["body"] and "Ako to vyriešime" in m["body"], "AI větev pro SK má vrátit slovenskou šablonu")
        try:
            ai_email.generate_assistant_email(dict(FIRMA))
            ok(False, "asistentský (český) mail se pro SK nesmí dát vygenerovat")
        except ValueError:
            ok(True, "")
    finally:
        ai_email.ANTHROPIC_API_KEY, ai_email.anthropic.Anthropic = puvodni


# ── 5. Šablona dema ──────────────────────────────────────────────────────────
def t_sablona():
    import generator
    cesta = os.path.join(ROOT, "template", "psycholog_sk.html")
    ok(os.path.exists(cesta), "chybí template/psycholog_sk.html")
    sk = open(cesta, encoding="utf-8").read()
    cz = open(os.path.join(ROOT, "template", "psycholog.html"), encoding="utf-8").read()
    ok(not CESKE_ZNAKY.search(sk), f"šablona obsahuje ě/ř/ů: {sorted(set(CESKE_ZNAKY.findall(sk)))}")
    ok('<html lang="sk">' in sk, "šablona nemá lang=sk")
    ok('href="https://strankyprevas.sk">StránkyPreVás</a>' in sk, "patička neodkazuje na strankyprevas.sk")
    for zakazane in ("strankyprovas.cz", "StránkyProVás", " Kč", "+420", "matyas.vrbaa@gmail.com", "celá ČR", "celou ČR"):
        ok(zakazane not in sk, f"šablona obsahuje české '{zakazane}'")
    ok("€" in sk, "ceník v šabloně není v eurech")
    pl = lambda t: sorted(re.findall(r"RESTAURANT_[A-Z_]+|PHOTO_\d|GOOGLE_MAPS_EMBED|GALLERY_PHOTOS_JS|SPECIAL_IMAGE", t))
    ok(pl(sk) == pl(cz), "zástupné značky se liší od české šablony")
    js = lambda t: re.findall(r"<script>.*?</script>", t, re.S)
    ok(js(sk) == js(cz), "JavaScript se liší od české šablony")
    ok(generator.INDUSTRY_TEMPLATES.get("psycholog_sk") == "psycholog_sk.html", "generator nemá šablonu psycholog_sk")
    ok(generator.get_template_path("psycholog_sk", "x")[0] == cesta, "get_template_path nevrací slovenskou šablonu")
    html = generator.pridej_beacon(generator.generate_demo(dict(
        FIRMA, address="Hlavná 12, 91701 Trnava, Slovensko", city="Trnava", city_real="Trnava",
        local_photos=["/x/photo_1.jpg", "/x/photo_2.jpg"], rating=4.8, reviews_count=120)), FIRMA["slug"])
    ok("RESTAURANT_" not in html and "PHOTO_" not in html and "GOOGLE_MAPS_EMBED" not in html,
       "v demu zůstaly nevyplněné značky")
    ok(FIRMA["name"] in html and "Trnava" in html, "demo neobsahuje název / město")
    ok("track/d.php?s=" + FIRMA["slug"] in html, "demo nemá beacon návštěv")
    ok(not CESKE_ZNAKY.search(html), "vygenerované demo obsahuje ě/ř/ů")
    bez_tel = generator.generate_demo(dict(FIRMA, phone="", email=""))
    ok("+421 900 000 000" in bez_tel and "+420" not in bez_tel, "výchozí telefon v demu má být slovenský")


# ── 6. Hledání: Nominatim, města, fotky ──────────────────────────────────────
def t_scraper():
    import scraper
    p = scraper._nominatim_params("Trnava", "sk")
    ok(p.get("countrycodes") == "sk" and "Slovakia" in p["q"], "SK Nominatim má hledat na Slovensku")
    ok(scraper._nominatim_params("Brno") == {"q": "Brno, Czech Republic", "format": "json", "limit": 1},
       "CZ Nominatim dotaz se změnil")
    volani = []
    puvodni = scraper.requests.get

    class R:
        def json(self):
            return [{"boundingbox": ["48.3", "48.4", "17.5", "17.6"]}]
    try:
        scraper.requests.get = lambda url, params=None, **k: (volani.append(params), R())[1]
        ok(scraper._get_city_bbox("Trnava", "sk") == (48.3, 17.5, 48.4, 17.6), "bbox se špatně převádí")
        scraper._get_city_bbox("Brno")
    finally:
        scraper.requests.get = puvodni
    ok(volani[0].get("countrycodes") == "sk", "SK bbox neposlal countrycodes=sk")
    ok("countrycodes" not in volani[1] and volani[1]["q"] == "Brno, Czech Republic", "CZ bbox se změnil")
    ok(scraper.slugify_sk("Poradňa Ľubomíra Kôša – Mäta") == "poradna-lubomira-kosa-mata", "slugify_sk")
    ok(scraper.slugify("Čaj & Káva Ů") == "caj-kava-u", "český slugify se nesmí změnit")
    ok(scraper.STOCK_PHOTOS_ALIAS.get("psycholog_sk") == "psycholog", "fotky psycholog_sk mají jít z psycholog")
    ok(os.path.isdir(os.path.join(scraper.STOCK_PHOTOS_DIR, "psycholog")), "chybí stock_photos/psycholog")
    # slovenské dohledání webu nesmí sáhnout na Seznam ani české katalogy
    adresy = []

    class Prazdna:
        text = ""
        status_code = 200
    try:
        scraper.requests.get = lambda url, **k: (adresy.append(url), Prazdna())[1]
        vysl = scraper.discover_website_detail("Psychológ Test", "Trnava", "", "", market="sk")
    finally:
        scraper.requests.get = puvodni
    ok(vysl == ("", "nenalezeno"), f"SK dohledání bez kandidátů má vrátit nenalezeno, vrací {vysl}")
    ok(adresy and not any("seznam.cz" in a or "firmy.cz" in a for a in adresy),
       f"SK dohledání volalo český zdroj: {adresy}")


def t_mesta():
    import run_all_cities as rac
    mesta = rac.load_cities_sk()
    ok(60 <= len(mesta) <= 90, f"slovenských měst má být 60–90, je {len(mesta)}")
    ok(mesta[:10] == ["Bratislava", "Košice", "Prešov", "Žilina", "Nitra", "Banská Bystrica",
                      "Trnava", "Trenčín", "Martin", "Poprad"], "prvních 10 měst nesedí")
    ok(len(set(mesta)) == len(mesta), "slovenská města obsahují duplicity")
    ok(not any(CESKE_ZNAKY.search(m) for m in mesta), "v seznamu je město s ě/ř/ů")
    from email_template import SK_CITY_LOCATIVE
    chybi = [m for m in mesta if m not in SK_CITY_LOCATIVE]
    ok(not chybi, f"města bez lokálu: {chybi}")
    ok(rac.cities_for("psycholog_sk") == mesta, "cities_for(psycholog_sk) má vrátit slovenský seznam")
    ok(rac._offset_path("psycholog_sk") != rac._offset_path("psycholog")
       and rac._offset_path("psycholog_sk").endswith("psycholog_sk.txt"), "pozice SK musí být ve vlastním souboru")
    import main
    ok(main.INDUSTRY_DEMOS_DIR["psycholog_sk"].endswith("demos-psycholog-sk"), "main: adresář dem")
    ok(main.INDUSTRY_PAGES_URL["psycholog_sk"] == "https://strankyprovas.github.io/psycholog-sk", "main: URL dem")
    wf = open(os.path.join(ROOT, ".github", "workflows", "daily_pipeline.yml"), encoding="utf-8").read()
    ok(wf.count("'psycholog_sk'") == 3, "workflow: psycholog_sk má být ve všech třech slovnících")
    for k, repo in (("masaze_sk", "masaze-sk"), ("kvetinarstvi_sk", "kvetinarstvi-sk")):
        ok(wf.count(f"'{k}'") == 3, f"workflow: {k} má být ve všech třech slovnících")
        ok(main.INDUSTRY_DEMOS_DIR[k].endswith(f"demos-{repo}"), f"main: adresář dem {k}")
        ok(main.INDUSTRY_PAGES_URL[k] == f"https://strankyprovas.github.io/{repo}", f"main: URL dem {k}")
        ok(rac.cities_for(k) == mesta, f"cities_for({k}) má vrátit slovenský seznam")
    import json as _json, subprocess as _sp, re as _re
    # každý den v týdnu: dva různé slovenské obory, všechny známé
    blok = wf[wf.index('if [ "${SK_ENABLED:-}" = "true" ]; then'):]
    blok = blok[:blok.index("MATRIX=")]
    for den in range(1, 8):
        m = None
        for vzor, obory in _re.findall(r"^\s*([0-9|*]+)\) SK_OBORY='([^']+)' ;;", blok, _re.M):
            if vzor == "*" or str(den) in vzor.split("|"):
                m = _json.loads(f"[{obory}]")[0].split("+"); break
        ok(m and len(m) == 2 and len(set(m)) == 2 and all(o in main.INDUSTRY_DEMOS_DIR and o.endswith("_sk") for o in m),
           f"SK obory pro den {den}: {m}")
    ok("('psycholog-sk', 'demos-psycholog-sk')" in wf, "workflow: repo psycholog-sk")
    sd = open(os.path.join(ROOT, ".github", "workflows", "send_drafts.yml"), encoding="utf-8").read()
    ok("M365_SK_PASSWORD: ${{ secrets.M365_SK_PASSWORD }}" in sd and "M365_SK_USER: info@strankyprevas.sk" in sd
       and "--sk-daily-cap 20" in sd, "send_drafts.yml: chybí slovenské proměnné / strop")
    for soubor in ("daily_pipeline.yml", "send_drafts.yml", "follow_ups.yml"):
        t = open(os.path.join(ROOT, ".github", "workflows", soubor), encoding="utf-8").read()
        ok("group: google-oauth-token" in t and "cancel-in-progress: false" in t, f"{soubor}: zámek tokenu")


def t_obor():
    from obor import nesedi_obor as n
    for nazev, web in (("Psychologická ambulancia Mgr. Jana Nováková", ""), ("Mgr. Jana Nováková", ""),
                       ("Terapia Harmónia s.r.o.", ""), ("Poradňa pre vzťahy", ""),
                       ("Novák Consulting s.r.o.", "https://www.psychoterapia-novak.sk")):
        ok(n("psycholog_sk", nazev, web) == "", f"obor: {nazev} má projít")
    ok(n("psycholog_sk", "Autoservis Kováč"), "obor: autoservis nemá projít")
    ok(n("psycholog_sk", "Novák Consulting s.r.o."), "obor: firma bez oborového slova nemá projít")
    ok(n("psycholog", "Terapia Renée") == "" and n("logoped", "Terapia Renée") == "",
       "obor: slovenské 'terapia' nesmí u českých oborů nikoho vyřadit")


# ── 7. Draft: hlavička trhu ──────────────────────────────────────────────────
def t_draft():
    from gmail_draft import build_draft_message
    from config import REPLY_TO
    sk = build_draft_message("a@prax.sk", "Predmet", "telo", "<p>telo</p>", market="sk")
    cz = build_draft_message("a@firma.cz", "Předmět", "tělo", "<p>tělo</p>")
    ok(sk["X-SPV-Market"] == "sk", "SK draft nemá hlavičku X-SPV-Market: sk")
    ok(sk["Reply-To"] is None, "SK draft nesmí mít české Reply-To")
    ok(cz["X-SPV-Market"] is None, "CZ draft nesmí mít hlavičku trhu")
    ok((cz["Reply-To"] or "") == (REPLY_TO or ""), "CZ draft má mít původní Reply-To")
    ok(b"X-SPV-Market: sk" in sk.as_bytes(), "hlavička není v surové zprávě")


# ── 8. Odesílání ─────────────────────────────────────────────────────────────
def t_send_pomocne():
    import send_drafts as sd
    from email import message_from_bytes
    from gmail_draft import build_draft_message
    # předměty
    p_sk = "Psychologická ambulancia Mgr. Jana Nováková – pripravil som vám ukážku webu"
    p_cz = "Kavárna U Mostu – připravil jsem vám ukázku webu"
    ok(sd.urci_trh("sk", "cokoli") == "sk", "trh podle hlavičky")
    ok(sd.urci_trh("SK ", "") == "sk", "hlavička velkými písmeny")
    ok(sd.urci_trh("", p_sk) == "sk", "trh podle slovenského předmětu")
    ok(sd.urci_trh("", "Dotaz", DEMO) == "sk", "trh podle slovenského dema")
    ok(sd.urci_trh("", p_cz, "https://strankyprovas.github.io/psycholog/neco/") == "cz", "český draft má být cz")
    ok(sd.urci_trh("", "", "") == "cz" and sd.urci_trh("cz", "x") == "cz", "výchozí trh je cz")
    ok(sd.odvetvi_z_dema(DEMO) == "psycholog_sk", "odvětví z adresy dema")
    ok(sd._je_outreach(p_sk, "sk") and not sd._je_outreach("Re: " + p_sk, "sk"), "SK outreach podle předmětu")
    ok(not sd._je_outreach("Dobrý deň, posielam podklady", "sk"), "ruční slovenská pošta není outreach")
    ok(not sd._je_outreach(p_sk), "slovenský předmět není český outreach (nesmí se mazat českým pravidlem)")
    ok(sd._je_outreach(p_cz) and sd._nazev_z_predmetu(p_cz) == "Kavárna U Mostu", "CZ heuristiky beze změny")
    ok(sd._nazev_z_predmetu(p_sk, "sk") == "Psychologická ambulancia Mgr. Jana Nováková", "název ze SK předmětu")
    ok(sd._nazev_z_predmetu("Bez oddělovače", "sk") == "", "SK předmět bez názvu")
    ok("info@strankyprevas.sk" in sd.VLASTNI_ADRESY, "slovenská schránka má být mezi vlastními adresami")

    # výběr účtu
    stare = {k: os.environ.get(k) for k in ("M365_SK_USER", "M365_SK_PASSWORD", "M365_SK_REPLY_TO",
                                             "M365_ACCOUNTS", "M365_SMTP_USER", "M365_SMTP_PASS")}
    try:
        for k in stare:
            os.environ.pop(k, None)
        ok(sd._sk_account() is None, "bez hesla nesmí existovat slovenský účet")
        os.environ["M365_SK_PASSWORD"] = ""
        ok(sd._sk_account() is None, "prázdné heslo = žádný slovenský účet")
        os.environ["M365_SK_PASSWORD"] = "tajne-sk"
        ok(sd._sk_account() == ("info@strankyprevas.sk", "tajne-sk"), "výchozí slovenský účet")
        os.environ["M365_SK_USER"] = "jiny@strankyprevas.sk"
        ok(sd._sk_account() == ("jiny@strankyprevas.sk", "tajne-sk"), "slovenský účet z M365_SK_USER")
        os.environ.pop("M365_SK_USER")
        # slovenská schránka nesmí být v české rotaci, ani když ji tam někdo dá
        os.environ["M365_ACCOUNTS"] = "a@stranky-pro-vas.cz:h1|INFO@strankyprevas.sk:tajne-sk|b@stranky-pro-vas.cz:h2:2"
        os.environ["M365_SMTP_USER"] = "matyas@strankyprovas.cz"
        os.environ["M365_SMTP_PASS"] = "h0"
        sd._M365_ACCOUNTS = None
        ucty = sd._m365_accounts()
        ok(ucty and not any("strankyprevas.sk" in u.lower() for u, _ in ucty), f"česká rotace obsahuje slovenskou schránku: {ucty}")
        ok({u for u, _ in ucty} == {"a@stranky-pro-vas.cz", "b@stranky-pro-vas.cz", "matyas@strankyprovas.cz"},
           "česká rotace má obsahovat jen české schránky")
    finally:
        sd._M365_ACCOUNTS = None
        for k, v in stare.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

    # hlavičky odchozí slovenské zprávy
    surova = build_draft_message("a@prax.sk", p_sk, "telo", "<p>telo</p>", market="sk").as_bytes()
    m = sd._priprav_sk_zpravu(message_from_bytes(surova), "info@strankyprevas.sk", "")
    ok(m.get_all("From") and len(m.get_all("From")) == 1 and m["From"].endswith("<info@strankyprevas.sk>"),
       f"From slovenské zprávy: {m['From']}")
    ok("strankyprovas.cz" not in m["From"], "From nesmí být česká adresa")
    from email.header import decode_header, make_header
    ok(str(make_header(decode_header(m["From"]))) == "Matyáš Vrba <info@strankyprevas.sk>", "jméno odesílatele")
    ok(m["Reply-To"] is None, "bez M365_SK_REPLY_TO nesmí být Reply-To")
    ok(m["X-SPV-Market"] is None, "interní hlavička se nemá posílat příjemci")
    ok(m["To"] == "a@prax.sk", "příjemce se nesmí změnit")
    # i kdyby draft české Reply-To měl (ručně upravený), musí zmizet
    cz_draft = build_draft_message("a@prax.sk", p_sk, "telo", "<p>telo</p>").as_bytes()
    m2 = sd._priprav_sk_zpravu(message_from_bytes(cz_draft), "info@strankyprevas.sk", "")
    ok(m2["Reply-To"] is None, "české Reply-To se má ze slovenské zprávy odstranit")
    m3 = sd._priprav_sk_zpravu(message_from_bytes(surova), "info@strankyprevas.sk", "odpovede@strankyprevas.sk")
    ok(m3["Reply-To"] == "odpovede@strankyprevas.sk", "Reply-To z M365_SK_REPLY_TO")


class _Req:
    def __init__(self, vysledek):
        self.vysledek = vysledek

    def execute(self):
        if isinstance(self.vysledek, Exception):
            raise self.vysledek
        return self.vysledek


class FakeGmail:
    """Falešné Gmail API: jen drafty, nic neodchází ven."""

    def __init__(self, drafty):
        self.drafty = dict(drafty)      # id → bytes
        self.smazane = []
        self.odeslano_gmailem = []

    def users(self):
        return self

    def drafts(self):
        return self

    def list(self, userId="me", pageToken=None, **k):
        return _Req({"drafts": [{"id": i} for i in self.drafty]})

    def get(self, userId="me", id=None, format="full", **k):
        from email import message_from_bytes
        raw = self.drafty[id]
        msg = message_from_bytes(raw)
        if format == "raw":
            return _Req({"message": {"raw": base64.urlsafe_b64encode(raw).decode()}})
        if format == "minimal":
            return _Req({"message": {"internalDate": str(int(time.time() * 1000))}})
        # Gmail API vrací hodnoty hlaviček už dekódované (ne =?utf-8?…?=)
        from email.header import decode_header, make_header
        hl = [{"name": k2, "value": str(make_header(decode_header(v)))} for k2, v in msg.items()]
        casti = [{"body": {"data": base64.urlsafe_b64encode(
            p.get_payload(decode=True) or b"").decode()}} for p in msg.walk() if not p.is_multipart()]
        return _Req({"message": {"payload": {"headers": hl, "parts": casti}}})

    def delete(self, userId="me", id=None):
        self.smazane.append(id)
        self.drafty.pop(id, None)
        return _Req({})

    def send(self, userId="me", body=None):
        self.odeslano_gmailem.append(body["id"])
        self.drafty.pop(body["id"], None)
        return _Req({})


class FakeSheet:
    def __init__(self, radky):
        from sheets import HEADERS
        self.h = HEADERS
        self.radky = radky

    def get_all_values(self):
        out = [list(self.h)]
        for r in self.radky:
            radek = [""] * len(self.h)
            for k, v in r.items():
                radek[self.h.index(k)] = v
            out.append(radek)
        return out


def _beh(drafty, env, argv, sheet_radky=(), smtp_chyba_pro=()):
    """Pustí send_drafts.main() proti falešnému světu. Vrací (gmail, smtp_log, zapisy_do_sheetu, vystup)."""
    import io
    import contextlib
    import smtplib
    import send_drafts as sd
    gmail = FakeGmail(drafty)
    smtp_log = []
    zapisy = []

    class FakeSMTP:
        def __init__(self, host, port, timeout=None):
            self.host = host
            self.user = None

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def ehlo(self):
            pass

        def starttls(self):
            pass

        def login(self, user, pwd):
            if user in smtp_chyba_pro:
                raise smtplib.SMTPAuthenticationError(535, b"5.7.139 Authentication unsuccessful")
            self.user = user

        def send_message(self, msg):
            smtp_log.append((self.user, msg))

    klice = ("M365_SK_USER", "M365_SK_PASSWORD", "M365_SK_REPLY_TO", "M365_ACCOUNTS", "M365_SMTP_USER",
             "M365_SMTP_PASS", "M365_MAIN_WEIGHT", "M365_REPLY_TO", "SK_DAILY_CAP")
    stare_env = {k: os.environ.get(k) for k in klice}
    stare = (sd.get_gmail_service, sd.get_or_create_sheet, sd.mark_email_sent, sd.demo_is_live,
             smtplib.SMTP, time.sleep, sys.argv)
    buf = io.StringIO()
    try:
        for k in klice:
            os.environ.pop(k, None)
        os.environ.update(env)
        sd._M365_ACCOUNTS = None
        sd._M365_RR = 0
        sd._M365_POCTY.clear()
        sd.get_gmail_service = lambda: gmail
        sd.get_or_create_sheet = lambda: FakeSheet(list(sheet_radky))
        sd.mark_email_sent = lambda sheet, email, note="", odvetvi="": (zapisy.append((email, odvetvi)), True)[1]
        sd.demo_is_live = lambda url, tries=2: True
        smtplib.SMTP = FakeSMTP
        time.sleep = lambda s: None
        sys.argv = ["send_drafts.py"] + list(argv)
        with contextlib.redirect_stdout(buf):
            sd.main()
    finally:
        (sd.get_gmail_service, sd.get_or_create_sheet, sd.mark_email_sent, sd.demo_is_live,
         smtplib.SMTP, time.sleep, sys.argv) = stare
        sd._M365_ACCOUNTS = None
        sd._M365_RR = 0
        sd._M365_POCTY.clear()
        for k, v in stare_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    return gmail, smtp_log, zapisy, buf.getvalue()


def t_send_beh():
    from datetime import datetime
    from email_template import generate_email
    from gmail_draft import build_draft_message

    def sk_draft(to, nazev="Psychologická ambulancia Mgr. Jana Nováková", market="sk", predmet=None):
        f = dict(FIRMA, name=nazev, email=to)
        m = generate_email(f, demo_url=DEMO, city="Trnava")
        return build_draft_message(to, predmet or m["subject"], m["body"], m["html_body"], market=market).as_bytes()

    def cz_draft(to, nazev="Kavárna U Mostu"):
        demo = "https://strankyprovas.github.io/kavarny/kavarna-u-mostu/"
        return build_draft_message(to, f"{nazev} – připravil jsem vám ukázku webu",
                                   f"Dobrý den,\n{demo}\n", f'<p>Dobrý den, <a href="{demo}">{demo}</a></p>').as_bytes()

    CZ_ENV = {"M365_ACCOUNTS": "a@stranky-pro-vas.cz:h1", "M365_SMTP_USER": "matyas@strankyprovas.cz",
              "M365_SMTP_PASS": "h0", "M365_REPLY_TO": "matyas@strankyprovas.cz"}
    SK_ENV = dict(CZ_ENV, M365_SK_PASSWORD="tajne-sk", M365_SK_USER="info@strankyprevas.sk")
    CESKE_UCTY = {"a@stranky-pro-vas.cz", "matyas@strankyprovas.cz"}
    ARGY = ["--delay", "0", "--jitter", "0", "--limit", "50", "--daily-cap", "90", "--sk-daily-cap", "10"]
    dnes = datetime.now().strftime("%d.%m.%Y") + " 08:00"

    def komu(log):
        return [(u, m["To"]) for u, m in log]

    # A) heslo slovenské schránky chybí → SK draft zůstane, český odejde česky
    g, log, zap, out = _beh({"cz1": cz_draft("kavarna@umostu.cz"), "sk1": sk_draft("ambulancia@prax.sk")}, CZ_ENV, ARGY)
    ok(komu(log) and all(u in CESKE_UCTY for u, _ in log) and [t for _, t in komu(log)] == ["kavarna@umostu.cz"],
       f"A: český draft má odejít českou schránkou: {komu(log)}")
    ok("sk1" in g.drafty and "sk1" not in g.smazane, "A: SK draft bez hesla musí zůstat v konceptech")
    ok(not g.odeslano_gmailem, "A: nic nesmí odejít přes Gmail")
    ok("chybí M365_SK_PASSWORD" in out, "A: v logu má být důvod ponechání SK draftu")
    ok(not any("prax.sk" in (m["To"] or "") for _, m in log), "A: slovenský příjemce nesmí dostat nic")

    # B) vše nastaveno → každý trh svou schránkou
    g, log, zap, out = _beh({"cz1": cz_draft("kavarna@umostu.cz"), "sk1": sk_draft("ambulancia@prax.sk"),
                             "cz2": cz_draft("bistro@naroh.cz", "Bistro Na Rohu")}, SK_ENV, ARGY)
    sk_log = [(u, m) for u, m in log if "prax.sk" in m["To"]]
    cz_log = [(u, m) for u, m in log if "prax.sk" not in m["To"]]
    ok(len(sk_log) == 1 and sk_log[0][0] == "info@strankyprevas.sk", f"B: SK draft má jít slovenskou schránkou: {komu(log)}")
    ok(len(cz_log) == 2 and all(u in CESKE_UCTY for u, _ in cz_log), f"B: české drafty českými schránkami: {komu(log)}")
    if sk_log:
        m = sk_log[0][1]
        ok(m["From"].endswith("<info@strankyprevas.sk>"), f"B: From SK mailu: {m['From']}")
        ok(m["Reply-To"] is None, f"B: SK mail nemá mít Reply-To, má {m['Reply-To']}")
        ok(m["X-SPV-Market"] is None, "B: interní hlavička nesmí odejít")
    for u, m in cz_log:
        ok(u.lower() in (m["From"] or "").lower() and "strankyprevas.sk" not in m["From"], f"B: From CZ mailu: {m['From']}")
        ok(m["Reply-To"] in ("matyas@strankyprovas.cz", "matyas.vrbaa@gmail.com"), f"B: Reply-To CZ mailu: {m['Reply-To']}")
    ok(not g.drafty, f"B: odeslané drafty se mají smazat, zbylo {list(g.drafty)}")
    ok(("ambulancia@prax.sk", "psycholog_sk") in zap, f"B: SK zápis do Sheetu má nést odvětví: {zap}")
    ok(("kavarna@umostu.cz", "") in zap, f"B: CZ zápis do Sheetu beze změny: {zap}")
    ok(not g.odeslano_gmailem, "B: nic nesmí odejít přes Gmail")

    # C) slovenský strop vyčerpán (10 slovenských řádků dnes) → SK zůstane, CZ jede dál
    sk_radky = [{"Email": f"p{i}@prax{i}.sk", "Stav": "osloveno", "Datum emailu": dnes, "Odvětví": "psycholog_sk"}
                for i in range(10)]
    g, log, zap, out = _beh({"cz1": cz_draft("kavarna@umostu.cz"), "sk1": sk_draft("ambulancia@prax.sk")},
                            SK_ENV, ARGY, sheet_radky=sk_radky)
    ok([t for _, t in komu(log)] == ["kavarna@umostu.cz"], f"C: při vyčerpaném SK stropu má odejít jen český: {komu(log)}")
    ok("sk1" in g.drafty, "C: SK draft má zůstat")
    ok("z toho dnes: 0" in out, "C: slovenské řádky se nesmí počítat do českého stropu")

    # D) český strop vyčerpán, slovenský ne → odejde jen slovenský
    cz_radky = [{"Email": f"c{i}@firma{i}.cz", "Stav": "osloveno", "Datum emailu": dnes, "Odvětví": "kavarna"}
                for i in range(3)] + sk_radky[:4]
    g, log, zap, out = _beh({"cz1": cz_draft("kavarna@umostu.cz"), "sk1": sk_draft("ambulancia@prax.sk")},
                            SK_ENV, ["--delay", "0", "--jitter", "0", "--limit", "50", "--daily-cap", "3",
                                     "--sk-daily-cap", "10"], sheet_radky=cz_radky)
    ok(komu(log) == [("info@strankyprevas.sk", "ambulancia@prax.sk")], f"D: má odejít jen slovenský: {komu(log)}")
    ok("cz1" in g.drafty and "cz1" not in g.smazane, "D: český draft má zůstat netknutý")
    # D2) český strop vyčerpán a slovenské heslo chybí → konec jako dřív
    g, log, zap, out = _beh({"cz1": cz_draft("kavarna@umostu.cz"), "sk1": sk_draft("ambulancia@prax.sk")},
                            CZ_ENV, ["--daily-cap", "3"], sheet_radky=cz_radky)
    ok(not log and set(g.drafty) == {"cz1", "sk1"} and "končím" in out, "D2: při vyčerpaném stropu bez SK se nemá dít nic")

    # E) slovenský strop platí i uvnitř běhu
    g, log, zap, out = _beh({f"sk{i}": sk_draft(f"p{i}@prax{i}.sk", f"Psychológ {i}") for i in range(5)},
                            SK_ENV, ["--delay", "0", "--jitter", "0", "--sk-daily-cap", "2"])
    ok(len(log) == 2 and len(g.drafty) == 3, f"E: mají odejít právě 2 slovenské maily, odešlo {len(log)}")
    # E2) --sk-daily-cap 0 = slovenské drafty se neposílají
    g, log, zap, out = _beh({"sk1": sk_draft("ambulancia@prax.sk")}, SK_ENV, ["--delay", "0", "--sk-daily-cap", "0"])
    ok(not log and "sk1" in g.drafty, "E2: strop 0 nemá poslat nic")

    # F) žádné M365 vůbec: český jde Gmailem (jako dřív), slovenský NIKDY
    g, log, zap, out = _beh({"cz1": cz_draft("kavarna@umostu.cz"), "sk1": sk_draft("ambulancia@prax.sk")}, {}, ARGY)
    ok(g.odeslano_gmailem == ["cz1"], f"F: Gmailem smí odejít jen český draft: {g.odeslano_gmailem}")
    ok("sk1" in g.drafty and not log, "F: slovenský draft bez M365 musí zůstat")

    # G) hlavička chybí, ale předmět / demo je slovenské → pořád slovenská cesta
    bez_hl = sk_draft("ambulancia@prax.sk", market="cz")
    ok(b"X-SPV-Market" not in bez_hl, "G: testovací draft nemá mít hlavičku")
    g, log, zap, out = _beh({"sk1": bez_hl}, CZ_ENV, ARGY)
    ok(not log and "sk1" in g.drafty and not g.odeslano_gmailem, "G: SK draft bez hlavičky nesmí odejít českou schránkou")
    g, log, zap, out = _beh({"sk1": bez_hl}, SK_ENV, ARGY)
    ok(komu(log) == [("info@strankyprevas.sk", "ambulancia@prax.sk")], f"G: SK draft bez hlavičky má jít slovenskou schránkou: {komu(log)}")
    jiny_predmet = sk_draft("ambulancia@prax.sk", market="cz", predmet="Ukážka webu")
    g, log, zap, out = _beh({"sk1": jiny_predmet}, CZ_ENV, ARGY)
    ok(not log and "sk1" in g.drafty and not g.odeslano_gmailem, "G: SK draft poznaný jen podle dema nesmí odejít českou schránkou")
    g, log, zap, out = _beh({"sk1": jiny_predmet}, SK_ENV, ARGY)
    ok(komu(log) == [("info@strankyprevas.sk", "ambulancia@prax.sk")], f"G: SK draft poznaný podle dema: {komu(log)}")

    # H) filtry domén a institucí u slovenských draftů
    g, log, zap, out = _beh({
        "sk_ok": sk_draft("ambulancia@prax.sk"),
        "sk_cz": sk_draft("ordinace@psycholog-brno.cz", "Psychológ Brno"),
        "sk_de": sk_draft("praxis@psychologe.de", "Psychológ Wien"),
        "sk_skola": sk_draft("psycholog@gmail.com", "Základná škola Mierová"),
        "sk_cpp": sk_draft("info@cppnitra.sk", "Mgr. Anna Kováčová"),
        "sk_azet": sk_draft("psycholog.kovac@azet.sk", "PhDr. Ján Kováč"),
    }, SK_ENV, ARGY)
    prijemci = sorted(t for _, t in komu(log))
    ok(prijemci == ["ambulancia@prax.sk", "psycholog.kovac@azet.sk"], f"H: odejít mají jen .sk praxe: {prijemci}")
    ok(set(g.smazane) >= {"sk_cz", "sk_de", "sk_skola", "sk_cpp"}, f"H: cizí domény a instituce se mají smazat: {g.smazane}")
    ok(all(u == "info@strankyprevas.sk" for u, _ in log), "H: vše slovenskou schránkou")
    # české pravidlo beze změny: český outreach na .sk se maže, na .cz odchází
    g, log, zap, out = _beh({"cz_sk": cz_draft("kaviaren@firma.sk"), "cz_ok": cz_draft("bistro@naroh.cz", "Bistro Na Rohu")},
                            SK_ENV, ARGY)
    ok("cz_sk" in g.smazane and [t for _, t in komu(log)] == ["bistro@naroh.cz"]
       and all(u in CESKE_UCTY for u, _ in log), f"H: české pravidlo pro .sk se změnilo: {komu(log)} {g.smazane}")

    # I) slovenská schránka odmítne přihlášení → SK draft zůstane, český odejde
    g, log, zap, out = _beh({"sk1": sk_draft("ambulancia@prax.sk"), "sk2": sk_draft("p2@prax2.sk", "Psychológ 2"),
                             "cz1": cz_draft("kavarna@umostu.cz")}, SK_ENV, ARGY,
                            smtp_chyba_pro=("info@strankyprevas.sk",))
    ok({"sk1", "sk2"} <= set(g.drafty) and not ({"sk1", "sk2"} & set(g.smazane)), "I: SK drafty po chybě přihlášení musí zůstat")
    ok([t for _, t in komu(log)] == ["kavarna@umostu.cz"] and all(u in CESKE_UCTY for u, _ in log),
       f"I: český draft má odejít i po slovenské chybě: {komu(log)}")
    ok(not g.odeslano_gmailem, "I: po slovenské chybě nesmí nic odejít Gmailem")

    # J) dry-run nic neposílá ani nemaže
    g, log, zap, out = _beh({"cz1": cz_draft("kavarna@umostu.cz"), "sk1": sk_draft("ambulancia@prax.sk")},
                            SK_ENV, ARGY + ["--dry-run"])
    ok(not log and set(g.drafty) == {"cz1", "sk1"} and "[SK]" in out, "J: dry-run")

    # K) vlastní slovenská adresa se nikdy neosloví
    g, log, zap, out = _beh({"sk1": sk_draft("info@strankyprevas.sk")}, SK_ENV, ARGY)
    ok(not log, "K: na vlastní slovenskou schránku se nesmí odesílat")


# ── 9. Follow-upy ────────────────────────────────────────────────────────────
def t_followupy():
    import io
    import contextlib
    from datetime import datetime, timedelta
    import check_followups as cf
    pred = (datetime.now() - timedelta(days=7)).strftime("%d.%m.%Y %H:%M")
    radky = [
        {"Název": "Kavárna", "Email": "a@kavarna.cz", "Stav": "osloveno", "Datum emailu": pred, "Odvětví": "kavarna"},
        {"Název": "Psychológ", "Email": "a@prax.sk", "Stav": "osloveno", "Datum emailu": pred, "Odvětví": "psycholog_sk"},
        {"Název": "Starý řádek", "Email": "b@firma.cz", "Stav": "osloveno", "Datum emailu": pred, "Odvětví": ""},
        {"Název": "Psychológ 2", "Email": "b@prax.sk", "Stav": "follow_up_odesl", "Datum follow-up": pred,
         "Datum emailu": pred, "Odvětví": "psycholog_sk"},
        {"Název": "Bistro", "Email": "b@bistro.cz", "Stav": "follow_up_odesl", "Datum follow-up":
         (datetime.now() - timedelta(days=12)).strftime("%d.%m.%Y %H:%M"), "Odvětví": "restaurace"},
    ]
    puvodni = cf._records
    buf = io.StringIO()
    try:
        cf._records = lambda sheet: [dict(r) for r in radky]
        with contextlib.redirect_stdout(buf):
            k1 = cf.get_followup_candidates(None, days=5, max_days=30)
            k2 = cf.get_followup2_candidates(None, days=9, max_days=45)
    finally:
        cf._records = puvodni
    ok(sorted(c["email"] for c in k1) == ["a@kavarna.cz", "b@firma.cz"], f"1. připomínka nesmí obsahovat SK: {k1}")
    ok([c["email"] for c in k2] == ["b@bistro.cz"], f"poslední zpráva nesmí obsahovat SK: {k2}")
    ok("Slovenských kontaktů vynecháno" in buf.getvalue(), "follow-upy mají vypsat počet vynechaných SK")
    src = open(os.path.join(ROOT, "visit_followup.py"), encoding="utf-8").read()
    ok('market_of(r.get("Odvětví") or "") == "sk"' in src, "visit_followup.py nepřeskakuje slovenské řádky")


# ── 7. 12. 2026: další slovenské obory (masáže, květinářství) ───────────────
def t_dalsi_obory():
    import generator
    from email_template import generate_email, SK_ODHLASENIE
    from obor import nesedi_obor as n
    import katalog_sk
    pl = lambda t: set(re.findall(r"RESTAURANT_[A-Z_]+|PHOTO_\d|GOOGLE_MAPS_EMBED|GALLERY_PHOTOS_JS|SPECIAL_IMAGE", t))
    js = lambda t: re.findall(r"<script>.*?</script>", t, re.S)
    for obor, cz_sablona, nazev, slovo, repo in (
        ("masaze_sk", "masaze-retro.html", "Masážny salón Relax Košice", "masážne salóny", "masaze-sk"),
        ("kvetinarstvi_sk", "kvetinarstvi.html", "Kvetinárstvo Orchidea", "kvetinárstva", "kvetinarstvi-sk"),
    ):
        cesta = os.path.join(ROOT, "template", f"{obor}.html")
        sk = open(cesta, encoding="utf-8").read()
        cz = open(os.path.join(ROOT, "template", cz_sablona), encoding="utf-8").read()
        ok(not CESKE_ZNAKY.search(sk), f"{obor}: šablona obsahuje ě/ř/ů: {sorted(set(CESKE_ZNAKY.findall(sk)))}")
        ok('<html lang="sk">' in sk and 'href="https://strankyprevas.sk">StránkyPreVás</a>' in sk, f"{obor}: lang / patička")
        for zakazane in ("strankyprovas.cz", "StránkyProVás", " Kč", "+420", "matyas.vrbaa@gmail.com", "RESTAURANT_CITY_LOC"):
            ok(zakazane not in sk, f"{obor}: šablona obsahuje '{zakazane}'")
        ok(pl(sk) <= pl(cz), f"{obor}: šablona má značky, které česká nemá: {pl(sk) - pl(cz)}")
        ok(js(sk) == js(cz), f"{obor}: JavaScript se liší od české šablony")
        ok(generator.get_template_path(obor, "kdokoli@x.sk") == (cesta, ""), f"{obor}: get_template_path (bez A/B)")
        firma = {"name": nazev, "email": "info@priklad.sk", "website": "", "category": "bez_webu",
                 "industry": obor, "slug": "priklad"}
        html = generator.generate_demo(dict(firma, address="Hlavná 12, 04001 Košice, Slovensko", city="Košice",
                                            city_real="Košice", local_photos=["/x/photo_1.jpg", "/x/photo_2.jpg"],
                                            rating=4.8, reviews_count=120))
        ok("RESTAURANT_" not in html and "PHOTO_" not in html and "GOOGLE_MAPS_EMBED" not in html,
           f"{obor}: v demu zůstaly nevyplněné značky")
        ok(nazev in html and "Košice" in html and not CESKE_ZNAKY.search(html), f"{obor}: demo název/město/čeština")
        bez = generator.generate_demo(dict(firma, phone="", email=""))
        ok("+421 900 000 000" in bez and "vasaprax" not in bez, f"{obor}: výchozí kontakt v demu")
        demo = f"https://strankyprovas.github.io/{repo}/priklad/"
        for kat, f2 in (("bez_webu", firma), ("spatny_web", dict(firma, category="spatny_web", website="https://www.priklad.sk/"))):
            m = generate_email(f2, demo_url=demo, city="Košice")
            for text in (m["body"], m["html_body"], m["subject"]):
                ok(not CESKE_ZNAKY.search(text) and "—" not in text, f"{obor}/{kat}: čeština nebo dlouhá pomlčka v mailu")
                ok("psychológ" not in text and "terap" not in text and "prax " not in text and not BEZ_CESKA.search(text),
                   f"{obor}/{kat}: v mailu zůstal text pro psychology")
            ok(slovo in m["body"] and ("v Košiciach" in m["body"]) == (kat == "bez_webu") and demo in m["body"],
               f"{obor}/{kat}: obor, město, odkaz")
            ok(m["body"].rstrip().split("\n")[-1] == SK_ODHLASENIE and not BEZ_CASTKY.search(m["body"]), f"{obor}/{kat}: odhlášení, bez částky")
            ok(m["subject"].startswith(nazev + " – pripravil som vám ukážku"), f"{obor}/{kat}: předmět")
        ok(n(obor, nazev) == "", f"{obor}: {nazev} má projít")
        ok(n(obor, "Autoservis Kováč"), f"{obor}: autoservis nemá projít")
        ok(katalog_sk.KATALOG_SK_DOTAZY.get(obor), f"{obor}: chybí hledané výrazy pro Zlaté stránky")
    ok(n("masaze_sk", "Fyzio & masáže Nitra") == "" and n("kvetinarstvi_sk", "Kvety Mária") == "", "obor: slovenské tvary")
    # psychologové se nezměnili
    m = generate_email(FIRMA, demo_url=DEMO, city="Trnava")
    ok("robíme moderné weby pre psychológov a terapeutov. Pozeral som sa na " + FIRMA["name"] + " v Trnave" in m["body"]
       and "noví klienti hľadajú psychológa" in m["body"] and ".cz" not in m["body"],
       "mail pro psychology: úvod, oborové odrážky, bez českých webů")
    try:
        import send_drafts as sd
    except ImportError:
        return
    ok(sd.odvetvi_z_dema("https://strankyprovas.github.io/masaze-sk/x/") == "masaze_sk"
       and sd.odvetvi_z_dema("https://strankyprovas.github.io/kvetinarstvi-sk/x/") == "kvetinarstvi_sk", "odvětví z adresy dema")
    ok(sd.urci_trh("", "", "https://strankyprovas.github.io/masaze-sk/x/") == "sk", "trh z adresy dema")
    ok(sd.urci_trh("", "", "https://strankyprovas.github.io/masaze/x/") == "cz", "české masáže nejsou SK")


if __name__ == "__main__":
    for nazev, fn in [
        ("trh", t_trh), ("domény", t_domeny), ("instituce", t_instituce), ("maily", t_maily),
        ("AI vypnutá", t_ai_vypnuta), ("šablona", t_sablona), ("scraper", t_scraper),
        ("města a workflow", t_mesta), ("obor", t_obor), ("draft", t_draft),
        ("odesílání – pomocné", t_send_pomocne), ("odesílání – běh", t_send_beh),
        ("follow-upy", t_followupy), ("další SK obory", t_dalsi_obory),
    ]:
        sekce(nazev, fn)
    print(f"\n{OK} OK, {len(CHYBY)} chyb, {len(PRESKOCENO)} částí přeskočeno")
    for p in PRESKOCENO:
        print("   –", p)
    raise SystemExit(1 if CHYBY else 0)
