"""
Hromadné spuštění pipeline pro všechna česká města.
Města se stahují dynamicky z Overpass API (OSM) – žádný hardcoded list.

Použití:
    venv/bin/python3 run_all_cities.py              # všechna města, target 2
    venv/bin/python3 run_all_cities.py --target 5
    venv/bin/python3 run_all_cities.py --min-pop 5000   # jen města 5000+ obyvatel
    venv/bin/python3 run_all_cities.py --cities Praha,Brno --target 10
    venv/bin/python3 run_all_cities.py --skip 50   # přeskoč prvních 50 měst
"""
from kampan import jen_asistent
import argparse
import os
import random
import requests
import time
from main import process_restaurants
from industries import market_of

STATE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "state")


def _offset_path(industry: str) -> str:
    return os.path.join(STATE_DIR, f"{industry}.txt")


def _load_offset(industry: str, total: int) -> int:
    """Kolikáté město zpracovat jako první. Po dojetí seznamu začne od nuly."""
    try:
        with open(_offset_path(industry), encoding="utf-8") as f:
            off = int(f.read().strip())
    except (OSError, ValueError):
        return 0
    if off >= total:
        print(f"↩️  Seznam měst dojel do konce ({total}), začínám znovu od začátku.")
        return 0
    return max(0, off)


def _save_offset(industry: str, offset: int, total: int) -> None:
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(_offset_path(industry), "w", encoding="utf-8") as f:
            f.write(f"{offset % total if total else 0}\n")
    except OSError as e:
        print(f"  ⚠️  Nepodařilo se uložit pozici v seznamu měst: {e}")


def _kolo_path(industry: str) -> str:
    return os.path.join(STATE_DIR, f"{industry}_kolo.txt")


def _load_kolo(industry: str) -> int:
    """Kolikáté kolo seznamu měst obor jede (0 = první průchod)."""
    try:
        with open(_kolo_path(industry), encoding="utf-8") as f:
            return max(0, int(f.read().strip()))
    except (OSError, ValueError):
        return 0


def _save_kolo(industry: str, kolo: int) -> None:
    try:
        os.makedirs(STATE_DIR, exist_ok=True)
        with open(_kolo_path(industry), "w", encoding="utf-8") as f:
            f.write(f"{kolo}\n")
    except OSError as e:
        print(f"  ⚠️  Nepodařilo se uložit kolo seznamu měst: {e}")


def okruh_km(kolo: int) -> float:
    """Švédsko a Finsko berou podniky jen z OSM kolem středu města. Po dojetí
    seznamu by druhé kolo v témže okruhu našlo jen už oslovené podniky
    (22. 12. 2026: elektrikar_fi došel na konec seznamu, 0 dem), proto každé
    další kolo hledá ve větším okruhu: 7, 15, 23, max. 31 km."""
    return float(min(7 + 8 * kolo, 31))


# Slovensko: pevný seznam měst (největší první), jedno na řádek. Pozice se
# ukládá do state/<obor>.txt jako u českých oborů — klíč oboru končí na _sk,
# takže české pozice zůstávají nedotčené.
CITIES_LIST_SK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cities_list_sk.txt")


def load_cities_sk(path: str = CITIES_LIST_SK) -> list[str]:
    """Načte slovenská města (řádky nebo čárky, # = komentář), bez duplicit."""
    mesta = []
    with open(path, encoding="utf-8") as f:
        for radek in f:
            radek = radek.split("#", 1)[0]
            for m in radek.split(","):
                m = m.strip()
                if m and m not in mesta:
                    mesta.append(m)
    return mesta


def load_cities_fr() -> list[str]:
    """Francouzská města (cities_list_fr.txt: „Město;šířka;délka;département“)."""
    from katalog_fr import load_cities_fr as _nacti
    return _nacti()


def load_cities_se() -> list[str]:
    """Švédská města (cities_list_se.txt: „Město;šířka;délka;län“)."""
    from mesta_se import load_cities_se as _nacti
    return _nacti()


def load_cities_fi() -> list[str]:
    """Finská města (cities_list_fi.txt: „Město;šířka;délka;maakunta“)."""
    from mesta_fi import load_cities_fi as _nacti
    return _nacti()


