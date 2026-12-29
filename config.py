"""
Konfigurace pipeline – vyplň po nasazení Google Apps Script.

PIXEL_BASE_URL: URL webové aplikace z Google Apps Script.
Získáš ji po nasazení pixel_tracker.gs (viz instrukce v tom souboru).
Příklad: https://script.google.com/macros/s/AKfycbx.../exec

Pokud je prázdné, tracking pixely se do emailů nepřidávají.
"""

# Odesílací adresa všech draftů. Jediný zdroj pravdy – dřív byla natvrdo na
# třech místech (gmail_draft.py, email_template.py, read_replies.py) a rozcházely se.
#
# ⚠️ Tady musí být adresa, kterou Gmail SKUTEČNĚ pustí, ne ta, kterou chceme.
# Ověřuje se workflow „Test odesilatele" – ten založí draft, přečte skutečnou
# hlavičku From a zase ho smaže. Neověřenou adresu Gmail tiše přepíše zpět na
# primární adresu účtu a v draftu to není poznat.
#
# 9. 8. 2026 ověřeno zeleně: matyas@strankyprovas.cz projde. Cesta tam vedla
# přes povolení „Authenticated SMTP" u schránky a vypnutí security defaults
# v Entra (ty blokovaly přihlášení heslem přes SMTP: chyba 535 5.7.139).
# Doména má SPF, DKIM i DMARC (DNS u Wedosu, MX na M365).
SENDER_EMAIL = "matyas@strankyprovas.cz"

# Jméno, které příjemce vidí v seznamu pošty dřív než cokoli jiného.
# Dřív se nenastavovalo vůbec a Gmail doplňoval jméno účtu – chodilo to jako
# „Matyas Vrba" bez diakritiky. Českému příjemci to nesedí.
SENDER_NAME = "Matyáš Vrba"

# Kam mají chodit odpovědi. Odesílá se z matyas@strankyprovas.cz, jenže odpovědi
# na tu adresu končí v Outlooku a `sync_replies` čte Gmail – měření odezvy by
# tím osleplo a follow-up by mohl přijít i tomu, kdo už odpověděl.
# Správné řešení je přeposílání M365 → Gmail, jenže to blokuje politika
# „Automatic forwarding rules" v Defenderu (chyba 550 5.7.520). Do doby, než se
# povolí, míří odpovědi rovnou do Gmailu přes Reply-To.
# ⚠️ Až přeposílání pojede, tuhle konstantu vyprázdnit ("") – odesílatel a adresa
# pro odpověď by se v ideálním případě lišit neměly.
REPLY_TO = "matyas.vrbaa@gmail.com"

# ── Slovensko (testovací kampaň od 12/2026) ──────────────────────────────────
# Slovenské drafty nesou hlavičku X-SPV-Market: sk a send_drafts.py je posílá
# VÝHRADNĚ přes tuhle schránku (env M365_SK_USER / M365_SK_PASSWORD), nikdy
# přes českou rotaci. Česká pošta naopak nikdy nejde přes slovenský účet.
SK_SENDER_EMAIL = "info@strankyprevas.sk"
SK_SENDER_COMPANY = "StránkyPreVás"
SK_SENDER_WEBSITE = "https://strankyprevas.sk"
MARKET_HEADER = "X-SPV-Market"

# ── Francie (připravená větev od 12/2026, výchozí stav VYPNUTO) ───────────────
# Francouzské drafty nesou hlavičku X-SPV-Market: fr a send_drafts.py je posílá
# VÝHRADNĚ přes tuhle schránku (env M365_FR_USER / M365_FR_PASSWORD) a jen když
# je FR_ENABLED=true. Nikdy nejdou přes českou rotaci ani přes slovenský účet
# a česká ani slovenská pošta nikdy nejde přes francouzský účet.
FR_SENDER_EMAIL = "contact@sitespourvous.fr"
FR_SENDER_COMPANY = "Sites Pour Vous"
FR_SENDER_WEBSITE = "https://sitespourvous.fr"
# Kdo za značkou stojí (povinná identifikace odesílatele obchodního sdělení).
FR_SENDER_LEGAL = "StránkyProVás, IČO 23572400"

# ── Švédsko (připravená větev od 12/2026, výchozí stav VYPNUTO) ───────────────
# Švédské drafty nesou hlavičku X-SPV-Market: se a send_drafts.py je posílá
# VÝHRADNĚ přes tuhle schránku (env M365_SE_USER / M365_SE_PASSWORD) a jen když
# je SE_ENABLED=true. Nikdy nejdou přes českou rotaci, slovenský ani francouzský
# účet, a česká, slovenská ani francouzská pošta nikdy nejde přes švédský účet.
SE_SENDER_EMAIL = "kontakt@hemsidorfordig.se"
SE_SENDER_COMPANY = "Hemsidor för dig"
SE_SENDER_WEBSITE = "https://hemsidorfordig.se"
# Kdo za značkou stojí (identifikace odesílatele, marknadsföringslagen 20 §).
SE_SENDER_LEGAL = "StránkyProVás, IČO 23572400"

