"""Hardscape E6 - areas externas (inspiracao Edificius, engenharia reversa limpa).
Sem copiar tela/texto/dataset/biblioteca ACCA. Premissa sem fonte/data = recusa nomeada.
Pisos/decks/pergolado/mobiliario: quantitativo reconciliado + permeavel x lei municipal."""
import hashlib, json, math
class Recusa(Exception): pass
TIPOS={"piso","deck","pergolado","mobiliario"}
def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"): raise Recusa(nome+"_SEM_PREMISSA_FONTE_DATA")
    return p
def _area(p):
    if len(p)<3: raise Recusa("CONTORNO_MENOS_3_PONTOS")
    a=sum(p[i][0]*p[(i+1)%len(p)][1]-p[(i+1)%len(p)][0]*p[i][1] for i in range(len(p)))
    if abs(a)<1e-9: raise Recusa("CONTORNO_AREA_ZERO")
    return abs(a)/2
def elemento(tipo, contorno, coef_permeavel, premissa, espessura_m=None,
             peca_m2=None, perda_pct=0.0, unidades=None):
    """Elemento de hardscape. coef_permeavel 0..1 declarado na premissa (fonte/data).
    peca_m2: area da peca (placa/regua) p/ contagem; unidades: mobiliario (banco/mesa...)."""
    if tipo not in TIPOS: raise Recusa("TIPO_HARDSCAPE_DESCONHECIDO")
    _premissa(premissa,"HARDSCAPE")
    if not (0<=coef_permeavel<=1): raise Recusa("COEF_PERMEAVEL_FORA_0_1")
    if perda_pct<0 or perda_pct>100: raise Recusa("PERDA_INVALIDA")
    area=_area(contorno)
    r={"tipo":tipo,"area_m2":round(area,4),"coef_permeavel":coef_permeavel,
       "area_permeavel_m2":round(area*coef_permeavel,4),"premissa":premissa}
    if espessura_m is not None:
        if espessura_m<=0: raise Recusa("ESPESSURA_INVALIDA")
        r["volume_m3"]=round(area*espessura_m,4)
    if peca_m2 is not None:
        if peca_m2<=0: raise Recusa("PECA_INVALIDA")
        r["pecas"]=math.ceil(area*(1+perda_pct/100)/peca_m2)
        r["perda_pct"]=perda_pct
    if tipo=="mobiliario":
        if not unidades or unidades<=0: raise Recusa("MOBILIARIO_SEM_UNIDADES")
        r["unidades"]=unidades
    return r
def pergolado(largura_m, comprimento_m, espacamento_vigas_m, n_pilares, premissa):
    _premissa(premissa,"PERGOLADO")
    if min(largura_m,comprimento_m,espacamento_vigas_m)<=0 or n_pilares<=0:
        raise Recusa("PERGOLADO_DIMENSAO_INVALIDA")
    n_vigas=math.floor(comprimento_m/espacamento_vigas_m)+1
    return {"area_m2":round(largura_m*comprimento_m,4),"vigas":n_vigas,
            "madeira_vigas_m":round(n_vigas*largura_m,4),"pilares":n_pilares,
            "premissa":premissa}
def conjunto(elementos, area_lote_m2, area_permeavel_existente_m2=0.0, regra_lei=None):
    """Soma hardscape, permeavel total e confronto com lei municipal confirmada.
    regra_lei: {min_permeavel_pct, citacao, confirmado:True} do perfil de jurisdicao;
    sem regra confirmada = SEM_VEREDITO (ausencia declarada, nunca inventado)."""
    if not elementos: raise Recusa("CONJUNTO_VAZIO")
    if area_lote_m2<=0 or area_permeavel_existente_m2<0: raise Recusa("LOTE_INVALIDO")
    area=sum(e["area_m2"] for e in elementos)
    if area>area_lote_m2+1e-9: raise Recusa("HARDSCAPE_EXCEDE_LOTE")
    perm=sum(e["area_permeavel_m2"] for e in elementos)+area_permeavel_existente_m2
    if perm>area_lote_m2+1e-9: raise Recusa("PERMEAVEL_EXCEDE_LOTE")
    pct=perm/area_lote_m2*100
    r={"elementos":len(elementos),"area_hardscape_m2":round(area,4),
       "area_permeavel_m2":round(perm,4),"permeavel_pct":round(pct,2),
       "quantitativo":{"pecas":sum(e.get("pecas",0) for e in elementos),
                       "volume_m3":round(sum(e.get("volume_m3",0) for e in elementos),4),
                       "unidades_mobiliario":sum(e.get("unidades",0) for e in elementos)}}
    if regra_lei and regra_lei.get("confirmado") and regra_lei.get("citacao"):
        r["lei"]={"min_permeavel_pct":regra_lei["min_permeavel_pct"],
                  "citacao":regra_lei["citacao"],
                  "veredito":"ATENDE" if pct>=regra_lei["min_permeavel_pct"] else "NAO_ATENDE"}
    else:
        r["lei"]={"veredito":"SEM_VEREDITO","motivo":"regra municipal nao confirmada"}
    return r
def prova():
    prem={"fonte":"ensaio declarado","data":"2026-12-27"}
    els=[elemento("piso",[(0,0),(10,0),(10,4),(0,4)],0.6,prem,espessura_m=0.08,peca_m2=0.25,perda_pct=5),
         elemento("deck",[(0,5),(8,5),(8,8),(0,8)],0.1,prem,espessura_m=0.03,peca_m2=0.5,perda_pct=5),
         elemento("pergolado",[(9,5),(15,5),(15,8),(9,8)],0.9,prem),
         elemento("mobiliario",[(0,9),(4,9),(4,10.5),(0,10.5)],0.5,prem,unidades=6)]
    pg=pergolado(3.0,6.0,0.6,4,prem)
    regra={"min_permeavel_pct":20,"citacao":"lei ensaio art. X (declarada)","confirmado":True}
    c=conjunto(els,300.0,area_permeavel_existente_m2=54.0,regra_lei=regra)
    r={"ensaio_declarado":True,"lote":"kitnets 12x25=300m2","elementos":els,
       "pergolado_detalhe":pg,"conjunto":c,"rt":"vazio","prefeitura":"NAO APROVADO",
       "sinapi":"por estado, orcamento E8"}
    r["hash"]=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()[:16]
    return r
if __name__=="__main__": print(json.dumps(prova(),indent=1,ensure_ascii=False))
