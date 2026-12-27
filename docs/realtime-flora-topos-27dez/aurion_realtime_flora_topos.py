"""Flora/Topos/Naiade - fluxo Realtime Landscaping Architect adaptado em
engenharia reversa limpa (fontes publicas Idea Spectrum, 27/12/2026).
Inspiracao: importacao de elevacao CSV/planilha, ferramenta de curvas de
nivel abertas/fechadas como entrada, crescimento de plantas no tempo,
legenda/etiqueta de plantas e lista de materiais reconciliada.
Nada copiado de tela/texto/dataset/biblioteca. Premissa sem fonte/data =
recusa nomeada. Preco fora do modulo: SINAPI sempre por estado no Saturno.
RT vazio, prefeitura NAO APROVADO. Interface congelada: atras da tela."""
import csv, hashlib, io, json, math

class Recusa(Exception):
    pass

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise Recusa(f"{nome}_SEM_PREMISSA_FONTE_DATA")
    return p

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

# --- Importacao de elevacao (CSV/planilha x,y,z) ---------------------------
def importar_elevacao_csv(texto, fonte=None, data=None, unidade="m"):
    """Importa pontos de elevacao de CSV (cabecalho x,y,z ou leste,norte,cota).
    Linha invalida vai para quarentena nomeada, nunca vira ponto."""
    if not fonte or not data:
        raise Recusa("ELEVACAO_SEM_FONTE_DATA")
    if unidade != "m":
        raise Recusa("ELEVACAO_UNIDADE_NAO_SUPORTADA_SEM_CONVERSAO_DECLARADA")
    leitor = csv.DictReader(io.StringIO(texto.strip()))
    if not leitor.fieldnames:
        raise Recusa("ELEVACAO_CSV_SEM_CABECALHO")
    cols = {c.strip().lower(): c for c in leitor.fieldnames}
    cx = cols.get("x") or cols.get("leste") or cols.get("east")
    cy = cols.get("y") or cols.get("norte") or cols.get("north")
    cz = cols.get("z") or cols.get("cota") or cols.get("elevacao") or cols.get("elevation")
    if not (cx and cy and cz):
        raise Recusa("ELEVACAO_CSV_COLUNAS_XYZ_AUSENTES")
    pontos, quarentena = [], []
    vistos = set()
    for i, linha in enumerate(leitor, start=2):
        try:
            x = float(str(linha[cx]).replace(",", ".")); y = float(str(linha[cy]).replace(",", "."))
            z = float(str(linha[cz]).replace(",", "."))
        except (TypeError, ValueError):
            quarentena.append({"linha": i, "motivo": "NUMERO_INVALIDO"}); continue
        chave = (round(x, 6), round(y, 6))
        if chave in vistos:
            quarentena.append({"linha": i, "motivo": "PONTO_DUPLICADO"}); continue
        vistos.add(chave); pontos.append((x, y, z))
    if len(pontos) < 4:
        raise Recusa("ELEVACAO_PONTOS_INSUFICIENTES_MIN_4")
    zs = [p[2] for p in pontos]
    return {"pontos": pontos, "quarentena": quarentena, "fonte": fonte, "data": data,
            "unidade": unidade, "n_pontos": len(pontos),
            "cota_min_m": round(min(zs), 4), "cota_max_m": round(max(zs), 4),
            "desnivel_m": round(max(zs) - min(zs), 4),
            "hash": _hash({"pontos": pontos, "fonte": fonte, "data": data})}

def _idw(pt, pontos):
    num = den = 0.0
    for x, y, z in pontos:
        d2 = (pt[0] - x) ** 2 + (pt[1] - y) ** 2
        if d2 < 1e-12:
            return z
        w = 1.0 / d2; num += w * z; den += w
    return num / den

