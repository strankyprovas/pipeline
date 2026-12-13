"""Testy odpoved_zeme.py (bez sítě). Spuštění: python3 test_odpoved_zeme.py"""
import odpoved_zeme as oz

msg, od = oz.sestav("fr", "a@b.fr", "Re: Votre site", 'Bonjour,\n\nVoici <a href="https://x.fr/y">la démo</a> <script>x</script>.\n\nCordialement\nMatyáš', "abc@host")
assert od == "contact@sitespourvous.fr", od
assert "contact@sitespourvous.fr" in msg["From"]
assert msg["In-Reply-To"] == "<abc@host>" and msg["References"] == "<abc@host>"
h = msg.get_body(("html",)).get_content()
assert '<a href="https://x.fr/y">la démo</a>' in h, h
assert "<script>" not in h and "&lt;script&gt;" in h
assert "<br>Matyáš" in h and h.count("<p>") == 3
msg2, od2 = oz.sestav("sk", "a@b.sk", "Re: x", "Ahoj")
assert od2 == "info@strankyprevas.sk" and msg2["In-Reply-To"] is None
h2 = oz._odstavec_html('<a href="http://zle.sk">x</a>')
assert "<a" not in h2.replace("&lt;a", ""), h2
try:
    oz.sestav("fr", "a@b.fr", "x", "  \n\n ")
    raise SystemExit("prázdný text měl selhat")
except ValueError:
    pass
print("OK test_odpoved_zeme")
