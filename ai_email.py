"""
AI personalizovaný cold email generátor.
Používá Claude Haiku k vytvoření unikátního emailu pro každou restauraci
na základě konkrétních technických problémů webu.
Fallback na email_template.generate_email() pokud API selže.
"""
import os
import random
import hashlib
import anthropic
from email_template import generate_email, industry_subpage, SENDER_NAME, SENDER_COMPANY, SENDER_WEBSITE
from config import PIXEL_BASE_URL
from industries import get_industry, market_of

# A/B varianty předmětů – testujeme různé přístupy
# A = zvědavost, B = hodnota, C = problém
SUBJECT_VARIANTS = {
    "bez_webu": {
        "A": lambda name, domain: f"{name} – připravil jsem vám ukázku webu",
        "B": lambda name, domain: "Váš nový web je hotový – podívejte se",
        "C": lambda name, domain: "Zákazníci vás hledají na Googlu a nenajdou vás",
    },
    "spatny_web": {
        "A": lambda name, domain: f"{name} – připravil jsem vám ukázku nového webu",
        "B": lambda name, domain: "Váš nový web je hotový – podívejte se",
        "C": lambda name, domain: "Zákazníci vás hledají na Googlu – co najdou?",
    },
}


def pick_subject_variant(category: str, name: str, domain: str) -> tuple[str, str]:
    """Vrátí (subject, varianta) – náhodně vybere A/B/C."""
    variants = SUBJECT_VARIANTS.get(category, SUBJECT_VARIANTS["spatny_web"])
    variant_key = random.choice(list(variants.keys()))
    subject = variants[variant_key](name, domain)
    return subject, variant_key


def _tracking_pixel_html(slug: str) -> str:
    """Vrátí HTML tracking pixelu (funguje pro Outlook/Apple Mail, ne pro Gmail)."""
    if not PIXEL_BASE_URL or not slug:
        return ""
    return f'<img src="{PIXEL_BASE_URL}?slug={slug}" width="1" height="1" style="border:0;overflow:hidden" alt="">'


def _click_tracking_url(slug: str, demo_url: str) -> str:
    """Wraps demo_url přes Apps Script redirect – spolehlivě loguje kliknutí i v Gmailu."""
    if not PIXEL_BASE_URL or not slug or not demo_url:
        return demo_url
    from urllib.parse import urlencode
    return f"{PIXEL_BASE_URL}?{urlencode({'slug': slug, 'redirect': demo_url})}"

ANTHROPIC_API_KEY = os.environ.get("ANTHROPIC_API_KEY", "")

# Problémy webu → čitelný popis pro prompt
def _format_reasons(reasons: list[str]) -> str:
    """Přeloží seznam technických reasons do čitelné češtiny pro prompt."""
    cleaned = []
    for r in reasons:
        # Odstraň emoji ikony ze začátku
        r = r.lstrip("❌✓~👁️ ").strip()
        if r:
            cleaned.append(r)
    if not cleaned:
        return "web má technické problémy"
    return ", ".join(cleaned[:3])  # max 3 problémy, aby prompt nebyl moc dlouhý


