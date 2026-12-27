"""Vias E4 - estradas/vias/rampas atras da interface congelada.
Inspiracao de fluxo Edificius/ACCA (objeto estrada/pista/rampa),
engenharia reversa limpa: nada copiado de tela/texto/dataset/biblioteca.
Eixo/perfil/pavimento/drenagem/rampa so com premissa declarada
fonte/data; sem premissa, ausencia declarada ou recusa nomeada.
OSM highway ODbL com atribuicao. Software ferramenta; veredito RT.
SINAPI por estado, preco fora do modulo.
"""
import hashlib, json, math
from dataclasses import dataclass, field

class Recusa(Exception): pass

def _hash(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def _premissa(p, chave, rotulo):
    """Valor de premissa exige fonte+data declaradas; ausente = None."""
    if p.get(chave) is None: return None
    if not (p.get(chave+"_fonte") and p.get(chave+"_data")):
        raise Recusa(f"{rotulo}_SEM_FONTE_DATA")
    return p[chave]

@dataclass
class Via:
    id:str
    eixo:list                      # [(x,y,cota),...] metros, premissa levantamento
    largura_pista_m:float=None     # premissa declarada
    largura_fonte:str=""; largura_data:str=""
    faixas:int=None
    acostamento_m:float=0.0
    calcada_m:float=0.0
    norte_referencia:str=""        # verdadeiro/magnetico/projeto
    def validar(self):
        if len(self.eixo)<2: raise Recusa(f"EIXO_INSUFICIENTE_{self.id}")
        for pt in self.eixo:
            if len(pt)!=3: raise Recusa(f"EIXO_PONTO_INVALIDO_{self.id}")
        if self.largura_pista_m is not None:
            if self.largura_pista_m<=0: raise Recusa(f"LARGURA_INVALIDA_{self.id}")
            if not (self.largura_fonte and self.largura_data):
                raise Recusa(f"LARGURA_SEM_FONTE_DATA_{self.id}")
        if self.faixas is not None and self.faixas<1:
            raise Recusa(f"FAIXAS_INVALIDAS_{self.id}")
        if self.acostamento_m<0 or self.calcada_m<0:
            raise Recusa(f"SECAO_INVALIDA_{self.id}")
        if self.norte_referencia and self.norte_referencia not in (
                "verdadeiro","magnetico","projeto"):
            raise Recusa(f"NORTE_REFERENCIA_INVALIDA_{self.id}")
        return self
    def trechos(self):
        out=[]
        for (x1,y1,z1),(x2,y2,z2) in zip(self.eixo,self.eixo[1:]):
            dh=math.hypot(x2-x1,y2-y1)
            if dh==0: raise Recusa(f"TRECHO_COMPRIMENTO_ZERO_{self.id}")
            out.append({"comprimento_horizontal_m":round(dh,4),
                "desnivel_m":round(z2-z1,4),
                "declividade_pct":round(100*(z2-z1)/dh,4),
                "azimute_graus":round(math.degrees(math.atan2(x2-x1,y2-y1))%360,4)})
        return out
    def comprimento(self):
        return round(sum(t["comprimento_horizontal_m"] for t in self.trechos()),4)

def perfil_longitudinal(via, premissas=None):
    via.validar(); p=premissas or {}
    tr=via.trechos(); comp=via.comprimento()
    decl=[abs(t["declividade_pct"]) for t in tr]
    r={"id":via.id,"comprimento_m":comp,"trechos":tr,
       "declividade_max_pct":round(max(decl),4),
       "declividade_media_pct":round(100*abs(via.eixo[-1][2]-via.eixo[0][2])/comp,4),
       "cota_inicio_m":via.eixo[0][2],"cota_fim_m":via.eixo[-1][2],
       "norte":via.norte_referencia or "AUSENCIA_DECLARADA"}
    lim=_premissa(p,"declividade_max_admissivel_pct","DECLIVIDADE_LIMITE")
    if lim is None:
        r["veredito_declividade"]="SEM_VEREDITO_PREMISSA_RT"
    elif max(decl)<=lim:
        r["veredito_declividade"]="ATENDE_PREMISSA_DECLARADA"
    else:
        r["veredito_declividade"]="NAO_ATENDE_PREMISSA_DECLARADA"
    raio_min=_premissa(p,"raio_minimo_curva_m","RAIO_MINIMO")
    raios=[]
    for a,b,c in zip(via.eixo,via.eixo[1:],via.eixo[2:]):
        # raio do circulo circunscrito aos 3 vertices (planta)
        ax,ay=a[:2]; bx,by=b[:2]; cx,cy=c[:2]
        d=2*(ax*(by-cy)+bx*(cy-ay)+cx*(ay-by))
        if abs(d)<1e-9: raios.append(None); continue
        ux=((ax*ax+ay*ay)*(by-cy)+(bx*bx+by*by)*(cy-ay)+(cx*cx+cy*cy)*(ay-by))/d
        uy=((ax*ax+ay*ay)*(cx-bx)+(bx*bx+by*by)*(ax-cx)+(cx*cx+cy*cy)*(bx-ax))/d
        raios.append(round(math.hypot(ax-ux,ay-uy),4))
    r["raios_curva_m"]=raios
    if raio_min is None:
        r["veredito_raio"]="SEM_VEREDITO_PREMISSA_RT"
    else:
        r["veredito_raio"]=("ATENDE_PREMISSA_DECLARADA" if all(
            x is None or x>=raio_min for x in raios)
            else "NAO_ATENDE_PREMISSA_DECLARADA")
    return r

def perfil_transversal(via, premissas=None):
    via.validar(); p=premissas or {}
    if via.largura_pista_m is None:
        return {"id":via.id,"secao":"AUSENCIA_DECLARADA_LARGURA_RT"}
    comp=via.comprimento()
    larg_total=via.largura_pista_m+2*via.acostamento_m+2*via.calcada_m
    r={"id":via.id,"largura_pista_m":via.largura_pista_m,
       "faixas":via.faixas if via.faixas is not None else "AUSENCIA_DECLARADA",
       "acostamento_m_cada_lado":via.acostamento_m,
       "calcada_m_cada_lado":via.calcada_m,
       "largura_total_secao_m":round(larg_total,4),
       "area_pista_m2":round(comp*via.largura_pista_m,4),
       "area_total_secao_m2":round(comp*larg_total,4)}
    abaul=_premissa(p,"abaulamento_pct","ABAULAMENTO")
    r["abaulamento_pct"]=abaul if abaul is not None else "AUSENCIA_DECLARADA"
    if abaul is not None:
        r["desnivel_borda_eixo_m"]=round(via.largura_pista_m/2*abaul/100,4)
    return r

def pavimento(via, camadas):
    """camadas: [{nome, espessura_m, fonte, data}] premissa declarada."""
    via.validar()
    if via.largura_pista_m is None: raise Recusa("PAVIMENTO_SEM_LARGURA_RT")
    if not camadas: raise Recusa("PAVIMENTO_SEM_CAMADAS")
    comp=via.comprimento(); area=comp*via.largura_pista_m; out=[]; vol=0.0
    for c in camadas:
        if not (c.get("fonte") and c.get("data")):
            raise Recusa(f"CAMADA_SEM_FONTE_DATA_{c.get('nome','?')}")
        if c["espessura_m"]<=0: raise Recusa(f"CAMADA_ESPESSURA_INVALIDA_{c['nome']}")
        v=round(area*c["espessura_m"],4); vol+=v
        out.append({"nome":c["nome"],"espessura_m":c["espessura_m"],
                    "area_m2":round(area,4),"volume_m3":v,
                    "fonte":c["fonte"],"data":c["data"]})
    return {"id":via.id,"camadas":out,"volume_total_m3":round(vol,4),
            "preco":"FORA_DO_MODULO_SINAPI_POR_ESTADO"}

def drenagem(via, premissas=None):
    """Metodo racional Q=C.i.A; C/i premissa fonte/data, IDF RT confirma."""
    via.validar(); p=premissas or {}
    if via.largura_pista_m is None: raise Recusa("DRENAGEM_SEM_LARGURA_RT")
    comp=via.comprimento()
    larg=via.largura_pista_m+2*via.acostamento_m+2*via.calcada_m
    area_m2=comp*larg
    r={"id":via.id,"area_contribuicao_m2":round(area_m2,4),
       "sarjeta_m":round(2*comp,4)}
    coef=_premissa(p,"coef_escoamento","COEF_ESCOAMENTO")
    intens=_premissa(p,"intensidade_chuva_mm_h","INTENSIDADE_CHUVA")
    if coef is None or intens is None:
        r["vazao"]="AUSENCIA_DECLARADA_IDF_RT"
    else:
        if not (0<coef<=1) or intens<=0: raise Recusa("DRENAGEM_PREMISSA_INVALIDA")
        # Q(L/s)=C*i(mm/h)*A(m2)/3600
        r["vazao_L_s"]=round(coef*intens*area_m2/3600,4)
        r["metodo"]="racional Q=C.i.A; IDF local RT confirma"
    esp=_premissa(p,"espacamento_bueiros_m","ESPACAMENTO_BUEIROS")
    if esp is None:
        r["bueiros"]="AUSENCIA_DECLARADA_PREMISSA_RT"
    else:
        if esp<=0: raise Recusa("ESPACAMENTO_BUEIROS_INVALIDO")
        r["bueiros_qtd"]=int(math.ceil(comp/esp))+1
    return r

def rampa_acessivel(id_, desnivel_m, premissas=None):
    """Inclinacao/patamar premissa declarada fonte/data (ex. NBR 9050
    citada pelo RT); sem premissa recusa, nao inventa numero."""
    p=premissas or {}
    if desnivel_m<=0: raise Recusa(f"RAMPA_DESNIVEL_INVALIDO_{id_}")
    incl=_premissa(p,"inclinacao_rampa_pct","INCLINACAO_RAMPA")
    if incl is None: raise Recusa(f"RAMPA_SEM_PREMISSA_RT_{id_}")
    if incl<=0: raise Recusa(f"RAMPA_INCLINACAO_INVALIDA_{id_}")
    comp=desnivel_m/(incl/100)
    r={"id":id_,"desnivel_m":desnivel_m,"inclinacao_pct":incl,
       "comprimento_rampa_m":round(comp,4),
       "fonte":p["inclinacao_rampa_pct_fonte"]}
    seg_max=_premissa(p,"segmento_max_rampa_m","SEGMENTO_MAX_RAMPA")
    pat=_premissa(p,"comprimento_patamar_m","PATAMAR_RAMPA")
    if seg_max is None or pat is None:
        r["patamares"]="AUSENCIA_DECLARADA_PREMISSA_RT"
        r["comprimento_total_m"]=r["comprimento_rampa_m"]
    else:
        n_seg=int(math.ceil(comp/seg_max)); n_pat=max(0,n_seg-1)
        r["segmentos"]=n_seg; r["patamares_qtd"]=n_pat
        r["comprimento_total_m"]=round(comp+n_pat*pat,4)
    larg=_premissa(p,"largura_rampa_m","LARGURA_RAMPA")
    r["largura_m"]=larg if larg is not None else "AUSENCIA_DECLARADA"
    r["corrimao_m"]=round(2*r["comprimento_total_m"],4)
    return r

CLASSES_OSM={"motorway","trunk","primary","secondary","tertiary",
             "residential","service","track","path","footway","cycleway"}

def contexto_osm(features, licenca="", atribuicao=""):
    """Camada highway OSM ODbL; sem licenca/atribuicao recusa."""
    if not (licenca and atribuicao): raise Recusa("OSM_SEM_LICENCA_ATRIBUICAO")
    out=[]
    for f in features:
        tags=f.get("tags",{}); hw=tags.get("highway")
        if hw not in CLASSES_OSM:
            out.append({"id":f.get("id"),"classe":"NAO_CLASSIFICADO",
                        "destino":"revisao"}); continue
        larg=tags.get("width")
        out.append({"id":f.get("id"),"classe":hw,"nome":tags.get("name",""),
            "largura_m":float(larg) if larg else "AUSENCIA_DECLARADA",
            "superficie":tags.get("surface","AUSENCIA_DECLARADA"),
            "destino":"Topos/vias","fonte":"OSM ODbL","confianca":"tag_declarada"})
    return {"licenca":licenca,"atribuicao":atribuicao,"vias":out,
            "qtd":len(out)}

def quantitativo(via, premissas=None, camadas=None, rampas=None):
    p=premissas or {}
    itens={"perfil_longitudinal":perfil_longitudinal(via,p),
           "perfil_transversal":perfil_transversal(via,p),
           "drenagem":drenagem(via,p)}
    if camadas: itens["pavimento"]=pavimento(via,camadas)
    if rampas: itens["rampas"]=rampas
    q={"via":via.id,"itens":itens,"rt":"","prefeitura":"NAO_APROVADO",
       "sinapi":"por estado; preco fora do modulo"}
    q["hash"]=_hash(q); return q

if __name__=="__main__":
    via=Via("VIA-ENSAIO",[(0,0,100.0),(60,0,101.2),(120,10,101.8)],
            largura_pista_m=7.0,largura_fonte="premissa ensaio declarada",
            largura_data="2026-12-27",faixas=2,acostamento_m=1.0,
            calcada_m=1.5,norte_referencia="verdadeiro")
    p={"declividade_max_admissivel_pct":8.0,
       "declividade_max_admissivel_pct_fonte":"premissa ensaio declarada",
       "declividade_max_admissivel_pct_data":"2026-12-27",
       "abaulamento_pct":2.0,"abaulamento_pct_fonte":"premissa ensaio",
       "abaulamento_pct_data":"2026-12-27",
       "coef_escoamento":0.85,"coef_escoamento_fonte":"premissa ensaio",
       "coef_escoamento_data":"2026-12-27",
       "intensidade_chuva_mm_h":120.0,
       "intensidade_chuva_mm_h_fonte":"chuva ensaio; IDF RT confirma",
       "intensidade_chuva_mm_h_data":"2026-12-27",
       "espacamento_bueiros_m":40.0,
       "espacamento_bueiros_m_fonte":"premissa ensaio",
       "espacamento_bueiros_m_data":"2026-12-27"}
    cam=[{"nome":"revestimento_ensaio","espessura_m":0.05,
          "fonte":"premissa ensaio declarada","data":"2026-12-27"},
         {"nome":"base_ensaio","espessura_m":0.15,
          "fonte":"premissa ensaio declarada","data":"2026-12-27"}]
    rp=rampa_acessivel("R1",1.2,{"inclinacao_rampa_pct":8.33,
        "inclinacao_rampa_pct_fonte":"premissa ensaio; RT cita norma vigente",
        "inclinacao_rampa_pct_data":"2026-12-27",
        "segmento_max_rampa_m":7.2,"segmento_max_rampa_m_fonte":"premissa ensaio",
        "segmento_max_rampa_m_data":"2026-12-27",
        "comprimento_patamar_m":1.2,"comprimento_patamar_m_fonte":"premissa ensaio",
        "comprimento_patamar_m_data":"2026-12-27",
        "largura_rampa_m":1.5,"largura_rampa_m_fonte":"premissa ensaio",
        "largura_rampa_m_data":"2026-12-27"})
    print(json.dumps(quantitativo(via,p,cam,[rp]),indent=1,ensure_ascii=False))
