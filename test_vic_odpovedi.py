"""Změny z 25. 12. 2026: vypnutý asistent, jen osobní maily, připomínky přes M365.
Spuštění: python3 test_vic_odpovedi.py (bez sítě)."""
import os
import smtplib
from datetime import datetime, timedelta

os.environ.pop("ASISTENT_ENABLED", None)
os.environ.pop("ANTHROPIC_API_KEY", None)

import check_followups as cf
import kampan
import send_drafts as sd
from email_template import generate_email

# asistent vypnutý, weby jedou dál
assert kampan.vyber_kampan("penzion", "ok_web") == ""
assert kampan.vyber_kampan("penzion", "spatny_web") == "web"
assert kampan.vyber_kampan("masaze", "bez_webu") == "web"
assert sd._je_asistent("Odpovědi zákazníkům e-shopu připravené za vás")
assert not sd._je_asistent("Re: Odpovědi zákazníkům e-shopu připravené za vás")
assert not sd._je_asistent("Kavárna – připravil jsem vám ukázku webu")

# vždy osobní verze, bez ohledu na příjemce
for i in range(12):
    m = generate_email({"name": "Kavárna Test", "email": f"a{i}@test.cz", "city": "Brno", "website": "",
                        "demo_url": "https://strankyprovas.github.io/kavarny/test/", "industry": "kavarna"})
    assert m["framing"] == "osobní" and "tým StránkyProVás" not in m["body"], m["body"]

# asistentovi se nepřipomíná, webům ano
ted = datetime.now()
r = lambda e, v, **k: {"Email": e, "Název": e, "AB Varianta": v, "Odvětví": "kavarna", "Demo URL": "https://x.cz/", **k}
cf._records = lambda s: [
    r("w@x.cz", "osobní", Stav="osloveno", **{"Datum emailu": (ted - timedelta(days=7)).strftime("%d.%m.%Y %H:%M")}),
    {**r("bez@x.cz", "osobní", Stav="osloveno", **{"Datum emailu": (ted - timedelta(days=7)).strftime("%d.%m.%Y %H:%M")}), "Název": ""},
    r("a@x.cz", "asistent-eshop", Stav="osloveno", **{"Datum emailu": (ted - timedelta(days=7)).strftime("%d.%m.%Y %H:%M")}),
    r("w2@x.cz", "agentura", Stav="follow_up_odesl", **{"Datum follow-up": (ted - timedelta(days=12)).strftime("%d.%m.%Y")}),
    r("a2@x.cz", "asistent", Stav="follow_up_odesl", **{"Datum follow-up": (ted - timedelta(days=12)).strftime("%d.%m.%Y")})]
assert [c["email"] for c in cf.get_followup_candidates(None)] == ["w@x.cz"]
assert [c["email"] for c in cf.get_followup2_candidates(None)] == ["w2@x.cz"]

# poslední zpráva: žádné „stáhneme“, sender ji pořád pozná jako outreach
for v in ("osobní", "agentura"):
    p, t, h = cf.make_followup2_body({"name": "Kavárna", "demo_url": "https://x.cz/", "framing": v, "industry": "kavarna"})
    assert "stáhneme" not in p + t + h and "https://x.cz/" in t and "https://x.cz/" in h
    assert sd._je_outreach(p)
    print(p, "\n", t, "\n---")

# připomínka jde přes M365 s čitelným From
poslano = []
class S:
    def __init__(s, *a, **k): pass
    def __enter__(s): return s
    def __exit__(s, *a): pass
    def starttls(s): pass
    def login(s, u, p): poslano.append(u)
    def send_message(s, m): poslano.append(m)
smtplib.SMTP = S
os.environ.update(M365_SMTP_USER="matyas@strankyprovas.cz", M365_SMTP_PASS="x")
cf._send_email_now(None, "k@x.cz", "Předmět", "text", "<p>text</p>")
assert poslano[0] == "matyas@strankyprovas.cz" and "<matyas@strankyprovas.cz>" in poslano[1]["From"]
assert len(poslano[1].get_all("From")) == 1 and poslano[1]["To"] == "k@x.cz"
print("OK")