def generate_ai_email(restaurant: dict, demo_url: str = "", city: str = "Praha") -> dict:
    """
    Vygeneruje personalizovaný cold email pomocí Claude Haiku.
    Při selhání API vrátí fallback z email_template.generate_email().
    """
    # Slovensko: AI personalizace je VYPNUTÁ bez ohledu na klíč — prompt je
    # český a model by mohl vrátit český nebo míchaný text. Jde pevná
    # slovenská šablona z email_template.generate_email_sk().
    # Francie stejně: jen pevná šablona generate_email_fr().
    # Švédsko stejně: jen pevná šablona generate_email_se().
    # Finsko stejně: jen pevná šablona generate_email_fi().
    if market_of(restaurant.get("industry", "")) != "cz":
        return generate_email(restaurant, demo_url=demo_url, city=city)

    if not ANTHROPIC_API_KEY:
        return generate_email(restaurant, demo_url=demo_url, city=city)

    name = restaurant.get("name", "")
    website = restaurant.get("website", "")
    category = restaurant.get("category", "bez_webu")
    rating = restaurant.get("rating", 0)
    reviews_count = restaurant.get("reviews_count", 0)
    reasons = restaurant.get("reasons", [])
    price_level = restaurant.get("price_level", 0)
    opening_hours = restaurant.get("opening_hours", [])
    industry_key = restaurant.get("industry", "restaurace")
    ind = get_industry(industry_key)
    ind_name = ind.get("name_cs", "restaurace")  # "kavárny", "penziony"...

    domain = website.replace("https://", "").replace("http://", "").rstrip("/") if website else ""
    problems_text = _format_reasons(reasons)

    # A/B výběr předmětu.
    # U masáží běží od 14. 9. 2026 A/B test ŠABLON (klasik/retro/ultra,
    # viz generator.py) a do sloupce „AB Varianta" se zapisuje šablona.
    # Předmět proto fixujeme na vítěze testu předmětů (A: 4,1 % ▲,
    # report 1. 9.) — kdyby se losovaly obě dimenze naráz, 3×3 kombinace
    # rozdrobí vzorek a test nikdy nedoběhne k závěru.
    if industry_key == "masaze":
        variants = SUBJECT_VARIANTS.get(category, SUBJECT_VARIANTS["spatny_web"])
        klic = sorted(variants.keys())[0]  # varianta A
        subject, ab_variant = variants[klic](name, domain), klic
    else:
        subject, ab_variant = pick_subject_variant(category, name, domain)

    # Doplňkový kontext z Google Maps
    extra_context_parts = []
    if reviews_count >= 100:
        extra_context_parts.append(f"aktivní zákaznická základna ({reviews_count} recenzí)")
    if price_level:
        price_map = {1: "nízká (€)", 2: "střední (€€)", 3: "vyšší (€€€)", 4: "prémiová (€€€€)"}
        extra_context_parts.append(f"cenová kategorie: {price_map.get(price_level, '')}")
    if opening_hours:
        # Zjisti jestli mají sobotu/neděli
        weekend = any("Sobota" in h or "Neděle" in h for h in opening_hours
                      if "Zavřeno" not in h)
        if weekend:
            extra_context_parts.append("otevřeno i o víkendech")
    extra_context = ". ".join(extra_context_parts) + "." if extra_context_parts else ""

    # Prompt pro Claude Haiku – odvětvově specifické texty
    if category == "bez_webu":
        problem_hint = ind.get("email_problem_no_web",
                               "žádné webové stránky přitom 70 % zákazníků hledá online")
        web_context = f"Podnik {name} ({ind_name}) v {city} nemá žádný web."
        if extra_context:
            web_context += f" {extra_context}"
    else:
        problem_hint = ind.get("email_problem_bad_web", problems_text) if not problems_text else problems_text
        web_context = (
            f"Web podniku {name} ({ind_name}, {domain}) má problémy: {problems_text}. "
            f"Podnik má {rating}/5 hvězd a {reviews_count} recenzí na Google."
        )
        if extra_context:
            web_context += f" {extra_context}"

    demo_line = f"\n- Demo URL: {demo_url}" if demo_url else ""
    extra_line = f"\n- Zajímavé detaily o podniku k zmínění: {extra_context}" if extra_context else ""

    # Portfolio reference podle odvětví
    INDUSTRY_PORTFOLIO = {
        "restaurace":  "piavarestaurace.cz a padthairestaurace.cz, aktuálně připravujeme web pro grasehaus.cz",
        "kavarna":     "piavarestaurace.cz (kavárna/bistro) a padthairestaurace.cz, aktuálně připravujeme web pro grasehaus.cz",
        "penzion":     "jakubsojka.cz (poradenství) a piavarestaurace.cz, aktuálně připravujeme weby pro penzionyv regionu",
        "kadernictvi": "piavarestaurace.cz a strankyprovas.github.io/kadernictvi (ukázky pro kadeřnictví)",
        "kosmetika":   "piavarestaurace.cz a strankyprovas.github.io/kosmetika (ukázky pro kosmetické salony)",
        "autoservis":  "piavarestaurace.cz a strankyprovas.github.io/autoservis (ukázky pro autoservisy)",
        "masaze":      "piavarestaurace.cz a strankyprovas.github.io/masaze (ukázky pro masážní salony)",
        "zubni":       "jakubsojka.cz (zdravotnictví/poradenství) a strankyprovas.github.io/zubni (ukázky pro zubní ordinace)",
        "psycholog":   "jakubsojka.cz (zdravotnictví/poradenství) a strankyprovas.github.io/psycholog (ukázky pro psychology)",
    }
    portfolio = INDUSTRY_PORTFOLIO.get(industry_key, INDUSTRY_PORTFOLIO["restaurace"])

    # ── A/B FRAMING (50/50, stabilní podle příjemce) ──
    # osobní = "Matyáš + Kryštof" (ich-forma) · agentura = "StránkyProVás, česká
    # webová agentura" (my-forma, bez jmen). Zapisuje se do „AB Varianta".
    _seed = (restaurant.get("email") or domain or name or "").lower()
    osobni = int(hashlib.md5(_seed.encode("utf-8")).hexdigest(), 16) % 2 == 0
    framing = "osobní" if osobni else "agentura"
    signer = SENDER_NAME if osobni else "tým StránkyProVás"
    if osobni:
        odesilatel_line = "Odesílatel: Matyáš Vrba + kamarád Kryštof, firma StránkyProVás (webdesign pro místní podniky)"
        struktura_1 = f'1. Začni: "Dobrý den," → prázdný řádek → odstavec kde se představíš jako Matyáš, zmíníš kamaráda Kryštofa, napíšeš že spolu už několik let děláte moderní weby pro {ind_name} v Česku, a konkrétně zmíníš {name} v {city} + proč jim píšeš ({problem_hint})'
        demo_verb_text = "Pro ukázku jsem rovnou připravil"
        forma_rule = "- Ich-forma jako Matyáš Vrba (mluvíš za sebe a kamaráda Kryštofa)"
    else:
        odesilatel_line = "Odesílatel: StránkyProVás — česká agentura, která už několik let dělá moderní weby pro místní podniky (píše tým, NE konkrétní osoba)"
        struktura_1 = f'1. Začni: "Dobrý den," → prázdný řádek → odstavec kde se představíš jako StránkyProVás, česká agentura, která už několik let dělá moderní weby pro {ind_name} v Česku, a konkrétně zmíníš {name} v {city} + proč jim píšete ({problem_hint}). Piš v množném čísle (my), NEuváděj žádná křestní jména.'
        demo_verb_text = "Pro ukázku jsme rovnou připravili"
        forma_rule = "- My-forma (množné číslo) jménem agentury StránkyProVás; NIKDY neuváděj jména Matyáš ani Kryštof"

    prompt = f"""Napiš krátký cold email v češtině (max 5–8 vět, příjemce čte na mobilu). Drž se této struktury, ale piš stručně:

KONTEXT:
- {odesilatel_line}
- Příjemce: majitel/provozovatel podniku {name} ({ind_name}) v {city}
- {web_context}{demo_line}{extra_line}
- Portfolio: {portfolio}
- Cena: 500 Kč měsíčně – v ceně hosting, správa, úpravy na vyžádání, vše technické

STRUKTURA EMAILU (přesně dodržuj):

{struktura_1}

2. Sekce "Co je teď problém" (nadpis tučně, pak 3–4 odrážky • s konkrétními problémy pro {ind_name})

3. Sekce "Jak to vyřešíme" (nadpis tučně, pak 2–3 odrážky • co konkrétně uděláte)

4. Sekce "Co to přinese" (nadpis tučně, pak 2–3 odrážky • konkrétní přínosy pro jejich byznys)

5. Portfolio + demo odkaz:
"Naše poslední projekty jsou například {portfolio}."
Pokud je demo URL: "{demo_verb_text}, jak by nový web {name} mohl vypadat:\\n→ [demo_url]\\nTexty z ukázky jsou samozřejmě vaše, fotky vyměníme za vaše vlastní."

6. CTA odstavec: Zmíň cenu 500 Kč/měsíc se vším všudy. Nabídni konkrétní termín: "Hodí se vám krátký hovor v úterý nebo ve středu dopoledne? Stačí odpovědět na tento email." Nepiš nic o "zdarma připravit návrh" ani "cenovou nabídku" – ukázku už posíláme a cenu už zmiňujeme. Srdečný tón. 🙂

DŮLEŽITÉ PRAVIDLA:
- Piš KRÁTCE – celý email max 5–8 vět. Příjemce čte na mobilu mezi zákazníky.
{forma_rule}
- Používej správný pád města v češtině (např. "v Ostravě", "v Brně", "v Praze", "v Olomouci" – ne "v Ostrava")
- Název firmy {name} používej přesně jak je, nesklonávej
- NIKDY nepiš "s vašimi fotkami" – jsou to ukázkové fotografie
- Vždy uveď větu o 14denním limitu dema
- Konči konkrétním CTA: nabídni hovor v úterý nebo středu dopoledne
- Podpis NEVKLÁDEJ (bude přidán automaticky)
- Nepiš žádné instrukce ani komentáře
- Napiš jen tělo emailu"""

    try:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=400,
            messages=[{"role": "user", "content": prompt}],
        )
        ai_body = message.content[0].text.strip()

        # Vždy přidej větu o textech a fotkách hned za demo odkazem
        PHOTO_NOTE = "Texty z ukázky jsou samozřejmě vaše, fotky vyměníme za vaše vlastní."
        if demo_url and demo_url in ai_body and PHOTO_NOTE not in ai_body:
            ai_body = ai_body.replace(demo_url, demo_url + "\n" + PHOTO_NOTE)
        elif demo_url and PHOTO_NOTE not in ai_body:
            # Demo odkaz je jinak formátovaný – přidej za poslední řádek s demo_url
            lines = ai_body.split("\n")
            new_lines = []
            for line in lines:
                new_lines.append(line)
                if demo_url in line:
                    new_lines.append(PHOTO_NOTE)
            ai_body = "\n".join(new_lines)

        # Přidej podpis
        sub_url, sub_label = industry_subpage(restaurant.get("industry", "restaurace"))
        signature_plain = f"\nS pozdravem,\n{signer}\n\nCo všechno děláme pro {sub_label}: {sub_url}\n\n--\n{signer}\n{SENDER_COMPANY} | {SENDER_WEBSITE}"
        body = ai_body + signature_plain

        # HTML verze
        slug = restaurant.get("slug", "")
        ai_body_html = ai_body.replace("\n", "<br>")
        if demo_url:
            ai_body_html = ai_body_html.replace(
                demo_url,
                f'<a href="{demo_url}">{demo_url}</a>'
            )
        pixel = _tracking_pixel_html(slug)
        html_body = f"""<div style="font-family: Arial, sans-serif; font-size: 15px; line-height: 1.6; color: #222;">
<p>{ai_body_html}</p>
<p style="font-size:13px;color:#8a8a8a;">Co všechno děláme pro {sub_label}: <a href="{sub_url}" style="color:#8f6230;">{sub_url.replace("https://", "").rstrip("/")}</a></p>
<p style="color:#888; font-size:13px;">--<br>{signer}<br>{SENDER_COMPANY} | <a href="{SENDER_WEBSITE}">{SENDER_WEBSITE}</a></p>
{pixel}
</div>"""

        return {
            "subject": subject,
            "body": body,
            "html_body": html_body,
            "to_name": name,
            "ab_variant": framing,
            "framing": framing,
        }

    except Exception as e:
        print(f"  ⚠️  AI email selhal ({e}), používám fallback šablonu")
        fallback = generate_email(restaurant, demo_url=demo_url, city=city)
        # ab_variant zůstává = framing z template (kvůli čistému A/B vyhodnocení)
        return fallback


