import pytest
from aurion_topos_oa import *
def lev(): return Levantamento([(0,0,100),(12,0,100.3),(0,25,102),(12,25,102.3)],"nuvem","cam","2026-12-27","h")
def cert(): return Certidao("f","2026-12-27","h","z")
def prem(): return {"to_max":.6,"ca_max":1.5,"recuo_min":1.5,"vagas_min":4,"fonte":"ensaio","data":"2026-12-27"}
def test_prova():
    p=prova_kitnets(); assert p["pontos"]==24 and p["grade_celulas"]==325
    assert p["zoneamento"]["veredito"]=="PREMISSA_DECLARADA_RT_CONFIRMA"
def test_grade_desnivel(): assert grade(lev())["desnivel"]>1.9
def test_curvas(): assert len(curvas_nivel(grade(lev()),.5))>=4
def test_sem_fonte():
    l=lev(); l.fonte=""
    with pytest.raises(Recusa): grade(l)
def test_sem_hash():
    l=lev(); l.hash_arquivo=""
    with pytest.raises(Recusa): grade(l)
def test_poucos_pontos():
    with pytest.raises(Recusa): grade(Levantamento([(0,0,1)],"f","s","d","h"))
def test_multifamiliar_10x20():
    with pytest.raises(Recusa,match="LC156"):
        zoneamento_lavras(10,20,"kitnets",200,100,{"a":2},2,cert(),prem())
def test_hotelaria():
    with pytest.raises(Recusa): zoneamento_lavras(12,25,"hotelaria",100,50,{"a":2},2,cert(),prem())
def test_sem_certidao():
    with pytest.raises(Recusa,match="CERTIDAO"):
        zoneamento_lavras(12,25,"kitnets",360,150,{"a":2},4,Certidao(),prem())
def test_sem_premissa():
    p=prem(); del p["to_max"]
    with pytest.raises(Recusa): zoneamento_lavras(12,25,"kitnets",360,150,{"a":2},4,cert(),p)
def test_nao_atende():
    z=zoneamento_lavras(12,25,"kitnets",900,150,{"a":2},4,cert(),prem())
    assert z["veredito"]=="NAO_ATENDE_PREMISSA" and z["rt"]=="" and z["prefeitura"]=="NÃO APROVADO"
def test_unifamiliar_10x20_ok():
    z=zoneamento_lavras(10,20,"unifamiliar",120,80,{"a":1.5},1,cert(),
                        {**prem(),"vagas_min":1})
    assert z["area_lote"]==200
