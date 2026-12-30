"""FM-1 — sol/sombra/vento/carbono indicativos com clima e fatores
declarados como entrada. Astronomia solar clássica (declinação/hora);
nada aqui é norma nem laudo — indicativo p/ decisão cedo no lote."""
import math


def solar_position(lat_deg, day_of_year, hour):
    """Altura e azimute solares aproximados (graus)."""
    decl = math.radians(-23.44 * math.cos(math.radians(360 / 365 * (day_of_year + 10))))
    lat = math.radians(lat_deg)
    hra = math.radians(15 * (hour - 12))
    alt = math.asin(math.sin(lat) * math.sin(decl) +
                    math.cos(lat) * math.cos(decl) * math.cos(hra))
    az = math.atan2(math.sin(hra),
                    math.cos(hra) * math.sin(lat) - math.tan(decl) * math.cos(lat))
    return {"altitude_deg": round(math.degrees(alt), 2),
            "azimuth_deg": round((math.degrees(az) + 180) % 360, 2),
            "declination_deg": round(math.degrees(decl), 2)}


def shadow_length(height_m, altitude_deg):
    if altitude_deg <= 0:
        return {"shadow_m": None, "note": "sol abaixo do horizonte"}
    return {"shadow_m": round(height_m / math.tan(math.radians(altitude_deg)), 3)}


def facade_sun_hours(lat_deg, day_of_year, facade_azimuth_deg, hours=range(6, 19)):
    """Horas em que o sol está à frente da fachada (indicativo)."""
    count = 0
    for h in hours:
        pos = solar_position(lat_deg, day_of_year, h)
        diff = abs((pos["azimuth_deg"] - facade_azimuth_deg + 180) % 360 - 180)
        if pos["altitude_deg"] > 0 and diff < 90:
            count += 1
    return {"sun_hours": count, "day_of_year": day_of_year,
            "facade_azimuth_deg": facade_azimuth_deg, "method": "amostragem horária"}


def wind_pressure(speed_ms, air_density=1.225):
    """Pressão dinâmica q=0,5.rho.v^2 (Pa) — entrada p/ estudo, não carga de norma."""
    return {"q_pa": round(0.5 * air_density * speed_ms ** 2, 3),
            "note": "pressão dinâmica; coeficientes de forma são do RT/norma"}


def carbon_estimate(items):
    """items: [{material, qty, factor_kgco2e_per_unit, source}] — fator sempre
    com fonte declarada; sem fonte, recusa (anti-número-inventado)."""
    total, rows = 0.0, []
    for it in items:
        if not it.get("source"):
            raise ValueError(f"fator sem fonte: {it.get('material')}")
        kg = it["qty"] * it["factor_kgco2e_per_unit"]
        total += kg
        rows.append({**it, "kgco2e": round(kg, 3)})
    return {"total_kgco2e": round(total, 3), "rows": rows,
            "note": "estimativa com fatores declarados pelo usuário"}
