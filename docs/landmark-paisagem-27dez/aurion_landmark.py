"""Aurion Topos/Flora/Naiade — lacunas do fluxo Vectorworks Landmark
(engenharia reversa limpa de fluxo público, nada copiado). Atrás da
interface congelada.

Cobertura: modelo existente x proposto com modificadores (pad/limite de
grading/arrimo premissa), análise declividade/aspecto e cota pontual,
drenagem superficial D8 com acumulação e jardim de chuva por premissa,
hidrozonas com orçamento hídrico, planilha de plantio/quantitativo
automática reconciliada, geolocalização local<->geo declarada,
preservação de árvores existentes e pacote documental com manifesto.
Premissa sem fonte/data = recusa nomeada; preço fora do módulo
(SINAPI por estado no Saturno); RT vazio, prefeitura NAO APROVADO."""
import hashlib, json, math

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()[:16]

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

def _grade(g, nome="grade"):
    linhas = [list(map(float, r)) for r in g]
    if not linhas or len({len(r) for r in linhas}) != 1 or len(linhas[0]) < 2:
        raise ValueError(f"{nome.upper()}_IRREGULAR")
    return linhas

# --- Existente x proposto + modificadores -------------------------------
def aplicar_modificadores(existente, celula_m, modificadores):
    """Pad retangular em cota alvo dentro do limite de grading; fora do
    limite a cota existente fica. Arrimo só como premissa declarada."""
    g = _grade(existente, "existente")
    if not celula_m or celula_m <= 0:
        raise ValueError("CELULA_INVALIDA_SEM_CLAMP")
    ny, nx = len(g), len(g[0])
    prop = [r[:] for r in g]
    aplicados = []
    for m in modificadores:
        tipo = m.get("tipo")
        if tipo == "arrimo":
            _premissa(m.get("premissa"), "arrimo")
            aplicados.append({"tipo": "arrimo", "comprimento_m": m.get("comprimento_m"),
                              "premissa": m["premissa"]})
            continue
        if tipo != "pad":
            raise ValueError(f"MODIFICADOR_DESCONHECIDO:{tipo}")
        x0, y0, x1, y1 = m["retangulo_celulas"]
        if not (0 <= x0 < x1 <= nx and 0 <= y0 < y1 <= ny):
            raise ValueError("PAD_FORA_DO_MODELO_SEM_CLAMP")
        cota = float(m["cota_alvo_m"])
        for j in range(y0, y1):
            for i in range(x0, x1):
                prop[j][i] = cota
        aplicados.append({"tipo": "pad", "retangulo_celulas": [x0, y0, x1, y1],
                          "cota_alvo_m": cota})
    area = celula_m * celula_m
    corte = aterro = 0.0
    for j in range(ny):
        for i in range(nx):
            d = prop[j][i] - g[j][i]
            if d > 0: aterro += d * area
            else: corte += -d * area
    return {"existente": g, "proposto": prop, "celula_m": float(celula_m),
            "modificadores": aplicados,
            "corte_m3": round(corte, 4), "aterro_m3": round(aterro, 4),
            "saldo_m3": round(aterro - corte, 4),
            "hash": _hash({"e": g, "p": prop, "c": celula_m})}

def cota_pontual(modelo, x_m, y_m):
    """Cota pontual bilinear no proposto; fora do modelo recusa."""
    g, c = modelo["proposto"], modelo["celula_m"]
    ny, nx = len(g), len(g[0])
    fx, fy = x_m / c, y_m / c
    if not (0 <= fx <= nx - 1 and 0 <= fy <= ny - 1):
        raise ValueError("COTA_PONTUAL_FORA_DO_MODELO_SEM_CLAMP")
    ix, iy = min(int(fx), nx - 2), min(int(fy), ny - 2)
    tx, ty = fx - ix, fy - iy
    z = ((g[iy][ix] * (1 - tx) + g[iy][ix + 1] * tx) * (1 - ty)
         + (g[iy + 1][ix] * (1 - tx) + g[iy + 1][ix + 1] * tx) * ty)
    return round(z, 4)