# ── Finsko (připravená větev od 12/2026, výchozí stav VYPNUTO) ────────────────
# Finské drafty nesou hlavičku X-SPV-Market: fi a send_drafts.py je posílá
# VÝHRADNĚ přes tuhle schránku (env M365_FI_USER / M365_FI_PASSWORD) a jen když
# je FI_ENABLED=true. Nikdy nejdou přes českou rotaci, slovenský, francouzský
# ani švédský účet, a pošta žádného jiného trhu nikdy nejde přes finský účet.
FI_SENDER_EMAIL = "info@verkkosivutsinulle.fi"
FI_SENDER_COMPANY = "Verkkosivut sinulle"
FI_SENDER_WEBSITE = "https://verkkosivutsinulle.fi"
# Kdo za značkou stojí (identifikace odesílatele; zákon o službách elektronické
# komunikace 917/2014, § 200–202).
FI_SENDER_LEGAL = "StránkyProVás, IČO 23572400"

PIXEL_BASE_URL = "https://script.google.com/macros/s/AKfycbygnUk6Q7Z3EzWA-rNXFUyzNxgeLWeDEZ41z7QMHqEuFhFOGVVM9xf71tTBAqdKBNSk/exec"

# Podniky pro které již web od StránkyProVás existuje – NESMÍ dostat outreach email
NEVER_CONTACT_NAMES = [
    "piava",
    "pad thai",
    "padthai",
    "bratrs bistro",
    "sekvent",
]

