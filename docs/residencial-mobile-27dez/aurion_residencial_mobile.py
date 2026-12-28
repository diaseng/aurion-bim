"""Fila residencial/mobile Aurion, atrás da interface congelada.

Engenharia reversa limpa, sequencial, de fluxos públicos:
Chief Architect -> Medeek -> Plan7Architect -> Wood Framing Planner.
Nada copiado de tela, texto, dataset, biblioteca, catálogo ou formato
proprietário. Implementação e vocabulário próprios, saídas genéricas
JSON/CSV/DXF/STL. Premissa técnica exige fonte/data; verificação,
ligação, ancoragem e desempenho são do RT. Preço fora dos módulos:
SINAPI sempre por estado no Saturno, BDI do perfil declarado e
auditoria RT. RT vazio; prefeitura NÃO APROVADO.
"""
import csv
import hashlib
import io
import json
import math
from collections import Counter


def _premissa(p, nome):
    if not p or not p.get("fonte") or not p.get("data"):
        raise ValueError(f"PREMISSA_SEM_FONTE_DATA:{nome}")
    return p


def _guid(*partes):
    return hashlib.sha256("|".join(str(p) for p in partes).encode()).hexdigest()[:22]


def _hash(obj):
    bruto = json.dumps(obj, ensure_ascii=False, sort_keys=True).encode()
    return hashlib.sha256(bruto).hexdigest()


def _posicoes(comprimento, espacamento):
    if comprimento <= 0 or espacamento <= 0:
        raise ValueError("COMPRIMENTO_OU_ESPACAMENTO_INVALIDO")
    n = max(1, math.ceil(comprimento / espacamento))
    return [round(comprimento * i / n, 6) for i in range(n + 1)]


def _membro(elemento, tipo, comprimento, secao, posicao=None, origem="automatico"):
    return {
        "id": f"{elemento}:{tipo}:{posicao}:{comprimento}",
        "elemento": elemento,
        "tipo": tipo,
        "comprimento_m": round(float(comprimento), 6),
        "secao": secao,
        "posicao_m": posicao,
        "origem": origem,
        "guid": _guid(elemento, tipo, comprimento, secao, posicao, origem),
    }


# ---------------------------------------------------------------------
# 1) Chief Architect: defaults, rebuild por escopo, override manual
#    preservado e lista de materiais viva com snapshot/diff.
# ---------------------------------------------------------------------

def _chief_elemento(el, defaults):
    tipo = el.get("tipo")
    if tipo not in {"parede", "piso", "forro", "telhado", "deck"}:
        raise ValueError(f"CHIEF_ELEMENTO_DESCONHECIDO:{el.get('id')}")
    comp = float(el.get("comprimento_m", 0))
    larg = float(el.get("largura_m", el.get("altura_m", 0)))
    if comp <= 0 or larg <= 0:
        raise ValueError(f"CHIEF_DIMENSAO_INVALIDA:{el.get('id')}")
    esp = defaults["espacamentos_m"][tipo]
    sec = defaults["secoes"][tipo]
    membros = []
    if tipo == "parede":
        aberturas = el.get("aberturas", [])
        for a in aberturas:
            if a["inicio_m"] < 0 or a["inicio_m"] + a["largura_m"] > comp:
                raise ValueError(f"CHIEF_ABERTURA_FORA_PAREDE:{el['id']}")
            membros.append(_membro(el["id"], "verga", a["largura_m"], sec,
                                   a["inicio_m"]))
            if a.get("peitoril_m", 0) > 0:
                membros.append(_membro(el["id"], "contraverga",
                                       a["largura_m"], sec, a["inicio_m"]))
        for pos in _posicoes(comp, esp):
            dentro = any(a["inicio_m"] < pos < a["inicio_m"] + a["largura_m"]
                         for a in aberturas)
            if not dentro:
                membros.append(_membro(el["id"], "montante", larg, sec, pos))
        membros += [_membro(el["id"], "guia_inferior", comp, sec, 0),
                    _membro(el["id"], "guia_superior", comp, sec, larg)]
        for i in range(1, defaults.get("linhas_bloqueio", 0) + 1):
            membros.append(_membro(el["id"], "bloqueio", comp, sec,
                                   round(larg * i / (defaults["linhas_bloqueio"] + 1), 6)))
    elif tipo in {"piso", "forro", "deck"}:
        nome = {"piso": "barrote", "forro": "barrote_forro",
                "deck": "barrote_deck"}[tipo]
        for pos in _posicoes(larg, esp):
            membros.append(_membro(el["id"], nome, comp, sec, pos))
        membros += [_membro(el["id"], "viga_borda", comp, sec, 0),
                    _membro(el["id"], "viga_borda", comp, sec, larg)]
    else:  # telhado duas águas
        inclinacao = float(el.get("inclinacao_graus", 0))
        if not 0 < inclinacao < 60:
            raise ValueError(f"CHIEF_TELHADO_INCLINACAO_INVALIDA:{el['id']}")
        caibro = (larg / 2) / math.cos(math.radians(inclinacao))
        for pos in _posicoes(comp, esp):
            membros.append(_membro(el["id"], "caibro_a", caibro, sec, pos))
            membros.append(_membro(el["id"], "caibro_b", caibro, sec, pos))
        membros.append(_membro(el["id"], "cumeeira", comp, sec, larg / 2))
    return membros


