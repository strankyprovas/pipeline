"""Kampaň 3D (konfigurátory a vizualizace) — rozesílač hotových mailů.

Maily jsou předem napsané a schválené. Repozitář je veřejný, proto tu není
žádný kontakt ani text: vše je v secretu KAMPAN_3D_DATA (base64 + lzma + JSON,
seznam [email, firma, segment, předmět, html]).

Pravidla:
  * posílá se JEN ze schránek @stranky-pro-vas.cz, nikdy z hlavní adresy;
    odpovědi chodí přes Reply-To na matyas@strankyprovas.cz,
  * vlastní denní strop napříč běhy (počítá se z tabulky),
  * stav v tabulce je „kampan_3d“, NE „osloveno“: automatické připomínky mluví
    o ukázce webu, kterou tyhle firmy nikdy nedostaly, a berou jen „osloveno“,
  * kdo už v tabulce nějaký stav má (web, odmítnutí, …), nedostane nic,
  * zápis do tabulky je PŘED odesláním: když něco spadne, firma radši nedostane
    nic, než aby dostala mail dvakrát.
"""
import argparse
import base64
import html
import json
import lzma
import os
import random
import re
import smtplib
import sys
import time
from datetime import datetime
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

STAV = "kampan_3d"
DOMENA = "@stranky-pro-vas.cz"
# Svátky, kdy firmy poštu nečtou (platí jen pro plánované běhy).
VOLNO = {"2026-12-24", "2026-12-25", "2026-12-26", "2026-12-31", "2027-01-01"}


def nacti(data):
    maily = json.loads(lzma.decompress(base64.b64decode(data)))
    if not maily or any(len(m) != 5 or "@" not in m[0] for m in maily):
        raise ValueError("Poškozená data kampaně.")
    return maily


def volny_den(den):
    return den.weekday() >= 5 or den.strftime("%Y-%m-%d") in VOLNO


def na_text(telo):
    t = re.sub(r'<a href="([^"]+)">(.*?)</a>', r"\2 (\1)", telo)
    t = re.sub(r"<br\s*/?>", "\n", t)
    t = re.sub(r"</p>\s*", "\n\n", t)
    return html.unescape(re.sub(r"<[^>]+>", "", t)).strip() + "\n"


def sestav(od_hlavicka, user, komu, predmet, telo, reply_to):
    msg = EmailMessage()
    msg["From"] = od_hlavicka
    msg["To"] = komu
    msg["Reply-To"] = reply_to
    msg["Subject"] = predmet
    msg["Date"] = formatdate()
    msg["Message-ID"] = make_msgid(domain=user.split("@")[1])
    msg.set_content(na_text(telo))
    msg.add_alternative(telo, subtype="html")
    return msg


def rozbor_tabulky(hodnoty, dnes):
    """Vrátí ({email: (číslo řádku, stav)}, kolik mailů kampaně odešlo dnes)."""
    if not hodnoty:
        raise ValueError("Tabulka je prázdná.")
    h = hodnoty[0]
    ie, ist, idt = h.index("Email"), h.index("Stav"), h.index("Datum emailu")
    znami, dnes_poslano = {}, 0
    for cislo, r in enumerate(hodnoty[1:], 2):
        r = r + [""] * (len(h) - len(r))
        email, stav = r[ie].strip().lower(), r[ist].strip()
        if not email:
            continue
        # U duplicitních řádků vyhrává ten, který už nějaký stav má.
        if email not in znami or znami[email][1] in ("", "nový"):
            znami[email] = (cislo, stav)
        if stav == STAV and r[idt].startswith(dnes):
            dnes_poslano += 1
    return znami, dnes_poslano


