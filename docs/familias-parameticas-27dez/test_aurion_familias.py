import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from aurion_familias_parametricas import *

def test_catalogo_modulos():
    assert len(CATALOGO) >= 25
    assert all(c[1] in MODULOS for c in CATALOGO)
def test_guid_deterministico():
    a=gerar_instancia("arvore-flora",36); b=gerar_instancia("arvore-flora",36)
    assert a["guid"]==b["guid"] and a["render"]["mesma_guid"]
def test_param_muda_guid():
    assert gerar_instancia("porta-madeira")["guid"]!=gerar_instancia("porta-madeira",1,{"largura_m":0.9})["guid"]
def test_instancing_draw_calls():
    i=gerar_instancia("parede-alvenaria-paginada",1274)
    assert i["proxy"]["draw_calls"]==1
def test_proxy_menor_render():
    c=cena_ensaio(); assert c["proxy_tris"]<c["render_tris"] and c["reducao_tris_pct"]>90
def test_dados_todos_modulos():
    i=gerar_instancia("placa-fotovoltaica",56)
    assert len(i["dados_todos_modulos"])==len(MODULOS)
    assert all(v["guid"]==i["guid"] for v in i["dados_todos_modulos"].values())
def test_desconhecida_recusa():
    try: gerar_instancia("copia-concorrente"); assert False
    except ValueError as e: assert "FAMILIA_DESCONHECIDA" in str(e)
def test_rt_vazio_sinapi_estado():
    i=gerar_instancia("sapata",15)
    assert i["rt"]["selo"]=="vazio" and "estado" in i["sinapi"]["preco"]
def test_proibido_viewport():
    assert "DOF" in cena_ensaio()["proibido_viewport"]
def test_fps_nao_prometido():
    assert "não prometido" in cena_ensaio()["fps"]
if __name__=="__main__":
    fns=[v for k,v in sorted(globals().items()) if k.startswith("test_")]
    for f in fns: f(); print("OK",f.__name__)
    print(f"{len(fns)}/{len(fns)} testes OK")
