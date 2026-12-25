#!/usr/bin/env python3
"""Testy nového cílení kampaně „asistent“ (4. 12. 2026).

Asistent jde jen ubytování (obor penzion, podniky s webem v pořádku) a malým
e-shopům (nový obor eshop). Ostatní české obory mají zase 100 % kampaň „web“,
Slovensko se nemění.

Čisté jednotkové testy: žádná síť, žádný Gmail, žádné Sheety, žádné SMTP.
Průchod process_restaurants se zkouší proti falešnému světu (vše podvržené).

Spuštění:  python3 test_asistent_cilovka.py     (kód 0 = vše v pořádku)
"""
import os

# Testy popisují ZAPNUTOU kampaň asistent; vypnutou hlídá test_vic_odpovedi.py.
os.environ["ASISTENT_ENABLED"] = "true"

import os
import re
import sys

CHYBY = []
OK = 0
PRESKOCENO = []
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


def _zdroj(soubor):
    return open(os.path.join(ROOT, soubor), encoding="utf-8").read()


# ── 1. Výběr kampaně ─────────────────────────────────────────────────────────
def t_kampan():
    from kampan import vyber_kampan, varianta_asistenta, jen_asistent
    from industries import INDUSTRIES, market_of

    # Ubytování: špatný/žádný web → web (demo), dobrý web → asistent
    ok(vyber_kampan("penzion", "bez_webu", "a@b.cz") == "web", "penzion bez webu → web")
    ok(vyber_kampan("penzion", "spatny_web", "a@b.cz") == "web", "penzion špatný web → web")
    ok(vyber_kampan("penzion", "ok_web", "a@b.cz") == "asistent", "penzion dobrý web → asistent")
    ok(vyber_kampan("penzion", "zavreno", "a@b.cz") == "", "penzion zavřeno → nic")

    # E-shop: vždy asistent, na kvalitě webu nezáleží
    for kat in ("bez_webu", "spatny_web", "ok_web", "eshop", ""):
        ok(vyber_kampan("eshop", kat, "a@b.cz") == "asistent", f"eshop ({kat!r}) → asistent")
    ok(vyber_kampan("eshop", "zavreno") == "", "eshop zavřeno → nic")
    ok(jen_asistent("eshop") and not jen_asistent("penzion"), "jen_asistent: jen eshop")

    # Ostatní české obory: 100 % web, žádné dělení podle e-mailu
    adresy = [f"firma{i}@example{i}.cz" for i in range(60)]
    for obor in INDUSTRIES:
        if obor in ("penzion", "eshop") or market_of(obor) == "sk":
            continue
        for kat in ("bez_webu", "spatny_web"):
            vysledky = {vyber_kampan(obor, kat, a) for a in adresy}
            ok(vysledky == {"web"}, f"{obor}/{kat}: vždy web (bylo {vysledky})")
        ok(vyber_kampan(obor, "ok_web", "a@b.cz") == "", f"{obor}: dobrý web se přeskakuje")
        ok(varianta_asistenta(obor) == "", f"{obor}: nemá asistentskou variantu")
    # ani u penzionu výběr nezávisí na e-mailu
    ok({vyber_kampan("penzion", "bez_webu", a) for a in adresy} == {"web"},
       "penzion bez webu: vždy web bez ohledu na e-mail")
    ok({vyber_kampan("penzion", "ok_web", a) for a in adresy} == {"asistent"},
       "penzion dobrý web: vždy asistent bez ohledu na e-mail")

    # Slovensko beze změny: jen web, nikdy asistent
    sk = [k for k in INDUSTRIES if market_of(k) == "sk"]
    ok(sk, "v INDUSTRIES je aspoň jeden slovenský obor")
    for obor in sk + ["penzion_sk", "eshop_sk"]:
        ok(vyber_kampan(obor, "bez_webu", "a@b.sk") == "web", f"{obor} bez webu → web")
        ok(vyber_kampan(obor, "spatny_web", "a@b.sk") == "web", f"{obor} špatný web → web")
        ok(vyber_kampan(obor, "ok_web", "a@b.sk") == "", f"{obor} dobrý web → nic")
        ok(varianta_asistenta(obor) == "", f"{obor}: žádná asistentská varianta")
        ok(not jen_asistent(obor) or vyber_kampan(obor, "ok_web") == "", f"{obor}: nikdy asistent")

    ok(varianta_asistenta("penzion") == "asistent-ubyt", "varianta ubytování")
    ok(varianta_asistenta("eshop") == "asistent-eshop", "varianta e-shop")


