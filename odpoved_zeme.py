"""Odpověď klientovi ze schránky dané země (Slovensko, Francie, Švédsko, Finsko).

Konektor Outlooku umí psát jen jako matyas@strankyprovas.cz. Když na
slovenský, francouzský, švédský nebo finský outreach někdo odpoví a my mu
chceme odepsat, musí odpověď odejít ze stejné schránky, ze které šel první
mail (info@strankyprevas.sk, contact@sitespourvous.fr,
kontakt@hemsidorfordig.se, info@verkkosivutsinulle.fi). Tenhle skript ji pošle
přes M365 SMTP dané schránky; kopie zůstane v Odeslané poště té schránky.

Text se předává v base64 (víceřádkový text přes workflow_dispatch),
odstavce oddělené prázdným řádkem. Odkazy piš jako <a href="...">text</a>.

Použití:
  python3 odpoved_zeme.py --zeme fr --komu x@y.fr --predmet "Re: ..." \
      --telo-b64 ... [--in-reply-to "<id@host>"] [--nanecisto]
"""
import argparse
import base64
import html
import os
import re
import smtplib
import sys
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid

SCHRANKY = {
    "sk": ("M365_SK_USER", "info@strankyprevas.sk", "M365_SK_PASSWORD"),
    "fr": ("M365_FR_USER", "contact@sitespourvous.fr", "M365_FR_PASSWORD"),
    "se": ("M365_SE_USER", "kontakt@hemsidorfordig.se", "M365_SE_PASSWORD"),
    "fi": ("M365_FI_USER", "info@verkkosivutsinulle.fi", "M365_FI_PASSWORD"),
}
JMENO = "Matyáš Vrba"
POVOLENE_TAGY = re.compile(r"&lt;(/?)(a|b|strong|i|em|br)(\s+href=&quot;(https://[^&\s]+)&quot;)?\s*/?&gt;")


def _odstavec_html(text):
    """Escapuje text a vrátí zpět jen pár bezpečných tagů (odkazy https, tučné, kurzíva)."""
    esc = html.escape(text)

    def zpet(m):
        lomitko, tag, _, href = m.groups()
        if tag == "a" and not lomitko:
            return f'<a href="{href}">' if href else ""
        return f"<{lomitko}{tag}>"
    return POVOLENE_TAGY.sub(zpet, esc).replace("\n", "<br>")


def sestav(zeme, komu, predmet, telo, in_reply_to=""):
    _, vychozi, _ = SCHRANKY[zeme]
    od = (os.environ.get(SCHRANKY[zeme][0]) or vychozi).strip()
    odstavce = [o.strip() for o in re.split(r"\n\s*\n", telo.strip()) if o.strip()]
    if not odstavce:
        raise ValueError("Prázdný text odpovědi.")
    msg = EmailMessage()
    msg["From"] = formataddr((JMENO, od))
    msg["To"] = komu
    msg["Subject"] = predmet
    msg["Date"] = formatdate(localtime=True)
    msg["Message-ID"] = make_msgid(domain=od.split("@")[1])
    if in_reply_to:
        irt = in_reply_to.strip()
        if not irt.startswith("<"):
            irt = f"<{irt}>"
        msg["In-Reply-To"] = irt
        msg["References"] = irt
    prosty = re.sub(r"<[^>]+>", "", "\n\n".join(odstavce))
    msg.set_content(prosty)
    msg.add_alternative(
        "<html><body>" + "".join(f"<p>{_odstavec_html(o)}</p>" for o in odstavce) + "</body></html>",
        subtype="html")
    return msg, od


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--zeme", required=True, choices=sorted(SCHRANKY))
    ap.add_argument("--komu", required=True)
    ap.add_argument("--predmet", required=True)
    ap.add_argument("--telo-b64", required=True)
    ap.add_argument("--in-reply-to", default="")
    ap.add_argument("--nanecisto", action="store_true", help="jen vypíše zprávu, nic neposílá")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"[^@\s,;]+@[^@\s,;]+\.[^@\s,;]+", a.komu.strip()):
        sys.exit("Neplatný příjemce (jedna adresa).")
    telo = base64.b64decode(a.telo_b64).decode("utf-8")
    msg, od = sestav(a.zeme, a.komu.strip(), a.predmet.strip(), telo, a.in_reply_to)
    if a.nanecisto:
        print(msg.as_string())
        return
    heslo = os.environ.get(SCHRANKY[a.zeme][2]) or ""
    if not heslo:
        sys.exit(f"Chybí heslo schránky {od}.")
    with smtplib.SMTP("smtp.office365.com", 587, timeout=60) as s:
        s.ehlo(); s.starttls(); s.ehlo()
        s.login(od, heslo)
        s.send_message(msg)
    print(f"✉️  odpověď odeslána z {od} → {a.komu.strip()} ({a.predmet.strip()})")


if __name__ == "__main__":
    main()