def chief_materiais(membros):
    grupos = Counter((m["tipo"], m["secao"], m["comprimento_m"])
                     for m in membros)
    linhas = [{"tipo": t, "secao": s, "comprimento_m": c, "qtd": n,
               "metros_lineares": round(c * n, 6)}
              for (t, s, c), n in sorted(grupos.items())]
    return {"linhas": linhas, "pecas": len(membros),
            "metros_lineares": round(sum(m["comprimento_m"] for m in membros), 6),
            "hash": _hash(linhas)}


def chief_diff(antes, depois):
    a = {(l["tipo"], l["secao"], l["comprimento_m"]): l["qtd"]
         for l in antes["linhas"]}
    d = {(l["tipo"], l["secao"], l["comprimento_m"]): l["qtd"]
         for l in depois["linhas"]}
    mudancas = []
    for chave in sorted(set(a) | set(d)):
        delta = d.get(chave, 0) - a.get(chave, 0)
        if delta:
            mudancas.append({"tipo": chave[0], "secao": chave[1],
                             "comprimento_m": chave[2], "delta_qtd": delta})
    return {"mudancas": mudancas, "hash_antes": antes["hash"],
            "hash_depois": depois["hash"]}


def chief_rebuild(projeto, defaults, existentes=None, overrides=None,
                  escopo=None):
    """Rebuild automático por escopo. Membro manual e elemento fora do
    escopo sobrevivem; override remove/substitui/adiciona por id."""
    _premissa(defaults, "chief_defaults")
    elementos = projeto.get("elementos") or []
    ids = [e.get("id") for e in elementos]
    if not elementos or None in ids or len(set(ids)) != len(ids):
        raise ValueError("CHIEF_ELEMENTOS_INVALIDOS")
    escopo = set(ids if escopo is None else escopo)
    if not escopo <= set(ids):
        raise ValueError("CHIEF_ESCOPO_DESCONHECIDO")
    membros = []
    for el in elementos:
        if el["id"] in escopo:
            membros += _chief_elemento(el, defaults)
    for m in existentes or []:
        if m.get("origem") == "manual" or m.get("elemento") not in escopo:
            membros.append(dict(m))
    por_id = {m["id"]: m for m in membros}
    for ov in overrides or []:
        acao = ov.get("acao")
        if acao == "remover":
            if ov.get("id") not in por_id:
                raise ValueError(f"CHIEF_OVERRIDE_DESCONHECIDO:{ov.get('id')}")
            del por_id[ov["id"]]
        elif acao in {"adicionar", "substituir"}:
            novo = dict(ov["membro"])
            novo["origem"] = "manual"
            novo.setdefault("guid", _guid(novo.get("id"), _hash(novo)))
            if acao == "substituir" and ov.get("id") not in por_id:
                raise ValueError(f"CHIEF_OVERRIDE_DESCONHECIDO:{ov.get('id')}")
            if acao == "substituir":
                del por_id[ov["id"]]
            por_id[novo["id"]] = novo
        else:
            raise ValueError(f"CHIEF_OVERRIDE_ACAO_DESCONHECIDA:{acao}")
    membros = sorted(por_id.values(), key=lambda m: m["id"])
    return {"membros": membros, "materiais": chief_materiais(membros),
            "escopo_reconstruido": sorted(escopo),
            "manuais_preservados": sum(m["origem"] == "manual" for m in membros),
            "rt": None, "prefeitura": "NÃO APROVADO"}


# ---------------------------------------------------------------------
# 2) Medeek: módulos, camadas, grade, selo de dados, estimativa CSV,
#    fundação por premissa e edição de membro.
# ---------------------------------------------------------------------

MEDEEK_MODULOS = {"parede", "trelica", "piso", "fundacao", "projeto"}


def medeek_editar_membro(membro, operacao):
    """Trim/extend/miter/split genéricos sobre comprimento e ângulos."""
    comp = float(membro.get("comprimento_m", 0))
    if comp <= 0:
        raise ValueError("MEDEEK_MEMBRO_INVALIDO")
    tipo = operacao.get("tipo")
    if tipo == "aparar":
        corte = float(operacao.get("corte_m", 0))
        if not 0 < corte < comp:
            raise ValueError("MEDEEK_APARO_FORA_DO_MEMBRO")
        return [{**membro, "comprimento_m": round(comp - corte, 6),
                 "operacao": "aparar"}]
    if tipo == "estender":
        acrescimo = float(operacao.get("acrescimo_m", 0))
        if acrescimo <= 0:
            raise ValueError("MEDEEK_EXTENSAO_INVALIDA")
        return [{**membro, "comprimento_m": round(comp + acrescimo, 6),
                 "operacao": "estender"}]
    if tipo == "esquadria":
        angulo = float(operacao.get("angulo_graus", 0))
        if not 0 < angulo < 90:
            raise ValueError("MEDEEK_ANGULO_INVALIDO")
        return [{**membro, "angulo_corte_graus": angulo,
                 "comprimento_face_m": round(comp / math.cos(math.radians(angulo)), 6),
                 "operacao": "esquadria"}]
    if tipo == "dividir":
        pontos = sorted(float(p) for p in operacao.get("pontos_m", []))
        if not pontos or any(p <= 0 or p >= comp for p in pontos) \
                or len(set(pontos)) != len(pontos):
            raise ValueError("MEDEEK_DIVISAO_INVALIDA")
        limites = [0.0] + pontos + [comp]
        return [{**membro, "id": f"{membro['id']}-{i+1}",
                 "comprimento_m": round(b - a, 6), "operacao": "dividir"}
                for i, (a, b) in enumerate(zip(limites, limites[1:]))]
    raise ValueError(f"MEDEEK_OPERACAO_DESCONHECIDA:{tipo}")