# ── 2. Texty, předměty, varianty ─────────────────────────────────────────────
UBYT_PREDMET = "Odpovědi na dotazy hostů připravené za vás"
ESHOP_PREDMET = "Odpovědi zákazníkům e-shopu připravené za vás"
UBYT_TELO = """Dobrý den,

kolik času vám zabere odpovídání na dotazy hostů? Cena, pes, parkování, snídaně, storno, pořád dokola.

Jmenuju se Matyáš a s kamarádem Kryštofem nastavujeme menším ubytováním asistenta, který každý příchozí dotaz přečte a připraví na něj odpověď ve vašem stylu, rovnou do konceptů ve vaší schránce. Vy ji jen zkontrolujete a odešlete. U dotazů na termín odpověď předchystá a vy doplníte, jestli máte volno. Nic se neodesílá samo.

Nemusíte mi věřit naslepo. Přepošlete mi dva nebo tři dotazy, které vám chodí nejčastěji (klidně bez jmen hostů), a pošlu vám zpátky, jak by na ně asistent odpověděl. Nic to nestojí a do schránky vám nikdo nesahá.

Kdyby se vám odpovědi líbily, nastavíme vám ho na měsíc zdarma. Víc o něm je na strankyprovas.cz/asistent.

Hezký den
Matyáš a Kryštof
StránkyProVás"""
ESHOP_TELO = """Dobrý den,

kolik času vám denně zabere zákaznická pošta? Kde je moje objednávka, jak vrátit zboží, kdy to bude skladem.

Jmenuju se Matyáš a s kamarádem Kryštofem provozujeme vlastní e-shopy. Na zákaznickou poštu jsme si postavili asistenta, který každý dotaz přečte a připraví odpověď ve vašem stylu a podle vašich pravidel pro dopravu, vrácení a reklamace, rovnou do konceptů ve vaší schránce. Vy ji jen zkontrolujete a odešlete, nic se neodesílá samo. Teď ho nastavujeme i dalším obchodům.

Nemusíte mi věřit naslepo. Přepošlete mi dva nebo tři dotazy, které vám chodí nejčastěji (klidně bez jmen zákazníků), a pošlu vám zpátky, jak by na ně asistent odpověděl. Nic to nestojí a do schránky vám nikdo nesahá.

Kdyby se vám odpovědi líbily, nastavíme vám ho na měsíc zdarma. Víc o něm je na strankyprovas.cz/asistent.

Hezký den
Matyáš a Kryštof
StránkyProVás"""

_EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿]")


def _bez_html(html):
    t = re.sub(r"<br\s*/?>", "\n", html)
    t = re.sub(r"</p>\s*<p>", "\n\n", t)
    return re.sub(r"<[^>]+>", "", t).strip()