# E-maily, kterým se NIKDY nesmí poslat automat — klienti, výslovné odmítnutí
# nebo lidé, kterým už jednou přišel špatně zacílený mail (další kontakt by
# jen eskaloval). Rozšířeno 18. 9. 2026.
NEVER_CONTACT_EMAILS = [
    "elmonstraka@seznam.cz",            # stížnost na mail o svátcích (26. 12.)
    "objednavka@umlsneberusky.com",     # web mají, kritika podobných ukázek (26. 12.)
    "pension.ab@seznam.cz",             # přerušené podnikání (26. 12.)
    "veronikapodolanova16@gmail.com",   # SK: LYMFA, web už má (25. 12.)
    "prodejny@inpeko.cz",      # 22.9.2026 odpoved NEZASILAT
    "pavel.muller@inpeko.cz",  # 22.9.2026 odpoved NEZASILAT
    "sekvent.d@seznam.cz",
    "z.souckova.pca@gmail.com",     # nechce být oslovována (20. 8.)
    "photo.hanny@gmail.com",        # fotografka — omylem penzionový mail (17. 9.)
    "info@waiwari.cz",              # výslovné „už nám nepište" (18. 9.)
    "ondrejova@monfyzio.cz",        # výslovné „smažte si email“ (14. 12.)
    "info@floranceznojmo.cz",       # nový vlastní web s online objednávkami, oprávněná kritika (15. 12.)
    "j.zaoralek@gmail.com",         # web už mají v přípravě (14. 12.)
    "kvetykamelia1@gmail.com",      # SK: web neplánují (14. 12.)
    "andreakvotidianova7@gmail.com",  # SK: „netreba“ (14. 12.)
    "info@kvetyandrea.com",         # SK: tatáž provozovna, v kopii odmítnutí (14. 12.)
    "info@jc-sluzby.cz",            # ostré odmítnutí (18. 9.)
    "selskeleceni@gmail.com",       # na webu uvádí, že nepracuje (18. 9.)
    "cheesekarna@gmail.com",        # majitel sám webař, mají web + e-shop; férová kritika (19. 9.)
    "lucie@vitejzeno.cz",          # sama webařka, má web (19. 9.)
    "simona@zahradavmisce.cz",     # nemá květinářství — špatné zacílení (19. 9.)
    "glowup.studio102@gmail.com",  # salon trvale zavřený (19. 9.)
    "alens@volny.cz",              # Studio Anela — spokojená se svým webem (19. 9.)
    "info@foprosltm.cz",            # mají nové stránky, ostrá stížnost na nepravdivé tvrzení (19. 9.)
    "blazek.iv@tiscali.cz",         # MUDr. Blažek — výslovný opt-out, žádá odstranění údajů (19. 11.)
    # Slovensko — odpovědi a nedoručenky se zatím zapisují ručně.
    "bratislavapsycholog@gmail.com",  # PhDr. Fábik — web už řeší s někým jiným (5. 12.)
    "sefcikova@stonline.sk",          # nedoručitelná adresa (4. 12.)
    "mayerovadh@gmail.com",           # dentálna hygiena Mayerová — web nepotrebuje (6. 12.)
    "psychologziar@gmail.com",        # Ďurčo, Žiar nad Hronom — výslovně nechce další nabídky (8. 12.)
    "pavel@farmen.cz",                # Formáček, Penzion Zahrada — stížnost na spam (8. 12.)
    "info@penzionzahrada.eu",         # Penzion Zahrada — stejný člověk (8. 12.)
    "psychologsered@gmail.com",       # Šuťáková, Sereď — má nový web, odpovězeno ručně (8. 12.)
    "kontakt@partybagety.cz",         # Party Bagety Brno — mají rozdělaný nový web (8. 12.)
    "kontakt@party-bagety.cz",        # Party Bagety — adresa, na kterou šel původní mail
    "tanahavlik@gmail.com",           # Havlíková — v důchodu, praxi neprovozuje (8. 12.)
    "rosinova.pkc@gmail.com",         # Rosinová — má skoro hotový nový web (7. 12.)
    "brtkosr@stonline.sk",            # nedoručitelná adresa (10. 12.)
    "jindra@erad.cz",                 # Penzion ERAD — web jí dělá syn, pomoc nechce (10. 12.)
    "r.liptak@gmail.com",             # Lipták — jsme „asi osmí“, nechce (7. 12.)
    "info@rawgym.cz",                 # Raw Gym J. Hradec — posilovna, nabídka mimo (6. 12.)
    "jana.sevcikovanp@seznam.cz",     # Masáže Nová Paka — zdvořile odmítla, začíná, má Webnode (5. 12.)
    "info@nicollefyzio.cz",           # Nicolle Fyzio — „už nás prosím vícekrát nekontaktujte“ (20. 12.)
    "contact@couleursdefleurs.fr",    # FR: Couleurs de Fleurs — odpověď „Stop“ (17. 12.)
    "p.sauvage.contact@gmail.com",    # FR: Printemps Sauvage — stará adresa, poslali novou (20. 12.)
    "web@vyvojarium.cz",              # Vývojárium — asistent nechce, ostrá odpověď (21. 12.)
    "venuse.n@seznam.cz",             # Kratochvílová — v důchodu, fyzio neprovozuje (21. 12.)
    "sisakova.n@gmail.com",           # SK: MUDr. Šišáková — v důchodu (17. 12.)
    "kvetyrado@stonline.sk",          # SK: nedoručitelná adresa (22. 12.)
    "pe.fiala@centrum.cz",            # odhlášení, zmínka o GDPR (22. 12.)
    "info@kvetinkaiveta.cz",          # Květinka Iveta (Hadravová) – nemá zájem (22. 12.)
    "hadravova.iveta@seznam.cz",      # tatáž – odpověď z osobní adresy (22. 12.)
    # E-shopy oslovené ručně v září 2026 (dávky 1 a 2, ~/Prace/eshopy-leads) —
    # kampaň eshop-web jim nemá psát podruhé.
    "ahoj@padlujte.cz",
    "ebenel@ebenel.cz",
    "eshop@selko.cz",
    "info@cestovnizavazadla.cz",
    "info@darkduck.cz",
    "info@decodoma.cz",
    "info@ekolo.cz",
    "info@elplasthk.cz",
    "info@euroliftcz.com",
    "info@kava-praha.cz",
    "info@kometa-plzen.cz",
    "info@ledsolution.cz",
    "info@lovcuvdik.cz",
    "info@mbautogroup.cz",
    "info@nakladatelstviolomouc.cz",
    "info@online-avon.cz",
    "info@onlinekola.cz",
    "info@onlinelyze.cz",
    "info@ovci-veci.cz",
    "info@pekloonline.cz",
    "info@pravaitalskakava.cz",
    "info@qt.cz",
    "info@quikset.cz",
    "info@racing-line.cz",
    "info@slevici.cz",
    "info@sport-saller.cz",
    "info@townout.cz",
    "info@zit-dlouho.cz",
    "obchod@epuskohled.cz",
    "obchod@pilnik.cz",
    "obchod@ploty-liberec.cz",
    "obchod@prabos.cz",
    "olomouc@medicalseeds.cz",
    "ploty@kanclir.cz",
    "sekretariat@protimex.cz",
    "shop@elkoplast.cz",
    "v.vlach@kaveplast.cz",
    "zakaznik@vmfashion.cz",
    "lukasovaeliska@seznam.cz",  # Fyzioelbaby — „již nekontaktujte“ (23. 12.)
    "logopedie.petrova@gmail.com",  # logopedie Petrová — stránky neřeší (23. 12.)
    "mico.kamen@stonline.sk",  # nedoručitelná adresa (23. 12.)
    "ekonomiservis@stonline.sk",  # nedoručitelná adresa (23. 12.)
    "chlupovi.pv@seznam.cz",  # penzion, „Odhlásit“ (28. 12.)
    "volansky.m@gmail.com",  # SK kvetinárstvo, nechce (27. 12.)
    "eva@kryzs.cz",  # nemá zájem (27. 12.)
    "jaromir.steidl@tiscali.cz",  # nechce (28. 12.)
    "sobulm@seznam.cz",  # zubní, nic nechce (28. 12.)
    "info@masazemnisek.cz",  # nemá zájem (28. 12.)
    "pavla.boudova@email.cz",  # masáže už nedělá (28. 12.)
]

