"""
Odešle všechny Gmail drafty - 1 za minutu.
Použití: venv/bin/python3 send_drafts.py
         venv/bin/python3 send_drafts.py --delay 30   # 30 sekund mezi emaily
         venv/bin/python3 send_drafts.py --dry-run    # jen vypíše, nic neposílá
"""
import argparse
from instituce import je_instituce, je_zahranicni
import base64
import os
import re
import random
import time
from datetime import datetime

import requests

from gmail_draft import get_gmail_service
from sheets import get_or_create_sheet, get_existing_emails, mark_email_sent
from config import (FI_SENDER_EMAIL, FR_SENDER_EMAIL, MARKET_HEADER, NEVER_CONTACT_EMAILS,
                    SE_SENDER_EMAIL, SK_SENDER_EMAIL)
from industries import market_of
from kampan import asistent_zapnut

DEMO_URL_RE = re.compile(r"https://strankyprovas\.github\.io/[A-Za-z0-9._~\-/]+")


def _walk_parts(payload):
    """Rekurzivně projde části zprávy a vrátí dekódovaný text."""
    texts = []
    data = payload.get("body", {}).get("data")
    if data:
        try:
            texts.append(base64.urlsafe_b64decode(data).decode("utf-8", "ignore"))
        except Exception:
            pass
    for part in payload.get("parts", []) or []:
        texts.extend(_walk_parts(part))
    return texts


VLASTNI_ADRESY = {
    "matyas.vrbaa@gmail.com",
    "strankyprovas@strankyprovas.cz",
    "matyas@strankyprovas.cz",
    "krystofholec@strankyprovas.cz",
    "info@strankyprevas.sk",
}


# Francouzská schránka je také vlastní adresa (nikdy na ni neposílat outreach).
VLASTNI_ADRESY.add(FR_SENDER_EMAIL.lower())
# Švédská schránka totéž.
VLASTNI_ADRESY.add(SE_SENDER_EMAIL.lower())
# Finská schránka totéž.
VLASTNI_ADRESY.add(FI_SENDER_EMAIL.lower())


def get_draft_demo_url(service, draft_id):
    """Vytáhne z těla draftu odkaz na demo (nebo None)."""
    try:
        draft = service.users().drafts().get(
            userId="me", id=draft_id, format="full").execute()
        body = "\n".join(_walk_parts(draft["message"].get("payload", {})))
        m = DEMO_URL_RE.search(body)
        return m.group(0).rstrip("/") + "/" if m else None
    except Exception:
        return None


def demo_is_live(url, tries=2):
    """True, pokud demo odpovídá 200 (aby mail neodkazoval na 404)."""
    for attempt in range(tries):
        try:
            r = requests.get(url, timeout=12, allow_redirects=True)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        if attempt + 1 < tries:
            time.sleep(3)
    return False


def list_all_drafts(service):
    drafts = []
    page_token = None
    while True:
        resp = service.users().drafts().list(userId="me", pageToken=page_token).execute()
        drafts.extend(resp.get("drafts", []))
        page_token = resp.get("nextPageToken")
        if not page_token:
            break
    return drafts


def get_draft_info(service, draft_id):
    draft = service.users().drafts().get(userId="me", id=draft_id, format="metadata").execute()
    headers = draft["message"].get("payload", {}).get("headers", [])
    info = {h["name"]: h["value"] for h in headers if h["name"] in ("To", "Subject")}
    return info.get("To", "?"), info.get("Subject", "?")


def get_draft_meta(service, draft_id):
    """Jako get_draft_info, navíc vrací hodnotu hlavičky X-SPV-Market ("" když chybí)."""
    draft = service.users().drafts().get(userId="me", id=draft_id, format="metadata").execute()
    headers = draft["message"].get("payload", {}).get("headers", [])
    info = {h["name"]: h["value"] for h in headers if h["name"] in ("To", "Subject")}
    trh = ""
    for h in headers:
        if h.get("name", "").lower() == MARKET_HEADER.lower():
            trh = (h.get("value") or "").strip().lower()
    return info.get("To", "?"), info.get("Subject", "?"), trh


# ── Slovensko ────────────────────────────────────────────────────────────────
# Slovenský draft se pozná podle hlavičky X-SPV-Market: sk (gmail_draft.py).
# Pojistky pro případ, že by hlavička cestou zmizela: slovenský předmět
# a odkaz na demo ve slovenském repu (…github.io/<něco>-sk/…). Stačí jeden
# signál — omyl směrem „slovenský mail přes českou schránku“ je horší než
# draft, který zůstane ležet.
_OUTREACH_PREDMETY_SK = ("pripravil som vám ukážku",)
_DEMO_SK_RE = re.compile(r"https://strankyprovas\.github\.io/([a-z0-9]+)-sk/")


# ── Francie ──────────────────────────────────────────────────────────────────
# Stejné tři signály jako u Slovenska: hlavička X-SPV-Market: fr, francouzský
# předmět („… – je vous ai préparé une maquette …“) a demo ve francouzském repu
# (…github.io/<něco>-fr/…). Francouzský draft jde VÝHRADNĚ přes francouzskou
# schránku a jen při FR_ENABLED=true; jinak zůstane ležet v konceptech.
_OUTREACH_PREDMETY_FR = ("je vous ai préparé une maquette",)
_DEMO_FR_RE = re.compile(r"https://strankyprovas\.github\.io/([a-z0-9]+)-fr/")


# ── Švédsko ──────────────────────────────────────────────────────────────────
# Stejné tři signály: hlavička X-SPV-Market: se, švédský předmět („… – jag har
# gjort ett förslag på …“) a demo ve švédském repu (…github.io/<něco>-se/…).
# Švédský draft jde VÝHRADNĚ přes švédskou schránku a jen při SE_ENABLED=true;
# jinak zůstane ležet v konceptech.
_OUTREACH_PREDMETY_SE = ("jag har gjort ett förslag på",)
_DEMO_SE_RE = re.compile(r"https://strankyprovas\.github\.io/([a-z0-9]+)-se/")


# ── Finsko ───────────────────────────────────────────────────────────────────
# Stejné tři signály: hlavička X-SPV-Market: fi, finský předmět („… – tein
# ehdotuksen …“) a demo ve finském repu (…github.io/<něco>-fi/…). Finský draft
# jde VÝHRADNĚ přes finskou schránku a jen při FI_ENABLED=true; jinak zůstane
# ležet v konceptech.
_OUTREACH_PREDMETY_FI = ("– tein ehdotuksen", "- tein ehdotuksen")
_DEMO_FI_RE = re.compile(r"https://strankyprovas\.github\.io/([a-z0-9]+)-fi/")


def urci_trh(hlavicka="", predmet="", demo_url=""):
    """Vrátí "sk", "fr", "se", "fi" nebo "cz" pro draft podle hlavičky, předmětu a odkazu na demo."""
    h = (hlavicka or "").strip().lower()
    if h == "sk":
        return "sk"
    if h == "fr":
        return "fr"
    if h == "se":
        return "se"
    if h == "fi":
        return "fi"
    p = (predmet or "").strip().lower()
    if any(k in p for k in _OUTREACH_PREDMETY_SK):
        return "sk"
    if any(k in p for k in _OUTREACH_PREDMETY_FR):
        return "fr"
    if any(k in p for k in _OUTREACH_PREDMETY_SE):
        return "se"
    if any(k in p for k in _OUTREACH_PREDMETY_FI):
        return "fi"
    if demo_url and _DEMO_SK_RE.search(demo_url):
        return "sk"
    if demo_url and _DEMO_FR_RE.search(demo_url):
        return "fr"
    if demo_url and _DEMO_SE_RE.search(demo_url):
        return "se"
    if demo_url and _DEMO_FI_RE.search(demo_url):
        return "fi"
    return "cz"