if __name__ == "__main__":
    test = {
        "name": "Restaurace U Tellerů",
        "website": "https://utelleru.cz",
        "category": "spatny_web",
        "rating": 4.2,
        "reviews_count": 187,
        "reasons": [
            "❌ Chybí viewport meta – nefunguje na mobilu",
            "❌ Bootstrap 3.x – zastaralý",
            "❌ Tabulkový layout (5 tabulek) – velmi starý web",
        ],
    }
    result = generate_ai_email(
        test,
        demo_url="https://strankyprovas.github.io/restaurace/restaurace-u-telleru/",
        city="Praha"
    )
    print("PŘEDMĚT:", result["subject"])
    print()
    print(result["body"])


# ─────────────────────────────────────────────────────────────────────────────
# AI e-mailový asistent — outreach kampaň
# Od 4. 12. 2026 jen pro dvě cílovky (viz kampan.py): ubytování (obor penzion,
# podniky s dobrým webem) a malé e-shopy (obor eshop). Statické schválené
# texty, bez AI personalizace, bez dema. Nabídka: „přepošlete mi dva tři
# dotazy a ukážu, jak by odpověděl“ místo žádosti o přístup do schránky.
# ─────────────────────────────────────────────────────────────────────────────
# Předmět původní plošné kampaně (11/2026). Nové drafty s ním už nevznikají,
# ale staré ještě můžou ležet ve frontě a chodí na ně odpovědi i nedoručenky.
ASSISTANT_SUBJECT = "Odpovědi na e-maily připravené za vás"