def medeek_projeto(modulos, premissas):
    _premissa(premissas.get("fundacao"), "medeek_fundacao")
    desconhecidos = set(modulos) - MEDEEK_MODULOS
    if desconhecidos:
        raise ValueError(f"MEDEEK_MODULO_DESCONHECIDO:{sorted(desconhecidos)}")
    linhas, quarentena = [], []
    for modulo in sorted(modulos):
        for item in modulos[modulo].get("itens", []):
            if item.get("fabricante") and not (
                    item.get("fonte") and item.get("data")
                    and item.get("licenca")):
                quarentena.append({"modulo": modulo, "item": item.get("id"),
                                   "motivo": "FABRICANTE_SEM_FONTE_DATA_LICENCA"})
                continue
            qtd = float(item.get("quantidade", 0))
            if qtd < 0 or not item.get("categoria") or not item.get("unidade"):
                raise ValueError(f"MEDEEK_ITEM_INVALIDO:{modulo}:{item.get('id')}")
            linhas.append({"modulo": modulo, "categoria": item["categoria"],
                           "unidade": item["unidade"], "quantidade": qtd})
    fund = modulos.get("fundacao", {})
    concreto = 0.0
    for peca in fund.get("pecas_concreto", []):
        volume = (float(peca["comprimento_m"]) * float(peca["largura_m"])
                  * float(peca["altura_m"]) * int(peca.get("qtd", 1)))
        concreto += volume
    prem_f = premissas["fundacao"]
    armadura = concreto * float(prem_f["armadura_kg_m3"])
    ancoragens = 0
    for linha in fund.get("linhas_ancoragem", []):
        ancoragens += len(_posicoes(float(linha["comprimento_m"]),
                                    float(prem_f["ancoragem_espacamento_m"])))
    if concreto:
        linhas += [
            {"modulo": "fundacao", "categoria": "concreto",
             "unidade": "m3", "quantidade": round(concreto, 6)},
            {"modulo": "fundacao", "categoria": "armadura_premissa_rt",
             "unidade": "kg", "quantidade": round(armadura, 6)},
            {"modulo": "fundacao", "categoria": "ancoragens_premissa_rt",
             "unidade": "un", "quantidade": ancoragens},
        ]
    grade = premissas.get("grade", {})
    eixos = []
    if grade:
        _premissa(grade, "medeek_grade")
        for eixo, comp in (("X", grade["comprimento_m"]),
                           ("Y", grade["largura_m"])):
            for i, pos in enumerate(_posicoes(comp, grade["espacamento_m"])):
                eixos.append({"eixo": f"{eixo}{i+1}", "posicao_m": pos})
    agrupadas = Counter((l["modulo"], l["categoria"], l["unidade"])
                        for l in linhas)
    # Counter conta linhas; quantidades somadas separadamente abaixo.
    somas = {}
    for l in linhas:
        chave = (l["modulo"], l["categoria"], l["unidade"])
        somas[chave] = somas.get(chave, 0) + l["quantidade"]
    estimativa = [{"modulo": m, "categoria": c, "unidade": u,
                   "quantidade": round(q, 6)}
                  for (m, c, u), q in sorted(somas.items())]
    return {
        "camadas": {m: {"visivel": bool(modulos[m].get("visivel", True)),
                        "itens": len(modulos[m].get("itens", []))}
                    for m in sorted(modulos)},
        "grade": eixos,
        "selo_dados": {"projeto": premissas.get("nome_projeto"),
                       "rt": None, "art_rrt": None,
                       "prefeitura": "NÃO APROVADO"},
        "estimativa": estimativa,
        "quarentena": quarentena,
        "hash": _hash(estimativa),
    }


def medeek_csv(resultado):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["modulo", "categoria", "unidade", "quantidade"])
    for l in resultado["estimativa"]:
        w.writerow([l["modulo"], l["categoria"], l["unidade"], l["quantidade"]])
    return buf.getvalue()


# ---------------------------------------------------------------------
# 3) Plan7: fonte única 2D/3D, ambientes, pavimentos, camadas,
#    calibração de fundo, seções/elevações e exportações genéricas.
# ---------------------------------------------------------------------

def _area_poligono(pontos):
    if len(pontos) < 3:
        raise ValueError("PLAN7_POLIGONO_INVALIDO")
    soma = 0.0
    for (x1, y1), (x2, y2) in zip(pontos, pontos[1:] + pontos[:1]):
        soma += x1 * y2 - x2 * y1
    area = abs(soma) / 2
    perimetro = sum(math.hypot(x2 - x1, y2 - y1)
                    for (x1, y1), (x2, y2)
                    in zip(pontos, pontos[1:] + pontos[:1]))
    if area <= 0:
        raise ValueError("PLAN7_POLIGONO_SEM_AREA")
    return round(area, 6), round(perimetro, 6)


