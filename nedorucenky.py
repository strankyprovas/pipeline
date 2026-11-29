"""Rozpoznání nedoručenek a automatických odpovědí v příchozí poště.

Proč: vrácené maily nikdo nezpracovával. Na mrtvou adresu tak šly ještě dvě
připomínky a každý další odraz kazí pověst odesílací domény. Automatické
odpovědi („jsem na dovolené“, „děkujeme za zprávu“) se zase počítaly jako
odpověď klienta, takže kontakt vypadl z připomínek a nafukoval odezvu.

Funkce tady jsou čisté (bez Gmailu a Sheetu), aby šly testovat:
    je_nedorucenka(od, predmet)        → bool
    rozbor_nedorucenky(text, kandidati) → {adresa: "trvala" | "docasna" | "odmitnuto"}
    je_automaticka_odpoved(predmet, auto_submitted, od) → bool
"""
import re

_OD_DAEMON = re.compile(r"mailer-daemon|postmaster@|mail delivery (sub)?system|"
                        r"microsoftexchange|no-?reply@.*(bounce|delivery)", re.I)
_PREDMET_NDR = re.compile(
    r"undeliverable|undelivered|failure notice|delivery status notification|"
    r"delivery (has )?failed|returned mail|mail delivery failed|rejected:|"
    r"nedoručiteln|nedoručeno|nelze doručit|zpráva nebyla doručena", re.I)

# Adresa neexistuje nebo schránka nefunguje → dál neposílat.
_TRVALA = re.compile(
    r"5\.1\.[0-9]|5\.2\.1|5\.4\.[14]|user unknown|unknown user|no such user|"
    r"does not exist|doesn'?t exist|address not found|recipient not found|"
    r"mailbox unavailable|mailbox not found|invalid recipient|account (is )?disabled|"
    r"nepoved?lo najít|neexistuje|nebyl[ao]? nalezen|adresa nenalezena|"
    r"host or domain name not found|domain not found|nxdomain|this is a permanent error", re.I)
# Plná schránka: zprávy tam nikdo nečte, připomínka nemá smysl.
_PLNA = re.compile(r"5\.2\.2|over quota|quota exceeded|mailbox (is )?full|"
                   r"schránka je plná|překročen[aá] kvóta", re.I)
# Odmítnuto kvůli nám (formát, pověst, filtr) → adresa je živá, kontakt
# neoznačovat jako mrtvý. Tohle je signál k opravě na naší straně.
_ODMITNUTO = re.compile(
    r"5\.7\.[0-9]+|not rfc ?5322|spam|blocked|blacklist|policy|reputation|"
    r"dmarc|spf|dkim|rejected due to|content rejected|message rejected", re.I)
_DOCASNA = re.compile(r"\b4\.[0-9]\.[0-9]+\b|temporar|try again later|delayed|"
                      r"doručení se zpozdilo|dočasn", re.I)

_ADRESA = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")

_AUTO_PREDMET = re.compile(
    r"^\s*(automatick[áa] odpov[ěe][ďd]|automatic reply|auto(matic)?[- ]?reply|autoreply|"
    r"out of office|mimo kancel[áa][řr]|nep[řr][íi]tomnost|dovolen[áa]|"
    r"potvrzen[íi] p[řr]ijet[íi]|d[ěe]kujeme za (va[šs]i )?zpr[áa]vu)", re.I)


def je_nedorucenka(od: str, predmet: str) -> bool:
    return bool(_OD_DAEMON.search(od or "") or _PREDMET_NDR.search(predmet or ""))


def rozbor_nedorucenky(text: str, kandidati) -> dict:
    """Najde v těle nedoručenky adresy, které známe, a určí druh selhání.

    kandidati = množina adres (malými písmeny), kterým jsme psali. Jiné adresy
    v textu (naše vlastní, postmaster…) se ignorují.
    """
    t = text or ""
    nalezene = {a.lower().strip(".") for a in _ADRESA.findall(t)} & set(kandidati)
    if not nalezene:
        return {}
    if _ODMITNUTO.search(t) and not _TRVALA.search(t):
        druh = "odmitnuto"
    elif _TRVALA.search(t) or _PLNA.search(t):
        druh = "trvala"
    elif _DOCASNA.search(t):
        druh = "docasna"
    else:
        # Nedoručenka bez rozpoznaného důvodu: bezpečnější je dál neposílat.
        druh = "trvala"
    return {a: druh for a in nalezene}


def je_automaticka_odpoved(predmet: str = "", auto_submitted: str = "", od: str = "") -> bool:
    a = (auto_submitted or "").strip().lower()
    if a and a != "no":
        return True
    if _OD_DAEMON.search(od or ""):
        return True
    return bool(_AUTO_PREDMET.search(predmet or ""))
