"""Flora/exterior: deck, pergolado, escada de terreno, pedras decorativas.
Inspiracao de fluxo (DeckBuild, Realtime Landscaping, Edificius) em
engenharia reversa limpa; nada copiado. Premissa sem fonte/data = recusa
nomeada; ausencia declarada, nunca default inventado. RT assina."""
import hashlib, json, math, random

class Recusa(Exception): pass

def _premissa(p, nome):
    if p is None: return None
    if not p.get("fonte") or not p.get("data"):
        raise Recusa(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

def _area(poly):
    return abs(sum(x1*y2-x2*y1 for (x1,y1),(x2,y2) in zip(poly, poly[1:]+poly[:1])))/2

def _perim(poly):
    return sum(math.dist(a,b) for a,b in zip(poly, poly[1:]+poly[:1]))

def deck(contorno, tabua_largura_m, junta_m, comprimento_comercial_m,
         barrote_espacamento_m, perda_pct=None, premissa=None):
    """Tabuas por largura util (tabua+junta); barrotes por espacamento;
    pecas comerciais por comprimento linear total com perda declarada."""
    _premissa(premissa, "deck")
    if min(tabua_largura_m, comprimento_comercial_m, barrote_espacamento_m) <= 0 or junta_m < 0:
        raise Recusa("DECK_DIMENSAO_INVALIDA")
    area, per = _area(contorno), _perim(contorno)
    if area <= 0: raise Recusa("DECK_CONTORNO_DEGENERADO")
    largura_util = tabua_largura_m + junta_m
    linear_tabuas = area / largura_util
    perda = perda_pct or 0.0
    pecas = math.ceil(linear_tabuas * (1 + perda/100) / comprimento_comercial_m)
    # barrotes: comprimento aproximado area/espacamento (premissa geometrica declarada)
    linear_barrotes = area / barrote_espacamento_m
    return {"area_m2": round(area,4), "perimetro_m": round(per,4),
            "linear_tabuas_m": round(linear_tabuas,4), "pecas_comerciais": pecas,
            "perda_pct_declarada": perda, "linear_barrotes_m": round(linear_barrotes,4),
            "premissa": premissa or "AUSENCIA_DECLARADA"}

def pergolado(largura_m, comprimento_m, altura_m, viga_espacamento_m,
              pilar_secao_m=0.15, premissa=None):
    _premissa(premissa, "pergolado")
    if min(largura_m, comprimento_m, altura_m, viga_espacamento_m) <= 0:
        raise Recusa("PERGOLADO_DIMENSAO_INVALIDA")
    vigas = math.floor(comprimento_m / viga_espacamento_m) + 1
    pilares = 4
    return {"area_m2": round(largura_m*comprimento_m,4), "vigas": vigas,
            "madeira_vigas_m": round(vigas*largura_m,4),
            "vigas_longitudinais_m": round(2*comprimento_m,4),
            "pilares": pilares, "madeira_pilares_m": round(pilares*altura_m,4),
            "sombra_pct_premissa": round(min(100.0, 100*0.09/viga_espacamento_m),2) if premissa else None,
            "premissa": premissa or "AUSENCIA_DECLARADA"}

def escada_terreno(desnivel_m, largura_m, espelho_max_m, piso_min_m,
                   patamar_a_cada=None, premissa=None):
    """Degraus por desnivel: n=ceil(desnivel/espelho_max); espelho real
    reconciliado; patamar a cada k degraus se declarado."""
    _premissa(premissa, "escada")
    if desnivel_m <= 0 or largura_m <= 0 or espelho_max_m <= 0 or piso_min_m <= 0:
        raise Recusa("ESCADA_PARAMETRO_INVALIDO")
    n = math.ceil(desnivel_m / espelho_max_m)
    espelho = desnivel_m / n
    patamares = (n - 1) // patamar_a_cada if patamar_a_cada else 0
    desenvolvimento = (n - 1) * piso_min_m + patamares * piso_min_m
    return {"degraus": n, "espelho_real_m": round(espelho,4),
            "piso_m": piso_min_m, "patamares": patamares,
            "desenvolvimento_m": round(desenvolvimento,4),
            "area_projecao_m2": round(desenvolvimento*largura_m,4),
            "blondel_2e_p_m": round(2*espelho + piso_min_m,4),
            "premissa": premissa or "AUSENCIA_DECLARADA"}

def pedras(modo, quantidade=None, area_m2=None, densidade_m2=None,
           caminho_m=None, espacamento_m=None, borda_m=None,
           tamanhos_m=(0.3, 0.6, 1.0), mistura_pct=(50,30,20),
           seed=42, densidade_kg_m3=None, premissa=None):
    """Distribuicao area/caminho/borda lago com seed reproduzivel;
    peso so com densidade premissa fonte/data (esfera equivalente declarada)."""
    _premissa(premissa, "pedras")
    if abs(sum(mistura_pct) - 100) > 1e-9: raise Recusa("PEDRAS_MISTURA_NAO_SOMA_100")
    if len(tamanhos_m) != len(mistura_pct): raise Recusa("PEDRAS_TAMANHOS_MISTURA_DIVERGEM")
    if modo == "area":
        if area_m2 is None or densidade_m2 is None: raise Recusa("PEDRAS_AREA_SEM_DENSIDADE")
        total = round(area_m2 * densidade_m2)
    elif modo in ("caminho", "borda_lago"):
        comp = caminho_m if modo == "caminho" else borda_m
        if comp is None or espacamento_m is None or espacamento_m <= 0:
            raise Recusa("PEDRAS_LINEAR_SEM_ESPACAMENTO")
        total = math.floor(comp / espacamento_m) + 1
    elif modo == "quantidade":
        if not quantidade or quantidade <= 0: raise Recusa("PEDRAS_QUANTIDADE_INVALIDA")
        total = int(quantidade)
    else:
        raise Recusa(f"PEDRAS_MODO_DESCONHECIDO:{modo}")
    quotas_raw = [total*p/100 for p in mistura_pct]
    quotas = [math.floor(q) for q in quotas_raw]
    resto = total - sum(quotas)
    ordem = sorted(range(len(quotas)), key=lambda i: quotas_raw[i]-quotas[i], reverse=True)
    for i in ordem[:resto]: quotas[i] += 1
    rng = random.Random(seed)
    itens = []
    for tam, q in zip(tamanhos_m, quotas):
        for _ in range(q):
            itens.append({"diametro_m": tam, "rotacao_graus": round(rng.uniform(0,360),2),
                          "escala": round(rng.uniform(0.85,1.15),3)})
    rng.shuffle(itens)
    volume = sum(4/3*math.pi*(i["diametro_m"]*i["escala"]/2)**3 for i in itens)
    peso = None
    if densidade_kg_m3 is not None:
        if not premissa: raise Recusa("PEDRAS_PESO_SEM_PREMISSA_DENSIDADE")
        peso = round(volume * densidade_kg_m3,2)
    h = hashlib.sha256(json.dumps(itens, sort_keys=True).encode()).hexdigest()[:16]
    return {"modo": modo, "total": total, "quotas_por_tamanho": quotas,
            "tamanhos_m": list(tamanhos_m), "seed": seed, "hash_arranjo": h,
            "volume_esfera_equivalente_m3": round(volume,4),
            "peso_kg": peso if peso is not None else "AUSENCIA_DECLARADA_SEM_DENSIDADE",
            "integracao": "Naiade borda lago/piscina, hardscape caminho, Topos terreno"}
