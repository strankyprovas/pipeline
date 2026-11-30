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
}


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
        _M365_ACCOUNTS = ucty
    return _M365_ACCOUNTS


_OUTREACH_PREDMETY = (
    "připravil jsem vám ukázku", "zákazníci vás hledají", "váš nový web je hotový",
    "odpovědi na e-maily připravené za vás", "připomínám – demo", "poslední zpráva – ukázku",
)


def _je_outreach(predmet):
    """True jen pro strojové oslovovací maily (podle předmětu), ne pro ruční poštu."""
    p = (predmet or "").strip().lower()
    if p.startswith(("re:", "fwd:", "fw:")):
        return False
    return any(k in p for k in _OUTREACH_PREDMETY)


def _nazev_z_predmetu(predmet):
    """Z předmětu „Název podniku – připravil jsem vám ukázku webu" vytáhne název."""
    p = predmet or ""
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


def send_draft(service, draft_id):
    import re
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
    sent_today = 0
    try:
        all_values = sheet.get_all_values()
        if len(all_values) > 1:
            header = all_values[0]
            email_col = header.index("Email") if "Email" in header else 3
            stav_col = header.index("Stav") if "Stav" in header else 10
            datum_col = header.index("Datum emailu") if "Datum emailu" in header else 9
            dnes = datetime.now().strftime("%d.%m.%Y")
            for row in all_values[1:]:
                email_val = row[email_col].lower().strip() if len(row) > email_col else ""
                stav_val = row[stav_col].strip() if len(row) > stav_col else ""
                if email_val and stav_val == "osloveno":
                    already_sent.add(email_val)
                    datum_val = row[datum_col].strip() if len(row) > datum_col else ""
                    if datum_val.startswith(dnes):
                        sent_today += 1
    except Exception as e:
        print(f"   ⚠️  Nepodařilo se načíst Sheet: {e}")
    print(f"   Již osloveno: {len(already_sent)} kontaktů, z toho dnes: {sent_today}\n")

    if args.daily_cap > 0:
        zbyva = args.daily_cap - sent_today
        if zbyva <= 0:
            print(f"🧢 Denní strop {args.daily_cap} už je vyčerpán ({sent_today} dnes), končím.")
            return
        if not args.limit or args.limit > zbyva:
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
            to, subject = get_draft_info(service, draft_id)
        except Exception:
            continue

        to_email = to.lower().strip()
        ts = datetime.now().strftime("%H:%M:%S")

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
        if _je_outreach(subject):
            _duvod_inst = je_instituce(_nazev_z_predmetu(subject), to_email)
            if _duvod_inst:
                print(f"[{ts}] [{i}/{len(drafts)}] 🏛️  Instituce, neoslovujeme ({_duvod_inst}) — mažu draft → {to}")
                if not args.dry_run:
                    try:
                        service.users().drafts().delete(userId="me", id=draft_id).execute()
                    except Exception as e:
                        print(f"           ⚠️  Smazání selhalo: {e}")
                skipped_count += 1
                continue
            _zahr = je_zahranicni(to_email)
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

        if args.dry_run:
            print(f"[{ts}] [{i}/{len(drafts)}] {to} | {subject}")
        else:
            print(f"[{ts}] [{i}/{len(drafts)}] Odesílám → {to} | {subject}")
            send_draft(service, draft_id)
            sent_this_run.add(to_email)
            sent_count += 1
            # Označ jako osloveno v Sheetu
            try:
                if mark_email_sent(sheet, to):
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

            if args.limit and sent_count >= args.limit:
                print(f"\n📭 Dosažen limit {args.limit} e-mailů pro tento běh, končím.")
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
    if _M365_POCTY:
        print("Rozdělení podle schránek (warm-up):")
        for adresa, pocet in sorted(_M365_POCTY.items(), key=lambda x: -x[1]):
            print(f"   {adresa}: {pocet}")


if __name__ == "__main__":
    main()
