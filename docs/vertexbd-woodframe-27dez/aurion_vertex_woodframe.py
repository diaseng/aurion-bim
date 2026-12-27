"""Painelização piso/telhado wood frame Aurion — inspiração Vertex BD
(aço+madeira, listas de corte, CNC) em engenharia reversa limpa: fluxo
público painel→lista→máquina estudado, nada copiado de tela/texto/dataset/
biblioteca/formato proprietário. Export CNC genérico próprio (JSON/CSV de
operações neutras). Normas citadas: NBR 16936:2023 (wood frame),
NBR 7190:2022 (madeira), SiNAT 005 — citação + premissa RT fonte/data;
nenhuma tabela paga transcrita. Preço fora do módulo: SINAPI por estado.
RT vazio, prefeitura NÃO APROVADO."""
import csv, hashlib, io, json, math

def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p

def _posicoes(comprimento, esp):
    if esp <= 0 or esp > 1.2:
        raise ValueError("ESPACAMENTO_FORA_FAIXA_DECLARADA")
    n = math.floor(comprimento / esp) + 1
    xs = [round(i * esp, 4) for i in range(n)]
    if xs[-1] < comprimento - 1e-9:
        xs.append(round(comprimento, 4))
    return xs

def _chapas(area_m2, chapa):
    util = chapa["largura_m"] * chapa["comprimento_m"]
    if util <= 0:
        raise ValueError("CHAPA_INVALIDA")
    return math.ceil(area_m2 / util)

def painel_piso(piso, premissas):
    """piso: largura_m (vão das vigas), comprimento_m, aberturas[{x,y,largura,comprimento}]
    premissas fonte/data: espacamento, secao_viga, chapa, densidade, bloqueio_cada."""
    for k in ("espacamento", "secao_viga", "chapa", "densidade", "bloqueio_cada"):
        _premissa(premissas.get(k), k)
    W, L = piso["largura_m"], piso["comprimento_m"]
    if W <= 0 or L <= 0:
        raise ValueError("PISO_INVALIDO")
    esp = premissas["espacamento"]["valor_m"]
    ys = _posicoes(L, esp)
    pecas = []
    for y in ys:  # vigas/barrotes vencendo a largura
        pecas.append({"tipo": "viga_piso", "y_m": y, "comprimento_m": W,
                      "secao": premissas["secao_viga"]["nome"]})
    for lado in ("viga_borda_esq", "viga_borda_dir"):  # rim joists
        pecas.append({"tipo": lado, "comprimento_m": L,
                      "secao": premissas["secao_viga"]["nome"]})
    # bloqueios entre vigas a cada distância declarada
    cada = premissas["bloqueio_cada"]["valor_m"]
    if cada <= 0:
        raise ValueError("BLOQUEIO_INVALIDO")
    fileiras = max(0, math.ceil(W / cada) - 1)
    for _ in range(fileiras * (len(ys) - 1)):
        pecas.append({"tipo": "bloqueio", "comprimento_m": round(esp, 4),
                      "secao": premissas["secao_viga"]["nome"]})
    # aberturas: vigas de contorno (headers) nomeadas, sem remover viga sozinho
    for a in piso.get("aberturas", []):
        if a["x"] < 0 or a["y"] < 0 or a["x"] + a["largura"] > W or a["y"] + a["comprimento"] > L:
            raise ValueError("ABERTURA_FORA_PISO")
        for tipo, comp in (("contorno_abertura_x", a["largura"]),
                           ("contorno_abertura_x", a["largura"]),
                           ("contorno_abertura_y", a["comprimento"]),
                           ("contorno_abertura_y", a["comprimento"])):
            pecas.append({"tipo": tipo, "comprimento_m": comp,
                          "secao": premissas["secao_viga"]["nome"]})
    area = W * L
    n_chapas = _chapas(area, premissas["chapa"])
    return _fechar("piso", pecas, premissas, area, n_chapas)