def t_texty():
    import ai_email
    pripady = [
        ("penzion", "asistent-ubyt", UBYT_PREDMET, UBYT_TELO),
        ("eshop", "asistent-eshop", ESHOP_PREDMET, ESHOP_TELO),
    ]
    for obor, varianta, predmet, telo in pripady:
        # různé e-maily → pořád stejný text i varianta (žádný A/B los)
        vysl = [ai_email.generate_assistant_email(
            {"name": f"Firma {i}", "email": f"info{i}@firma{i}.cz", "industry": obor}) for i in range(8)]
        e = vysl[0]
        ok(all(v["subject"] == predmet for v in vysl), f"{obor}: předmět")
        ok(all(v["ab_variant"] == varianta for v in vysl), f"{obor}: ab_variant = {varianta}")
        ok(all(v["body"] == telo for v in vysl), f"{obor}: tělo přesně podle zadání")
        ok(e["framing"] == "asistent", f"{obor}: framing asistent")
        for co, text in (("plain", e["body"]), ("html", e["html_body"]), ("předmět", e["subject"])):
            ok("—" not in text, f"{obor}/{co}: bez dlouhé pomlčky")
            ok(not _EMOJI.search(text), f"{obor}/{co}: bez emoji")
            ok("**" not in text and "](" not in text and "\n#" not in text and "\n- " not in text,
               f"{obor}/{co}: bez markdownu")
            ok("{" not in text or co == "html" and "{" not in _bez_html(text), f"{obor}/{co}: žádné zástupné znaky")
        ok("github.io" not in e["body"] + e["html_body"], f"{obor}: žádný odkaz na demo")
        ok('<a href="https://strankyprovas.cz/asistent/">strankyprovas.cz/asistent</a>' in e["html_body"],
           f"{obor}: odkaz v HTML jako anchor")
        ok(e["html_body"].count("<a ") == 1, f"{obor}: v HTML právě jeden odkaz")
        ok("https://" not in e["body"], f"{obor}: v plain textu adresa bez https, jak je v zadání")
        ok(_bez_html(e["html_body"]) == telo, f"{obor}: HTML nese stejný text jako plain")
        ok(e["html_body"].startswith('<div style="font-family:Arial,sans-serif;font-size:15px;'
                                     'line-height:1.6;color:#222">'), f"{obor}: stejný styl jako dřív")
    ok(ai_email.ASSISTANT_SUBJECT_UBYT == UBYT_PREDMET and ai_email.ASSISTANT_SUBJECT_ESHOP == ESHOP_PREDMET,
       "konstanty předmětů")

    # jiný obor ani Slovensko asistentský mail nedostane
    for obor in ("psycholog", "masaze", "kvetinarstvi", "restaurace", "psycholog_sk", "penzion_sk", ""):
        try:
            ai_email.generate_assistant_email({"name": "X", "email": "x@x.cz", "industry": obor})
            ok(False, f"{obor!r}: asistentský mail se nesmí dát vygenerovat")
        except ValueError:
            ok(True, "")


# ── 3. Velcí hráči a tržiště ─────────────────────────────────────────────────
def t_velci():
    from kampan import velky_hrac
    velci = [
        ("Alza.cz a.s.", "", "https://www.alza.cz"),
        ("Výdejna", "", "https://m.alza.cz/kontakt"),
        ("MALL.CZ", "", ""),
        ("Datart", "info@datart.cz", ""),
        ("Parfumerie", "", "https://www.notino.cz/"),
        ("Heureka Group", "", ""),
        ("Obchod", "obchod@zbozi.cz", ""),
        ("Allegro", "", "https://allegro.cz"),
        ("Kaufland Česká republika v.o.s.", "", ""),
        ("IKEA Brno", "", ""),
        ("Lidl", "", "https://www.lidl.cz"),
        ("CZC.cz", "", "https://www.czc.cz"),
        ("Rohlik.cz", "", ""),
        ("Košík.cz", "", "https://www.kosik.cz"),
        ("dm drogerie markt", "", "https://www.dm.cz"),
        ("Tescoma", "", "https://www.tescoma.cz"),
        ("Zásilkovna - výdejní místo", "", ""),
        ("Nějaká firma a.s.", "", ""),
        ("Tvorba e-shopů Novák", "", ""),
        ("Webdesign studio", "", ""),
        ("Supermarket", "", "https://www.albert.cz"),
        # šum z živé zkoušky dotazu „e-shop“ na Firmy.cz (Brno, Olomouc, Jihlava)
        ("SIKO KOUPELNY & KUCHYNĚ", "info@siko.cz", "https://www.siko.cz"),
        ("CCC", "info@ccc.eu", "https://ccc.eu/cz"),
        ("Tesco", "info@itesco.cz", "https://www.itesco.cz/prodejny/jihlava"),
        ("ETA", "info@eta.cz", "https://www.eta.cz"),
        ("SEVT", "info@sevt.cz", "https://www.sevt.cz"),
        ("PP Soft, s.r.o.", "info@pp-soft.cz", "https://www.pp-soft.cz"),
        ("ESHOP-RYCHLE.CZ", "info@eshop-rychle.cz", "https://www.eshop-rychle.cz"),
        ("Webnode", "info@webnode.cz", "https://www.webnode.com/cs"),
        ("W-TEC Brno - moto oblečení a doplňky", "info@w-tec.cz", "https://www.insportline.cz/moto/w-tec"),
        ("Sounds Good Agency", "", "https://soundsgood.cz"),
        ("Baťa", "info@bata.cz", ""),
        ("Knihkupectví", "", "https://www.knihydobrovsky.cz"),
    ]
    for nazev, email, web in velci:
        ok(velky_hrac(nazev, email, web) != "", f"velký hráč má být vyřazen: {nazev} {email} {web}")
    mali = [
        ("Korálky od Jany", "jana@koralkyodjany.cz", "https://www.koralkyodjany.cz"),
        ("Čajový obchod U Dvou koček", "info@gmail.com", ""),
        ("Včelařské potřeby Novák s.r.o.", "obchod@vcelarstvi-novak.cz", "https://vcelarstvi-novak.cz"),
        ("Palzáček - hračky", "info@palzacek.cz", "https://palzacek.cz"),
        ("Domácí mallorca keramika", "", "https://keramika-domaci.cz"),
        ("E-shop Ikebana květiny", "", "https://ikebana-kvetiny.cz"),
        ("Rybářské potřeby Kapr", "kapr@seznam.cz", "https://rybarina-kapr.cz"),
        ("Dámská móda Simona", "simona@email.cz", ""),
        ("Dr.Houbička", "info@drhoubicka.cz", "https://drhoubicka.cz"),
        ("Pivodar.cz", "info@pivodar.cz", "https://www.pivodar.cz"),
        ("Bižuterie Valůšek", "info@bizuterie-valusek.cz", "https://www.bizuterie-valusek.cz"),
        ("Pražírna kávy KÁVA MONRO", "info@kavamonro.cz", "https://www.kavamonro.cz"),
        ("HZmoto - motoshop", "info@hzmoto.cz", "https://www.hzmoto.cz"),
        ("JL bytové doplňky", "jl@seznam.cz", "https://www.jlbytovedoplnky.cz"),
        ("Albert Novák - včelí produkty", "novak@vcelstvo.cz", "https://vcelstvo.cz"),
        ("Jan Baťa - ruční obuv", "obuv@seznam.cz", ""),
        ("Hraj se mnou - deskové hry", "info@hrajsemnou.cz", "https://hrajsemnou.cz"),
        ("Bio market U Lípy", "", "https://biomarket-ulipy.cz"),
        ("Expert na kola s.r.o.", "", "https://expertnakola.cz"),
    ]
    for nazev, email, web in mali:
        ok(velky_hrac(nazev, email, web) == "", f"malý obchod má projít: {nazev} → {velky_hrac(nazev, email, web)}")
    # freemail s „velkým“ jménem v adrese nic neznamená
    ok(velky_hrac("Bylinky Marie", "alza.fanda@seznam.cz", "") == "", "freemail se neposuzuje")
    # instituce chytá stávající filtr (v běhu platí i pro e-shopy)
    from instituce import je_instituce
    ok(je_instituce("E-shop Fakultní nemocnice", "eshop@fnbrno.cz", ""), "instituce: nemocnice")
    ok(je_instituce("Obchůdek ZŠ Lhota", "info@zslhota.cz", ""), "instituce: škola")


