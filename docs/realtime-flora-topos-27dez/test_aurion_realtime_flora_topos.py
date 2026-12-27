import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from aurion_realtime_flora_topos import (Recusa, importar_elevacao_csv, grade_terreno,
    curvas_nivel, contorno_como_entrada, crescimento_planta, sombra_copa_futura,
    legenda_plantas, lista_materiais)

CSV = "x,y,z\n0,0,100\n12,0,100.6\n0,25,101.8\n12,25,102.36\n6,12,101.2\n6,12,101.2\nfoo,1,2\n"
PREM = {"fonte": "ensaio declarado", "data": "2026-12-27", "altura_max_m": 6.0,
        "copa_max_m": 4.0, "k_ano": 0.25, "altura_inicial_m": 0.8}

def espera_recusa(fn, trecho):
    try:
        fn()
    except Recusa as e:
        assert trecho in str(e), str(e); return
    raise AssertionError(f"esperava recusa {trecho}")

def test_importacao_ok_quarentena():
    r = importar_elevacao_csv(CSV, "levantamento ensaio", "2026-12-27")
    assert r["n_pontos"] == 5 and len(r["quarentena"]) == 2
    assert r["desnivel_m"] == 2.36 and r["hash"]

def test_importacao_sem_fonte_recusa():
    espera_recusa(lambda: importar_elevacao_csv(CSV), "SEM_FONTE_DATA")

def test_importacao_colunas_ausentes():
    espera_recusa(lambda: importar_elevacao_csv("a,b\n1,2\n3,4\n5,6\n7,8\n", "f", "d"),
                  "COLUNAS_XYZ_AUSENTES")

def test_curvas_nivel():
    r = importar_elevacao_csv(CSV, "ensaio", "2026-12-27")
    c = curvas_nivel(grade_terreno(r["pontos"], 1.0), 0.5)
    assert c["total_segmentos"] > 0
    assert all(x["comprimento_m"] >= 0 for x in c["cotas"])

def test_contorno_entrada_fechado():
    r = contorno_como_entrada([(0, 0), (10, 0), (10, 10), (0, 10)], 101.0, fechada=True)
    assert r["n_amostras"] >= 40 and all(a[2] == 101.0 for a in r["amostras"])

def test_crescimento_serie():
    r = crescimento_planta("especie ensaio", [0, 1, 5, 20], PREM)
    alturas = [s["altura_m"] for s in r["serie"]]
    assert alturas == sorted(alturas) and alturas[0] == 0.8 and alturas[-1] < 6.0

def test_crescimento_sem_premissa_recusa():
    espera_recusa(lambda: crescimento_planta("x", [1], None), "SEM_PREMISSA")

def test_sombra_copa():
    r = sombra_copa_futura([{"especie": "a", "quantidade": 10}], 5, {"a": PREM})
    assert r["area_copa_total_m2"] > 0 and "sobreposicao" in r["limite"]

def test_legenda_quarentena_sem_fonte():
    r = legenda_plantas([
        {"especie": "a", "quantidade": 21, "fonte": "catalogo ensaio", "data": "2026-12-27"},
        {"especie": "b", "quantidade": 13}])
    assert r["total_plantas"] == 21 and len(r["quarentena"]) == 1
    assert r["legenda"][0]["chave"] == "P01"

def test_lista_materiais_reconcilia():
    r = lista_materiais([{"item": "muda", "unidade": "un", "quantidade": 21},
                         {"item": "muda", "unidade": "un", "quantidade": 13},
                         {"item": "mulch", "unidade": "m3", "quantidade": 1.005}])
    assert {l["item"]: l["quantidade"] for l in r["linhas"]}["muda"] == 34 and r["hash"]

if __name__ == "__main__":
    testes = [(k, v) for k, v in sorted(globals().items()) if k.startswith("test_")]
    for nome, fn in testes:
        fn(); print(f"OK {nome}")
    print(f"{len(testes)}/{len(testes)} testes OK")
