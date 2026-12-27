import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from aurion_rhino_lands import *

GRADE = [[100.0,100.4,100.9,101.2],[100.3,100.8,101.4,101.8],
         [100.6,101.2,101.9,102.36]]
DEM = lambda: importar_dem(GRADE, fonte="ensaio declarado", licenca="CC-BY ensaio",
                           data="2026-12-27", celula_m=4.0)
PREM = {"fonte": "ensaio declarado", "data": "2026-12-27", "fatores": {
    "ipe": {"primavera": {"copa": 0.9, "floracao": True},
            "inverno": {"copa": 0.4, "floracao": False}}}}

def test_dem_ok():
    d = DEM(); assert d["desnivel_m"] == 2.36 and d["hash"]
def test_dem_sem_licenca_recusa():
    try: importar_dem(GRADE, fonte="x", data="2026-12-27", celula_m=4)
    except ValueError as e: assert "LICENCA" in str(e)
    else: raise AssertionError
def test_dem_google_recusa():
    try: importar_dem(GRADE, fonte="Google Earth", licenca="proprietaria",
                      data="2026-12-27", celula_m=4)
    except ValueError as e: assert "GOOGLE" in str(e)
    else: raise AssertionError
def test_superficie_suave_refina_e_preserva_extremos_aprox():
    s = superficie_suave(DEM(), subdiv=3, suavizacao=0.7)
    assert len(s["grade"]) == 7 and len(s["grade"][0]) == 10
    assert abs(s["z_max"] - 102.36) < 0.3 and s["metodo"].endswith("nao_nurbs")
def test_suavizacao_fora_recusa_sem_clamp():
    try: superficie_suave(DEM(), suavizacao=1.5)
    except ValueError: pass
    else: raise AssertionError
def test_volume_sobre_cota():
    s = superficie_suave(DEM(), subdiv=1, suavizacao=0)
    assert volume_sobre_cota(s, 103.0) == 0 and volume_sobre_cota(s, 100.0) > 0
def test_gis_atribuicao_e_quarentena():
    r = importar_gis([{"properties": {"tipo": "water"}, "geometry": {"type": "Polygon"}},
                      {"properties": {"tipo": "alien"}, "geometry": {}}],
                     fonte="OSM ensaio", licenca="ODbL", data="2026-12-27")
    assert r["atribuicao_obrigatoria"] and len(r["aceitas"]) == 1
    assert r["quarentena"][0]["motivo"] == "CAMADA_DESCONHECIDA"
def test_gis_sem_fonte_recusa():
    try: importar_gis([], licenca="ODbL", data="2026-12-27")
    except ValueError: pass
    else: raise AssertionError
def test_estacao_com_premissa():
    e = estado_estacao("ipe", "primavera", PREM)
    assert e["fator_copa"] == 0.9 and e["floracao"]
def test_estacao_sem_premissa_recusa():
    try: estado_estacao("ipe", "primavera", None)
    except ValueError as e: assert "PREMISSA" in str(e)
    else: raise AssertionError
def test_copa_estacao_fora_do_total_nomeada():
    r = copa_na_estacao([{"especie": "ipe", "copa_m2": 10},
                         {"especie": "sem_catalogo", "copa_m2": 5}],
                        "inverno", PREM)
    assert r["copa_total_m2"] == 4.0
    assert r["fora_do_total_sem_premissa"] == ["sem_catalogo"]
def test_floresta_seed_reproduzivel_e_quotas():
    a = floresta(1000, 8, {"ipe": 60, "quaresmeira": 40}, seed=42)
    b = floresta(1000, 8, {"ipe": 60, "quaresmeira": 40}, seed=42)
    assert a["hash"] == b["hash"] and a["total"] == 80
    assert sum(a["quotas"].values()) == 80
def test_mistura_nao_100_recusa():
    try: floresta(100, 5, {"ipe": 50}, seed=1)
    except ValueError: pass
    else: raise AssertionError

if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for f in fns: f(); print("OK", f.__name__)
    print(f"{len(fns)}/{len(fns)} testes OK")
