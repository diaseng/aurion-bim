import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from loader import load_locale, load_country, t, LOCALES, COUNTRIES
from selector import resolve_locale, locale_for_country
ref = set(load_locale("pt-BR"))
assert len(ref) >= 88, len(ref)
for loc in LOCALES:
    d = load_locale(loc)
    assert set(d) == ref, (loc, ref ^ set(d))
    assert all(isinstance(v, str) and v.strip() for v in d.values()), loc
REQ = {"locale","currency","currency_symbol","units","length_unit","decimal_separator",
       "thousands_separator","date_format","number_locale","price_base","norms",
       "authority_aviation","authority_legal","formats","tax_note","review_status"}
for c in COUNTRIES:
    p = load_country(c)
    assert REQ <= set(p), (c, REQ - set(p))
    assert p["locale"] in LOCALES and p["currency"] and p["formats"]
    assert locale_for_country(c) == p["locale"], c
assert t("app.save", "en") == "Save"
assert t("harpya.conceptual_not_certified", "en") == "CONCEPTUAL — NOT CERTIFIED"
assert t("chave.inexistente", "es") == "chave.inexistente"
assert resolve_locale(["pt-PT,pt;q=0.9"]) == "pt-PT"
assert resolve_locale(["en-US"]) == "en" and resolve_locale(["es-MX"]) == "es"
assert resolve_locale(["fr-FR"]) == "pt-BR" and resolve_locale([]) == "pt-BR"
print("i18n parity OK", len(ref), "keys x", len(LOCALES), "locales,", len(COUNTRIES), "countries, selector OK")
