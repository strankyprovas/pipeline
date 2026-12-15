#!/usr/bin/env python3
"""Testy francouzského katalogu (katalog_fr.py) a seznamu měst.

Bez sítě: rozbor se zkouší na uložené vymyšlené odpovědi API
(test_fixtures/rge_lines.json) a hledání proti falešné funkci _stahni.
Žádný Gmail, žádné Sheety, žádné SMTP.

Spuštění:  python3 test_katalog_fr.py        (kód 0 = vše v pořádku)
"""
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ROOT)

import katalog_fr as k  # noqa: E402

CHYBY = []
OK = 0


def ok(podminka, popis):
    global OK
    if podminka:
        OK += 1
    else:
        CHYBY.append(popis)
        print("✗", popis)


DNES = date(2026, 12, 12)
with open(os.path.join(ROOT, "test_fixtures", "rge_lines.json"), encoding="utf-8") as _f:
    DATA = json.load(_f)


def t_mesta():
    mesta = k.load_cities_fr()
    ok(150 <= len(mesta) <= 300, f"francouzských měst má být 150–300, je {len(mesta)}")
    ok(len(set(mesta)) == len(mesta), "francouzská města obsahují duplicity")
    ok("Paris" not in mesta and not any(m.startswith("Paris ") for m in mesta), "Paříž v seznamu být nemá")
    ok(not any(m in mesta for m in ("Boulogne-Billancourt", "Saint-Denis", "Montreuil", "Versailles")),
       "pařížská aglomerace (Île-de-France) v seznamu být nemá")
    ok(not any(m in mesta for m in ("Marseille", "Lyon", "Toulouse", "Nice", "Nantes", "Bordeaux", "Lille")),
       "velkoměsta v seznamu být nemají")
    ok(mesta[:3] == ["Angers", "Grenoble", "Nîmes"], f"největší první: {mesta[:3]}")
    info = k.nacti_mesta()
    ok(all(v["lat"] is not None and v["lon"] is not None for v in info.values()), "každé město má souřadnice")
    ok(all(41.0 < v["lat"] < 51.5 and -5.5 < v["lon"] < 10.0 for v in info.values()),
       "souřadnice leží v pevninské Francii nebo na Korsice")
    ok(all(v["departement"] for v in info.values()), "každé město má département")
    ok(not any(re.search(r"[;#,]", m) for m in mesta), "v názvu města nesmí být oddělovač")
    ok(k.mesto_info("Angers")["departement"] == "Maine-et-Loire", "mesto_info(Angers)")
    ok(k.mesto_info("Neexistuje") is None and k.bbox_mesta("Neexistuje") is None, "neznámé město")
    s, w, n, e = k.bbox_mesta("Angers")
    ok(s < 47.4819 < n and w < -0.5629 < e, "výřez obsahuje střed města")
    ok(0.10 < (n - s) < 0.15 and 0.15 < (e - w) < 0.22, f"výřez má mít ~14 km: {n - s:.3f} × {e - w:.3f}")


