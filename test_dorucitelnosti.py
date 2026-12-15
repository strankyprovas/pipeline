#!/usr/bin/env python3
"""Zkouška doručitelnosti: z KAŽDÉ odesílací schránky pošle jeden mail na zadané adresy.

Slouží k ověření, kam maily padají (doručená / spam) a jestli sedí SPF, DKIM
a DMARC — v Gmailu přes „Zobrazit originál". Nesahá na Google token, jede jen
přes M365 SMTP, takže nepotřebuje zámek `google-oauth-token`.

    python3 test_dorucitelnosti.py --komu a@gmail.com,b@seznam.cz
"""
import argparse
import os
import smtplib
import sys
import time
from email.mime.text import MIMEText
from email.utils import formataddr, formatdate, make_msgid


def schranky():
    """Unikátní (user, heslo) ze stejných secretů, jaké používá send_drafts.py."""
    ucty, videne = [], set()
    u, p = os.environ.get("M365_SMTP_USER"), os.environ.get("M365_SMTP_PASS")
    if u and p:
        ucty.append((u, p)); videne.add(u.lower())
    for kus in os.environ.get("M365_ACCOUNTS", "").split("|"):
        casti = kus.strip().split(":")
        if len(casti) >= 3 and casti[-1].strip().isdigit():
            casti = casti[:-1]          # poslední díl je váha v rotaci
        if len(casti) < 2:
            continue
        u, p = casti[0].strip(), ":".join(casti[1:])
        if u and p and u.lower() not in videne:
            ucty.append((u, p)); videne.add(u.lower())
    return ucty


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--komu", required=True, help="adresy příjemců oddělené čárkou")
    ap.add_argument("--jen-sk", action="store_true",
                    help="poslat JEN ze slovenské schránky (M365_SK_USER / M365_SK_PASSWORD)")
    ap.add_argument("--jen-fr", action="store_true",
                    help="poslat JEN z francouzské schránky (M365_FR_USER / M365_FR_PASSWORD)")
    ap.add_argument("--jen-se", action="store_true",
                    help="poslat JEN ze švédské schránky (M365_SE_USER / M365_SE_PASSWORD)")
    ap.add_argument("--jen-fi", action="store_true",
                    help="poslat JEN z finské schránky (M365_FI_USER / M365_FI_PASSWORD)")
    args = ap.parse_args()
    komu = [a.strip() for a in args.komu.split(",") if "@" in a]
    if args.jen_fi:
        # Finská schránka je mimo všechny ostatní účty. Zkouška nezávisí na
        # FI_ENABLED: pouští se ručně PŘED zapnutím větve.
        from config import FI_SENDER_EMAIL
        fi_u = (os.environ.get("M365_FI_USER") or FI_SENDER_EMAIL).strip()
        fi_p = os.environ.get("M365_FI_PASSWORD") or ""
        ucty = [(fi_u, fi_p)] if fi_p else []
    elif args.jen_se:
        # Švédská schránka je mimo všechny ostatní účty. Zkouška nezávisí na
        # SE_ENABLED: pouští se ručně PŘED zapnutím větve.
        from config import SE_SENDER_EMAIL
        se_u = (os.environ.get("M365_SE_USER") or SE_SENDER_EMAIL).strip()
        se_p = os.environ.get("M365_SE_PASSWORD") or ""
        ucty = [(se_u, se_p)] if se_p else []
    elif args.jen_fr:
        # Francouzská schránka je mimo českou rotaci i mimo slovenský účet.
        # Zkouška nezávisí na FR_ENABLED: pouští se ručně PŘED zapnutím větve.
        from config import FR_SENDER_EMAIL
        fr_u = (os.environ.get("M365_FR_USER") or FR_SENDER_EMAIL).strip()
        fr_p = os.environ.get("M365_FR_PASSWORD") or ""
        ucty = [(fr_u, fr_p)] if fr_p else []
    elif args.jen_sk:
        # Slovenská schránka je mimo českou rotaci, proto má vlastní přepínač.
        sk_u = (os.environ.get("M365_SK_USER") or "info@strankyprevas.sk").strip()
        sk_p = os.environ.get("M365_SK_PASSWORD") or ""
        ucty = [(sk_u, sk_p)] if sk_p else []
    else:
        ucty = schranky()
    if not ucty or not komu:
        print("Chybí odesílací schránky (secrets) nebo příjemci.")
        return 1

    chyb = 0
    for user, pwd in ucty:
        for adresa in komu:
            telo = (
                "Dobrý den,\n\n"
                f"tohle je zkušební zpráva odeslaná ze schránky {user}.\n"
                "Slouží jen k ověření, že pošta z této adresy dorazí v pořádku.\n\n"
                "Hezký den\nMatyáš Vrba\nStránkyProVás\n"
            )
            msg = MIMEText(telo, "plain", "utf-8")
            msg["Subject"] = f"Zkouška doručení ze schránky {user}"
            msg["From"] = formataddr(("Matyáš Vrba", user), charset="utf-8")
            msg["To"] = adresa
            if not args.jen_sk and not args.jen_fr and not args.jen_se and not args.jen_fi:
                msg["Reply-To"] = os.environ.get("M365_REPLY_TO", "matyas@strankyprovas.cz")
            msg["Date"] = formatdate(localtime=False)
            msg["Message-ID"] = make_msgid(domain=user.split("@")[-1])
            try:
                with smtplib.SMTP("smtp.office365.com", 587, timeout=60) as smtp:
                    smtp.ehlo(); smtp.starttls(); smtp.ehlo()
                    smtp.login(user, pwd)
                    smtp.send_message(msg)
                print(f"✉️  {user}: odesláno")
            except Exception as e:
                chyb += 1
                print(f"❌ {user}: {type(e).__name__}: {str(e)[:160]}")
            time.sleep(8)
    print(f"Hotovo. Schránek: {len(ucty)}, příjemců: {len(komu)}, chyb: {chyb}.")
    return 1 if chyb else 0


if __name__ == "__main__":
    sys.exit(main())
