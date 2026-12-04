#!/usr/bin/env python3
"""Testy slovenského katalogu (katalog_sk.py – Zlaté stránky).

Bez sítě: parser se zkouší na uloženém zkráceném výpisu
(test_fixtures/zlatestranky_vypis.html, údaje firem smyšlené) a hledání na
podstrčené funkci místo stahování.

Spuštění:  python3 test_katalog_sk.py        (kód 0 = vše v pořádku)
"""
import os
import sys

import katalog_sk as k

ROOT = os.path.dirname(os.path.abspath(__file__))
CHYBY = []
OK = 0


def ok(podminka, popis):
    global OK
    if podminka:
        OK += 1
    else:
        CHYBY.append(popis)
        print("✗", popis)


VYPIS = open(os.path.join(ROOT, "test_fixtures", "zlatestranky_vypis.html"), encoding="utf-8").read()

# Klíče, které main.py čte z firem z Firmy.cz – katalog musí vracet tytéž.
KLICE_FIRMY_CZ = {"name", "address", "phone", "website", "email", "facebook", "contact_email",
                  "lat", "lon", "rating", "reviews_count", "price_level", "opening_hours"}


def t_adresy():
    ok(k.katalog_url("Bratislava", "psychológ", 1)
       == "https://www.zlatestranky.sk/firmy/Bratislava/q_psychol%C3%B3g/1/", "adresa: diakritika v dotazu")
    ok(k.katalog_url("Banská Bystrica", "psychologické poradenstvo", 2)
       == "https://www.zlatestranky.sk/firmy/Bansk%C3%A1+Bystrica/q_psychologick%C3%A9+poradenstvo/2/",
       "adresa: mezery jako +")
    ok(set(k.KATALOG_SK_DOTAZY["psycholog_sk"]) == {"psychológ", "psychoterapia", "psychologické poradenstvo"},
       "hledané výrazy pro psycholog_sk")


def t_mesto():
    ok(k.je_v_meste("Košice", "Košice"), "město: přesná shoda")
    ok(k.je_v_meste("Kosice", "Košice"), "město: bez diakritiky")
    ok(k.je_v_meste("Košice - Staré Mesto", "Košice"), "město: městská část s pomlčkou")
    ok(k.je_v_meste("Bratislava-Petržalka", "Bratislava"), "město: městská část bez mezer")
    ok(not k.je_v_meste("Košická Belá", "Košice"), "město: jiná obec s podobným názvem")
    ok(not k.je_v_meste("Nové Mesto nad Váhom", "Nové Mesto"), "město: delší název není totéž")
    ok(not k.je_v_meste("", "Košice"), "město: prázdná obec")


def t_parser():
    f = k.parse_vypis(VYPIS)
    ok(len(f) == 4, f"parser: 4 firmy ve výpisu (je {len(f)})")
    if len(f) != 4:
        return
    a, b, c, d = f
    ok(all(KLICE_FIRMY_CZ <= set(x) and "city_real" in x for x in f), "parser: klíče jako Firmy.cz + city_real")
    ok(a["name"] == "Mgr. Jana Vzorová", f"parser: název s entitami ({a['name']!r})")
    ok(a["address"] == "Vzorová 6, 85105 Bratislava", f"parser: adresa ({a['address']!r})")
    ok(a["city_real"] == "Bratislava", "parser: obec")
    ok(a["phone"] == "+421900000001", f"parser: telefon z odkazu tel: ({a['phone']!r})")
    ok(a["email"] == a["contact_email"] == "ambulancia@vzorova-psycholog.sk", "parser: e-mail")
    ok(a["website"] == "https://www.vzorova-psycholog.sk", f"parser: web ({a['website']!r})")
    ok(a["lat"] == 48.104946 and a["lon"] == 17.101603, "parser: souřadnice")
    ok(a["_id"] == "H9000001", "parser: id záznamu")
    ok(b["phone"] == "+421200000002", f"parser: telefon schovaný za tlačítkem ({b['phone']!r})")
    ok(b["email"] is None and b["contact_email"] is None and b["website"] is None,
       "parser: firma bez e-mailu a webu")
    ok(b["city_real"] == "Pezinok", "parser: obec mimo hledané město")
    ok(c["name"] == "Príkladová Petra, Mgr.", f"parser: dvojitá mezera v názvu ({c['name']!r})")
    ok(c["email"] == "prikladova.p@gmail.com", "parser: e-mail malými písmeny")
    ok(c["city_real"] == "Bratislava - Petržalka", "parser: městská část")
    ok(d["website"] is None and d["facebook"] == "https://www.facebook.com/ukazka.psycholog",
       f"parser: Facebook není web ({d['website']!r}, {d['facebook']!r})")
    ok(d["phone"] is None, "parser: firma bez telefonu")
    ok(k.parse_pocet_stran(VYPIS) == 3, "parser: počet stran")
    ok(k.parse_pocet_stran("<html></html>") == 1, "parser: bez stránkování 1 strana")
    ok(k.parse_vypis("<html><body>nic</body></html>") == [], "parser: prázdná stránka")