def painel_telhado(telhado, premissas):
    """telhado: largura_m (vão), comprimento_m (cumeeira), inclinacao_pct,
    beiral_m. premissas fonte/data: espacamento, secao_caibro, chapa,
    densidade, ripa_cada."""
    for k in ("espacamento", "secao_caibro", "chapa", "densidade", "ripa_cada"):
        _premissa(premissas.get(k), k)
    W, L = telhado["largura_m"], telhado["comprimento_m"]
    inc = telhado["inclinacao_pct"] / 100.0
    beiral = telhado.get("beiral_m", 0.0)
    if W <= 0 or L <= 0 or inc < 0 or beiral < 0:
        raise ValueError("TELHADO_INVALIDO")
    meio = W / 2.0
    altura = meio * inc
    caibro = math.hypot(meio + beiral, altura + beiral * inc)
    esp = premissas["espacamento"]["valor_m"]
    xs = _posicoes(L, esp)
    pecas = []
    for x in xs:
        for lado in ("caibro_esq", "caibro_dir"):
            pecas.append({"tipo": lado, "x_m": x,
                          "comprimento_m": round(caibro, 4),
                          "secao": premissas["secao_caibro"]["nome"],
                          "corte_angulo_graus": round(math.degrees(math.atan(inc)), 2)})
        pecas.append({"tipo": "tirante", "x_m": x, "comprimento_m": W,
                      "secao": premissas["secao_caibro"]["nome"]})
    pecas.append({"tipo": "cumeeira", "comprimento_m": L,
                  "secao": premissas["secao_caibro"]["nome"]})
    cada = premissas["ripa_cada"]["valor_m"]
    if cada <= 0:
        raise ValueError("RIPA_INVALIDA")
    n_ripas_lado = math.floor(caibro / cada) + 1
    for _ in range(2 * n_ripas_lado):
        pecas.append({"tipo": "ripa", "comprimento_m": L, "secao": "ripa_declarada"})
    area_inclinada = 2 * caibro * L
    n_chapas = _chapas(area_inclinada, premissas["chapa"])
    r = _fechar("telhado", pecas, premissas, area_inclinada, n_chapas)
    r["altura_cumeeira_m"] = round(altura, 4)
    r["comprimento_caibro_m"] = round(caibro, 4)
    return r

def _fechar(nome, pecas, premissas, area, n_chapas):
    secoes = {}
    for p in pecas:
        secoes.setdefault(p["secao"], 0.0)
        secoes[p["secao"]] += p["comprimento_m"]
    linear = round(sum(p["comprimento_m"] for p in pecas), 4)
    # volume só das peças com seção declarada em premissas (largura×altura)
    vol = 0.0
    for chave in ("secao_viga", "secao_caibro"):
        s = premissas.get(chave)
        if s and s["nome"] in secoes:
            vol += secoes[s["nome"]] * s["largura_m"] * s["altura_m"]
    massa = vol * premissas["densidade"]["valor_kg_m3"]
    lista = {}
    for p in pecas:
        chave = (p["tipo"], p["secao"], p["comprimento_m"])
        lista[chave] = lista.get(chave, 0) + 1
    lista_corte = [{"tipo": t, "secao": s, "comprimento_m": c, "quantidade": q}
                   for (t, s, c), q in sorted(lista.items())]
    r = {"painel": nome, "pecas": len(pecas), "linear_m": linear,
         "volume_madeira_m3": round(vol, 4), "massa_kg": round(massa, 3),
         "area_m2": round(area, 4), "chapas": n_chapas,
         "lista_corte": lista_corte, "pecas_detalhe": pecas,
         "rt": "", "prefeitura": "NÃO APROVADO",
         "preco": "fora_do_modulo_sinapi_por_estado"}
    r["hash"] = hashlib.sha256(json.dumps(
        {k: r[k] for k in ("painel", "lista_corte", "linear_m")},
        sort_keys=True).encode()).hexdigest()
    return r

def export_cnc_generico(paineis):
    """Operações neutras próprias: corte reto/ângulo e furo declarado.
    Não é formato de fabricante; máquina real exige pós-processador do RT/fábrica."""
    ops = []
    for painel in paineis:
        for i, p in enumerate(painel["pecas_detalhe"], 1):
            ops.append({"painel": painel["painel"], "peca": i, "tipo": p["tipo"],
                        "secao": p["secao"], "operacao": "corte",
                        "comprimento_m": p["comprimento_m"],
                        "angulo_graus": p.get("corte_angulo_graus", 90.0)})
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=list(ops[0].keys()))
    w.writeheader(); w.writerows(ops)
    return {"operacoes": ops, "csv": buf.getvalue(),
            "formato": "generico_aurion_json_csv",
            "pos_processador_fabrica": "ausencia_declarada"}
