from instituce import je_instituce as j
MA_VYRADIT = [
    ("ZŠ a MŠ Ostřešany", "skolka@zsostresany.cz", "zsostresany.cz"),
    ("Ambulance klinického logopeda - FNMH, pracoviště Motol", "jitka.holmanova@fnmotol.cz", ""),
    ("ORFM", "orfm@uvn.cz", ""),
    ("MŠ Chýně", "kunhartova.petra@mschyne.cz", ""),
    ("Základní škola Kyjov", "ms.nadraznikyjov@seznam.cz", ""),
    ("Nemocnice Jihlava, logopedie", "logo@nemji.cz", ""),
    ("Pedagogicko-psychologická poradna Brno", "info@pppbrno.cz", ""),
    ("Logopedie", "info@mesto-kyjov.cz", ""),
    ("Charita Olomouc", "x@gmail.com", ""),
    ("Klinika", "a@lf1.cuni.cz", ""),
]
MA_PROJIT = [
    ("Mgr. Zdeňka Holoubková - Ordinace klinické logopedie", "logopedie.holoubkova@seznam.cz", ""),
    ("Elektroinstalace a revize Pavel Novák", "novaklysabon@seznam.cz", ""),
    ("Kavárnička u Růži", "46honza@seznam.cz", ""),
    ("Antonín Vašica", "antoninvasica@seznam.cz", ""),
    ("Sféra pohybu", "iblovak@centrum.cz", "www.sferapohybu.cz"),
    ("Masáže Němcová", "info@masazenemcova.cz", "masazenemcova.cz"),
    ("Penzion Lada", "info@penzionlada.cz", "penzionlada.cz"),
    ("MS Elektro s.r.o.", "info@elektro-ms.cz", ""),
    ("Fyzio klinika Brno", "recepce@fyzioklinika.cz", "fyzioklinika.cz"),
    ("Kavárna Mlsná", "kavarna@msna.cz", ""),
    ("Bylinářství Meduňka", "info@bylinarstvimedunka.cz", ""),
    ("Zubní ordinace Lipovec", "ordinace@zubni-lipovec.cz", ""),
]
chyb = 0
for n, e, w in MA_VYRADIT:
    d = j(n, e, w)
    if not d: chyb += 1; print("✗ MĚLO se vyřadit:", n, e)
for n, e, w in MA_PROJIT:
    d = j(n, e, w)
    if d: chyb += 1; print("✗ NEMĚLO se vyřadit:", n, e, "→", d)
from instituce import je_cizi_stranka as c
for w, ma in [
    ("https://www.kozlovice.cz/obec-kozlovice/info-a-sluzby/zdravotnicka-zarizeni/rehabilitace", True),
    ("https://www.mesto-kyjov.cz/firmy/masaze-novak", True),
    ("http://www.lhota.cz/obcan/sluzby/fyzioterapie/", True),
    ("http://www.lhjfyzio.cz", False),
    ("https://fyzioklinika.cz/sluzby", False),
    ("https://www.masazenemcova.cz/cenik/", False),
    ("https://tomsova-rehabilitace.webnode.cz/", False),
    ("https://www.medicalcarecentre.cz/rehabilitace/koprivnice", False),
    ("", False),
]:
    if c(w) != ma: chyb += 1; print("✗ cizí stránka špatně:", w)
print(f"{len(MA_VYRADIT)+len(MA_PROJIT)-chyb} OK, {chyb} chyb"); raise SystemExit(1 if chyb else 0)
