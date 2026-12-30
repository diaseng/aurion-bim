"""i18n loader: locale + country pack, fallback pt-BR. No network."""
import json, os, re
_HERE = os.path.dirname(os.path.abspath(__file__))
LOCALES = ["pt-BR", "pt-PT", "en", "es"]
COUNTRIES = ["BR", "PT", "ES", "MX", "US", "GB"]
def load_locale(locale="pt-BR"):
    if locale not in LOCALES: locale = "pt-BR"
    with open(os.path.join(_HERE, "locales", locale + ".json"), encoding="utf-8") as f: return json.load(f)
def load_country(code="BR"):
    if code not in COUNTRIES: code = "BR"
    with open(os.path.join(_HERE, "countries", code + ".json"), encoding="utf-8") as f: return json.load(f)
def interpolate(text, params=None):
    if not params: return text
    return re.sub(r"\{(\w+)\}", lambda m: str(params[m.group(1)]) if m.group(1) in params else m.group(0), str(text))
def t(key, locale="pt-BR", params=None):
    return interpolate(load_locale(locale).get(key) or load_locale("pt-BR").get(key, key), params)

_REVERSE = None
def reverse_index():
    """pt-BR value -> first key (server/API label lookup, declared first-wins)."""
    global _REVERSE
    if _REVERSE is None:
        _REVERSE = {}
        for key, value in load_locale("pt-BR").items():
            _REVERSE.setdefault(value, key)
    return _REVERSE
def translate_server_label(label, locale="pt-BR"):
    """Translate a server-sent pt-BR label; unknown labels stay as sent."""
    key = reverse_index().get(label)
    return load_locale(locale).get(key, label) if key else label
