"""Stadium E3 - esporte/exteriores atras da interface congelada.
Inspiracao de fluxo Edificius/ACCA (areas externas/esporte), engenharia
reversa limpa: nada copiado de tela/texto/dataset/biblioteca. Dimensoes
de quadra so do catalogo com fonte publica ja citado nas lacunas
Stadium; modalidade sem fonte = recusa, sem inventar medida.
Drenagem/alambrado/acessibilidade/iluminacao so com premissa declarada
fonte/data; sem premissa, ausencia declarada. OSM lazer ODbL com
atribuicao. Software ferramenta; veredito RT. SINAPI por estado, preco fora.
"""
import hashlib, json, math
from dataclasses import dataclass, field

class Recusa(Exception): pass

def _hash(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

# Catalogo com fonte publica (mesmas citacoes das lacunas Stadium 27/12)
CATALOGO={
 "futsal":{"comp":40.0,"larg":20.0,"escape":1.5,"linhas_int":120.0,
   "fonte":"FIFA Futsal Laws of the Game 2025/26 Law 1; CBFS escape 1,5 m"},
 "handebol":{"comp":40.0,"larg":20.0,"escape":1.0,"linhas_int":110.0,
   "fonte":"IHF Rules of the Game 40x20 m; escape 1 m premissa declarada"},
 "basquete":{"comp":28.0,"larg":15.0,"escape":2.0,"linhas_int":95.0,
   "fonte":"FIBA Official Basketball Rules Art.2.1 28x15 m; zona livre 2 m"},
 "volei":{"comp":18.0,"larg":9.0,"escape":3.0,"linhas_int":36.0,
   "fonte":"FIVB Official Volleyball Rules Rule 1.1 18x9 m zona livre >=3 m"},
 "tenis_duplas":{"comp":23.77,"larg":10.97,"escape_fundo":6.40,"escape_lat":3.66,
   "linhas_int":60.0,"fonte":"ITF Rules of Tennis Rule 1 23,77x10,97 m; recuos ITF 6,40/3,66 m"},
 "volei_praia":{"comp":16.0,"larg":8.0,"escape":3.0,"linhas_int":0.0,
   "fonte":"FIVB Beach Volleyball Rules 16x8 m zona livre >=3 m"},
 "futebol_society":{"comp":50.0,"larg":30.0,"escape":2.0,"linhas_int":140.0,
   "fonte":"premissa declarada ensaio; conferir regra federacao local com RT"},
}

@dataclass
class Quadra:
    id:str; modalidade:str; x:float=0.0; y:float=0.0
    superficie:str=""          # premissa declarada: piso/grama/areia...
    superficie_fonte:str=""; superficie_data:str=""
    orientacao_graus:float=None  # azimute eixo longitudinal, premissa
    norte_referencia:str=""    # verdadeiro/magnetico/projeto declarado
    def dimensoes(self):
        if self.modalidade not in CATALOGO:
            raise Recusa(f"MODALIDADE_SEM_FONTE_{self.modalidade}")
        c=CATALOGO[self.modalidade]
        rf=c.get("escape_fundo",c.get("escape")); rl=c.get("escape_lat",c.get("escape"))
        return c,round(c["comp"]+2*rf,2),round(c["larg"]+2*rl,2)
    def validar(self):
        c,ct,lt=self.dimensoes()
        if self.superficie and not (self.superficie_fonte and self.superficie_data):
            raise Recusa(f"SUPERFICIE_SEM_FONTE_DATA_{self.id}")
        if self.orientacao_graus is not None:
            if not (0<=self.orientacao_graus<360): raise Recusa(f"ORIENTACAO_INVALIDA_{self.id}")
            if self.norte_referencia not in ("verdadeiro","magnetico","projeto"):
                raise Recusa(f"NORTE_REFERENCIA_AUSENTE_{self.id}")
        return self

def _sobrepoe(a,at,b,bt):
    return not (a.x+at[0]<=b.x or b.x+bt[0]<=a.x or a.y+at[1]<=b.y or b.y+bt[1]<=a.y)

def dimensionar_quadra(q:Quadra, premissas=None):
    q.validar(); p=premissas or {}
    c,ct,lt=q.dimensoes(); area_jogo=round(c["comp"]*c["larg"],2)
    area_tot=round(ct*lt,2); perim=round(2*(ct+lt),2)
    r={"id":q.id,"modalidade":q.modalidade,"fonte_dimensao":c["fonte"],
       "quadra_m":[c["comp"],c["larg"]],"implantacao_m":[ct,lt],
       "area_jogo_m2":area_jogo,"area_total_recuo_m2":area_tot,
       "perimetro_alambrado_m":perim,
       "marcacao_linhas_m":round(2*(c["comp"]+c["larg"])+c["linhas_int"],2),
       "superficie":q.superficie or "AUSENCIA_DECLARADA",
       "orientacao":{"azimute_graus":q.orientacao_graus,
                     "norte":q.norte_referencia or "AUSENCIA_DECLARADA"}}
    # alambrado: altura/espacamento premissa fonte/data
    if p.get("altura_alambrado_m"):
        if not (p.get("alambrado_fonte") and p.get("alambrado_data")):
            raise Recusa("ALAMBRADO_SEM_FONTE_DATA")
        h=p["altura_alambrado_m"]; esp=p.get("espacamento_postes_m",3.0)
        if h<=0 or esp<=0: raise Recusa("ALAMBRADO_INVALIDO")
        r["alambrado"]={"altura_m":h,"area_tela_m2":round(perim*h,2),
                        "postes":math.ceil(perim/esp),"espacamento_m":esp,
                        "portoes":p.get("portoes",0),
                        "fonte":p["alambrado_fonte"],"data":p["alambrado_data"]}
    else:
        r["alambrado"]={"ausencia":"altura nao declarada; so perimetro"}
    # drenagem racional Q=C.i.A + canaleta perimetral premissa
    if p.get("chuva_mm_h") and p.get("coef_escoamento") is not None:
        if not (p.get("drenagem_fonte") and p.get("drenagem_data")):
            raise Recusa("DRENAGEM_SEM_FONTE_DATA_IDF_RT")
        i,coef=p["chuva_mm_h"],p["coef_escoamento"]
        if i<=0 or not (0<coef<=1): raise Recusa("DRENAGEM_INVALIDA")
        r["drenagem"]={"metodo":"racional Q=C.i.A area total recuo",
          "chuva_mm_h":i,"coef":coef,"vazao_l_s":round(coef*i*area_tot/3600,3),
          "canaleta_perimetral_m":perim,
          "fonte":p["drenagem_fonte"],"data":p["drenagem_data"],
          "nota":"IDF local/tempo retorno premissa RT; nao dimensionamento final"}
    else:
        r["drenagem"]={"ausencia":"chuva/coef nao declarados; sem IDF fonte nao dimensiona"}
    # acessibilidade NBR 9050 por numero, premissas declaradas
    ac={"norma_por_numero":"ABNT NBR 9050"}
    if p.get("largura_rota_acessivel_m"):
        if not (p.get("acess_fonte") and p.get("acess_data")):
            raise Recusa("ACESSIBILIDADE_SEM_FONTE_DATA")
        w=p["largura_rota_acessivel_m"]
        if w<=0: raise Recusa("ROTA_INVALIDA")
        ac["rota"]={"largura_m":w,"area_perimetro_m2":round(perim*w,2),
                    "fonte":p["acess_fonte"],"data":p["acess_data"]}
    if p.get("vagas_total") is not None and p.get("pct_vagas_pcd") is not None:
        vt,pct=p["vagas_total"],p["pct_vagas_pcd"]
        if vt<0 or not (0<pct<=100): raise Recusa("VAGAS_INVALIDAS")
        ac["vagas_pcd"]=math.ceil(vt*pct/100)
        ac["vagas_nota"]="percentual premissa declarada; conferir lei local/NBR9050 RT"
    if len(ac)==1: ac["ausencia"]="premissas acessibilidade nao declaradas"
    r["acessibilidade"]=ac
    # iluminacao: so postes premissa, sem lux inventado
    if p.get("postes_iluminacao") is not None:
        if not (p.get("iluminacao_fonte") and p.get("iluminacao_data")):
            raise Recusa("ILUMINACAO_SEM_FONTE_DATA")
        r["iluminacao"]={"postes":p["postes_iluminacao"],
          "altura_m":p.get("altura_poste_m"),
          "lux":"AUSENCIA_DECLARADA_sem_calculo_luminotecnico",
          "fonte":p["iluminacao_fonte"],"data":p["iluminacao_data"]}
    else:
        r["iluminacao"]={"ausencia":"iluminacao esportiva nao declarada"}
    return r

def complexo(quadras, lote_larg_m, lote_comp_m, premissas=None, osm_lazer=None):
    """Complexo exterior multi-quadra: implantacao, sobreposicao, lote,
    quantitativo reconciliado, contexto OSM lazer opcional."""
    if lote_larg_m<=0 or lote_comp_m<=0: raise Recusa("LOTE_INVALIDO")
    if not quadras: raise Recusa("SEM_QUADRAS")
    dims=[]
    for q in quadras:
        q.validar(); c,ct,lt=q.dimensoes(); dims.append((ct,lt))
        if q.x<0 or q.y<0 or q.x+ct>lote_larg_m or q.y+lt>lote_comp_m:
            raise Recusa(f"QUADRA_FORA_LOTE_{q.id}")
    for i in range(len(quadras)):
        for j in range(i+1,len(quadras)):
            if _sobrepoe(quadras[i],dims[i],quadras[j],dims[j]):
                raise Recusa(f"SOBREPOSICAO_{quadras[i].id}_{quadras[j].id}")
    itens=[dimensionar_quadra(q,premissas) for q in quadras]
    area_lote=round(lote_larg_m*lote_comp_m,2)
    area_impl=round(sum(i["area_total_recuo_m2"] for i in itens),2)
    if area_impl>area_lote: raise Recusa("IMPLANTACAO_EXCEDE_LOTE")
    quant={"quadras":len(itens),
      "area_jogo_m2":round(sum(i["area_jogo_m2"] for i in itens),2),
      "area_implantacao_m2":area_impl,
      "area_livre_lote_m2":round(area_lote-area_impl,2),
      "ocupacao_pct":round(100*area_impl/area_lote,2),
      "alambrado_perimetro_m":round(sum(i["perimetro_alambrado_m"] for i in itens),2),
      "marcacao_linhas_m":round(sum(i["marcacao_linhas_m"] for i in itens),2)}
    if all("area_tela_m2" in i["alambrado"] for i in itens):
        quant["alambrado_tela_m2"]=round(sum(i["alambrado"]["area_tela_m2"] for i in itens),2)
        quant["alambrado_postes"]=sum(i["alambrado"]["postes"] for i in itens)
    if all("vazao_l_s" in i["drenagem"] for i in itens):
        quant["drenagem_vazao_total_l_s"]=round(sum(i["drenagem"]["vazao_l_s"] for i in itens),3)
        quant["canaleta_total_m"]=quant["alambrado_perimetro_m"]
    r={"modulo":"Stadium","lote_m":[lote_larg_m,lote_comp_m],"area_lote_m2":area_lote,
       "quadras":itens,"quantitativo":quant,
       "selo":{"rt":"","assinatura_rt":"","prefeitura":"NAO APROVADO",
               "natureza":"ferramenta; veredito RT/federacao"},
       "sinapi":"por estado; preco fora do modulo, selecao registrada",
       "fora_escopo":["arquibancada estrutural","vestiario","luminotecnico lux",
                      "gramado natural especificacao agronomica"]}
    if osm_lazer is not None:
        r["contexto_osm_lazer"]=contexto_osm_lazer(osm_lazer)
    r["hash"]=_hash({k:v for k,v in r.items() if k!="hash"})
    return r

def contexto_osm_lazer(importacao):
    """Contexto OSM leisure=pitch/stadium/sports_centre/park ja classificado
    pelas camadas OSM E2 (ODbL). Exige atribuicao/licenca no payload."""
    if not isinstance(importacao,dict): raise Recusa("OSM_LAZER_INVALIDO")
    if "odbl" not in str(importacao.get("licenca","")).lower():
        raise Recusa("OSM_SEM_LICENCA_ODBL_DECLARADA")
    if "openstreetmap" not in str(importacao.get("atribuicao","")).lower():
        raise Recusa("OSM_SEM_ATRIBUICAO")
    itens=[i for i in importacao.get("itens",[])
           if i.get("camada") in ("lazer_esporte","praia","gramado_campo")]
    return {"total_contexto":len(itens),
            "por_camada":{c:sum(1 for i in itens if i["camada"]==c)
                          for c in sorted({i["camada"] for i in itens})},
            "itens":[{"id":i.get("id"),"camada":i["camada"],
                      "modulo":i.get("modulo_aurion"),
                      "confianca":i.get("confianca")} for i in itens],
            "licenca":"ODbL","atribuicao":importacao["atribuicao"],
            "nota":"contexto existente OSM nao e levantamento; conferir campo"}

def prova_ensaio():
    prem={"altura_alambrado_m":4.0,"espacamento_postes_m":3.0,"portoes":2,
      "alambrado_fonte":"premissa ensaio declarada","alambrado_data":"2026-12-27",
      "chuva_mm_h":120.0,"coef_escoamento":0.85,
      "drenagem_fonte":"IDF ensaio declarado RT confirma","drenagem_data":"2026-12-27",
      "largura_rota_acessivel_m":1.5,"acess_fonte":"premissa ensaio NBR9050 numero",
      "acess_data":"2026-12-27","vagas_total":20,"pct_vagas_pcd":5.0,
      "postes_iluminacao":6,"altura_poste_m":9.0,
      "iluminacao_fonte":"premissa ensaio declarada","iluminacao_data":"2026-12-27"}
    quadras=[Quadra("Q1","futsal",x=2,y=2,superficie="piso poliesportivo ensaio",
                    superficie_fonte="premissa ensaio",superficie_data="2026-12-27",
                    orientacao_graus=0.0,norte_referencia="verdadeiro"),
             Quadra("Q2","volei_praia",x=48,y=2,superficie="areia ensaio",
                    superficie_fonte="premissa ensaio",superficie_data="2026-12-27",
                    orientacao_graus=0.0,norte_referencia="verdadeiro")]
    osm={"licenca":"ODbL","atribuicao":"(c) OpenStreetMap contributors",
         "itens":[{"id":"way/1","camada":"lazer_esporte","modulo_aurion":"Stadium/Flora","confianca":0.9},
                  {"id":"way/2","camada":"praia","modulo_aurion":"Naiade/Stadium","confianca":0.95},
                  {"id":"way/3","camada":"predio","modulo_aurion":"Vesta/Topos","confianca":0.95}]}
    return complexo(quadras,72.0,30.0,prem,osm_lazer=osm)

if __name__=="__main__":
    print(json.dumps(prova_ensaio(),ensure_ascii=False,indent=2))