def grade_terreno(pontos, passo=1.0):
    if passo <= 0:
        raise Recusa("PASSO_INVALIDO")
    xs = [p[0] for p in pontos]; ys = [p[1] for p in pontos]
    nx = int(round((max(xs) - min(xs)) / passo)) + 1
    ny = int(round((max(ys) - min(ys)) / passo)) + 1
    grade = [[_idw((min(xs) + i * passo, min(ys) + j * passo), pontos)
              for i in range(nx)] for j in range(ny)]
    return {"grade": grade, "x0": min(xs), "y0": min(ys), "passo_m": passo,
            "nx": nx, "ny": ny}

# --- Curvas de nivel (marching squares) ------------------------------------
def curvas_nivel(grade_info, equidistancia=0.5):
    """Segmentos de curva por cota via marching squares sobre a grade IDW."""
    if equidistancia <= 0:
        raise Recusa("EQUIDISTANCIA_INVALIDA")
    g = grade_info["grade"]; passo = grade_info["passo_m"]
    x0, y0 = grade_info["x0"], grade_info["y0"]
    zmin = min(min(l) for l in g); zmax = max(max(l) for l in g)
    cotas = []
    c = math.ceil(zmin / equidistancia) * equidistancia
    while c <= zmax + 1e-9:
        cotas.append(round(c, 6)); c += equidistancia
    por_cota = []
    for cota in cotas:
        segmentos = []
        for j in range(len(g) - 1):
            for i in range(len(g[0]) - 1):
                cantos = [(x0 + i * passo, y0 + j * passo, g[j][i]),
                          (x0 + (i + 1) * passo, y0 + j * passo, g[j][i + 1]),
                          (x0 + (i + 1) * passo, y0 + (j + 1) * passo, g[j + 1][i + 1]),
                          (x0 + i * passo, y0 + (j + 1) * passo, g[j + 1][i])]
                cruz = []
                for a, b in zip(cantos, cantos[1:] + cantos[:1]):
                    if (a[2] - cota) * (b[2] - cota) < 0:
                        t = (cota - a[2]) / (b[2] - a[2])
                        cruz.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
                for k in range(0, len(cruz) - 1, 2):
                    segmentos.append([cruz[k], cruz[k + 1]])
        comp = sum(math.dist(s[0], s[1]) for s in segmentos)
        por_cota.append({"cota_m": cota, "segmentos": len(segmentos),
                         "comprimento_m": round(comp, 4)})
    return {"equidistancia_m": equidistancia, "cotas": por_cota,
            "total_segmentos": sum(c["segmentos"] for c in por_cota)}

def contorno_como_entrada(polilinha, cota, fechada=False, passo_amostra=1.0):
    """Ferramenta de curva como ENTRADA: polilinha desenhada numa cota vira
    pontos de controle do terreno (aberta ou fechada)."""
    if len(polilinha) < 2:
        raise Recusa("CONTORNO_ENTRADA_PONTOS_INSUFICIENTES")
    if passo_amostra <= 0:
        raise Recusa("PASSO_INVALIDO")
    pts = list(polilinha) + ([polilinha[0]] if fechada else [])
    amostras = []
    for a, b in zip(pts, pts[1:]):
        comp = math.dist(a, b)
        n = max(1, int(comp / passo_amostra))
        for k in range(n):
            t = k / n
            amostras.append((round(a[0] + t * (b[0] - a[0]), 4),
                             round(a[1] + t * (b[1] - a[1]), 4), cota))
    amostras.append((pts[-1][0], pts[-1][1], cota))
    return {"cota_m": cota, "fechada": fechada, "amostras": amostras,
            "n_amostras": len(amostras)}