def odvetvi_z_dema(demo_url, market="sk"):
    """…github.io/psycholog-sk/slug/ → "psycholog_sk" (pro sloupec Odvětví);
    …github.io/elektrikar-fr/slug/ → "elektrikar_fr";
    …github.io/elektrikar-se/slug/ → "elektrikar_se";
    …github.io/elektrikar-fi/slug/ → "elektrikar_fi"."""
    m = _DEMO_FR_RE.search(demo_url or "")
    if m:
        return f"{m.group(1)}_fr"
    m = _DEMO_SE_RE.search(demo_url or "")
    if m:
        return f"{m.group(1)}_se"
    m = _DEMO_FI_RE.search(demo_url or "")
    if m:
        return f"{m.group(1)}_fi"
    m = _DEMO_SK_RE.search(demo_url or "")
    if m:
        return f"{m.group(1)}_sk"
    return {"fr": "neznamy_fr", "se": "neznamy_se", "fi": "neznamy_fi"}.get(market, "neznamy_sk")


def fi_zapnuto():
    """Finské odesílání je zapnuté jen s výslovným FI_ENABLED=true."""
    return os.environ.get("FI_ENABLED", "").strip().lower() == "true"


def _fi_user():
    return (os.environ.get("M365_FI_USER") or FI_SENDER_EMAIL).strip()


def _fi_account():
    """(user, heslo) finské schránky, nebo None.

    None, když FI_ENABLED není true nebo chybí heslo. Bez účtu se finské
    drafty NEPOSÍLAJÍ vůbec (zůstanou ležet) — nikdy nejdou přes Gmail, českou
    rotaci, slovenskou, francouzskou ani švédskou schránku.
    """
    if not fi_zapnuto():
        return None
    user = _fi_user()
    pwd = os.environ.get("M365_FI_PASSWORD") or ""
    return (user, pwd) if (user and pwd) else None


def se_zapnuto():
    """Švédské odesílání je zapnuté jen s výslovným SE_ENABLED=true."""
    return os.environ.get("SE_ENABLED", "").strip().lower() == "true"


def _se_user():
    return (os.environ.get("M365_SE_USER") or SE_SENDER_EMAIL).strip()


def _se_account():
    """(user, heslo) švédské schránky, nebo None.

    None, když SE_ENABLED není true nebo chybí heslo. Bez účtu se švédské
    drafty NEPOSÍLAJÍ vůbec (zůstanou ležet) — nikdy nejdou přes Gmail, českou
    rotaci, slovenskou ani francouzskou schránku.
    """
    if not se_zapnuto():
        return None
    user = _se_user()
    pwd = os.environ.get("M365_SE_PASSWORD") or ""
    return (user, pwd) if (user and pwd) else None


def fr_zapnuto():
    """Francouzské odesílání je zapnuté jen s výslovným FR_ENABLED=true."""
    return os.environ.get("FR_ENABLED", "").strip().lower() == "true"


def _fr_user():
    return (os.environ.get("M365_FR_USER") or FR_SENDER_EMAIL).strip()


def _fr_account():
    """(user, heslo) francouzské schránky, nebo None.

    None, když FR_ENABLED není true nebo chybí heslo. Bez účtu se francouzské
    drafty NEPOSÍLAJÍ vůbec (zůstanou ležet) — nikdy nejdou přes Gmail, českou
    rotaci ani slovenskou schránku.
    """
    if not fr_zapnuto():
        return None
    user = _fr_user()
    pwd = os.environ.get("M365_FR_PASSWORD") or ""
    return (user, pwd) if (user and pwd) else None


def _sk_user():
    return (os.environ.get("M365_SK_USER") or SK_SENDER_EMAIL).strip()


def _sk_account():
    """(user, heslo) slovenské schránky, nebo None, když heslo není nastavené.

    Bez hesla se slovenské drafty NEPOSÍLAJÍ vůbec (zůstanou ležet) — nikdy
    nejdou přes Gmail ani přes českou rotaci.
    """
    user = _sk_user()
    pwd = os.environ.get("M365_SK_PASSWORD") or ""
    return (user, pwd) if (user and pwd) else None


def _priprav_sk_zpravu(msg, user, reply_to=""):
    """Upraví zprávu ze slovenského draftu těsně před odesláním.

    From = slovenská schránka (draft vzniká s českou adresou, kterou Gmail
    zná), české Reply-To pryč (odpovědi mají jít na slovenskou schránku;
    jiná adresa jen když je výslovně v M365_SK_REPLY_TO) a interní hlavička
    trhu se příjemci neposílá.
    """
    for h in ("From", "Reply-To", MARKET_HEADER, "Sender", "Return-Path"):
        while msg[h] is not None:
            del msg[h]
    msg["From"] = _od_koho(user)
    if (reply_to or "").strip():
        msg["Reply-To"] = reply_to.strip()
    return msg


def _priprav_fr_zpravu(msg, user, reply_to=""):
    """Upraví zprávu z francouzského draftu těsně před odesláním.

    Stejně jako u Slovenska (From = francouzská schránka, české Reply-To pryč,
    interní hlavička pryč), navíc hlavička List-Unsubscribe: poštovní klient
    pak nabídne odhlášení jedním kliknutím (odejde mail „STOP“ na naši adresu).
    """
    msg = _priprav_sk_zpravu(msg, user, reply_to)
    while msg["List-Unsubscribe"] is not None:
        del msg["List-Unsubscribe"]
    msg["List-Unsubscribe"] = "<mailto:" + user + "?subject=STOP>"
    return msg


def _priprav_se_zpravu(msg, user, reply_to=""):
    """Upraví zprávu ze švédského draftu těsně před odesláním.

    Stejně jako u Francie: From = švédská schránka, české Reply-To pryč,
    interní hlavička pryč a List-Unsubscribe (odejde mail „STOPP“ na naši
    adresu — platná adresa pro odhlášení podle marknadsföringslagen 20 §).
    """
    msg = _priprav_sk_zpravu(msg, user, reply_to)
    while msg["List-Unsubscribe"] is not None:
        del msg["List-Unsubscribe"]
    msg["List-Unsubscribe"] = "<mailto:" + user + "?subject=STOPP>"
    return msg


def _priprav_fi_zpravu(msg, user, reply_to=""):
    """Upraví zprávu z finského draftu těsně před odesláním.

    Stejně jako u Francie a Švédska: From = finská schránka, české Reply-To
    pryč, interní hlavička pryč a List-Unsubscribe (odejde mail „LOPETA“ na
    naši adresu — snadné a bezplatné odhlášení podle zákona 917/2014, § 202).
    """
    msg = _priprav_sk_zpravu(msg, user, reply_to)
    while msg["List-Unsubscribe"] is not None:
        del msg["List-Unsubscribe"]
    msg["List-Unsubscribe"] = "<mailto:" + user + "?subject=LOPETA>"
    return msg


_MX_CACHE = {}


def domena_prijima_postu(email: str) -> bool:
    """Má doména příjemce MX záznam?

    Odraz od neexistující domény je nejrychlejší způsob, jak si pokazit
    pověst odesílatele — a ve frontě jich pár je (Kohn, ERPEKO, Webglobe).
    Jeden DNS dotaz navíc je proti tomu levný. Když se dotaz nepovede,
    vracíme True, ať kvůli výpadku DNS nezahodíme platný kontakt.
    Doplněno 5. 9. 2026.
    """
    domena = email.rsplit("@", 1)[-1].strip().lower()
    if not domena:
        return False
    if domena in _MX_CACHE:
        return _MX_CACHE[domena]
    try:
        import dns.resolver
        odpoved = dns.resolver.resolve(domena, "MX", lifetime=5)
        vysledek = len(odpoved) > 0
    except ImportError:
        vysledek = True
    except Exception as e:
        nazev = type(e).__name__
        # NXDOMAIN / NoAnswer = doména poštu nepřijímá, zbytek je výpadek
        vysledek = nazev not in ("NXDOMAIN", "NoAnswer", "NoNameservers")
    _MX_CACHE[domena] = vysledek
    return vysledek