def t_hledani():
    volano = []

    def stahni(url):
        volano.append(url)
        return VYPIS

    f = k.search_businesses_katalog_sk("Bratislava", "psycholog_sk", max_results=20, _stahni=stahni)
    jmena = [x["name"] for x in f]
    ok(jmena == ["Mgr. Jana Vzorová", "Príkladová Petra, Mgr.", "UKÁŽKA TIBOR, PhDr. - psychológ"],
       f"hledání: jen firmy z města, bez opakování ({jmena})")
    ok(all(x["city_real"] == "Bratislava" for x in f), "hledání: městská část se píše jako město")
    ok(all("_id" not in x and KLICE_FIRMY_CZ <= set(x) for x in f), "hledání: bez interních polí")
    ok(len(volano) == 3 * 3, f"hledání: 3 výrazy × 3 strany ({len(volano)} dotazů)")
    ok(volano[0].endswith("/firmy/Bratislava/q_psychol%C3%B3g/1/"), "hledání: první dotaz")

    f = k.search_businesses_katalog_sk("Bratislava", "psycholog_sk", max_results=20, _stahni=stahni,
                                       skip_names={"mgr. jana vzorová"})
    ok([x["name"] for x in f] == jmena[1:], "hledání: známé názvy se přeskočí")

    f = k.search_businesses_katalog_sk("Bratislava", "psycholog_sk", max_results=1, _stahni=stahni)
    ok(len(f) == 1, "hledání: strop max_results")

    volano.clear()
    f = k.search_businesses_katalog_sk("Pezinok", "psycholog_sk", max_results=20, _stahni=stahni)
    ok([x["name"] for x in f] == ["NOVÁKOVÁ EVA, PhDr., klinický psychológ"], "hledání: jiné město")

    # Katalog doplňuje okolím: strana bez firmy z města ukončí listování výrazu.
    volano.clear()
    f = k.search_businesses_katalog_sk("Trnava", "psycholog_sk", max_results=20, _stahni=stahni)
    ok(f == [] and len(volano) == 3, f"hledání: město bez firem = 1 strana na výraz ({len(volano)})")

    volano.clear()
    ok(k.search_businesses_katalog_sk("Praha", "psycholog", _stahni=stahni) == [] and not volano,
       "hledání: český obor katalog nepoužije")

    def spadne(url):
        raise RuntimeError("síť")
    ok(k.search_businesses_katalog_sk("Bratislava", "psycholog_sk", _stahni=spadne) == [],
       "hledání: chyba sítě = prázdný výsledek, ne pád")


def t_zapojeni():
    src = open(os.path.join(ROOT, "main.py"), encoding="utf-8").read()
    ok("from katalog_sk import search_businesses_katalog_sk" in src, "main.py: katalog zapojen")
    i, j = src.find("if market != \"cz\":"), src.find("from firmy_scraper import")
    ok(0 < i < j, "main.py: Firmy.cz se pro slovenský trh dál nevolá")
    ok("skip_names=sheet_names" in src[src.find("search_businesses_katalog_sk(city"):][:300],
       "main.py: katalog dostává známé názvy ze Sheetu")


if __name__ == "__main__":
    for fn in (t_adresy, t_mesto, t_parser, t_hledani, t_zapojeni):
        try:
            fn()
        except Exception as e:
            import traceback
            traceback.print_exc()
            CHYBY.append(f"{fn.__name__}: výjimka {type(e).__name__}: {e}")
    print(f"\n{OK} kontrol v pořádku, {len(CHYBY)} chyb")
    sys.exit(1 if CHYBY else 0)