# ── 4. Zapojení oboru eshop ──────────────────────────────────────────────────
def t_zapojeni():
    from industries import INDUSTRIES, get_industry, market_of
    ok("eshop" in INDUSTRIES, "eshop v INDUSTRIES")
    ok(market_of("eshop") == "cz", "eshop je český trh")
    ok(get_industry("eshop")["osm_filter"] == "", "eshop: prázdný OSM filtr (OSM se nevolá)")
    import firmy_scraper
    q = firmy_scraper.FIRMY_CATEGORY_SLUGS.get("eshop", "")
    ok(q == "?q=e-shop", "eshop: dotaz pro Firmy.cz je „e-shop“ (ne „internetový obchod“ = agentury)")
    ok(firmy_scraper.FIRMY_CATEGORY_SLUGS["penzion"] == "?q=penzion", "penzion: dotaz beze změny")
    from obor import nesedi_obor
    ok(nesedi_obor("eshop", "Korálky od Jany", "https://koralky.cz") == "", "obor: e-shop s čímkoli projde")
    ok(os.path.exists(os.path.join(ROOT, "state", "eshop.txt")), "state/eshop.txt existuje")

    # main.py: prázdný OSM filtr se do Overpassu neposílá, eshop nemá demo adresář
    src = _zdroj("main.py")
    ok("if osm_filter:" in src, "main: prázdný OSM filtr se nevolá")
    ok('"eshop":' not in src.split("INDUSTRY_PAGES_URL")[0], "main: eshop nemá demo adresář")
    ok("hashlib.md5(_cseed" not in src, "main: dělení 50/50 podle md5 e-mailu je pryč")
    ok("vyber_kampan(industry, category, email)" in src, "main: kampaň volí vyber_kampan")

    # workflow: slot za slovenským, vypínač ESHOP_ENABLED, 45 min, --max-total 25
    wf = _zdroj(".github/workflows/daily_pipeline.yml")
    ok("ESHOP_ENABLED: ${{ vars.ESHOP_ENABLED }}" in wf, "workflow: proměnná ESHOP_ENABLED")
    ok('if [ "${ESHOP_ENABLED:-}" = "true" ]; then' in wf, "workflow: slot jen při ESHOP_ENABLED=true")
    ok(wf.index('ESHOP_ENABLED:-}" = "true"') < wf.index('SK_ENABLED:-}" = "true"'),
       "workflow: eshop se přidává před SK, takže výsledné pořadí je SK, eshop, české obory")
    ok("eshop) strop=25; limit=40m" in wf, "workflow: eshop strop 25, 40 minut")
    ok("(matrix.industry == 'eshop' || matrix.industry == 'psycholog') && 45 || 90" in wf, "workflow: timeout 45 minut (eshop, psycholog)")
    ok(wf.count("'eshop': None") + wf.count("'eshop':        None") == 3, "workflow: tři tabulky dem znají eshop bez repa")
    # Rozpis platný od 25. 12. 2026 (dva obory naráz).
    for den in ('1|3|5|7) MATRIX=\'["kavarna+fyzioterapie","masaze+psycholog","penzion+pekarna","zubni+kvetinarstvi"]\'',
                '*) MATRIX=\'["kavarna+fyzioterapie","masaze+psycholog","zubni+kvetinarstvi","penzion+pekarna"]\''):
        ok(den in wf, "workflow: české dvojice oborů (25. 12. 2026)")
    ok("max-parallel: 1" in wf, "workflow: joby pořád jeden po druhém (společný Google token)")

    # skládání matice jako v shellu
    def matice(ceske, sk, eshop):
        m = ceske
        if eshop:
            m = '["eshop",' + m[1:]
        if sk:
            m = '["psycholog_sk",' + m[1:]
        return m
    import json
    c = '["elektrikari","penzion"]'
    ok(json.loads(matice(c, True, True)) == ["psycholog_sk", "eshop", "elektrikari", "penzion"], "matice SK+eshop")
    ok(json.loads(matice(c, False, True)) == ["eshop", "elektrikari", "penzion"], "matice jen eshop")
    ok(json.loads(matice(c, False, False)) == ["elektrikari", "penzion"], "matice bez proměnných beze změny")


