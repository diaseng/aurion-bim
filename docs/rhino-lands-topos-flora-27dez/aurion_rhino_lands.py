"""Aurion Topos/Flora — lacunas do fluxo Rhino+Lands Design (engenharia
reversa limpa de fluxo público, nada copiado). Atrás da interface congelada.

Cobertura: superfície suave tipo NURBS (spline de suavização declarada, não
é NURBS exata), importação DEM com fonte/licença obrigatórias, camadas GIS
(GeoJSON) com atribuição, plantio com estação do ano por premissa declarada
e floresta/scatter com seed reproduzível. Premissa sem fonte/data = recusa
nomeada; preço fora do módulo (SINAPI por estado no Saturno)."""
import hashlib, json, math, random

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

# --- DEM: fonte/licença obrigatórias -------------------------------------
def importar_dem(grade, fonte=None, licenca=None, data=None, celula_m=None):
    """grade: lista de linhas de cotas (m). Sem fonte/licença/data/célula,
    recusa nomeada — DEM sem licença não entra (Google Earth/Maps só
    referência, nunca base comercial)."""
    faltas = [n for n, v in [("fonte", fonte), ("licenca", licenca),
                             ("data", data), ("celula_m", celula_m)] if not v]
    if faltas:
        raise ValueError("DEM_SEM_" + "_".join(f.upper() for f in faltas))
    if "google" in str(fonte).lower() and "referencia" not in str(licenca).lower():
        raise ValueError("DEM_GOOGLE_SO_REFERENCIA_NAO_BASE_COMERCIAL")
    linhas = [list(map(float, r)) for r in grade]
    if not linhas or len({len(r) for r in linhas}) != 1:
        raise ValueError("DEM_GRADE_IRREGULAR")
    cotas = [z for r in linhas for z in r]
    return {"grade": linhas, "celula_m": float(celula_m), "fonte": fonte,
            "licenca": licenca, "data": data,
            "z_min": min(cotas), "z_max": max(cotas),
            "desnivel_m": round(max(cotas) - min(cotas), 4),
            "hash": _hash({"g": linhas, "f": fonte, "d": data})}

# --- Superfície suave (spline de suavização declarada) -------------------
def superficie_suave(dem, subdiv=2, suavizacao=0.5):
    """Refina a grade por interpolação bicúbica Catmull-Rom com fator de
    suavização declarado 0..1 (0 = grade original, 1 = spline cheia).
    Não é NURBS exata do Rhino; é superfície suave própria, declarada."""
    if not 0 <= suavizacao <= 1:
        raise ValueError("SUAVIZACAO_FORA_0_1_SEM_CLAMP")
    g = dem["grade"]; ny, nx = len(g), len(g[0])
    def cr(p0, p1, p2, p3, t):
        return 0.5*((2*p1) + (-p0+p2)*t + (2*p0-5*p1+4*p2-p3)*t*t
                    + (-p0+3*p1-3*p2+p3)*t*t*t)
    def amostra(x, y):
        xi, yi = min(int(x), nx-2), min(int(y), ny-2)
        tx, ty = x-xi, y-yi
        def px(j, i): return g[max(0, min(ny-1, j))][max(0, min(nx-1, i))]
        linhas = [cr(px(j, xi-1), px(j, xi), px(j, xi+1), px(j, xi+2), tx)
                  for j in (yi-1, yi, yi+1, yi+2)]
        spline = cr(*linhas, ty)
        bilinear = ((px(yi, xi)*(1-tx)+px(yi, xi+1)*tx)*(1-ty)
                    + (px(yi+1, xi)*(1-tx)+px(yi+1, xi+1)*tx)*ty)
        return bilinear*(1-suavizacao) + spline*suavizacao
    nova = []
    for j in range((ny-1)*subdiv+1):
        nova.append([round(amostra(i/subdiv, j/subdiv), 4)
                     for i in range((nx-1)*subdiv+1)])
    cotas = [z for r in nova for z in r]
    # rugosidade: soma |laplaciano| — suave deve reduzir vs grade original
    def rug(gr):
        return round(sum(abs(gr[j][i-1]+gr[j][i+1]+gr[j-1][i]+gr[j+1][i]-4*gr[j][i])
                         for j in range(1, len(gr)-1)
                         for i in range(1, len(gr[0])-1)), 4)
    return {"grade": nova, "celula_m": dem["celula_m"]/subdiv,
            "suavizacao": suavizacao, "metodo": "catmull_rom_declarado_nao_nurbs",
            "z_min": min(cotas), "z_max": max(cotas),
            "rugosidade": rug(nova), "hash": _hash(nova)}

