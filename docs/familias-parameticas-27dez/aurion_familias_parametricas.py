"""Famílias BIM paramétricas Aurion — proxy viewport + modelo render, mesmo GUID.
Biblioteca própria, sem copiar concorrente. Interface congelada: atrás da tela.
Proxy nunca apaga dado; quantização só na cópia de exibição, erro declarado.
"""
import hashlib, json, uuid

MODULOS = ["Vesta","Vulcano","Jupiter","Netuno","MEP","Flora","Naiade","Apolo",
 "Topos","Stadium","Saturno","Mercurio","Minerva","Vias","Hardscape","Irrigacao","Documentacao"]

# familia: (modulo, params, tris_proxy, tris_render, instanciavel)
CATALOGO = [
 ("parede-alvenaria-paginada","Vesta",{"espessura_m":0.14,"bloco":"14x19x39","pe_direito_m":2.8},12,4800,True),
 ("porta-madeira","Vesta",{"largura_m":0.8,"altura_m":2.1,"folha":"sólida"},24,3200,True),
 ("janela-aluminio","Vesta",{"largura_m":1.5,"altura_m":1.2,"vidro_mm":6},36,5400,True),
 ("pilar-concreto","Vulcano",{"secao_m":[0.2,0.4],"fck_mpa":"premissa RT"},12,900,True),
 ("viga-concreto","Vulcano",{"secao_m":[0.2,0.4]},12,900,True),
 ("laje-macica","Vulcano",{"espessura_m":0.12},12,2400,False),
 ("sapata","Vulcano",{"apoio_m":2.0,"sondagem":"laudo RT"},24,1800,True),
 ("quadro-distribuicao","Jupiter",{"circuitos":24,"fases":3},24,2600,True),
 ("ponto-luz-tomada","Jupiter",{"kit_ambiente":True},8,640,True),
 ("placa-fotovoltaica","Apolo",{"kwp":0.55,"azimute":"norte verdadeiro"},12,1500,True),
 ("vaso-sanitario","Netuno",{"descarga_l":6},48,8900,True),
 ("caixa-agua","Netuno",{"volume_l":1500},36,2100,True),
 ("hidrante","MEP",{"mangueira_m":30},36,3400,True),
 ("arvore-flora","Flora",{"copa_m":3.0,"especie":"catálogo fonte/data"},64,48000,True),
 ("canteiro","Flora",{"borda":True,"mulch_m":0.05},24,3600,False),
 ("pedra-decorativa","Flora",{"diametro_m":0.6,"seed":42},80,12000,True),
 ("deck-madeira","Hardscape",{"tabua_m":0.14,"junta_m":0.005},24,9800,False),
 ("pergolado","Hardscape",{"espacamento_viga_m":0.5,"altura_m":2.6},48,7600,False),
 ("espelho-agua","Naiade",{"borda_praia":True,"prof_max_m":1.8},96,22000,False),
 ("quadra-futsal","Stadium",{"dim_m":[40,20],"alambrado_m":4},48,15000,False),
 ("via-pavimentada","Vias",{"secao_m":12.0,"camadas":3},24,8400,False),
 ("aspersor","Irrigacao",{"vazao_lh":120,"pressao_kpa":"premissa"},16,1200,True),
 ("terreno-curvas","Topos",{"curva_m":0.5,"fonte":"levantamento/OSM ODbL"},0,0,False),
 ("cozinha-planejada","Vesta",{"modulo_m":0.6,"mdf_mm":18,"fita_borda":True},96,26000,True),
 ("painel-lsf","Vulcano",{"montante_mm":90,"espacamento_m":0.6},48,11200,True),
]

TECNICAS_VIEWPORT = ["proxy leve","instancing","draw-call batching","LOD por distância",
 "frustum culling","occlusion culling","billboard impostor longe","mesh quantization exibição erro declarado",
 "trim sheets","normal map junta","roughness variação"]
TECNICAS_RENDER = ["modelo detalhado mesma GUID","PBR procedural","normal/bump","HDRI próprio/licenciado",
 "luzes práticas Jupiter","sombras suaves","AO","refração Naiade/vidro","SSS Flora","color grade grafite/âmbar"]
PROIBIDO_VIEWPORT = ["DOF","motion blur","bloom forte"]

def guid_familia(nome, params):
    h = hashlib.sha256(json.dumps([nome,params],sort_keys=True,ensure_ascii=False).encode()).hexdigest()
    return str(uuid.UUID(h[:32])), h

def gerar_instancia(nome, quantidade=1, params_override=None):
    fam = next((c for c in CATALOGO if c[0]==nome), None)
    if fam is None: raise ValueError(f"FAMILIA_DESCONHECIDA:{nome}")
    if quantidade < 1: raise ValueError("QUANTIDADE_INVALIDA")
    _,modulo,params,tp,tr,inst = fam
    p = dict(params); p.update(params_override or {})
    guid,h = guid_familia(nome,p)
    # draw calls: instanciável = 1 por família; senão 1 por instância
    dc = 1 if inst else quantidade
    return {"familia":nome,"modulo":modulo,"guid":guid,"hash":h,"params":p,
      "quantidade":quantidade,"instanciavel":inst,
      "proxy":{"tris_total":tp*quantidade,"draw_calls":dc,"lod":["perto proxy","longe billboard"]},
      "render":{"tris_total":tr*quantidade,"mesma_guid":True,"mesmo_hash":h},
      "dados_todos_modulos":{m:{"guid":guid,"params":p} for m in MODULOS},
      "sinapi":{"uf":"do projeto","preco":"fora da família, Saturno por estado"},
      "rt":{"selo":"vazio","veredito":"RT"}}

def cena_ensaio():
    itens = [gerar_instancia("parede-alvenaria-paginada",1274),
             gerar_instancia("arvore-flora",36), gerar_instancia("pedra-decorativa",34),
             gerar_instancia("placa-fotovoltaica",56), gerar_instancia("ponto-luz-tomada",96),
             gerar_instancia("deck-madeira",1), gerar_instancia("espelho-agua",1),
             gerar_instancia("cozinha-planejada",8)]
    proxy_tris = sum(i["proxy"]["tris_total"] for i in itens)
    render_tris = sum(i["render"]["tris_total"] for i in itens)
    dc = sum(i["proxy"]["draw_calls"] for i in itens)
    sem_inst = sum(i["quantidade"] for i in itens)
    return {"ensaio_declarado":True,"itens":itens,"proxy_tris":proxy_tris,
      "render_tris":render_tris,"draw_calls_proxy":dc,"draw_calls_sem_instancing":sem_inst,
      "reducao_tris_pct":round(100*(1-proxy_tris/render_tris),2),
      "tecnicas_viewport":TECNICAS_VIEWPORT,"tecnicas_render":TECNICAS_RENDER,
      "proibido_viewport":PROIBIDO_VIEWPORT,
      "fps":"não prometido, medir aparelho real","interface":"congelada, atrás da tela"}

if __name__ == "__main__":
    c = cena_ensaio()
    print(json.dumps({k:v for k,v in c.items() if k!="itens"},ensure_ascii=False,indent=1))
    print("familias catalogo:",len(CATALOGO),"modulos:",len(MODULOS))