def plan7_calibrar_fundo(p1_px, p2_px, distancia_real_m):
    dist_px = math.hypot(p2_px[0] - p1_px[0], p2_px[1] - p1_px[1])
    if dist_px <= 0 or distancia_real_m <= 0:
        raise ValueError("PLAN7_CALIBRACAO_INVALIDA")
    return {"metros_por_pixel": round(distancia_real_m / dist_px, 9),
            "distancia_px": round(dist_px, 6),
            "distancia_real_m": distancia_real_m}


def plan7_modelo(edificio):
    pavimentos = edificio.get("pavimentos") or []
    if not pavimentos:
        raise ValueError("PLAN7_SEM_PAVIMENTOS")
    ambientes, paredes_2d, caixas_3d, quarentena = [], [], [], []
    for pav in pavimentos:
        nivel = float(pav.get("nivel_m", 0))
        altura = float(pav.get("altura_m", 0))
        if altura <= 0:
            raise ValueError(f"PLAN7_PAVIMENTO_INVALIDO:{pav.get('id')}")
        for amb in pav.get("ambientes", []):
            area, perimetro = _area_poligono(amb["poligono_m"])
            ambientes.append({"id": amb["id"], "pavimento": pav["id"],
                              "area_m2": area, "perimetro_m": perimetro,
                              "volume_m3": round(area * altura, 6)})
            caixas_3d.append({"id": f"AMB-{amb['id']}", "tipo": "prisma_ambiente",
                              "area_base_m2": area, "nivel_m": nivel,
                              "altura_m": altura})
        for parede in pav.get("paredes", []):
            camadas = parede.get("camadas") or []
            if not camadas or any(c.get("espessura_m", 0) <= 0 for c in camadas):
                raise ValueError(f"PLAN7_PAREDE_SEM_CAMADAS:{parede.get('id')}")
            espessura = round(sum(c["espessura_m"] for c in camadas), 6)
            comp = float(parede["comprimento_m"])
            if comp <= 0:
                raise ValueError(f"PLAN7_PAREDE_INVALIDA:{parede.get('id')}")
            registro = {"id": parede["id"], "pavimento": pav["id"],
                        "comprimento_m": comp, "altura_m": altura,
                        "espessura_m": espessura,
                        "camadas": [c["nome"] for c in camadas],
                        "area_bruta_m2": round(comp * altura, 6)}
            paredes_2d.append(registro)
            caixas_3d.append({"id": f"PAR-{parede['id']}", "tipo": "caixa_parede",
                              "comprimento_m": comp, "altura_m": altura,
                              "espessura_m": espessura, "nivel_m": nivel,
                              "volume_m3": round(comp * altura * espessura, 6)})
    for obj in edificio.get("objetos", []):
        if not (obj.get("fonte") and obj.get("data") and obj.get("licenca")):
            quarentena.append({"objeto": obj.get("id"),
                               "motivo": "OBJETO_SEM_FONTE_DATA_LICENCA"})
    telhado = edificio.get("telhado")
    telhado_resumo = None
    if telhado:
        area, perimetro = _area_poligono(telhado["contorno_m"])
        inclinacao = float(telhado["inclinacao_graus"])
        if not 0 <= inclinacao < 60:
            raise ValueError("PLAN7_TELHADO_INCLINACAO_INVALIDA")
        telhado_resumo = {
            "area_projecao_m2": area, "perimetro_m": perimetro,
            "area_inclinada_m2": round(area / math.cos(math.radians(inclinacao)), 6),
            "inclinacao_graus": inclinacao,
        }
    fonte = {"ambientes": ambientes, "paredes_2d": paredes_2d,
             "caixas_3d": caixas_3d, "telhado": telhado_resumo}
    return {**fonte, "quarentena": quarentena,
            "area_total_m2": round(sum(a["area_m2"] for a in ambientes), 6),
            "hash_fonte_unica": _hash(fonte),
            "documentos": [
                {"tipo": "planta", "escala": "1:50", "rt": None},
                {"tipo": "corte", "escala": "1:50", "rt": None},
                {"tipo": "elevacao", "escala": "1:50", "rt": None},
            ],
            "prefeitura": "NÃO APROVADO"}


def plan7_dxf(modelo):
    linhas = ["0", "SECTION", "2", "ENTITIES"]
    y = 0.0
    for p in modelo["paredes_2d"]:
        linhas += ["0", "LINE", "8", "PAREDE", "10", "0", "20", str(y),
                   "30", "0", "11", str(p["comprimento_m"]), "21", str(y),
                   "31", "0"]
        y += 1.0
    linhas += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(linhas) + "\n"