# ── 5. Odesílač: nové předměty ───────────────────────────────────────────────
def t_sender():
    import send_drafts as sd
    for p in (UBYT_PREDMET, ESHOP_PREDMET, "Odpovědi na e-maily připravené za vás"):
        ok(sd._je_outreach(p), f"sender: outreach předmět rozpoznán: {p}")
        ok(not sd._je_outreach("Re: " + p), f"sender: odpověď není outreach: {p}")
        ok(not sd._je_outreach(p, market="sk"), f"sender: není slovenský outreach: {p}")
        ok(sd.urci_trh("", p, "") == "cz", f"sender: trh cz: {p}")
        ok(sd._nazev_z_predmetu(p) == "", f"sender: z předmětu se nevytahuje název: {p}")
    ok(not sd._je_outreach("Dotaz na volný termín"), "sender: ruční pošta není outreach")
    # asistentský mail nemá odkaz na demo → kontrola „demo je živé“ se ho netýká
    import ai_email
    for obor in ("penzion", "eshop"):
        e = ai_email.generate_assistant_email({"name": "X", "email": "x@x.cz", "industry": obor})
        ok(not sd.DEMO_URL_RE.search(e["body"] + e["html_body"]), f"sender: {obor} bez demo URL")


# ── 6. Připomínky ────────────────────────────────────────────────────────────
def t_followupy():
    import check_followups as cf
    for varianta, slovo in (("asistent-ubyt", "hostů"), ("asistent-eshop", "zákazníků")):
        c = {"name": "Penzion X", "email": "x@x.cz", "demo_url": "", "industry": "penzion",
             "framing": varianta, "opened": "", "days_ago": 6}
        for fn, popis in ((cf.make_followup_body, "1. připomínka"), (cf.make_followup2_body, "poslední zpráva")):
            subject, plain, html = fn(c)
            vse = subject + plain + html
            ok(slovo in vse, f"{varianta}/{popis}: text pro správnou cílovku")
            ok("demo" not in vse.lower() and "ukázk" not in plain.lower().replace("ukázka odpovědí", ""),
               f"{varianta}/{popis}: nezmiňuje demo webu")
            ok("github.io" not in vse and "stáhneme" not in vse, f"{varianta}/{popis}: žádný odkaz na demo")
            ok("hlídá schránku" not in vse, f"{varianta}/{popis}: netvrdí, že asistent hlídá schránku")
            ok("—" not in vse and not _EMOJI.search(vse), f"{varianta}/{popis}: bez dlouhé pomlčky a emoji")
            ok("Penzion X" not in vse, f"{varianta}/{popis}: bez názvu podniku")
        s1, p1, h1 = cf.make_followup_body(c)
        ok('<a href="https://strankyprovas.cz/asistent/">' in h1, f"{varianta}: odkaz v HTML jako anchor")
        ok("https://" not in p1, f"{varianta}: v plain textu holá adresa bez https")
    # staré varianty mají dál svoji původní připomínku, web dál demo
    s, p, h = cf.make_followup_body({"name": "X", "email": "x@x.cz", "demo_url": "", "framing": "asistent-b",
                                     "industry": "psycholog", "opened": "", "days_ago": 6})
    ok(s == "Připomínám – asistent na e-maily, měsíc zdarma", "stará varianta: původní připomínka")
    s, p, h = cf.make_followup2_body({"name": "Penzion X", "email": "x@x.cz", "industry": "penzion",
                                      "demo_url": "https://strankyprovas.github.io/penzion/x/",
                                      "framing": "osobní", "opened": "", "days_ago": 12})
    ok("Penzion X" in s and "github.io/penzion/x/" in p, "web: poslední zpráva dál odkazuje na demo")


