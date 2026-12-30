"""i18n loader: locale + country pack, fallback pt-BR. No network."""
import json, os
_HERE = os.path.dirname(os.path.abspath(__file__))
LOCALES = ["pt-BR", "pt-PT", "en", "es"]
COUNTRIES = ["BR", "PT", "ES", "MX", "US", "GB"]
def load_locale(locale="pt-BR"):
    if locale not in LOCALES: locale = "pt-BR"
    with open(os.path.join(_HERE, "locales", locale + ".json"), encoding="utf-8") as f: return json.load(f)
def load_country(code="BR"):
    if code not in COUNTRIES: code = "BR"
    with open(os.path.join(_HERE, "countries", code + ".json"), encoding="utf-8") as f: return json.load(f)
def t(key, locale="pt-BR"):
    return load_locale(locale).get(key) or load_locale("pt-BR").get(key, key)