_M365_ACCOUNTS = None
_M365_RR = 0
_M365_POCTY = {}  # kolik mailů odešlo z které schránky (kontrola warm-upu)


def _m365_accounts():
    """Seznam (user, heslo) odesílacích schránek pro rotaci.

    `M365_ACCOUNTS` = "user1:heslo1|user2:heslo2|..." (GitHub Secret).
    Bez něj se použije původní jediná schránka M365_SMTP_USER/PASS.

    Proč rotace: každá schránka má u Microsoftu vlastní reputaci i limity;
    rozložení objemu mezi víc adres drží doručitelnost a hlavní firemní
    schránku mimo riziko (26. 11. 2026, doména stranky-pro-vas.cz).
    """
    global _M365_ACCOUNTS
    if _M365_ACCOUNTS is None:
        ucty = []
        for kus in os.environ.get("M365_ACCOUNTS", "").split("|"):
            kus = kus.strip()
            if not kus:
                continue
            # "user:heslo" nebo "user:heslo:váha" (váha = kolikrát je schránka
            # v rotaci; nové schránky dostávají nižší váhu kvůli zahřívání).
            casti = kus.split(":")
            vaha = 1
            if len(casti) >= 3 and casti[-1].strip().isdigit():
                vaha = max(1, int(casti[-1].strip()))
                casti = casti[:-1]
            u = casti[0].strip()
            p = ":".join(casti[1:])
            if u and p:
                ucty.extend([(u, p)] * vaha)
        # Hlavní schránka (M365_SMTP_USER/PASS) je v rotaci vždy a s vyšší
        # váhou — má vybudovanou reputaci, nové adresy se teprve zahřívají.
        u = os.environ.get("M365_SMTP_USER")
        p = os.environ.get("M365_SMTP_PASS")
        if u and p and not any(x[0].lower() == u.lower() for x in ucty):
            try:
                vaha_hl = max(1, int(os.environ.get("M365_MAIN_WEIGHT", "4")))
            except ValueError:
                vaha_hl = 4
            ucty = [(u, p)] * vaha_hl + ucty
        # Slovenská schránka do české rotace nepatří, ani kdyby se do
        # M365_ACCOUNTS dostala omylem — česká pošta přes ni nesmí odejít.
        sk = _sk_user().lower()
        ucty = [x for x in ucty if x[0].lower() != sk]
        # Totéž francouzská schránka.
        fr = _fr_user().lower()
        ucty = [x for x in ucty if x[0].lower() != fr]
        # A švédská.
        se = _se_user().lower()
        ucty = [x for x in ucty if x[0].lower() != se]
        # A finská.
        fi = _fi_user().lower()
        ucty = [x for x in ucty if x[0].lower() != fi]
        _M365_ACCOUNTS = ucty
    return _M365_ACCOUNTS


_OUTREACH_PREDMETY = (
    "připravil jsem vám ukázku", "zákazníci vás hledají", "váš nový web je hotový",
    "odpovědi na e-maily připravené za vás", "připomínám – demo", "poslední zpráva – ukázku",
    # 4. 12. 2026: asistent jen pro ubytování a e-shopy (ai_email.ASSISTANT_SUBJECT_*).
    # Asistentské drafty nemají odkaz na demo (get_draft_demo_url vrátí None),
    # takže kontrolou „demo je živé" projdou rovnou; název podniku v předmětu
    # není, instituce se u nich posuzují jen podle adresy příjemce.
    "odpovědi na dotazy hostů připravené za vás",
    "odpovědi zákazníkům e-shopu připravené za vás",
)


def _je_outreach(predmet, market="cz"):
    """True jen pro strojové oslovovací maily (podle předmětu), ne pro ruční poštu."""
    p = (predmet or "").strip().lower()
    if p.startswith(("re:", "fwd:", "fw:")):
        return False
    if market == "sk":
        return any(k in p for k in _OUTREACH_PREDMETY_SK)
    if market == "fr":
        return any(k in p for k in _OUTREACH_PREDMETY_FR)
    if market == "se":
        return any(k in p for k in _OUTREACH_PREDMETY_SE)
    if market == "fi":
        return any(k in p for k in _OUTREACH_PREDMETY_FI)
    return any(k in p for k in _OUTREACH_PREDMETY)


_ASISTENT_PREDMETY = (
    "odpovědi na e-maily připravené za vás",
    "odpovědi na dotazy hostů připravené za vás",
    "odpovědi zákazníkům e-shopu připravené za vás",
)


def _je_asistent(predmet):
    """True jen pro strojový první mail kampaně asistent (celý předmět musí sedět)."""
    return (predmet or "").strip().lower() in _ASISTENT_PREDMETY


def _nazev_z_predmetu(predmet, market="cz"):
    """Z předmětu „Název podniku – připravil jsem vám ukázku webu" vytáhne název."""
    p = predmet or ""
    if market == "sk":
        for oddel in (" – pripravil", " - pripravil"):
            if oddel in p:
                return p.split(oddel)[0]
        return ""
    if market == "fr":
        for oddel in (" – je vous ai préparé", " - je vous ai préparé"):
            if oddel in p:
                return p.split(oddel)[0]
        return ""
    if market == "se":
        for oddel in (" – jag har gjort", " - jag har gjort"):
            if oddel in p:
                return p.split(oddel)[0]
        return ""
    if market == "fi":
        for oddel in (" – tein ehdotuksen", " - tein ehdotuksen"):
            if oddel in p:
                return p.split(oddel)[0]
        return ""
    for oddel in (" – připravil", " - připravil", "demo stránka pro ", "ukázku pro "):
        if oddel in p:
            return p.split(oddel)[0] if "připravil" in oddel else p.split(oddel)[1].split(" příští")[0]
    return ""


def _od_koho(user):
    """Hlavička From se jménem s diakritikou.

    Jméno se MUSÍ zakódovat zvlášť a adresa zůstat čitelná. Když se celý
    řetězec "Matyáš Vrba <adresa>" přiřadí jako prostý text, knihovna ho
    zakóduje vcelku i s adresou, Exchange pak From nerozpozná a odešle mail
    BEZ odesílatele — Gmail takový mail odmítá (550 5.7.1, 'From' header is
    missing). Stávalo se to od 26. 11. 2026 u všech mailů z nových schránek.
    """
    from email.utils import formataddr
    return formataddr(("Matyáš Vrba", user), charset="utf-8")


