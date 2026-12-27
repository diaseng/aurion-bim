"""Aurion conceito rapido, venda visual e web.
Inspiracao de fluxo SketchUp/VizTerra/Arcadium, engenharia reversa
limpa, codigo proprio, nada copiado. Atras da tela congelada.
RT vazio, prefeitura NAO APROVADO, SINAPI por estado fora daqui.
Conceito nao e projeto executivo nem proposta sem consentimento."""
import hashlib, json, math

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()

def _area(poly):
    return abs(sum(x1*y2-x2*y1 for (x1,y1),(x2,y2)
                   in zip(poly, poly[1:]+poly[:1])))/2

# --- Candidato 1: SketchUp -> conceito rapido (push/pull, cenas, componentes)
def push_pull(poly, altura, nome="massa"):
    """Extrusao de contorno: volume, area, faces proxy/render."""
    if len(poly) < 3: raise ValueError("CONTORNO_MINIMO_3_PONTOS")
    if altura == 0: raise ValueError("ALTURA_ZERO_RECUSADA")
    a = _area(poly)
    if a <= 0: raise ValueError("CONTORNO_AREA_ZERO")
    per = sum(math.dist(p, q) for p, q in zip(poly, poly[1:]+poly[:1]))
    return {"nome": nome, "area_m2": round(a, 4), "altura_m": altura,
            "volume_m3": round(a*abs(altura), 4),
            "area_lateral_m2": round(per*abs(altura), 4),
            "sentido": "sobe" if altura > 0 else "escava",
            "tris_proxy": 2*len(poly), "tris_render": 240*len(poly),
            "conceito": True, "executivo": False}

def cena(nome, camera, alvo, estilo="grafite_aco_ambar"):
    if estilo not in ("grafite_aco_ambar", "linha_limpa", "sombra_suave"):
        raise ValueError("ESTILO_NAO_DECLARADO")
    d = math.dist(camera, alvo)
    if d <= 0: raise ValueError("CAMERA_NO_ALVO")
    return {"nome": nome, "camera": camera, "alvo": alvo,
            "distancia_m": round(d, 3), "estilo": estilo,
            "norte_referencia": "declarar_no_projeto"}

def componente(nome, posicoes, fonte=None, data=None, licenca=None):
    """Componente repetido: biblioteca propria exige fonte/data/licenca."""
    if not (fonte and data and licenca):
        raise ValueError("COMPONENTE_SEM_FONTE_DATA_LICENCA")
    if not posicoes: raise ValueError("COMPONENTE_SEM_POSICAO")
    return {"nome": nome, "instancias": len(posicoes),
            "draw_calls": 1, "fonte": fonte, "data": data,
            "licenca": licenca}

# --- Candidato 2: VizTerra -> venda visual (antes/depois, pacote consentido)
def antes_depois(antes, depois):
    """Compara quantitativos declarados; nao promete valorizacao."""
    chaves = set(antes) | set(depois)
    linhas = {}
    for k in sorted(chaves):
        a, d = antes.get(k), depois.get(k)
        linhas[k] = {"antes": a, "depois": d,
                     "delta": None if a is None or d is None
                     else round(d-a, 4)}
    return {"linhas": linhas, "promessa_valorizacao": False,
            "rotulo": "conceito_visual_ensaio_declarado"}

def pacote_venda(itens, consentimento=False, finalidade=None):
    """Pacote de apresentacao so com consentimento e finalidade."""
    if not consentimento or not finalidade:
        raise ValueError("VENDA_SEM_CONSENTIMENTO_FINALIDADE")
    if not itens: raise ValueError("PACOTE_VAZIO")
    for i in itens:
        if "preco" in i:
            raise ValueError("PRECO_FORA_DO_PACOTE_SINAPI_POR_ESTADO")
    return {"itens": len(itens), "finalidade": finalidade,
            "hash": _hash(itens), "enviado": False,
            "publicado": False}

# --- Candidato 3: Arcadium -> web rapido (planta 2D, link local)
def planta_web(comodos):
    """Planta conceitual 2D: areas reconciliadas, parede compartilhada."""
    if not comodos: raise ValueError("PLANTA_SEM_COMODO")
    total = 0.0; linhas = []
    for c in comodos:
        if c["largura"] <= 0 or c["comprimento"] <= 0:
            raise ValueError("COMODO_DIMENSAO_INVALIDA")
        a = c["largura"]*c["comprimento"]; total += a
        linhas.append({"nome": c["nome"], "area_m2": round(a, 4)})
    return {"comodos": linhas, "area_total_m2": round(total, 4),
            "conceito": True, "executivo": False}

def link_local(planta):
    """Identificador local por hash; nao publica nem envia nada."""
    return {"id_local": _hash(planta)[:16], "publicado": False,
            "requer_consentimento_para_compartilhar": True}

def prova():
    massa = push_pull([(0,0),(10,0),(10,8),(0,8)], 3.0, "bloco_conceito")
    escava = push_pull([(0,0),(6,0),(6,4),(0,4)], -1.5, "lago_conceito")
    cenas = [cena("frente", (20,-15,6), (5,4,1.5)),
             cena("aerea", (5,4,40), (5,4,0), "sombra_suave")]
    arvores = componente("arvore_propria",
                         [(i*2.0, 12.0) for i in range(12)],
                         "biblioteca_aurion", "2026-12-27", "propria")
    ad = antes_depois({"gramado_m2": 180, "deck_m2": 0, "lago_m2": 0},
                      {"gramado_m2": 96, "deck_m2": 24, "lago_m2": 72.5})
    pacote = pacote_venda([massa, ad], True, "apresentacao_early_adopter")
    planta = planta_web([{"nome":"sala","largura":5,"comprimento":4},
                         {"nome":"cozinha","largura":3.5,"comprimento":3},
                         {"nome":"quarto","largura":3,"comprimento":3.5}])
    out = {"massa": massa, "escavacao": escava, "cenas": cenas,
           "componente": arvores, "antes_depois": ad,
           "pacote": pacote, "planta": planta,
           "link": link_local(planta),
           "rt": "vazio", "prefeitura": "NAO_APROVADO"}
    out["hash"] = _hash(out)
    return out

if __name__ == "__main__":
    print(json.dumps(prova(), indent=1, ensure_ascii=False))
