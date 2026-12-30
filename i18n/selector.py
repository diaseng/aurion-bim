"""Seletor de idioma (módulo original): resolve Accept-Language -> locale suportado."""
LOCALES = ["pt-BR", "pt-PT", "en", "es"]
COUNTRIES = ["BR", "PT", "ES", "MX", "US", "GB"]
DEFAULT_LOCALE = "pt-BR"
_COUNTRY_LOCALE = {"BR": "pt-BR", "PT": "pt-PT", "ES": "es", "MX": "es", "US": "en", "GB": "en"}

def resolve_locale(preferred=None):
    for raw in preferred or []:
        if not raw:
            continue
        # aceita "pt-PT,pt;q=0.9,en;q=0.8" ou lista de tags
        for part in str(raw).split(","):
            tag = part.split(";")[0].strip()
            for loc in LOCALES:
                if loc.lower() == tag.lower():
                    return loc
            lang = tag.lower().split("-")[0]
            if lang == "pt":
                return "pt-BR"
            if lang in ("en", "es"):
                return lang
    return DEFAULT_LOCALE

def locale_for_country(code):
    return _COUNTRY_LOCALE.get(code, DEFAULT_LOCALE)