def _send_via_m365(service, draft_id):
    """Odešle Gmail draft přes M365 SMTP (smtp.office365.com) a draft smaže.

    Důvod: odesílání přes Gmail "send-as" matyas@strankyprovas.cz nemá
    zarovnané SPF/DKIM s doménou → maily padají do spamu (viz [SPAM] tag
    v odpovědi Penzionu Solaris, 20. 11. 2026). Přes M365 odchází mail
    přímo ze serverů Microsoftu pro naši doménu → autentizace sedí.

    Aktivuje se JEN když jsou nastavené env M365_SMTP_USER + M365_SMTP_PASS
    (GitHub Secrets). Bez nich jede původní Gmail cesta beze změny.
    Pozn.: odeslaný mail NEBUDE v Gmail "Odeslané" (kopie je v M365 Sent
    Items); evidence v Sheetu i detekce odpovědí (chodí na
    matyas@strankyprovas.cz s forwardem do Gmailu) fungují dál.
    """
    import base64 as _b64
    import smtplib
    from email import message_from_bytes
    global _M365_RR
    ucty = _m365_accounts()
    if not ucty:
        raise RuntimeError("Není nastavená žádná odesílací schránka (M365_ACCOUNTS ani M365_SMTP_USER).")
    user, pwd = ucty[_M365_RR % len(ucty)]
    _M365_RR += 1
    draft = service.users().drafts().get(
        userId="me", id=draft_id, format="raw").execute()
    raw = _b64.urlsafe_b64decode(draft["message"]["raw"])
    msg = message_from_bytes(raw)
    # From musí odpovídat autentizovanému účtu, jinak to office365 odmítne.
    if (msg.get("From") or "").lower().find(user.lower()) == -1:
        if msg["From"]:
            del msg["From"]
        msg["From"] = _od_koho(user)
    # Odpovědi sbíráme na hlavní adrese (odtud forward do Gmailu → detekce
    # odpovědí a follow-upy fungují i při odesílání z jiných domén).
    reply_to = os.environ.get("M365_REPLY_TO", "matyas@strankyprovas.cz")
    if reply_to and not msg.get("Reply-To"):
        msg["Reply-To"] = reply_to
    last_err = None
    for attempt in range(3):
        try:
            with smtplib.SMTP("smtp.office365.com", 587, timeout=60) as smtp:
                smtp.ehlo()
                smtp.starttls()
                smtp.ehlo()
                smtp.login(user, pwd)
                smtp.send_message(msg)
            _M365_POCTY[user] = _M365_POCTY.get(user, 0) + 1
            print(f"           ✉️  odesláno přes {user}")
            break
        except smtplib.SMTPAuthenticationError as e:
            # Vyřadit vadnou schránku a zkusit další (jedna rozbitá schránka
            # nesmí položit celou dávku).
            print(f"           ⚠️  {user}: autentizace selhala, vyřazuji ze rotace ({e})")
            zbyle = [u for u in _M365_ACCOUNTS if u[0] != user]
            if not zbyle:
                raise
            _M365_ACCOUNTS[:] = zbyle
            user, pwd = _M365_ACCOUNTS[_M365_RR % len(_M365_ACCOUNTS)]
            _M365_RR += 1
            if msg["From"]:
                del msg["From"]
            msg["From"] = _od_koho(user)
            last_err = e
            continue
        except Exception as e:
            last_err = e
            print(f"           ⏳ M365 SMTP chyba, pokus {attempt+1}/3: {e}")
            time.sleep(20 * (attempt + 1))
    else:
        raise last_err
    # Odesláno → draft smazat, ať ho příští dávka nepošle znovu.
    try:
        service.users().drafts().delete(userId="me", id=draft_id).execute()
    except Exception as e:
        print(f"           ⚠️  Draft se nepodařilo smazat po odeslání: {e}")


def _send_via_m365_sk(service, draft_id):
    """Odešle SLOVENSKÝ draft přes slovenskou schránku (M365 SMTP) a draft smaže.

    Záměrně oddělené od české cesty: žádná rotace, žádná náhrada jinou
    schránkou. Když heslo chybí nebo přihlášení selže, vyhodí výjimku a draft
    zůstane v Gmailu.
    """
    ucet = _sk_account()
    if not ucet:
        raise RuntimeError("Slovenská schránka není nastavená (chybí M365_SK_PASSWORD).")
    return _send_via_m365_solo(service, draft_id, ucet, _priprav_sk_zpravu,
                               os.environ.get("M365_SK_REPLY_TO", ""), "SK")


def _send_via_m365_fr(service, draft_id):
    """Odešle FRANCOUZSKÝ draft přes francouzskou schránku a draft smaže.

    Stejná pravidla jako u slovenské cesty. Bez FR_ENABLED=true nebo bez hesla
    vyhodí výjimku a draft zůstane v Gmailu.
    """
    ucet = _fr_account()
    if not ucet:
        raise RuntimeError("Francouzská schránka není zapnutá (FR_ENABLED / M365_FR_PASSWORD).")
    return _send_via_m365_solo(service, draft_id, ucet, _priprav_fr_zpravu,
                               os.environ.get("M365_FR_REPLY_TO", ""), "FR")


def _send_via_m365_se(service, draft_id):
    """Odešle ŠVÉDSKÝ draft přes švédskou schránku a draft smaže.

    Stejná pravidla jako u francouzské cesty. Bez SE_ENABLED=true nebo bez
    hesla vyhodí výjimku a draft zůstane v Gmailu.
    """
    ucet = _se_account()
    if not ucet:
        raise RuntimeError("Švédská schránka není zapnutá (SE_ENABLED / M365_SE_PASSWORD).")
    return _send_via_m365_solo(service, draft_id, ucet, _priprav_se_zpravu,
                               os.environ.get("M365_SE_REPLY_TO", ""), "SE")


def _send_via_m365_fi(service, draft_id):
    """Odešle FINSKÝ draft přes finskou schránku a draft smaže.

    Stejná pravidla jako u francouzské a švédské cesty. Bez FI_ENABLED=true
    nebo bez hesla vyhodí výjimku a draft zůstane v Gmailu.
    """
    ucet = _fi_account()
    if not ucet:
        raise RuntimeError("Finská schránka není zapnutá (FI_ENABLED / M365_FI_PASSWORD).")
    return _send_via_m365_solo(service, draft_id, ucet, _priprav_fi_zpravu,
                               os.environ.get("M365_FI_REPLY_TO", ""), "FI")


def _send_via_m365_solo(service, draft_id, ucet, priprav, reply_to, znacka):
    """Odešle draft přes JEDNU danou schránku (M365 SMTP) a draft smaže.

    Společné pro trhy s vlastní schránkou (Slovensko, Francie, Švédsko, Finsko). Žádná rotace,
    žádná náhrada jinou schránkou: když přihlášení selže, vyhodí výjimku
    a draft zůstane v Gmailu.
    """
    import base64 as _b64
    import smtplib
    from email import message_from_bytes
    user, pwd = ucet
    draft = service.users().drafts().get(
        userId="me", id=draft_id, format="raw").execute()
    raw = _b64.urlsafe_b64decode(draft["message"]["raw"])
    msg = priprav(message_from_bytes(raw), user, reply_to)
    last_err = None
    for attempt in range(3):
        try:
            with smtplib.SMTP("smtp.office365.com", 587, timeout=60) as smtp:
                smtp.ehlo()
                smtp.starttls()
                smtp.ehlo()
                smtp.login(user, pwd)
                smtp.send_message(msg)
            _M365_POCTY[user] = _M365_POCTY.get(user, 0) + 1
            print(f"           ✉️  odesláno přes {user} ({znacka})")
            break
        except smtplib.SMTPAuthenticationError:
            raise  # žádná jiná schránka se nezkouší
        except Exception as e:
            last_err = e
            print(f"           ⏳ M365 SMTP chyba ({znacka}), pokus {attempt+1}/3: {e}")
            time.sleep(20 * (attempt + 1))
    else:
        raise last_err
    try:
        service.users().drafts().delete(userId="me", id=draft_id).execute()
    except Exception as e:
        print(f"           ⚠️  Draft se nepodařilo smazat po odeslání: {e}")