# ── 7. Průchod process_restaurants proti falešnému světu ─────────────────────
def t_pruchod():
    import contextlib
    import io
    import tempfile
    import main
    import firmy_scraper

    drafty, dema, osm_volani, git_volani = [], [], [], []
    weby = {}       # web → verdikt analýzy

    def fake_firmy(city, industry, max_results=20, check_details=True, skip_names=None):
        return list(firmy_scraper._TEST_FIRMY)

    def fake_osm(**kw):
        osm_volani.append(kw)
        return []

    def fake_assess(url, *a, **k):
        return 80, weby.get(url, "ok_web"), []

    def fake_draft(to_email, subject, body_plain, body_html, **kw):
        drafty.append({"to": to_email, "subject": subject, "body": body_plain, "kw": kw})

    def fake_save_demo(row, demos_dir):
        dema.append(row["name"])
        return os.path.join(demos_dir, row["slug"], "index.html")

    class _R:
        returncode = 0
        stdout = ""
        stderr = ""

    def fake_run(cmd, *a, **k):
        git_volani.append(cmd)
        return _R()

    puvodni = {}

    def nastav(obj, jmeno, hodnota):
        puvodni[(obj, jmeno)] = getattr(obj, jmeno, None)
        setattr(obj, jmeno, hodnota)

    tmp = tempfile.mkdtemp(prefix="asistent-test-")
    nastav(main, "SHEETS_ENABLED", False)
    nastav(main, "search_businesses", fake_osm)
    nastav(firmy_scraper, "search_businesses_firmy_sync", fake_firmy)
    nastav(main, "scrape_email_from_website", lambda url: "")
    nastav(main, "scrape_email_from_facebook", lambda url: "")
    nastav(main, "check_mx", lambda email: True)
    nastav(main, "check_website", lambda url: True)
    nastav(main, "assess_website", fake_assess)
    nastav(main, "discover_website_detail", lambda *a, **k: ("", "nenalezen"))
    nastav(main, "copy_stock_photos", lambda *a, **k: [])
    nastav(main, "save_demo", fake_save_demo)
    nastav(main, "create_draft", fake_draft)
    nastav(main, "_maybe_push", lambda *a, **k: None)
    nastav(main.subprocess, "run", fake_run)
    nastav(main, "CSV_PATH", os.path.join(tmp, "out.csv"))
    nastav(main, "INDUSTRY_DEMOS_DIR", {k: os.path.join(tmp, os.path.basename(v))
                                        for k, v in main.INDUSTRY_DEMOS_DIR.items()})
    nastav(main, "DEMOS_DIR", os.path.join(tmp, "demos-vychozi"))

    def beh(industry, firmy, target=10):
        drafty.clear(); dema.clear(); osm_volani.clear(); git_volani.clear()
        firmy_scraper._TEST_FIRMY = firmy
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            vysledky = main.process_restaurants(city="Testov", target=target, used_domains=set(), industry=industry)
        return vysledky, buf.getvalue()

    def firma(nazev, email, web):
        return {"name": nazev, "address": "Testov 1", "phone": None, "website": web, "email": email,
                "facebook": None, "contact_email": email, "lat": None, "lon": None, "rating": None,
                "reviews_count": 0, "price_level": None, "opening_hours": None}

    try:
        # ── penzion: dobrý web → asistent, špatný/žádný → web s demem ──
        weby.update({"https://penzion-dobry.cz": "ok_web", "https://penzion-stary.cz": "spatny_web",
                     "https://penzion-zavreny.cz": "zavreno"})
        vysl, out = beh("penzion", [
            firma("Penzion Dobrý", "info@penzion-dobry.cz", "https://penzion-dobry.cz"),
            firma("Penzion Starý", "info@penzion-stary.cz", "https://penzion-stary.cz"),
            firma("Penzion Bez Webu", "penzionbezwebu@seznam.cz", ""),
            firma("Penzion Zavřený", "info@penzion-zavreny.cz", "https://penzion-zavreny.cz"),
            firma("Penzion Nemocnice", "ubytovani@fnbrno.cz", "https://fnbrno.cz"),
        ])
        podle = {d["to"]: d for d in drafty}
        ok(podle.get("info@penzion-dobry.cz", {}).get("subject") == UBYT_PREDMET, "průchod: penzion s dobrým webem dostal asistenta")
        ok("Penzion Dobrý" not in dema, "průchod: penzion s dobrým webem nemá demo")
        ok("Web je OK – přeskakuji" not in out, "průchod: penzion s dobrým webem se už nepřeskakuje")
        ok("Penzion Starý" in dema and "Penzion Bez Webu" in dema, "průchod: špatný/žádný web → demo")
        for adresa in ("info@penzion-stary.cz", "penzionbezwebu@seznam.cz"):
            d = podle.get(adresa, {})
            ok(d and "připravené za vás" not in d["subject"], f"průchod: {adresa} dostal webový mail")
            ok("github.io/penzion/" in d.get("body", ""), f"průchod: {adresa} má v mailu demo")
        ok("info@penzion-zavreny.cz" not in podle, "průchod: zavřený podnik se neoslovuje")
        ok("ubytovani@fnbrno.cz" not in podle, "průchod: instituce se neoslovuje ani asistentem")
        ok(len(drafty) == 3, f"průchod: penzion celkem 3 drafty (bylo {len(drafty)})")
        asist = [r for r in vysl if r.get("draft_done")]
        ok(len(asist) == 1 and not asist[0].get("demo_path"), "průchod: asistentský řádek značí draft_done bez dema")
        ok(len(osm_volani) == 1, "průchod: penzion dál volá OSM")

        # ── jiný český obor: dobrý web se přeskakuje, špatný → web (žádné 50/50) ──
        weby.update({f"https://kvetiny{i}.cz": "spatny_web" for i in range(12)})
        weby["https://kvetiny-ok.cz"] = "ok_web"
        vysl, out = beh("kvetinarstvi", [firma(f"Květiny {i}", f"info@kvetiny{i}.cz", f"https://kvetiny{i}.cz")
                                         for i in range(12)]
                        + [firma("Květiny OK", "info@kvetiny-ok.cz", "https://kvetiny-ok.cz")], target=20)
        ok(len(drafty) == 12 and len(dema) == 12, f"průchod: květinářství 12× web+demo (drafty {len(drafty)}, dema {len(dema)})")
        ok(not any("připravené za vás" in d["subject"] for d in drafty), "průchod: květinářství nikdy asistent")
        ok("Web je OK – přeskakuji" in out, "průchod: květinářství s dobrým webem se dál přeskakuje")

        # ── eshop: vždy asistent, žádné demo, žádný git, žádné OSM ──
        weby.clear()
        vysl, out = beh("eshop", [
            firma("Korálky od Jany", "jana@koralkyodjany.cz", "https://koralkyodjany.cz"),
            firma("Čajovna e-shop", "caje.obchod@seznam.cz", "https://caje-obchod.cz"),
            firma("Alza.cz a.s.", "info@alza.cz", "https://www.alza.cz"),
            firma("Elektro obchod", "info@datart.cz", "https://www.datart.cz"),
            firma("Tvorba e-shopů Novák", "novak@weby-novak.cz", "https://weby-novak.cz"),
            firma("Obchod bez mailu", None, ""),
            firma("E-shop gymnázia", "eshop@gymnazium-testov.cz", "https://gymnazium-testov.cz"),
        ])
        podle = {d["to"]: d for d in drafty}
        ok(set(podle) == {"jana@koralkyodjany.cz", "caje.obchod@seznam.cz"},
           f"průchod: eshop oslovil jen malé obchody (bylo {sorted(podle)})")
        ok(all(d["subject"] == ESHOP_PREDMET for d in drafty), "průchod: eshop má e-shopový předmět")
        ok(all(d["body"] == ESHOP_TELO for d in drafty), "průchod: eshop má e-shopový text")
        ok(dema == [], "průchod: eshop nikdy nevyrábí demo")
        ok(git_volani == [], f"průchod: eshop nevolá git ({git_volani[:1]})")
        ok(osm_volani == [], "průchod: eshop nevolá OSM (prázdný filtr)")
        ok(not os.path.exists(os.path.join(tmp, "demos-vychozi")), "průchod: eshop nezakládá demo adresář")
        ok(sum(1 for r in vysl if r.get("draft_done")) == 2, "průchod: eshop vrací 2 hotové drafty (pro --max-total)")
        ok("velký hráč" in out and "není obchod" in out, "průchod: eshop vypisuje důvod vyřazení")
        ok(all(d["kw"].get("market") is None for d in drafty), "průchod: asistentský draft není slovenský")
    finally:
        for (obj, jmeno), hodnota in puvodni.items():
            setattr(obj, jmeno, hodnota)
        import shutil
        shutil.rmtree(tmp, ignore_errors=True)


