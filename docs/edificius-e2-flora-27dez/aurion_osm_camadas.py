"""Camadas OSM terreno/paisagismo — importacao ODbL com atribuicao.
Deteccao/classificacao por tags OSM com fonte/confianca; altura de predio
estimada declarada, nunca levantamento. Integra Topos/Flora/Naiade/
Stadium/vias. Sem atribuicao/licenca = recusa. Google so referencia."""
from dataclasses import dataclass, field
import hashlib, json
class Recusa(Exception): pass

# tag -> (camada, modulo Aurion, confianca base)
REGRAS=[
 (lambda t:t.get("building") not in (None,"no"),"predio","Vesta/Topos",0.95),
 (lambda t:"highway" in t,"rua_via","Topos/vias",0.95),
 (lambda t:t.get("natural")=="water" or "water" in t,"agua_lago","Naiade",0.95),
 (lambda t:t.get("waterway") in ("river","stream","canal"),"rio_corrego","Naiade/Topos",0.9),
 (lambda t:t.get("natural")=="wetland","area_molhada","Naiade/Flora",0.9),
 (lambda t:t.get("natural")=="beach","praia","Naiade/Stadium",0.95),
 (lambda t:t.get("natural") in ("wood","tree_row") or t.get("landuse")=="forest","vegetacao_arborea","Flora",0.9),
 (lambda t:t.get("natural")=="grassland" or t.get("landuse") in ("grass","meadow"),"gramado_campo","Flora",0.85),
 (lambda t:t.get("leisure") in ("park","garden","pitch","stadium","sports_centre"),"lazer_esporte","Stadium/Flora",0.9),
 (lambda t:t.get("landuse") in ("residential","commercial","industrial"),"uso_solo_urbano","Topos",0.8),
]

@dataclass
class ImportacaoOSM:
    fonte: str=""            # ex. OpenStreetMap/Overpass declarado
    data_extracao: str=""
    licenca: str=""          # deve declarar ODbL
    atribuicao: str=""       # "(c) OpenStreetMap contributors"
    bbox: list=field(default_factory=list)
    def validar(self):
        q=[]
        if not self.fonte: q.append("OSM_SEM_FONTE")
        if not self.data_extracao: q.append("OSM_SEM_DATA")
        if "odbl" not in self.licenca.lower(): q.append("OSM_SEM_LICENCA_ODBL_DECLARADA")
        if "openstreetmap" not in self.atribuicao.lower(): q.append("OSM_SEM_ATRIBUICAO")
        if q: raise Recusa("QUARENTENA_"+",".join(q))
        return self

def classificar(feature, imp: ImportacaoOSM):
    imp.validar()
    tags=(feature.get("properties") or {})
    geom=(feature.get("geometry") or {}).get("type","")
    for pred,camada,modulo,conf in REGRAS:
        if pred(tags):
            r={"id":feature.get("id") or tags.get("@id") or "SEM_ID_DECLARADO",
               "camada":camada,"modulo_aurion":modulo,"geometria":geom,
               "tags":tags,"fonte":imp.fonte,"data_extracao":imp.data_extracao,
               "licenca":"ODbL","atribuicao":imp.atribuicao,"confianca":conf}
            if camada=="predio":
                h=tags.get("height"); niveis=tags.get("building:levels")
                if h:
                    r["altura_m"]=float(str(h).replace("m","").strip())
                    r["altura_origem"]="tag_height_osm_declarada"
                elif niveis:
                    # estimativa declarada, nao levantamento
                    r["altura_m"]=round(float(niveis)*3.0,2)
                    r["altura_origem"]="ESTIMADA_niveis_x_3m_nao_levantamento"
                    r["confianca"]=0.5
                else:
                    r["altura_m"]=None
                    r["altura_origem"]="AUSENCIA_DECLARADA_sem_altura_osm"
            return r
    return {"id":feature.get("id") or "SEM_ID_DECLARADO","camada":"nao_classificado",
            "modulo_aurion":"Topos","tags":tags,"fonte":imp.fonte,
            "licenca":"ODbL","atribuicao":imp.atribuicao,"confianca":0.0,
            "ausencia":"TAG_SEM_REGRA_DECLARADA"}

def importar_geojson(geojson, imp: ImportacaoOSM):
    imp.validar()
    feats=geojson.get("features")
    if not isinstance(feats,list) or not feats: raise Recusa("OSM_SEM_FEATURES")
    itens=[classificar(f,imp) for f in feats]
    por={}
    for i in itens: por[i["camada"]]=por.get(i["camada"],0)+1
    r={"total":len(itens),"por_camada":por,"itens":itens,
       "atribuicao":imp.atribuicao,"licenca":"ODbL",
       "aviso":"altura estimada declarada nao e levantamento; conferir em campo/trena"}
    r["hash"]=hashlib.sha256(json.dumps(r,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return r

def prova_osm():
    imp=ImportacaoOSM("OpenStreetMap Overpass ensaio declarado","2026-12-27",
                      "ODbL 1.0","(c) OpenStreetMap contributors",[-45.01,-21.24,-44.99,-21.22])
    gj={"type":"FeatureCollection","features":[
      {"id":"way/1","geometry":{"type":"Polygon"},"properties":{"building":"yes","building:levels":"3"}},
      {"id":"way/2","geometry":{"type":"LineString"},"properties":{"highway":"residential","name":"Rua ensaio"}},
      {"id":"way/3","geometry":{"type":"Polygon"},"properties":{"natural":"water","name":"Lago ensaio"}},
      {"id":"way/4","geometry":{"type":"LineString"},"properties":{"waterway":"river"}},
      {"id":"way/5","geometry":{"type":"Polygon"},"properties":{"natural":"wetland"}},
      {"id":"way/6","geometry":{"type":"Polygon"},"properties":{"natural":"beach"}},
      {"id":"way/7","geometry":{"type":"Polygon"},"properties":{"natural":"wood"}},
      {"id":"way/8","geometry":{"type":"Polygon"},"properties":{"landuse":"grass"}},
      {"id":"way/9","geometry":{"type":"Polygon"},"properties":{"leisure":"pitch","sport":"soccer"}},
      {"id":"way/10","geometry":{"type":"Polygon"},"properties":{"building":"yes"}},
    ]}
    return importar_geojson(gj,imp)

if __name__=="__main__":
    r=prova_osm(); print(json.dumps({k:r[k] for k in ("total","por_camada","atribuicao","hash")},ensure_ascii=False))
