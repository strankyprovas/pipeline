"""
Konfigurace odvětví pro outreach pipeline.
Každé odvětví má vlastní vyhledávací dotaz, Google Places typ,
texty pro emaily a texty pro demo stránku.
"""

INDUSTRIES = {
    "restaurace": {
        "name_cs": "restaurace",          # pro email CTA "Pracujeme s restauracemi..."
        "name_genitive_pl": "restaurace",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "restauraci",         # akuzativ – "nemáte web pro restauraci"
        "search_query": "restaurace {city}",
        "places_type": "restaurant",
        "osm_filter": '["amenity"="restaurant"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom 70 % lidí hledá restauraci "
            "online ještě před tím, než vyjde z domu"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe fungovat na mobilech – přitom 70 % lidí hledá "
            "restauraci z telefonu"
        ),
        "email_cta": "Pracujeme s restauracemi {city_phrase}.",
        "taglines": [
            "Kde každé jídlo vypráví příběh",
            "Chutě, které nezapomenete",
            "Poctivá kuchyně, přátelská atmosféra",
            "Tradiční kuchyně s moderním šmrncem",
            "Vítejte u nás – jako doma",
            "Gastronomie s duší",
        ],
        "subtitles": [
            "Přijďte ochutnat autentické chutě připravené s láskou a čerstvými surovinami.",
            "Čerstvé suroviny od lokálních farmářů, recepty plné vášně a péče.",
            "Každý pokrm je výsledkem let zkušeností a lásky ke gastronomii.",
        ],
        "about_texts": [
            "Jsme rodinný podnik s vášní pro dobré jídlo a pohostinnost. Každý den připravujeme čerstvá jídla z lokálních surovin a věříme, že dobrý oběd nebo večeře je víc než jen jídlo – je to zážitek, který spojuje lidi.",
            "Naše restaurace vznikla z lásky k poctivé kuchyni. Používáme suroviny od lokálních farmářů a každý recept je výsledkem let zkušeností. Přijďte ochutnat, co to opravdu znamená dobré jídlo.",
            "V naší kuchyni se snoubí tradice s moderním přístupem. Každý pokrm připravujeme s maximální péčí a důrazem na kvalitu surovin. Těšíme se na vás!",
        ],
        "about_short": [
            "Poctivá kuchyně s důrazem na čerstvé suroviny a přátelskou atmosféru.",
            "Rodinná restaurace s láskou k dobrému jídlu.",
            "Moderní kuchyně s tradicí a duší.",
        ],
    },

    "kavarna": {
        "name_cs": "kavárny",
        "name_genitive_pl": "kavárny",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "kavárnu",
        "search_query": "kavárna {city}",
        "places_type": "cafe",
        "osm_filter": '["amenity"="cafe"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom lidé před návštěvou kavárny "
            "hledají otevírací dobu, menu a atmosféru online"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat atmosféru a menu – zákazníci se rozhodují "
            "podle online dojmu ještě doma"
        ),
        "email_cta": "Pracujeme s kavárnami {city_phrase}.",
        "taglines": [
            "Kde každý šálek chutná víc",
            "Váš druhý obývák",
            "Káva, klid a dobrá nálada",
            "Místo, kde se čas zastavuje",
            "Skvělá káva, ještě lepší atmosféra",
            "Více než jen káva – zážitek",
        ],
        "subtitles": [
            "Přijďte si odpočinout s šálkem výborné kávy a domácím dezertem.",
            "Specialty káva, čerstvé dezerty a přátelská obsluha – to jsme my.",
            "Každý šálek je připravený s péčí a láskou k dobrému kávovaru.",
        ],
        "about_texts": [
            "Jsme malá kavárna s velkým srdcem. Každý den pražíme čerstvou kávu a pečeme domácí dezerty. Věříme, že dobrá kavárna je místem, kde se lidé cítí jako doma – a ke kterému se rádi vracejí.",
            "Naše kavárna vznikla z lásky ke specialty kávě a přátelské atmosféře. Vybíráme zrna od lokálních pražíren a každý šálek připravujeme s maximální péčí. Přijďte si odpočinout a ochutnat.",
            "Milujeme kávu a lidi kolem ní. V naší kavárně najdete vždy čerstvě připravenou specialty kávu, sezónní dezerty a místo, kde si rádi sednete a zůstanete.",
        ],
        "about_short": [
            "Specialty káva a domácí dezerty v přátelské atmosféře.",
            "Vaše oblíbené místo na dobrou kávu.",
            "Malá kavárna s velkým srdcem.",
        ],
    },

    "pekarna": {
        "name_cs": "pekárny",
        "name_genitive_pl": "pekárny",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "pekárnu",
        "search_query": "pekárna {city}",
        "places_type": "bakery",
        "osm_filter": '["shop"="bakery"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom lidé dnes hledají čerstvé "
            "pečivo, otevírací dobu i nabídku online ještě před cestou k vám"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe ukázat vaše pečivo a nabídku – zákazníci se rozhodují "
            "podle online dojmu a fotek ještě doma"
        ),
        "email_cta": "Pracujeme s pekárnami {city_phrase}.",
        "taglines": [
            "Voní to tu čerstvým chlebem",
            "Pečeme s láskou každý den",
            "Chuť poctivého řemesla",
            "Ráno začíná vůní pečiva",
            "Tradiční receptury, čerstvé suroviny",
            "Domácí pečivo jako od babičky",
        ],
        "subtitles": [
            "Přijďte si pro čerstvé pečivo, které pečeme každé ráno z poctivých surovin.",
            "Křupavé bagety, voňavý chléb a sladké dobroty – všechno vlastní výroby.",
            "Poctivé řemeslo, tradiční receptury a vůně, která vás přivítá už u dveří.",
        ],
        "about_texts": [
            "Jsme rodinná pekárna, kde se peče poctivě a s láskou. Každé ráno vstáváme dřív než ostatní, abyste měli na stole čerstvý chléb a voňavé pečivo. Používáme kvalitní suroviny a tradiční postupy, které se osvědčily po generace.",
            "Naše pekárna vznikla z lásky k poctivému řemeslu. Nepoužíváme zbytečné přísady – jen mouku, vodu, kvásek a čas. Přijďte ochutnat rozdíl, který dělá ruční práce a čerstvost.",
            "V naší pekárně se snoubí tradice s chutí. Pečeme chléb z vlastního kvásku, křupavé bagety i sladké koláče, na které se budete těšit. Každý den čerstvé, každý den s péčí.",
        ],
        "about_short": [
            "Čerstvé pečivo z poctivých surovin, každý den.",
            "Rodinná pekárna s tradiční recepturou.",
            "Poctivé řemeslo, které voní na dálku.",
        ],
    },

    "kvetinarstvi": {
        "name_cs": "květinářství",
        "name_genitive_pl": "květinářství",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "květinářství",
        "search_query": "květinářství {city}",
        "places_type": "florist",
        "osm_filter": '["shop"="florist"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom lidé dnes hledají květiny, "
            "vazbu i rozvoz online a rozhodují se podle fotek vašich kytic"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe ukázat vaše kytice a vazby – zákazníci si vybírají "
            "podle fotografií a online dojmu ještě než k vám přijdou"
        ),
        "email_cta": "Pracujeme s květinářstvími {city_phrase}.",
        "taglines": [
            "Kytice, které potěší srdce",
            "Květiny pro každý okamžik",
            "Krása, která rozkvete u vás doma",
            "Vazby s citem a fantazií",
            "Čerstvé květiny každý den",
            "Řekněte to květinou",
        ],
        "subtitles": [
            "Vytvoříme kytici na míru pro každou příležitost – od svateb po drobná potěšení.",
            "Čerstvé řezané květiny, originální vazby a rozvoz až k vám domů.",
            "Každá kytice je originál, vytvořený s citem pro barvy a detail.",
        ],
        "about_texts": [
            "Jsme květinářství s láskou k barvám a detailu. Každou kytici vážeme ručně z čerstvých květin a s ohledem na příležitost i přání zákazníka. Věříme, že správná kytice dokáže říct víc než tisíc slov.",
            "Naše květinářství vzniklo z radosti z květin. Vybíráme čerstvé řezané květiny, vytváříme originální vazby na svatby, oslavy i všední dny a rády poradíme s výběrem. Přijďte si pro kousek krásy.",
            "V našem květinářství najdete čerstvé květiny, svatební i smuteční vazby a dárkové kytice na míru. Každou vazbu tvoříme s citem a péčí, aby udělala radost obdarovanému i vám.",
        ],
        "about_short": [
            "Čerstvé květiny a originální vazby na míru.",
            "Kytice s citem pro každou příležitost.",
            "Ruční vazba z čerstvých květin.",
        ],
    },

    "penzion": {
        "name_cs": "penziony",
        "name_genitive_pl": "penziony",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "penzion",
        "search_query": "penzion ubytování {city}",
        "places_type": "lodging",
        "osm_filter": '["tourism"~"guest_house|hostel|hotel"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom 90 % cestovatelů hledá ubytování "
            "online a rezervuje přes web ještě před příjezdem"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat vaše pokoje a přilákat přímé rezervace – "
            "bez provizí od Booking.com nebo Airbnb"
        ),
        "email_cta": "Pracujeme s penziony a ubytováními {city_phrase}.",
        "taglines": [
            "Váš domov daleko od domova",
            "Pohodlné ubytování v srdci regionu",
            "Odpočiňte si u nás",
            "Kde se hosté rádi vracejí",
            "Klid, pohoda a přátelská péče",
            "Ubytování s duší",
        ],
        "subtitles": [
            "Útulné pokoje, domácí snídaně a srdečná péče v každém detailu.",
            "Rodinné ubytování s přátelskou atmosférou a krásným výhledem.",
            "Pohodlné pokoje a vynikající snídaně – ideální základ pro výlety.",
        ],
        "about_texts": [
            "Jsme rodinný penzion s dlouholetou tradicí pohostinství. Naši hosté u nás nacházejí klid, útulné pokoje a domácí snídaně připravené každé ráno s láskou. Těšíme se na vás!",
            "Náš penzion stojí v klidném prostředí s výbornou dostupností do okolních atraktivit. Nabízíme útulné pokoje, bezplatné parkování a snídaně z lokálních surovin. Udělejte si radost a navštivte nás.",
            "Věříme, že dobré ubytování je základ skvělého výletu. Proto se staráme o každý detail – od pohodlných postelí po domácí snídaně a tipy na nejhezčí místní trasy.",
        ],
        "about_short": [
            "Rodinný penzion s domácí atmosférou a skvělými snídaněmi.",
            "Útulné pokoje a přátelská obsluha.",
            "Pohodlné ubytování s přátelskou péčí.",
        ],
    },

    "kosmetika": {
        "name_cs": "kosmetické salony",
        "name_genitive_pl": "kosmetické salony",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "kosmetický salon",
        "search_query": "kosmetický salon {city}",
        "places_type": "beauty_salon",
        "osm_filter": '["shop"="beauty"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom klientky hledají kosmetický salon "
            "online a rozhodují se podle portfolia a recenzí"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat vaše služby a umožnit online rezervace – "
            "klientky to dnes očekávají"
        ),
        "email_cta": "Pracujeme s kosmetickými salony {city_phrase}.",
        "taglines": [
            "Krása je naše vášeň",
            "Péče, která proměňuje",
            "Váš salon krásy",
            "Kde se cítíte výjimečně",
            "Profesionální péče o vaši krásu",
            "Přijďte, odejdete jinak",
        ],
        "subtitles": [
            "Profesionální kosmetická péče přizpůsobená vašim potřebám.",
            "Relaxace a krása v jednom – přijďte si odpočinout a zkrásnet.",
            "Individuální přístup a prémiové produkty pro vaši pleť.",
        ],
        "about_texts": [
            "Jsme kosmetický salon s vášní pro krásu a péči o pleť. Každé ošetření přizpůsobujeme individuálním potřebám klientky a používáme pouze prémiové produkty. Naším cílem je, abyste od nás odcházely krásné a spokojené.",
            "Věříme, že péče o sebe je investice do pohody. V našem salonu najdete profesionální kosmetiku, relaxační ošetření a přátelskou atmosféru, kde se budete cítit jako doma.",
            "Náš tým zkušených kosmetiček se stará o to, aby každá návštěva byla pro vás příjemným zážitkem. Nabízíme širokou škálu ošetření přizpůsobených typu vaší pleti.",
        ],
        "about_short": [
            "Profesionální kosmetika a individuální přístup.",
            "Péče o vaši krásu s láskou a precizností.",
            "Salon krásy, kde se cítíte výjimečně.",
        ],
    },

    "kadernictvi": {
        "name_cs": "kadeřnictví",
        "name_genitive_pl": "kadeřnictví",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "kadeřnictví",
        "search_query": "kadeřnictví {city}",
        "places_type": "hair_care",
        "osm_filter": '["shop"="hairdresser"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom zákazníci hledají kadeřnictví "
            "online, prohlíží portfolio a hledají online rezervace"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat vaše práce a umožnit jednoduchou online "
            "rezervaci – zákazníci to dnes vyžadují"
        ),
        "email_cta": "Pracujeme s kadeřnictvími {city_phrase}.",
        "taglines": [
            "Váš styl, naše vášeň",
            "Kde vlasy mluví za vás",
            "Střih, který vám sluší",
            "Proměňujeme image, měníme náladu",
            "Profesionální péče o vaše vlasy",
            "Kadeřnictví s osobním přístupem",
        ],
        "subtitles": [
            "Profesionální kadeřnické služby s individuálním přístupem ke každému zákazníkovi.",
            "Střihy, barvy a styling od zkušených kadeřníků s vášní pro krásu.",
            "Moderní techniky, prémiové produkty a přátelská atmosféra.",
        ],
        "about_texts": [
            "Jsme kadeřnictví s vášní pro vlasy a styling. Každého klienta bereme individuálně a navrhneme styl, který mu skutečně sluší. Používáme prémiové produkty a sledujeme nejnovější trendy.",
            "Naše kadeřnictví vzniklo z lásky ke kráse a transformaci. Věříme, že správný střih a barva dokáže proměnit nejen vzhled, ale i náladu. Přijďte se přesvědčit!",
            "Máme zkušený tým kadeřníků, kteří milují svou práci. Ať hledáte klasiku nebo moderní trend, najdete u nás to, co vám sedí. Těšíme se na vás!",
        ],
        "about_short": [
            "Kadeřnictví s vášní pro styl a individualitu.",
            "Profesionální střihy a barvy s osobním přístupem.",
            "Váš styl v dobrých rukou.",
        ],
    },

    "zubni": {
        "name_cs": "zubní ordinace",
        "name_genitive_pl": "zubní ordinace",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "zubní ordinaci",
        "search_query": "zubní ordinace zubař {city}",
        "places_type": "dentist",
        "osm_filter": '["amenity"="dentist"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – pacienti dnes hledají zubaře online "
            "a rozhodují se podle webu, než vůbec zavolají"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat vaše služby, tým a umožnit online objednání "
            "– pacienti to čím dál více očekávají"
        ),
        "email_cta": "Pracujeme se zubními ordinacemi {city_phrase}.",
        "taglines": [
            "Váš úsměv je naší prioritou",
            "Zdravé zuby, spokojený pacient",
            "Moderní stomatologie s lidským přístupem",
            "Péče o váš úsměv",
            "Kde se zubaře nebojíte",
            "Profesionální a přátelská stomatologie",
        ],
        "subtitles": [
            "Moderní zubní péče v příjemném prostředí a s přátelským přístupem.",
            "Zdravé zuby a krásný úsměv – to je náš cíl pro každého pacienta.",
            "Preventivní i estetická stomatologie s důrazem na bezbolestnost.",
        ],
        "about_texts": [
            "Jsme moderní zubní ordinace s důrazem na komfort pacienta a nejnovější technologie. Naším cílem je, aby návštěva zubaře byla co nejpříjemnější. Věříme v preventivní přístup a dlouhodobou péči.",
            "V naší ordinaci dbáme na to, aby se každý pacient cítil bezpečně a pohodlně. Používáme moderní vybavení a šetrné metody léčby. Rádi vás přivítáme – i když jste u zubaře nervózní.",
            "Nabízíme kompletní zubní péči od prevence a čištění až po estetickou stomatologii a implantáty. Každého pacienta bereme individuálně a péči přizpůsobujeme jeho potřebám.",
        ],
        "about_short": [
            "Moderní stomatologie s přátelským přístupem.",
            "Péče o váš úsměv v komfortním prostředí.",
            "Zubní ordinace, kde se nebojíte.",
        ],
    },

    "masaze": {
        "name_cs": "masážní salony",
        "name_genitive_pl": "masážní salony",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "masážní salon",
        "search_query": "masáže wellness salon {city}",
        "places_type": "spa",
        "osm_filter": '["shop"~"massage|wellness"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom klienti hledají masáže online "
            "a rozhodují se podle prostředí a procedur ještě před objednáním"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat vaše procedury a umožnit snadné objednání "
            "– klienti to dnes očekávají"
        ),
        "email_cta": "Pracujeme s masážními salony a wellness studii {city_phrase}.",
        "taglines": [
            "Váš prostor pro klid a regeneraci",
            "Kde tělo i mysl najdou odpočinek",
            "Péče, která obnovuje energii",
            "Relaxace jako umění",
            "Chvíle jen pro vás",
            "Harmonie těla a duše",
        ],
        "subtitles": [
            "Profesionální masáže a wellness procedury přizpůsobené vašim potřebám.",
            "Zapomeňte na každodenní stres – přijďte si odpočinout a načerpat novou energii.",
            "Relaxační i sportovní masáže, aromaterapie a speciální procedury na jednom místě.",
        ],
        "about_texts": [
            "Jsme masážní studio s vášní pro relaxaci a péči o tělo. Každou proceduru přizpůsobujeme individuálním potřebám klienta a věříme, že pravidelná masáž je investice do zdraví a pohody.",
            "Naše studio vzniklo z touhy nabídnout lidem prostor, kde mohou skutečně vypnout. Pracujeme s prověřenými technikami, kvalitnými oleji a srdcem na správném místě. Přijďte si to sami vyzkoušet.",
            "Věříme, že každý si zaslouží chvíli klidu. Proto se věnujeme každému klientovi individuálně a vytváříme atmosféru, ve které se okamžitě cítíte bezpečně a uvolněně.",
        ],
        "about_short": [
            "Profesionální masáže a wellness v příjemném prostředí.",
            "Váš ostrůvek klidu a relaxace v srdci města.",
            "Masážní studio s individuálním přístupem a srdcem.",
        ],
    },

    "fyzioterapie": {
        "name_cs": "fyzioterapie",
        "name_genitive_pl": "fyzioterapeuty",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "fyzioterapii",
        "search_query": "fyzioterapie {city}",
        "places_type": "physiotherapist",
        "osm_filter": '["healthcare"="physiotherapist"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom pacienti hledají fyzioterapeuta "
            "online a rozhodují se podle specializace a důvěryhodnosti ještě před objednáním"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat vaše terapie a umožnit snadné objednání "
            "– pacienti to dnes očekávají"
        ),
        "email_cta": "Pracujeme s fyzioterapeuty a rehabilitačními pracovišti {city_phrase}.",
        "taglines": [
            "Pohyb bez bolesti",
            "Návrat k pohybu, který vás baví",
            "Terapie, která řeší příčinu, ne jen příznak",
            "Vaše cesta zpět do kondice",
            "Odborná péče o pohybový aparát",
            "Když tělo potřebuje restart",
        ],
        "subtitles": [
            "Individuální fyzioterapie zaměřená na příčinu potíží — od akutní bolesti po dlouhodobou rehabilitaci.",
            "Moderní fyzioterapeutické metody a individuální přístup ke každému pacientovi.",
            "Pomáháme od bolesti zad, po úrazech i operacích — a učíme tělo, jak se problémům vyhnout.",
        ],
        "about_texts": [
            "Jsme fyzioterapeutické pracoviště s individuálním přístupem ke každému pacientovi. Nehledáme rychlá řešení, ale skutečnou příčinu potíží — a společně s vámi pracujeme na jejím odstranění.",
            "Věříme, že pohyb je základ zdraví. Pomáháme pacientům od bolesti, po úrazech i operacích, a hlavně je učíme, jak se k potížím nevracet. Terapii vždy stavíme na důkladném vyšetření.",
            "Naše praxe kombinuje osvědčené fyzioterapeutické postupy s moderními metodami. Každá terapie začíná rozhovorem a vyšetřením — protože stejná bolest může mít u každého jinou příčinu.",
        ],
        "about_short": [
            "Individuální fyzioterapie zaměřená na příčinu potíží.",
            "Odborná péče o pohybový aparát s lidským přístupem.",
            "Fyzioterapie a rehabilitace pro všechny generace.",
        ],
    },

    # 15. 10. 2026: ctyri nove obory pribuzne psychologum (odezva 2,6 %).
    # logoped/vyziva/kouc sdili sablonu, repo i fotky s psychologem;
    # veterinar ma vlastni repo (sablona zubni). Vyhodnotit po ~2 tydnech.
    "logoped": {
        "name_cs": "logopedie",
        "name_genitive_pl": "logopedy",
        "name_cs_4": "logopedii",
        "search_query": "logopedie {city}",
        "places_type": "health",
        "osm_filter": '["healthcare"="speech_therapist"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom rodiče hledají logopeda online "
            "a rozhodují se podle důvěryhodnosti a přístupu ještě před objednáním"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe představit vaši péči a usnadnit rodičům objednání "
            "– u péče o děti rozhoduje důvěra na první pohled"
        ),
        "email_cta": "Pracujeme s logopedy a terapeuty {city_phrase}.",
        "taglines": [
            "Když slova potřebují pomoc",
            "Řeč je brána do světa",
            "Mluvit s radostí a bez obav",
            "Péče o řeč pro děti i dospělé",
            "Správná výslovnost, větší sebevědomí",
            "Krok za krokem ke krásné řeči",
        ],
        "subtitles": [
            "Logopedická péče pro děti i dospělé — trpělivě, hravě a s výsledky.",
            "Pomáháme s výslovností, opožděným vývojem řeči i poruchami komunikace.",
            "Individuální logopedická terapie v příjemném a bezpečném prostředí.",
        ],
        "about_texts": [
            "Jsme logopedická praxe s individuálním přístupem ke každému klientovi. S dětmi pracujeme hravě a beze stresu, s dospělými diskrétně a efektivně — protože každá řeč si zaslouží být slyšet.",
            "Věříme, že schopnost dobře komunikovat otevírá dveře. Pomáháme dětem s výslovností a vývojem řeči, dospělým po úrazech i s trémou z mluveného projevu. Terapii vždy stavíme na důkladné diagnostice.",
            "Naše poradna kombinuje osvědčené logopedické postupy s hravými moderními metodami. Rodiče u nás vždy vědí, na čem pracujeme a jak mohou doma pomoci.",
        ],
        "about_short": [
            "Logopedická péče pro děti i dospělé.",
            "Trpělivá terapie řeči s individuálním přístupem.",
            "Pomáháme najít cestu ke krásné a jisté řeči.",
        ],
    },

    "vyziva": {
        "name_cs": "výživové poradenství",
        "name_genitive_pl": "výživové poradce",
        "name_cs_4": "výživové poradenství",
        "search_query": "výživový poradce {city}",
        "places_type": "health",
        "osm_filter": '["healthcare"="dietitian"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom klienti hledají výživového poradce "
            "online a rozhodují se podle přístupu a výsledků ještě před první konzultací"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe představit váš přístup a výsledky klientů "
            "– u služby postavené na důvěře rozhoduje první dojem"
        ),
        "email_cta": "Pracujeme s výživovými poradci a terapeuty {city_phrase}.",
        "taglines": [
            "Jídlo jako cesta ke zdraví",
            "Změna, která vydrží",
            "Bez diet a bez výčitek",
            "Výživa šitá na míru vám",
            "Zdraví začíná na talíři",
            "Jezte lépe, žijte lépe",
        ],
        "subtitles": [
            "Výživové poradenství postavené na vědě, ne na zázračných dietách.",
            "Individuální jídelníčky a dlouhodobá podpora — pro hubnutí, zdraví i výkon.",
            "Pomáháme změnit stravování tak, aby změna vydržela celý život.",
        ],
        "about_texts": [
            "Jsme výživová poradna s individuálním přístupem. Nevěříme na zázračné diety — věříme na udržitelné změny, které sedí vašemu životu. Každé doporučení stavíme na důkladném rozboru vašich návyků.",
            "Pomáháme klientům zhubnout, nabrat energii i zlepšit zdravotní výsledky. Jídelníček vždy skládáme z jídel, která vám chutnají — protože jen taková změna vydrží.",
            "Naše poradenství kombinuje aktuální vědecké poznatky s praktickým přístupem. Žádné zákazy a tabulky navíc — jen srozumitelný plán a podpora, když ji potřebujete.",
        ],
        "about_short": [
            "Výživové poradenství bez zázračných diet.",
            "Individuální jídelníčky a dlouhodobá podpora.",
            "Udržitelná změna stravování pro zdraví i postavu.",
        ],
    },

    "kouc": {
        "name_cs": "koučink",
        "name_genitive_pl": "kouče",
        "name_cs_4": "koučink",
        "search_query": "kouč koučink {city}",
        "places_type": "health",
        "osm_filter": '["office"="coaching"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom klienti si kouče vybírají online "
            "a rozhodují se podle osobnosti a referencí ještě před prvním sezením"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe představit váš příběh, metodu a reference "
            "– u koučinku si klient kupuje především důvěru ve vás"
        ),
        "email_cta": "Pracujeme s kouči a terapeuty {city_phrase}.",
        "taglines": [
            "Od přemýšlení k činům",
            "Váš potenciál, vaše pravidla",
            "Průvodce na cestě ke změně",
            "Otázky, které posouvají",
            "Z místa, kde jste, tam, kde chcete být",
            "Change začíná rozhovorem",
        ],
        "subtitles": [
            "Profesionální koučink pro osobní i pracovní rozvoj.",
            "Pomáhám lidem najít směr, odvahu a konkrétní kroky ke změně.",
            "Individuální koučink postavený na důvěře a jasných cílech.",
        ],
        "about_texts": [
            "Koučink vnímám jako partnerství. Nedávám hotové rady — pokládám otázky, které vám pomohou najít vlastní odpovědi. A pak vás podržím, když je proměňujete v činy.",
            "Pracuji s lidmi, kteří chtějí růst — v kariéře, podnikání i osobním životě. Každá spolupráce začíná nezávazným rozhovorem, kde zjistíme, jestli si sedneme.",
            "Věřím, že největší překážky i největší zdroje máme v sobě. Pomáhám klientům obojí objevit a využít — strukturovaně, s respektem a s humorem.",
        ],
        "about_short": [
            "Koučink pro osobní i profesní rozvoj.",
            "Partnerství na cestě ke změně.",
            "Od cílů ke konkrétním krokům.",
        ],
    },

    "veterinar": {
        "name_cs": "veterina",
        "name_genitive_pl": "veterináře",
        "name_cs_4": "veterinu",
        "search_query": "veterinář {city}",
        "places_type": "veterinary_care",
        "osm_filter": '["amenity"="veterinary"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom majitelé zvířat hledají veterináře "
            "online a potřebují rychle najít ordinační hodiny a kontakt"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat vaše služby, ordinační hodiny a pohotovost "
            "– majitelé zvířat je hledají hlavně z telefonu"
        ),
        "email_cta": "Pracujeme s veterinárními ordinacemi {city_phrase}.",
        "taglines": [
            "Péče, které váš mazlíček věří",
            "Zdraví vašich zvířat na prvním místě",
            "Veterina s lidským přístupem",
            "Pro psy, kočky i drobná zvířata",
            "Když je láska čtyřnohá",
            "Moderní péče o vaše zvířata",
        ],
        "subtitles": [
            "Kompletní veterinární péče — prevence, ošetření i chirurgie na jednom místě.",
            "Moderní vybavení a laskavý přístup ke zvířatům i jejich pánům.",
            "Preventivní prohlídky, očkování, ošetření i poradenství pro vaše mazlíčky.",
        ],
        "about_texts": [
            "Jsme veterinární ordinace s laskavým přístupem ke zvířatům i jejich majitelům. Víme, že váš mazlíček je člen rodiny — a tak se k němu chováme při každém ošetření.",
            "Naše ordinace poskytuje kompletní péči od prevence po chirurgii. Moderní vybavení nám umožňuje rychlou diagnostiku, klidné prostředí zase vyšetření beze stresu.",
            "Ke každému zvířeti přistupujeme individuálně a majitelům vždy srozumitelně vysvětlíme, co jejich mazlíčka čeká. Prevence je u nás základ — nejlepší nemoc je ta, která nepřijde.",
        ],
        "about_short": [
            "Kompletní veterinární péče pro vaše mazlíčky.",
            "Veterina s moderním vybavením a laskavým přístupem.",
            "Prevence, ošetření i poradenství na jednom místě.",
        ],
    },

    "autoservis": {
        "name_cs": "autoservisy",
        "name_genitive_pl": "autoservisy",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "autoservis",
        "search_query": "autoservis {city}",
        "places_type": "car_repair",
        "osm_filter": '["shop"="car_repair"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom zákazníci hledají autoservis "
            "online a rozhodují se podle webu dřív, než vůbec zavolají"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat vaše služby a usnadnit zákazníkům objednání "
            "– většina lidí hledá servis z telefonu"
        ),
        "email_cta": "Pracujeme s autoservisy {city_phrase}.",
        "taglines": [
            "Váš spolehlivý partner na cestách",
            "Poctivý servis, férová cena",
            "Staráme se o vaše auto jako o vlastní",
            "Profesionální autoservis s tradicí",
            "Rychle, spolehlivě, za rozumnou cenu",
            "Opravíme vše – od oleje po motor",
        ],
        "subtitles": [
            "Kompletní péče o vaše vozidlo – servis, diagnostika a pneuservis na jednom místě.",
            "Moderní vybavení, zkušení mechanici a férové ceny. Objednejte se ještě dnes.",
            "Záruční i pozáruční servis všech značek. Rychlá diagnostika, spolehlivé opravy.",
        ],
        "about_texts": [
            "Jsme rodinný autoservis s dlouholetou tradicí a vášní pro automobily. Každé vozidlo bereme jako vlastní – opravujeme pečlivě, rychle a za férovú cenu. Naším cílem je, abyste odjeli spokojení a mohli se kdykoli vrátit.",
            "Náš autoservis vznikl z lásky k technice a touhy pomáhat lidem na cestách. Máme moderní diagnostické vybavení a tým zkušených mechaniků. Provádíme záruční i pozáruční servis všech značek a modelů.",
            "Věříme, že dobrý autoservis je o důvěře. Proto vždy předem sdělíme rozsah prací a jejich cenu – bez překvapení. Pracujeme rychle, kvalitně a stojíme si za svou prací.",
        ],
        "about_short": [
            "Spolehlivý autoservis s férovými cenami a moderním vybavením.",
            "Pečujeme o vaše vozidlo s odborností a poctivostí.",
            "Rychlé opravy, profesionální diagnostika, férový přístup.",
        ],
    },

    "psycholog": {
        "name_cs": "psychologické poradny",
        "name_genitive_pl": "psychology a terapeuty",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "psychologickou poradnu",
        "search_query": "psycholog terapeut poradna {city}",
        "places_type": "doctor",
        "osm_filter": '["healthcare"~"psychotherapist|psychologist"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – klienti hledají psychologa online "
            "a důvěra začíná tím, jak prezentujete sebe a svůj přístup"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat váš přístup, specializaci a umožnit "
            "jednoduché objednání – první dojem je klíčový"
        ),
        "email_cta": "Pracujeme s psychology a terapeuty {city_phrase}.",
        "taglines": [
            "Bezpečné místo pro vaše myšlenky",
            "Cesta k sobě samému",
            "Odborná pomoc s lidským přístupem",
            "Váš prostor pro růst",
            "Psychologie, která mění životy",
            "Přijďte, jak jste. Odejdete silnější.",
        ],
        "subtitles": [
            "Profesionální psychologická podpora v bezpečném a přátelském prostředí.",
            "Individuální terapie zaměřená na vaše potřeby a cíle.",
            "Odborná péče s empatickým přístupem pro dospělé i mladé.",
        ],
        "about_texts": [
            "Jsem psycholog s vášní pro pomoc lidem na jejich cestě k sobě samým. Pracuji s dospělými i dospívajícími a specializuji se na úzkosti, vztahová témata a osobní rozvoj. Moje ordinace je bezpečný prostor, kde se nemusíte bát být sami sebou.",
            "Věřím, že každý člověk má v sobě sílu překonat těžkosti – někdy potřebuje jen průvodce. Nabízím individuální terapii, párové poradenství a skupinové workshopy. Přijďte, jak jste.",
            "V mé praxi klademe důraz na individuální přístup, respekt a diskrétnost. Pracujeme s různými terapeutickými metodami a přizpůsobujeme postup vašim potřebám a cílům.",
        ],
        "about_short": [
            "Bezpečné místo pro vaše myšlenky a emoce.",
            "Odborná psychologická pomoc s empatickým přístupem.",
            "Terapie přizpůsobená vašim individuálním potřebám.",
        ],
    },

    "elektrikari": {
        "name_cs": "elektrikáři",
        "name_genitive_pl": "elektrikáře",   # do vety "weby pro ... v Cesku"
        "name_cs_4": "elektrikářskou firmu",
        "search_query": "elektrikář {city}",
        "places_type": "electrician",
        "osm_filter": '["craft"="electrician"]',
        "email_problem_no_web": (
            "nemáte vlastní webové stránky – přitom zákazníci hledají elektrikáře "
            "online a vybírají podle referencí a důvěryhodnosti ještě před prvním telefonátem"
        ),
        "email_problem_bad_web": (
            "web by mohl lépe prezentovat vaše služby a reference "
            "– zákazníci dnes řemeslníka hledají z telefonu"
        ),
        "email_cta": "Pracujeme s řemeslníky a elektrikáři {city_phrase}.",
        "taglines": [
            "Elektřina pod kontrolou",
            "Poctivé řemeslo, férová cena",
            "Od zásuvky po kompletní rozvody",
            "Elektroinstalace, na které se spolehnete",
            "Rychle, bezpečně, se zárukou",
            "Váš elektrikář do domu i firmy",
        ],
        "subtitles": [
            "Elektroinstalace, opravy a revize pro domácnosti i firmy — rychle a se zárukou.",
            "Od výměny zásuvky po kompletní rozvody v novostavbě. Přijedeme, poradíme, naceníme předem.",
            "Spolehlivý elektrikář pro váš dům, byt i provozovnu. Cena vždy předem.",
        ],
        "about_texts": [
            "Jsme parta vyučených elektrikářů s praxí na stavbách i v domácnostech. Každou zakázku — malou i velkou — odvádíme pořádně, bezpečně a se zárukou. Cenu znáte předem a po práci po sobě uklidíme.",
            "Elektřina je řemeslo, kde se nevyplácí šetřit na kvalitě. Pracujeme podle platných norem, používáme kvalitní materiál a za svou prací si stojíme. Od drobných oprav po kompletní elektroinstalace.",
            "Věříme, že dobrý řemeslník se pozná podle toho, že přijede, kdy slíbil, a cena platí, jak se domluvila. Přesně tak pracujeme — proto se k nám zákazníci vracejí a doporučují nás dál.",
        ],
        "about_short": [
            "Elektroinstalace, opravy a revize se zárukou.",
            "Poctivé elektrikářské řemeslo pro domácnosti i firmy.",
            "Váš spolehlivý elektrikář v okolí.",
        ],
    },

    # 4. 12. 2026: E-SHOPY — obor JEN pro kampaň „asistent“ (kampan.py).
    # Demo se pro něj nikdy nevyrábí, proto chybí texty pro šablonu webu
    # (taglines, about…) a nemá demo repozitář ani stock fotky.
    # OSM nemá pro e-shopy použitelný tag → prázdný osm_filter = OSM se
    # nevolá vůbec (main.py), kontakty jdou jen z Firmy.cz.
    "eshop": {
        "name_cs": "e-shopy",
        "name_genitive_pl": "e-shopy",
        "name_cs_4": "e-shop",
        "search_query": "e-shop {city}",
        "places_type": "store",
        "osm_filter": "",
        "taglines": [],
        "subtitles": [],
        "about_texts": [],
        "about_short": [],
    },

    # 4. 12. 2026: SLOVENSKO — testovací kampaň (značka StránkyPreVás,
    # strankyprevas.sk, schránka info@strankyprevas.sk). Klíče končící na
    # "_sk" patří slovenskému trhu (viz market_of níž): slovenské texty,
    # hledání na Slovensku, bez Firmy.cz, vlastní odesílací účet i denní strop.
    "psycholog_sk": {
        "name_cs": "psychológovia a terapeuti (SK)",
        "name_genitive_pl": "psychológov a terapeutov",
        "name_cs_4": "psychologickú prax",
        "search_query": "psychológ psychoterapeut {city}",
        "places_type": "doctor",
        "osm_filter": '["healthcare"~"psychotherapist|psychologist"]',
        "email_problem_no_web": (
            "nemáte vlastnú webovú stránku – klienti pritom hľadajú psychológa online "
            "a dôvera sa začína tým, ako predstavíte seba a svoj prístup"
        ),
        "email_problem_bad_web": (
            "web by mohol lepšie predstaviť váš prístup a špecializáciu a uľahčiť "
            "objednanie – prvý dojem je kľúčový"
        ),
        "email_cta": "Robím weby pre psychológov a terapeutov {city_phrase}.",
        "taglines": [
            "Bezpečné miesto pre vaše myšlienky",
            "Cesta k sebe samému",
            "Odborná pomoc s ľudským prístupom",
            "Váš priestor pre rast",
            "Príďte takí, akí ste",
            "Miesto, kde vás niekto naozaj počúva",
        ],
        "subtitles": [
            "Profesionálna psychologická podpora v bezpečnom a priateľskom prostredí.",
            "Individuálna terapia zameraná na vaše potreby a ciele.",
            "Odborná starostlivosť s empatickým prístupom pre dospelých aj mladých.",
        ],
        "about_texts": [
            "Venujem sa psychológii, pretože ma napĺňa sprevádzať ľudí na ich ceste k sebe samým. Pracujem s dospelými aj dospievajúcimi a zameriavam sa na úzkosti, vzťahové témy a osobný rozvoj. Moja prax je bezpečný priestor, kde sa nemusíte báť byť sami sebou.",
            "Verím, že každý človek má v sebe silu zvládnuť ťažké obdobia – niekedy potrebuje len sprievodcu. Ponúkam individuálnu terapiu aj párové poradenstvo. Príďte takí, akí ste.",
            "V mojej praxi kladiem dôraz na individuálny prístup, rešpekt a diskrétnosť. Pracujem s rôznymi terapeutickými metódami a postup vždy prispôsobujem vašim potrebám a cieľom.",
        ],
        "about_short": [
            "Bezpečné miesto pre vaše myšlienky a emócie.",
            "Odborná psychologická pomoc s empatickým prístupom.",
            "Terapia prispôsobená vašim individuálnym potrebám.",
        ],
        # Slova pro slovenský oslovovací mail (email_template.generate_email_sk).
        "sk_pre_koho": "pre psychológov a terapeutov",
        "sk_hladanie": "psychológov",
        "sk_podnik": "vašu prax",
        "sk_k_nemu": "k nej",
        "sk_referencie": "avis-terapie.cz alebo terapiepolacek.cz",
    },

    # 7. 12. 2026: Slovensko — víc oborů zároveň. Psychologové mají malý trh
    # (seznam měst skoro projetý) a nabídek dostávají hodně („ste asi 8.“).
    # Šablony: překlad masaze-retro.html (vítěz českého A/B) a kvetinarstvi.html.
    "masaze_sk": {
        "name_cs": "masážne salóny (SK)",
        "name_genitive_pl": "masážnych salónov",
        "name_cs_4": "masážny salón",
        "search_query": "masáže masážny salón {city}",
        "places_type": "spa",
        "osm_filter": '["shop"~"massage|wellness"]',
        "email_problem_no_web": (
            "nemáte vlastnú webovú stránku – klienti pritom hľadajú masáže online "
            "a rozhodujú sa podľa prostredia a ponuky ešte pred objednaním"
        ),
        "email_problem_bad_web": (
            "web by mohol lepšie predstaviť vaše masáže a uľahčiť objednanie – "
            "klienti to dnes očakávajú"
        ),
        "email_cta": "Robím weby pre masážne salóny {city_phrase}.",
        "sk_pre_koho": "pre masážne salóny a masérov",
        "sk_hladanie": "masáží",
        "sk_podnik": "váš salón",
        "sk_k_nemu": "k nemu",
        "sk_referencie": "lymfanelle.cz alebo petrakovalska.cz",
        "taglines": [
            "Váš priestor pre pokoj a regeneráciu",
            "Kde si telo aj myseľ oddýchnu",
            "Starostlivosť, ktorá vracia energiu",
            "Chvíľa len pre vás",
            "Harmónia tela a duše",
        ],
        "subtitles": [
            "Profesionálne masáže prispôsobené vašim potrebám.",
            "Zabudnite na každodenný stres – príďte si oddýchnuť a načerpať novú energiu.",
            "Relaxačné aj športové masáže na jednom mieste.",
        ],
        "about_texts": [
            "Sme masážne štúdio, ktoré má rado svoju prácu. Každú masáž prispôsobujeme potrebám klienta a veríme, že pravidelná masáž je investícia do zdravia a pohody.",
            "Naše štúdio vzniklo z túžby ponúknuť ľuďom miesto, kde môžu naozaj vypnúť. Pracujeme s overenými technikami a kvalitnými olejmi. Príďte si to vyskúšať.",
            "Veríme, že každý si zaslúži chvíľu pokoja. Preto sa každému klientovi venujeme individuálne a vytvárame atmosféru, v ktorej sa hneď cítite príjemne a uvoľnene.",
        ],
        "about_short": [
            "Profesionálne masáže v príjemnom prostredí.",
            "Váš ostrov pokoja a oddychu.",
            "Masážne štúdio s individuálnym prístupom.",
        ],
    },
    "kvetinarstvi_sk": {
        "name_cs": "kvetinárstva (SK)",
        "name_genitive_pl": "kvetinárstiev",
        "name_cs_4": "kvetinárstvo",
        "search_query": "kvetinárstvo kvety {city}",
        "places_type": "florist",
        "osm_filter": '["shop"="florist"]',
        "email_problem_no_web": (
            "nemáte vlastnú webovú stránku – ľudia pritom dnes hľadajú kvety a kytice "
            "online a rozhodujú sa podľa fotiek vašej práce"
        ),
        "email_problem_bad_web": (
            "web by mohol lepšie ukázať vaše kytice – zákazníci si vyberajú podľa "
            "fotografií ešte predtým, než k vám prídu"
        ),
        "email_cta": "Robím weby pre kvetinárstva {city_phrase}.",
        "sk_pre_koho": "pre kvetinárstva",
        "sk_hladanie": "kvetinárstiev",
        "sk_podnik": "vaše kvetinárstvo",
        "sk_k_nemu": "k nemu",
        "sk_referencie": "kvetinynyrany.cz alebo bylinarstvimedunka.cz",
        "taglines": [
            "Kytice, ktoré potešia srdce",
            "Kvety pre každú príležitosť",
            "Krása, ktorá rozkvitne u vás doma",
            "Kytice viazané s citom",
            "Čerstvé kvety každý deň",
            "Povedzte to kvetmi",
        ],
        "subtitles": [
            "Uviažeme kyticu na mieru pre každú príležitosť – od svadby až po malú radosť.",
            "Čerstvé rezané kvety a originálne kytice pre vás aj vašich blízkych.",
            "Každá kytica je originál, vytvorený s citom pre farby a detail.",
        ],
        "about_texts": [
            "Sme kvetinárstvo s láskou k farbám a detailu. Každú kyticu viažeme ručne z čerstvých kvetov a podľa príležitosti aj želania zákazníka. Veríme, že správna kytica povie viac než tisíc slov.",
            "Naše kvetinárstvo vzniklo z radosti z kvetov. Vyberáme čerstvé rezané kvety, viažeme kytice na svadby, oslavy aj bežné dni a radi poradíme s výberom. Príďte si po kúsok krásy.",
            "V našom kvetinárstve nájdete čerstvé kvety, svadobné aj smútočné väzby a darčekové kytice na mieru. Každú kyticu tvoríme s citom, aby urobila radosť obdarovanému aj vám.",
        ],
        "about_short": [
            "Čerstvé kvety a originálne kytice na mieru.",
            "Kytice s citom pre každú príležitosť.",
            "Ručne viazané kytice z čerstvých kvetov.",
        ],
    },

    # 12. 12. 2026: FRANCIE — připravená větev (značka Sites Pour Vous,
    # sitespourvous.fr, schránka contact@sitespourvous.fr). Klíče končící na
    # "_fr" patří francouzskému trhu (viz market_of níž): francouzské texty,
    # hledání ve Francii, bez Firmy.cz a bez Facebooku, vlastní odesílací účet
    # i denní strop. Generace se zapíná repo proměnnou FR_ENABLED=true; bez ní
    # se tyhle obory nikdy nepustí.
    # Slova pro oslovovací mail (email_template.generate_email_fr):
    #   fr_pour_qui    „je crée des sites internet {…}“
    #   fr_recherche   „En cherchant {…} à Angers…“
    #   fr_entreprise  „je suis tombé sur {…}“
    #   fr_son_nom     „pas trouvé de site internet {…}“
    #   fr_references  české klientské weby jako ukázka práce
    "elektrikar_fr": {
        "name_cs": "électriciens (FR)",
        "name_genitive_pl": "électriciens",
        "name_cs_4": "entreprise d'électricité",
        "search_query": "électricien {city}",
        "places_type": "electrician",
        "osm_filter": '["craft"="electrician"]',
        "email_problem_no_web": (
            "vous n'avez pas de site internet – alors que vos clients cherchent "
            "un électricien en ligne avant de décrocher le téléphone"
        ),
        "email_problem_bad_web": (
            "votre site pourrait mieux présenter vos prestations et faciliter "
            "la demande de devis depuis un téléphone"
        ),
        "email_cta": "Je crée des sites internet pour les électriciens {city_phrase}.",
        "fr_pour_qui": "pour les électriciens",
        "fr_recherche": "des électriciens",
        "fr_entreprise": "votre entreprise",
        "fr_son_nom": "à son nom",
        "fr_references": "elektrodudak.cz",
        "taglines": [
            "L'électricité en toute sécurité",
            "Votre électricien de confiance",
            "Un travail soigné, des prix annoncés à l'avance",
            "Installations, dépannages et mises aux normes",
            "Un artisan à votre écoute",
        ],
        "subtitles": [
            "Installation, rénovation et dépannage électrique pour les particuliers et les professionnels.",
            "Un devis clair avant de commencer et un chantier propre à la fin.",
            "Dépannage rapide, mise aux normes et installations neuves, avec garantie.",
        ],
        "about_texts": [
            "Nous sommes une entreprise d'électricité à taille humaine. Nous réalisons des installations neuves, des rénovations et des dépannages, toujours avec le même soin. Le prix est annoncé à l'avance et le travail est garanti.",
            "Artisans électriciens qualifiés, nous intervenons chez les particuliers comme chez les professionnels. Tableau électrique, prises, éclairage ou mise aux normes : nous vous expliquons ce qu'il y a à faire et combien cela coûte avant de commencer.",
            "Notre métier, c'est une électricité sûre et durable. Nous prenons le temps de comprendre votre besoin, nous respectons les délais annoncés et nous laissons toujours un chantier propre.",
        ],
        "about_short": [
            "Installation, dépannage et mise aux normes, avec garantie.",
            "Un électricien sérieux pour les particuliers et les professionnels.",
            "Votre électricien de proximité.",
        ],
    },
    "kvetinarstvi_fr": {
        "name_cs": "fleuristes (FR)",
        "name_genitive_pl": "fleuristes",
        "name_cs_4": "boutique de fleurs",
        "search_query": "fleuriste {city}",
        "places_type": "florist",
        "osm_filter": '["shop"="florist"]',
        "email_problem_no_web": (
            "vous n'avez pas de site internet – alors que l'on cherche aujourd'hui "
            "un fleuriste en ligne et que l'on choisit d'après les photos des bouquets"
        ),
        "email_problem_bad_web": (
            "votre site pourrait mieux mettre en valeur vos bouquets – les clients "
            "choisissent d'après les photos avant même de venir en boutique"
        ),
        "email_cta": "Je crée des sites internet pour les fleuristes {city_phrase}.",
        "fr_pour_qui": "pour les fleuristes",
        "fr_recherche": "des fleuristes",
        "fr_entreprise": "votre boutique",
        "fr_son_nom": "à son nom",
        "fr_references": "kvetinynyrany.cz",
        "taglines": [
            "Des bouquets qui font plaisir",
            "Des fleurs pour chaque occasion",
            "Dites-le avec des fleurs",
            "Des bouquets composés avec soin",
            "Des fleurs fraîches chaque jour",
            "La beauté des fleurs, chez vous",
        ],
        "subtitles": [
            "Nous composons votre bouquet sur mesure, du mariage à la petite attention du quotidien.",
            "Des fleurs fraîches et des bouquets originaux pour vous et pour ceux que vous aimez.",
            "Chaque bouquet est unique, composé avec le sens des couleurs et du détail.",
        ],
        "about_texts": [
            "Nous sommes une boutique de fleurs qui aime les couleurs et le détail. Chaque bouquet est composé à la main avec des fleurs fraîches, selon l'occasion et vos envies. Nous croyons qu'un bouquet bien choisi en dit plus que de longs discours.",
            "Notre boutique est née de l'amour des fleurs. Nous choisissons des fleurs fraîches, nous composons des bouquets pour les mariages, les fêtes et les jours ordinaires, et nous vous conseillons volontiers. Passez nous voir.",
            "Chez nous, vous trouverez des fleurs fraîches, des compositions de mariage et de deuil et des bouquets à offrir, réalisés sur mesure. Chaque création est faite avec soin, pour faire plaisir à la personne qui la reçoit comme à vous.",
        ],
        "about_short": [
            "Fleurs fraîches et bouquets sur mesure.",
            "Des bouquets composés avec soin pour chaque occasion.",
            "Des bouquets faits main avec des fleurs fraîches.",
        ],
    },
    "masaze_fr": {
        "name_cs": "praticiens en massage bien-être (FR)",
        "name_genitive_pl": "praticiens en massage bien-être",
        "name_cs_4": "cabinet de massage bien-être",
        "search_query": "massage bien-être {city}",
        "places_type": "spa",
        "osm_filter": '["shop"="massage"]',
        "email_problem_no_web": (
            "vous n'avez pas de site internet – alors que l'on cherche un massage "
            "en ligne et que l'on choisit d'après le lieu et les prestations"
        ),
        "email_problem_bad_web": (
            "votre site pourrait mieux présenter vos massages et faciliter la prise "
            "de rendez-vous"
        ),
        "email_cta": "Je crée des sites internet pour les praticiens en massage bien-être {city_phrase}.",
        "fr_pour_qui": "pour les praticiens en massage bien-être",
        "fr_recherche": "des massages bien-être",
        "fr_entreprise": "votre activité",
        "fr_son_nom": "à son nom",
        "fr_references": "lymfanelle.cz ou petrakovalska.cz",
        "taglines": [
            "Un moment de calme rien que pour vous",
            "Là où le corps et l'esprit se reposent",
            "Un soin qui redonne de l'énergie",
            "Votre parenthèse de détente",
            "L'harmonie du corps et de l'esprit",
        ],
        "subtitles": [
            "Des massages bien-être adaptés à vos besoins.",
            "Oubliez le stress du quotidien : venez vous détendre et reprendre des forces.",
            "Massages relaxants et massages toniques, au même endroit.",
        ],
        "about_texts": [
            "Nous pratiquons le massage bien-être avec passion. Chaque séance est adaptée à la personne et à ce dont son corps a besoin ce jour-là. Pour nous, un massage régulier est un vrai moment pour soi.",
            "Ce lieu est né de l'envie d'offrir un endroit où l'on peut vraiment déconnecter. Nous travaillons avec des techniques éprouvées et des huiles de qualité. Venez essayer.",
            "Chacun mérite un moment de calme. C'est pourquoi nous prenons le temps d'écouter chaque personne et nous créons une atmosphère dans laquelle on se sent tout de suite bien.",
        ],
        "about_short": [
            "Massages bien-être dans un cadre apaisant.",
            "Votre parenthèse de calme et de détente.",
            "Un accompagnement personnalisé, à votre écoute.",
        ],
    },

    # 14. 12. 2026: ŠVÉDSKO — připravená větev (značka Hemsidor för dig,
    # hemsidorfordig.se, vlastní schránka viz config.SE_SENDER_EMAIL). Klíče
    # končící na "_se" patří švédskému trhu (viz market_of níž): švédské texty,
    # hledání ve Švédsku jen přes OSM (žádný katalog), bez Firmy.cz a bez
    # Facebooku, vlastní odesílací účet i denní strop. Generace se zapíná repo
    # proměnnou SE_ENABLED=true; bez ní se tyhle obory nikdy nepustí.
    # Slova pro oslovovací mail (email_template.generate_email_se):
    #   se_for_vem     „jag gör hemsidor åt {…}“
    #   se_sokte       „När jag letade efter {…} i Västerås…“
    #   se_foretag     „hittade jag {…}“
    #   se_references  české klientské weby jako ukázka práce
    "elektrikar_se": {
        "name_cs": "elektriker (SE)",
        "name_genitive_pl": "elektriker",
        "name_cs_4": "elfirma",
        "search_query": "elektriker {city}",
        "places_type": "electrician",
        "osm_filter": '["craft"="electrician"]',
        "email_problem_no_web": (
            "du har ingen hemsida – trots att kunderna letar efter elektriker "
            "på nätet innan de ringer"
        ),
        "email_problem_bad_web": (
            "hemsidan skulle kunna visa upp dina tjänster bättre och göra det "
            "lättare att be om offert från mobilen"
        ),
        "email_cta": "Jag gör hemsidor åt elektriker {city_phrase}.",
        "se_for_vem": "elektriker",
        "se_sokte": "elektriker",
        "se_foretag": "din firma",
        "se_references": "elektrodudak.cz",
        "taglines": [
            "Trygg el, gjord på rätt sätt",
            "Din elektriker på orten",
            "Noggrant arbete till fast pris",
            "Elinstallationer, felsökning och service",
            "En elektriker som svarar i telefon",
        ],
        "subtitles": [
            "Elinstallationer, renoveringar och felsökning för privatpersoner och företag.",
            "Tydlig offert innan vi börjar och städat när vi går.",
            "Snabb felsökning, nya installationer och byte av elcentral, alltid med garanti.",
        ],
        "about_texts": [
            "Vi är en liten elfirma med behöriga elektriker. Vi gör nyinstallationer, renoveringar och felsökning, och är lika noggranna oavsett om jobbet är stort eller litet. Priset får du i förväg och arbetet lämnas med garanti.",
            "Vi är auktoriserade elinstallatörer och hjälper både privatpersoner och företag. Elcentral, uttag, belysning eller laddbox: vi förklarar vad som behöver göras och vad det kostar innan vi sätter igång. Som privatperson kan du använda ROT-avdraget.",
            "Vårt jobb är el som är säker och håller länge. Vi tar oss tid att förstå vad du behöver, håller de tider vi har lovat och lämnar alltid en ren arbetsplats efter oss.",
        ],
        "about_short": [
            "Installation, felsökning och service, med garanti.",
            "En pålitlig elektriker för privatpersoner och företag.",
            "Din elektriker på orten.",
        ],
    },
    "kvetinarstvi_se": {
        "name_cs": "blomsterbutiker (SE)",
        "name_genitive_pl": "blomsterbutiker",
        "name_cs_4": "blomsterbutik",
        "search_query": "blomsterbutik {city}",
        "places_type": "florist",
        "osm_filter": '["shop"="florist"]',
        "email_problem_no_web": (
            "du har ingen hemsida – trots att man i dag letar efter florist "
            "på nätet och väljer efter bilderna på buketterna"
        ),
        "email_problem_bad_web": (
            "hemsidan skulle kunna visa upp dina buketter bättre – kunderna "
            "väljer efter bilderna innan de ens kommer till butiken"
        ),
        "email_cta": "Jag gör hemsidor åt blomsterbutiker {city_phrase}.",
        "se_for_vem": "blomsterbutiker",
        "se_sokte": "blomsterbutiker",
        "se_foretag": "din butik",
        "se_references": "kvetinynyrany.cz",
        "taglines": [
            "Buketter som gör någon glad",
            "Blommor för livets alla tillfällen",
            "Säg det med blommor",
            "Buketter bundna med omsorg",
            "Färska blommor varje dag",
            "Blommor som gör hemmet vackrare",
        ],
        "subtitles": [
            "Vi binder buketten efter dina önskemål, från bröllop till en liten vardagsglädje.",
            "Färska blommor och personliga buketter till dig och dem du tycker om.",
            "Varje bukett är unik och bunden med känsla för färg och detaljer.",
        ],
        "about_texts": [
            "Vi är en blomsterbutik som tycker om färg och detaljer. Varje bukett binds för hand av färska blommor, efter tillfälle och önskemål. Vi tror att en väl vald bukett säger mer än många ord.",
            "Butiken kom till ur kärleken till blommor. Vi väljer färska snittblommor, binder buketter till bröllop, högtider och helt vanliga dagar, och ger gärna råd. Välkommen in.",
            "Hos oss hittar du färska blommor, bröllopsbinderier, begravningsbinderier och presentbuketter efter beställning. Allt görs med omsorg, så att både den som får blommorna och du själv blir nöjd.",
        ],
        "about_short": [
            "Färska blommor och buketter efter önskemål.",
            "Buketter bundna med omsorg för alla tillfällen.",
            "Handbundna buketter av färska blommor.",
        ],
    },
    "masaze_se": {
        "name_cs": "massörer (SE)",
        "name_genitive_pl": "massörer",
        "name_cs_4": "massagemottagning",
        "search_query": "massage {city}",
        "places_type": "spa",
        "osm_filter": '["shop"="massage"]',
        "email_problem_no_web": (
            "du har ingen hemsida – trots att man letar efter massage på nätet "
            "och väljer efter läge och behandlingar"
        ),
        "email_problem_bad_web": (
            "hemsidan skulle kunna visa upp dina behandlingar bättre och göra "
            "det lättare att boka tid"
        ),
        "email_cta": "Jag gör hemsidor åt massörer {city_phrase}.",
        "se_for_vem": "massörer",
        "se_sokte": "massörer",
        "se_foretag": "din verksamhet",
        "se_references": "lymfanelle.cz och petrakovalska.cz",
        "taglines": [
            "En stund av lugn, bara för dig",
            "Där kropp och sinne får vila",
            "Massage som ger ny energi",
            "Din paus i vardagen",
            "Balans för kropp och sinne",
        ],
        "subtitles": [
            "Massage som anpassas efter vad just du behöver.",
            "Släpp vardagsstressen: kom och varva ner och hämta nya krafter.",
            "Avslappnande och djupgående massage på samma ställe.",
        ],
        "about_texts": [
            "Vi arbetar med massage för att vi tycker om det. Varje behandling anpassas efter personen och efter vad kroppen behöver just den dagen. För oss är regelbunden massage en riktig stund för sig själv.",
            "Mottagningen kom till för att det skulle finnas ett ställe där man verkligen kan koppla av. Vi arbetar med beprövade tekniker och bra oljor. Massagen är godkänd som friskvård. Välkommen att prova.",
            "Alla förtjänar en lugn stund. Därför tar vi oss tid att lyssna på varje kund och skapar en miljö där man känner sig väl omhändertagen direkt.",
        ],
        "about_short": [
            "Massage i en lugn och trivsam miljö.",
            "Din stund av lugn och avkoppling.",
            "Personligt bemötande, med tid för dig.",
        ],
    },

    # 15. 12. 2026: FINSKO — připravená větev (značka Verkkosivut sinulle,
    # verkkosivutsinulle.fi, vlastní schránka viz config.FI_SENDER_EMAIL). Klíče
    # končící na "_fi" patří finskému trhu (viz market_of níž): finské texty,
    # hledání ve Finsku jen přes OSM (žádný katalog), bez Firmy.cz a bez
    # Facebooku, vlastní odesílací účet i denní strop. Generace se zapíná repo
    # proměnnou FI_ENABLED=true; bez ní se tyhle obory nikdy nepustí.
    # Slova pro oslovovací mail (email_template.generate_email_fi):
    #   fi_for_vem     „teen kotisivuja {…}“            (allativ množného čísla)
    #   fi_sokte       „Etsin {…} alueelta Tampere…“    (partitiv množného čísla)
    #   fi_foretag     „löysin {…}“
    #   fi_references  české klientské weby jako ukázka práce
    # Texty ukázek (taglines, about…) mluví k zákazníkům podniku, proto tykají;
    # mail podniku vyká („te“).
    "elektrikar_fi": {
        "name_cs": "sähköasentajat (FI)",
        "name_genitive_pl": "sähköasentajien",
        "name_cs_4": "sähköliike",
        "search_query": "sähköasentaja {city}",
        "places_type": "electrician",
        "osm_filter": '["craft"="electrician"]',
        "email_problem_no_web": (
            "teillä ei ole kotisivuja, vaikka asiakkaat etsivät sähköasentajaa "
            "verkosta ennen kuin soittavat"
        ),
        "email_problem_bad_web": (
            "kotisivut voisivat esitellä palvelunne paremmin ja tehdä "
            "tarjouspyynnöstä helpon myös puhelimella"
        ),
        "email_cta": "Teen kotisivuja sähköasentajille {city_phrase}.",
        "fi_for_vem": "sähköasentajille",
        "fi_sokte": "sähköasentajia",
        "fi_foretag": "yrityksenne",
        "fi_references": "elektrodudak.cz",
        "taglines": [
            "Turvalliset sähkötyöt kerralla kuntoon",
            "Oman alueesi sähköasentaja",
            "Huolellista työtä sovittuun hintaan",
            "Sähköasennukset, vianetsintä ja huolto",
            "Sähköasentaja, joka vastaa puhelimeen",
        ],
        "subtitles": [
            "Sähköasennukset, remontit ja vianetsintä kotitalouksille ja yrityksille.",
            "Selkeä tarjous ennen työn aloittamista ja siistit jäljet, kun lähdemme.",
            "Nopea vianetsintä, uudet asennukset ja sähkökeskuksen vaihdot, aina takuulla.",
        ],
        "about_texts": [
            "Olemme pieni sähköalan yritys, jossa työt tekevät pätevät sähköasentajat. Teemme uudisasennuksia, remontteja ja vianetsintää yhtä huolellisesti, oli työ iso tai pieni. Hinnan saat tietää etukäteen, ja työllä on takuu.",
            "Olemme rekisteröity sähköurakoitsija ja palvelemme sekä kotitalouksia että yrityksiä. Sähkökeskus, pistorasiat, valaistus tai latauslaite: kerromme ennen aloittamista, mitä pitää tehdä ja mitä se maksaa. Kotitalouksien töissä voit hyödyntää kotitalousvähennyksen.",
            "Työmme on sähköä, joka on turvallista ja kestää pitkään. Otamme selvää, mitä tarvitset, pidämme kiinni sovituista ajoista ja jätämme työmaan aina siistiksi.",
        ],
        "about_short": [
            "Asennukset, vianetsintä ja huolto takuulla.",
            "Luotettava sähköasentaja kotitalouksille ja yrityksille.",
            "Oman alueesi sähköasentaja.",
        ],
    },
    "kvetinarstvi_fi": {
        "name_cs": "kukkakaupat (FI)",
        "name_genitive_pl": "kukkakauppojen",
        "name_cs_4": "kukkakauppa",
        "search_query": "kukkakauppa {city}",
        "places_type": "florist",
        "osm_filter": '["shop"="florist"]',
        "email_problem_no_web": (
            "teillä ei ole kotisivuja, vaikka kukkakauppaa etsitään nykyään "
            "verkosta ja valinta tehdään kimppujen kuvien perusteella"
        ),
        "email_problem_bad_web": (
            "kotisivut voisivat esitellä kimppunne paremmin, sillä asiakkaat "
            "valitsevat kuvien perusteella jo ennen kuin tulevat liikkeeseen"
        ),
        "email_cta": "Teen kotisivuja kukkakaupoille {city_phrase}.",
        "fi_for_vem": "kukkakaupoille",
        "fi_sokte": "kukkakauppoja",
        "fi_foretag": "liikkeenne",
        "fi_references": "kvetinynyrany.cz",
        "taglines": [
            "Kimppuja, jotka ilahduttavat",
            "Kukkia elämän kaikkiin hetkiin",
            "Sano se kukkasin",
            "Huolella sidottuja kimppuja",
            "Tuoreita kukkia joka päivä",
            "Kukkia, jotka tekevät kodista kauniimman",
        ],
        "subtitles": [
            "Sidomme kimpun toiveidesi mukaan, häistä arjen pieneen iloon.",
            "Tuoreita kukkia ja yksilöllisiä kimppuja sinulle ja läheisillesi.",
            "Jokainen kimppu on ainutlaatuinen ja sidottu värejä ja yksityiskohtia ajatellen.",
        ],
        "about_texts": [
            "Olemme kukkakauppa, jossa pidetään väreistä ja yksityiskohdista. Jokainen kimppu sidotaan käsin tuoreista kukista tilaisuuden ja toiveiden mukaan. Uskomme, että hyvin valittu kimppu kertoo enemmän kuin monta sanaa.",
            "Liikkeemme syntyi rakkaudesta kukkiin. Valitsemme tuoreet leikkokukat, sidomme kimppuja häihin, juhliin ja aivan tavallisiin päiviin ja neuvomme mielellämme. Tervetuloa käymään.",
            "Meiltä saat tuoreita kukkia, hääkukkia, surusidontaa ja lahjakimppuja tilauksesta. Kaikki tehdään huolella, jotta sekä kukkien saaja että sinä itse olette tyytyväisiä.",
        ],
        "about_short": [
            "Tuoreita kukkia ja kimppuja toiveiden mukaan.",
            "Huolella sidottuja kimppuja kaikkiin tilaisuuksiin.",
            "Käsin sidottuja kimppuja tuoreista kukista.",
        ],
    },
    "masaze_fi": {
        "name_cs": "hierojat (FI)",
        "name_genitive_pl": "hierojien",
        "name_cs_4": "hieronta",
        "search_query": "hieronta {city}",
        "places_type": "spa",
        "osm_filter": '["shop"="massage"]',
        "email_problem_no_web": (
            "teillä ei ole kotisivuja, vaikka hierontaa etsitään verkosta "
            "ja valinta tehdään sijainnin ja hoitojen perusteella"
        ),
        "email_problem_bad_web": (
            "kotisivut voisivat esitellä hoitonne paremmin ja tehdä "
            "ajanvarauksesta helpompaa"
        ),
        "email_cta": "Teen kotisivuja hierojille {city_phrase}.",
        "fi_for_vem": "hierojille",
        "fi_sokte": "hierojia",
        "fi_foretag": "yrityksenne",
        "fi_references": "lymfanelle.cz ja petrakovalska.cz",
        "taglines": [
            "Rauhallinen hetki vain sinulle",
            "Paikka, jossa keho ja mieli saavat levätä",
            "Hierontaa, joka antaa uutta virtaa",
            "Hengähdystauko arjen keskellä",
            "Tasapainoa keholle ja mielelle",
        ],
        "subtitles": [
            "Hierontaa, joka suunnitellaan juuri sinun tarpeidesi mukaan.",
            "Jätä arjen kiire hetkeksi: tule rentoutumaan ja keräämään voimia.",
            "Rentouttava ja syvävaikutteinen hieronta samassa paikassa.",
        ],
        "about_texts": [
            "Teemme hierontaa, koska pidämme työstämme. Jokainen hoito suunnitellaan asiakkaan ja sen mukaan, mitä keho juuri sinä päivänä tarvitsee. Meille säännöllinen hieronta on aito hetki itselle.",
            "Hoitola syntyi siitä ajatuksesta, että pitää olla paikka, jossa voi oikeasti rentoutua. Käytämme hyväksi todettuja tekniikoita ja laadukkaita öljyjä. Tervetuloa kokeilemaan.",
            "Jokainen ansaitsee rauhallisen hetken. Siksi kuuntelemme jokaista asiakasta ajan kanssa ja luomme ympäristön, jossa tuntee olevansa hyvissä käsissä heti ovelta.",
        ],
        "about_short": [
            "Hierontaa rauhallisessa ja viihtyisässä ympäristössä.",
            "Sinun hetkesi rauhaa ja rentoutumista.",
            "Henkilökohtaista palvelua ja aikaa sinulle.",
        ],
    },
}


def market_of(industry) -> str:
    """Trh, do kterého obor patří: "sk" pro klíče končící na "_sk", "fr" pro
    klíče končící na "_fr", "se" pro klíče končící na "_se", "fi" pro klíče
    končící na "_fi", jinak "cz".

    Jediné místo, podle kterého se pipeline rozhoduje mezi českou, slovenskou,
    francouzskou a švédskou větví (jazyk mailů, hledání měst, filtr domén, odesílací
    účet, denní strop). Prázdná nebo neznámá hodnota = "cz", takže staré řádky
    v Sheetu bez oboru zůstávají české.
    """
    klic = str(industry or "").strip().lower()
    if klic.endswith("_sk"):
        return "sk"
    if klic.endswith("_fr"):
        return "fr"
    if klic.endswith("_se"):
        return "se"
    if klic.endswith("_fi"):
        return "fi"
    return "cz"


def get_industry(key: str) -> dict:
    """Vrátí konfiguraci odvětví podle klíče. Fallback na restaurace."""
    return INDUSTRIES.get(key, INDUSTRIES["restaurace"])


def list_industries() -> list[str]:
    """Vrátí seznam dostupných klíčů odvětví."""
    return list(INDUSTRIES.keys())
