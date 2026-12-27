import copy
from aurion_biblioteca_e10 import BIBLIOTECA, Familia, Recusa, catalogo, cena, prova_ensaio

def espera_recusa(fn, trecho):
    try: fn()
    except Recusa as e:
        assert trecho in str(e), e; return
    raise AssertionError("devia recusar")

def test_catalogo_completo():
    c = catalogo(); assert len(c) == 15
    assert all(x["fonte"] and x["data"] and x["licenca"] for x in c)
def test_proxy_sempre_mais_leve():
    assert all(f.proxy_tris < f.render_tris for f in BIBLIOTECA.values())
def test_instancia_padrao():
    i = BIBLIOTECA["EXT-ARV-01"].instanciar("G1")
    assert i["parametros"]["altura_m"] == 6 and i["proxy"]["forma"] == "cruz"
def test_fora_da_faixa_sem_clamp():
    espera_recusa(lambda: BIBLIOTECA["EXT-ARV-01"].instanciar("G1",altura_m=99),
                  "FORA_DA_FAIXA_SEM_CLAMP")
def test_parametro_desconhecido():
    espera_recusa(lambda: BIBLIOTECA["EXT-BAN-01"].instanciar("G1",cor="azul"),
                  "PARAMETRO_DESCONHECIDO")
def test_sem_licenca_recusa():
    f = copy.deepcopy(BIBLIOTECA["EXT-BAN-01"]); f.licenca = ""
    espera_recusa(lambda: f.instanciar("G1"), "SEM_FONTE_DATA_LICENCA")
def test_proxy_pesado_recusa():
    f = copy.deepcopy(BIBLIOTECA["EXT-BAN-01"]); f.proxy_tris = f.render_tris
    espera_recusa(lambda: f.instanciar("G1"), "PROXY_NAO_LEVE")
def test_cena_instancing():
    inst = [BIBLIOTECA["EXT-ARB-01"].instanciar(f"G{i}") for i in range(36)]
    r = cena(inst)
    assert r["viewport"]["draw_calls_instancing"] == 1
    assert r["viewport"]["tris_proxy"] == 36*80
    assert r["render"]["tris_detalhado"] == 36*9000
def test_guid_duplicado():
    inst = [BIBLIOTECA["EXT-BAN-01"].instanciar("G1")]*2
    espera_recusa(lambda: cena(inst), "GUID_DUPLICADO")
def test_cena_vazia():
    espera_recusa(lambda: cena([]), "CENA_VAZIA")
def test_prova_reconcilia():
    r = prova_ensaio()
    assert r["instancias"] == 141 and r["familias"] == 15
    assert r["potencia_iluminacao_w"] == 600
    assert r["reducao_viewport_pct"] > 98
    assert r["rt"] == "" and r["prefeitura"] == "NAO_APROVADO"
def test_hash_deterministico():
    assert prova_ensaio()["hash"] == prova_ensaio()["hash"]

if __name__ == "__main__":
    import traceback
    testes = [(k,v) for k,v in sorted(globals().items()) if k.startswith("test_")]
    ok = 0
    for nome,fn in testes:
        try: fn(); ok += 1; print("OK",nome)
        except Exception: print("FALHOU",nome); traceback.print_exc()
    print(f"{ok}/{len(testes)} testes OK")
    raise SystemExit(0 if ok == len(testes) else 1)
