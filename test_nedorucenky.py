"""python3 test_nedorucenky.py — texty vychází ze skutečných zpráv z 18.–28. 11. 2026."""
import sys
from nedorucenky import je_nedorucenka, rozbor_nedorucenky, je_automaticka_odpoved

K = {"info@medicinman.info", "stepanka.malisova@kzcr.eu", "hotel_primula@o2active.cz",
     "linajova.jana@tiscali.cz", "klient@gmail.com", "nekdo@firma.cz"}
chyby = 0
def ok(podm, popis):
    global chyby
    if not podm:
        chyby += 1; print("CHYBA:", popis)

ok(je_nedorucenka("MAILER-DAEMON@mxavas13.forpsi.com", "failure notice"), "forpsi daemon")
ok(je_nedorucenka("postmaster@kzcr.eu", "Undeliverable: Zákazníci vás hledají na Googlu"), "exchange NDR")
ok(je_nedorucenka("mailer-daemon@quick.cz", "Rejected: Odpovědi na e-maily připravené za vás"), "quick.cz")
ok(not je_nedorucenka("Jana Nováková <jana@firma.cz>", "Re: Připravil jsem vám ukázku webu"), "běžná odpověď")
ok(not je_nedorucenka("info@vetnac.cz", "Automatická odpověď: Váš nový web je hotový"), "autoodpověď není NDR")

r = rozbor_nedorucenky("Hi. This is the qmail-send program at mxavas13.forpsi.com.\nI'm afraid I wasn't able "
                       "to deliver your message to the following addresses.\nThis is a permanent error; I've given up.\n"
                       "<info@medicinman.info>:\nuser is over quota", K)
ok(r == {"info@medicinman.info": "trvala"}, f"over quota → trvala ({r})")
r = rozbor_nedorucenky("Doručení těmto příjemcům nebo skupinám se nepodařilo:\nstepanka.malisova@kzcr.eu\n"
                       "E-mailovou adresu, kterou jste zadali, se nepovedlo najít.", K)
ok(r == {"stepanka.malisova@kzcr.eu": "trvala"}, f"adresa nenalezena ({r})")
r = rozbor_nedorucenky("Your message to <hotel_primula@o2active.cz> was automatically rejected:\n"
                       "Quota exceeded (mailbox for user is full)", K)
ok(r == {"hotel_primula@o2active.cz": "trvala"}, f"plná schránka ({r})")
r = rozbor_nedorucenky("Delivery has failed to these recipients: klient@gmail.com\n550 5.7.1 [2a01:111::] Gmail has detected "
                       "that this message is not RFC 5322 compliant: 'From' header is missing.", K)
ok(r == {"klient@gmail.com": "odmitnuto"}, f"naše chyba hlavičky → odmítnuto, ne mrtvá adresa ({r})")
r = rozbor_nedorucenky("nekdo@firma.cz: 554 5.7.1 Service unavailable; Client host blocked using Spamhaus", K)
ok(r == {"nekdo@firma.cz": "odmitnuto"}, f"blacklist → odmítnuto ({r})")
r = rozbor_nedorucenky("Delivery is delayed to nekdo@firma.cz. 451 4.4.1 Will try again later.", K)
ok(r == {"nekdo@firma.cz": "docasna"}, f"zpoždění → dočasná ({r})")
r = rozbor_nedorucenky("550 5.1.1 uzivatel@jinde.cz user unknown; reported by matyas@strankyprovas.cz", K)
ok(r == {}, f"neznámá adresa se neoznačuje ({r})")

ok(je_automaticka_odpoved("Automatická odpověď: Váš nový web je hotový – podívejte se"), "CZ autoodpověď")
ok(je_automaticka_odpoved("Re: ukázka", auto_submitted="auto-replied"), "hlavička Auto-Submitted")
ok(je_automaticka_odpoved("Out of office until Monday"), "OOO")
ok(not je_automaticka_odpoved("Re: Připomínám – demo stránka", auto_submitted="no"), "skutečná odpověď")
ok(not je_automaticka_odpoved("Dobrý den, děkuji za nabídku"), "skutečná odpověď bez Re")
print("chyb:", chyby); sys.exit(1 if chyby else 0)
