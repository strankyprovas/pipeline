"""
Follow-up reminder – zkontroluje Sheet a ukáže komu napsat znovu.

Použití:
    venv/bin/python3 check_followups.py           # výpis do terminálu
    venv/bin/python3 check_followups.py --draft   # vytvoří Gmail drafty follow-up emailů
    venv/bin/python3 check_followups.py --send    # rovnou odešle follow-upy (pro cron)
    venv/bin/python3 check_followups.py --days 7  # čekej 7 dní místo 5
"""
import argparse
import base64
import os
import time
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

try:
    import anthropic
except ImportError:
    # AI personalizace je vypnutá (organizace bez kreditů), takže balíček
    # v Actions neinstalujeme. Bez tohohle obalu spadl celý follow-up běh
    # na ModuleNotFoundError ještě před prvním řádkem práce.
    anthropic = None
from sheets import get_or_create_sheet, HEADERS, mark_followup_sent, mark_followup2_sent
from email.header import Header
from email.utils import formataddr

from config import REPLY_TO, SENDER_EMAIL
from email_template import industry_subpage
from industries import market_of
from kampan import asistent_zapnut
from gmail_draft import create_draft, get_gmail_service
from nedorucenky import je_nedorucenka, rozbor_nedorucenky, je_automaticka_odpoved
from email_template import SENDER_NAME, SENDER_COMPANY, SENDER_WEBSITE

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")


def _records(sheet) -> list:
    """Načte Sheet jako seznam dictů.

    Nepoužíváme gspread `get_all_records()` – hlavička má prázdné sloupce a ta
    metoda na nich padá ("header row contains duplicates: ['']"). Volající to
    odchytávaly a vracely prázdný seznam, takže follow-upy hlásily „všechno je
    aktuální", i když čekalo přes 1 100 kontaktů. Čteme proto surové hodnoty
    a mapujeme podle hlavičky sami.
    """
    values = sheet.get_all_values()
    if not values:
        return []
    header = values[0]
    out = []
    for row in values[1:]:
        rec = {}
        for i, key in enumerate(header):
            key = key.strip()
            if key and key not in rec:
                rec[key] = row[i].strip() if i < len(row) else ""
        out.append(rec)
    return out


def sync_replies(sheet, window_days: int = 60, max_pages: int = 20) -> int:
    """
    Prohledá Gmail inbox a označí v Sheetu kontakty, od kterých přišla odpověď.
    Vrátí počet nově označených odpovědí.

    `window_days` = jak daleko zpátky číst poštu. Pro běžný denní provoz stačí
    60 dní, ale ⚠️ znamená to, že odpovědi na starší maily se do Sheetu nikdy
    nedostanou. V reportu z 8. 8. 2026 to vypadalo, že odezva v červnu skokově
    vzrostla desetkrát – ve skutečnosti jen červen padl do okna a březen s
    dubnem ne. Na dopočet historie pouštěj s velkým oknem (a vyšším max_pages,
    strop je window × 500 zpráv).
    """
    try:
        records = _records(sheet)
    except Exception as e:
        print(f"❌ Chyba čtení Sheetu: {e}")
        return 0

    # Emaily které jsou osloveno nebo follow_up_odesl a ještě neodpověděly
    pending = {
        r["Email"].lower(): i + 2  # +2 = 1 pro header + 1 pro 0-index
        for i, r in enumerate(records)
        if r.get("Stav", "").strip() in ("osloveno", "follow_up_odesl", "follow_up2_odesl")
        and not r.get("Odpověděl", "").strip()
        and r.get("Email", "").strip()
    }

    if not pending:
        return 0

    try:
        service = get_gmail_service()
    except Exception as e:
        print(f"⚠️  Gmail API nedostupné: {e}")
        return 0

    # Původní verze pouštěla jeden Gmail dotaz NA KAŽDÝ čekající kontakt.
    # Při 14 800 oslovených to je 14 800 volání API – job by doběhl na timeout
    # a narazil na kvótu. Dokud se Sheet kvůli chybné hlavičce nedal přečíst,
    # se sem běh nikdy nedostal, takže to nebylo vidět.
    # Teď načteme příchozí poštu jedním dotazem a odesílatele porovnáme v paměti.
    updated = 0
    odpov_col = HEADERS.index("Odpověděl") + 1
    stav_col = HEADERS.index("Stav") + 1

    senders = set()
    automatickych = 0
    page_token = None
    try:
        for _ in range(max_pages):  # strop, ať se z toho nestane nekonečné stránkování
            resp = service.users().messages().list(
                userId="me", q=f"in:inbox newer_than:{window_days}d",
                maxResults=500, pageToken=page_token,
            ).execute()
            ids = [m["id"] for m in resp.get("messages", [])]
            for mid in ids:
                msg = service.users().messages().get(
                    userId="me", id=mid, format="metadata",
                    metadataHeaders=["From", "Subject", "Auto-Submitted"],
                ).execute()
                hl = {h.get("name", "").lower(): h.get("value", "")
                      for h in msg.get("payload", {}).get("headers", [])}
                # Automatická odpověď („jsem na dovolené“, „děkujeme za zprávu“)
                # není odpověď klienta: kontakt má dál dostat připomínku
                # a nemá se počítat do odezvy.
                if je_automaticka_odpoved(hl.get("subject", ""), hl.get("auto-submitted", ""),
                                          hl.get("from", "")):
                    automatickych += 1
                    continue
                addr = hl.get("from", "")
                if addr:
                    if "<" in addr:
                        addr = addr.split("<", 1)[1].split(">", 1)[0]
                    senders.add(addr.strip().lower())
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
    except Exception as e:
        print(f"⚠️  Nepodařilo se načíst příchozí poštu: {e}")
        return 0

    print(f"  (prošel jsem {len(senders)} odesílatelů z pošty za posledních {window_days} dní, "
          f"{automatickych} automatických odpovědí přeskočeno)")

    for email_addr, row_idx in pending.items():
        if email_addr not in senders:
            continue
        try:
            sheet.update_cell(row_idx, odpov_col, "ano")
            sheet.update_cell(row_idx, stav_col, "odpověděl")
            # do veřejného logu jen doména, ne celá adresa
            print(f"  ✅ Odpověď od: …@{email_addr.split('@')[-1]}")
            updated += 1
        except Exception as e:
            print(f"  ⚠️  Zápis do Sheetu selhal pro {email_addr}: {e}")

    return updated