ASSISTANT_SUBJECT_UBYT = "Odpovědi na dotazy hostů připravené za vás"
ASSISTANT_SUBJECT_ESHOP = "Odpovědi zákazníkům e-shopu připravené za vás"

ASSISTANT_URL = "https://strankyprovas.cz/asistent/"
_ASSISTANT_URL_TEXT = "strankyprovas.cz/asistent"

_ASSISTANT_PODPIS = "Hezký den\nMatyáš a Kryštof\nStránkyProVás"

_ASSISTANT_ODSTAVCE = {
    "asistent-ubyt": (
        "Dobrý den,",
        "kolik času vám zabere odpovídání na dotazy hostů? Cena, pes, parkování, "
        "snídaně, storno, pořád dokola.",
        "Jmenuju se Matyáš a s kamarádem Kryštofem nastavujeme menším ubytováním "
        "asistenta, který každý příchozí dotaz přečte a připraví na něj odpověď ve "
        "vašem stylu, rovnou do konceptů ve vaší schránce. Vy ji jen zkontrolujete "
        "a odešlete. U dotazů na termín odpověď předchystá a vy doplníte, jestli "
        "máte volno. Nic se neodesílá samo.",
        "Nemusíte mi věřit naslepo. Přepošlete mi dva nebo tři dotazy, které vám "
        "chodí nejčastěji (klidně bez jmen hostů), a pošlu vám zpátky, jak by na ně "
        "asistent odpověděl. Nic to nestojí a do schránky vám nikdo nesahá.",
        "Kdyby se vám odpovědi líbily, nastavíme vám ho na měsíc zdarma. Víc o něm "
        "je na strankyprovas.cz/asistent.",
    ),
    "asistent-eshop": (
        "Dobrý den,",
        "kolik času vám denně zabere zákaznická pošta? Kde je moje objednávka, jak "
        "vrátit zboží, kdy to bude skladem.",
        "Jmenuju se Matyáš a s kamarádem Kryštofem provozujeme vlastní e-shopy. Na "
        "zákaznickou poštu jsme si postavili asistenta, který každý dotaz přečte "
        "a připraví odpověď ve vašem stylu a podle vašich pravidel pro dopravu, "
        "vrácení a reklamace, rovnou do konceptů ve vaší schránce. Vy ji jen "
        "zkontrolujete a odešlete, nic se neodesílá samo. Teď ho nastavujeme "
        "i dalším obchodům.",
        "Nemusíte mi věřit naslepo. Přepošlete mi dva nebo tři dotazy, které vám "
        "chodí nejčastěji (klidně bez jmen zákazníků), a pošlu vám zpátky, jak by "
        "na ně asistent odpověděl. Nic to nestojí a do schránky vám nikdo nesahá.",
        "Kdyby se vám odpovědi líbily, nastavíme vám ho na měsíc zdarma. Víc o něm "
        "je na strankyprovas.cz/asistent.",
    ),
}

