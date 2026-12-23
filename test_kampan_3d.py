"""Testy kampaně 3D: python3 test_kampan_3d.py (bez sítě i bez závislostí)."""
import base64
import json
import lzma
from datetime import datetime

import kampan_3d as k

H = ["Název", "Email", "Datum emailu", "Stav"]
M = [[f"{x}@x.cz", x, "fve", "Předmět 😊", '<p>Ahoj &amp;</p><p>Viz <a href="https://a.cz/">tady</a><br>M</p>']
     for x in "abcd"]

data = base64.b64encode(lzma.compress(json.dumps(M).encode())).decode()
assert k.nacti(data) == M

tab = [H, ["", "A@x.cz", "23.12.2026 10:00", k.STAV], ["", "b@x.cz", "", "nový"],
       ["", "c@x.cz", "1.1.2026", "nezájem"], ["", "z@x.cz", "22.12.2026 10:00", k.STAV]]
znami, dnes = k.rozbor_tabulky(tab, "23.12.2026")
assert dnes == 1 and znami["b@x.cz"] == (3, "nový")
assert [m[0] for m in k.vyber(M + M, znami, set())] == ["b@x.cz", "d@x.cz"]
assert [m[0] for m in k.vyber(M, znami, {"d@x.cz"})] == ["b@x.cz"]
z2, _ = k.rozbor_tabulky([H, ["", "a@x.cz", "", "nový"], ["", "a@x.cz", "", "osloveno"]], "x")
assert z2["a@x.cz"][1] == "osloveno"

assert k.volny_den(datetime(2026, 12, 24)) and k.volny_den(datetime(2026, 12, 27))
assert not k.volny_den(datetime(2026, 12, 28))

m = k.sestav("Matyáš <i@stranky-pro-vas.cz>", "i@stranky-pro-vas.cz", *[M[0][i] for i in (0, 3, 4)], "r@x.cz")
assert m["Reply-To"] == "r@x.cz" and m["Subject"] == "Předmět 😊"
assert m.get_body(("plain",)).get_content() == "Ahoj &\n\nViz tady (https://a.cz/)\nM\n"
assert "https://a.cz/" in m.get_body(("html",)).get_content()
print("OK")
