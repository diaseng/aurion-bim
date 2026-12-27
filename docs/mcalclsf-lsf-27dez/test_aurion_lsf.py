import copy, sys
sys.path.insert(0, ".")
from aurion_lsf_mcalclsf import painelizar, folha_montagem

PREM={"espacamento":{"valor_m":0.4,"fonte":"ensaio","data":"2026-12-27"},
 "perfil":{"massa_kg_m":1.85,"fonte":"ensaio","data":"2026-12-27"},
 "carga":{"valor_kn_m":8.0,"fonte":"ensaio","data":"2026-12-27"},
 "capacidade":{"valor_kn":12.0,"fonte":"premissa RT ensaio","data":"2026-12-27"},
 "contraventamento":{"valor_m":3.0,"fonte":"ensaio","data":"2026-12-27"}}
PAREDE={"comprimento_m":6.0,"altura_m":2.8,
 "aberturas":[{"x":1.2,"largura":1.2,"altura":1.2,"peitoril":1.0,"tipo":"janela"},
              {"x":4.0,"largura":0.9,"altura":2.1,"peitoril":0.0,"tipo":"porta"}]}

def ok(cond,msg):
    assert cond,msg; print("ok",msg)

r=painelizar(PAREDE,PREM)
ok(r["montantes_regulares"]>0,"montantes gerados")
ok(any(i["tipo"]=="verga" for i in r["lista_corte"]),"verga na lista")
ok(any(i["tipo"]=="peitoril" for i in r["lista_corte"]),"peitoril janela")
ok(sum(i["qtd"] for i in r["lista_corte"])==r["pecas_total"],"corte reconcilia peças")
ok(abs(sum(i["linear_m"] for i in r["lista_corte"])-r["linear_total_m"])<1e-6,"linear reconcilia")
ok(r["verificacao"]["utilizacao"]==round(8.0*0.4/12.0,4),"utilização premissa")
ok(r["verificacao"]["veredito"]=="ATENDE_PREMISSA_RT","veredito premissa")
ok("NBR 16970" in r["verificacao"]["normas_citadas"][0],"norma citada")
ok(folha_montagem("P-01",r)["etiqueta_qr"].startswith("AURION-LSF-P-01-"),"etiqueta")
# recusa premissa sem fonte
p2=copy.deepcopy(PREM); del p2["capacidade"]["fonte"]
try: painelizar(PAREDE,p2); ok(False,"recusa sem fonte")
except ValueError as e: ok("PREMISSA_SEM_FONTE" in str(e),"recusa sem fonte")
# abertura fora
try: painelizar({"comprimento_m":3,"altura_m":2.8,"aberturas":[
 {"x":2.5,"largura":1,"altura":1,"peitoril":1,"tipo":"janela"}]},PREM); ok(False,"abertura fora")
except ValueError: ok(True,"abertura fora recusa")
# sobrecarga premissa
p3=copy.deepcopy(PREM); p3["carga"]["valor_kn_m"]=100
ok(painelizar(PAREDE,p3)["verificacao"]["veredito"]=="NAO_ATENDE_PREMISSA_RT","sobrecarga nomeada")
print("12/12 testes OK")