ASSISTANT_SUBJECTS = {
    "asistent-ubyt": ASSISTANT_SUBJECT_UBYT,
    "asistent-eshop": ASSISTANT_SUBJECT_ESHOP,
}


def assistant_email_for_variant(varianta: str, name: str = "") -> dict:
    """Hotový asistentský mail pro variantu 'asistent-ubyt' / 'asistent-eshop'."""
    odstavce = _ASSISTANT_ODSTAVCE[varianta]
    body = "\n\n".join(odstavce) + "\n\n" + _ASSISTANT_PODPIS
    odkaz = f'<a href="{ASSISTANT_URL}">{_ASSISTANT_URL_TEXT}</a>'
    html_body = (
        '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.6;color:#222">'
        + "".join(f"<p>{o.replace(_ASSISTANT_URL_TEXT, odkaz)}</p>" for o in odstavce)
        + "<p>" + _ASSISTANT_PODPIS.replace("\n", "<br>") + "</p>"
        + "</div>"
    )
    return {"subject": ASSISTANT_SUBJECTS[varianta], "body": body, "html_body": html_body,
            "to_name": name, "ab_variant": varianta, "framing": "asistent"}


def generate_assistant_email(restaurant: dict, city: str = "Praha") -> dict:
    """Asistentský mail podle oboru: penzion → 'asistent-ubyt', eshop → 'asistent-eshop'.

    Jiný obor (a celý slovenský trh) asistentskou kampaň nemá → ValueError,
    ať se mail omylem nepošle cílovce, pro kterou text není psaný.
    """
    from kampan import varianta_asistenta
    industry = restaurant.get("industry", "")
    if market_of(industry) == "sk":
        # Pojistka: asistentský mail existuje jen česky, na Slovensko nesmí.
        raise ValueError("Kampaň 'asistent' nemá slovenskou verzi – pro slovenský trh ji nevolat.")
    if market_of(industry) != "cz":
        raise ValueError("Kampaň 'asistent' existuje jen česky – pro jiný trh ji nevolat.")
    varianta = varianta_asistenta(industry)
    if not varianta:
        raise ValueError(f"Kampaň 'asistent' není určená pro obor '{industry}'.")
    return assistant_email_for_variant(varianta, restaurant.get("name", ""))