def _text_zpravy(payload: dict) -> str:
    """Poskládá čitelný text ze všech částí zprávy (tělo, hlášení o doručení)."""
    kusy = []

    def projdi(cast):
        mt = (cast.get("mimeType") or "").lower()
        data = (cast.get("body") or {}).get("data")
        if data and (mt.startswith("text/") or mt.startswith("message/")):
            try:
                kusy.append(base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))
                            .decode("utf-8", "replace"))
            except Exception:
                pass
        for dalsi in cast.get("parts") or []:
            projdi(dalsi)

    projdi(payload or {})
    return "\n".join(kusy)


def sync_bounces(sheet, window_days: int = 10, max_zprav: int = 300) -> int:
    """
    Projde nedoručenky (i ve Spamu, kam je Gmail často řadí) a kontakty
    s trvale nedoručitelnou adresou označí v Sheetu stavem „nedoručeno“.
    Připomínky berou jen stav osloveno / follow_up_odesl, takže na mrtvou
    adresu už nic dalšího neodejde. Vrací počet nově označených.

    Odmítnutí kvůli filtru nebo formátu (5.7.x) kontakt NEoznačuje — adresa
    žije, chyba je na naší straně; jen se vypíše počet jako varování.
    """
    try:
        records = _records(sheet)
    except Exception as e:
        print(f"❌ Chyba čtení Sheetu: {e}")
        return 0
    cekajici = {
        r["Email"].lower(): i + 2
        for i, r in enumerate(records)
        if r.get("Stav", "").strip() in ("osloveno", "follow_up_odesl", "follow_up2_odesl", "visit_followup")
        and not r.get("Odpověděl", "").strip()
        and r.get("Email", "").strip()
    }
    if not cekajici:
        return 0
    try:
        service = get_gmail_service()
    except Exception as e:
        print(f"⚠️  Gmail API nedostupné: {e}")
        return 0

    dotaz = (f"newer_than:{window_days}d {{from:mailer-daemon from:postmaster "
             f"subject:undeliverable subject:\"failure notice\" subject:\"delivery status notification\" "
             f"subject:rejected subject:\"returned mail\" subject:nedoručitelné}}")
    ids, page_token = [], None
    try:
        while len(ids) < max_zprav:
            resp = service.users().messages().list(
                userId="me", q=dotaz, maxResults=100, pageToken=page_token,
                includeSpamTrash=True,
            ).execute()
            ids += [m["id"] for m in resp.get("messages", [])]
            page_token = resp.get("nextPageToken")
            if not page_token:
                break
    except Exception as e:
        print(f"⚠️  Nepodařilo se načíst nedoručenky: {e}")
        return 0

    stav_col = HEADERS.index("Stav") + 1
    trvale, odmitnuto, docasne = {}, set(), set()
    for mid in ids[:max_zprav]:
        try:
            msg = service.users().messages().get(userId="me", id=mid, format="full").execute()
        except Exception:
            continue
        payload = msg.get("payload", {})
        hl = {h.get("name", "").lower(): h.get("value", "") for h in payload.get("headers", [])}
        if not je_nedorucenka(hl.get("from", ""), hl.get("subject", "")):
            continue
        text = (msg.get("snippet") or "") + "\n" + _text_zpravy(payload)
        for adresa, druh in rozbor_nedorucenky(text, cekajici.keys()).items():
            if druh == "trvala":
                trvale[adresa] = cekajici[adresa]
            elif druh == "odmitnuto":
                odmitnuto.add(adresa)
            else:
                docasne.add(adresa)

    oznaceno = 0
    for adresa, radek in trvale.items():
        try:
            sheet.update_cell(radek, stav_col, "nedoručeno")
            # do veřejného logu jen doména, ne celá adresa
            print(f"  📪 Nedoručitelné (@{adresa.split('@')[-1]}) → stav nedoručeno")
            oznaceno += 1
        except Exception as e:
            print(f"  ⚠️  Zápis do Sheetu selhal: {e}")
    print(f"  (nedoručenek {len(ids)}; trvale nedoručitelných {len(trvale)}, "
          f"dočasných {len(docasne)}, odmítnutých filtrem {len(odmitnuto)})")
    if len(odmitnuto) >= 5:
        print(f"::warning::{len(odmitnuto)} mailů odmítl filtr příjemce (5.7.x) — zkontrolovat "
              f"hlavičky a pověst odesílací domény.")
    return oznaceno


