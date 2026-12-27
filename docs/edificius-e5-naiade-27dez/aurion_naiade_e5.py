"""Naiade E5 - espelho d'agua forma livre (inspiracao Edificius/Pool Studio, eng. reversa limpa).
Sem copiar tela/texto/dataset/biblioteca. Premissa sem fonte/data = recusa nomeada."""
import hashlib, json, math
class Recusa(Exception): pass
def _area_perim(p):
    if len(p)<3: raise Recusa("CONTORNO_MENOS_3_PONTOS")
    a=0; per=0
    for i in range(len(p)):
        x1,y1=p[i]; x2,y2=p[(i+1)%len(p)]; a+=x1*y2-x2*y1; per+=math.hypot(x2-x1,y2-y1)
    if abs(a)<1e-9: raise Recusa("CONTORNO_AREA_ZERO")
    return abs(a)/2, per
def _dentro(pt,p):
    x,y=pt; dentro=False
    for i in range(len(p)):
        x1,y1=p[i]; x2,y2=p[(i+1)%len(p)]
        if (y1>y)!=(y2>y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1: dentro=not dentro
    return dentro
def batimetria(contorno, amostras, passo=0.5):
    """amostras: [(x,y,profundidade_m>=0)] IDW; volume por grade dentro do contorno."""
    if not amostras: raise Recusa("BATIMETRIA_SEM_AMOSTRAS")
    if any(d<0 for _,_,d in amostras): raise Recusa("PROFUNDIDADE_NEGATIVA")
    if passo<=0: raise Recusa("PASSO_INVALIDO")
    area,per=_area_perim(contorno)
    xs=[p[0] for p in contorno]; ys=[p[1] for p in contorno]
    vol=0; cel=0; prof_max=0; x=min(xs)+passo/2
    while x<max(xs):
        y=min(ys)+passo/2
        while y<max(ys):
            if _dentro((x,y),contorno):
                num=den=0
                for sx,sy,d in amostras:
                    dist2=(x-sx)**2+(y-sy)**2
                    if dist2<1e-12: num,den=d,1; break
                    w=1/dist2; num+=w*d; den+=w
                prof=num/den; vol+=prof*passo*passo; cel+=1; prof_max=max(prof_max,prof)
            y+=passo
        x+=passo
    return {"area_m2":round(area,4),"perimetro_m":round(per,4),"volume_m3":round(vol,4),
            "prof_max_m":round(prof_max,4),"celulas":cel,"passo_m":passo}
def praia_entrada_zero(largura_m, comprimento_m, profundidade_final_m, espessura_areia_m, premissa):
    if not premissa or not premissa.get("fonte") or not premissa.get("data"): raise Recusa("PRAIA_SEM_PREMISSA_FONTE_DATA")
    if min(largura_m,comprimento_m,profundidade_final_m,espessura_areia_m)<=0: raise Recusa("PRAIA_DIMENSAO_INVALIDA")
    inclinacao=profundidade_final_m/largura_m
    area=largura_m*comprimento_m
    return {"area_praia_m2":round(area,4),"inclinacao":round(inclinacao,4),
            "inclinacao_pct":round(inclinacao*100,2),"areia_m3":round(area*espessura_areia_m,4),
            "contencao_m":round(comprimento_m,4),"premissa":premissa}
def recirculacao(volume_m3, renovacoes_dia, horas_operacao, cascata_l_s, premissa):
    if not premissa or not premissa.get("fonte") or not premissa.get("data"): raise Recusa("RECIRCULACAO_SEM_PREMISSA_FONTE_DATA")
    if volume_m3<=0 or renovacoes_dia<=0 or not (0<horas_operacao<=24) or cascata_l_s<0: raise Recusa("RECIRCULACAO_PARAMETRO_INVALIDO")
    vazao_m3h=volume_m3*renovacoes_dia/horas_operacao
    return {"vazao_bomba_m3h":round(vazao_m3h,4),"vazao_bomba_l_s":round(vazao_m3h*1000/3600,4),
            "cascata_l_s":cascata_l_s,"filtro_min_m3h":round(vazao_m3h,4),"premissa":premissa}
def osm_water(feature):
    tags=feature.get("tags",{})
    if feature.get("licenca")!="ODbL" or not feature.get("atribuicao"): raise Recusa("OSM_SEM_LICENCA_ATRIBUICAO")
    tipo=None
    if tags.get("natural")=="water": tipo="lago/espelho"
    elif tags.get("waterway"): tipo="rio/curso"
    elif tags.get("natural")=="beach": tipo="praia"
    elif tags.get("natural")=="wetland": tipo="area_molhada"
    if not tipo: raise Recusa("OSM_NAO_E_AGUA")
    return {"tipo":tipo,"modulo":"Naiade","fonte":"OSM ODbL","confianca":feature.get("confianca","declarada")}
def prova():
    cont=[(0,0),(8,1),(11,4),(9,8),(4,10),(1,6)]
    am=[(2,3,0.0),(5,5,1.2),(8,4,1.8),(6,8,0.8),(3,7,0.4)]
    b=batimetria(cont,am,0.25)
    pr=praia_entrada_zero(3.0,6.0,0.9,0.15,{"fonte":"ensaio declarado","data":"2026-12-27"})
    rc=recirculacao(b["volume_m3"],2,12,1.5,{"fonte":"ensaio declarado","data":"2026-12-27"})
    r={"ensaio_declarado":True,"batimetria":b,"praia":pr,"recirculacao":rc,"rt":"vazio","prefeitura":"NAO APROVADO"}
    r["hash"]=hashlib.sha256(json.dumps(r,sort_keys=True).encode()).hexdigest()[:16]
    return r
if __name__=="__main__": print(json.dumps(prova(),indent=1,ensure_ascii=False))