# ─────────────────────────────────────────────────────────────────────────────
# Kampaň „eshop-web“ (6. 12. 2026): nabídka nového e-shopu na Shopify obchodům
# se zastaralým webem. Bez dema; mail stojí na konkrétním nedostatku, který
# našlo eshop_stav.py. Pevný text, bez AI.
# ─────────────────────────────────────────────────────────────────────────────
ESHOP_WEB_URL = "https://strankyprovas.cz/eshopy/"
_ESHOP_WEB_URL_TEXT = "strankyprovas.cz/eshopy"
_ESHOP_WEB_PODPIS = "S pozdravem\nMatyáš Vrba\nStránkyProVás, tvorba a správa e-shopů"
_ESHOP_WEB_ODHLASENI = ("StránkyProVás · IČ 23572400 · Pokud si další e-maily nepřejete, "
                        "odpovězte „odhlásit“ a víc vás kontaktovat nebudeme.")

# Předmět podle hlavního nedostatku; {kdo} = doména obchodu nebo „Váš e-shop“.
_ESHOP_WEB_PREDMETY = {
    "mobil": "{kdo}: na mobilu přicházíte o objednávky",
    "https": "{kdo}: zákazníkům svítí varování „Nezabezpečeno“",
    "system": "{kdo}: e-shop, který může prodávat víc",
}


def _eshop_web_duvod(klic: str, udaj) -> str:
    """Jeden nedostatek jako část věty po „všiml jsem si, že …“."""
    if klic == "mobil":
        return ("se na telefonu nepřizpůsobí displeji, takže se v něm musí přibližovat "
                "a posouvat do stran")
    if klic == "https":
        return ("neběží na zabezpečeném spojení a prohlížeč u něj zákazníkům ukazuje "
                "varování „Nezabezpečeno“")
    if klic == "pomaly":
        return f"se úvodní stránka načítala asi {udaj} vteřin"
    if klic == "system":
        return f"běží na systému {udaj}, který se už roky nevyvíjí"
    if klic == "paticka":
        return f"má v patičce pořád rok {udaj}"
    return ""