def _bez_slovenskych(records: list, co: str = "připomínky") -> list:
    """Vyřadí slovenské kontakty (Odvětví končí na _sk).

    Připomínky jsou jen česky a odcházejí z české adresy; slovenský kontakt
    by dostal český mail z jiné schránky, než která ho oslovila. Dokud
    nebude slovenská verze, slovenské řádky se přeskakují úplně.
    """
    ceske = [r for r in records if market_of(r.get("Odvětví", "")) != "sk"]
    vynechano = len(records) - len(ceske)
    if vynechano:
        print(f"   🇸🇰 Slovenských kontaktů vynecháno z výběru ({co}): {vynechano}")
    # Francouzské kontakty (Odvětví končí na _fr) stejně: česká připomínka
    # z české adresy jim nesmí přijít nikdy. Francouzské připomínky posílá
    # zvlášť followups_fr.py z francouzské schránky.
    bez_fr = [r for r in ceske if market_of(r.get("Odvětví", "")) != "fr"]
    if len(bez_fr) != len(ceske):
        print(f"   🇫🇷 Francouzských kontaktů vynecháno z českého výběru ({co}): {len(ceske) - len(bez_fr)}")
    # Švédské kontakty (Odvětví končí na _se) totéž: švédské připomínky posílá
    # zvlášť followups_se.py ze švédské schránky.
    bez_se = [r for r in bez_fr if market_of(r.get("Odvětví", "")) != "se"]
    if len(bez_se) != len(bez_fr):
        print(f"   🇸🇪 Švédských kontaktů vynecháno z českého výběru ({co}): {len(bez_fr) - len(bez_se)}")
    # Finské kontakty (Odvětví končí na _fi) totéž: finské připomínky posílá
    # zvlášť followups_fi.py z finské schránky.
    bez_fi = [r for r in bez_se if market_of(r.get("Odvětví", "")) != "fi"]
    if len(bez_fi) != len(bez_se):
        print(f"   🇫🇮 Finských kontaktů vynecháno z českého výběru ({co}): {len(bez_se) - len(bez_fi)}")
    return bez_fi


def _jen_asistent_kontakt(r: dict) -> bool:
    """Kontakt vypnuté kampaně asistent (kampan.py): připomínku nedostane."""
    return (not asistent_zapnut()
            and str(r.get("AB Varianta") or "").strip().lower().startswith("asistent"))


def get_followup_candidates(sheet, days: int = 5, max_days: int = 30) -> list[dict]:
    """
    Vrátí seznam kontaktů kde:
    - Stav = 'osloveno' (follow-up ještě nebyl poslán)
    - Datum emailu je starší než `days` dní, ale zároveň mladší než `max_days`
    - Odpověděl = prázdné

    Horní hranice je důležitá: follow-up text mluví o „nedávno zaslané ukázce",
    takže kontaktu z března by tvrdil nepravdu. V DB je přes 14 000 starých
    kontaktů, bez `max_days` by se první běh pokusil oslovit všechny.
    """
    try:
        records = _records(sheet)
    except Exception as e:
        # Nevracet prázdno – vypadalo by to jako „není co řešit“ a job by
        # skončil zeleně. Radši ať workflow spadne a je to vidět.
        print(f"❌ Chyba čtení Sheetu: {e}")
        raise

    records = _bez_slovenskych(records, "1. připomínka")
    cutoff = datetime.now() - timedelta(days=days)
    oldest = datetime.now() - timedelta(days=max_days)
    candidates = []

    for r in records:
        stav = r.get("Stav", "").strip()
        # Pouze "osloveno" – ti co dostali follow-up (follow_up_odesl) nebo odpověděli se přeskakují
        if stav != "osloveno":
            continue
        if r.get("Odpověděl", "").strip():
            continue

        datum_str = r.get("Datum emailu", "").strip()
        if not datum_str:
            continue

        try:
            fmt = "%d.%m.%Y %H:%M" if " " in datum_str else "%d.%m.%Y"
            datum = datetime.strptime(datum_str, fmt)
        except ValueError:
            continue

        if datum < cutoff and datum >= oldest:
            days_ago = (datetime.now() - datum).days
            if _jen_asistent_kontakt(r):
                continue
            if not str(r.get("Název") or "").strip():
                continue    # bez názvu by předmět končil „pro “
            candidates.append({
                "name":     r.get("Název", ""),
                "email":    r.get("Email", ""),
                "demo_url": r.get("Demo URL", ""),
                "industry": r.get("Odvětví", "restaurace"),
                "framing":  r.get("AB Varianta", ""),
                "sent":     datum_str,
                "days_ago": days_ago,
                "opened":   r.get("Otevřel email", ""),
            })

    # Seřaď od nejstaršího
    candidates.sort(key=lambda x: x["days_ago"], reverse=True)
    return candidates


def _generate_ai_followup(contact: dict) -> tuple[str, str] | None:
    """Vygeneruje AI follow-up text přes Claude Haiku. Vrátí (plain, html) nebo None."""
    if not ANTHROPIC_API_KEY or anthropic is None:
        return None

    name = contact["name"]
    demo_url = contact["demo_url"]
    opened = contact["opened"]
    days_ago = contact["days_ago"]
    industry = contact.get("industry", "restaurace")

    # 18. 9. 2026: zmínku o otevření mailu z promptu vyhazujeme i pro opened=True
    # — pixel je nespolehlivý (proxy Gmailu/Seznamu) a "vím, že jste si mail
    # otevřel" působí jako sledování. Neutrální připomenutí je bezpečné vždy.
    opener_hint = f"Příjemce zatím neodpověděl (email odeslán před {days_ago} dny)."

    # A/B framing follow-upu: agenturní příjemci množné číslo + podpis týmu
    agentura = contact.get("framing") == "agentura"
    signer = "tým StránkyProVás" if agentura else SENDER_NAME
    if agentura:
        kdo_jsi = "Jste StránkyProVás, česká agentura (webdesign) — píšeš jménem týmu"
        akce = f'Před {days_ago} dny jste podniku "{name}" ({industry}) poslali nabídku s demo webem'
        forma_rule = "- Piš v množném čísle (my, jménem agentury StránkyProVás); NEuváděj jména Matyáš ani Kryštof"
    else:
        kdo_jsi = "Jsi Matyáš Vrba z firmy StránkyProVás (webdesign)"
        akce = f'Před {days_ago} dny jsi podniku "{name}" ({industry}) poslal/a nabídku s demo webem'
        forma_rule = "- Ich-forma jako Matyáš Vrba"

    prompt = f"""Napiš krátký follow-up cold email (max 3 věty) v češtině.

Kontext:
- {kdo_jsi}
- {akce}
- Demo stránka: {demo_url}
- {opener_hint}

Požadavky:
- Začni "Dobrý den," pak prázdný řádek, pak tělo
- Maximálně 3 věty – krátké, přátelské, nenásilné
- Zmínit demo URL s šipkou →
- Na konec přidej P.S. o jedné větě: web umíme udělat i jednorázově od 6 000 Kč — bez ročních poplatků, web je pak jejich
- Podpis NEVKLÁDEJ (bude přidán automaticky)
- Tón: přátelský, bez tlaku
{forma_rule}
- NIKDY nezmiňuj, že víš o otevření/přečtení předchozího mailu

Napiš jen tělo emailu."""

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=250,
            messages=[{"role": "user", "content": prompt}],
        )
        ai_text = message.content[0].text.strip()

        sub_url, sub_popis = industry_subpage(industry)
        podstranka_plain = f"Co všechno děláme pro {sub_popis}: {sub_url}"
        podstranka_html = (f'<p style="color:#888; font-size:13px;">Co všechno děláme pro '
                           f'{sub_popis}: <a href="{sub_url}" style="color:#8f6230">{sub_url}</a></p>')

        plain = ai_text + f"\n\n{podstranka_plain}\n\nS pozdravem,\n{signer}\n\n--\n{signer}\n{SENDER_COMPANY} | {SENDER_WEBSITE}"

        html_body = ai_text.replace("\n", "<br>")
        if demo_url:
            html_body = html_body.replace(demo_url, f'<a href="{demo_url}">{demo_url}</a>')
        html = f"""<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.6; color: #222;">
<p>{html_body}</p>
{podstranka_html}
<p style="color:#888; font-size:13px;">--<br>{signer}<br>{SENDER_COMPANY} | <a href="{SENDER_WEBSITE}">{SENDER_WEBSITE}</a></p>
</div>"""

        return plain, html
    except Exception as e:
        print(f"  ⚠️  AI follow-up selhal ({e}), použiji fallback")
        return None