# ── 8. Slovensko beze změny ──────────────────────────────────────────────────
def t_slovensko():
    from kampan import vyber_kampan, velky_hrac
    import ai_email
    ok(vyber_kampan("psycholog_sk", "bez_webu", "a@b.sk") == "web", "SK: bez webu → web")
    ok(vyber_kampan("psycholog_sk", "ok_web", "a@b.sk") == "", "SK: dobrý web → nic")
    try:
        ai_email.generate_assistant_email({"name": "X", "email": "x@x.sk", "industry": "psycholog_sk"})
        ok(False, "SK: asistentský mail se nesmí dát vygenerovat")
    except ValueError:
        ok(True, "")
    wf = _zdroj(".github/workflows/daily_pipeline.yml")
    ok("*_sk) strop=10; limit=25m" in wf, "SK: slot po 10 demech na obor (dva obory naráz)")
    ok("endsWith(matrix.industry, '_sk') && 30" in wf or "(endsWith(matrix.industry, '_sk') || endsWith(matrix.industry, '_fr')) && 30" in wf or "(endsWith(matrix.industry, '_sk') || endsWith(matrix.industry, '_fr') || endsWith(matrix.industry, '_se')) && 30" in wf or "(endsWith(matrix.industry, '_sk') || endsWith(matrix.industry, '_fr') || endsWith(matrix.industry, '_fi') || endsWith(matrix.industry, '_se')) && 30" in wf, "SK: timeout 30 minut beze změny")
    ok('MATRIX="[${SK_OBORY},${MATRIX#\\[}"' in wf, "SK: slovenské obory jdou na začátek matice")
    src = _zdroj("main.py")
    ok('if industry == "eshop":' in src, "filtr velkých hráčů platí jen pro obor eshop")


if __name__ == "__main__":
    sekce("kampaň", t_kampan)
    sekce("texty", t_texty)
    sekce("velcí hráči", t_velci)
    sekce("zapojení oboru", t_zapojeni)
    sekce("odesílač", t_sender)
    sekce("připomínky", t_followupy)
    sekce("průchod", t_pruchod)
    sekce("Slovensko", t_slovensko)
    print(f"\nOK: {OK}   chyby: {len(CHYBY)}   přeskočeno: {len(PRESKOCENO)}")
    for p in PRESKOCENO:
        print("  –", p)
    for c in CHYBY:
        print("  ✗", c)
    sys.exit(1 if CHYBY else 0)