def vyber(maily, znami, zakazane):
    """Maily, které ještě smí odejít, v pořadí kampaně."""
    out, videno = [], set()
    for m in maily:
        e = m[0].strip().lower()
        if e in videno or e in zakazane:
            continue
        if e in znami and znami[e][1] not in ("", "nový"):
            continue
        videno.add(e)
        out.append(m)
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--strop", type=int, default=20, help="Denní strop napříč běhy")
    p.add_argument("--delay", type=int, default=75)
    p.add_argument("--nanecisto", action="store_true")
    p.add_argument("--planovane", action="store_true", help="O víkendu a svátcích neposílat")
    a = p.parse_args()

    if a.planovane and volny_den(datetime.now()):
        print("Víkend nebo svátek, neposílám.")
        return 0
    maily = nacti(os.environ["KAMPAN_3D_DATA"])

    from config import NEVER_CONTACT_EMAILS
    from send_drafts import _m365_accounts, _od_koho, domena_prijima_postu
    from sheets import HEADERS, _retry, get_or_create_sheet

    ucty = [u for u in dict.fromkeys(_m365_accounts()) if u[0].lower().endswith(DOMENA)]
    if not ucty:
        print("::error::V M365_ACCOUNTS není žádná schránka " + DOMENA)
        return 1

    sheet = get_or_create_sheet()
    znami, poslano = rozbor_tabulky(_retry(sheet.get_all_values),
                                    datetime.now().strftime("%d.%m.%Y"))
    zbyva = max(0, a.strop - poslano)
    fronta = vyber(maily, znami, {e.lower() for e in NEVER_CONTACT_EMAILS})
    print(f"Kampaň {len(maily)}, ve frontě {len(fronta)}, dnes odesláno {poslano}, "
          f"zbývá {zbyva}, schránek {len(ucty)}.")

    odeslano = chyby = 0
    reply_to = os.environ.get("M365_REPLY_TO") or "matyas@strankyprovas.cz"
    for poradi, (komu, _firma, segment, predmet, telo) in enumerate(fronta):
        if odeslano >= zbyva:
            break
        komu = komu.strip()
        # Logy veřejného repozitáře vidí každý → adresu ani firmu nevypisovat.
        kdo = f"#{poradi + 1} ({segment})"
        if not domena_prijima_postu(komu):
            print(f"{kdo}: doména nepřijímá poštu, přeskakuji.")
            continue
        user, heslo = ucty[(poslano + odeslano) % len(ucty)]
        if a.nanecisto:
            print(f"{kdo}: nanečisto, šlo by ze schránky {user}")
            odeslano += 1
            continue

        ted = datetime.now().strftime("%d.%m.%Y %H:%M")
        cislo = znami.get(komu.lower(), (None,))[0]
        if cislo is None:
            radek = [""] * len(HEADERS)
            for sl, h in (("Název", _firma), ("Email", komu.lower()), ("Datum emailu", ted),
                          ("Stav", STAV), ("Poznámka", f"3D kampaň, {segment}"),
                          ("Odvětví", STAV)):
                radek[HEADERS.index(sl)] = h
            _retry(sheet.append_row, radek)
        else:
            for sl, h in (("Datum emailu", ted), ("Stav", STAV),
                          ("Poznámka", f"3D kampaň, {segment}")):
                _retry(sheet.update_cell, cislo, HEADERS.index(sl) + 1, h)

        try:
            msg = sestav(_od_koho(user), user, komu, predmet, telo, reply_to)
            with smtplib.SMTP("smtp.office365.com", 587, timeout=60) as s:
                s.starttls()
                s.login(user, heslo)
                s.send_message(msg)
        except Exception as e:
            chyby += 1
            # Text chyby může obsahovat adresu příjemce, proto jen typ a kód.
            print(f"::warning::{kdo}: neodesláno ({type(e).__name__} "
                  f"{getattr(e, 'smtp_code', '')}), schránka {user}")
            if chyby >= 3:
                print("::error::Třetí chyba, končím.")
                return 1
            continue
        odeslano += 1
        print(f"{kdo}: odesláno přes {user}")
        if odeslano < zbyva:
            time.sleep(random.randint(int(a.delay * 0.7), int(a.delay * 1.3)))
    print(f"Hotovo, odesláno {odeslano}, chyb {chyby}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
