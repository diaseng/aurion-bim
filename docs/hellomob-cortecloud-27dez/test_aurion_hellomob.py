import copy
from aurion_hellomob import explodir, ajustar_xyz, pedido_corte

MAT = {"bitola_mm": 18, "cor": "branco premissa", "fonte": "ensaio",
       "data": "2026-12-27",
       "fita": {"largura_mm": 22, "cor": "branco premissa",
                "fonte": "ensaio", "data": "2026-12-27"}}
MOD = {"id": "balcao-2p4g", "largura_m": 1.20, "altura_m": 0.86,
       "profundidade_m": 0.55, "portas": 2, "gavetas": 4, "prateleiras": 1,
       "forma_construtiva": "base_sobreposta"}
CONS = {"autorizado": True, "finalidade": "cotacao corte", "data": "2026-12-27"}

def raises(fn, frag):
    try:
        fn()
    except ValueError as e:
        assert frag in str(e), e
        return
    raise AssertionError(f"esperava recusa {frag}")

def test_explosao_reconcilia():
    ex = explodir(MOD, MAT)
    assert ex["fita_total_m"] == round(sum(p["fita_borda_m"] for p in ex["pecas"]), 4)
    assert ex["ferragens"]["corredicas_pares"] == 4
    assert ex["ferragens"]["dobradicas"] == 4

def test_forma_construtiva_muda_base():
    a = explodir(MOD, MAT)
    m2 = dict(MOD, forma_construtiva="laterais_externas")
    b = explodir(m2, MAT)
    base_a = [p for p in a["pecas"] if p["peca"] == "base"][0]
    base_b = [p for p in b["pecas"] if p["peca"] == "base"][0]
    assert base_a["comp_m"] == 1.20 and base_b["comp_m"] == 1.164

def test_material_recusas():
    raises(lambda: explodir(MOD, dict(MAT, bitola_mm=17)), "BITOLA_FORA_CATALOGO")
    raises(lambda: explodir(MOD, dict(MAT, cor="")), "COR_MDF_AUSENTE")
    m = copy.deepcopy(MAT); m["fita"]["largura_mm"] = 15
    raises(lambda: explodir(MOD, m), "FITA_MENOR_QUE_BITOLA")
    m = copy.deepcopy(MAT); del m["fonte"]
    raises(lambda: explodir(MOD, m), "PREMISSA_SEM_FONTE_DATA")

def test_dimensao_sem_clamp():
    raises(lambda: explodir(dict(MOD, largura_m=2.0), MAT), "DIMENSAO_FORA_FAIXA")
    raises(lambda: explodir(dict(MOD, portas=0, gavetas=0), MAT), "FRENTE_INVALIDA")

def test_ajuste_xyz_recalcula():
    aj = ajustar_xyz(MOD, MAT, dx=0.10, dz=-0.05)
    assert aj["modulo_depois"]["largura_m"] == 1.30
    assert aj["modulo_depois"]["profundidade_m"] == 0.50
    assert aj["area_depois_m2"] != aj["area_antes_m2"]
    assert MOD["largura_m"] == 1.20  # original intacto

def test_ajuste_xyz_fora_faixa_recusa():
    raises(lambda: ajustar_xyz(MOD, MAT, dx=0.50), "DIMENSAO_FORA_FAIXA")

def test_pedido_consentido_sem_enviar():
    ped = pedido_corte([MOD], MAT, CONS, "MG")
    assert ped["enviado"] is False and ped["preco"] is None
    assert ped["total_pecas"] == sum(p["qtd"] for p in ped["linhas"])
    assert ped["hash"] and "balcao-2p4g" in ped["csv"]

def test_pedido_sem_consentimento_recusa():
    raises(lambda: pedido_corte([MOD], MAT, None, "MG"), "SEM_CONSENTIMENTO")
    raises(lambda: pedido_corte([MOD], MAT, dict(CONS, revogado=True), "MG"),
           "CONSENTIMENTO_REVOGADO")
    raises(lambda: pedido_corte([MOD], MAT, CONS, ""), "UF_AUSENTE")

if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn(); print("OK", fn.__name__)
    print(f"{len(fns)}/{len(fns)} testes OK")