def cities_for(industry: str, min_population: int = 1000) -> list[str]:
    """Seznam měst podle trhu oboru: slovenské, francouzské, švédské a finské
    obory mají vlastní seznam, ostatní ČR."""
    if market_of(industry) == "sk":
        return load_cities_sk()
    if market_of(industry) == "fr":
        return load_cities_fr()
    if market_of(industry) == "se":
        return load_cities_se()
    if market_of(industry) == "fi":
        return load_cities_fi()
    return fetch_czech_cities(min_population=min_population)


CITIES_CACHE_FILE = os.path.join(os.path.dirname(__file__), "czech_cities_cache.json")
CACHE_MAX_AGE_DAYS = 7


def fetch_czech_cities(min_population: int = 1000) -> list[str]:
    """
    Vrátí všechna česká města/obce seřazená podle počtu obyvatel.
    Výsledek se cachuje do souboru (obnovuje se jednou za 7 dní).
    """
    import json, os, time

    # ⚠️ V GitHub Actions se checkoutem nastaví souboru čerstvý mtime, takže
    # podmínka „starší než 7 dní" tam nikdy neplatí a cache se NIKDY neobnoví.
    # Ten commitnutý soubor je proto zdroj pravdy a musí být seřazený podle
    # počtu obyvatel (největší města první). Když se jednou uložil abecedně,
    # pipeline měsíc projížděla vesnice od Adamova a vracela 2 podniky z 6
    # (opraveno 25. 8. 2026). Při ruční aktualizaci seznamu na to pozor.
    if os.path.exists(CITIES_CACHE_FILE):
        age_days = (time.time() - os.path.getmtime(CITIES_CACHE_FILE)) / 86400
        if age_days < CACHE_MAX_AGE_DAYS:
            with open(CITIES_CACHE_FILE, encoding="utf-8") as f:
                cached = json.load(f)
            cities = [c for c in cached if c]
            print(f"🏙️  Načteno {len(cities)} měst z cache (stáří: {age_days:.1f} dní)")
            return cities

    print(f"🌍 Stahuji seznam českých měst z Overpass API (min. {min_population} obyvatel)...")

    # Rychlejší query – jen cities a towns (vždy), villages s populačním tagem
    query = """
[out:json][timeout:60];
area["ISO3166-1"="CZ"][admin_level=2]->.czechia;
(
  node(area.czechia)["place"~"^(city|town)$"]["name"];
  node(area.czechia)["place"="village"]["name"]["population"];
  way(area.czechia)["place"~"^(city|town)$"]["name"];
  way(area.czechia)["place"="village"]["name"]["population"];
);
out tags;
"""
    # ⚠️ User-Agent je POVINNÝ (bez něj 406), + víc mirrorů pro případ přetížení
    _UA = {"User-Agent": "StrankyProVas/1.0 outreach-pipeline"}
    _MIRRORS = [
        "https://overpass-api.de/api/interpreter",
        "https://overpass.openstreetmap.fr/api/interpreter",
        "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
        "https://overpass.osm.ch/api/interpreter",
    ]
    data = None
    for server in _MIRRORS:
        try:
            resp = requests.post(server, data={"data": query},
                                 headers=_UA, timeout=120)
            if resp.status_code == 200 and resp.content:
                candidate = resp.json()
                if candidate.get("elements"):
                    data = candidate
                    break
            print(f"  ⚠️  Overpass {server.split('/')[2]}: {resp.status_code}")
        except Exception as e:
            print(f"  ⚠️  Overpass {server.split('/')[2]}: {str(e)[:60]}")
    if data is None:
        print("  ⚠️  Overpass API selhalo, používám záložní seznam")
        return _fallback_cities()

    # Parsuj výsledky – filtruj, odstraň duplikáty, seřaď podle počtu obyvatel
    cities = {}
    for el in data.get("elements", []):
        tags = el.get("tags", {})
        name = tags.get("name:cs") or tags.get("name")
        place_type = tags.get("place", "")
        if not name:
            continue

        pop_str = tags.get("population", "0").replace(" ", "").replace(",", "").replace("\xa0", "")
        try:
            pop = int(float(pop_str))
        except ValueError:
            pop = 0

        # Zahrň: city/town vždy, village jen pokud má dost obyvatel
        if place_type in ("city", "town"):
            effective_pop = max(pop, min_population)  # town/city vždy zahrni
        elif pop >= min_population:
            effective_pop = pop
        else:
            continue  # příliš malá vesnice

        # Největší populace wins pro duplicitní názvy
        if name not in cities or effective_pop > cities[name]:
            cities[name] = effective_pop

    # Seřaď: nejlidnatější první
    sorted_cities = sorted(cities.items(), key=lambda x: x[1], reverse=True)
    result = [name for name, _ in sorted_cities]

    print(f"  ✅ Nalezeno {len(result)} měst/obcí")

    # Pokud Overpass vrátil prázdný výsledek, použij záložní seznam (necachuj prázdno)
    if not result:
        print("  ⚠️  Overpass vrátil 0 měst – používám záložní seznam")
        return _fallback_cities()

    # Ulož do cache
    import json
    with open(CITIES_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False)

    return result


