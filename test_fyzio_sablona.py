"""Fyzioterapie má vlastní šablonu ukázky bez masážního obsahu.

14. 12. 2026: fyzioterapeutka dostala ukázku ze šablony masáží (lávové kameny,
„zkušené masérky“) a právem se ohradila. Spuštění: python3 test_fyzio_sablona.py
"""
import os
import re

import generator
import email_template

BASE = os.path.dirname(os.path.abspath(__file__))
chyby = []


def ok(podminka, zprava):
    if not podminka:
        chyby.append(zprava)


sablona = generator.INDUSTRY_TEMPLATES.get("fyzioterapie")
ok(sablona == "fyzioterapie.html", f"fyzioterapie jede na šabloně {sablona}")

html = open(os.path.join(BASE, "template", "fyzioterapie.html"), encoding="utf-8").read()
zakazane = re.findall(r"(?i)mas[aá][zž]|masér|wellness|lávov|aromaterap", html)
ok(not zakazane, f"v šabloně fyzioterapie zůstal masážní obsah: {sorted(set(zakazane))}")
ok("Vstupní vyšetření" in html, "v šabloně chybí vstupní vyšetření")

# Šablona smí používat jen zástupné značky, které generátor vyplňuje u masáží.
masaze = open(os.path.join(BASE, "template", "masaze.html"), encoding="utf-8").read()
znacky = lambda t: set(re.findall(r"RESTAURANT_[A-Z_]+|PHOTO_\d|GOOGLE_MAPS_EMBED", t))
ok(znacky(html) <= znacky(masaze), f"neznámé zástupné značky: {znacky(html) - znacky(masaze)}")

url, popis = email_template.SUBPAGE_BY_INDUSTRY["fyzioterapie"]
ok("masaze" not in url and "masáž" not in popis, f"mail fyzioterapeutům odkazuje na masáže: {url} / {popis}")

import main
ok(main.INDUSTRY_PAGES_URL["fyzioterapie"].endswith("/fyzioterapie"), "adresa ukázek fyzioterapie nevede do vlastního repozitáře")
wf = open(os.path.join(BASE, ".github", "workflows", "daily_pipeline.yml"), encoding="utf-8").read()
ok("'fyzioterapie': ('fyzioterapie'," in wf, "workflow klonuje pro fyzioterapii jiný repozitář")

if chyby:
    print("CHYBY:")
    for c in chyby:
        print("  -", c)
    raise SystemExit(1)
print("OK: fyzioterapie má vlastní šablonu bez masáží.")