def analise_declividade(modelo, classes_pct=(5, 15, 30)):
    """Declividade/aspecto por célula; classes em % de área."""
    g, c = modelo["proposto"], modelo["celula_m"]
    ny, nx = len(g), len(g[0])
    cont = [0] * (len(classes_pct) + 1)
    aspectos = {}
    max_pct = 0.0
    for j in range(ny):
        for i in range(nx):
            dzdx = (g[j][min(i + 1, nx - 1)] - g[j][max(i - 1, 0)]) / (2 * c)
            dzdy = (g[min(j + 1, ny - 1)][i] - g[max(j - 1, 0)][i]) / (2 * c)
            pct = math.hypot(dzdx, dzdy) * 100
            max_pct = max(max_pct, pct)
            k = next((k for k, lim in enumerate(classes_pct) if pct <= lim),
                      len(classes_pct))
            cont[k] += 1
            if pct > 0.01:
                az = (math.degrees(math.atan2(-dzdx, dzdy)) + 360) % 360
                rumo = ["N", "NE", "E", "SE", "S", "SO", "O", "NO"][round(az / 45) % 8]
                aspectos[rumo] = aspectos.get(rumo, 0) + 1
    total = ny * nx
    rotulos = [f"<={lim}%" for lim in classes_pct] + [f">{classes_pct[-1]}%"]
    return {"classes": {r: {"celulas": cont[k],
                            "pct_area": round(cont[k] / total * 100, 2)}
                        for k, r in enumerate(rotulos)},
            "declividade_max_pct": round(max_pct, 2),
            "aspecto_celulas": aspectos}

# --- Drenagem superficial D8 + jardim de chuva --------------------------
def drenagem_d8(modelo):
    """Fluxo D8 para vizinho mais baixo; acumulação e saída principal."""
    g = modelo["proposto"]
    ny, nx = len(g), len(g[0])
    acum = [[1] * nx for _ in range(ny)]
    ordem = sorted(((g[j][i], j, i) for j in range(ny) for i in range(nx)),
                   reverse=True)
    for z, j, i in ordem:
        viz = [(g[jj][ii], jj, ii)
               for jj in range(max(0, j - 1), min(ny, j + 2))
               for ii in range(max(0, i - 1), min(nx, i + 2))
               if (jj, ii) != (j, i)]
        baixo = min(viz)
        if baixo[0] < z:
            acum[baixo[1]][baixo[2]] += acum[j][i]
    saida = max(((acum[j][i], j, i) for j in range(ny) for i in range(nx)))
    return {"acumulacao": acum, "saida_celulas": saida[0],
            "saida_posicao": [saida[2], saida[1]],
            "area_contribuicao_m2": round(saida[0] * modelo["celula_m"] ** 2, 2)}

def jardim_chuva(area_contribuicao_m2, premissa):
    """Volume de detenção/infiltração só por premissa declarada."""
    _premissa(premissa, "jardim_chuva")
    chuva_m = float(premissa["chuva_mm"]) / 1000
    coef = float(premissa["coef_escoamento"])
    if not 0 <= coef <= 1:
        raise ValueError("COEF_ESCOAMENTO_FORA_0_1_SEM_CLAMP")
    volume = area_contribuicao_m2 * chuva_m * coef
    prof = float(premissa["profundidade_util_m"])
    if prof <= 0:
        raise ValueError("PROFUNDIDADE_INVALIDA_SEM_CLAMP")
    return {"volume_m3": round(volume, 4),
            "area_jardim_m2": round(volume / prof, 2),
            "premissa": premissa}

# --- Hidrozonas / orçamento hídrico -------------------------------------
def orcamento_hidrico(hidrozonas, teto_l_dia=None, premissa_teto=None):
    """Demanda por hidrozona (lâmina x área / eficiência, premissa por
    zona); teto só com premissa declarada, sem teto = sem veredito."""
    zonas, total = [], 0.0
    for z in hidrozonas:
        _premissa(z.get("premissa"), f"hidrozona:{z.get('nome')}")
        ef = float(z["eficiencia"])
        if not 0 < ef <= 1:
            raise ValueError("EFICIENCIA_FORA_0_1_SEM_CLAMP")
        demanda = float(z["area_m2"]) * float(z["lamina_mm_dia"]) / ef
        total += demanda
        zonas.append({"nome": z["nome"], "area_m2": z["area_m2"],
                      "demanda_l_dia": round(demanda, 2)})
    out = {"hidrozonas": zonas, "total_l_dia": round(total, 2),
           "veredito": "SEM_TETO_DECLARADO"}
    if teto_l_dia is not None:
        _premissa(premissa_teto, "teto_hidrico")
        out.update({"teto_l_dia": teto_l_dia,
                    "veredito": "ATENDE" if total <= teto_l_dia else "EXCEDE",
                    "margem_l_dia": round(teto_l_dia - total, 2)})
    return out

