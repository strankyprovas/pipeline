"""
Švédsko (obory *_se): seznam měst, výřez pro OSM a švédské freemaily.

Švédská větev NEMÁ žádný katalog firem — kontakty bere jen z OpenStreetMap
(scraper.search_businesses) a z webů podniků. Tenhle modul proto obsahuje jen
to, co ve francouzské větvi sdílí katalog_fr.py s ostatními soubory:

  load_cities_se()   názvy měst pro run_all_cities.py
  bbox_mesta()       výřez kolem středu města pro dotaz na Overpass
  SE_FREEMAILY       domény, které nejsou vlastní doménou podniku

Nesahá na síť.
"""
import logging
import math
import os
from typing import Optional

logger = logging.getLogger(__name__)

CITIES_LIST_SE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cities_list_se.txt")

# Freemaily a adresy od operátorů: víc podniků na stejné doméně není duplicita
# a doména není web firmy.
SE_FREEMAILY = {
    "gmail.com", "googlemail.com", "hotmail.com", "hotmail.se", "outlook.com",
    "outlook.se", "live.se", "live.com", "msn.com", "yahoo.com", "yahoo.se",
    "icloud.com", "me.com", "telia.com", "tele2.se", "comhem.se", "bredband.net",
    "bredband2.com", "spray.se", "swipnet.se", "home.se", "glocalnet.net",
    "bahnhof.se", "passagen.se", "ownit.nu", "brevet.nu", "protonmail.com",
    "proton.me", "gmx.com", "aol.com",
}

_mesta_cache: Optional[dict] = None


def nacti_mesta(path: str = CITIES_LIST_SE) -> dict:
    """Načte cities_list_se.txt → {město: {"lat", "lon", "lan"}} v pořadí
    souboru. Řádek bez souřadnic (jen název) se bere také, jen bez polohy."""
    mesta: dict = {}
    with open(path, encoding="utf-8") as f:
        for radek in f:
            radek = radek.split("#", 1)[0].strip()
            if not radek:
                continue
            casti = [c.strip() for c in radek.split(";")]
            nazev = casti[0]
            if not nazev or nazev in mesta:
                continue
            info = {"lat": None, "lon": None, "lan": ""}
            try:
                info["lat"], info["lon"] = float(casti[1]), float(casti[2])
            except (IndexError, ValueError):
                pass
            if len(casti) > 3:
                info["lan"] = casti[3]
            mesta[nazev] = info
    return mesta


def _mesta() -> dict:
    global _mesta_cache
    if _mesta_cache is None:
        try:
            _mesta_cache = nacti_mesta()
        except OSError as e:
            logger.warning(f"cities_list_se.txt se nepodařilo načíst: {e}")
            _mesta_cache = {}
    return _mesta_cache


def load_cities_se(path: str = CITIES_LIST_SE) -> list:
    """Jen názvy měst (pro run_all_cities.py), bez duplicit, v pořadí souboru."""
    return list(nacti_mesta(path).keys())


def mesto_info(city: str) -> Optional[dict]:
    """Poloha a län města ze seznamu, nebo None pro neznámé město."""
    return _mesta().get((city or "").strip())


def bbox_mesta(city: str, km: Optional[float] = None):
    """Výřez (south, west, north, east) kolem středu města pro OSM dotaz.
    None, když město v seznamu není nebo nemá souřadnice."""
    if km is None:
        try:
            km = float(os.environ.get("OSM_BBOX_KM", "7"))
        except ValueError:
            km = 7.0
    info = mesto_info(city)
    if not info or info["lat"] is None or info["lon"] is None:
        return None
    dlat = km / 111.0
    dlon = km / (111.0 * max(0.2, math.cos(math.radians(info["lat"]))))
    return (round(info["lat"] - dlat, 5), round(info["lon"] - dlon, 5),
            round(info["lat"] + dlat, 5), round(info["lon"] + dlon, 5))