def t_nazvy():
    h = k.hezky_nazev
    ok(h("SARL JEROME BARRIER ELECTRICITE GENERALE") == "Jerome Barrier Électricité Générale", h("SARL JEROME BARRIER ELECTRICITE GENERALE"))
    ok(h("CSA ELEC") == "CSA Elec", h("CSA ELEC"))
    ok(h("PLURIELEC") == "Plurielec", h("PLURIELEC"))
    ok(h("ETS MARTIN ET FILS ELECTRICITE") == "Martin et Fils Électricité", h("ETS MARTIN ET FILS ELECTRICITE"))
    ok(h("D'ELEC ENERGIES 49") == "D'Elec Énergies 49", h("D'ELEC ENERGIES 49"))
    ok(h("AB2E SAS") == "AB2E", h("AB2E SAS"))
    ok(h("Élec & Lumière") == "Élec & Lumière", "název s malými písmeny se nemění")
    ok(h("SARL") != "", "samotná právní forma se nesmaže na prázdný název")
    o = k.hezka_obec
    ok(o("ANGERS CEDEX 2") == "Angers", o("ANGERS CEDEX 2"))
    ok(o("LES PONTS-DE-CE") == "Les Ponts-de-Ce", o("LES PONTS-DE-CE"))
    ok(o("ST MELAINE SUR AUBANCE") == "St Melaine sur Aubance", o("ST MELAINE SUR AUBANCE"))
    ok(o("MARSEILLE 09") == "Marseille", o("MARSEILLE 09"))
    ok(o("L'ISLE JOURDAIN") == "L'Isle Jourdain", o("L'ISLE JOURDAIN"))
    w = k.normalizuj_web
    ok(w("http://https://www.CSA-Elec.example/") == "https://www.csa-elec.example", w("http://https://www.CSA-Elec.example/"))
    ok(w("www.elec-exemple.example") == "https://www.elec-exemple.example", "web bez schématu")
    ok(w("https://www.facebook.com/martinelec") is None and w("") is None and w("http://x") is None,
       "sociální síť / prázdné / nesmysl není web")


def t_filtry():
    e = k.je_elektrikar
    ok(e({"organisme": "qualifelec", "nom_entreprise": "DUPONT"}), "Qualifelec = elektrikář")
    ok(e({"organisme": "qualibat", "nom_entreprise": "CSA ELEC"}), "ELEC v názvu")
    ok(e({"organisme": "qualibat", "nom_entreprise": "PLURIELEC"}), "…ELEC jako přípona")
    ok(e({"organisme": "qualibat", "nom_entreprise": "ÉLECTRICITÉ MARTIN"}), "ÉLECTRICITÉ s diakritikou")
    ok(e({"organisme": "qualitenr", "nom_entreprise": "ELECTRO SERVICE"}), "ELECTRO")
    ok(not e({"organisme": "qualitenr", "nom_entreprise": "AIRSELECT CONFORT"}), "AIRSELECT není elektrikář")
    ok(not e({"organisme": "qualibat", "nom_entreprise": "SELECTION HABITAT"}), "SELECTION není elektrikář")
    ok(not e({"organisme": "qualibat", "nom_entreprise": "PLOMBERIE DURAND"}), "instalatér není elektrikář")
    ok(not e({"organisme": "qualibat", "nom_entreprise": "ELECTROMENAGER SERVICE"}), "elektrospotřebiče nejsou elektrikář")
    s = k.je_skupina
    ok(s("EIFFAGE ENERGIE SYSTEMES") == "eiffage" and s("Élec Martin", "agence@spie.com") == "spie", "velké skupiny")
    ok(s("SPIELMANN ELEC", "contact@spielmann-elec.example") == "", "Spielmann není SPIE")
    ok(s("Élec Martin", "martin@orange.fr") == "", "řemeslník není skupina")