def send_draft(service, draft_id, market="cz"):
    import re
    if market == "sk":
        # Slovenský draft: jen slovenská schránka, nikdy Gmail ani česká rotace.
        return _send_via_m365_sk(service, draft_id)
    if market == "fr":
        # Francouzský draft: jen francouzská schránka, nikdy Gmail ani jiná rotace.
        return _send_via_m365_fr(service, draft_id)
    if market == "se":
        # Švédský draft: jen švédská schránka, nikdy Gmail ani jiná rotace.
        return _send_via_m365_se(service, draft_id)
    if market == "fi":
        # Finský draft: jen finská schránka, nikdy Gmail ani jiná rotace.
        return _send_via_m365_fi(service, draft_id)
    if _m365_accounts():
        return _send_via_m365(service, draft_id)
    for attempt in range(10):
        try:
            service.users().drafts().send(userId="me", body={"id": draft_id}).execute()
            return
        except Exception as e:
            if "429" in str(e) or "rateLimitExceeded" in str(e):
                # Zjisti retry-after z chybové zprávy
                m = re.search(r'Retry after (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})', str(e))
                if m:
                    from datetime import datetime, timezone
                    retry_at = datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
                    wait = max(10, (retry_at - datetime.now(timezone.utc)).total_seconds() + 5)
                else:
                    wait = 60 * (attempt + 1)
                print(f"           ⏳ Rate limit – čekám {int(wait)}s (pokus {attempt+1}/10)...")
                time.sleep(wait)
            elif "404" in str(e) or "notFound" in str(e):
                print(f"           ⚠️  Draft nenalezen (smazán/změněn), přeskakuji.")
                return
            elif "400" in str(e) or "invalidArgument" in str(e):
                print(f"           ⚠️  Neplatný draft (chybí příjemce?), přeskakuji.")
                return
            else:
                raise


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--delay", type=int, default=60, help="Sekund mezi emaily (default: 60)")
    # Pevný takt vypadá strojově. Náhodné rozptýlení kolem --delay je levná
    # obrana; při --delay 90 se čeká 45–135 s. Doplněno 5. 9. 2026.
    parser.add_argument("--jitter", type=float, default=0.5,
                        help="Rozptyl prodlevy, 0 = pevná. 0.5 = ±50 %% kolem --delay")
    parser.add_argument("--skip-no-mx", action="store_true",
                        help="Přeskočit adresy, jejichž doména nemá MX záznam")
    # GitHub spouští cron sloty nespolehlivě (8. 9. 2026 vypadl celý den,
    # ranní sloty vypadávají běžně). Řešení: slotů je naplánováno víc, než
    # je potřeba, a skutečný denní objem hlídá tenhle strop — počítá se
    # z tabulky, takže platí napříč všemi běhy dne. 0 = vypnuto.
    parser.add_argument("--daily-cap", type=int, default=0,
                        help="Denní strop odeslaných napříč běhy (0 = bez stropu)")
    # Slovensko má vlastní strop (zahřívání nové schránky) a do českého se
    # nepočítá. 0 = slovenské drafty se neposílají vůbec.
    parser.add_argument("--sk-daily-cap", type=int,
                        default=int(os.environ.get("SK_DAILY_CAP") or 10),
                        help="Denní strop SLOVENSKÝCH mailů napříč běhy (default 10, 0 = neposílat)")
    # Francie totéž: vlastní strop (zahřívání nové schránky), do českého ani
    # slovenského se nepočítá. Platí jen při FR_ENABLED=true; jinak se
    # francouzské drafty neposílají vůbec, ať je strop jakýkoli.
    parser.add_argument("--fr-daily-cap", type=int,
                        default=int(os.environ.get("FR_DAILY_CAP") or 10),
                        help="Denní strop FRANCOUZSKÝCH mailů napříč běhy (default 10, 0 = neposílat)")
    # Švédsko totéž: vlastní strop, do ostatních se nepočítá. Platí jen při
    # SE_ENABLED=true; jinak se švédské drafty neposílají vůbec.
    parser.add_argument("--se-daily-cap", type=int,
                        default=int(os.environ.get("SE_DAILY_CAP") or 10),
                        help="Denní strop ŠVÉDSKÝCH mailů napříč běhy (default 10, 0 = neposílat)")
    # Finsko totéž: vlastní strop, do ostatních se nepočítá. Platí jen při
    # FI_ENABLED=true; jinak se finské drafty neposílají vůbec.
    parser.add_argument("--fi-daily-cap", type=int,
                        default=int(os.environ.get("FI_DAILY_CAP") or 10),
                        help="Denní strop FINSKÝCH mailů napříč běhy (default 10, 0 = neposílat)")
    parser.add_argument("--dry-run", action="store_true", help="Jen vypíše drafty, nic neposílá")
    parser.add_argument("--limit", type=int, default=0,
                        help="Max. počet odeslaných e-mailů za běh (0 = bez omezení)")
    args = parser.parse_args()

    service = get_gmail_service()
    drafts = list_all_drafts(service)

    if not drafts:
        print("Žádné drafty k odeslání.")
        return

    # Načti již oslovené emaily ze Sheetu
    print("📊 Načítám již oslovené kontakty ze Sheetu...")
    sheet = get_or_create_sheet()
    already_sent = set()
    sent_today = 0      # jen ČESKÉ řádky (slovenské mají vlastní strop)
    sk_sent_today = 0   # řádky, jejichž Odvětví končí na _sk
    fr_sent_today = 0   # řádky, jejichž Odvětví končí na _fr
    se_sent_today = 0   # řádky, jejichž Odvětví končí na _se
    fi_sent_today = 0   # řádky, jejichž Odvětví končí na _fi
    try:
        all_values = sheet.get_all_values()
        if len(all_values) > 1:
            header = all_values[0]
            email_col = header.index("Email") if "Email" in header else 3
            stav_col = header.index("Stav") if "Stav" in header else 10
            datum_col = header.index("Datum emailu") if "Datum emailu" in header else 9
            odv_col = header.index("Odvětví") if "Odvětví" in header else 19
            dnes = datetime.now().strftime("%d.%m.%Y")
            for row in all_values[1:]:
                email_val = row[email_col].lower().strip() if len(row) > email_col else ""
                stav_val = row[stav_col].strip() if len(row) > stav_col else ""
                if email_val and stav_val == "osloveno":
                    already_sent.add(email_val)
                    datum_val = row[datum_col].strip() if len(row) > datum_col else ""
                    if datum_val.startswith(dnes):
                        odv_val = row[odv_col].strip() if len(row) > odv_col else ""
                        if market_of(odv_val) == "sk":
                            sk_sent_today += 1
                        elif market_of(odv_val) == "fr":
                            fr_sent_today += 1
                        elif market_of(odv_val) == "se":
                            se_sent_today += 1
                        elif market_of(odv_val) == "fi":
                            fi_sent_today += 1
                        else:
                            sent_today += 1
    except Exception as e:
        print(f"   ⚠️  Nepodařilo se načíst Sheet: {e}")
    print(f"   Již osloveno: {len(already_sent)} kontaktů, z toho dnes: {sent_today}\n")

    # ── Slovensko: vlastní účet a vlastní strop ──
    sk_ucet = _sk_account()
    sk_zbyva = max(0, args.sk_daily_cap - sk_sent_today)
    sk_vypnuto = ""     # důvod, proč se v tomto běhu slovenské drafty už neposílají
    sk_sent = 0
    sk_ponechano = 0
    if sk_ucet or sk_sent_today:
        print(f"🇸🇰 Slovensko: dnes odesláno {sk_sent_today}, strop {args.sk_daily_cap}, "
              f"zbývá {sk_zbyva}" + ("" if sk_ucet else " (heslo schránky není nastavené)") + "\n")

    def sk_mozne():
        return bool(sk_ucet) and not sk_vypnuto and sk_zbyva > 0

    def sk_proc_ne():
        if not sk_ucet:
            return "chybí M365_SK_PASSWORD"
        if sk_vypnuto:
            return sk_vypnuto
        if sk_zbyva <= 0:
            return f"slovenský denní strop {args.sk_daily_cap} vyčerpán"
        return ""

    # ── Francie: vlastní účet a vlastní strop (jen při FR_ENABLED=true) ──
    fr_ucet = _fr_account()
    fr_zbyva = max(0, args.fr_daily_cap - fr_sent_today)
    fr_vypnuto = ""     # důvod, proč se v tomto běhu francouzské drafty už neposílají
    fr_sent = 0
    fr_ponechano = 0
    if fr_ucet or fr_sent_today:
        print(f"🇫🇷 Francie: dnes odesláno {fr_sent_today}, strop {args.fr_daily_cap}, "
              f"zbývá {fr_zbyva}" + ("" if fr_ucet else " (schránka není zapnutá)") + "\n")

    def fr_mozne():
        return bool(fr_ucet) and not fr_vypnuto and fr_zbyva > 0

    def fr_proc_ne():
        if not fr_zapnuto():
            return "FR_ENABLED není true"
        if not fr_ucet:
            return "chybí M365_FR_PASSWORD"
        if fr_vypnuto:
            return fr_vypnuto
        if fr_zbyva <= 0:
            return f"francouzský denní strop {args.fr_daily_cap} vyčerpán"
        return ""

    # ── Švédsko: vlastní účet a vlastní strop (jen při SE_ENABLED=true) ──
    se_ucet = _se_account()
    se_zbyva = max(0, args.se_daily_cap - se_sent_today)
    se_vypnuto = ""     # důvod, proč se v tomto běhu švédské drafty už neposílají
    se_sent = 0
    se_ponechano = 0
    if se_ucet or se_sent_today:
        print(f"🇸🇪 Švédsko: dnes odesláno {se_sent_today}, strop {args.se_daily_cap}, "
              f"zbývá {se_zbyva}" + ("" if se_ucet else " (schránka není zapnutá)") + "\n")

    def se_mozne():
        return bool(se_ucet) and not se_vypnuto and se_zbyva > 0

    def se_proc_ne():
        if not se_zapnuto():
            return "SE_ENABLED není true"
        if not se_ucet:
            return "chybí M365_SE_PASSWORD"
        if se_vypnuto:
            return se_vypnuto
        if se_zbyva <= 0:
            return f"švédský denní strop {args.se_daily_cap} vyčerpán"
        return ""

    # ── Finsko: vlastní účet a vlastní strop (jen při FI_ENABLED=true) ──
    fi_ucet = _fi_account()
    fi_zbyva = max(0, args.fi_daily_cap - fi_sent_today)
    fi_vypnuto = ""     # důvod, proč se v tomto běhu finské drafty už neposílají
    fi_sent = 0
    fi_ponechano = 0
    if fi_ucet or fi_sent_today:
        print(f"🇫🇮 Finsko: dnes odesláno {fi_sent_today}, strop {args.fi_daily_cap}, "
              f"zbývá {fi_zbyva}" + ("" if fi_ucet else " (schránka není zapnutá)") + "\n")

    def fi_mozne():
        return bool(fi_ucet) and not fi_vypnuto and fi_zbyva > 0

    def fi_proc_ne():
        if not fi_zapnuto():
            return "FI_ENABLED není true"
        if not fi_ucet:
            return "chybí M365_FI_PASSWORD"
        if fi_vypnuto:
            return fi_vypnuto
        if fi_zbyva <= 0:
            return f"finský denní strop {args.fi_daily_cap} vyčerpán"
        return ""

    def cizi_mozne():
        """Smí se v tomto běhu ještě poslat aspoň jeden slovenský, francouzský, švédský nebo finský draft?"""
        return sk_mozne() or fr_mozne() or se_mozne() or fi_mozne()

    _odhlaseni = {e.lower() for e in NEVER_CONTACT_EMAILS}

    # Český strop/limit vyčerpán, ale slovenské (francouzské) drafty se ještě
    # smí posílat: české drafty se pak jen přeskakují (nic se s nimi neděje).
    cz_stop = False
    if args.daily_cap > 0:
        zbyva = args.daily_cap - sent_today
        if zbyva <= 0:
            print(f"🧢 Denní strop {args.daily_cap} už je vyčerpán ({sent_today} dnes), končím.")
            if not cizi_mozne():
                return
            print("   (pokračuji jen kvůli slovenským, francouzským, švédským a finským draftům)")
            cz_stop = True
        elif not args.limit or args.limit > zbyva:
            print(f"🧢 Denní strop: do {args.daily_cap} zbývá {zbyva}, snižuji limit běhu.")
            args.limit = zbyva

    print(f"Nalezeno {len(drafts)} draftů. {'(DRY RUN)' if args.dry_run else f'Odesílám 1 za {args.delay}s.'}\n")

    # Stálé výjimky – podniky které již mají web od StránkyProVás
    EXCLUDED_KEYWORDS = ["piava", "padthai", "pad thai", "bratrs", "sekvent"]
    EXCLUDED_EMAILS = {
        "sekvent.d@seznam.cz",
        "kavarna@duocoffee.cz",
        "restaurantkatak@gmail.com",
        "kadernictvi.zohan@gmail.com",
        "axonlife1@gmail.com",
        "principal@zapletalove.cz",
        "sylviarampova@gmail.com",
        "auto-cont@volny.cz",
        "radekzraly@tiscali.cz",
        "jakoubkovapetra@gmail.com",
        "chef.yuzusushi@gmail.com",
        "hieucon.cz@gmail.com",
        "lennytalianova@gmail.com",
        "info@labellezza.cz",
        "libuse.prochazkova@pojdtedal.cz",
        "lucie.vrtisova@vinnykost.cz",
        "ales.buran@gmail.com",
        "buran@klenoty-buran.cz",
        "ndprostejov@gmail.com",
        "yvet.rohrich@gmail.com",
        "hovtvacake@gmail.com",
        "kubesova@masazecb.cz",
        "rezervace@muslov.cz",
        "mauritz.stozec@mybox.cz",
        "kentorirestaurace25@gmail.com",
        "mmoravek00@volny.cz",
        "info@studiozeny.cz",
        "santiagoarteagajesus@gmail.com",
        "holicstvi.mischell@gmail.com",
        "info@cafisco.eu",
        "ln.novacek@gmail.com",
        "hello@pizzabolka.cz",
        "info@terapiepolacek.cz",
        "marta.csontosova@mojegenerace.cz",
        "lukydv1114@gmail.com",
        "karolina.zohova@gmail.com",
        "petrajurakova@centrum.cz",
        "legierskym@gmail.com",
        "horackova-kristyna@seznam.cz",
        "autovit@autovit.cz",
        # Nechce být oslovována – vlastní web má, automat ho nerozpoznal (20. 8. 2026)
        "z.souckova.pca@gmail.com",
    }

    sent_this_run = set()  # deduplikace v rámci tohoto běhu
    sent_count = 0
    skipped_count = 0

    nezapsano_v_rade = 0
    for i, draft in enumerate(drafts, 1):
        draft_id = draft["id"]
        try:
            to, subject, _trh_hl = get_draft_meta(service, draft_id)
        except Exception:
            continue
        market = urci_trh(_trh_hl, subject)

        to_email = to.lower().strip()
        ts = datetime.now().strftime("%H:%M:%S")

        if market == "sk":
            # Slovenský draft, který teď poslat nejde (chybí heslo, strop,
            # předchozí chyba): NECHAT BÝT. Nemazat, neposílat jinudy.
            _proc = sk_proc_ne()
            if _proc:
                print(f"[{ts}] [{i}/{len(drafts)}] ⏸️  SK draft ponechán ({_proc}) → {to}")
                sk_ponechano += 1
                skipped_count += 1
                continue
        elif market == "fr":
            # Francouzský draft stejně: když poslat nejde (FR_ENABLED vypnuté,
            # chybí heslo, strop, předchozí chyba), NECHAT BÝT.
            _proc = fr_proc_ne()
            if _proc:
                print(f"[{ts}] [{i}/{len(drafts)}] ⏸️  FR draft ponechán ({_proc}) → {to}")
                fr_ponechano += 1
                skipped_count += 1
                continue
            # Kdo se odhlásil (ručně zapsaný v config.NEVER_CONTACT_EMAILS),
            # nesmí dostat nic — draft se rovnou maže.
            if to_email in _odhlaseni:
                print(f"[{ts}] [{i}/{len(drafts)}] 🚫 Odhlášený kontakt — mažu FR draft → {to}")
                if not args.dry_run:
                    try:
                        service.users().drafts().delete(userId="me", id=draft_id).execute()
                    except Exception as e:
                        print(f"           ⚠️  Smazání selhalo: {e}")
                skipped_count += 1
                continue
        elif market == "se":
            # Švédský draft stejně: když poslat nejde (SE_ENABLED vypnuté,
            # chybí heslo, strop, předchozí chyba), NECHAT BÝT.
            _proc = se_proc_ne()
            if _proc:
                print(f"[{ts}] [{i}/{len(drafts)}] ⏸️  SE draft ponechán ({_proc}) → {to}")
                se_ponechano += 1
                skipped_count += 1
                continue
            # Kdo se odhlásil („STOPP“, ručně zapsaný v config.NEVER_CONTACT_EMAILS),
            # nesmí dostat nic — draft se rovnou maže.
            if to_email in _odhlaseni:
                print(f"[{ts}] [{i}/{len(drafts)}] 🚫 Odhlášený kontakt — mažu SE draft → {to}")
                if not args.dry_run:
                    try:
                        service.users().drafts().delete(userId="me", id=draft_id).execute()
                    except Exception as e:
                        print(f"           ⚠️  Smazání selhalo: {e}")
                skipped_count += 1
                continue
        elif market == "fi":
            # Finský draft stejně: když poslat nejde (FI_ENABLED vypnuté,
            # chybí heslo, strop, předchozí chyba), NECHAT BÝT.
            _proc = fi_proc_ne()
            if _proc:
                print(f"[{ts}] [{i}/{len(drafts)}] ⏸️  FI draft ponechán ({_proc}) → {to}")
                fi_ponechano += 1
                skipped_count += 1
                continue
            # Kdo se odhlásil („LOPETA“, ručně zapsaný v config.NEVER_CONTACT_EMAILS),
            # nesmí dostat nic — draft se rovnou maže.
            if to_email in _odhlaseni:
                print(f"[{ts}] [{i}/{len(drafts)}] 🚫 Odhlášený kontakt — mažu FI draft → {to}")
                if not args.dry_run:
                    try:
                        service.users().drafts().delete(userId="me", id=draft_id).execute()
                    except Exception as e:
                        print(f"           ⚠️  Smazání selhalo: {e}")
                skipped_count += 1
                continue
        elif cz_stop:
            continue

        # Vlastní adresy nikdy neoslovovat. Testovací a ručně psané drafty
        # (např. z ověřování odesílatele) jinak sender pošle jako outreach –
        # kontrola dema je nezachytí, protože demo URL vůbec nemají.
        if to_email in VLASTNI_ADRESY:
            print(f"[{ts}] [{i}/{len(drafts)}] 🚫 Vlastní adresa, nikdy neodesílat → {to}")
            skipped_count += 1
            continue

        # Instituce (školy, nemocnice, úřady) neoslovujeme. Platí JEN pro strojově
        # vyrobené oslovovací drafty — ruční poštu (odpovědi klientům) to nesmí
        # zastavit. Draft se rovnou maže, jinak by ucpával frontu.
        if market == "cz" and _je_asistent(subject) and not asistent_zapnut():
            print(f"[{ts}] [{i}/{len(drafts)}] 🗑️  Kampaň asistent je vypnutá — mažu draft → {to}")
            if not args.dry_run:
                try:
                    service.users().drafts().delete(userId="me", id=draft_id).execute()
                except Exception as e:
                    print(f"           ⚠️  Smazání selhalo: {e}")
            skipped_count += 1
            continue

        if _je_outreach(subject, market):
            _duvod_inst = je_instituce(_nazev_z_predmetu(subject, market), to_email, market=market)
            if _duvod_inst:
                print(f"[{ts}] [{i}/{len(drafts)}] 🏛️  Instituce, neoslovujeme ({_duvod_inst}) — mažu draft → {to}")
                if not args.dry_run:
                    try:
                        service.users().drafts().delete(userId="me", id=draft_id).execute()
                    except Exception as e:
                        print(f"           ⚠️  Smazání selhalo: {e}")
                skipped_count += 1
                continue
            _zahr = je_zahranicni(to_email, market=market)
            if _zahr:
                print(f"[{ts}] [{i}/{len(drafts)}] 🌍 Zahraniční doména ({_zahr}) — mažu draft")
                if not args.dry_run:
                    try:
                        service.users().drafts().delete(userId="me", id=draft_id).execute()
                    except Exception as e:
                        print(f"           ⚠️  Smazání selhalo: {e}")
                skipped_count += 1
                continue

        # Přeskoč chráněné podniky (již mají web od nás)
        if to_email in EXCLUDED_EMAILS or any(kw in to_email for kw in EXCLUDED_KEYWORDS):
            print(f"[{ts}] [{i}/{len(drafts)}] 🚫 Vyloučeno (náš klient) → {to}")
            skipped_count += 1
            continue

        # Přeskoč pokud již osloveno nebo duplicitní v tomto běhu
        if to_email in already_sent:
            # 24. 11. 2026: draft na už osloveného = mrtvý → smazat, ať
            # neucpává frontu (bývalo jich 54). ⚠️ Ale až po 2 dnech —
            # Matyáš si občas píše ruční drafty kontaktům se stavem
            # "osloveno" a maže je z Gmailu sám; nesmíme mu je sebrat.
            try:
                meta = service.users().drafts().get(
                    userId="me", id=draft_id, format="minimal").execute()
                age_days = (time.time() - int(meta["message"]["internalDate"]) / 1000) / 86400
            except Exception:
                age_days = 0
            if age_days > 2:
                print(f"[{ts}] [{i}/{len(drafts)}] 🗑️  Duplicitní draft (již osloveno, {age_days:.0f} d) — mažu → {to}")
                try:
                    service.users().drafts().delete(userId="me", id=draft_id).execute()
                except Exception as e:
                    print(f"           ⚠️  Smazání selhalo: {e}")
            else:
                print(f"[{ts}] [{i}/{len(drafts)}] ⏭️  Přeskočeno (již osloveno) → {to}")
            skipped_count += 1
            continue
        if to_email in sent_this_run:
            print(f"[{ts}] [{i}/{len(drafts)}] ⏭️  Přeskočeno (duplicitní email v draftech) → {to}")
            skipped_count += 1
            continue

        # ⚠️ Neodesílat, dokud demo není živé – jinak příjemce klikne na 404.
        # (GitHub Pages build zaostává za pushem; draft zůstane a pošle se příště.)
        demo_url = get_draft_demo_url(service, draft_id)
        if market != "sk" and urci_trh("", "", demo_url or "") == "sk":
            # Hlavička i předmět chybí, ale demo je ze slovenského repa →
            # zacházet jako se slovenským draftem (nikdy přes českou schránku).
            market = "sk"
            _proc = sk_proc_ne()
            if _proc:
                print(f"[{ts}] [{i}/{len(drafts)}] ⏸️  SK draft ponechán ({_proc}) → {to}")
                sk_ponechano += 1
                skipped_count += 1
                continue
        if market == "cz" and urci_trh("", "", demo_url or "") == "fr":
            # Totéž pro demo z francouzského repa: nikdy přes českou schránku.
            market = "fr"
            _proc = fr_proc_ne() or ("kontakt je odhlášený" if to_email in _odhlaseni else "")
            if _proc:
                print(f"[{ts}] [{i}/{len(drafts)}] ⏸️  FR draft ponechán ({_proc}) → {to}")
                fr_ponechano += 1
                skipped_count += 1
                continue
        if market == "cz" and urci_trh("", "", demo_url or "") == "se":
            # Totéž pro demo ze švédského repa: nikdy přes českou schránku.
            market = "se"
            _proc = se_proc_ne() or ("kontakt je odhlášený" if to_email in _odhlaseni else "")
            if _proc:
                print(f"[{ts}] [{i}/{len(drafts)}] ⏸️  SE draft ponechán ({_proc}) → {to}")
                se_ponechano += 1
                skipped_count += 1
                continue
        if market == "cz" and urci_trh("", "", demo_url or "") == "fi":
            # Totéž pro demo z finského repa: nikdy přes českou schránku.
            market = "fi"
            _proc = fi_proc_ne() or ("kontakt je odhlášený" if to_email in _odhlaseni else "")
            if _proc:
                print(f"[{ts}] [{i}/{len(drafts)}] ⏸️  FI draft ponechán ({_proc}) → {to}")
                fi_ponechano += 1
                skipped_count += 1
                continue
        if demo_url and not demo_is_live(demo_url):
            # 24. 11. 2026: samočistka sirotků. Když je draft starší než 3 dny
            # a demo pořád 404, demo už NIKDY nevznikne (soubory se ztratily
            # při killnutém běhu pipeline — v repu vůbec nejsou). Takové drafty
            # ucpávaly frontu donekonečna (~72 ks skipováno v každé dávce).
            try:
                meta = service.users().drafts().get(
                    userId="me", id=draft_id, format="minimal").execute()
                age_days = (time.time() - int(meta["message"]["internalDate"]) / 1000) / 86400
            except Exception:
                age_days = 0
            if age_days > 3:
                print(f"[{ts}] [{i}/{len(drafts)}] 🗑️  Sirotek (demo 404 už {age_days:.0f} dní) — mažu draft → {to} | {demo_url}")
                try:
                    service.users().drafts().delete(userId="me", id=draft_id).execute()
                except Exception as e:
                    print(f"           ⚠️  Smazání selhalo: {e}")
                skipped_count += 1
                continue
            print(f"[{ts}] [{i}/{len(drafts)}] ⏳ Demo ještě nenaběhlo (404) → {to} | {demo_url}")
            skipped_count += 1
            continue

        if args.skip_no_mx and not domena_prijima_postu(to_email):
            try:
                meta = service.users().drafts().get(
                    userId="me", id=draft_id, format="minimal").execute()
                age_days = (time.time() - int(meta["message"]["internalDate"]) / 1000) / 86400
            except Exception:
                age_days = 0
            if age_days > 3:
                print(f"[{ts}] [{i}/{len(drafts)}] 🗑️  Bez MX už {age_days:.0f} dní — mažu draft → {to}")
                try:
                    service.users().drafts().delete(userId="me", id=draft_id).execute()
                except Exception as e:
                    print(f"           ⚠️  Smazání selhalo: {e}")
            else:
                print(f"[{ts}] [{i}/{len(drafts)}] ✗ Doména nepřijímá poštu (bez MX) → {to}")
            skipped_count += 1
            continue

        _zn = {"sk": " [SK]", "fr": " [FR]", "se": " [SE]", "fi": " [FI]"}.get(market, "")
        if args.dry_run:
            print(f"[{ts}] [{i}/{len(drafts)}] {to} | {subject}" + _zn)
        else:
            print(f"[{ts}] [{i}/{len(drafts)}] Odesílám → {to} | {subject}" + _zn)
            if market == "fr":
                try:
                    send_draft(service, draft_id, market="fr")
                except Exception as e:
                    # Francouzská chyba nesmí shodit českou ani slovenskou dávku.
                    print(f"           ⚠️  FR odeslání selhalo ({type(e).__name__}: {e}) — "
                          f"francouzské drafty v tomto běhu dál neposílám.")
                    fr_vypnuto = "předchozí chyba odeslání"
                    skipped_count += 1
                    if cz_stop and not cizi_mozne():
                        break
                    continue
                fr_sent += 1
                fr_zbyva -= 1
            elif market == "se":
                try:
                    send_draft(service, draft_id, market="se")
                except Exception as e:
                    # Švédská chyba nesmí shodit ostatní dávky. Draft zůstává.
                    print(f"           ⚠️  SE odeslání selhalo ({type(e).__name__}: {e}) — "
                          f"švédské drafty v tomto běhu dál neposílám.")
                    se_vypnuto = "předchozí chyba odeslání"
                    skipped_count += 1
                    if cz_stop and not cizi_mozne():
                        break
                    continue
                se_sent += 1
                se_zbyva -= 1
            elif market == "fi":
                try:
                    send_draft(service, draft_id, market="fi")
                except Exception as e:
                    # Finská chyba nesmí shodit ostatní dávky. Draft zůstává.
                    print(f"           ⚠️  FI odeslání selhalo ({type(e).__name__}: {e}) — "
                          f"finské drafty v tomto běhu dál neposílám.")
                    fi_vypnuto = "předchozí chyba odeslání"
                    skipped_count += 1
                    if cz_stop and not cizi_mozne():
                        break
                    continue
                fi_sent += 1
                fi_zbyva -= 1
            elif market == "sk":
                try:
                    send_draft(service, draft_id, market="sk")
                except Exception as e:
                    # Slovenská chyba nesmí shodit českou dávku. Draft zůstává.
                    print(f"           ⚠️  SK odeslání selhalo ({type(e).__name__}: {e}) — "
                          f"slovenské drafty v tomto běhu dál neposílám.")
                    sk_vypnuto = "předchozí chyba odeslání"
                    skipped_count += 1
                    if cz_stop and not cizi_mozne():
                        break
                    continue
                sk_sent += 1
                sk_zbyva -= 1
            else:
                send_draft(service, draft_id)
                sent_count += 1
            sent_this_run.add(to_email)
            # Označ jako osloveno v Sheetu
            try:
                _odv = {}
                if market == "sk":
                    _odv = {"odvetvi": odvetvi_z_dema(demo_url)}
                elif market == "fr":
                    _odv = {"odvetvi": odvetvi_z_dema(demo_url, "fr")}
                elif market == "se":
                    _odv = {"odvetvi": odvetvi_z_dema(demo_url, "se")}
                elif market == "fi":
                    _odv = {"odvetvi": odvetvi_z_dema(demo_url, "fi")}
                if mark_email_sent(sheet, to, **_odv):
                    nezapsano_v_rade = 0
                else:
                    nezapsano_v_rade += 1
                    if nezapsano_v_rade >= 3:
                        # Radši přestat odesílat, než rozeslat dávku kontaktů,
                        # které v databázi nezůstanou zaznamenané.
                        print(f"::error::Sheet {nezapsano_v_rade}x po sobě nepřijal "
                              f"zápis stavu – zastavuji odesílání, ať nevznikají "
                              f"neevidované oslovené kontakty.", flush=True)
                        break
            except Exception as e:
                print(f"           ⚠️  Sheet update selhal: {e}")
            print(f"           ✓ Odesláno")

            if market == "cz" and args.limit and sent_count >= args.limit:
                print(f"\n📭 Dosažen limit {args.limit} e-mailů pro tento běh, končím.")
                if not cizi_mozne():
                    break
                print("   (pokračuji jen kvůli slovenským, francouzským, švédským a finským draftům)")
                cz_stop = True
            if cz_stop and not cizi_mozne():
                break

            if i < len(drafts):
                if args.jitter > 0:
                    dolni = max(15, int(args.delay * (1 - args.jitter)))
                    horni = int(args.delay * (1 + args.jitter))
                    pauza = random.randint(dolni, horni)
                else:
                    pauza = args.delay
                print(f"           Čekám {pauza}s...")
                time.sleep(pauza)

    print(f"\nHotovo! {'(dry run)' if args.dry_run else f'Odesláno {sent_count}, přeskočeno {skipped_count}.'}")
    if sk_sent or sk_ponechano:
        print(f"Slovensko: odesláno {sk_sent}, ponecháno v konceptech {sk_ponechano}.")
    if fr_sent or fr_ponechano:
        print(f"Francie: odesláno {fr_sent}, ponecháno v konceptech {fr_ponechano}.")
    if se_sent or se_ponechano:
        print(f"Švédsko: odesláno {se_sent}, ponecháno v konceptech {se_ponechano}.")
    if fi_sent or fi_ponechano:
        print(f"Finsko: odesláno {fi_sent}, ponecháno v konceptech {fi_ponechano}.")
    if _M365_POCTY:
        print("Rozdělení podle schránek (warm-up):")
        for adresa, pocet in sorted(_M365_POCTY.items(), key=lambda x: -x[1]):
            print(f"   {adresa}: {pocet}")


if __name__ == "__main__":
    main()
