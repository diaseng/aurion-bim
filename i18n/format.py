"""Country-pack formatting (original, stdlib only): currency/date/number/unit.
No silent conversion: imperial shown dual, metric original first."""
from datetime import date, datetime

FT_PER_M = 3.280839895

def _group(int_part, sep):
    out = ""
    while len(int_part) > 3:
        out = sep + int_part[-3:] + out
        int_part = int_part[:-3]
    return int_part + out

def format_number(value, pack, digits=2):
    s = f"{abs(value):.{digits}f}"
    int_part, _, frac = s.partition(".")
    out = _group(int_part, pack["thousands_separator"])
    if digits:
        out += pack["decimal_separator"] + frac
    return ("-" if value < 0 else "") + out

def format_currency(value, pack):
    n = format_number(value, pack, 2)
    sym = pack["currency_symbol"]
    # pt/es packs put symbol before with space (R$ 1.234,56 / € 1.234,56 in our packs);
    # en packs attach it ($1,234.56 / £1,234.56). Declared, not guessed per country code.
    if pack["number_locale"].startswith(("pt", "es")):
        return f"{sym} {n}"
    return f"{sym}{n}"

def format_date(value, pack):
    d = value
    if isinstance(d, str):
        d = datetime.fromisoformat(d).date()
    if isinstance(d, datetime):
        d = d.date()
    assert isinstance(d, date)
    return (pack["date_format"].replace("dd", f"{d.day:02d}")
            .replace("MM", f"{d.month:02d}").replace("yyyy", str(d.year)))

def _dual(pack):
    return pack.get("country") == "US" or "dual" in pack.get("units", "") or "imperial" in pack.get("units", "")

def format_length(metres, pack, digits=2):
    base = f"{format_number(metres, pack, digits)} m"
    if _dual(pack):
        return f"{base} ({format_number(metres * FT_PER_M, pack, digits)} ft)"
    return base

def format_area(m2, pack, digits=2):
    base = f"{format_number(m2, pack, digits)} m²"
    if _dual(pack):
        return f"{base} ({format_number(m2 * FT_PER_M ** 2, pack, digits)} ft²)"
    return base

def format_mass(kg, pack, digits=1):
    base = f"{format_number(kg, pack, digits)} kg"
    if _dual(pack):
        return f"{base} ({format_number(kg * 2.204622622, pack, digits)} lb)"
    return base