# AB Varianta → slova, kterými se liší připomínka pro ubytování a pro e-shopy.
_ASISTENT_CILOVKY = {
    "asistent-ubyt": {
        "dotazy": "dotazy hostů", "koho": "hostů",
        "predmet1": "Připomínám: ukázka odpovědí na dotazy hostů",
        "predmet2": "Poslední zpráva k asistentovi na dotazy hostů",
    },
    "asistent-eshop": {
        "dotazy": "dotazy zákazníků", "koho": "zákazníků",
        "predmet1": "Připomínám: ukázka odpovědí na dotazy zákazníků",
        "predmet2": "Poslední zpráva k asistentovi na zákaznickou poštu",
    },
}
_ASISTENT_ODKAZ_TEXT = "strankyprovas.cz/asistent"
_ASISTENT_ODKAZ_URL = "https://strankyprovas.cz/asistent/"


def _asistent_cilovka_followup(c: dict, final: bool) -> tuple[str, str, str]:
    """Připomínky k asistentovi pro ubytování / e-shopy. Pevný text, bez dema."""
    if final:
        subject = c["predmet2"]
        odstavce = [
            "Dobrý den,",
            f"naposledy se krátce připomínám k asistentovi, který připravuje odpovědi "
            f"na {c['dotazy']} rovnou do konceptů ve vaší schránce. Nechci vás "
            f"zahlcovat, tak už psát nebudu.",
            "Kdyby se to někdy hodilo, stačí mi přeposlat dva nebo tři dotazy a pošlu "
            "vám zpátky, jak by na ně asistent odpověděl.",
        ]
    else:
        subject = c["predmet1"]
        odstavce = [
            "Dobrý den,",
            f"před pár dny jsem vám psal o asistentovi, který na {c['dotazy']} "
            f"připraví odpověď rovnou do konceptů ve vaší schránce. Jen se chci "
            f"ujistit, že zpráva nezapadla.",
            f"Nabídka pořád platí: přepošlete mi dva nebo tři dotazy, které vám chodí "
            f"nejčastěji (klidně bez jmen {c['koho']}), a pošlu vám zpátky, jak by na "
            f"ně asistent odpověděl. Nic to nestojí a do schránky vám nikdo nesahá.",
            f"Víc o něm je na {_ASISTENT_ODKAZ_TEXT}.",
        ]
    podpis = "Hezký den\nMatyáš a Kryštof\nStránkyProVás"
    plain = "\n\n".join(odstavce) + "\n\n" + podpis
    odkaz = f'<a href="{_ASISTENT_ODKAZ_URL}">{_ASISTENT_ODKAZ_TEXT}</a>'
    html = ('<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.6;color:#222">'
            + "".join(f"<p>{o.replace(_ASISTENT_ODKAZ_TEXT, odkaz)}</p>" for o in odstavce)
            + "<p>" + podpis.replace("\n", "<br>") + "</p></div>")
    return subject, plain, html


