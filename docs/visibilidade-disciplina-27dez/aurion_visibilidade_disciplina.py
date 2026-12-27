"""Visibilidade por disciplina Aurion — ordem dono 27/12/2026 20:21.
Técnicas de projeto tipo AltoQi adaptadas em engenharia reversa limpa:
todos os condutos/elementos com símbolo 2D próprio (prancha) e sólido 3D
proxy/render (viewport). Regra: cada disciplina vê sólidos só os elementos
dela; alvenaria entra como fantasma-guia translúcido; arquitetura 2D é base
sempre presente. Ocultar nunca apaga: clash/quantitativo seguem federados
sobre o modelo completo. Interface congelada: cobertura atrás da tela.
"""
import hashlib, json, uuid

MODULOS = ["Vesta","Vulcano","Jupiter","Netuno","MEP","Flora","Naiade","Apolo",
 "Topos","Stadium","Saturno","Mercurio","Minerva"]
ALPHA_FANTASMA = 0.18          # alvenaria-guia translúcida
ALPHA_BASE_2D = 0.35           # arquitetura 2D de base na prancha alheia

# elemento: (nome, disciplina dona, conduto?, símbolo 2D próprio estilo ABNT,
#            sólido 3D proxy, tris proxy, tris render)
ELEMENTOS = [
 # Vesta arquitetura (base 2D sempre; alvenaria fantasma nas outras)
 ("parede-alvenaria","Vesta",False,"dupla linha hachura bloco","caixa paginada",12,4800),
 ("porta","Vesta",False,"arco abertura folha","folha+batente",24,3200),
 ("janela","Vesta",False,"três linhas peitoril","caixilho+vidro",36,5400),
 ("escada-arquitetura","Vesta",False,"degraus seta subida","lances+patamar",48,7600),
 ("cozinha-planejada","Vesta",False,"módulos cotados","caixas+tampos",96,26000),
 # Vulcano estrutura
 ("pilar","Vulcano",False,"retângulo cheio seção","prisma seção",12,900),
 ("viga","Vulcano",False,"dupla linha tracejada projeção","prisma seção",12,900),
 ("laje","Vulcano",False,"contorno painel seta vão","placa",12,2400),
 ("sapata","Vulcano",False,"quadrado tracejado apoio","bloco escalonado",24,1800),
 ("painel-lsf","Vulcano",False,"montantes cotados","painel montantes",48,11200),
 ("armadura","Vulcano",False,"linha barra bitola","barras dobradas",36,4200),
 # Jupiter elétrica — condutos elétricos só aqui
 ("eletroduto","Jupiter",True,"linha circuito Ø indicado","tubo seção circular",24,1800),
 ("eletrocalha","Jupiter",True,"faixa dupla tampa","calha U+tampa",24,2400),
 ("quadro-distribuicao","Jupiter",False,"retângulo QD circuitos","caixa porta",24,2600),
 ("ponto-luz","Jupiter",False,"círculo ponto teto","luminária proxy",8,640),
 ("tomada","Jupiter",False,"símbolo tomada altura","espelho+caixa",8,480),
 ("interruptor","Jupiter",False,"símbolo interruptor","espelho+caixa",8,320),
 ("spda-descida","Jupiter",True,"linha descida aterramento","barra chata",12,600),
 # Netuno hidráulica — tubos só aqui
 ("tubo-agua-fria","Netuno",True,"linha AF Ø inclinação","tubo circular",24,1800),
 ("tubo-agua-quente","Netuno",True,"linha AQ Ø isolamento","tubo+isolamento",24,2200),
 ("tubo-esgoto","Netuno",True,"linha ESG Ø declividade seta","tubo circular",24,1800),
 ("tubo-pluvial","Netuno",True,"linha AP Ø declividade","tubo circular",24,1800),
 ("vaso-sanitario","Netuno",False,"contorno vaso caixa","louça modelada",48,8900),
 ("caixa-agua","Netuno",False,"círculo reservatório volume","cilindro tampa",36,2100),
 ("ralo-caixa-sifonada","Netuno",False,"quadrado ralo","caixa+grelha",16,900),
 # MEP incêndio/climatização/gás
 ("tubulacao-incendio","MEP",True,"linha INC Ø hidrante","tubo vermelho premissa",24,1800),
 ("hidrante","MEP",False,"símbolo hidrante mangueira","caixa+registro",36,3400),
 ("sprinkler","MEP",True,"círculo bico cobertura","bico+tubo",16,1100),
 ("duto-hvac","MEP",True,"faixa duto seção cotada","duto retangular",24,2600),
 ("tubulacao-gas","MEP",True,"linha GAS Ø válvula","tubo+válvula",24,1800),
 ("rota-fuga","MEP",False,"seta rota saída","faixa piso",12,400),
 # Flora paisagismo
 ("arvore","Flora",False,"círculo copa tronco","copa billboard/proxy",64,48000),
 ("canteiro","Flora",False,"contorno canteiro borda","solo+mulch",24,3600),
 ("pedra-decorativa","Flora",False,"contorno pedra seed","rocha lowpoly",80,12000),
 ("deck","Flora",False,"tábuas sentido paginação","tábuas+barrotes",24,9800),
 ("pergolado","Flora",False,"vigas espaçamento","vigas+pilares",48,7600),
 ("escada-terreno","Flora",False,"degraus patamar","degraus pedra",36,5200),
 # Naiade água
 ("espelho-agua","Naiade",False,"contorno orgânico nível","superfície+batimetria",96,22000),
 ("borda-praia","Naiade",False,"faixa areia perfil","perfil areia",48,8400),
 ("cascata","Naiade",True,"seta queda recirculação","lâmina+pedras",48,9600),
 ("casa-maquinas-piscina","Naiade",False,"retângulo filtro bomba","caixa equipamentos",24,2400),
 # Apolo solar
 ("placa-fotovoltaica","Apolo",False,"retângulo módulo azimute","módulo+estrutura",12,1500),
 ("inversor-solar","Apolo",False,"retângulo INV","caixa inversor",16,900),
 ("cabo-cc-ca-solar","Apolo",True,"linha CC/CA string","cabo seção",12,700),
 # Topos terreno
 ("terreno-curvas","Topos",False,"curvas nível cotas","superfície grade",0,0),
 ("plataforma-terraplenagem","Topos",False,"contorno platô cota","sólido corte/aterro",24,3200),
 ("via-pavimentada","Topos",True,"eixo+faixas seção","pista camadas",24,8400),
 ("rampa-acessivel","Topos",False,"rampa inclinação patamar","lance+corrimão",36,4200),
 ("muro-arrimo","Topos",False,"linha arrimo hachura","muro seção",24,2800),
 # Stadium esporte
 ("quadra","Stadium",False,"marcação modalidade","piso+marcação",48,15000),
 ("alambrado","Stadium",False,"linha tela portões","tela+postes",36,6800),
 ("arquibancada","Stadium",False,"degraus assentos","degraus+bancos",64,18400),
 # Saturno orçamento/planejamento: tabela, geometria fantasma federada
 ("item-orcamento","Saturno",False,"linha planilha ABC","sem sólido tabela",0,0),
 ("tarefa-cronograma","Saturno",False,"barra Gantt curva S","sem sólido tabela",0,0),
 # Mercurio compatibilização: marcadores sólidos, resto fantasma
 ("marcador-clash","Mercurio",False,"nuvem revisão tópico BCF","esfera marcador",32,800),
 # Minerva IA: consulta dados, geometria segue disciplina ativa
 ("sugestao-minerva","Minerva",False,"cartão premissa fonte","ghost âmbar aprovado",24,600),
]
DONO = {e[0]: e[1] for e in ELEMENTOS}
CONDUTOS = [e[0] for e in ELEMENTOS if e[2]]

