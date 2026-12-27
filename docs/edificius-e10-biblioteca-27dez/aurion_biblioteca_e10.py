"""E10 Biblioteca de objetos externos propria Aurion.

Familias parametrica proprias (codigo/biblioteca Aurion, inspiracao de fluxo
Edificius/ACCA em engenharia reversa limpa, nada copiado). Cada familia:
parametros com faixa declarada (fora da faixa recusa, sem clamp), fonte/data/
licenca obrigatorias, proxy leve para viewport e modelo detalhado para render
(LOD), dados para modulos (Flora/Jupiter/Saturno/manutenção). Preco fora da
biblioteca: SINAPI sempre por estado no orcamento. RT vazio.
"""
from __future__ import annotations
import hashlib, json, math
from dataclasses import dataclass, field

class Recusa(ValueError): pass

@dataclass
class Familia:
    codigo: str; nome: str; modulo: str
    parametros: dict          # nome -> (min, max, padrao, unidade)
    materiais: list
    proxy_forma: str          # caixa|cilindro|esfera|cruz
    proxy_tris: int; render_tris: int
    fonte: str; data: str; licenca: str
    dados: dict = field(default_factory=dict)  # ex.: potencia_w, permeavel

    def validar(self):
        if not (self.fonte and self.data and self.licenca):
            raise Recusa(f"FAMILIA_SEM_FONTE_DATA_LICENCA:{self.codigo}")
        if self.proxy_tris >= self.render_tris:
            raise Recusa(f"PROXY_NAO_LEVE:{self.codigo}")
        for nome,(lo,hi,pad,un) in self.parametros.items():
            if not (lo <= pad <= hi) or lo >= hi:
                raise Recusa(f"PARAMETRO_INVALIDO:{self.codigo}:{nome}")
        return True

    def instanciar(self, guid, **kw):
        self.validar()
        vals = {}
        for nome,(lo,hi,pad,un) in self.parametros.items():
            v = kw.pop(nome, pad)
            if not (lo <= v <= hi):
                raise Recusa(f"FORA_DA_FAIXA_SEM_CLAMP:{self.codigo}:{nome}={v} fora [{lo},{hi}] {un}")
            vals[nome] = v
        if kw: raise Recusa(f"PARAMETRO_DESCONHECIDO:{self.codigo}:{sorted(kw)}")
        return {"guid": guid, "familia": self.codigo, "modulo": self.modulo,
                "parametros": vals, "materiais": list(self.materiais),
                "proxy": {"forma": self.proxy_forma, "tris": self.proxy_tris},
                "render": {"tris": self.render_tris, "lod": "detalhado"},
                "dados": dict(self.dados), "licenca": self.licenca}

_FONTE = "biblioteca propria Aurion, modelagem parametrica original"
_DATA = "2026-12-27"; _LIC = "proprietaria Aurion (familia original, sem asset de terceiro)"

def _f(codigo, nome, modulo, params, materiais, forma, ptris, rtris, dados=None):
    return Familia(codigo, nome, modulo, params, materiais, forma, ptris, rtris,
                   _FONTE, _DATA, _LIC, dados or {})