def make_asistent_followup(contact: dict, final: bool = False) -> tuple[str, str, str]:
    """Follow-upy pro kampaň AI asistenta (AB Varianta='asistent').

    Tihle příjemci NEDOSTALI demo webu, ale nabídku e-mailového asistenta —
    webové follow-upy s demo URL by u nich byly nesmysl (24. 11. 2026).
    """
    name = contact["name"]
    # 4. 12. 2026: nové cílovky (ubytování, e-shopy) dostaly jiný první mail
    # („přepošlete mi dva tři dotazy“, do schránky nikdo nesahá) → připomínka
    # musí navazovat na něj, ne na původní text o hlídání schránky.
    cilovka = _ASISTENT_CILOVKY.get(str(contact.get("framing") or "").strip().lower())
    if cilovka:
        return _asistent_cilovka_followup(cilovka, final)
    if final:
        subject = "Poslední zpráva k asistentovi na e-maily"
        plain = (
            "Dobrý den,\n\n"
            "naposledy se krátce připomínám k asistentovi, který připravuje odpovědi "
            "na zákaznické e-maily rovnou do konceptů. Nechci vás zahlcovat, tak už "
            "psát nebudu.\n\n"
            "Kdyby se to někdy hodilo, stačí odepsat a měsíc zdarma vám rádi "
            "nastavíme i později.\n\n"
            "Hezký den,\nMatyáš a Kryštof\nStránkyProVás"
        )
    else:
        subject = "Připomínám – asistent na e-maily, měsíc zdarma"
        plain = (
            "Dobrý den,\n\n"
            "před pár dny jsem vám psal o asistentovi, který hlídá schránku a na "
            "zákaznické dotazy připraví odpověď rovnou do vašich konceptů. Vy ji jen "
            "přečtete a odešlete, nic se neodesílá samo.\n\n"
            "Jen se chci ujistit, že zpráva nezapadla. Nastavení na měsíc zdarma "
            "a nezávazně pořád platí, stačí odepsat.\n\n"
            "Víc tady: https://strankyprovas.cz/asistent/\n\n"
            "Hezký den,\nMatyáš a Kryštof\nStránkyProVás"
        )
    html = "<div style=\"font-family:Arial,sans-serif;font-size:15px;line-height:1.6;color:#222\">" + \
        "".join(f"<p>{p}</p>" for p in plain.split("\n\n")) + "</div>"
    html = html.replace("https://strankyprovas.cz/asistent/",
                        '<a href="https://strankyprovas.cz/asistent/">strankyprovas.cz/asistent/</a>')
    return subject, plain, html


def make_eshop_web_followup(contact: dict, final: bool = False) -> tuple[str, str, str]:
    """Připomínky kampaně „eshop-web“ (nabídka nového e-shopu). Pevný text,
    bez dema: webová připomínka s odkazem na ukázku by tu byla nesmysl."""
    if final:
        subject = "Poslední zpráva k vašemu e-shopu"
        odstavce = [
            "Dobrý den,",
            "naposledy se krátce připomínáme s nabídkou nového e-shopu. Nechceme vás "
            "zahlcovat, tak už psát nebudeme.",
            "Kdyby se to někdy hodilo, stačí odepsat a zdarma vám připravíme návrh, "
            "jak by váš nový obchod vypadal.",
        ]
    else:
        subject = "Připomínám: návrh nového e-shopu"
        odstavce = [
            "Dobrý den,",
            "před pár dny jsme vám psali k vašemu e-shopu. Jen se chceme ujistit, že "
            "zpráva nezapadla.",
            "Nabídka pořád platí: postavíme vám nový e-shop, který se dobře ovládá na "
            "telefonu a lidé ho na Googlu najdou, převedeme produkty, napojíme platby "
            "a dopravce a dál se o něj staráme. Od 20 000 Kč ročně včetně správy. "
            "Stačí odpovědět a zdarma vám připravíme návrh, jak by vypadal.",
            "Naše obchody najdete na strankyprovas.cz/eshopy.",
        ]
    podpis = "S pozdravem\nMatyáš Vrba\nStránkyProVás, tvorba a správa e-shopů"
    plain = "\n\n".join(odstavce) + "\n\n" + podpis
    odkaz = '<a href="https://strankyprovas.cz/eshopy/">strankyprovas.cz/eshopy</a>'
    html = ('<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.6;color:#222">'
            + "".join(f"<p>{o.replace('strankyprovas.cz/eshopy', odkaz)}</p>" for o in odstavce)
            + "<p>" + podpis.replace("\n", "<br>") + "</p></div>")
    return subject, plain, html


def make_followup_body(contact: dict) -> tuple[str, str, str]:
    """Vrátí (subject, plain_body, html_body) pro follow-up email."""
    if str(contact.get("framing") or "").strip().lower() == "eshop-web":
        return make_eshop_web_followup(contact, final=False)
    if str(contact.get("framing") or "").startswith("asistent"):
        return make_asistent_followup(contact, final=False)
    name = contact["name"]
    demo_url = contact["demo_url"]
    opened = contact["opened"]

    subject = f"Připomínám – demo stránka pro {name}"

    agentura = contact.get("framing") == "agentura"
    signer = "tým StránkyProVás" if agentura else SENDER_NAME
    ujistit = "Chtěli jsme se jen ujistit" if agentura else "Chtěl jsem se jen ujistit"
    obtezovat = "nebudeme dále obtěžovat" if agentura else "nebudu dále obtěžovat"

    # Zkus AI personalizaci
    ai_result = _generate_ai_followup(contact)
    if ai_result:
        plain, html = ai_result
        return subject, plain, html

    # Fallback – statická šablona
    # Pozn.: dřívější otvírák "Vidím, že jste se na email podíval/a" (podle
    # tracking pixelu) byl odstraněn 18. 9. 2026 — pixel je nespolehlivý
    # (Gmail/Seznam proxují obrázky, viz report) a přiznání sledování působí
    # nepříjemně. Neutrální připomenutí funguje bez rizika.
    opener = f"Před pár dny {'jsme' if agentura else 'jsem'} vám {'posílali' if agentura else 'posílal'} ukázku webu pro {name}."

    # Jednorázovka je aktuálně nejúčinnější protinabídka na "roční poplatky
    # nechci" (v týdnu 14.–18. 9. otočila tři odmítnutí na domluvu). Ve
    # follow-upu ji zmiňujeme jako P.S. — kdo neodpověděl kvůli ceně, dostane
    # důvod se ozvat.
    ps = ("P.S. Kdyby vám nevyhovoval roční model, web umíme udělat i "
          "jednorázově od 6 000 Kč — zaplatíte jednou a web je váš, "
          "žádné další poplatky u nás.")

    sub_url, sub_popis = industry_subpage(contact.get("industry", ""))
    podstranka_plain = f"Co všechno děláme pro {sub_popis}: {sub_url}"

    plain = (
        f"Dobrý den,\n\n"
        f"{opener}\n\n"
        f"{ujistit}, že vám zpráva nezapadla. "
        f"Demo stránka je stále k dispozici:\n"
        f"→ {demo_url}\n\n"
        f"Pokud máte zájem nebo otázky, stačí odpovědět. "
        f"Pokud ne, žádný problém – jen dejte vědět a {obtezovat}.\n\n"
        f"{ps}\n\n"
        f"{podstranka_plain}\n\n"
        f"Hezký den,\n{signer}\n{SENDER_COMPANY}"
    )

    demo_link = f'<a href="{demo_url}">{demo_url}</a>' if demo_url else ""
    html = f"""<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.6; color: #222;">
<p>Dobrý den,</p>
<p>{opener}</p>
<p>{ujistit}, že vám zpráva nezapadla.
Demo stránka je stále k dispozici:<br>→ {demo_link}</p>
<p>Pokud máte zájem nebo otázky, stačí odpovědět.
Pokud ne, žádný problém – jen dejte vědět a {obtezovat}.</p>
<p style="color:#555">{ps}</p>
<p style="color:#888; font-size:13px;">Co všechno děláme pro {sub_popis}: <a href="{sub_url}" style="color:#8f6230">{sub_url}</a></p>
<p>Hezký den,<br>{signer}<br><small style="color:#888">{SENDER_COMPANY}</small></p>
</div>"""

    return subject, plain, html