def guid_elemento(nome, params=None):
    h = hashlib.sha256(json.dumps([nome, params or {}], sort_keys=True,
        ensure_ascii=False).encode()).hexdigest()
    return str(uuid.UUID(h[:32])), h

def estado_visibilidade(modulo, elemento):
    """solido | fantasma | base2d | oculto — nunca apaga do modelo."""
    if modulo not in MODULOS: raise ValueError(f"MODULO_DESCONHECIDO:{modulo}")
    if elemento not in DONO: raise ValueError(f"ELEMENTO_DESCONHECIDO:{elemento}")
    dono = DONO[elemento]
    if dono == modulo: return "solido"
    if elemento == "parede-alvenaria": return "fantasma"      # guia em todas
    if modulo == "Mercurio": return "fantasma"                # federado p/ clash
    if modulo == "Saturno": return "fantasma"                 # quantitativo federado
    if dono == "Vesta": return "base2d"                       # arquitetura base
    return "oculto"

def matriz():
    return {m: {e[0]: estado_visibilidade(m, e[0]) for e in ELEMENTOS}
            for m in MODULOS}

def prancha_2d(modulo):
    """Símbolos 2D da disciplina sólidos + base arquitetura + alvenaria fantasma."""
    itens = []
    for nome, dono, conduto, simbolo, solido, tp, tr in ELEMENTOS:
        est = estado_visibilidade(modulo, nome)
        if est == "oculto": continue
        itens.append({"elemento": nome, "dono": dono, "conduto": conduto,
            "simbolo_2d": simbolo, "estado": est,
            "alpha": 1.0 if est == "solido" else
                     ALPHA_FANTASMA if est == "fantasma" else ALPHA_BASE_2D})
    return {"modulo": modulo, "itens": itens,
            "solidos": [i["elemento"] for i in itens if i["estado"] == "solido"],
            "selo_rt": "vazio", "prefeitura": "NÃO APROVADO"}