def volume_sobre_cota(superficie, cota):
    """Volume acima da cota por prisma de célula (corte potencial)."""
    c = superficie["celula_m"]**2
    v = sum(max(0.0, z-cota) for r in superficie["grade"] for z in r)*c
    return round(v, 4)

# --- GIS: camadas GeoJSON com atribuição ---------------------------------
CAMADAS_GIS = {"building": "Topos", "highway": "vias", "water": "Naiade",
               "waterway": "Naiade", "wetland": "Naiade", "beach": "Naiade",
               "wood": "Flora", "grass": "Flora", "leisure": "Stadium"}
def importar_gis(features, fonte=None, licenca=None, data=None):
    if not fonte or not licenca or not data:
        raise ValueError("GIS_SEM_FONTE_LICENCA_DATA")
    aceitas, quarentena = [], []
    for f in features:
        tipo = (f.get("properties") or {}).get("tipo")
        if tipo not in CAMADAS_GIS:
            quarentena.append({"tipo": tipo, "motivo": "CAMADA_DESCONHECIDA"})
            continue
        aceitas.append({"tipo": tipo, "modulo": CAMADAS_GIS[tipo],
                        "geometria": (f.get("geometry") or {}).get("type")})
    return {"fonte": fonte, "licenca": licenca, "data": data,
            "atribuicao_obrigatoria": "ODbL" in str(licenca),
            "aceitas": aceitas, "quarentena": quarentena,
            "hash": _hash(aceitas)}

# --- Plantio: estação do ano por premissa --------------------------------
ESTACOES = ("primavera", "verao", "outono", "inverno")
def estado_estacao(especie, estacao, premissa=None):
    """Fator de copa/folhagem/floração por estação, só de premissa declarada
    fonte/data por espécie. Sem premissa: recusa, nunca inventar estação."""
    _premissa(premissa, "estacao")
    if estacao not in ESTACOES:
        raise ValueError(f"ESTACAO_INVALIDA:{estacao}")
    fatores = (premissa.get("fatores") or {}).get(especie, {}).get(estacao)
    if fatores is None:
        return {"especie": especie, "estacao": estacao,
                "estado": "AUSENCIA_DECLARADA_SEM_PREMISSA_DA_ESPECIE"}
    return {"especie": especie, "estacao": estacao,
            "fator_copa": fatores["copa"], "floracao": bool(fatores.get("floracao")),
            "fonte": premissa["fonte"], "data": premissa["data"]}

def copa_na_estacao(plantas, estacao, premissa=None):
    """plantas: [{especie, copa_m2}]. Área de copa na estação reconciliada;
    espécie sem premissa entra nomeada fora do total."""
    total, fora = 0.0, []
    for p in plantas:
        e = estado_estacao(p["especie"], estacao, premissa)
        if "fator_copa" not in e:
            fora.append(p["especie"]); continue
        total += p["copa_m2"]*e["fator_copa"]
    return {"estacao": estacao, "copa_total_m2": round(total, 4),
            "fora_do_total_sem_premissa": sorted(set(fora))}

# --- Floresta/scatter com seed -------------------------------------------
def floresta(area_m2, densidade_por_100m2, mistura, seed):
    """Scatter determinístico: mesma seed = mesmo hash. mistura percentual
    soma 100 ou recusa."""
    if round(sum(mistura.values()), 6) != 100:
        raise ValueError("MISTURA_NAO_SOMA_100")
    total = int(round(area_m2*densidade_por_100m2/100))
    quotas, resto = {}, total
    for esp, pct in sorted(mistura.items()):
        quotas[esp] = int(total*pct//100); resto -= quotas[esp]
    for esp in sorted(mistura, key=lambda e: -(total*mistura[e]/100 % 1)):
        if resto <= 0: break
        quotas[esp] += 1; resto -= 1
    rng = random.Random(seed)
    lado = math.sqrt(area_m2)
    pontos = [{"especie": esp, "x": round(rng.uniform(0, lado), 3),
               "y": round(rng.uniform(0, lado), 3)}
              for esp, n in sorted(quotas.items()) for _ in range(n)]
    return {"total": total, "quotas": quotas, "seed": seed,
            "hash": _hash(pontos)}
