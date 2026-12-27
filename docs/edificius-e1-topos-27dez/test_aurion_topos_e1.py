import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from aurion_topos_e1 import *
def recusa(fn, cod):
    try: fn(); assert False, cod
    except Recusa as e: assert cod in str(e), (cod, e)
def base():
    pts=[(x,y,100+0.1*y) for y in (0,10,20) for x in (0,10)]
    return Terreno(pts,"ensaio","2026-12-27","hash")
PREM={"empolamento":1.25,"compactacao":0.9,"talude_max_hv":1.5,"arrimo_acima_m":1.5,"fonte":"ensaio","data":"2026-12-27"}
def test_1_grade(): assert grade(base())["desnivel"]>0
def test_2_sem_fonte(): recusa(lambda: grade(Terreno(base().pontos)),"SEM_FONTE")
def test_3_curvas(): assert curvas_nivel(grade(base()),0.5)["segmentos_total"]>0
def test_4_curva_invalida(): recusa(lambda: curvas_nivel(grade(base()),0),"INTERVALO")
def test_5_mov_reconcilia():
    m=movimentacao(grade(base()),[Plataforma("p",0,10,0,20,101.0)],PREM)
    assert m["reconciliado"] and m["corte_total_m3"]>0 and m["aterro_total_m3"]>0
def test_6_sem_premissa(): recusa(lambda: movimentacao(grade(base()),[Plataforma("p",0,10,0,20,101)],{}),"PREMISSA_AUSENTE")
def test_7_empolamento(): recusa(lambda: movimentacao(grade(base()),[Plataforma("p",0,10,0,20,101)],{**PREM,"empolamento":0.5}),"EMPOLAMENTO")
def test_8_fora_terreno(): recusa(lambda: movimentacao(grade(base()),[Plataforma("p",0,99,0,20,101)],PREM),"FORA_TERRENO")
def test_9_arrimo():
    m=movimentacao(grade(base()),[Plataforma("p",0,10,0,20,95.0)],PREM)
    assert m["plataformas"][0]["arrimo_necessario"]
def test_10_solto_maior():
    m=movimentacao(grade(base()),[Plataforma("p",0,10,0,20,101)],PREM)
    r=m["plataformas"][0]; assert r["corte_solto_m3"]>r["corte_m3"]
def test_11_leis():
    c=checar_leis_municipais({"h":{"limite":12,"citacao":"art","confirmado":True}},{"h":9,"x":1})
    assert c["h"]["veredito"]=="ATENDE" and "AUSENCIA" in c["x"]["veredito"]
def test_12_prova():
    p=prova_kitnets(); assert p["movimentacao"]["reconciliado"] and p["curvas"]["segmentos_total"]>0

def test_13_mapa_osm_ok():
    m=MapaAereo("osm_odbl","ODbL","2026-12-27","h",0.1,0.0,(0,0))
    assert m.validar()["comercial_ok"]
def test_14_google_comercial_recusa():
    recusa(lambda: MapaAereo("google_maps","","2026-12-27","h",0.1).validar(),"REFERENCIA")
def test_15_sem_licenca_recusa():
    recusa(lambda: MapaAereo("imagem_autorizada","","2026-12-27","h",0.1).validar(),"SEM_LICENCA")
def test_16_google_referencia_ok():
    m=MapaAereo("google_earth","","2026-12-27","h",0.1,0,(0,0),"referencia")
    assert not m.validar()["comercial_ok"]
def test_17_alinhamento():
    m=MapaAereo("fotogrametria_usuario","propria","2026-12-27","h",0.1,0.0,(0,0))
    a=alinhar_imagem_modelo(m,[(0,0,0,0),(100,0,10,0),(0,-100,0,10)])
    assert a["rms_m"]<0.01
def test_18_terreno_3d_mapa():
    m=MapaAereo("osm_odbl","ODbL","2026-12-27","h",0.1)
    assert terreno_3d_curvas(base(),m)["curvas"]["segmentos_total"]>0

if __name__=="__main__":
    n=0
    for k,v in sorted(globals().items()):
        if k.startswith("test_"): v(); n+=1; print(k,"OK")
    print(f"{n}/{n} testes OK")