def viewport_3d(modulo, instancias=None):
    """Sólidos 3D proxy só da disciplina; fantasma conta tris reduzidos."""
    instancias = instancias or {e[0]: 1 for e in ELEMENTOS}
    solidos, fantasmas, tris, tris_render = [], [], 0, 0
    for nome, dono, conduto, simbolo, solido, tp, tr in ELEMENTOS:
        q = instancias.get(nome, 0)
        if not q: continue
        est = estado_visibilidade(modulo, nome)
        if est == "solido":
            solidos.append(nome); tris += tp * q; tris_render += tr * q
        elif est == "fantasma":
            fantasmas.append(nome); tris += tp * q  # proxy leve translúcido
    return {"modulo": modulo, "solidos_3d": solidos, "fantasmas_3d": fantasmas,
            "proxy_tris": tris, "render_tris_solidos": tris_render,
            "alpha_fantasma": ALPHA_FANTASMA}

def _sobrepoe(a, b):
    return all(a[i] < b[i+3] and b[i] < a[i+3] for i in range(3))

def clash_federado(instancias):
    """Clash sobre modelo COMPLETO, mesmo com elemento oculto na disciplina.
    instancias: [{elemento, guid, aabb:[x0,y0,z0,x1,y1,z1]}]"""
    achados = []
    for i, a in enumerate(instancias):
        for b in instancias[i+1:]:
            if _sobrepoe(a["aabb"], b["aabb"]):
                achados.append({"a": a["elemento"], "b": b["elemento"],
                    "disciplinas": [DONO[a["elemento"]], DONO[b["elemento"]]],
                    "guids": [a["guid"], b["guid"]],
                    "visivel_em": {m: [estado_visibilidade(m, a["elemento"]),
                                       estado_visibilidade(m, b["elemento"])]
                                   for m in MODULOS}})
    return achados

def cena_ensaio():
    """Kitnets 12x25 ensaio declarado: tubo esgoto cruza viga (clash oculto)."""
    def inst(nome, aabb):
        g, h = guid_elemento(nome, {"ensaio": "kitnets-12x25"})
        return {"elemento": nome, "guid": g, "hash": h, "aabb": aabb}
    cena = [inst("parede-alvenaria",[0,0,0,12,0.14,2.8]),
            inst("viga",[0,3,2.4,12,3.2,2.8]),
            inst("tubo-esgoto",[5,0,2.5,5.1,6,2.6]),
            inst("eletroduto",[2,0,2.6,2.05,6,2.65]),
            inst("duto-hvac",[8,0,2.45,8.4,6,2.75]),
            inst("placa-fotovoltaica",[1,1,5.6,2,2.7,5.7]),
            inst("arvore",[10,20,0,13,23,6]),
            inst("espelho-agua",[2,16,0,8,22,0.1])]
    return {"ensaio_declarado": True, "cena": cena,
            "clash": clash_federado(cena),
            "matriz_resumo": {m: {s: sum(1 for e in ELEMENTOS
                if estado_visibilidade(m, e[0]) == s)
                for s in ("solido","fantasma","base2d","oculto")}
                for m in MODULOS},
            "condutos": CONDUTOS, "elementos": len(ELEMENTOS),
            "modulos": MODULOS}
