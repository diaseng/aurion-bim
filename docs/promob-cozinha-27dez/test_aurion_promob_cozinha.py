import copy
from aurion_promob_cozinha import (explodir_modulo, plano_corte,
                                   quantitativo_sinapi, cozinha_ensaio)

MAT = {"bitola_mm": 18, "cor": "branco", "fonte": "ensaio", "data": "2026-12-27"}
CHAPA = {"comp_m": 2.75, "larg_m": 1.85, "fonte": "ensaio", "data": "2026-12-27"}
BALCAO = {"id": "B1", "tipo": "balcao", "largura_m": 1.20, "altura_m": 0.86,
          "profundidade_m": 0.56, "portas": 2, "prateleiras": 1}

def erro(fn, trecho):
    try:
        fn()
    except ValueError as e:
        assert trecho in str(e), e
        return
    raise AssertionError(f"esperava erro {trecho}")

def test_explosao_balcao():
    m = explodir_modulo(BALCAO, MAT)
    nomes = {p["peca"]: p["qtd"] for p in m["pecas"]}
    assert nomes["lateral"] == 2 and nomes["porta"] == 2
    assert m["ferragens"]["dobradicas"] == 4
    assert m["ferragens"]["pes_regulaveis"] == 4
    assert m["ferragens"]["puxadores"] == 2

def test_gaveteiro_ferragens():
    m = explodir_modulo({"id": "G", "tipo": "gaveteiro", "largura_m": 0.6,
                         "altura_m": 0.86, "profundidade_m": 0.56, "gavetas": 4}, MAT)
    assert m["ferragens"]["corredicas_pares"] == 4
    assert {p["peca"] for p in m["pecas"]} >= {"frente-gaveta", "gaveta-lateral",
                                               "gaveta-fundo"}

def test_basculante_pistao():
    m = explodir_modulo({"id": "A", "tipo": "aereo", "largura_m": 0.8,
                         "altura_m": 0.45, "profundidade_m": 0.35, "portas": 1,
                         "basculante": True}, MAT)
    assert m["ferragens"]["pistao_basculante"] == 1
    assert m["ferragens"]["dobradicas"] == 0

def test_dimensao_fora_faixa_sem_clamp():
    erro(lambda: explodir_modulo({**BALCAO, "largura_m": 2.0}, MAT),
         "DIMENSAO_FORA_FAIXA")

def test_material_sem_fonte_recusa():
    erro(lambda: explodir_modulo(BALCAO, {"bitola_mm": 18}),
         "PREMISSA_SEM_FONTE_DATA")

def test_bitola_fora_catalogo():
    erro(lambda: explodir_modulo(BALCAO, {**MAT, "bitola_mm": 12}),
         "BITOLA_FORA_CATALOGO")

def test_plano_corte_reconcilia():
    r = cozinha_ensaio()
    pc = r["plano_corte"]
    assert abs(pc["area_pecas_m2"] + pc["perda_m2"] - pc["area_chapas_m2"]) < 0.001
    assert pc["n_pecas"] == r["n_pecas_corte"] > 40
    assert 0 < pc["aproveitamento_pct"] <= 100

def test_peca_maior_que_chapa():
    pecas = [{"peca": "x", "modulo": "M", "comp_m": 3.0, "larg_m": 2.0, "qtd": 1}]
    erro(lambda: plano_corte(pecas, CHAPA), "PECA_MAIOR_QUE_CHAPA")

def test_colocacoes_dentro_da_chapa():
    m = explodir_modulo(BALCAO, MAT)
    corte = plano_corte(m["pecas"], CHAPA)
    for ch in corte["chapas"]:
        for c in ch["colocacoes"]:
            assert c["x_m"] + c["comp_m"] <= 2.75 + 1e-6
            assert c["y_m"] + c["larg_m"] <= 1.85 + 1e-6

def test_sinapi_sem_preco_fora_total():
    r = cozinha_ensaio()
    q = r["quantitativo"]
    assert all(l["uf"] == "MG" for l in q["linhas"])
    assert q["total_parcial"] == "0"
    assert all("SEM_PRECO" in l["ausencia"] for l in q["linhas"])

def test_sinapi_uf_divergente_recusa():
    r = cozinha_ensaio()
    proj = {"uf": "MG", "regime": "sem_desoneracao", "data_base": "2026-11",
            "tabela_precos": {"chapa-mdf-18mm": {"uf": "SP", "regime": "sem_desoneracao",
                                            "data_base": "2026-11", "preco": "300.00"}}}
    erro(lambda: quantitativo_sinapi(r, proj), "UF_DIVERGENTE")

def test_sinapi_preco_mesma_uf_soma():
    r = cozinha_ensaio()
    proj = {"uf": "MG", "regime": "sem_desoneracao", "data_base": "2026-11",
            "tabela_precos": {"chapa-mdf-18mm": {"uf": "MG", "regime": "sem_desoneracao",
                                            "data_base": "2026-11", "preco": "300.00",
                                            "codigo": "ensaio"}}}
    q = quantitativo_sinapi(r, proj)
    esperado = 300 * r["plano_corte"]["por_bitola_mm"]["18"]["n_chapas"]
    assert float(q["total_parcial"]) == esperado

def test_guid_deterministico():
    a = explodir_modulo(BALCAO, MAT); b = explodir_modulo(copy.deepcopy(BALCAO), MAT)
    assert a["guid"] == b["guid"] and a["hash"] == b["hash"]

if __name__ == "__main__":
    testes = [(n, f) for n, f in sorted(globals().items()) if n.startswith("test_")]
    for nome, fn in testes:
        fn(); print("OK", nome)
    print(f"{len(testes)}/{len(testes)} testes OK")