def t_parse():
    firmy = k.parse_rge(DATA, dnes=DNES)
    nazvy = [f["name"] for f in firmy]
    ok(nazvy == ["Jerome Barrier Électricité Générale", "CSA Elec", "Martin et Fils Électricité"],
       f"z fixtury mají vyjít tři firmy: {nazvy}")
    if len(firmy) != 3:
        return
    a, b, c = firmy
    ok(a["email"] == "contact@barrier-elec.example" and a["contact_email"] == a["email"], "e-mail malými písmeny")
    ok(a["address"] == "12 Rue Des Tilleuls, 49000 Angers, France", a["address"])
    ok(a["phone"] == "02 00 00 00 01" and a["website"] is None, "telefon a prázdný web")
    ok(a["contact_source"] == "rge" and a["city_real"] == "Angers", "zdroj kontaktu a obec")
    ok(a["lat"] == 47.47 and a["lon"] == -0.55, "souřadnice")
    ok(b["website"] == "https://www.csa-elec.example" and b["city_real"] == "Les Ponts-de-Ce", "web a obec druhé firmy")
    ok(c["website"] is None and c["phone"] is None, "Facebook není web, prázdný telefon je None")
    klice = {"name", "address", "phone", "website", "email", "facebook", "contact_email", "lat", "lon",
             "rating", "reviews_count", "price_level", "opening_hours", "city_real"}
    ok(all(klice <= set(f) for f in firmy), "stejné klíče jako slovenský katalog")
    ok(len({f["_id"] for f in firmy}) == 3, "jedna firma = jeden SIRET")
    # propadlá kvalifikace se bere, když je „dnes“ dřív
    ok(any(f["name"] == "Elec Passe" for f in k.parse_rge(DATA, dnes=date(2024, 6, 1))), "platnost kvalifikace podle data")
    # tři firmy na stejné firemní doméně = síť; na freemailu ne
    sit = {"results": [{"siret": str(i), "nom_entreprise": f"ELEC {i}", "organisme": "qualifelec",
                        "email": f"a{i}@orange.fr", "commune": "ANGERS", "code_postal": "49000"} for i in range(4)]}
    ok(len(k.parse_rge(sit, dnes=DNES)) == 4, "freemail není síť poboček")
    ok(k.parse_rge({}, dnes=DNES) == [] and k.parse_rge({"results": None}, dnes=DNES) == [], "prázdná odpověď")


def t_hledani():
    volani = []

    def stahni(url):
        volani.append(url)
        return DATA

    stare = os.environ.pop("FR_RGE_ENABLED", None)
    try:
        f = k.search_businesses_katalog_fr("Angers", "elektrikar_fr", max_results=10, _stahni=stahni)
        ok([x["name"] for x in f] == ["Jerome Barrier Électricité Générale", "CSA Elec", "Martin et Fils Électricité"],
           f"hledání: {[x['name'] for x in f]}")
        ok(len(volani) == 1 and volani[0].startswith(k.RGE_API + "?"), "jeden dotaz na API")
        ok("geo_distance=-0.5629%2C47.4819%2C15000" in volani[0], f"okruh 15 km kolem středu města: {volani[0]}")
        ok("qualifelec" in volani[0] and "size=" in volani[0] and "select=" in volani[0], "dotaz na elektrikáře")
        ok(all(x["city_real"] == "Angers" for x in f), "v mailu a ukázce se píše hledané město")
        ok(all("_id" not in x for x in f), "interní _id se nevrací")
        ok(all(x["contact_source"] == "rge" for x in f), "zdroj kontaktu")
        f = k.search_businesses_katalog_fr("Angers", "elektrikar_fr", max_results=2, _stahni=stahni)
        ok(len(f) == 2, "max_results")
        f = k.search_businesses_katalog_fr("Angers", "elektrikar_fr", skip_names={"csa elec"}, _stahni=stahni)
        ok([x["name"] for x in f] == ["Jerome Barrier Électricité Générale", "Martin et Fils Électricité"], "skip_names")

        # obory bez katalogu a neznámé město: nic a žádný dotaz
        volani.clear()
        ok(k.search_businesses_katalog_fr("Angers", "kvetinarstvi_fr", _stahni=stahni) == [], "květinářství katalog nemá")
        ok(k.search_businesses_katalog_fr("Angers", "masaze_fr", _stahni=stahni) == [], "masáže katalog nemají")
        ok(k.search_businesses_katalog_fr("Angers", "elektrikari", _stahni=stahni) == [], "český obor katalog FR nepoužívá")
        ok(k.search_businesses_katalog_fr("Neexistuje", "elektrikar_fr", _stahni=stahni) == [], "město mimo seznam")
        ok(volani == [], "bez katalogu se nikam nevolá")

        def spadne(url):
            raise RuntimeError("síť")
        ok(k.search_businesses_katalog_fr("Angers", "elektrikar_fr", _stahni=spadne) == [], "chyba sítě = prázdný výsledek")

        # ⚠️ výchozí stav: bez FR_RGE_ENABLED se na síť nesmí sáhnout vůbec
        import io
        import contextlib
        sitove = []
        try:
            import requests
            puvodni = requests.Session
            requests.Session = lambda *a, **kw: sitove.append(1)
        except ImportError:
            requests = None
        buf = io.StringIO()
        try:
            ok(not k.rge_povoleno(), "RGE má být ve výchozím stavu vypnuté")
            with contextlib.redirect_stdout(buf):
                ok(k.search_businesses_katalog_fr("Angers", "elektrikar_fr") == [], "vypnuté RGE nevrací nic")
            os.environ["FR_RGE_ENABLED"] = "false"
            with contextlib.redirect_stdout(buf):
                ok(k.search_businesses_katalog_fr("Angers", "elektrikar_fr") == [], "FR_RGE_ENABLED=false nevrací nic")
            ok(sitove == [], "vypnuté RGE nesmí otevřít spojení")
            ok("FR_RGE_ENABLED" in buf.getvalue(), "v logu má být, jak zdroj zapnout")
            os.environ["FR_RGE_ENABLED"] = "TRUE"
            ok(k.rge_povoleno(), "FR_RGE_ENABLED=TRUE zapíná")
        finally:
            if requests is not None:
                requests.Session = puvodni
    finally:
        if stare is None:
            os.environ.pop("FR_RGE_ENABLED", None)
        else:
            os.environ["FR_RGE_ENABLED"] = stare