def generate_eshop_web_email(restaurant: dict, duvody: dict) -> dict:
    """Mail kampaně „eshop-web“. `duvody` je výstup eshop_stav.ohodnot_html()."""
    from eshop_stav import PORADI, stoji_za_osloveni
    from kampan import ESHOP_WEB_VARIANTA, _domena
    if not stoji_za_osloveni(duvody or {}):
        raise ValueError("Kampaň 'eshop-web' potřebuje konkrétní nedostatek obchodu.")
    klice = [k for k in PORADI if k in duvody][:2]
    casti = [_eshop_web_duvod(k, duvody[k]) for k in klice]
    domena = _domena(restaurant.get("website", "") or "")
    obchod = f"váš obchod {domena}" if domena else "váš obchod"
    odstavce = (
        "Dobrý den,",
        "jsme StránkyProVás, česká agentura na e-shopy. Stavíme, spravujeme "
        "a optimalizujeme internetové obchody pro obchodníky po celé České republice.",
        f"Při procházení českých e-shopů jsme narazili na {obchod} a všimli jsme si, že "
        + " a ".join(casti) + ". To vás stojí objednávky: většina lidí dnes nakupuje "
        "z telefonu a obchod, který na něm působí staře nebo nedůvěryhodně, zavřou "
        "dřív, než si něco vloží do košíku. Google navíc takové obchody ve "
        "vyhledávání posouvá níž.",
        "Postavíme vám nový e-shop, který prodává:\n"
        "• Najde vás víc lidí. Obchod optimalizujeme tak, aby se zobrazoval na to, co "
        "zákazníci na Googlu opravdu hledají, a produkty dostaneme i do Google Nákupů, "
        "na Heureku a Zboží.cz.\n"
        "• Víc návštěvníků nakoupí. Rychlý obchod, který se na telefonu ovládá jedním "
        "palcem, s platbou kartou i Apple Pay.\n"
        "• O nic nepřijdete. Převedeme produkty i kategorie a napojíme Zásilkovnu, PPL, "
        "Balíkovnu a české faktury.\n"
        "• O nic se nestaráte. Obchod dál spravujeme a vylepšujeme, úpravy, akce "
        "i slevové kódy stačí napsat.",
        "To všechno od 20 000 Kč ročně včetně správy. Obchody, které jsme postavili, "
        "si můžete prohlédnout na strankyprovas.cz/eshopy.",
        "Stačí odpovědět na tento e-mail a zdarma a nezávazně vám připravíme návrh, "
        "jak by váš nový obchod vypadal.",
    )
    body = "\n\n".join(odstavce) + "\n\n" + _ESHOP_WEB_PODPIS + "\n\n" + _ESHOP_WEB_ODHLASENI
    odkaz = f'<a href="{ESHOP_WEB_URL}">{_ESHOP_WEB_URL_TEXT}</a>'
    html_body = (
        '<div style="font-family:Arial,sans-serif;font-size:15px;line-height:1.6;color:#222">'
        + "".join("<p>" + o.replace(_ESHOP_WEB_URL_TEXT, odkaz).replace("\n", "<br>") + "</p>"
                  for o in odstavce)
        + "<p>" + _ESHOP_WEB_PODPIS.replace("\n", "<br>") + "</p>"
        + '<p style="font-size:12px;color:#9a9a9a;margin-top:18px;border-top:1px solid #eee;'
          f'padding-top:12px;">{_ESHOP_WEB_ODHLASENI}</p>'
        + "</div>"
    )
    predmet = _ESHOP_WEB_PREDMETY.get(klice[0], _ESHOP_WEB_PREDMETY["system"])
    return {"subject": predmet.format(kdo=domena or "Váš e-shop"),
            "body": body, "html_body": html_body, "to_name": restaurant.get("name", ""),
            "ab_variant": ESHOP_WEB_VARIANTA, "framing": ESHOP_WEB_VARIANTA}