def _fallback_cities() -> list[str]:
    """Komprehenzivní záložní seznam ~600 českých měst (všechna statutární města + města + větší obce)."""
    return list(dict.fromkeys([
        # Největší města
        "Praha", "Brno", "Ostrava", "Plzeň", "Liberec", "Olomouc",
        "České Budějovice", "Hradec Králové", "Ústí nad Labem", "Pardubice",
        "Zlín", "Havířov", "Kladno", "Most", "Opava", "Frýdek-Místek",
        "Karviná", "Jihlava", "Teplice", "Děčín", "Chomutov", "Přerov",
        "Jablonec nad Nisou", "Mladá Boleslav", "Prostějov",
        # Středočeský kraj
        "Benešov", "Beroun", "Brandýs nad Labem", "Čáslav", "Čelákovice",
        "Černošice", "Český Brod", "Dobříš", "Hořovice", "Kolín",
        "Kralupy nad Vltavou", "Kutná Hora", "Lysá nad Labem", "Mělník",
        "Mnichovo Hradiště", "Neratovice", "Nové Strašecí", "Nymburk",
        "Poděbrady", "Příbram", "Rakovník", "Říčany", "Sedlčany",
        "Slaný", "Vlašim", "Votice", "Zruč nad Sázavou",
        "Kostelec nad Černými Lesy", "Hostivice", "Mnichovice", "Roztoky",
        "Odolena Voda", "Úvaly", "Čerčany", "Ledeč nad Sázavou",
        # Jihočeský kraj
        "Český Krumlov", "Dačice", "Jindřichův Hradec", "Kaplice",
        "Milevsko", "Písek", "Prachatice", "Protivín", "Soběslav",
        "Strakonice", "Tábor", "Třeboň", "Týn nad Vltavou", "Vimperk",
        "Vodňany", "Blatná", "Veselí nad Lužnicí", "Lomnice nad Lužnicí",
        "Netolice", "Volary", "Trhové Sviny", "Větřní", "Nové Hrady",
        # Plzeňský kraj
        "Domažlice", "Horažďovice", "Klatovy", "Kralovice", "Nepomuk",
        "Nýřany", "Přeštice", "Rokycany", "Stod", "Stříbro", "Sušice",
        "Blovice", "Starý Plzenec", "Spálené Poříčí", "Tachov", "Bor",
        # Karlovarský kraj
        "Karlovy Vary", "Aš", "Cheb", "Chodov", "Horní Slavkov",
        "Kadaň", "Klášterec nad Ohří", "Kraslice", "Mariánské Lázně",
        "Nejdek", "Ostrov", "Sokolov", "Toužim", "Žlutice", "Rotava",
        # Ústecký kraj
        "Bílina", "Chomutov", "Krupka", "Litoměřice", "Litvínov",
        "Louny", "Lovosice", "Podbořany", "Postoloprty",
        "Roudnice nad Labem", "Rumburk", "Štětí", "Varnsdorf", "Žatec",
        "Dubí", "Jirkov", "Lom", "Osek", "Benešov nad Ploučnicí",
        # Liberecký kraj
        "Česká Lípa", "Chrastava", "Desná", "Frýdlant",
        "Hrádek nad Nisou", "Jilemnice", "Nový Bor",
        "Rokytnice nad Jizerou", "Semily", "Tanvald",
        "Turnov", "Železný Brod", "Mimoň", "Zákupy", "Cvikov",
        "Stráž pod Ralskem", "Doksy",
        # Královéhradecký kraj
        "Broumov", "Chlumec nad Cidlinou", "Červený Kostelec",
        "Dobruška", "Dvůr Králové nad Labem", "Hořice", "Jaroměř",
        "Jičín", "Kostelec nad Orlicí", "Náchod", "Nová Paka",
        "Nové Město nad Metují", "Nový Bydžov", "Police nad Metují",
        "Rychnov nad Kněžnou", "Trutnov", "Úpice", "Vrchlabí",
        "Třebechovice pod Orebem", "Opočno", "Týniště nad Orlicí",
        # Pardubický kraj
        "Chrudim", "Česká Třebová", "Heřmanův Městec", "Hlinsko",
        "Holice", "Lanškroun", "Litomyšl", "Polička", "Přelouč",
        "Sezemice", "Svitavy", "Ústí nad Orlicí", "Vysoké Mýto",
        "Žamberk", "Skuteč", "Chrast",
        # Kraj Vysočina
        "Brtnice", "Bystřice nad Pernštejnem", "Chotěboř",
        "Havlíčkův Brod", "Humpolec", "Ledeč nad Sázavou",
        "Moravské Budějovice", "Náměšť nad Oslavou",
        "Nové Město na Moravě", "Pacov", "Pelhřimov",
        "Světlá nad Sázavou", "Telč", "Třebíč", "Velké Meziříčí",
        "Žďár nad Sázavou", "Počátky", "Velká Bíteš",
        # Jihomoravský kraj
        "Blansko", "Boskovice", "Břeclav", "Bučovice", "Hodonín",
        "Hustopeče", "Ivančice", "Kuřim", "Kyjov", "Letovice",
        "Mikulov", "Moravský Krumlov", "Pohořelice", "Rosice",
        "Rousínov", "Šlapanice", "Slavkov u Brna", "Tišnov",
        "Veselí nad Moravou", "Vyškov", "Znojmo", "Strážnice",
        "Klobouky u Brna", "Bzenec", "Podivín", "Dubňany",
        # Olomoucký kraj
        "Hranice", "Jeseník", "Konice", "Litovel",
        "Lipník nad Bečvou", "Mohelnice", "Šternberk", "Šumperk",
        "Uničov", "Zábřeh", "Zlaté Hory", "Hanušovice",
        "Vidnava", "Červenka", "Náměšť na Hané",
        # Zlínský kraj
        "Bojkovice", "Bystřice pod Hostýnem", "Holešov", "Hulín",
        "Kroměříž", "Luhačovice", "Napajedla", "Otrokovice",
        "Rožnov pod Radhoštěm", "Slavičín", "Staré Město",
        "Uherské Hradiště", "Uherský Brod", "Uherský Ostroh",
        "Valašské Klobouky", "Valašské Meziříčí", "Vizovice",
        "Vsetín", "Karolinka", "Kelč",
        # Moravskoslezský kraj
        "Bílovec", "Bohumín", "Bruntál", "Brušperk",
        "Budišov nad Budišovkou", "Frenštát pod Radhoštěm",
        "Fulnek", "Hlučín", "Klimkovice", "Kopřivnice",
        "Kravaře", "Krnov", "Nový Jičín", "Odry", "Orlová",
        "Petřvald", "Příbor", "Rýmařov", "Studénka", "Třinec",
        "Vítkov", "Město Albrechtice", "Jablunkov",
        "Frýdlant nad Ostravicí", "Šenov", "Rychvald",
        "Dolní Benešov", "Osoblaha",
    ]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Multi-city outreach pipeline – celá ČR")
    parser.add_argument("--cities", type=str, default="",
                        help="Čárkou oddělený seznam měst (default: všechna z Overpass API)")
    parser.add_argument("--target", type=int, default=2,
                        help="Počet demo+draft na město (default: 2)")
    parser.add_argument("--skip", type=int, default=0,
                        help="Přeskoč prvních N měst (pro resume)")
    parser.add_argument("--min-pop", type=int, default=1000,
                        help="Minimální počet obyvatel (default: 1000)")
    parser.add_argument("--industry", type=str, default="restaurace",
                        help="Odvětví (default: restaurace)")
    parser.add_argument("--max-total", type=int, default=0,
                        help="Strop demo+draft za celý běh napříč městy (0 = bez stropu). "
                             "Pro malé testovací kampaně (Slovensko), ať běh skončí brzy "
                             "a nedrží zámek celé okno.")
    args = parser.parse_args()

    if args.cities:
        cities = [c.strip() for c in args.cities.split(",") if c.strip()]
    else:
        cities = cities_for(args.industry, min_population=args.min_pop)

    # Odkud pokračovat. Běh vždy skončí na timeoutu, takže bez uložené pozice
    # by se pořád dokola projížděla stejná první města – a u vytěženého oboru
    # se celé okno spotřebuje jen odmítáním kontaktů, které už v DB jsou
    # (3. 8. 2026 takhle pekárny vyrobily 0 dem při 44 hláškách "Již v databázi").
    total_cities = len(cities)
    start = args.skip if args.skip else _load_offset(args.industry, total_cities)
    kolo = _load_kolo(args.industry)
    if args.industry.endswith(("_se", "_fi")):
        os.environ["OSM_BBOX_KM"] = str(okruh_km(kolo))
        print(f"📏 Kolo seznamu měst {kolo + 1}, okruh kolem středu města {okruh_km(kolo):.0f} km")
    cities = cities[start:]

    # Náhodné zpoždění startu (0–90s) aby paralelní GitHub Actions joby nestrefily Sheets API najednou
    startup_delay = random.uniform(0, 90)
    print(f"⏱️  Startup delay: {startup_delay:.0f}s (aby paralelní joby nestrefily Sheets najednou)")
    time.sleep(startup_delay)

    print(f"🏙️  Zpracovávám {len(cities)} měst, cíl {args.target} demo/město (odvětví: {args.industry})")
    if start:
        print(f"   (navazuji od {start}. města z {total_cities})")
    print(f"   Ukázka: {', '.join(cities[:8])}...\n")

    used_domains: set = set()
    total = 0
    prazdnych_po_sobe = 0

    for i, city in enumerate(cities):
        target = args.target
        if args.max_total:
            target = min(target, args.max_total - total)
        results = process_restaurants(
            city=city,
            target=target,
            used_domains=used_domains,
            industry=args.industry,
        )
        # Asistentské drafty demo nemají (demo_path je prázdný), značí je draft_done.
        hotovo_ve_meste = sum(1 for r in results if r.get("demo_path") or r.get("draft_done"))
        total += hotovo_ve_meste
        # Zapisuj po každém městě – job je vždy ukončen timeoutem, takže
        # na konec smyčky se nikdy nedostaneme.
        _save_offset(args.industry, start + i + 1, total_cities)
        if total_cities and start + i + 1 >= total_cities:
            # Seznam dojel do konce: příští běh začne od prvního města
            # v dalším kole (u SE/FI ve větším okruhu, viz okruh_km).
            _save_kolo(args.industry, kolo + 1)
            print(f"↩️  Konec seznamu měst, příště kolo {kolo + 2}.")
            break
        # E-shopy (jen asistent, jediný zdroj Firmy.cz): 4. 12. 2026 přestal
        # katalog po čtyřech městech vracet výsledky (z runneru GitHubu, lokálně
        # stejný dotaz fungoval) a běh pak 20 minut „projížděl“ města naprázdno
        # a posunul pozici o 40 měst. Dvě prázdná města po sobě = konec běhu.
        if jen_asistent(args.industry):
            prazdnych_po_sobe = 0 if hotovo_ve_meste else prazdnych_po_sobe + 1
            if prazdnych_po_sobe >= 2:
                # Pozici nevracím: kdyby byla ta dvě města opravdu prázdná,
                # běh by se na nich zasekl napořád. Ztratí se nejvýš dvě města.
                print("\n🛑 Dvě města po sobě bez jediného kontaktu – zdroj nejspíš "
                      "přestal odpovídat, končím, ať se neprojíždí naprázdno.")
                break
        if args.max_total and total >= args.max_total:
            print(f"\n🧢 Dosažen strop běhu ({args.max_total} demo+draft), končím.")
            break

    print(f"\n{'='*50}")
    print(f"🎉 Celkem vygenerováno: {total} demo+draft pro {len(cities)} měst")