def get_followup2_candidates(sheet, days: int = 9, max_days: int = 45) -> list[dict]:
    """
    Kandidáti na DRUHOU (poslední) připomínku:
    - Stav = 'follow_up_odesl' a od první připomínky uplynulo `days`+ dní
    - Odpověděl = prázdné
    Horní hranice `max_days` ze stejného důvodu jako u první připomínky.
    """
    records = _bez_slovenskych(_records(sheet), "poslední zpráva")
    cutoff = datetime.now() - timedelta(days=days)
    oldest = datetime.now() - timedelta(days=max_days)
    out = []
    for r in records:
        if r.get("Stav", "").strip() != "follow_up_odesl":
            continue
        if r.get("Odpověděl", "").strip():
            continue
        datum_str = r.get("Datum follow-up", "").strip()
        if not datum_str:
            continue
        try:
            fmt = "%d.%m.%Y %H:%M" if " " in datum_str else "%d.%m.%Y"
            datum = datetime.strptime(datum_str, fmt)
        except ValueError:
            continue
        if datum < cutoff and datum >= oldest:
            if _jen_asistent_kontakt(r):
                continue
            if not str(r.get("Název") or "").strip():
                continue    # bez názvu by předmět končil „pro “
            out.append({
                "name":     r.get("Název", ""),
                "email":    r.get("Email", ""),
                "demo_url": r.get("Demo URL", ""),
                "industry": r.get("Odvětví", "restaurace"),
                "framing":  r.get("AB Varianta", ""),
                "sent":     datum_str,
                "days_ago": (datetime.now() - datum).days,
                "opened":   r.get("Otevřel email", ""),
            })
    out.sort(key=lambda x: x["days_ago"], reverse=True)
    return out


def make_followup2_body(contact: dict) -> tuple[str, str, str]:
    """Poslední zpráva, pevná šablona bez AI. Do 25. 12. 2026 tvrdila, že ukázku
    příští týden stáhneme; nestahovali jsme ji a lidé reagovali hlavně odmítnutím."""
    if str(contact.get("framing") or "").strip().lower() == "eshop-web":
        return make_eshop_web_followup(contact, final=True)
    if str(contact.get("framing") or "").startswith("asistent"):
        return make_asistent_followup(contact, final=True)
    name = contact["name"]
    demo_url = contact["demo_url"]
    subject = f"Poslední zpráva – ukázku pro {name} vám nechávám online"

    agentura = contact.get("framing") == "agentura"
    signer = "tým StránkyProVás" if agentura else SENDER_NAME
    v_pripravil = "jsme vám připravili" if agentura else "jsem vám připravil"
    v_poslal = "poslali" if agentura else "poslal"
    v_neozyvate = "se nám zatím neozýváte, bereme to tak" if agentura else "se mi zatím neozýváte, beru to tak"
    v_necham = "necháváme" if agentura else "nechávám"
    v_obtez = "nebudeme dál obtěžovat" if agentura else "nebudu dál obtěžovat"

    sub_url, sub_popis = industry_subpage(contact.get("industry", ""))

    plain = (
        f"Dobrý den,\n\n"
        f"před časem {v_pripravil} ukázku webu pro {name} a {v_poslal} k ní "
        f"i připomenutí. Protože {v_neozyvate}, že teď "
        f"web nejspíš neřešíte — a to je úplně v pořádku.\n\n"
        f"Ukázku {v_necham} online, tak se na ni můžete podívat, "
        f"až na to bude chvilka:\n→ {demo_url}\n\n"
        f"Kdyby vás to zaujalo kdykoliv později, stačí na tenhle mail odepsat. "
        f"Jinak už vás {v_obtez}.\n\n"
        f"P.S. Web umíme i jednorázově od 6 000 Kč — zaplatíte jednou "
        f"a web je váš.\n\n"
        f"Hezký den,\n{signer}\n{SENDER_COMPANY}"
    )

    demo_link = f'<a href="{demo_url}">{demo_url}</a>' if demo_url else ""
    html = f"""<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.6; color: #222;">
<p>Dobrý den,</p>
<p>před časem {v_pripravil} ukázku webu pro {name} a {v_poslal} k ní i připomenutí.
Protože {v_neozyvate}, že teď web nejspíš neřešíte — a to je úplně v pořádku.</p>
<p>Ukázku {v_necham} online, tak se na ni můžete podívat, až na to bude chvilka:<br>→ {demo_link}</p>
<p>Kdyby vás to zaujalo kdykoliv později, stačí na tenhle mail odepsat. Jinak už vás {v_obtez}.</p>
<p style="color:#555">P.S. Web umíme i jednorázově od 6 000 Kč — zaplatíte jednou a web je váš.</p>
<p style="color:#888; font-size:13px;">Co všechno děláme pro {sub_popis}: <a href="{sub_url}" style="color:#8f6230">{sub_url}</a></p>
<p>Hezký den,<br>{signer}<br><small style="color:#888">{SENDER_COMPANY}</small></p>
</div>"""
    return subject, plain, html