def plan7_stl(modelo):
    """STL ASCII das caixas de parede, origem sequencial declarada."""
    faces = []
    x0 = 0.0
    for caixa in modelo["caixas_3d"]:
        if caixa["tipo"] != "caixa_parede":
            continue
        x1 = x0 + caixa["comprimento_m"]
        y1 = caixa["espessura_m"]
        z0, z1 = caixa["nivel_m"], caixa["nivel_m"] + caixa["altura_m"]
        v = [(x0, 0, z0), (x1, 0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, 0, z1), (x1, 0, z1), (x1, y1, z1), (x0, y1, z1)]
        tris = [(0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
                (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2),
                (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0)]
        for tri in tris:
            faces.append(" facet normal 0 0 0\n  outer loop\n" + "".join(
                f"   vertex {v[i][0]} {v[i][1]} {v[i][2]}\n" for i in tri)
                + "  endloop\n endfacet")
        x0 = x1 + 0.1
    return "solid aurion_plan7\n" + "\n".join(faces) + "\nendsolid aurion_plan7\n"


# ---------------------------------------------------------------------
# 4) Wood Framing Planner: parede inclinada/duas águas, chapas,
#    isolamento, térmica/condensação por premissa e compra por estoque.
# ---------------------------------------------------------------------

def _altura_parede(x, parede):
    comp = parede["comprimento_m"]
    if parede.get("cumeeira"):
        cx = parede["cumeeira"]["posicao_m"]
        hc = parede["cumeeira"]["altura_m"]
        h0, h1 = parede["altura_inicio_m"], parede["altura_fim_m"]
        if not 0 < cx < comp or hc < max(h0, h1):
            raise ValueError("WOOD_CUMEEIRA_INVALIDA")
        if x <= cx:
            return h0 + (hc - h0) * x / cx
        return hc + (h1 - hc) * (x - cx) / (comp - cx)
    return parede["altura_inicio_m"] + (
        parede["altura_fim_m"] - parede["altura_inicio_m"]) * x / comp


def wood_compra(cortes_m, estoques_m, kerf_m):
    """Compra 1D por estratégias determinísticas; escolhe menor
    desperdício, depois menos barras. Não promete ótimo global."""
    if not cortes_m or not estoques_m or kerf_m < 0:
        raise ValueError("WOOD_COMPRA_INVALIDA")
    if max(cortes_m) + kerf_m > max(estoques_m):
        raise ValueError("WOOD_CORTE_MAIOR_QUE_ESTOQUE")
    estrategias = [sorted(cortes_m, reverse=True), sorted(cortes_m),
                   list(cortes_m)]
    melhor = None
    for ordem in estrategias:
        barras = []
        for corte in ordem:
            candidatos = []
            for i, barra in enumerate(barras):
                usado = sum(barra) + kerf_m * len(barra)
                for estoque in sorted(estoques_m):
                    if usado + corte + kerf_m <= estoque + 1e-9:
                        candidatos.append((estoque - usado - corte - kerf_m, i))
                        break
            if candidatos:
                barras[min(candidatos)[1]].append(corte)
            else:
                barras.append([corte])
        resultado = []
        for barra in barras:
            necessario = sum(barra) + kerf_m * len(barra)
            estoque = min(e for e in estoques_m if e >= necessario - 1e-9)
            resultado.append({"estoque_m": estoque, "cortes_m": barra,
                              "usado_m": round(necessario, 6),
                              "sobra_m": round(estoque - necessario, 6)})
        desperdicio = round(sum(b["sobra_m"] for b in resultado), 6)
        chave = (desperdicio, len(resultado))
        if melhor is None or chave < melhor[0]:
            melhor = (chave, resultado)
    barras = melhor[1]
    return {"barras": barras, "qtd_barras": len(barras),
            "estoque_total_m": round(sum(b["estoque_m"] for b in barras), 6),
            "cortes_total_m": round(sum(cortes_m), 6),
            "sobra_total_m": round(sum(b["sobra_m"] for b in barras), 6),
            "metodo": "estrategias deterministicas; otimo global nao prometido"}


def _psat_pa(temp_c):
    return 610.94 * math.exp(17.625 * temp_c / (temp_c + 243.04))


def wood_parede(parede, camadas, premissas):
    for nome in ("frame", "chapa", "termica", "clima", "estoque"):
        _premissa(premissas.get(nome), f"wood_{nome}")
    comp = float(parede.get("comprimento_m", 0))
    if comp <= 0 or parede.get("altura_inicio_m", 0) <= 0 \
            or parede.get("altura_fim_m", 0) <= 0:
        raise ValueError("WOOD_PAREDE_INVALIDA")
    prem_f = premissas["frame"]
    # Grade a partir do canto: juntas de chapa caem em montante quando
    # a largura da chapa é múltipla do espaçamento declarado.
    posicoes = [round(i * prem_f["espacamento_m"], 6)
                for i in range(int(comp / prem_f["espacamento_m"]) + 1)]
    if posicoes[-1] < comp - 1e-9:
        posicoes.append(comp)
    if parede.get("cumeeira"):
        posicoes = sorted(set(posicoes + [parede["cumeeira"]["posicao_m"]]))
    membros = []
    for pos in posicoes:
        membros.append({"tipo": "montante", "posicao_m": pos,
                        "comprimento_m": round(_altura_parede(pos, parede), 6)})
    painel_max = prem_f.get("painel_max_m", comp)
    if painel_max <= 0:
        raise ValueError("WOOD_PAINEL_MAX_INVALIDO")
    for inicio in _posicoes(comp, painel_max)[:-1]:
        membros.append({"tipo": "guia_inferior", "posicao_m": inicio,
                        "comprimento_m": round(min(painel_max, comp - inicio), 6)})
    pontos_topo = [0.0]
    if parede.get("cumeeira"):
        pontos_topo.append(parede["cumeeira"]["posicao_m"])
    pontos_topo.append(comp)
    for a, b in zip(pontos_topo, pontos_topo[1:]):
        dh = _altura_parede(b, parede) - _altura_parede(a, parede)
        membros.append({"tipo": "guia_superior_inclinada", "posicao_m": a,
                        "comprimento_m": round(math.hypot(b - a, dh), 6),
                        "angulo_graus": round(math.degrees(math.atan2(dh, b - a)), 6)})
    aberturas = parede.get("aberturas", [])
    area_aberturas = 0.0
    for a in aberturas:
        if a["inicio_m"] < 0 or a["inicio_m"] + a["largura_m"] > comp \
                or a.get("peitoril_m", 0) + a["altura_m"] > _altura_parede(
                    a["inicio_m"] + a["largura_m"] / 2, parede):
            raise ValueError(f"WOOD_ABERTURA_FORA_PAREDE:{a.get('id')}")
        area_aberturas += a["largura_m"] * a["altura_m"]
        membros += [
            {"tipo": "verga", "posicao_m": a["inicio_m"],
             "comprimento_m": a["largura_m"]},
            {"tipo": "montante_apoio", "posicao_m": a["inicio_m"],
             "comprimento_m": round(_altura_parede(a["inicio_m"], parede), 6)},
            {"tipo": "montante_apoio",
             "posicao_m": a["inicio_m"] + a["largura_m"],
             "comprimento_m": round(_altura_parede(
                 a["inicio_m"] + a["largura_m"], parede), 6)},
        ]
        if a.get("peitoril_m", 0) > 0:
            membros.append({"tipo": "contraverga", "posicao_m": a["inicio_m"],
                            "comprimento_m": a["largura_m"]})
    # Área sob perfil por trapézios nos pontos de quebra.
    area_bruta = 0.0
    for a, b in zip(pontos_topo, pontos_topo[1:]):
        area_bruta += (b - a) * (_altura_parede(a, parede)
                                 + _altura_parede(b, parede)) / 2
    area_liquida = area_bruta - area_aberturas
    if area_liquida <= 0:
        raise ValueError("WOOD_AREA_LIQUIDA_INVALIDA")

    prem_c = premissas["chapa"]
    colunas = math.ceil(comp / prem_c["largura_m"])
    altura_max = max(_altura_parede(x, parede) for x in pontos_topo)
    fileiras = math.ceil(altura_max / prem_c["altura_m"])
    chapas = []
    for f in range(fileiras):
        for c in range(colunas):
            x0, x1 = c * prem_c["largura_m"], min(comp, (c + 1) * prem_c["largura_m"])
            y0 = f * prem_c["altura_m"]
            y1 = min(altura_max, (f + 1) * prem_c["altura_m"])
            junta_sobre_montante = any(abs(x0 - p) <= prem_c.get(
                "tolerancia_junta_m", 0.01) for p in posicoes) if c else True
            chapas.append({"numero": len(chapas) + 1, "x0_m": round(x0, 6),
                           "x1_m": round(x1, 6), "y0_m": round(y0, 6),
                           "y1_m": round(y1, 6),
                           "junta_sobre_montante": junta_sobre_montante})
    area_chapa = prem_c["largura_m"] * prem_c["altura_m"]

    # Térmica: caminhos paralelo cavidade/montante, premissas fonte/data.
    if not camadas:
        raise ValueError("WOOD_CAMADAS_AUSENTES")
    for camada in camadas:
        _premissa(camada, f"wood_camada_{camada.get('nome')}")
        if camada["espessura_m"] <= 0 or camada["condutividade_w_mk"] <= 0 \
                or camada.get("sd_m", -1) < 0:
            raise ValueError(f"WOOD_CAMADA_INVALIDA:{camada.get('nome')}")
    prem_t = premissas["termica"]
    r_superficies = prem_t["rsi_m2k_w"] + prem_t["rse_m2k_w"]
    r_cavidade = r_superficies + sum(
        c["espessura_m"] / c["condutividade_w_mk"] for c in camadas)
    r_montante = r_superficies
    for c in camadas:
        cond = prem_t["condutividade_madeira_w_mk"] if c.get("cavidade") \
            else c["condutividade_w_mk"]
        r_montante += c["espessura_m"] / cond
    fracao_frame = min(1.0, prem_f["largura_montante_m"]
                       / prem_f["espacamento_m"]
                       + prem_t.get("fracao_guias_vergas", 0))
    u = (1 - fracao_frame) / r_cavidade + fracao_frame / r_montante

    # Glaser simplificado declarado: interfaces da cavidade.
    clima = premissas["clima"]
    t_int, t_ext = clima["temp_interna_c"], clima["temp_externa_c"]
    p_int = clima["ur_interna"] * _psat_pa(t_int)
    p_ext = clima["ur_externa"] * _psat_pa(t_ext)
    sd_total = sum(c["sd_m"] for c in camadas)
    if sd_total <= 0:
        raise ValueError("WOOD_SD_TOTAL_INVALIDO")
    interfaces, r_acum, sd_acum = [], prem_t["rsi_m2k_w"], 0.0
    for c in camadas:
        r_acum += c["espessura_m"] / c["condutividade_w_mk"]
        sd_acum += c["sd_m"]
        temp = t_int - (t_int - t_ext) * r_acum / r_cavidade
        pressao = p_int - (p_int - p_ext) * sd_acum / sd_total
        interfaces.append({"apos_camada": c["nome"],
                           "temp_c": round(temp, 4),
                           "pressao_vapor_pa": round(pressao, 2),
                           "saturacao_pa": round(_psat_pa(temp), 2),
                           "condensacao_premissa": pressao > _psat_pa(temp)})
    esp_isolante = sum(c["espessura_m"] for c in camadas if c.get("cavidade"))
    compra = wood_compra([m["comprimento_m"] for m in membros],
                         premissas["estoque"]["comprimentos_m"],
                         premissas["estoque"]["kerf_m"])
    return {
        "membros": membros,
        "totais": {"pecas": len(membros),
                   "metros_lineares": round(sum(
                       m["comprimento_m"] for m in membros), 6),
                   "area_bruta_m2": round(area_bruta, 6),
                   "area_aberturas_m2": round(area_aberturas, 6),
                   "area_liquida_m2": round(area_liquida, 6),
                   "chapas_layout": len(chapas),
                   "chapas_area_equivalente": round(area_liquida / area_chapa, 6),
                   "juntas_fora_montante": sum(
                       not c["junta_sobre_montante"] for c in chapas),
                   "isolamento_volume_m3": round(area_liquida * esp_isolante, 6)},
        "chapas": chapas,
        "termica": {"u_w_m2k": round(u, 6),
                    "r_cavidade_m2k_w": round(r_cavidade, 6),
                    "r_montante_m2k_w": round(r_montante, 6),
                    "fracao_frame": round(fracao_frame, 6),
                    "metodo": "caminhos paralelos premissa RT; sem veredito normativo"},
        "condensacao_glaser_premissa": interfaces,
        "compra_estoque": compra,
        "pacote_offline": {"hash": _hash(membros), "rt": None,
                           "prefeitura": "NÃO APROVADO"},
    }


def wood_dxf(resultado):
    linhas = ["0", "SECTION", "2", "ENTITIES"]
    for m in resultado["membros"]:
        if m["tipo"] == "montante":
            x = m["posicao_m"]
            linhas += ["0", "LINE", "8", "MONTANTE", "10", str(x), "20", "0",
                       "30", "0", "11", str(x), "21",
                       str(m["comprimento_m"]), "31", "0"]
    linhas += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(linhas) + "\n"


# ---------------------------------------------------------------------
# Exemplo sequencial declarado.
# ---------------------------------------------------------------------

def exemplo():
    fonte = {"fonte": "ensaio declarado", "data": "2026-12-27"}
    chief_defaults = {
        **fonte,
        "espacamentos_m": {"parede": 0.6, "piso": 0.6, "forro": 0.6,
                           "telhado": 0.6, "deck": 0.4},
        "secoes": {k: "45x90mm ensaio" for k in
                   ("parede", "piso", "forro", "telhado", "deck")},
        "linhas_bloqueio": 1,
    }
    projeto = {"elementos": [
        {"id": "P1", "tipo": "parede", "comprimento_m": 8, "altura_m": 2.8,
         "aberturas": [{"id": "J1", "inicio_m": 1.2, "largura_m": 1.5,
                        "altura_m": 1.2, "peitoril_m": 1.0}]},
        {"id": "PISO", "tipo": "piso", "comprimento_m": 8, "largura_m": 6},
        {"id": "FORRO", "tipo": "forro", "comprimento_m": 8, "largura_m": 6},
        {"id": "TEL", "tipo": "telhado", "comprimento_m": 8, "largura_m": 6,
         "inclinacao_graus": 30},
        {"id": "DECK", "tipo": "deck", "comprimento_m": 4, "largura_m": 3},
    ]}
    chief = chief_rebuild(projeto, chief_defaults, overrides=[{
        "acao": "adicionar",
        "membro": {"id": "MANUAL-REFORCO", "elemento": "P1",
                   "tipo": "reforco_manual", "comprimento_m": 2.8,
                   "secao": "45x90mm ensaio", "posicao_m": 4.0}}])

    medeek = medeek_projeto({
        "parede": {"itens": [
            {"id": "M1", "categoria": "montantes", "unidade": "un",
             "quantidade": 40},
            {"id": "FAB", "categoria": "painel_fabricante", "unidade": "un",
             "quantidade": 2, "fabricante": True}]},
        "trelica": {"itens": [{"id": "T1", "categoria": "trelicas",
                               "unidade": "un", "quantidade": 9}]},
        "piso": {"itens": [{"id": "P1", "categoria": "barrotes",
                            "unidade": "un", "quantidade": 22}]},
        "fundacao": {"pecas_concreto": [
            {"comprimento_m": 8, "largura_m": 6, "altura_m": 0.12},
            {"comprimento_m": 28, "largura_m": 0.3, "altura_m": 0.5}],
            "linhas_ancoragem": [{"comprimento_m": 28}]},
        "projeto": {"itens": []},
    }, {"nome_projeto": "casa ensaio",
        "fundacao": {**fonte, "armadura_kg_m3": 70,
                     "ancoragem_espacamento_m": 1.4},
        "grade": {**fonte, "comprimento_m": 8, "largura_m": 6,
                  "espacamento_m": 2.0}})

    plan7 = plan7_modelo({
        "pavimentos": [
            {"id": "TERREO", "nivel_m": 0, "altura_m": 2.8,
             "ambientes": [
                 {"id": "SALA", "poligono_m": [[0, 0], [5, 0], [5, 6], [0, 6]]},
                 {"id": "QUARTO", "poligono_m": [[5, 0], [8, 0], [8, 6], [5, 6]]}],
             "paredes": [
                 {"id": "EXT1", "comprimento_m": 8, "camadas": [
                     {"nome": "revestimento", "espessura_m": 0.02},
                     {"nome": "frame_isolante", "espessura_m": 0.09},
                     {"nome": "placa_interna", "espessura_m": 0.0125}]},
                 {"id": "EXT2", "comprimento_m": 6, "camadas": [
                     {"nome": "revestimento", "espessura_m": 0.02},
                     {"nome": "frame_isolante", "espessura_m": 0.09},
                     {"nome": "placa_interna", "espessura_m": 0.0125}]}]},
            {"id": "MEZANINO", "nivel_m": 2.8, "altura_m": 2.4,
             "ambientes": [{"id": "ESTUDIO",
                            "poligono_m": [[0, 0], [4, 0], [4, 6], [0, 6]]}],
             "paredes": []},
        ],
        "telhado": {"contorno_m": [[0, 0], [8, 0], [8, 6], [0, 6]],
                    "inclinacao_graus": 30},
        "objetos": [{"id": "OBJ-SEM-LICENCA"}],
    })

    camadas = [
        {"nome": "placa_externa_ensaio", "espessura_m": 0.012,
         "condutividade_w_mk": 0.13, "sd_m": 0.6, **fonte},
        {"nome": "isolante_cavidade_ensaio", "espessura_m": 0.09,
         "condutividade_w_mk": 0.04, "sd_m": 0.09, "cavidade": True, **fonte},
        {"nome": "placa_interna_ensaio", "espessura_m": 0.0125,
         "condutividade_w_mk": 0.25, "sd_m": 0.125, **fonte},
    ]
    wood = wood_parede(
        {"comprimento_m": 8, "altura_inicio_m": 2.8, "altura_fim_m": 2.8,
         "cumeeira": {"posicao_m": 4, "altura_m": 4.2},
         "aberturas": [{"id": "J1", "inicio_m": 1.2, "largura_m": 1.5,
                        "altura_m": 1.2, "peitoril_m": 1.0}]},
        camadas,
        {"frame": {**fonte, "espacamento_m": 0.6,
                   "largura_montante_m": 0.045, "painel_max_m": 4.0},
         "chapa": {**fonte, "largura_m": 1.2, "altura_m": 2.4,
                   "tolerancia_junta_m": 0.01},
         "termica": {**fonte, "rsi_m2k_w": 0.13, "rse_m2k_w": 0.04,
                     "condutividade_madeira_w_mk": 0.13,
                     "fracao_guias_vergas": 0.05},
         "clima": {**fonte, "temp_interna_c": 22, "temp_externa_c": 5,
                   "ur_interna": 0.55, "ur_externa": 0.8},
         "estoque": {**fonte, "comprimentos_m": [3.0, 4.2, 6.0],
                     "kerf_m": 0.003}})
    return {"chief": chief, "medeek": medeek, "plan7": plan7, "wood": wood}


def resumo():
    r = exemplo()
    return {
        "chief": {"pecas": r["chief"]["materiais"]["pecas"],
                  "metros_lineares": r["chief"]["materiais"]["metros_lineares"],
                  "manuais_preservados": r["chief"]["manuais_preservados"]},
        "medeek": {"linhas_estimativa": len(r["medeek"]["estimativa"]),
                   "eixos_grade": len(r["medeek"]["grade"]),
                   "quarentena": len(r["medeek"]["quarentena"]),
                   "estimativa": r["medeek"]["estimativa"]},
        "plan7": {"area_total_m2": r["plan7"]["area_total_m2"],
                  "ambientes": len(r["plan7"]["ambientes"]),
                  "paredes": len(r["plan7"]["paredes_2d"]),
                  "caixas_3d": len(r["plan7"]["caixas_3d"]),
                  "telhado": r["plan7"]["telhado"],
                  "quarentena": len(r["plan7"]["quarentena"])},
        "wood": {"totais": r["wood"]["totais"], "termica": r["wood"]["termica"],
                 "compra": {k: r["wood"]["compra_estoque"][k] for k in
                            ("qtd_barras", "estoque_total_m",
                             "cortes_total_m", "sobra_total_m")},
                 "condensacao_interfaces": sum(
                     i["condensacao_premissa"]
                     for i in r["wood"]["condensacao_glaser_premissa"])},
        "rt": None, "prefeitura": "NÃO APROVADO",
    }


if __name__ == "__main__":
    print(json.dumps(resumo(), ensure_ascii=False, indent=1))
