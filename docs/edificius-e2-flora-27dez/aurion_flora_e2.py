"""Flora E2 — paisagismo/vegetacao atras da interface congelada.
Inspiracao de fluxo Edificius/ACCA, engenharia reversa limpa: nada copiado
de tela/texto/dataset/biblioteca. Catalogo so com fonte/data; sem fonte,
ausencia declarada (especie nomeada sem fonte = quarentena). Permeavel
confrontado com lei municipal confirmada; sem regra, sem veredito.
Software ferramenta; veredito RT/prefeitura. SINAPI por estado (preco fora).
"""
import hashlib, json, math
from dataclasses import dataclass, field

class Recusa(Exception): pass

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

@dataclass
class EspecieCatalogo:
    nome: str = ""
    fonte: str = ""          # catalogo/viveiro/publicacao declarado
    data: str = ""
    espacamento_m: float = 0.0   # premissa declarada
    copa_m: float = 0.0
    porte: str = ""          # arvore/arbusto/forracao/grama
    def quarentena(self):
        q=[]
        if self.nome and not self.fonte: q.append("ESPECIE_SEM_FONTE")
        if self.nome and not self.data: q.append("ESPECIE_SEM_DATA")
        if self.espacamento_m <= 0: q.append("SEM_ESPACAMENTO_DECLARADO")
        return q

@dataclass
class AreaPlantio:
    id: str
    tipo: str                # canteiro/gramado/hardscape/deck/piso_drenante
    largura_m: float
    comprimento_m: float
    x: float = 0.0; y: float = 0.0
    coef_permeavel: float = -1.0     # 0..1 premissa declarada
    coef_fonte: str = ""; coef_data: str = ""
    especie: EspecieCatalogo = None
    @property
    def area(self): return round(self.largura_m*self.comprimento_m,4)
    def validar(self):
        if self.largura_m<=0 or self.comprimento_m<=0: raise Recusa(f"AREA_INVALIDA_{self.id}")
        if not (0<=self.coef_permeavel<=1): raise Recusa(f"COEF_PERMEAVEL_AUSENTE_{self.id}")
        if not self.coef_fonte or not self.coef_data:
            raise Recusa(f"COEF_SEM_FONTE_DATA_{self.id}")
        if self.especie:
            q=self.especie.quarentena()
            if q: raise Recusa("QUARENTENA_"+",".join(q)+f"_{self.id}")
        return self

def _sobrepoe(a,b):
    return not (a.x+a.largura_m<=b.x or b.x+b.largura_m<=a.x or
                a.y+a.comprimento_m<=b.y or b.y+b.comprimento_m<=a.y)

def distribuir_area(area: AreaPlantio):
    """Grade regular por espacamento declarado; margem = espacamento/2."""
    area.validar()
    if not area.especie: return {"area_id":area.id,"pontos":[],"quantidade":0,
                                 "ausencia":"SEM_ESPECIE_DECLARADA"}
    e=area.especie.espacamento_m; pts=[]; y=e/2
    while y < area.comprimento_m:
        x=e/2
        while x < area.largura_m:
            pts.append([round(area.x+x,3),round(area.y+y,3)]); x+=e
        y+=e
    return {"area_id":area.id,"especie":area.especie.nome or "AUSENCIA_DECLARADA",
            "fonte":area.especie.fonte,"data":area.especie.data,
            "pontos":pts,"quantidade":len(pts)}

def distribuir_caminho(pontos, espacamento_m, especie=None, deslocamento_m=0.0):
    """Vegetacao ao longo de caminho (polilinha), passo declarado."""
    if espacamento_m<=0: raise Recusa("CAMINHO_SEM_ESPACAMENTO_DECLARADO")
    if especie:
        q=especie.quarentena()
        if q: raise Recusa("QUARENTENA_"+",".join(q))
    if len(pontos)<2: raise Recusa("CAMINHO_SEM_SEGMENTOS")
    total=0.0; segs=[]
    for (x1,y1),(x2,y2) in zip(pontos,pontos[1:]):
        L=math.hypot(x2-x1,y2-y1); segs.append((x1,y1,x2,y2,L)); total+=L
    pts=[]; d=espacamento_m/2
    while d < total:
        acc=0.0
        for x1,y1,x2,y2,L in segs:
            if acc+L>=d:
                t=(d-acc)/L if L else 0
                px,py=x1+(x2-x1)*t, y1+(y2-y1)*t
                if deslocamento_m and L:
                    px+=-(y2-y1)/L*deslocamento_m; py+=(x2-x1)/L*deslocamento_m
                pts.append([round(px,3),round(py,3)]); break
            acc+=L
        d+=espacamento_m
    return {"comprimento_m":round(total,3),"pontos":pts,"quantidade":len(pts),
            "especie":(especie.nome if especie and especie.nome else "AUSENCIA_DECLARADA")}

