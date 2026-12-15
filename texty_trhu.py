# -*- coding: utf-8 -*-
"""Texty prvního oslovovacího mailu pro zahraniční trhy (sk, fr, se, fi).

Stavba i obsah kopírují český mail (email_template.generate_email, varianta
„osobní“): úvod, co je teď problém, jak to vyřešíme, co to přinese, ukázka,
výzva, odkaz na oborovou podstránku. Odrážky jsou přeložené z českých
INDUSTRY_TEXTS. V žádném textu není země, odkud píšeme, ani české weby,
a nikde se nenabízí hovor (komunikace jen e-mailem).

Oslovení: sk vykání, fr vykání, se tykání, fi vykání („te“).
Místa pro dosazení: {pro_koho} {nazev} {kde} {domena} {cil}.
"""

# Oborová podstránka webu dané země (cesty jsou na všech webech stejné).
PODSTRANKA = {
    "elektrikar": "sluzby",
    "kvetinarstvi": "sluzby",
    "masaze": "masaze",
    "psycholog": "terapeuti",
}

TEXTY = {
    # ── Slovensko ────────────────────────────────────────────────────────────
    "sk": {
        "vychozi_obor": "psycholog",
        "kdo": ("volám sa Matyáš a s kamarátom Kryštofom už niekoľko rokov robíme "
                "moderné weby {pro_koho}."),
        "bez_webu": ("Pozeral som sa na {nazev}{kde} a napadlo mi, že by ste veľa získali "
                     "jednoduchým, ale moderným vlastným webom, ktorý bude predávať to, čo "
                     "robíte výborne. Nie iba ako zápis v katalógoch a na sociálnych "
                     "sieťach, ale ako funkčný základ podnikania."),
        "zavorka": ("(Vlastný web som k vám nikde nenašiel. Ak ho máte a ja som ho len "
                    "prehliadol, ospravedlňujem sa a pokojne ma opravte, v tom prípade sa "
                    "môžeme porozprávať skôr o jeho modernizácii.)"),
        "spatny_web": ("Pozeral som sa na váš web {domena} a napadlo mi, že by si zaslúžil "
                       "modernizáciu, {cil}."),
        "cil_mobil": ("aby lepšie fungoval na mobiloch, rýchlejšie sa načítal a vyššie sa "
                      "zobrazoval vo vyhľadávačoch"),
        "cil_obecny": ("aby na prvý pohľad ukázal, čo robíte, a priviedol vám viac "
                       "zákazníkov z vyhľadávačov"),
        "n_problem": "Čo je teraz problém",
        "n_obecne": "Na čo sa dnes pri webe hľadí",
        "n_reseni": "Ako to vyriešime",
        "n_prinosy": "Čo to prinesie",
        "obecne": [
            "viac ako 70 % ľudí dnes hľadá z telefónu a rozhoduje sa v priebehu pár sekúnd",
            "zákazník chce hneď vidieť, čo ponúkate, ukážky práce a ako vás kontaktovať",
            "Google a AI vyhľadávače uprednostňujú rýchle a prehľadné weby",
        ],
        "nalez_mobil": ("web {domena} nie je plne prispôsobený pre mobily, pritom viac ako "
                        "70 % ľudí hľadá z telefónu"),
        "nalez_stare": "starší dizajn a technológie znižujú pozíciu vo vyhľadávači Google",
        "nalez_vzdy": [
            "zákazník chce hneď vidieť, čo ponúkate a prečo si vybrať práve vás",
            "Google a AI vyhľadávače uprednostňujú moderné weby s rýchlym načítaním",
        ],
        "ukazka": "Na ukážku som rovno pripravil, ako by nový web {nazev} mohol vyzerať:",
        "po_ukazce": "Texty aj fotky sú zatiaľ len ilustračné, vymeníme ich za vaše vlastné.",
        "vyzva": "Rád vám k tomu poviem viac, stačí odpovedať na tento e-mail. 🙂",
        "podstranka": "Čo všetko robíme {pro_koho}, nájdete na",
        "obory": {
            "psycholog": {
                "problemy": [
                    "noví klienti hľadajú psychológa cez Google alebo odporúčania, bez webu vás ľahko prehliadnu",
                    "bez vlastného webu nie je kde ukázať váš prístup, špecializáciu a ako prebieha spolupráca",
                    "vlastný web buduje dôveru a ukazuje, že ste profesionál, ešte pred prvým kontaktom",
                ],
                "reseni": [
                    "postavíme web s popisom vášho prístupu, špecializácie a toho, ako prebieha prvé sedenie",
                    "pridáme informácie o forme spolupráce, cenník a ako sa objednať",
                    "lokálne SEO pre vyhľadávania ako „psychológ [mesto]“ alebo „psychologická poradňa [mesto]“",
                ],
                "prinosy": [
                    "viac klientov, ktorí vás nájdu cez Google, keď hľadajú psychologickú pomoc",
                    "profesionálny prvý dojem, ktorý buduje dôveru ešte pred prvým telefonátom",
                    "jasná prezentácia prístupu a špecializácie, ktorá pritiahne klientov, s ktorými chcete pracovať",
                ],
            },
            "masaze": {
                "problemy": [
                    "noví klienti hľadajú masáže cez Google alebo mapy, bez webu vás ľahko prehliadnu",
                    "bez vlastného webu nie je kde ukázať druhy masáží, cenník a prečo si vybrať práve vás",
                    "vlastný web buduje dôveru a prináša klientov, ktorí vás aktívne hľadajú",
                ],
                "reseni": [
                    "postavíme web s prehľadom masáží, cenníkom a možnosťou objednať sa online",
                    "pridáme fotky prostredia, otváracie hodiny a pár slov o vašom prístupe",
                    "lokálne SEO pre vyhľadávania ako „masáže [mesto]“",
                ],
                "prinosy": [
                    "viac nových klientov, ktorí vás nájdu, keď hľadajú masáže v okolí",
                    "profesionálna prezentácia, ktorá odlíši váš salón od konkurencie",
                    "menej otázok na ceny a voľné termíny, všetko je na webe",
                ],
            },
            "kvetinarstvi": {
                "problemy": [
                    "kvety sa vyberajú očami, bez webu s fotkami vašich väzieb sa zákazník nemá podľa čoho rozhodnúť",
                    "svadobná a smútočná väzba sa objednáva vopred a ľudia na to hľadajú niekoho, kto pôsobí dôveryhodne",
                    "katalógy vás síce zobrazia, ale vašu prácu, štýl a fotky tam neukážete",
                    "Google a AI vyhľadávače uprednostňujú kvetinárstva s vlastným webom",
                ],
                "reseni": [
                    "postavíme moderný web, kde bude vaša práca viditeľná na prvý pohľad, s galériou väzieb a aranžmánov",
                    "pridáme prehľadné časti: ponuka a sortiment, svadobná a smútočná väzba, otváracie hodiny, kontakt a mapa",
                    "web bude rýchly, plne funkčný na mobile a nastavíme lokálne SEO, aby vás Google ukazoval ľuďom, ktorí hľadajú kvetinárstvo v okolí",
                ],
                "prinosy": [
                    "viac zákazníkov, ktorí si vás nájdu podľa vašich fotiek a prídu rovno s konkrétnou predstavou",
                    "viac objednávok na svadby a väčšie zákazky, kde sa rozhoduje podľa ukážok práce",
                    "pevný online základ pre sezónne špičky: Valentín, Dušičky, Deň matiek, svadobná sezóna",
                ],
            },
        },
    },

    # ── Francie ──────────────────────────────────────────────────────────────
    "fr": {
        "vychozi_obor": "elektrikar",
        "kdo": ("Je m'appelle Matyáš et, avec mon ami Kryštof, nous créons depuis plusieurs "
                "années des sites internet modernes {pro_koho}."),
        "bez_webu": ("Je me suis intéressé à {nazev}{kde} et je me suis dit que vous auriez "
                     "beaucoup à gagner avec un site simple mais moderne, qui mette en valeur "
                     "ce que vous faites bien. Pas seulement une fiche dans les annuaires et "
                     "sur les réseaux sociaux, mais une vraie base pour votre activité."),
        "zavorka": ("(Je n'ai trouvé aucun site internet à votre nom. Si vous en avez un et "
                    "qu'il m'a échappé, je vous prie de m'excuser, n'hésitez pas à me le "
                    "signaler : nous pourrons alors plutôt parler de sa modernisation.)"),
        "spatny_web": ("J'ai regardé votre site {domena} et je me suis dit qu'il mériterait "
                       "une modernisation, {cil}."),
        "cil_mobil": ("pour mieux fonctionner sur téléphone, se charger plus vite et remonter "
                      "dans les moteurs de recherche"),
        "cil_obecny": ("pour montrer dès le premier coup d'œil ce que vous faites et vous "
                       "amener plus de clients depuis les moteurs de recherche"),
        "n_problem": "Ce qui pose problème aujourd'hui",
        "n_obecne": "Ce qui compte aujourd'hui pour un site",
        "n_reseni": "Comment nous allons y remédier",
        "n_prinosy": "Ce que cela vous apportera",
        "obecne": [
            "plus de 70 % des gens cherchent aujourd'hui depuis leur téléphone et se décident en quelques secondes",
            "le client veut voir tout de suite ce que vous proposez, des exemples de votre travail et comment vous joindre",
            "Google et les moteurs de recherche par IA privilégient les sites rapides et clairs",
        ],
        "nalez_mobil": ("le site {domena} n'est pas vraiment adapté aux téléphones, alors que "
                        "plus de 70 % des gens cherchent depuis leur mobile"),
        "nalez_stare": "un design et des technologies plus anciens font reculer le site dans les résultats de Google",
        "nalez_vzdy": [
            "le client veut voir tout de suite ce que vous proposez et pourquoi vous choisir",
            "Google et les moteurs de recherche par IA privilégient les sites modernes qui se chargent vite",
        ],
        "ukazka": ("Pour vous donner une idée, j'ai déjà préparé une maquette pour {nazev}, "
                   "afin de vous montrer à quoi le nouveau site pourrait ressembler :"),
        "po_ukazce": ("Les textes et les photos sont pour l'instant des exemples, nous les "
                      "remplacerons par les vôtres."),
        "vyzva": "Je vous en dirai plus avec plaisir : il suffit de répondre à cet e-mail.",
        "podstranka": "Tout ce que nous faisons {pro_koho} :",
        "obory": {
            "elektrikar": {
                "problemy": [
                    "les clients cherchent un électricien sur Google ou par le bouche-à-oreille : sans site, ils n'ont aucun moyen de vérifier qui vous êtes",
                    "sans site à vous, impossible de montrer vos références, des photos de vos chantiers et pourquoi vous choisir",
                    "un site inspire confiance, et c'est décisif dans un métier où le client fait entrer un inconnu chez lui",
                ],
                "reseni": [
                    "nous créons un site avec la liste de vos prestations, vos références et un formulaire de demande de devis",
                    "nous ajoutons des photos de vos chantiers et votre zone d'intervention",
                    "référencement local pour des recherches comme « électricien [ville] » ou « installation électrique [ville] »",
                ],
                "prinosy": [
                    "davantage de demandes de clients qui vous trouvent en cherchant un électricien près de chez eux",
                    "une présentation professionnelle qui vous distingue de la concurrence",
                    "moins d'appels pour de simples questions : le client envoie sa demande directement depuis le site",
                ],
            },
            "kvetinarstvi": {
                "problemy": [
                    "les fleurs se choisissent avec les yeux : sans site avec des photos de vos compositions, le client n'a rien pour se décider",
                    "les fleurs de mariage et de deuil se commandent à l'avance, et l'on cherche pour cela quelqu'un qui inspire confiance",
                    "les annuaires vous affichent, mais vous ne pouvez pas y montrer votre travail, votre style et vos photos",
                    "Google et les moteurs de recherche par IA privilégient les fleuristes qui ont leur propre site",
                ],
                "reseni": [
                    "nous créons un site moderne où votre travail se voit au premier coup d'œil, avec une galerie de bouquets et de compositions",
                    "nous ajoutons des rubriques claires : offre et assortiment, mariage et deuil, horaires d'ouverture, contact et plan d'accès",
                    "le site sera rapide, parfaitement lisible sur téléphone, et nous soignons le référencement local pour que Google vous propose aux personnes qui cherchent un fleuriste près de chez elles",
                ],
                "prinosy": [
                    "davantage de clients qui vous trouvent grâce à vos photos et arrivent avec une idée précise",
                    "davantage de commandes pour les mariages et les grandes occasions, où l'on choisit d'après des exemples de travail",
                    "une base solide en ligne pour les temps forts de l'année : Saint-Valentin, Toussaint, fête des Mères, saison des mariages",
                ],
            },
            "masaze": {
                "problemy": [
                    "les nouveaux clients cherchent un massage sur Google ou sur les cartes : sans site, ils passent facilement à côté de vous",
                    "sans site à vous, impossible de présenter vos massages, vos tarifs et pourquoi vous choisir",
                    "un site inspire confiance et vous amène des clients qui vous cherchent activement",
                ],
                "reseni": [
                    "nous créons un site avec la liste de vos massages, vos tarifs et la possibilité de prendre rendez-vous en ligne",
                    "nous ajoutons des photos du lieu, vos horaires et quelques mots sur votre approche",
                    "référencement local pour des recherches comme « massage [ville] »",
                ],
                "prinosy": [
                    "davantage de nouveaux clients qui vous trouvent en cherchant un massage près de chez eux",
                    "une présentation professionnelle qui vous distingue de la concurrence",
                    "moins de questions sur les tarifs et les disponibilités : tout est sur le site",
                ],
            },
        },
    },

    # ── Švédsko ──────────────────────────────────────────────────────────────
    "se": {
        "vychozi_obor": "elektrikar",
        "kdo": ("Jag heter Matyáš och tillsammans med min vän Kryštof har jag i flera år "
                "gjort moderna hemsidor åt {pro_koho}."),
        "bez_webu": ("Jag tittade på {nazev}{kde} och tänkte att du skulle ha mycket att "
                     "vinna på en enkel men modern egen hemsida som lyfter fram det du är bra "
                     "på. Inte bara en rad i kataloger och på sociala medier, utan en riktig "
                     "grund för verksamheten."),
        "zavorka": ("(Jag har inte hittat någon hemsida. Om du redan har en som jag har "
                    "missat ber jag om ursäkt, säg gärna till, så kan vi i stället prata om "
                    "att modernisera den.)"),
        "spatny_web": ("Jag tittade på din hemsida {domena} och tänkte att den skulle "
                       "förtjäna en uppfräschning, {cil}."),
        "cil_mobil": ("så att den fungerar bättre i mobilen, laddar snabbare och syns högre "
                      "upp i sökmotorerna"),
        "cil_obecny": ("så att den direkt visar vad du gör och ger dig fler kunder via "
                       "sökmotorerna"),
        "n_problem": "Vad som är problemet i dag",
        "n_obecne": "Vad som räknas för en hemsida i dag",
        "n_reseni": "Så löser vi det",
        "n_prinosy": "Vad du får ut av det",
        "obecne": [
            "över 70 % söker i dag från mobilen och bestämmer sig på några sekunder",
            "kunden vill direkt se vad du erbjuder, exempel på ditt arbete och hur man når dig",
            "Google och AI-sökmotorer prioriterar snabba och tydliga hemsidor",
        ],
        "nalez_mobil": ("hemsidan {domena} är inte helt anpassad för mobilen, trots att över "
                        "70 % söker från telefonen"),
        "nalez_stare": "äldre design och teknik drar ner placeringen i Googles sökresultat",
        "nalez_vzdy": [
            "kunden vill direkt se vad du erbjuder och varför man ska välja just dig",
            "Google och AI-sökmotorer prioriterar moderna hemsidor som laddar snabbt",
        ],
        "ukazka": ("För att visa hur det kan se ut har jag redan gjort ett förslag på en ny "
                   "hemsida åt {nazev}:"),
        "po_ukazce": ("Texterna och bilderna är bara exempel än så länge, dem byter vi ut "
                      "mot dina egna."),
        "vyzva": "Jag berättar gärna mer. Det räcker att du svarar på det här mejlet.",
        "podstranka": "Allt vi gör för {pro_koho} hittar du på",
        "obory": {
            "elektrikar": {
                "problemy": [
                    "kunder letar elektriker via Google och rekommendationer, och utan hemsida har de ingenstans att kolla upp dig",
                    "utan egen hemsida finns det ingenstans att visa referenser, bilder från jobb och varför man ska välja just dig",
                    "en egen hemsida bygger förtroende, och det avgör i ett yrke där kunden släpper in en främling i sitt hem",
                ],
                "reseni": [
                    "vi bygger en hemsida med dina tjänster, referenser och ett formulär för offertförfrågan",
                    "vi lägger in bilder från dina jobb och området där du arbetar",
                    "lokal sökoptimering för sökningar som ”elektriker [ort]” eller ”elinstallation [ort]”",
                ],
                "prinosy": [
                    "fler förfrågningar från kunder som hittar dig när de söker elektriker i närheten",
                    "en professionell presentation som skiljer din firma från konkurrenterna",
                    "färre samtal med frågor, eftersom kunden skickar sin förfrågan direkt från hemsidan",
                ],
            },
            "kvetinarstvi": {
                "problemy": [
                    "blommor väljer man med ögonen, och utan hemsida med bilder på dina arrangemang har kunden inget att gå efter",
                    "bröllops- och begravningsblommor beställs i förväg, och då letar man efter någon som känns pålitlig",
                    "kataloger visar att du finns, men där kan du inte visa ditt arbete, din stil och dina bilder",
                    "Google och AI-sökmotorer prioriterar blomsterbutiker med egen hemsida",
                ],
                "reseni": [
                    "vi bygger en modern hemsida där ditt arbete syns direkt, med ett galleri av buketter och arrangemang",
                    "vi lägger in tydliga delar: sortiment, bröllops- och begravningsblommor, öppettider, kontakt och karta",
                    "hemsidan blir snabb, fungerar fullt ut i mobilen och vi ställer in lokal sökoptimering så att Google visar dig för dem som söker blomsterbutik i närheten",
                ],
                "prinosy": [
                    "fler kunder som hittar dig genom dina bilder och kommer med en tydlig idé om vad de vill ha",
                    "fler beställningar till bröllop och större uppdrag, där man väljer utifrån exempel på arbete",
                    "en stabil grund på nätet inför säsongens toppar: alla hjärtans dag, allhelgona, mors dag och bröllopssäsongen",
                ],
            },
            "masaze": {
                "problemy": [
                    "nya kunder letar massage via Google eller kartor, och utan hemsida är det lätt att de missar dig",
                    "utan egen hemsida finns det ingenstans att visa dina behandlingar, priser och varför man ska välja just dig",
                    "en egen hemsida bygger förtroende och ger kunder som aktivt letar efter dig",
                ],
                "reseni": [
                    "vi bygger en hemsida med dina behandlingar, prislista och möjlighet att boka online",
                    "vi lägger in bilder på lokalen, öppettider och några rader om hur du arbetar",
                    "lokal sökoptimering för sökningar som ”massage [ort]”",
                ],
                "prinosy": [
                    "fler nya kunder som hittar dig när de söker massage i närheten",
                    "en professionell presentation som skiljer dig från konkurrenterna",
                    "färre frågor om priser och lediga tider, eftersom allt finns på hemsidan",
                ],
            },
        },
    },

    # ── Finsko ───────────────────────────────────────────────────────────────
    "fi": {
        "vychozi_obor": "elektrikar",
        "kdo": ("Olen Matyáš, ja olen ystäväni Kryštofin kanssa tehnyt jo usean vuoden ajan "
                "moderneja kotisivuja {pro_koho}."),
        "bez_webu": ("Tutustuin toimintaanne ({nazev}{kde}) ja ajattelin, että hyötyisitte "
                     "paljon yksinkertaisista mutta moderneista omista kotisivuista, jotka "
                     "tuovat esiin sen, missä olette hyviä. Ei pelkkä merkintä hakemistoissa "
                     "ja sosiaalisessa mediassa, vaan toimiva perusta liiketoiminnalle."),
        "zavorka": ("(En löytänyt kotisivujanne mistään. Jos teillä on jo sivut ja ne jäivät "
                    "minulta huomaamatta, pahoittelen. Kertokaa siinä tapauksessa, niin "
                    "voimme puhua mieluummin niiden uudistamisesta.)"),
        "spatny_web": ("Tutustuin kotisivuihinne osoitteessa {domena} ja ajattelin, että ne "
                       "ansaitsisivat uudistuksen, {cil}."),
        "cil_mobil": ("jotta ne toimisivat paremmin puhelimella, latautuisivat nopeammin ja "
                      "näkyisivät hakukoneissa korkeammalla"),
        "cil_obecny": ("jotta ne näyttäisivät heti, mitä teette, ja toisivat teille lisää "
                       "asiakkaita hakukoneista"),
        "n_problem": "Mikä on nyt ongelmana",
        "n_obecne": "Mihin kotisivuissa nykyään kiinnitetään huomiota",
        "n_reseni": "Näin ratkaisemme sen",
        "n_prinosy": "Mitä hyötyä siitä on",
        "obecne": [
            "yli 70 % ihmisistä hakee nykyään tietoa puhelimella ja tekee päätöksen muutamassa sekunnissa",
            "asiakas haluaa nähdä heti, mitä tarjoatte, esimerkkejä työstänne ja miten teihin saa yhteyden",
            "Google ja tekoälyhakukoneet suosivat nopeita ja selkeitä sivuja",
        ],
        "nalez_mobil": ("sivusto {domena} ei toimi kunnolla puhelimella, vaikka yli 70 % "
                        "ihmisistä hakee tietoa puhelimella"),
        "nalez_stare": "vanhempi ulkoasu ja tekniikka heikentävät sijoitusta Googlen hakutuloksissa",
        "nalez_vzdy": [
            "asiakas haluaa nähdä heti, mitä tarjoatte ja miksi valita juuri teidät",
            "Google ja tekoälyhakukoneet suosivat moderneja, nopeasti latautuvia sivuja",
        ],
        "ukazka": ("Tein jo valmiiksi ehdotuksen siitä, miltä yrityksen {nazev} uudet "
                   "kotisivut voisivat näyttää:"),
        "po_ukazce": ("Tekstit ja kuvat ovat toistaiseksi vain esimerkkejä, ja vaihdamme ne "
                      "teidän omiinne."),
        "vyzva": "Kerron mielelläni lisää. Riittää, että vastaatte tähän viestiin.",
        "podstranka": "Kaikki, mitä teemme {pro_koho}, löytyy osoitteesta",
        "obory": {
            "elektrikar": {
                "problemy": [
                    "asiakkaat etsivät sähköasentajaa Googlesta ja suositusten kautta, eikä heillä ole ilman kotisivuja paikkaa, josta tarkistaa, kuka olette",
                    "ilman omia kotisivuja ei ole paikkaa, jossa näyttää referenssit, kuvia tehdyistä töistä ja syyt valita juuri teidät",
                    "omat kotisivut rakentavat luottamusta, ja se ratkaisee alalla, jolla asiakas päästää vieraan ihmisen kotiinsa",
                ],
                "reseni": [
                    "teemme kotisivut, joilla on palvelunne, referenssit ja tarjouspyyntölomake",
                    "lisäämme kuvia tekemistänne töistä ja toiminta-alueenne",
                    "paikallinen hakukoneoptimointi hakuihin kuten ”sähköasentaja [paikkakunta]” tai ”sähköasennus [paikkakunta]”",
                ],
                "prinosy": [
                    "enemmän tarjouspyyntöjä asiakkailta, jotka löytävät teidät etsiessään sähköasentajaa läheltä",
                    "ammattimainen esittely, joka erottaa yrityksenne kilpailijoista",
                    "vähemmän kyselypuheluita, koska asiakas lähettää tarjouspyynnön suoraan sivuilta",
                ],
            },
            "kvetinarstvi": {
                "problemy": [
                    "kukat valitaan silmillä, eikä asiakkaalla ole ilman kuvia sidontatöistänne mitään, minkä perusteella päättää",
                    "hää- ja surusidonta tilataan etukäteen, ja siihen etsitään tekijää, joka vaikuttaa luotettavalta",
                    "hakemistot kyllä näyttävät liikkeenne, mutta työtänne, tyyliänne ja kuvianne niissä ei voi esitellä",
                    "Google ja tekoälyhakukoneet suosivat kukkakauppoja, joilla on omat kotisivut",
                ],
                "reseni": [
                    "teemme modernit kotisivut, joilla työnne näkyy ensisilmäyksellä, sekä kuvagallerian kimpuista ja asetelmista",
                    "lisäämme selkeät osiot: valikoima, hää- ja surusidonta, aukioloajat, yhteystiedot ja kartta",
                    "sivut ovat nopeat ja toimivat hyvin puhelimella, ja teemme paikallisen hakukoneoptimoinnin, jotta Google näyttää liikkeenne lähistöltä kukkakauppaa etsiville",
                ],
                "prinosy": [
                    "enemmän asiakkaita, jotka löytävät teidät kuvienne perusteella ja tulevat valmiin ajatuksen kanssa",
                    "enemmän tilauksia häihin ja isompiin töihin, joissa valinta tehdään työnäytteiden perusteella",
                    "vankka pohja verkossa sesonkihuippuihin: ystävänpäivä, pyhäinpäivä, äitienpäivä ja hääkausi",
                ],
            },
            "masaze": {
                "problemy": [
                    "uudet asiakkaat etsivät hierontaa Googlesta tai kartoista, ja ilman kotisivuja jäätte helposti huomaamatta",
                    "ilman omia kotisivuja ei ole paikkaa, jossa esitellä hoidot, hinnasto ja syyt valita juuri teidät",
                    "omat kotisivut rakentavat luottamusta ja tuovat asiakkaita, jotka etsivät teitä aktiivisesti",
                ],
                "reseni": [
                    "teemme kotisivut, joilla on hoidot, hinnasto ja mahdollisuus varata aika verkossa",
                    "lisäämme kuvia tiloista, aukioloajat ja muutaman sanan tavastanne työskennellä",
                    "paikallinen hakukoneoptimointi hakuihin kuten ”hieronta [paikkakunta]”",
                ],
                "prinosy": [
                    "enemmän uusia asiakkaita, jotka löytävät teidät etsiessään hierontaa läheltä",
                    "ammattimainen esittely, joka erottaa teidät kilpailijoista",
                    "vähemmän kyselyitä hinnoista ja vapaista ajoista, koska kaikki löytyy sivuilta",
                ],
            },
        },
    },
}
