import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).parent.parent / "oa-saturno-27dez"))
from aurion_perfil_premissas import PerfilPremissas, prova
from aurion_saturno_oa import ItemQuantitativo

def itens():
    return [ItemQuantitativo("parede","Vesta","Parede","98.24","m2","103324","",
        "96.54","MG","sem_desoneracao","2026-11","SINAPI MG 11/2026")]

def test_sem_bdi_ausencia_declarada():
    p = PerfilPremissas("E")
    orc, b = p.orcar_com_perfil(itens(), "MG", "sem_desoneracao", "2026-11")
    assert b["bdi_pct"] == "" and b["origem"] == "ausente_declarado"
    assert str(orc.total()) == "9484.09" and "BDI ausente" in orc.resumo()["rotulo_total"]

def test_bdi_componentes_declarados_entra():
    r = prova()
    assert r["bdi"]["origem"] == "componentes_declarados"
    # (1.0607)(1.0123)(1.074)/(0.9135)-1 = 26.24% aprox
    assert abs(float(r["bdi"]["bdi_pct"]) - 26.24) < 0.05
    assert float(r["com_bdi_resumo"]["total_rs"]) > 9484.09

def test_bdi_componente_faltante_nao_entra():
    p = PerfilPremissas("E"); p.declarar("bdi_ac_pct","4","u","f","2026-12-27")
    assert p.bdi()["bdi_pct"] == "" and "bdi_l_pct" in p.bdi()["componentes_faltantes"]

def test_bdi_direto_declarado():
    p = PerfilPremissas("E"); p.declarar("bdi_direto_pct","25","u","f","2026-12-27")
    orc, b = p.orcar_com_perfil(itens(), "MG", "sem_desoneracao", "2026-11")
    assert str(orc.total()) == "11855.11"  # 9484.09*1.25

def test_declaracao_incompleta_recusa():
    p = PerfilPremissas("E")
    for args in [("bdi_ac_pct","","u","f","2026-12-27"),("x","1","u","f","2026-12-27")]:
        try: p.declarar(*args); assert False
        except ValueError: pass

def test_revogacao_volta_ausencia():
    p = PerfilPremissas("E"); p.declarar("bdi_direto_pct","25","u","f","2026-12-27")
    p.revogar("bdi_direto_pct","u","2026-12-27")
    assert p.bdi()["bdi_pct"] == "" and "bdi_direto_pct" in p.ausencias()

def test_selo_rt_preenchido_assinatura_vazia():
    p = PerfilPremissas("E")
    p.declarar("rt_nome","RT Exemplo","RT","autorização onboarding","2026-12-27")
    s = p.selo(); assert s["rt_nome"] == "RT Exemplo"
    assert s["assinatura_rt"] == "" and s["art_rrt"] == ""

def test_sinapi_uf_perfil_divergente_recusa():
    p = PerfilPremissas("E"); p.declarar("sinapi_uf","SP","u","f","2026-12-27")
    try: p.orcar_com_perfil(itens(), "MG", "sem_desoneracao", "2026-11"); assert False
    except ValueError as e: assert "PERFIL_DIVERGENTE" in str(e)

if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for f in fns: f(); print("OK", f.__name__)
    print(f"{len(fns)}/{len(fns)} testes OK")
