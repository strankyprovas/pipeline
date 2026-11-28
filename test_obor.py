"""python3 test_obor.py — názvy jsou skutečné nálezy z nočních běhů 25.–28. 11. 2026."""
import json, sys
from obor import nesedi_obor

VYRADIT = [
    ("logoped", "RS Manager Corporation, s.r.o."),
    ("logoped", "OTOLARYNGO, spol. s r.o."),
    ("penzion", "Lubomír Roman - Truhlářství"),
    ("penzion", "Kovářství Radek Koždoň"),
    ("kvetinarstvi", "Dolany - obecní úřad"),
    ("fyzioterapie", "MUDr. Petr Rychlík - NEUROLOGIE"),
    ("masaze", "Kosmetika Krásná paní"),
    ("pekarna", "Autoservis Novák"),
    ("psycholog", "Účetnictví Dvořáková s.r.o."),
]
PROJIT = [
    ("logoped", "Mgr. Beáta Venglářová"), ("logoped", "Bc. Markéta Plachá"),
    ("logoped", "Mgr. Zdeňka Holoubková - Ordinace klinické logopedie"),
    ("logoped", "Alena Netolická - logopedie"), ("logoped", "PaedDr. Lenka Horká"),
    ("logoped", "Mgr. Jana Kovářová"), ("logoped", "Logopedie Truhlářová s.r.o."),
    ("fyzioterapie", "Rehamedica Příbram, s.r.o."), ("fyzioterapie", "Rehatrenink, s.r.o."),
    ("fyzioterapie", "FyzioSun, s.r.o."), ("fyzioterapie", "Sféra pohybu"),
    ("fyzioterapie", "Pavla Zemanová"), ("fyzioterapie", "MUDr. Jaroslav Viták"),
    ("fyzioterapie", "Příběh těla - Fyzioterapie v souvislostech"),
    ("fyzioterapie", "Fyzioterapie a rehabilitační lékař Ledeč nad Sázavou - Romiza"),
    ("elektrikari", "František Grombíř"), ("elektrikari", "KEROSIN s.r.o."),
    ("elektrikari", "Reno Plast"), ("elektrikari", "Autonabíjení.cz"),
    ("elektrikari", "Michal Schneider - Instalace, opravy a elektromontáže"),
    ("kavarna", "Kids time"), ("kavarna", "Víno a káva Přibyslav"),
    ("kavarna", "Restaurace a kavárna Zahrada nad řekou"), ("kavarna", "Cafe Hostina"),
    ("kavarna", "Kavárna s dětským koutkem & hospůdka"),
    ("masaze", "Modrá Zebra"), ("masaze", "Centrum Altán"), ("masaze", "Dotek bylinky"),
    ("masaze", "Regen - Luxia, s.r.o."), ("masaze", "Masáže a kosmetika Jana"),
    ("masaze", "Harmonizace těla i duše Petra Blahutová"),
    ("penzion", "Penzion Quest"), ("penzion", "Hospoda a penzion U Kováře"),
    ("penzion", "Chata Pod Lesem"),
    ("kvetinarstvi", "Tomáš Imramovský"), ("kvetinarstvi", "Květiny Malířová"),
    ("zubni", "MUDr. Ludmila Joklová"), ("zubni", "KROMDENT spol. s r.o. - MUDr. Eduard Vojta"),
    ("zubni", "MDDr. Novák s.r.o."),
    ("pekarna", "Miroslav Adamek - Potraviny pekárna Adámek II."),
    ("psycholog", "Terapie Renée, s.r.o."), ("fyzioterapie", "Terapie Renée, s.r.o."),
    ("masaze", "Poradna zdraví a relaxace"), ("psycholog", "PhDr. Jan Malíř"),
    ("psycholog", "Novák Consulting s.r.o.", "https://www.psychoterapie-novak.cz"),
]
chyby = 0
for p in VYRADIT:
    if not nesedi_obor(*p):
        chyby += 1; print("MĚLO SE VYŘADIT:", p)
for p in PROJIT:
    d = nesedi_obor(*p)
    if d:
        chyby += 1; print("MĚLO PROJÍT:", p, "→", d)
print(f"{len(VYRADIT)+len(PROJIT)} případů, chyb: {chyby}")
sys.exit(1 if chyby else 0)