# --- Crescimento de plantas no tempo (premissa declarada) ------------------
def crescimento_planta(especie, anos, premissa):
    """Projecao altura/copa por curva logistica simples com parametros da
    premissa (altura_max_m, copa_max_m, k_ano, altura_inicial_m).
    Sem premissa fonte/data: recusa. E projecao declarada, nao promessa."""
    _premissa(premissa, "CRESCIMENTO")
    for campo in ("altura_max_m", "copa_max_m", "k_ano"):
        if not premissa.get(campo) or premissa[campo] <= 0:
            raise Recusa(f"CRESCIMENTO_PREMISSA_SEM_{campo.upper()}")
    h0 = premissa.get("altura_inicial_m", 0.0)
    if h0 < 0 or h0 >= premissa["altura_max_m"]:
        raise Recusa("CRESCIMENTO_ALTURA_INICIAL_INVALIDA")
    serie = []
    for ano in anos:
        if ano < 0:
            raise Recusa("CRESCIMENTO_ANO_NEGATIVO")
        f = 1 - math.exp(-premissa["k_ano"] * ano)
        serie.append({"ano": ano,
                      "altura_m": round(h0 + (premissa["altura_max_m"] - h0) * f, 4),
                      "copa_m": round(premissa["copa_max_m"] * f, 4)})
    return {"especie": especie, "serie": serie,
            "premissa": {"fonte": premissa["fonte"], "data": premissa["data"]},
            "natureza": "projecao_premissa_declarada_nao_promessa"}

def sombra_copa_futura(plantas, ano, premissas_por_especie):
    """Area de copa projetada no ano dado (circulo por planta, sem uniao
    geometrica fina: soma declarada, sobreposicao nomeada como limite)."""
    total = 0.0; detalhe = []
    for p in plantas:
        prem = premissas_por_especie.get(p["especie"])
        if not prem:
            raise Recusa(f"CRESCIMENTO_SEM_PREMISSA_{p['especie']}")
        c = crescimento_planta(p["especie"], [ano], prem)["serie"][0]
        area = math.pi * (c["copa_m"] / 2) ** 2 * p["quantidade"]
        total += area
        detalhe.append({"especie": p["especie"], "quantidade": p["quantidade"],
                        "copa_m": c["copa_m"], "area_copa_m2": round(area, 4)})
    return {"ano": ano, "area_copa_total_m2": round(total, 4), "detalhe": detalhe,
            "limite": "soma_sem_uniao_sobreposicao_nao_descontada"}

# --- Legenda/etiquetas e lista de materiais --------------------------------
def legenda_plantas(plantas):
    """Legenda automatica: chave, nome comum/botanico, quantidade, recipiente.
    Especie sem fonte/data de catalogo = quarentena, fora da legenda."""
    legenda, quarentena = [], []
    for i, p in enumerate(sorted(plantas, key=lambda p: p["especie"])):
        if not p.get("fonte") or not p.get("data"):
            quarentena.append({"especie": p["especie"], "motivo": "CATALOGO_SEM_FONTE_DATA"})
            continue
        if p.get("quantidade", 0) <= 0:
            quarentena.append({"especie": p["especie"], "motivo": "QUANTIDADE_INVALIDA"})
            continue
        legenda.append({"chave": f"P{len(legenda)+1:02d}", "especie": p["especie"],
                        "nome_botanico": p.get("nome_botanico") or "ausencia_declarada",
                        "quantidade": p["quantidade"],
                        "recipiente": p.get("recipiente") or "ausencia_declarada"})
    return {"legenda": legenda, "quarentena": quarentena,
            "total_plantas": sum(l["quantidade"] for l in legenda),
            "hash": _hash(legenda)}

def lista_materiais(itens):
    """Lista reconciliada: soma por item+unidade, hash deterministico.
    Preco fora: SINAPI por estado no Saturno."""
    agg = {}
    for it in itens:
        if it.get("quantidade", 0) < 0:
            raise Recusa("MATERIAL_QUANTIDADE_NEGATIVA")
        chave = (it["item"], it["unidade"])
        agg[chave] = agg.get(chave, 0.0) + it["quantidade"]
    linhas = [{"item": k[0], "unidade": k[1], "quantidade": round(v, 4)}
              for k, v in sorted(agg.items())]
    return {"linhas": linhas, "n_linhas": len(linhas), "hash": _hash(linhas),
            "preco": "fora_do_modulo_sinapi_por_estado_saturno"}