def _send_email_now(service, to_email: str, subject: str, body_plain: str, body_html: str):
    """Odešle email přímo přes Gmail API (bez draftu)."""
    msg = MIMEMultipart("alternative")
    msg["To"] = to_email
    # Dřív tu bylo "<me>", což Gmail přeložil na primární adresu účtu – původní
    # oslovení tak přišlo z matyas@strankyprovas.cz, ale připomenutí z gmailu.
    # Příjemci to trhá vlákno a vypadá to jako cizí mail.
    msg["From"] = formataddr((str(Header(SENDER_NAME, "utf-8")), SENDER_EMAIL))
    if REPLY_TO:
        msg["Reply-To"] = REPLY_TO
    msg["Subject"] = subject
    msg.attach(MIMEText(body_plain, "plain", "utf-8"))
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    user = os.environ.get("M365_SMTP_USER", "").strip()
    heslo = os.environ.get("M365_SMTP_PASS", "")
    if user and heslo:
        # 25. 12. 2026: přes M365 stejně jako první maily. Přes Gmail „odeslat
        # jako“ neseděl podpis domény a DMARC (p=quarantine) posílal připomínky
        # do spamu. From musí být přesně adresa přihlášené schránky.
        import smtplib
        del msg["From"]
        msg["From"] = formataddr((SENDER_NAME, user), charset="utf-8")
        with smtplib.SMTP("smtp.office365.com", 587, timeout=60) as smtp:
            smtp.starttls()
            smtp.login(user, heslo)
            smtp.send_message(msg)
        return

    print("::warning::Připomínka jde přes Gmail (chybí M365_SMTP_USER/PASS), nejspíš skončí ve spamu.")
    raw = base64.urlsafe_b64encode(msg.as_bytes()).decode()
    service.users().messages().send(userId="me", body={"raw": raw}).execute()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Follow-up reminder")
    parser.add_argument("--draft", action="store_true",
                        help="Vytvoř Gmail drafty pro follow-up emaily")
    parser.add_argument("--send", action="store_true",
                        help="Rovnou odešli follow-up emaily (pro automatický cron)")
    parser.add_argument("--days", type=int, default=5,
                        help="Počet dní čekání před follow-up (default: 5)")
    parser.add_argument("--max-days", type=int, default=30,
                        help="Nejstarší kontakt k oslovení – starším by text lhal (default: 30)")
    parser.add_argument("--limit", type=int, default=0,
                        help="Max. počet follow-upů za běh (0 = bez omezení)")
    parser.add_argument("--reply-window-days", type=int, default=60,
                        help="Jak daleko zpět číst poštu při hledání odpovědí "
                             "(default 60; na dopočet historie použij např. 250)")
    parser.add_argument("--sync-only", action="store_true",
                        help="Jen dopočítat odpovědi z Gmailu, follow-upy neřešit")
    parser.add_argument("--days2", type=int, default=9,
                        help="Dní od 1. připomínky před poslední zprávou (default: 9)")
    parser.add_argument("--max-days2", type=int, default=45,
                        help="Nejstarší 1. připomínka pro poslední zprávu (default: 45)")
    parser.add_argument("--limit2", type=int, default=10,
                        help="Max. počet posledních zpráv za běh (default: 10, 0 = vypnuto)")
    parser.add_argument("--delay", type=int, default=30,
                        help="Prodleva mezi emaily v sekundách při --send (default: 30)")
    parser.add_argument("--fr-limit", type=int, default=5,
                        help="Max. francouzských připomínek každého druhu za běh "
                             "(default: 5; jen při FR_ENABLED a FR_FOLLOWUPS_ENABLED = true)")
    parser.add_argument("--se-limit", type=int, default=5,
                        help="Max. švédských připomínek každého druhu za běh "
                             "(default: 5; jen při SE_ENABLED a SE_FOLLOWUPS_ENABLED = true)")
    parser.add_argument("--fi-limit", type=int, default=5,
                        help="Max. finských připomínek každého druhu za běh "
                             "(default: 5; jen při FI_ENABLED a FI_FOLLOWUPS_ENABLED = true)")
    args = parser.parse_args()

    print("📊 Připojuji Google Sheet...")
    sheet = get_or_create_sheet()

    print("📬 Synchronizuji odpovědi z Gmailu...")
    new_replies = sync_replies(
        sheet,
        window_days=args.reply_window_days,
        # Delší okno = víc zpráv; strop stránkování musí růst s ním, jinak se
        # dopočet tiše zastaví uprostřed a bude vypadat jako "nic tam není".
        max_pages=max(20, args.reply_window_days // 2),
    )
    if new_replies:
        print(f"  🎉 {new_replies} nových odpovědí zaznamenáno do Sheetu\n")
    else:
        print(f"  (žádné nové odpovědi)\n")

    print("📪 Kontroluji nedoručenky...")
    try:
        nedorucenych = sync_bounces(sheet)
        if nedorucenych:
            print(f"  {nedorucenych} kontaktů označeno jako nedoručeno — připomínky jim už nepůjdou\n")
    except Exception as e:
        # Nedoručenky jsou doplněk; kvůli chybě v nich nesmí spadnout připomínky.
        print(f"  ⚠️  Kontrola nedoručenek selhala: {e}\n")

    if args.sync_only:
        # Tenhle blok běží na úrovni modulu (`if __name__ == "__main__":`),
        # takže tady `return` není povolený – padalo to na SyntaxError.
        print("✅ Hotovo (--sync-only, follow-upy se neřeší).")
        raise SystemExit(0)

    print(f"🔍 Hledám kontakty oslovené před {args.days}–{args.max_days} dny bez odpovědi...\n")
    candidates = get_followup_candidates(sheet, days=args.days, max_days=args.max_days)
    if args.limit and len(candidates) > args.limit:
        print(f"   (nalezeno {len(candidates)}, beru prvních {args.limit})")
        candidates = candidates[:args.limit]

    if not candidates:
        print("✅ Žádné follow-upy k řešení – všechno je aktuální.")
    else:
        print(f"📬 Nalezeno {len(candidates)} kontaktů k follow-up:\n")
        for c in candidates:
            opened_info = f" 👁️ otevřel {c['opened']}" if c["opened"] else ""
            print(f"  • {c['name']} <{c['email']}> – odesláno před {c['days_ago']} dny{opened_info}")

        if args.send:
            print(f"\n🚀 Odesílám follow-up emaily (prodleva {args.delay}s)...\n")
            try:
                service = get_gmail_service()
            except Exception as e:
                print(f"❌ Gmail API nedostupné: {e}")
                exit(1)

            sent = 0
            for c in candidates:
                try:
                    subject, plain, html = make_followup_body(c)
                    _send_email_now(service, c["email"], subject, plain, html)
                    mark_followup_sent(sheet, c["email"])
                    print(f"  ✅ [{datetime.now().strftime('%H:%M:%S')}] Odesláno → {c['email']} | {c['name']}")
                    sent += 1
                    if sent < len(candidates):
                        time.sleep(args.delay)
                except Exception as e:
                    print(f"  ⚠️  Chyba pro {c['name']}: {e}")

            print(f"\n✅ Hotovo: {sent} follow-up emailů odesláno")

        elif args.draft:
            print(f"\n✍️  Vytvářím Gmail drafty...\n")
            created = 0
            for c in candidates:
                try:
                    subject, plain, html = make_followup_body(c)
                    create_draft(
                        to_email=c["email"],
                        subject=subject,
                        body_plain=plain,
                        body_html=html,
                    )
                    print(f"  📨 Draft vytvořen: {c['name']}")
                    created += 1
                except Exception as e:
                    print(f"  ⚠️  Chyba pro {c['name']}: {e}")
            print(f"\n✅ Hotovo: {created} follow-up draftů vytvořeno")

        else:
            print(f"\nTip: spusť s --send pro automatické odeslání, nebo --draft pro Gmail drafty")

    # ---------- Follow-up č. 2: poslední zpráva (deadline) ----------
    if args.limit2:
        print(f"\n🔍 Hledám kontakty s 1. připomínkou starší {args.days2} dní bez odpovědi...")
        cand2 = get_followup2_candidates(sheet, days=args.days2, max_days=args.max_days2)
        if len(cand2) > args.limit2:
            print(f"   (nalezeno {len(cand2)}, beru prvních {args.limit2})")
            cand2 = cand2[:args.limit2]
        if not cand2:
            print("✅ Žádné poslední zprávy k řešení.")
        else:
            for c2 in cand2:
                print(f"  • {c2['name']} <{c2['email']}> – 1. připomínka před {c2['days_ago']} dny")
            if args.send:
                service = get_gmail_service()
                sent2 = 0
                for c2 in cand2:
                    try:
                        subject, plain, html = make_followup2_body(c2)
                        _send_email_now(service, c2["email"], subject, plain, html)
                        mark_followup2_sent(sheet, c2["email"])
                        print(f"  ✅ Poslední zpráva → {c2['email']} | {c2['name']}")
                        sent2 += 1
                        if sent2 < len(cand2):
                            time.sleep(args.delay)
                    except Exception as e:
                        print(f"  ⚠️  Chyba pro {c2['name']}: {e}")
                print(f"\n✅ Hotovo: {sent2} posledních zpráv odesláno")
            elif args.draft:
                for c2 in cand2:
                    try:
                        subject, plain, html = make_followup2_body(c2)
                        create_draft(to_email=c2["email"], subject=subject,
                                     body_plain=plain, body_html=html)
                        print(f"  📨 Draft poslední zprávy: {c2['name']}")
                    except Exception as e:
                        print(f"  ⚠️  Chyba pro {c2['name']}: {e}")

    # ---------- Francie: vlastní připomínky z francouzské schránky ----------
    # Bez FR_ENABLED=true a FR_FOLLOWUPS_ENABLED=true se nestane vůbec nic
    # (viz followups_fr.py, proč mají připomínky vlastní přepínač).
    try:
        from followups_fr import followupy_zapnute, spust as _fr_pripominky
        if followupy_zapnute():
            _fr_pripominky(sheet, _records(sheet), send=args.send,
                           limit=args.fr_limit, delay=max(args.delay, 45))
    except Exception as e:
        print(f"  ⚠️  Francouzské připomínky selhaly: {e}")

    # ---------- Švédsko: vlastní připomínky ze švédské schránky ----------
    # Bez SE_ENABLED=true a SE_FOLLOWUPS_ENABLED=true se nestane vůbec nic
    # (viz followups_se.py).
    try:
        from followups_se import followupy_zapnute as _se_zapnute, spust as _se_pripominky
        if _se_zapnute():
            _se_pripominky(sheet, _records(sheet), send=args.send,
                           limit=args.se_limit, delay=max(args.delay, 45))
    except Exception as e:
        print(f"  ⚠️  Švédské připomínky selhaly: {e}")

    # ---------- Finsko: vlastní připomínky z finské schránky ----------
    # Bez FI_ENABLED=true a FI_FOLLOWUPS_ENABLED=true se nestane vůbec nic
    # (viz followups_fi.py).
    try:
        from followups_fi import followupy_zapnute as _fi_zapnute, spust as _fi_pripominky
        if _fi_zapnute():
            _fi_pripominky(sheet, _records(sheet), send=args.send,
                           limit=args.fi_limit, delay=max(args.delay, 45))
    except Exception as e:
        print(f"  ⚠️  Finské připomínky selhaly: {e}")