# --- Planilha de plantio / quantitativo automático ----------------------
def planilha_plantio(itens):
    """Worksheet reconciliada do modelo: espécie só com fonte/data,
    sem fonte = quarentena nomeada fora do total."""
    linhas, quarentena, total = {}, [], 0
    for it in itens:
        if not it.get("fonte") or not it.get("data"):
            quarentena.append({"especie": it.get("especie"),
                               "motivo": "ESPECIE_SEM_FONTE_DATA"})
            continue
        q = int(it["quantidade"])
        if q <= 0:
            raise ValueError("QUANTIDADE_INVALIDA_SEM_CLAMP")
        chave = (it["especie"], it.get("porte", ""))
        linhas[chave] = linhas.get(chave, 0) + q
        total += q
    planilha = [{"especie": e, "porte": p, "quantidade": q}
                for (e, p), q in sorted(linhas.items())]
    return {"planilha": planilha, "total_plantas": total,
            "quarentena": quarentena, "hash": _hash(planilha)}

# --- Geolocalização local <-> geo ---------------------------------------
def geolocalizar(origem, pontos_locais_m):
    """Origem lat/lon + norte de referência declarados; conversão
    equirretangular local declarada (não é projeção oficial)."""
    for campo in ("lat", "lon", "fonte", "data", "norte_referencia"):
        if not origem.get(campo):
            raise ValueError(f"GEO_SEM_{campo.upper()}")
    if origem["norte_referencia"] not in ("verdadeiro", "magnetico", "projeto"):
        raise ValueError("NORTE_REFERENCIA_INVALIDA")
    lat0, lon0 = float(origem["lat"]), float(origem["lon"])
    out = []
    for x, y in pontos_locais_m:
        lat = lat0 + y / 111_320
        lon = lon0 + x / (111_320 * math.cos(math.radians(lat0)))
        out.append({"local_m": [x, y], "lat": round(lat, 7), "lon": round(lon, 7)})
    return {"origem": origem, "pontos": out,
            "metodo": "equiretangular_local_declarado"}

# --- Preservação de árvores existentes ----------------------------------
def preservacao_arvores(arvores, pads_m, premissa):
    """Raio de proteção por premissa (ex. múltiplo do DAP); conflito
    com pad nomeado, árvore sem DAP = ausência declarada."""
    _premissa(premissa, "preservacao")
    mult = float(premissa["raio_por_dap"])
    resultado = []
    for a in arvores:
        if not a.get("dap_m"):
            resultado.append({"id": a.get("id"), "estado": "SEM_DAP_DECLARADO"})
            continue
        raio = mult * float(a["dap_m"])
        conflito = any(x0 - raio <= a["x_m"] <= x1 + raio
                       and y0 - raio <= a["y_m"] <= y1 + raio
                       for x0, y0, x1, y1 in pads_m)
        resultado.append({"id": a["id"], "raio_protecao_m": round(raio, 2),
                          "estado": "CONFLITO_COM_PAD" if conflito else "PRESERVADA"})
    return {"arvores": resultado, "premissa": premissa}

# --- Pacote documental ---------------------------------------------------
def pacote_documental(modelo, planilha, hidrico):
    """Manifesto de pranchas/planilhas/legendas com hash; RT vazio."""
    docs = [
        {"codigo": "PAI-01", "titulo": "Plantio e hidrozonas", "tipo": "prancha"},
        {"codigo": "TOP-01", "titulo": "Grading existente x proposto", "tipo": "prancha"},
        {"codigo": "DRE-01", "titulo": "Drenagem superficial", "tipo": "prancha"},
        {"codigo": "PLA-01", "titulo": "Planilha de plantio", "tipo": "planilha",
         "total_plantas": planilha["total_plantas"]},
        {"codigo": "HID-01", "titulo": "Orçamento hídrico", "tipo": "planilha",
         "total_l_dia": hidrico["total_l_dia"]},
    ]
    return {"documentos": docs, "modelo_hash": modelo["hash"],
            "rt": "", "prefeitura": "NAO APROVADO",
            "manifesto_hash": _hash({"d": docs, "m": modelo["hash"]})}