BIBLIOTECA = {f.codigo: f for f in [
 _f("EXT-ARV-01","Arvore copa esferica","Flora",
    {"altura_m":(2,15,6,"m"),"copa_m":(1,10,4,"m"),"tronco_m":(0.1,0.8,0.3,"m")},
    ["tronco","folhagem"],"cruz",24,48000,{"sombra":True}),
 _f("EXT-ARB-01","Arbusto","Flora",
    {"altura_m":(0.3,2.5,0.8,"m"),"diametro_m":(0.3,3,1,"m")},
    ["folhagem"],"esfera",80,9000,{"sombra":True}),
 _f("EXT-PED-01","Pedra decorativa","Flora/Naiade",
    {"diametro_m":(0.2,2.5,0.8,"m"),"achatamento":(0.3,1,0.7,"-")},
    ["pedra natural premissa"],"esfera",80,6000),
 _f("EXT-BAN-01","Banco exterior","Flora",
    {"comprimento_m":(1.2,3,1.8,"m"),"profundidade_m":(0.4,0.8,0.55,"m")},
    ["madeira premissa","aco premissa"],"caixa",60,8500),
 _f("EXT-LUM-01","Luminaria poste","Jupiter",
    {"altura_m":(2.5,9,4.5,"m"),"potencia_w":(10,200,60,"W")},
    ["aco premissa","led premissa"],"cilindro",96,5200,{"circuito":"iluminacao_externa"}),
 _f("EXT-PER-01","Pergolado modulo","Flora",
    {"largura_m":(2,8,4,"m"),"comprimento_m":(2,10,6,"m"),"altura_m":(2.2,3.5,2.6,"m")},
    ["madeira premissa"],"caixa",180,22000),
 _f("EXT-DEC-01","Deck modulo","Flora",
    {"largura_m":(1,10,4,"m"),"comprimento_m":(1,12,6,"m")},
    ["madeira premissa"],"caixa",48,30000),
 _f("EXT-GUA-01","Guarda-corpo trecho","Vesta",
    {"comprimento_m":(0.5,20,3,"m"),"altura_m":(0.9,1.3,1.1,"m")},
    ["aco premissa","vidro premissa"],"caixa",72,14000),
 _f("EXT-LIX-01","Lixeira exterior","Flora",
    {"capacidade_l":(20,240,80,"L")},["aco premissa"],"cilindro",64,4200),
 _f("EXT-BIC-01","Bicicletario modulo","Topos",
    {"vagas":(2,20,6,"un")},["aco premissa"],"caixa",96,6800),
 _f("EXT-CER-01","Cerca/alambrado trecho","Stadium",
    {"comprimento_m":(1,50,10,"m"),"altura_m":(1,4,2,"m")},
    ["tela premissa","poste premissa"],"caixa",60,18000),
 _f("EXT-FON-01","Fonte/cascata modulo","Naiade",
    {"largura_m":(0.6,6,2,"m"),"altura_m":(0.4,3,1.2,"m"),"vazao_l_s":(0.2,10,1.5,"L/s")},
    ["pedra premissa"],"caixa",120,26000),
 _f("EXT-ESP-01","Espreguicadeira","Naiade",
    {"comprimento_m":(1.6,2.2,1.9,"m")},["tecido premissa","aluminio premissa"],"caixa",84,7500),
 _f("EXT-SOL-01","Guarda-sol","Naiade",
    {"diametro_m":(1.8,4,2.7,"m"),"altura_m":(1.8,3,2.4,"m")},
    ["tecido premissa"],"cilindro",96,9800),
 _f("EXT-BRI-01","Brinquedo playground modulo","Stadium",
    {"largura_m":(2,12,5,"m"),"comprimento_m":(2,15,7,"m")},
    ["aco premissa","plastico premissa"],"caixa",240,42000),
]}

def catalogo():
    return [{"codigo":f.codigo,"nome":f.nome,"modulo":f.modulo,
             "parametros":{k:{"min":v[0],"max":v[1],"padrao":v[2],"unidade":v[3]}
                           for k,v in f.parametros.items()},
             "materiais":f.materiais,"proxy_tris":f.proxy_tris,
             "render_tris":f.render_tris,"fonte":f.fonte,"data":f.data,
             "licenca":f.licenca} for f in BIBLIOTECA.values()]

def cena(instancias):
    """Instancias agrupadas por familia: viewport usa proxy+instancing
    (1 draw call por familia), render usa modelo detalhado."""
    if not instancias: raise Recusa("CENA_VAZIA")
    guids = [i["guid"] for i in instancias]
    if len(set(guids)) != len(guids): raise Recusa("GUID_DUPLICADO")
    familias = sorted({i["familia"] for i in instancias})
    proxy_tris = sum(i["proxy"]["tris"] for i in instancias)
    render_tris = sum(i["render"]["tris"] for i in instancias)
    resumo = {"instancias":len(instancias),"familias":len(familias),
              "viewport":{"draw_calls_instancing":len(familias),"tris_proxy":proxy_tris},
              "render":{"tris_detalhado":render_tris},
              "reducao_viewport_pct":round(100*(1-proxy_tris/render_tris),2),
              "rt":"","prefeitura":"NAO_APROVADO",
              "preco":"fora da biblioteca; SINAPI por estado no orcamento"}
    resumo["hash"] = hashlib.sha256(json.dumps(
        {"i":instancias,"r":resumo},sort_keys=True).encode()).hexdigest()
    return resumo

def prova_ensaio():
    inst, n = [], 0
    plano = [("EXT-ARV-01",12,{}),("EXT-ARB-01",36,{}),("EXT-PED-01",34,{}),
             ("EXT-BAN-01",8,{}),("EXT-LUM-01",10,{"potencia_w":60}),
             ("EXT-PER-01",2,{}),("EXT-DEC-01",1,{}),("EXT-GUA-01",6,{}),
             ("EXT-LIX-01",6,{}),("EXT-BIC-01",2,{}),("EXT-CER-01",4,{}),
             ("EXT-FON-01",1,{}),("EXT-ESP-01",12,{}),("EXT-SOL-01",6,{}),
             ("EXT-BRI-01",1,{})]
    for codigo,qtd,kw in plano:
        for _ in range(qtd):
            n += 1; inst.append(BIBLIOTECA[codigo].instanciar(f"EXT-{n:04d}",**kw))
    r = cena(inst); r["ensaio_declarado"] = True
    r["potencia_iluminacao_w"] = sum(i["parametros"].get("potencia_w",0) for i in inst)
    return r

if __name__ == "__main__":
    print(json.dumps(prova_ensaio(),indent=1,ensure_ascii=False))
