"""
Finské připomínky (obory *_fi): první po ~5 dnech, druhá a poslední
(„viimeinen viesti“) po dalších ~9 dnech. Texty: email_template.generate_followup_fi.

Proč vlastní modul a ne check_followups.py
------------------------------------------
Stejný důvod jako u Francie a Švédska (followups_fr.py, followups_se.py): finský kontakt musí dostat
připomínku ze STEJNÉ schránky, která ho oslovila (finská schránka přes M365
SMTP), finsky a se všemi náležitostmi (odesílatel, adresa pro odhlášení, zdroj
adresy). Česká cesta se finských řádků vůbec nedotkne
(check_followups._bez_slovenskych je vyřadí) a tenhle modul je obslouží zvlášť.

⚠️ DVA přepínače, oba výchozí VYPNUTO:
  FI_ENABLED=true             finská větev vůbec (stejný jako u odesílání)
  FI_FOLLOWUPS_ENABLED=true   připomínky

Připomínky mají vlastní přepínač záměrně. Odpovědi, odhlášení („LOPETA“)
a nedoručenky chodí do finské schránky, kterou automat NEČTE. Sloupec
„Odpověděl“ se tedy sám nevyplní a připomínka by mohla přijít i tomu, kdo
odpověděl nebo se odhlásil — a to je u finského příjemce porušení zákona
(917/2014, § 200–202), ne jen trapas. Zapnout až tehdy, když je
zajištěno jedno z:
  a) odpovědi se denně ručně zapisují (sloupec „Odpověděl“ v tabulce, odhlášení
     do config.NEVER_CONTACT_EMAILS), nebo
  b) odpovědi chodí do Gmailu, který čte sync_replies (M365_FI_REPLY_TO nebo
     přeposílání ze schránky).
Kontakty z NEVER_CONTACT_EMAILS a řádky s vyplněným „Odpověděl“ se vynechávají
vždy.

Čisté funkce (výběr kandidátů, sestavení zprávy) nesahají na síť — testuje je
test_finsko.py.
"""
import os
import smtplib
import time
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate, make_msgid

from config import NEVER_CONTACT_EMAILS
from email_template import FI_ODHLASENI, generate_followup_fi
from industries import market_of


def followupy_zapnute() -> bool:
    """Oba přepínače musí být výslovně true."""
    return (os.environ.get("FI_ENABLED", "").strip().lower() == "true"
            and os.environ.get("FI_FOLLOWUPS_ENABLED", "").strip().lower() == "true")


def _datum(text: str):
    text = (text or "").strip()
    if not text:
        return None
    try:
        return datetime.strptime(text, "%d.%m.%Y %H:%M" if " " in text else "%d.%m.%Y")
    except ValueError:
        return None


def kandidati_fi(records: list, final: bool = False, days: int = None, max_days: int = None,
                 ted: datetime = None) -> list:
    """Finské kontakty pro připomínku.

    final=False: Stav „osloveno“, první mail před `days`–`max_days` dny (5–30).
    final=True:  Stav „follow_up_odesl“, první připomínka před 9–45 dny.
    Vždy bez odpovědi a mimo NEVER_CONTACT_EMAILS. Horní hranice ze stejného
    důvodu jako u české větve: text mluví o nedávno poslané ukázce.
    """
    ted = ted or datetime.now()
    days = days if days is not None else (9 if final else 5)
    max_days = max_days if max_days is not None else (45 if final else 30)
    stav_chci = "follow_up_odesl" if final else "osloveno"
    sloupec = "Datum follow-up" if final else "Datum emailu"
    nikdy = {e.lower() for e in NEVER_CONTACT_EMAILS}
    out = []
    for r in records:
        if market_of(r.get("Odvětví", "")) != "fi":
            continue
        if (r.get("Stav") or "").strip() != stav_chci:
            continue
        if (r.get("Odpověděl") or "").strip():
            continue
        email = (r.get("Email") or "").strip()
        if not email or email.lower() in nikdy:
            continue
        datum = _datum(r.get(sloupec, ""))
        if not datum:
            continue
        if not (ted - timedelta(days=max_days) <= datum < ted - timedelta(days=days)):
            continue
        out.append({
            "name": r.get("Název", ""),
            "email": email,
            "demo_url": r.get("Demo URL", ""),
            "industry": r.get("Odvětví", ""),
            "days_ago": (ted - datum).days,
        })
    out.sort(key=lambda x: x["days_ago"], reverse=True)
    return out


def sestav_zpravu(kontakt: dict, user: str, final: bool = False, reply_to: str = ""):
    """MIME zpráva finské připomínky (bez odeslání)."""
    from send_drafts import _od_koho
    subject, plain, html = generate_followup_fi(kontakt["name"], kontakt["demo_url"], final=final)
    msg = MIMEMultipart("alternative")
    msg["To"] = kontakt["email"]
    msg["From"] = _od_koho(user)
    msg["Subject"] = subject
    if (reply_to or "").strip():
        msg["Reply-To"] = reply_to.strip()
    msg["Date"] = formatdate(localtime=False)
    msg["Message-ID"] = make_msgid(domain=user.split("@")[-1])
    msg["List-Unsubscribe"] = "<mailto:" + user + "?subject=" + FI_ODHLASENI + ">"
    msg.attach(MIMEText(plain, "plain", "utf-8"))
    msg.attach(MIMEText(html, "html", "utf-8"))
    return msg


def _odesli(msg, user: str, pwd: str) -> None:
    with smtplib.SMTP("smtp.office365.com", 587, timeout=60) as smtp:
        smtp.ehlo()
        smtp.starttls()
        smtp.ehlo()
        smtp.login(user, pwd)
        smtp.send_message(msg)


def spust(sheet, records: list, send: bool = False, limit: int = 5, delay: int = 45) -> int:
    """Pošle finské připomínky (nejvýš `limit` prvních a `limit` posledních).

    Vrací počet odeslaných. Bez obou přepínačů nedělá nic (ani nevypisuje
    kandidáty), takže ostatní běhy vypadají stejně jako dřív.
    """
    if not followupy_zapnute():
        return 0
    from send_drafts import _fi_account
    from sheets import mark_followup_sent, mark_followup2_sent
    ucet = _fi_account()
    reply_to = os.environ.get("M365_FI_REPLY_TO", "")
    odeslano = 0
    for final, oznac, popis in ((False, mark_followup_sent, "1. připomínka"),
                                (True, mark_followup2_sent, "poslední zpráva")):
        kandidati = kandidati_fi(records, final=final)
        if limit and len(kandidati) > limit:
            kandidati = kandidati[:limit]
        print(f"\n🇫🇮 Finsko – {popis}: {len(kandidati)} kontaktů")
        for k in kandidati:
            print(f"  • {k['name']} <{k['email']}> – před {k['days_ago']} dny")
        if not send or not kandidati:
            continue
        if not ucet:
            print("  ⏸️  Finská schránka není nastavená (M365_FI_PASSWORD) – nic neposílám.")
            continue
        user, pwd = ucet
        for k in kandidati:
            try:
                _odesli(sestav_zpravu(k, user, final=final, reply_to=reply_to), user, pwd)
            except smtplib.SMTPAuthenticationError as e:
                print(f"  ⚠️  Přihlášení finské schránky selhalo ({e}) – končím.")
                return odeslano
            except Exception as e:
                print(f"  ⚠️  Chyba pro {k['name']}: {e}")
                continue
            oznac(sheet, k["email"])
            odeslano += 1
            print(f"  ✅ {popis} → {k['email']} | {k['name']}")
            time.sleep(delay)
    return odeslano