def quantitativo(areas, area_lote_m2, perfil_leis=None, uso=""):
    if area_lote_m2<=0: raise Recusa("LOTE_INVALIDO")
    for a in areas: a.validar()
    for i,a in enumerate(areas):
        for b in areas[i+1:]:
            if _sobrepoe(a,b): raise Recusa(f"SOBREPOSICAO_{a.id}_{b.id}")
    soma=round(sum(a.area for a in areas),4)
    if soma>area_lote_m2: raise Recusa("AREAS_EXCEDEM_LOTE")
    permeavel=round(sum(a.area*a.coef_permeavel for a in areas),4)
    dist=[distribuir_area(a) for a in areas]
    por_tipo={}
    for a in areas: por_tipo[a.tipo]=round(por_tipo.get(a.tipo,0)+a.area,4)
    r={"area_lote_m2":area_lote_m2,"area_paisagismo_m2":soma,
       "restante_nao_paisagismo_m2":round(area_lote_m2-soma,4),
       "permeavel_m2":permeavel,"permeavel_frac":round(permeavel/area_lote_m2,4),
       "por_tipo_m2":por_tipo,"distribuicoes":dist,
       "total_plantas":sum(d["quantidade"] for d in dist),
       "rt_assinatura":"","prefeitura":"NAO APROVADO"}
    # Lei municipal: so regra confirmada gera veredito
    regra=None
    if perfil_leis is not None:
        try: regra=perfil_leis.regra_vigente("permeavel_min",uso)
        except Exception: regra=None
    if regra is None:
        r["lei_permeavel"]={"veredito":"SEM_VEREDITO",
            "ausencia":"PERMEAVEL_MIN_NAO_CONFIRMADO_LEI_MUNICIPAL"}
    else:
        lim=float(regra.valor)
        r["lei_permeavel"]={"veredito":"ATENDE" if r["permeavel_frac"]>=lim else "NAO_ATENDE",
            "minimo_frac":lim,"citacao":getattr(regra,"citacao",{})}
    r["hash"]=_hash({k:v for k,v in r.items() if k!="hash"})
    return r

def prova():
    """Kitnets 12x25 ensaio declarado; catalogo ficticio declarado, nao normativo."""
    esp=lambda nome,e: EspecieCatalogo(nome,"catalogo ensaio declarado","2026-12-27",e,1.0,"arbusto")
    areas=[
      AreaPlantio("CANTEIRO-FRENTE","canteiro",10,3,1,0,1.0,"premissa ensaio","2026-12-27",esp("arbusto ensaio A",1.0)),
      AreaPlantio("GRAMADO-FUNDOS","gramado",10,5,1,20,1.0,"premissa ensaio","2026-12-27",None),
      AreaPlantio("PISO-DRENANTE","piso_drenante",4,10,8,5,0.5,"premissa ensaio","2026-12-27",None),
      AreaPlantio("DECK","deck",3,4,1,5,0.0,"premissa ensaio","2026-12-27",None),
    ]
    caminho=distribuir_caminho([(0,0),(12,0)],2.0,esp("arbusto ensaio B",2.0),0.5)
    # perfil lei ensaio: permeavel_min confirmado 20%
    class R: valor=0.20; citacao={"documento":"lei ensaio declarada","artigo":"14"}
    class P:
        def regra_vigente(self,campo,uso=""): return R() if campo=="permeavel_min" else None
    q=quantitativo(areas,300.0,P())
    q["caminho_frente"]=caminho
    q["total_plantas_com_caminho"]=q["total_plantas"]+caminho["quantidade"]
    return q

if __name__=="__main__":
    print(json.dumps(prova(),ensure_ascii=False,indent=1))