def t_zapojeni():
    src = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()
    ok("from katalog_fr import search_businesses_katalog_fr" in src, "main.py: katalog FR zapojen")
    ok("skip_names=sheet_names" in src[src.find("search_businesses_katalog_fr(city"):][:300],
       "main.py: katalog FR dostává známé názvy ze Sheetu")
    ok("from katalog_sk import search_businesses_katalog_sk" in src, "main.py: slovenský katalog zůstal")
    ok({"gmail.com", "orange.fr", "wanadoo.fr", "free.fr", "laposte.net", "sfr.fr"} <= k.FR_FREEMAILY, "francouzské freemaily")
    ok(set(k.KATALOG_FR_ZDROJE) == {"elektrikar_fr"}, "katalog s e-maily má jen elektrikář")


def t_mail_fr():
    """15. 12. 2026: francouzský první mail má stavbu českého mailu, nikde
    nezmiňuje Česko ani české weby a nenabízí hovor. Totéž připomínky."""
    import config
    from email_template import generate_email, generate_followup_fr
    zakazane = re.compile(r"tchèque|Tchéqu|Česk|Čech|Tšek|Tjeck|Czech|\.cz\b|appel téléphonique|vous appeler|"
                          r"par téléphone|un appel|visio", re.I)
    castka = re.compile(r"€|\bkr\b|Kč|\bEUR\b|\bSEK\b|249|349|3\s?990")
    demo = "https://strankyprovas.github.io/elektrikar-fr/elec-martin/"
    ok(config.FR_SENDER_LEGAL == "StránkyProVás, IČO 23572400", "mail FR: právní identita odesílatele bez názvu země")
    pro = {"elektrikar_fr": "pour les électriciens", "kvetinarstvi_fr": "pour les fleuristes",
           "masaze_fr": "pour les praticiens en massage bien-être"}
    for obor, pour_qui in pro.items():
        f = {"name": "Martin Services", "email": "contact@martin-test.fr", "website": "", "category": "bez_webu",
             "industry": obor, "slug": "martin", "contact_source": "osm"}
        m = generate_email(f, demo_url=demo, city="Angers")
        telo, html = m["body"], m["html_body"]
        ok(m["framing"] == "fr" and m["subject"] == "Martin Services – je vous ai préparé une maquette de site internet",
           f"mail FR {obor}: předmět a framing")
        ok(telo.startswith("Bonjour,\n\nJe m'appelle Matyáš et, avec mon ami Kryštof, nous créons depuis plusieurs "
                           f"années des sites internet modernes {pour_qui}. Je me suis intéressé à Martin Services à Angers"),
           f"mail FR {obor}: úvod bez země")
        ok("(Je n'ai trouvé aucun site internet à votre nom." in telo, f"mail FR {obor}: omluva v závorce")
        podstranka = "https://sitespourvous.fr/masaze/" if obor == "masaze_fr" else "https://sitespourvous.fr/sluzby/"
        poradi = [telo.find(x) for x in ("Ce qui pose problème aujourd'hui\n• ", "Comment nous allons y remédier\n• ",
                                         "Ce que cela vous apportera\n• ", f"\n→ {demo}\n",
                                         "Je vous en dirai plus avec plaisir : il suffit de répondre à cet e-mail.",
                                         podstranka, "Bien cordialement,", "Vous recevez ce message parce que")]
        ok(-1 not in poradi and poradi == sorted(poradi), f"mail FR {obor}: stavba jako u českého mailu: {poradi}")
        ok(telo.count("\n• ") >= 9 and "<strong>Comment nous allons y remédier</strong>" in html,
           f"mail FR {obor}: odrážky a nadpisy")
        ok(f'href="{demo}"' in html and f'href="{podstranka}"' in html, f"mail FR {obor}: odkazy jako anchor")
        ok("répondez simplement « STOP »" in telo and "(StránkyProVás, IČO 23572400)" in telo
           and "sur la carte publique OpenStreetMap" in telo, f"mail FR {obor}: povinná patička")
        for co, text in (("tělo", telo), ("html", html), ("předmět", m["subject"])):
            ok(not castka.search(text), f"mail FR {obor}: {co} obsahuje částku: {castka.findall(text)}")
            ok(not zakazane.search(text), f"mail FR {obor}: {co} zmiňuje Česko, českou doménu nebo hovor: {zakazane.findall(text)}")
        ok("<img" not in html and "pixel" not in html.lower(), f"mail FR {obor}: bez sledovacího pixelu")
    web = {"name": "Martin Services", "website": "https://www.martin-services.fr/", "category": "spatny_web",
           "industry": "elektrikar_fr", "contact_source": "web"}
    bez = generate_email(web, demo_url=demo, city="Angers")["body"]
    ok("J'ai regardé votre site martin-services.fr et je me suis dit" in bez
       and "Ce qui compte aujourd'hui pour un site\n• " in bez and "n'est pas vraiment adapté aux téléphones" not in bez,
       "mail FR špatný web bez nálezů: jen obecné věty")
    s_nalezem = generate_email(dict(web, reasons=["❌ Chybí viewport meta tag"]), demo_url=demo, city="Angers")["body"]
    ok("le site martin-services.fr n'est pas vraiment adapté aux téléphones" in s_nalezem
       and "Ce qui pose problème aujourd'hui" in s_nalezem, "mail FR špatný web s nálezem: tvrzení o mobilu")
    ok(not zakazane.search(bez) and not zakazane.search(s_nalezem), "mail FR špatný web: Česko / .cz / hovor")
    ok(not castka.search(bez) and not castka.search(s_nalezem), "mail FR špatný web: částka")
    for final in (False, True):
        _, plain, html = generate_followup_fr("Martin Services", demo, final=final, source="osm")
        ok(not zakazane.search(plain) and not zakazane.search(html), f"připomínka FR (final={final}): Česko / .cz / hovor")
        ok(not castka.search(plain) and not castka.search(html), f"připomínka FR (final={final}): částka")
        ok("(StránkyProVás, IČO 23572400)" in plain, f"připomínka FR (final={final}): identita odesílatele")


if __name__ == "__main__":
    for fn in (t_mesta, t_nazvy, t_filtry, t_parse, t_hledani, t_zapojeni, t_mail_fr):
        try:
            fn()
        except Exception as e:
            import traceback
            traceback.print_exc()
            CHYBY.append(f"{fn.__name__}: výjimka {type(e).__name__}: {e}")
    print(f"\n{OK} kontrol v pořádku, {len(CHYBY)} chyb")
    raise SystemExit(1 if CHYBY else 0)