# Slova v názvu podniku, která se NESHODUJÍ s cíleným oborem → scraper vrátil
# šum a mail by působil jako spam („PHOTO Hanny" dostala penzionový mail).
# Klíč = industry, hodnota = zakázaná slova v názvu.
INDUSTRY_NAME_BLOCK = {
    "penzion": ("photo", "foto", "ateliér", "atelier", "tattoo", "servis",
                "kadeřnic", "kosmetik", "autoškola"),
    "masaze": ("photo", "foto", "autoservis", "pneu", "tattoo", "autoškola"),
    "psycholog": ("photo", "foto", "autoservis", "pneu", "tattoo"),
    "kvetinarstvi": ("photo", "foto", "autoservis", "pneu", "tattoo"),
    "pekarna": ("photo", "foto", "autoservis", "pneu", "tattoo"),
    "psycholog_sk": ("photo", "foto", "autoservis", "pneu", "tattoo"),
    "masaze_sk": ("photo", "foto", "autoservis", "pneu", "tattoo", "autoškola"),
    "kvetinarstvi_sk": ("photo", "foto", "autoservis", "pneu", "tattoo"),
    # Francie: sítě a řetězce (o webu nerozhoduje prodejna) a u masáží podniky,
    # kterým nabídka „massage bien-être“ nepatří.
    "kvetinarstvi_fr": ("monceau fleurs", "interflora", "au nom de la rose",
                        "carrément fleurs", "carrement fleurs", "le jardin des fleurs",
                        "rapid'flore", "rapid flore", "oya fleurs", "coeur de fleurs",
                        "cœur de fleurs", "truffaut", "jardiland", "gamm vert", "botanic",
                        "villaverde", "leclerc", "carrefour", "auchan", "intermarché",
                        "intermarche", "pompes funèbres", "pompes funebres"),
    "masaze_fr": ("érotique", "erotique", "naturiste", "tantri", "body body",
                  "sauna club", "kiné", "kine", "ostéo", "osteo", "hôtel", "hotel"),
    "elektrikar_fr": ("eiffage", "vinci", "spie ", "cegelec", "equans", "ineo",
                      "bouygues", "engie", "enedis", "snef", "citeos"),
    # Švédsko: řetězce a velké skupiny (o webu nerozhoduje provozovna)
    # a u masáží podniky, kterým nabídka „massage och friskvård“ nepatří.
    "kvetinarstvi_se": ("interflora", "euroflorist", "blomsterlandet", "plantagen",
                        "granngården", "granngarden", "bolist", "ica ", "coop",
                        "willys", "hemköp", "hemkop", "begravningsbyrå",
                        "begravningsbyra", "fonus"),
    "masaze_se": ("erotisk", "erotik", "tantra", "thai", "naprapat",
                  "kiropraktor", "sjukgymnast", "fysioterapi", "hotell", "hotel",
                  "sats", "nordic wellness", "actic"),
    "elektrikar_se": ("bravida", "assemblin", "instalco", "elajo", "eitech", "caverion",
                      "vattenfall", "ellevio", "e.on", "eon ", "fortum", "elkedjan",
                      "elon ", "elgiganten", "ahlsell", "elektroskandia"),
    # Finsko: řetězce a velké skupiny (o webu nerozhoduje provozovna)
    # a u masáží podniky, kterým nabídka „hieronta ja hyvinvointi“ nepatří.
    "kvetinarstvi_fi": ("interflora", "plantagen", "prisma", "citymarket",
                        "k-supermarket", "k-market", "s-market", "lidl", "bauhaus",
                        "k-rauta", "hautaustoimisto", "hautauspalvelu",
                        "begravningsbyrå", "begravningsbyra"),
    "masaze_fi": ("eroottinen", "erotiikka", "tantra", "thai", "fysioterapia",
                  "fysioterapi", "kiropraktikko", "osteopaatti", "naprapaatti",
                  "hotelli", "hotel", "kylpylä", "kylpyla", "elixia", "fressi",
                  "easyfit"),
    "elektrikar_fi": ("caverion", "bravida", "assemblin", "quattroservices", "consti",
                      "are oy", "helen oy", "fortum", "caruna", "elenia", "vattenfall",
                      "gigantti", "onninen", "rexel", "ahlsell", "k-rauta"),
}
