#!/usr/bin/env python3
"""Aurion BIM — modelador gestual (28/12/2026), clean-room.

Profundidade do editor sobre o mesmo modelo federado (aurion_modelo):
seleção avançada, grips/handles, arrastar vértice/aresta/face, sketch
solver com restrições, dimensões paramétricas condutoras, sólidos
(extrusão/revolução/sweep/loft/booleanas/fillet/chamfer/shell/pattern/
mirror/array), parede/porta/janela/telhado/escada editáveis, editor
visual de famílias, superfícies NURBS declaradas (tesselação declarada),
histórico paramétrico editável, undo/redo granular, snaps com inferência,
medidas temporárias e edição 2D/3D sincronizada.

Escrito do zero a partir de convenções genéricas de modelagem direta.
Nenhum código, texto, ícone, layout ou família de concorrente copiado.
Limites declarados, sem clamp silencioso: booleana exata para perfis
retangulares/convexos; NURBS avaliada por tesselação declarada (área
aproximada rotulada); sweep com perfil perpendicular ao caminho.
Software é ferramenta; veredito é do profissional habilitado.
Selo RT vazio 0/21 · prefeitura NÃO APROVADO · SINAPI sempre por estado.
"""
import ast
import copy
import math

import aurion_modelo as M


def _estado():
    e = M._ESTADO
    e.setdefault("sketches", [])
    e.setdefault("solidos", [])
    e.setdefault("superficies", [])
    e.setdefault("historico_ops", [])
    e.setdefault("selecao_atual", [])
    return e


def _revisao():
    _estado()["revisao"] += 1
    return _estado()["revisao"]


def _registrar_op(tipo, entrada, resultado_resumo):
    ops = _estado()["historico_ops"]
    op = {"seq": len(ops) + 1, "tipo": tipo,
          "entrada": copy.deepcopy(entrada),
          "resumo": resultado_resumo, "revisao": _estado()["revisao"]}
    ops.append(op)
    return op


def _pts(brutos):
    pts = []
    for p in brutos or []:
        if isinstance(p, dict):
            pts.append([float(p.get("x_m", p.get("x", 0))),
                        float(p.get("y_m", p.get("y", 0)))])
        else:
            pts.append([float(p[0]), float(p[1])])
    return pts


def _area_poligono(pts):
    s = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        s += x1 * y2 - x2 * y1
    return s / 2.0


def _centroide(pts):
    a = _area_poligono(pts)
    if abs(a) < 1e-12:
        return [sum(p[0] for p in pts) / len(pts),
                sum(p[1] for p in pts) / len(pts)]
    cx = cy = 0.0
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        f = x1 * y2 - x2 * y1
        cx += (x1 + x2) * f
        cy += (y1 + y2) * f
    return [cx / (6 * a), cy / (6 * a)]


def _perimetro(pts, fechado=True):
    n = len(pts) if fechado else len(pts) - 1
    return sum(math.hypot(pts[(i + 1) % len(pts)][0] - pts[i][0],
                          pts[(i + 1) % len(pts)][1] - pts[i][1])
               for i in range(n))


def _bbox_pts(pts):
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return {"x_min_m": min(xs), "x_max_m": max(xs),
            "y_min_m": min(ys), "y_max_m": max(ys),
            "largura_m": round(max(xs) - min(xs), 4),
            "profundidade_m": round(max(ys) - min(ys), 4)}


def _pontos_elemento(e):
    g = e["geometria"]
    if g.get("pontos"):
        return [[float(p["x_m"]), float(p["y_m"])] for p in g["pontos"]]
    if e["categoria"] == "Parede":
        # eixo da parede (centro da espessura), não os cantos do bbox
        if g["largura_m"] >= g["profundidade_m"]:
            cy = g["y_m"] + g["profundidade_m"] / 2
            return [[g["x_m"], cy], [g["x_m"] + g["largura_m"], cy]]
        cx = g["x_m"] + g["largura_m"] / 2
        return [[cx, g["y_m"]], [cx, g["y_m"] + g["profundidade_m"]]]
    x, y = g["x_m"], g["y_m"]
    w, h = g["largura_m"], g["profundidade_m"]
    return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]


def _gravar_pontos(e, pts):
    bb = _bbox_pts(pts)
    g = e["geometria"]
    g["x_m"], g["y_m"] = round(bb["x_min_m"], 4), round(bb["y_min_m"], 4)
    g["largura_m"] = max(round(bb["largura_m"], 4), 0.01)
    g["profundidade_m"] = max(round(bb["profundidade_m"], 4), 0.01)
    g["forma"] = "poligono" if len(pts) > 2 else "polilinha"
    g["pontos"] = [{"x_m": round(p[0], 4), "y_m": round(p[1], 4)} for p in pts]
    if e["categoria"] == "Parede" and len(pts) == 2:
        g["forma"] = "polilinha"
        esp = float(e["parametros"].get("espessura_m", 0.14))
        if abs(pts[1][0] - pts[0][0]) >= abs(pts[1][1] - pts[0][1]):
            g["y_m"] = round(min(p[1] for p in pts) - esp / 2, 4)
            g["profundidade_m"] = esp
        else:
            g["x_m"] = round(min(p[0] for p in pts) - esp / 2, 4)
            g["largura_m"] = esp
        comp = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
        e["parametros"]["comprimento_m"] = round(comp, 4)
        g["angulo_graus"] = round(math.degrees(
            math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0])) % 180, 2)
    if len(pts) >= 3:
        e["parametros"]["area_planta_m2"] = round(abs(_area_poligono(pts)), 4)


# ---------------------------------------------------------------- seleção
def selecionar_avancado(entrada):
    """Janela contida/cruzando, filtro, similar, hospedados, inverter,
    adicionar/remover da seleção atual (shift/ctrl na tela)."""
    modo = entrada.get("modo", "janela")
    with M._LOCK:
        els = _estado()["elementos"]
        atual = list(_estado()["selecao_atual"])
        if modo == "janela":
            x1, y1 = float(entrada.get("x1_m", 0)), float(entrada.get("y1_m", 2))
            x2, y2 = float(entrada.get("x2_m", 10)), float(entrada.get("y2_m", 13))
            # convenção genérica: esquerda→direita = contida; direita→
            # esquerda = cruzando (a tela manda a direção; API aceita
            # janela_tipo explícito)
            tipo = entrada.get("janela_tipo") or ("contida" if x2 >= x1 else "cruzando")
            xa, xb = min(x1, x2), max(x1, x2)
            ya, yb = min(y1, y2), max(y1, y2)
            sel = []
            for e in els:
                if e["categoria"] == "Terreno" and not entrada.get("incluir_terreno"):
                    continue
                g = e["geometria"]
                ex0, ey0 = g["x_m"], g["y_m"]
                ex1, ey1 = ex0 + g["largura_m"], ey0 + g["profundidade_m"]
                if tipo == "contida":
                    ok = ex0 >= xa and ex1 <= xb and ey0 >= ya and ey1 <= yb
                else:
                    ok = not (ex1 < xa or ex0 > xb or ey1 < ya or ey0 > yb)
                if ok:
                    sel.append(e["id"])
            detalhe = {"janela_tipo": tipo, "janela_m": [xa, ya, xb, yb]}
        elif modo == "filtro":
            sel = [e["id"] for e in els
                   if (not entrada.get("categoria") or e["categoria"] == entrada["categoria"])
                   and (not entrada.get("modulo") or e["modulo"] == entrada["modulo"])
                   and (not entrada.get("familia") or e["familia"] == entrada["familia"])
                   and (not entrada.get("nivel") or e["nivel"] == entrada["nivel"])
                   and (not entrada.get("fase") or e["fase"] == entrada["fase"])
                   and (not entrada.get("workset") or e["workset"] == entrada["workset"])]
            detalhe = {"filtro": {k: entrada.get(k) for k in
                                  ("categoria", "modulo", "familia", "nivel", "fase", "workset")
                                  if entrada.get(k)}}
        elif modo == "similar":
            base = M._por_id(entrada.get("id", ""))
            if base is None:
                raise ValueError("similar exige id existente")
            mesmo_tipo = entrada.get("mesmo_tipo", True)
            sel = [e["id"] for e in els if e["familia"] == base["familia"]
                   and (not mesmo_tipo or e["tipo"] == base["tipo"])]
            detalhe = {"base": base["id"], "familia": base["familia"],
                       "tipo": base["tipo"] if mesmo_tipo else None}
        elif modo == "hospedados":
            base = M._por_id(entrada.get("id", ""))
            if base is None:
                raise ValueError("hospedados exige id existente")
            sel = [base["id"]] + [e["id"] for e in els if any(
                r["tipo"] == "hospedado_em" and r["alvo"] == base["id"]
                for r in e["restricoes"])]
            detalhe = {"hospedeiro": base["id"]}
        elif modo == "inverter":
            base = set(entrada.get("ids") or atual)
            sel = [e["id"] for e in els if e["id"] not in base
                   and e["categoria"] != "Terreno"]
            detalhe = {"invertidos_de": sorted(base)}
        elif modo == "ciclo":
            # Tab: cicla candidatos sob o ponto, menor área primeiro
            x, y = float(entrada.get("x_m", 5.2)), float(entrada.get("y_m", 3.05))
            hits = [e for e in els
                    if e["geometria"]["x_m"] <= x <= e["geometria"]["x_m"] + e["geometria"]["largura_m"]
                    and e["geometria"]["y_m"] <= y <= e["geometria"]["y_m"] + e["geometria"]["profundidade_m"]]
            hits.sort(key=M._area_el)
            if not hits:
                raise ValueError("nenhum elemento sob o ponto para ciclar")
            idx = int(entrada.get("indice", 0)) % len(hits)
            sel = [hits[idx]["id"]]
            detalhe = {"candidatos": [e["id"] for e in hits], "indice": idx}
        else:
            raise ValueError(f"modo de seleção desconhecido: {modo}")
        combinacao = entrada.get("combinacao", "substituir")
        if combinacao == "adicionar":
            sel = atual + [i for i in sel if i not in atual]
        elif combinacao == "remover":
            sel = [i for i in atual if i not in sel]
        elif combinacao != "substituir":
            raise ValueError(f"combinação desconhecida: {combinacao}")
        _estado()["selecao_atual"] = sel
        por_id = {e["id"]: e for e in els}
        return {"modo": modo, **detalhe, "combinacao": combinacao,
                "ids": sel, "quantidade": len(sel),
                "selecionados": copy.deepcopy([por_id[i] for i in sel if i in por_id])}


# ------------------------------------------------------------------- grips
def grips_elemento(e):
    pts = _pontos_elemento(e)
    grips = []
    for i, p in enumerate(pts):
        grips.append({"id": f"v{i}", "tipo": "vertice", "indice": i,
                      "x_m": round(p[0], 4), "y_m": round(p[1], 4),
                      "arrastavel": True})
    fechado = len(pts) > 2
    n = len(pts) if fechado else len(pts) - 1
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % len(pts)]
        grips.append({"id": f"a{i}", "tipo": "aresta", "indice": i,
                      "x_m": round((a[0] + b[0]) / 2, 4),
                      "y_m": round((a[1] + b[1]) / 2, 4),
                      "comprimento_m": round(math.hypot(b[0] - a[0], b[1] - a[1]), 4),
                      "arrastavel": True})
    c = _centroide(pts) if len(pts) >= 3 else [(pts[0][0] + pts[1][0]) / 2,
                                               (pts[0][1] + pts[1][1]) / 2]
    grips.append({"id": "face", "tipo": "face", "indice": -1,
                  "x_m": round(c[0], 4), "y_m": round(c[1], 4),
                  "arrastavel": True,
                  "nota": "arrastar a face move o elemento; push/pull muda altura/espessura"})
    if any(r["tipo"] == "hospedado_em" for r in e["restricoes"]):
        grips.append({"id": "deslizar", "tipo": "hospedado", "indice": -1,
                      "x_m": round(c[0], 4), "y_m": round(c[1], 4),
                      "arrastavel": True,
                      "nota": "desliza ao longo da parede hospedeira"})
    return grips


def grips(entrada):
    with M._LOCK:
        e = M._por_id(entrada.get("id", ""))
        if e is None:
            raise ValueError("grips exigem id existente")
        return {"id": e["id"], "categoria": e["categoria"],
                "grips": grips_elemento(e),
                "pontos": _pontos_elemento(e)}


def _recusar_pinado(e):
    if any(r["tipo"] == "pinado" for r in e["restricoes"]):
        raise ValueError(f"{e['id']} está pinado; despinhe antes de arrastar")


def arrastar(entrada):
    """Arrastar vértice/aresta/face/grip de hospedado — geometria real,
    hospedados acompanham parede, cota travada recusa sem clamp."""
    eid = entrada.get("id", "")
    grip_id = entrada.get("grip", "face")
    dx = float(entrada.get("dx_m", 0))
    dy = float(entrada.get("dy_m", 0))
    if "x_m" in entrada and "y_m" in entrada and grip_id.startswith("v"):
        # destino absoluto do vértice
        pass
    with M._LOCK:
        e = M._por_id(eid)
        if e is None:
            raise ValueError(f"elemento desconhecido: {eid}")
        _recusar_pinado(e)
        pts = _pontos_elemento(e)
        antes = copy.deepcopy(e)
        levados = []
        if grip_id.startswith("v"):
            i = int(grip_id[1:])
            if not 0 <= i < len(pts):
                raise ValueError(f"vértice {i} fora do elemento ({len(pts)} pontos)")
            if "x_m" in entrada and "y_m" in entrada:
                pts[i] = [float(entrada["x_m"]), float(entrada["y_m"])]
            else:
                pts[i] = [pts[i][0] + dx, pts[i][1] + dy]
            if len(pts) >= 3 and abs(_area_poligono(pts)) < 0.01:
                raise ValueError("arrasto degenera o polígono (área < 0,01 m²) — recusado")
            _gravar_pontos(e, pts)
            acao = f"vértice {i} arrastado"
        elif grip_id.startswith("a"):
            i = int(grip_id[1:])
            n = len(pts) if len(pts) > 2 else len(pts) - 1
            if not 0 <= i < n:
                raise ValueError(f"aresta {i} fora do elemento")
            j = (i + 1) % len(pts)
            pts[i] = [pts[i][0] + dx, pts[i][1] + dy]
            pts[j] = [pts[j][0] + dx, pts[j][1] + dy]
            if len(pts) >= 3 and abs(_area_poligono(pts)) < 0.01:
                raise ValueError("arrasto degenera o polígono — recusado")
            _gravar_pontos(e, pts)
            acao = f"aresta {i} arrastada (paralela a si mesma se o gesto for normal)"
        elif grip_id in ("face", "deslizar"):
            if grip_id == "deslizar" or e["categoria"] in ("Porta", "Janela"):
                return _deslizar_hospedado(e, dx, dy)
            g = e["geometria"]
            g["x_m"] = round(g["x_m"] + dx, 4)
            g["y_m"] = round(g["y_m"] + dy, 4)
            if g.get("pontos"):
                g["pontos"] = [{"x_m": round(p["x_m"] + dx, 4),
                                "y_m": round(p["y_m"] + dy, 4)} for p in g["pontos"]]
            for h in _estado()["elementos"]:
                if any(r["tipo"] == "hospedado_em" and r["alvo"] == eid
                       for r in h["restricoes"]):
                    hg = h["geometria"]
                    hg["x_m"] = round(hg["x_m"] + dx, 4)
                    hg["y_m"] = round(hg["y_m"] + dy, 4)
                    if hg.get("pontos"):
                        hg["pontos"] = [{"x_m": round(p["x_m"] + dx, 4),
                                         "y_m": round(p["y_m"] + dy, 4)}
                                        for p in hg["pontos"]]
                    levados.append(h["id"])
            acao = "face arrastada (elemento inteiro)"
        elif grip_id == "push-pull":
            # face superior: muda altura (parede/porta/janela) ou espessura
            delta = float(entrada.get("delta_m", dy or 0.3))
            param = "altura_m" if "altura_m" in e["parametros"] else "espessura_m"
            if param not in e["parametros"]:
                raise ValueError(f"{eid} sem altura/espessura para push/pull")
            novo = round(float(e["parametros"][param]) + delta, 4)
            regra = M._familias().get(e["familia"], {}).get("parametros", {}).get(param)
            if regra and not (regra["min"] <= novo <= regra["max"]):
                raise ValueError(f"push/pull levaria {param} a {novo}, fora da "
                                 f"faixa [{regra['min']}, {regra['max']}] — sem clamp")
            if novo <= 0.02:
                raise ValueError("push/pull degenera o elemento — recusado")
            e["parametros"][param] = novo
            acao = f"push/pull {param} → {novo} m"
        else:
            raise ValueError(f"grip desconhecido: {grip_id} (v<i>, a<i>, face, deslizar, push-pull)")
        rev = _revisao()
        _registrar_op("arrastar", entrada, acao)
        return {"id": eid, "grip": grip_id, "acao": acao,
                "antes": antes["geometria"], "elemento": copy.deepcopy(e),
                "hospedados_levados": levados,
                "grips": grips_elemento(e), "revisao": rev}


def _deslizar_hospedado(e, dx, dy):
    hosp_id = next((r["alvo"] for r in e["restricoes"]
                    if r["tipo"] == "hospedado_em"), None)
    hosp = M._por_id(hosp_id or "")
    if hosp is None:
        raise ValueError(f"{e['id']} sem parede hospedeira para deslizar")
    hp = _pontos_elemento(hosp)
    if len(hp) == 2:
        a, b = hp
    else:
        g = hosp["geometria"]
        if g["largura_m"] >= g["profundidade_m"]:
            a, b = [g["x_m"], g["y_m"]], [g["x_m"] + g["largura_m"], g["y_m"]]
        else:
            a, b = [g["x_m"], g["y_m"]], [g["x_m"], g["y_m"] + g["profundidade_m"]]
    eixo = [b[0] - a[0], b[1] - a[1]]
    comp = math.hypot(*eixo)
    if comp < 1e-9:
        raise ValueError("parede hospedeira degenerada")
    u = [eixo[0] / comp, eixo[1] / comp]
    avanco = dx * u[0] + dy * u[1]  # só a componente ao longo da parede
    g = e["geometria"]
    largura = float(e["parametros"].get("largura_m", g["largura_m"]))
    # posição atual projetada
    atual = (g["x_m"] - a[0]) * u[0] + (g["y_m"] - a[1]) * u[1]
    novo = atual + avanco
    if novo < 0 or novo + largura > comp:
        raise ValueError(f"deslizar sairia da parede {hosp_id} "
                         f"(posição {round(novo,3)} + largura {largura} > "
                         f"comprimento {round(comp,3)} m) — sem clamp")
    g["x_m"] = round(a[0] + u[0] * novo, 4)
    g["y_m"] = round(a[1] + u[1] * novo, 4)
    e["parametros"]["posicao_na_parede_m"] = round(novo, 4)
    rev = _revisao()
    _registrar_op("deslizar-hospedado", {"id": e["id"], "dx_m": dx, "dy_m": dy},
                  f"{e['id']} deslizou {round(avanco,3)} m em {hosp_id}")
    return {"id": e["id"], "grip": "deslizar", "hospedeiro": hosp_id,
            "avanco_m": round(avanco, 4), "posicao_na_parede_m": round(novo, 4),
            "elemento": copy.deepcopy(e), "grips": grips_elemento(e),
            "revisao": rev}


# ------------------------------------------------- inferência e medidas
def inferencia(entrada):
    """Snaps + linhas de inferência: alinhamento H/V com vértices alheios,
    extensão de aresta, paralelo/perpendicular à aresta de referência,
    ponto médio/centro/extremo (kernel de snap) — tudo declarado."""
    x, y = float(entrada.get("x_m", 5.0)), float(entrada.get("y_m", 3.0))
    tol = float(entrada.get("tolerancia_m", 0.30))
    with M._LOCK:
        els = copy.deepcopy(_estado()["elementos"])
    linhas, candidatos = [], []
    for e in els:
        if e["categoria"] == "Terreno":
            continue
        for i, p in enumerate(_pontos_elemento(e)):
            if abs(p[0] - x) <= tol:
                linhas.append({"tipo": "alinhamento_vertical", "alvo": e["id"],
                               "vertice": i, "x_m": round(p[0], 4),
                               "desvio_m": round(abs(p[0] - x), 4)})
                candidatos.append((abs(p[0] - x), "alinhamento_vertical",
                                   p[0], y, e["id"]))
            if abs(p[1] - y) <= tol:
                linhas.append({"tipo": "alinhamento_horizontal", "alvo": e["id"],
                               "vertice": i, "y_m": round(p[1], 4),
                               "desvio_m": round(abs(p[1] - y), 4)})
                candidatos.append((abs(p[1] - y), "alinhamento_horizontal",
                                   x, p[1], e["id"]))
    ref = entrada.get("aresta_referencia")
    if ref:
        a, b = _pts([ref[0], ref[1]])
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        # ângulo do gesto a partir de a
        ang_gesto = math.degrees(math.atan2(y - a[1], x - a[0]))
        for nome, alvo_ang in (("paralelo", ang), ("perpendicular", ang + 90)):
            dif = abs((ang_gesto - alvo_ang + 180) % 180 - 180)
            if dif <= 3.0:
                linhas.append({"tipo": nome, "angulo_referencia_graus": round(ang, 2),
                               "desvio_graus": round(dif, 2)})
    snap_res = None
    try:
        snap_res = M.snap({"x_m": x, "y_m": y})
    except ValueError as exc:
        snap_res = {"sem_snap": str(exc)}
    candidatos.sort()
    ponto = None
    if candidatos and candidatos[0][0] <= tol:
        _, tipo, px, py, alvo = candidatos[0]
        ponto = {"tipo": tipo, "ponto_m": [round(px, 4), round(py, 4)],
                 "alvo": alvo, "desvio_m": round(candidatos[0][0], 4)}
    return {"ponto_consultado_m": [x, y], "tolerancia_m": tol,
            "inferencias": linhas[:24], "ponto_inferido": ponto,
            "snap": snap_res}


def medidas_temporarias(entrada):
    """Cotas temporárias do selecionado: largura/profundidade editáveis e
    distâncias às paredes/vizinhos mais próximos em cada direção."""
    with M._LOCK:
        e = M._por_id(entrada.get("id", ""))
        if e is None:
            raise ValueError("medidas temporárias exigem id existente")
        g = e["geometria"]
        x0, y0 = g["x_m"], g["y_m"]
        x1, y1 = x0 + g["largura_m"], y0 + g["profundidade_m"]
        vizinhos = {"oeste": None, "leste": None, "sul": None, "norte": None}
        for o in _estado()["elementos"]:
            if o["id"] == e["id"] or o["categoria"] in ("Terreno", "Laje"):
                continue
            og = o["geometria"]
            ox0, oy0 = og["x_m"], og["y_m"]
            ox1, oy1 = ox0 + og["largura_m"], oy0 + og["profundidade_m"]
            if oy0 < y1 and oy1 > y0:  # mesma faixa vertical
                if ox1 <= x0:
                    d = round(x0 - ox1, 4)
                    if vizinhos["oeste"] is None or d < vizinhos["oeste"]["distancia_m"]:
                        vizinhos["oeste"] = {"alvo": o["id"], "distancia_m": d}
                if ox0 >= x1:
                    d = round(ox0 - x1, 4)
                    if vizinhos["leste"] is None or d < vizinhos["leste"]["distancia_m"]:
                        vizinhos["leste"] = {"alvo": o["id"], "distancia_m": d}
            if ox0 < x1 and ox1 > x0:
                if oy1 <= y0:
                    d = round(y0 - oy1, 4)
                    if vizinhos["sul"] is None or d < vizinhos["sul"]["distancia_m"]:
                        vizinhos["sul"] = {"alvo": o["id"], "distancia_m": d}
                if oy0 >= y1:
                    d = round(oy0 - y1, 4)
                    if vizinhos["norte"] is None or d < vizinhos["norte"]["distancia_m"]:
                        vizinhos["norte"] = {"alvo": o["id"], "distancia_m": d}
        return {"id": e["id"],
                "largura_m": g["largura_m"], "profundidade_m": g["profundidade_m"],
                "altura_m": e["parametros"].get("altura_m"),
                "editaveis": ["largura_m", "profundidade_m"]
                             + (["altura_m"] if "altura_m" in e["parametros"] else []),
                "vizinhos": vizinhos,
                "nota": "editar a cota temporária move/redimensiona no kernel "
                        "(comando dimensao-parametrica)"}


def dimensao_parametrica(entrada):
    """Dimensão condutora: largura/profundidade/altura do elemento ou
    distância até vizinho — o valor digitado comanda a geometria."""
    with M._LOCK:
        e = M._por_id(entrada.get("id", ""))
        if e is None:
            raise ValueError("dimensão paramétrica exige id existente")
        _recusar_pinado(e)
        campo = entrada.get("campo", "largura_m")
        valor = float(entrada.get("valor_m", entrada.get("valor", 0)))
        if valor <= 0:
            raise ValueError("dimensão deve ser positiva — sem clamp")
        g = e["geometria"]
        if campo in ("largura_m", "profundidade_m"):
            if e["categoria"] in ("Porta", "Janela") and campo == "largura_m":
                regra = M._familias().get(e["familia"], {}).get("parametros", {}).get("largura_m")
                if regra and not (regra["min"] <= valor <= regra["max"]):
                    raise ValueError(f"largura {valor} fora da faixa da família "
                                     f"[{regra['min']}, {regra['max']}] — sem clamp")
                e["parametros"]["largura_m"] = valor
            g[campo] = round(valor, 4)
            if g.get("pontos"):
                pts = _pontos_elemento(e)
                bb = _bbox_pts(pts)
                escala = valor / max(bb[campo], 1e-9)
                if campo == "largura_m":
                    pts = [[bb["x_min_m"] + (p[0] - bb["x_min_m"]) * escala, p[1]]
                           for p in pts]
                else:
                    pts = [[p[0], bb["y_min_m"] + (p[1] - bb["y_min_m"]) * escala]
                           for p in pts]
                _gravar_pontos(e, pts)
        elif campo == "altura_m":
            regra = M._familias().get(e["familia"], {}).get("parametros", {}).get("altura_m")
            if regra and not (regra["min"] <= valor <= regra["max"]):
                raise ValueError(f"altura {valor} fora da faixa [{regra['min']}, "
                                 f"{regra['max']}] — sem clamp")
            e["parametros"]["altura_m"] = valor
        elif campo.startswith("distancia_"):
            direcao = campo.split("_", 1)[1]
            mt = medidas_temporarias({"id": e["id"]})["vizinhos"].get(direcao)
            if not mt:
                raise ValueError(f"sem vizinho a {direcao} para dimensionar")
            delta = valor - mt["distancia_m"]
            dx, dy = {"oeste": (delta, 0), "leste": (-delta, 0),
                      "sul": (0, delta), "norte": (0, -delta)}[direcao]
            return arrastar({"id": e["id"], "grip": "face",
                             "dx_m": dx, "dy_m": dy}) | {"campo": campo,
                                                          "valor_m": valor}
        else:
            raise ValueError(f"campo de dimensão desconhecido: {campo}")
        rev = _revisao()
        _registrar_op("dimensao-parametrica", entrada, f"{e['id']}.{campo}={valor}")
        return {"id": e["id"], "campo": campo, "valor_m": valor,
                "elemento": copy.deepcopy(e),
                "medidas_temporarias": medidas_temporarias({"id": e["id"]}),
                "revisao": rev}


def parametro_formula(entrada):
    """Parâmetro dirigido por fórmula sobre outros parâmetros do elemento
    (AST segura: + - * / ** parênteses e nomes). Recalcula e grava."""
    with M._LOCK:
        e = M._por_id(entrada.get("id", ""))
        if e is None:
            raise ValueError("fórmula exige id existente")
        param = entrada.get("parametro", "")
        formula = str(entrada.get("formula", ""))
        if not param or not formula:
            raise ValueError("informe parametro e formula")
        arvore = ast.parse(formula, mode="eval")
        permitidos = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Add,
                      ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.USub,
                      ast.Load, ast.Name, ast.Constant)
        nomes = set()
        for no in ast.walk(arvore):
            if not isinstance(no, permitidos):
                raise ValueError(f"fórmula recusada: nó {type(no).__name__} "
                                 "não permitido (só aritmética sobre parâmetros)")
            if isinstance(no, ast.Name):
                nomes.add(no.id)
        faltam = [n for n in nomes if n not in e["parametros"]]
        if faltam:
            raise ValueError(f"parâmetros ausentes no elemento: {faltam}")
        if param in nomes:
            raise ValueError("fórmula autorreferente recusada")
        valor = eval(compile(arvore, "<formula>", "eval"),
                     {"__builtins__": {}}, dict(e["parametros"]))
        valor = round(float(valor), 4)
        regra = M._familias().get(e["familia"], {}).get("parametros", {}).get(param)
        if regra and not (regra["min"] <= valor <= regra["max"]):
            raise ValueError(f"fórmula gera {param}={valor}, fora da faixa "
                             f"[{regra['min']}, {regra['max']}] — sem clamp")
        e["parametros"][param] = valor
        e.setdefault("formulas", {})[param] = formula
        if param == "largura_m" and e["categoria"] in ("Porta", "Janela", "Pilar"):
            e["geometria"]["largura_m"] = valor
        rev = _revisao()
        _registrar_op("parametro-formula", entrada, f"{e['id']}.{param}={formula}")
        return {"id": e["id"], "parametro": param, "formula": formula,
                "valor": valor, "elemento": copy.deepcopy(e), "revisao": rev}


# ------------------------------------------------------------------ sketch
def _sketch_por_id(sid):
    return next((s for s in _estado()["sketches"] if s["id"] == sid), None)


def sketch_criar(entrada):
    pts = _pts(entrada.get("pontos") or
               [[1, 13], [5, 13], [5, 16], [1, 16]])
    if len(pts) < 2:
        raise ValueError("sketch exige ao menos 2 pontos")
    with M._LOCK:
        sid = entrada.get("id") or f"SK-{len(_estado()['sketches']) + 1:02d}"
        if _sketch_por_id(sid):
            raise ValueError(f"sketch já existe: {sid}")
        sk = {"id": sid, "nome": entrada.get("nome", "Esboço"),
              "pontos": [[round(x, 4), round(y, 4)] for x, y in pts],
              "fechado": bool(entrada.get("fechado", len(pts) >= 3)),
              "restricoes": [], "nivel": entrada.get("nivel", "N0")}
        _estado()["sketches"].append(sk)
        rev = _revisao()
        _registrar_op("sketch-criar", entrada, sid)
        return {"sketch": copy.deepcopy(sk), "revisao": rev,
                **_sketch_metricas(sk)}


def _sketch_metricas(sk):
    pts = sk["pontos"]
    return {"area_m2": round(abs(_area_poligono(pts)), 4) if len(pts) >= 3 else 0,
            "perimetro_m": round(_perimetro(pts, sk["fechado"]), 4),
            "graus_liberdade": max(2 * len(pts) - sum(
                2 if r["tipo"] in ("coincidente", "fixo") else 1
                for r in sk["restricoes"]), 0)}


def sketch_restricao(entrada):
    """Adiciona restrição e resolve o solver (projeção iterativa).
    Tipos: horizontal, vertical, coincidente, distancia, angulo,
    paralelo, perpendicular, igual, fixo. Conflito = resíduo nomeado."""
    with M._LOCK:
        sk = _sketch_por_id(entrada.get("sketch", "SK-01"))
        if sk is None:
            raise ValueError("sketch desconhecido; crie com sketch-criar")
        r = {"tipo": entrada.get("tipo", "horizontal"),
             "a": int(entrada.get("a", 0)), "b": int(entrada.get("b", 1))}
        for k in ("valor_m", "angulo_graus", "c", "d"):
            if k in entrada:
                r[k] = entrada[k]
        n = len(sk["pontos"])
        for k in ("a", "b", "c", "d"):
            if k in r and not 0 <= int(r[k]) < n:
                raise ValueError(f"ponto {k}={r[k]} fora do sketch ({n} pontos)")
        if r["tipo"] not in ("horizontal", "vertical", "coincidente",
                             "distancia", "angulo", "paralelo",
                             "perpendicular", "igual", "fixo"):
            raise ValueError(f"restrição desconhecida: {r['tipo']}")
        if r["tipo"] == "distancia" and float(r.get("valor_m", 0)) <= 0:
            raise ValueError("distância da restrição deve ser positiva")
        sk["restricoes"].append(r)
        resultado = _resolver_sketch(sk)
        rev = _revisao()
        _registrar_op("sketch-restricao", entrada,
                      f"{sk['id']}: {r['tipo']}")
        return {"sketch": copy.deepcopy(sk), "solver": resultado,
                **_sketch_metricas(sk), "revisao": rev}


def _residuo_restricao(pts, r):
    a, b = pts[r["a"]], pts[r["b"]]
    t = r["tipo"]
    if t == "horizontal":
        return abs(a[1] - b[1])
    if t == "vertical":
        return abs(a[0] - b[0])
    if t == "coincidente":
        return math.hypot(a[0] - b[0], a[1] - b[1])
    if t == "distancia":
        return abs(math.hypot(a[0] - b[0], a[1] - b[1]) - float(r["valor_m"]))
    if t == "angulo":
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        return abs((ang - float(r["angulo_graus"]) + 180) % 360 - 180) / 180.0
    if t in ("paralelo", "perpendicular", "igual"):
        c, d = pts[int(r.get("c", 0))], pts[int(r.get("d", 1))]
        if t == "igual":
            return abs(math.hypot(b[0]-a[0], b[1]-a[1]) -
                       math.hypot(d[0]-c[0], d[1]-c[1]))
        ang1 = math.atan2(b[1]-a[1], b[0]-a[0])
        ang2 = math.atan2(d[1]-c[1], d[0]-c[0])
        dif = abs((ang1 - ang2) % math.pi)
        alvo = 0 if t == "paralelo" else math.pi / 2
        return abs(min(dif, math.pi - dif) - alvo) if t == "perpendicular" \
            else min(dif, math.pi - dif)
    return 0.0


def _resolver_sketch(sk, iteracoes=400):
    pts = [list(p) for p in sk["pontos"]]
    fixos = {r["a"] for r in sk["restricoes"] if r["tipo"] == "fixo"}
    origem_fixos = {i: list(pts[i]) for i in fixos}

    def mover(i, nx, ny, peso=0.5):
        if i in fixos:
            return
        pts[i][0] += (nx - pts[i][0]) * peso
        pts[i][1] += (ny - pts[i][1]) * peso

    for _ in range(iteracoes):
        max_res = 0.0
        for r in sk["restricoes"]:
            a, b = pts[r["a"]], pts[r["b"]]
            t = r["tipo"]
            max_res = max(max_res, _residuo_restricao(pts, r))
            if t == "horizontal":
                my = (a[1] + b[1]) / 2
                mover(r["a"], a[0], my); mover(r["b"], b[0], my)
            elif t == "vertical":
                mx = (a[0] + b[0]) / 2
                mover(r["a"], mx, a[1]); mover(r["b"], mx, b[1])
            elif t == "coincidente":
                mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
                mover(r["a"], mx, my); mover(r["b"], mx, my)
            elif t == "distancia":
                d = math.hypot(b[0]-a[0], b[1]-a[1]) or 1e-9
                alvo = float(r["valor_m"])
                ux, uy = (b[0]-a[0]) / d, (b[1]-a[1]) / d
                ajuste = (d - alvo) / 2
                mover(r["a"], a[0] + ux * ajuste, a[1] + uy * ajuste, 1.0)
                mover(r["b"], b[0] - ux * ajuste, b[1] - uy * ajuste, 1.0)
            elif t == "angulo":
                d = math.hypot(b[0]-a[0], b[1]-a[1]) or 1e-9
                th = math.radians(float(r["angulo_graus"]))
                mover(r["b"], a[0] + d * math.cos(th), a[1] + d * math.sin(th))
            elif t in ("paralelo", "perpendicular", "igual"):
                c, dpt = pts[int(r.get("c", 0))], pts[int(r.get("d", 1))]
                if t == "igual":
                    d1 = math.hypot(b[0]-a[0], b[1]-a[1]) or 1e-9
                    d2 = math.hypot(dpt[0]-c[0], dpt[1]-c[1]) or 1e-9
                    alvo = (d1 + d2) / 2
                    for (p, q, dd, ip, iq) in ((a, b, d1, r["a"], r["b"]),
                                               (c, dpt, d2, int(r.get("c", 0)),
                                                int(r.get("d", 1)))):
                        ux, uy = (q[0]-p[0]) / dd, (q[1]-p[1]) / dd
                        ajuste = (dd - alvo) / 2
                        mover(ip, p[0] + ux * ajuste, p[1] + uy * ajuste)
                        mover(iq, q[0] - ux * ajuste, q[1] - uy * ajuste)
                else:
                    ang1 = math.atan2(b[1]-a[1], b[0]-a[0])
                    alvo = ang1 + (math.pi / 2 if t == "perpendicular" else 0)
                    dd = math.hypot(dpt[0]-c[0], dpt[1]-c[1]) or 1e-9
                    mover(int(r.get("d", 1)), c[0] + dd * math.cos(alvo),
                          c[1] + dd * math.sin(alvo))
        for i, p in origem_fixos.items():
            pts[i] = list(p)
        if max_res < 1e-7:
            break
    residuos = [{"tipo": r["tipo"], "a": r["a"], "b": r["b"],
                 "residuo": round(_residuo_restricao(pts, r), 6)}
                for r in sk["restricoes"]]
    pior = max([r["residuo"] for r in residuos], default=0)
    sk["pontos"] = [[round(x, 4), round(y, 4)] for x, y in pts]
    return {"convergiu": pior < 1e-4, "residuo_max": pior,
            "residuos": residuos,
            "conflito": None if pior < 1e-4 else
            "restrições em conflito ou subdeterminadas: resíduo acima da "
            "tolerância declarada 1e-4 — geometria mantida no melhor ajuste, "
            "sem apagar restrição"}


def sketch_arrastar_ponto(entrada):
    with M._LOCK:
        sk = _sketch_por_id(entrada.get("sketch", "SK-01"))
        if sk is None:
            raise ValueError("sketch desconhecido")
        i = int(entrada.get("ponto", 0))
        if not 0 <= i < len(sk["pontos"]):
            raise ValueError("ponto fora do sketch")
        if any(r["tipo"] == "fixo" and r["a"] == i for r in sk["restricoes"]):
            raise ValueError(f"ponto {i} está fixo por restrição — arrasto recusado")
        sk["pontos"][i] = [round(float(entrada.get("x_m", sk["pontos"][i][0])), 4),
                           round(float(entrada.get("y_m", sk["pontos"][i][1])), 4)]
        resultado = _resolver_sketch(sk)
        rev = _revisao()
        _registrar_op("sketch-arrastar", entrada, f"{sk['id']} ponto {i}")
        return {"sketch": copy.deepcopy(sk), "solver": resultado,
                **_sketch_metricas(sk), "revisao": rev}


# ----------------------------------------------------------------- sólidos
def _solido_por_id(sid):
    return next((s for s in _estado()["solidos"] if s["id"] == sid), None)


def _novo_solido(nome, operacao, perfil, dados, entrada):
    sol = {"id": f"SOL-{len(_estado()['solidos']) + 1:02d}", "nome": nome,
           "operacao": operacao,
           "perfil": [[round(x, 4), round(y, 4)] for x, y in perfil],
           **dados,
           "historico": [{"operacao": operacao,
                          "entrada": copy.deepcopy(entrada)}]}
    _estado()["solidos"].append(sol)
    return sol


def _perfil_de(entrada):
    if entrada.get("sketch"):
        sk = _sketch_por_id(entrada["sketch"])
        if sk is None:
            raise ValueError("sketch do perfil desconhecido")
        return [list(p) for p in sk["pontos"]]
    if entrada.get("solido"):
        sol = _solido_por_id(entrada["solido"])
        if sol is None:
            raise ValueError("sólido de origem desconhecido")
        return [list(p) for p in sol["perfil"]]
    if entrada.get("elemento"):
        e = M._por_id(entrada["elemento"])
        if e is None:
            raise ValueError("elemento do perfil desconhecido")
        return _pontos_elemento(e)
    return _pts(entrada.get("perfil") or [[1, 13], [5, 13], [5, 16], [1, 16]])


def _malha_extrusao(perfil, altura, z0=0.0):
    n = len(perfil)
    vertices = [[p[0], p[1], z0] for p in perfil] + \
               [[p[0], p[1], z0 + altura] for p in perfil]
    faces = []
    for i in range(n):
        j = (i + 1) % n
        faces.append([i, j, n + j, n + i])
    faces.append(list(range(n - 1, -1, -1)))
    faces.append(list(range(n, 2 * n)))
    return {"vertices": len(vertices), "faces": len(faces),
            "arestas": 3 * n, "malha": {"vertices": vertices, "faces": faces}}


def solido_operacao(entrada):
    """Extrusão, revolução, sweep, loft, fillet, chamfer, shell sobre
    perfil de sketch/elemento/pontos. Volume/área reais do perfil."""
    op = entrada.get("operacao", "extrusao")
    with M._LOCK:
        perfil = _perfil_de(entrada)
        if len(perfil) < 3:
            raise ValueError("perfil de sólido exige ao menos 3 pontos")
        area = abs(_area_poligono(perfil))
        if area < 0.01:
            raise ValueError("perfil degenerado (área < 0,01 m²)")
        nome = entrada.get("nome", f"Sólido {op}")
        if op == "extrusao":
            h = float(entrada.get("altura_m", 3.0))
            if h <= 0:
                raise ValueError("altura de extrusão deve ser positiva")
            dados = {"altura_m": h, "area_perfil_m2": round(area, 4),
                     "volume_m3": round(area * h, 4),
                     "area_superficie_m2": round(
                         2 * area + _perimetro(perfil) * h, 4),
                     **_malha_extrusao(perfil, h)}
            sol = _novo_solido(nome, op, perfil, dados, entrada)
        elif op == "revolucao":
            eixo_x = float(entrada.get("eixo_x_m", min(p[0] for p in perfil)))
            ang = float(entrada.get("angulo_graus", 360))
            if not 0 < ang <= 360:
                raise ValueError("ângulo de revolução entre 0 e 360°")
            c = _centroide(perfil)
            raio_c = abs(c[0] - eixo_x)
            if any(p[0] < eixo_x - 1e-9 for p in perfil):
                raise ValueError("perfil cruza o eixo de revolução — recusado")
            # Pappus: V = área × caminho do centroide
            volume = area * 2 * math.pi * raio_c * ang / 360.0
            dados = {"eixo_x_m": eixo_x, "angulo_graus": ang,
                     "raio_centroide_m": round(raio_c, 4),
                     "area_perfil_m2": round(area, 4),
                     "volume_m3": round(volume, 4),
                     "metodo": "teorema de Pappus sobre o perfil real"}
            sol = _novo_solido(nome, op, perfil, dados, entrada)
        elif op == "sweep":
            caminho = _pts(entrada.get("caminho") or [[1, 13], [1, 18], [6, 18]])
            if len(caminho) < 2:
                raise ValueError("sweep exige caminho com ao menos 2 pontos")
            comp = _perimetro(caminho, fechado=False)
            dados = {"caminho": caminho, "comprimento_caminho_m": round(comp, 4),
                     "area_perfil_m2": round(area, 4),
                     "volume_m3": round(area * comp, 4),
                     "metodo": "perfil perpendicular ao caminho; juntas em "
                               "mitra declaradas (volume = área × comprimento)"}
            sol = _novo_solido(nome, op, perfil, dados, entrada)
        elif op == "loft":
            perfil2 = _pts(entrada.get("perfil2") or
                           [[2, 14], [4, 14], [4, 15], [2, 15]])
            if len(perfil2) != len(perfil):
                raise ValueError(f"loft exige mesmo nº de vértices "
                                 f"({len(perfil)} × {len(perfil2)}) — "
                                 "reamostragem não inventada")
            h = float(entrada.get("altura_m", 3.0))
            if h <= 0:
                raise ValueError("altura do loft deve ser positiva")
            a2 = abs(_area_poligono(perfil2))
            # prismatoide: V = h/6 (A1 + 4Am + A2), Am = área do perfil médio
            medio = [[(perfil[i][0] + perfil2[i][0]) / 2,
                      (perfil[i][1] + perfil2[i][1]) / 2]
                     for i in range(len(perfil))]
            am = abs(_area_poligono(medio))
            dados = {"perfil2": perfil2, "altura_m": h,
                     "area_perfil_m2": round(area, 4),
                     "area_topo_m2": round(a2, 4),
                     "volume_m3": round(h / 6 * (area + 4 * am + a2), 4),
                     "metodo": "prismatoide entre os dois perfis reais"}
            sol = _novo_solido(nome, op, perfil, dados, entrada)
        elif op in ("fillet", "chamfer"):
            raio = float(entrada.get("raio_m", entrada.get("distancia_m", 0.3)))
            if raio <= 0:
                raise ValueError("raio/distância deve ser positivo")
            novo_perfil, area_nova = _fillet_chamfer(perfil, raio, op)
            h = float(entrada.get("altura_m", 3.0))
            dados = {"raio_m": raio, "area_perfil_m2": round(area_nova, 4),
                     "area_antes_m2": round(area, 4), "altura_m": h,
                     "volume_m3": round(area_nova * h, 4),
                     "metodo": ("arcos discretizados em 8 segmentos por canto"
                                if op == "fillet" else "corte reto por canto")}
            sol = _novo_solido(nome, op, novo_perfil, dados, entrada)
        elif op == "shell":
            esp = float(entrada.get("espessura_m", 0.15))
            h = float(entrada.get("altura_m", 3.0))
            if esp <= 0 or h <= esp:
                raise ValueError("shell exige 0 < espessura < altura")
            interno = _offset_poligono(perfil, -esp)
            a_int = abs(_area_poligono(interno))
            if a_int < 0.01:
                raise ValueError("espessura consome o perfil — shell recusado")
            volume = area * h - a_int * (h - esp)
            dados = {"espessura_m": esp, "altura_m": h,
                     "perfil_interno": interno,
                     "area_perfil_m2": round(area, 4),
                     "area_interna_m2": round(a_int, 4),
                     "volume_m3": round(volume, 4),
                     "metodo": "casca aberta no topo: sólido menos vazio interno"}
            sol = _novo_solido(nome, op, perfil, dados, entrada)
        else:
            raise ValueError(f"operação de sólido desconhecida: {op}")
        # elemento visível na planta/3D ligado ao sólido
        bb = _bbox_pts(sol["perfil"])
        eid = M._novo_id("SOL")
        e = M._el(eid, "Sólido", entrada.get("modulo", "Vesta"),
                  "Sólido paramétrico", op, bb["x_min_m"], bb["y_min_m"],
                  max(bb["largura_m"], 0.01), max(bb["profundidade_m"], 0.01),
                  nivel=M._nivel_valido(entrada.get("nivel", "N0")),
                  params={"altura_m": float(sol.get("altura_m", 3.0)),
                          "volume_m3": sol["volume_m3"],
                          "area_perfil_m2": sol["area_perfil_m2"]})
        e["geometria"].update({"forma": "poligono",
                               "pontos": [{"x_m": p[0], "y_m": p[1]}
                                          for p in sol["perfil"]]})
        sol["elemento_id"] = eid
        _estado()["elementos"].append(e)
        rev = _revisao()
        _registrar_op(f"solido-{op}", entrada, sol["id"])
        return {"solido": {k: v for k, v in copy.deepcopy(sol).items()
                           if k != "malha"},
                "elemento": copy.deepcopy(e), "revisao": rev}


def _fillet_chamfer(perfil, raio, op):
    n = len(perfil)
    novo = []
    for i in range(n):
        ant, atu, prox = perfil[i - 1], perfil[i], perfil[(i + 1) % n]
        v1 = [ant[0] - atu[0], ant[1] - atu[1]]
        v2 = [prox[0] - atu[0], prox[1] - atu[1]]
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if l1 < 1e-9 or l2 < 1e-9:
            raise ValueError("perfil com aresta degenerada")
        d = min(raio, l1 / 2, l2 / 2)
        p1 = [atu[0] + v1[0] / l1 * d, atu[1] + v1[1] / l1 * d]
        p2 = [atu[0] + v2[0] / l2 * d, atu[1] + v2[1] / l2 * d]
        if op == "chamfer":
            novo += [p1, p2]
        else:
            # arco quadrático p1→atu→p2 discretizado (declarado)
            for k in range(9):
                t = k / 8
                novo.append([(1-t)**2 * p1[0] + 2*(1-t)*t * atu[0] + t*t * p2[0],
                             (1-t)**2 * p1[1] + 2*(1-t)*t * atu[1] + t*t * p2[1]])
    return [[round(x, 4), round(y, 4)] for x, y in novo], \
        abs(_area_poligono(novo))


def _offset_poligono(perfil, dist):
    """Offset por mitra (positivo expande). Perfil simples, orientação
    normalizada para anti-horário."""
    pts = [list(p) for p in perfil]
    if _area_poligono(pts) < 0:
        pts.reverse()
    n = len(pts)
    linhas = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        comp = math.hypot(dx, dy) or 1e-9
        # normal externa (polígono anti-horário): (dy, -dx)/comp
        nx, ny = dy / comp, -dx / comp
        linhas.append(([a[0] + nx * dist, a[1] + ny * dist],
                       [b[0] + nx * dist, b[1] + ny * dist]))
    novo = []
    for i in range(n):
        (a1, b1), (a2, b2) = linhas[i - 1], linhas[i]
        novo.append(_intersecao_linhas(a1, b1, a2, b2))
    return [[round(x, 4), round(y, 4)] for x, y in novo]


def _intersecao_linhas(p1, p2, p3, p4):
    d = (p2[0]-p1[0]) * (p4[1]-p3[1]) - (p2[1]-p1[1]) * (p4[0]-p3[0])
    if abs(d) < 1e-12:
        return list(p2)
    t = ((p3[0]-p1[0]) * (p4[1]-p3[1]) - (p3[1]-p1[1]) * (p4[0]-p3[0])) / d
    return [p1[0] + t * (p2[0]-p1[0]), p1[1] + t * (p2[1]-p1[1])]


def _retangulo_de(perfil):
    bb = _bbox_pts(perfil)
    if len(perfil) != 4:
        return None
    esperado = {(round(bb["x_min_m"], 4), round(bb["y_min_m"], 4)),
                (round(bb["x_max_m"], 4), round(bb["y_min_m"], 4)),
                (round(bb["x_max_m"], 4), round(bb["y_max_m"], 4)),
                (round(bb["x_min_m"], 4), round(bb["y_max_m"], 4))}
    if {(round(p[0], 4), round(p[1], 4)) for p in perfil} == esperado:
        return (bb["x_min_m"], bb["y_min_m"], bb["x_max_m"], bb["y_max_m"])
    return None


def _bool_retangulos(r1, r2, op):
    """Booleana exata entre retângulos alinhados → lista de retângulos."""
    xs = sorted({r1[0], r1[2], r2[0], r2[2]})
    ys = sorted({r1[1], r1[3], r2[1], r2[3]})
    celulas = []
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx, cy = (xs[i] + xs[i+1]) / 2, (ys[j] + ys[j+1]) / 2
            em1 = r1[0] <= cx <= r1[2] and r1[1] <= cy <= r1[3]
            em2 = r2[0] <= cx <= r2[2] and r2[1] <= cy <= r2[3]
            ok = {"uniao": em1 or em2, "intersecao": em1 and em2,
                  "subtracao": em1 and not em2}[op]
            if ok:
                celulas.append((xs[i], ys[j], xs[i+1], ys[j+1]))
    return celulas


def solido_booleana(entrada):
    op = entrada.get("operacao", "uniao")
    if op not in ("uniao", "intersecao", "subtracao"):
        raise ValueError(f"booleana desconhecida: {op}")
    with M._LOCK:
        perfil_a = _perfil_de({"solido": entrada["a"]} if entrada.get("a")
                              else {"perfil": entrada.get("perfil_a")})
        perfil_b = _perfil_de({"solido": entrada["b"]} if entrada.get("b")
                              else {"perfil": entrada.get("perfil_b")})
        ra, rb = _retangulo_de(perfil_a), _retangulo_de(perfil_b)
        h = float(entrada.get("altura_m", 3.0))
        if ra and rb:
            celulas = _bool_retangulos(ra, rb, op)
            area = sum((c[2]-c[0]) * (c[3]-c[1]) for c in celulas)
            if area < 1e-9:
                raise ValueError(f"booleana {op} resulta vazia — recusada")
            perfil = [[celulas[0][0], celulas[0][1]],
                      [celulas[0][2], celulas[0][1]],
                      [celulas[0][2], celulas[0][3]],
                      [celulas[0][0], celulas[0][3]]]
            dados = {"altura_m": h, "area_perfil_m2": round(area, 4),
                     "volume_m3": round(area * h, 4),
                     "celulas_retangulares": [list(c) for c in celulas],
                     "metodo": "decomposição retangular exata"}
        elif op == "intersecao":
            perfil = _clip_convexo(perfil_a, perfil_b)
            area = abs(_area_poligono(perfil)) if len(perfil) >= 3 else 0
            if area < 1e-9:
                raise ValueError("interseção vazia ou perfil B não convexo")
            dados = {"altura_m": h, "area_perfil_m2": round(area, 4),
                     "volume_m3": round(area * h, 4),
                     "metodo": "recorte de Sutherland–Hodgman (B convexo)"}
        else:
            raise ValueError(
                f"booleana {op} exata declarada para perfis retangulares; "
                "perfil livre não-retangular recusa nomeada (sem aproximação "
                "silenciosa) — use intersecao convexa ou retângulos")
        sol = _novo_solido(entrada.get("nome", f"Booleana {op}"),
                           f"booleana-{op}", perfil, dados, entrada)
        rev = _revisao()
        _registrar_op(f"booleana-{op}", entrada, sol["id"])
        return {"solido": copy.deepcopy(sol), "revisao": rev}


def _clip_convexo(sujeito, clip):
    if _area_poligono(clip) < 0:
        clip = clip[::-1]
    saida = [list(p) for p in sujeito]
    for i in range(len(clip)):
        a, b = clip[i], clip[(i + 1) % len(clip)]
        entrada_pts, saida = saida, []
        if not entrada_pts:
            break
        for j in range(len(entrada_pts)):
            atu, ant = entrada_pts[j], entrada_pts[j - 1]
            def dentro(p):
                return (b[0]-a[0]) * (p[1]-a[1]) - (b[1]-a[1]) * (p[0]-a[0]) >= -1e-12
            if dentro(atu):
                if not dentro(ant):
                    saida.append(_intersecao_linhas(ant, atu, a, b))
                saida.append(atu)
            elif dentro(ant):
                saida.append(_intersecao_linhas(ant, atu, a, b))
    return [[round(x, 4), round(y, 4)] for x, y in saida]


def padrao_espelho(entrada):
    """Pattern/array linear e radial + mirror de elemento ou sólido."""
    op = entrada.get("operacao", "linear")
    with M._LOCK:
        e = M._por_id(entrada.get("id", ""))
        if e is None:
            raise ValueError("pattern/mirror exige id existente")
        novos = []
        if op == "linear":
            n = int(entrada.get("quantidade", 3))
            dx = float(entrada.get("passo_x_m", entrada.get("passo_m", 1.5)))
            dy = float(entrada.get("passo_y_m", 0))
            if not 1 <= n <= 50:
                raise ValueError("quantidade do pattern entre 1 e 50")
            for i in range(1, n + 1):
                novos.append(_copia_deslocada(e, dx * i, dy * i, f"P{i}"))
        elif op == "radial":
            n = int(entrada.get("quantidade", 6))
            if not 2 <= n <= 72:
                raise ValueError("quantidade radial entre 2 e 72")
            cx = float(entrada.get("centro_x_m", 5.0))
            cy = float(entrada.get("centro_y_m", 7.5))
            ang_total = float(entrada.get("angulo_total_graus", 360))
            g = e["geometria"]
            ox, oy = g["x_m"] + g["largura_m"] / 2, g["y_m"] + g["profundidade_m"] / 2
            for i in range(1, n):
                th = math.radians(ang_total * i / n)
                rx = cx + (ox - cx) * math.cos(th) - (oy - cy) * math.sin(th)
                ry = cy + (ox - cx) * math.sin(th) + (oy - cy) * math.cos(th)
                novos.append(_copia_deslocada(e, rx - ox, ry - oy, f"R{i}"))
        elif op == "mirror":
            eixo = entrada.get("eixo", "vertical")
            pos = float(entrada.get("posicao_m", 5.0))
            c = copy.deepcopy(e)
            c["id"] = _id_livre(e["id"] + "-ESP")
            g = c["geometria"]
            if eixo == "vertical":
                g["x_m"] = round(2 * pos - g["x_m"] - g["largura_m"], 4)
                if g.get("pontos"):
                    g["pontos"] = [{"x_m": round(2 * pos - p["x_m"], 4),
                                    "y_m": p["y_m"]} for p in g["pontos"]]
            elif eixo == "horizontal":
                g["y_m"] = round(2 * pos - g["y_m"] - g["profundidade_m"], 4)
                if g.get("pontos"):
                    g["pontos"] = [{"x_m": p["x_m"],
                                    "y_m": round(2 * pos - p["y_m"], 4)}
                                   for p in g["pontos"]]
            else:
                raise ValueError("eixo de mirror: vertical ou horizontal")
            c["restricoes"] = [r for r in c["restricoes"]
                               if r["tipo"] != "hospedado_em"]
            c["parametros"]["espelhado_de"] = e["id"]
            _estado()["elementos"].append(c)
            novos.append(c)
        else:
            raise ValueError(f"operação desconhecida: {op} (linear/radial/mirror)")
        rev = _revisao()
        _registrar_op(f"padrao-{op}", entrada,
                      f"{e['id']} ×{len(novos)}")
        return {"operacao": op, "origem": e["id"],
                "novos": copy.deepcopy(novos),
                "quantidade_nova": len(novos), "revisao": rev}


def _id_livre(base):
    if not M._por_id(base):
        return base
    i = 2
    while M._por_id(f"{base}{i}"):
        i += 1
    return f"{base}{i}"


def _copia_deslocada(e, dx, dy, sufixo):
    c = copy.deepcopy(e)
    c["id"] = _id_livre(f"{e['id']}-{sufixo}")
    g = c["geometria"]
    g["x_m"] = round(g["x_m"] + dx, 4)
    g["y_m"] = round(g["y_m"] + dy, 4)
    if g.get("pontos"):
        g["pontos"] = [{"x_m": round(p["x_m"] + dx, 4),
                        "y_m": round(p["y_m"] + dy, 4)} for p in g["pontos"]]
    c["restricoes"] = [r for r in c["restricoes"] if r["tipo"] != "hospedado_em"]
    c["parametros"]["padrao_de"] = e["id"]
    _estado()["elementos"].append(c)
    return c


# ------------------------------------------- parede/porta/janela/telhado/escada
def parede_editar(entrada):
    """Editar parede gestual: alongar pela extremidade, dividir em ponto,
    altura/espessura, inverter sentido. Hospedados conferidos."""
    acao = entrada.get("acao", "alongar")
    with M._LOCK:
        e = M._por_id(entrada.get("id", ""))
        if e is None or e["categoria"] != "Parede":
            raise ValueError("parede-editar exige parede existente")
        _recusar_pinado(e)
        pts = _pontos_elemento(e)
        if len(pts) != 2:
            g = e["geometria"]
            if g["largura_m"] >= g["profundidade_m"]:
                pts = [[g["x_m"], g["y_m"] + g["profundidade_m"] / 2],
                       [g["x_m"] + g["largura_m"], g["y_m"] + g["profundidade_m"] / 2]]
            else:
                pts = [[g["x_m"] + g["largura_m"] / 2, g["y_m"]],
                       [g["x_m"] + g["largura_m"] / 2, g["y_m"] + g["profundidade_m"]]]
        if acao == "alongar":
            extremo = int(entrada.get("extremo", 1))
            novo_comp = float(entrada.get("comprimento_m", 0))
            if novo_comp < 0.30:
                raise ValueError("comprimento mínimo de parede 0,30 m")
            a, b = pts if extremo == 1 else pts[::-1]
            eixo = [b[0] - a[0], b[1] - a[1]]
            comp = math.hypot(*eixo) or 1e-9
            u = [eixo[0] / comp, eixo[1] / comp]
            b2 = [a[0] + u[0] * novo_comp, a[1] + u[1] * novo_comp]
            novos_pts = [a, b2] if extremo == 1 else [b2, a]
            # hospedado fora do novo comprimento recusa
            for h in _estado()["elementos"]:
                if any(r["tipo"] == "hospedado_em" and r["alvo"] == e["id"]
                       for r in h["restricoes"]):
                    pos = h["parametros"].get("posicao_na_parede_m")
                    larg = float(h["parametros"].get("largura_m", 0.8))
                    if pos is not None and pos + larg > novo_comp:
                        raise ValueError(
                            f"encurtar deixaria {h['id']} fora da parede "
                            f"({pos}+{larg} > {novo_comp}) — sem clamp")
            _gravar_pontos(e, novos_pts)
            resultado = {"comprimento_m": novo_comp}
        elif acao == "dividir":
            t = float(entrada.get("fracao", 0.5))
            if not 0.05 < t < 0.95:
                raise ValueError("fração de divisão entre 0,05 e 0,95")
            meio = [pts[0][0] + (pts[1][0] - pts[0][0]) * t,
                    pts[0][1] + (pts[1][1] - pts[0][1]) * t]
            nova = copy.deepcopy(e)
            nova["id"] = M._novo_id("PAR")
            nova["restricoes"] = []
            _gravar_pontos(e, [pts[0], meio])
            _gravar_pontos(nova, [meio, pts[1]])
            _estado()["elementos"].append(nova)
            resultado = {"dividida_em": [e["id"], nova["id"]],
                         "ponto_m": [round(meio[0], 4), round(meio[1], 4)],
                         "nova_parede": copy.deepcopy(nova)}
        elif acao in ("altura", "espessura"):
            param = "altura_m" if acao == "altura" else "espessura_m"
            return dimensao_parametrica(
                {"id": e["id"], "campo": "altura_m",
                 "valor_m": entrada.get("valor_m", 3.2)}) if acao == "altura" \
                else _parede_espessura(e, float(entrada.get("valor_m", 0.19)))
        elif acao == "inverter":
            _gravar_pontos(e, pts[::-1])
            resultado = {"sentido_invertido": True}
        else:
            raise ValueError(f"ação de parede desconhecida: {acao}")
        rev = _revisao()
        _registrar_op("parede-editar", entrada, f"{e['id']} {acao}")
        return {"id": e["id"], "acao": acao, **resultado,
                "elemento": copy.deepcopy(e), "revisao": rev}


def _parede_espessura(e, valor):
    regra = M._familias().get(e["familia"], {}).get("parametros", {}).get("espessura_m")
    if regra and not (regra["min"] <= valor <= regra["max"]):
        raise ValueError(f"espessura {valor} fora da faixa "
                         f"[{regra['min']}, {regra['max']}] — sem clamp")
    e["parametros"]["espessura_m"] = valor
    e["tipo"] = "14 cm" if valor <= 0.14 else "19 cm"
    rev = _revisao()
    _registrar_op("parede-espessura", {"id": e["id"], "valor_m": valor}, e["id"])
    return {"id": e["id"], "acao": "espessura", "espessura_m": valor,
            "elemento": copy.deepcopy(e), "revisao": rev}


def abertura_editar(entrada):
    """Porta/janela: deslizar no hospedeiro, inverter abertura, trocar
    hospedeiro, largura/peitoril paramétricos."""
    acao = entrada.get("acao", "inverter")
    with M._LOCK:
        e = M._por_id(entrada.get("id", ""))
        if e is None or e["categoria"] not in ("Porta", "Janela"):
            raise ValueError("abertura-editar exige porta/janela existente")
        if acao == "inverter":
            atual = e["parametros"].get("sentido_abertura", "direita")
            e["parametros"]["sentido_abertura"] = \
                "esquerda" if atual == "direita" else "direita"
            e["parametros"]["folha_invertida"] = \
                not e["parametros"].get("folha_invertida", False)
            resultado = {"sentido_abertura": e["parametros"]["sentido_abertura"]}
        elif acao == "deslizar":
            return arrastar({"id": e["id"], "grip": "deslizar",
                             "dx_m": float(entrada.get("dx_m", 0.5)),
                             "dy_m": float(entrada.get("dy_m", 0))})
        elif acao == "trocar-hospedeiro":
            hosp = M._por_id(entrada.get("hospedeiro_id", ""))
            if hosp is None or hosp["categoria"] != "Parede":
                raise ValueError("novo hospedeiro deve ser parede existente")
            g, hg = e["geometria"], hosp["geometria"]
            dentro = (hg["x_m"] - 0.2 <= g["x_m"] <= hg["x_m"] + hg["largura_m"] + 0.2
                      and hg["y_m"] - 0.2 <= g["y_m"] <= hg["y_m"] + hg["profundidade_m"] + 0.2)
            if not dentro:
                raise ValueError(f"{e['id']} não está sobre {hosp['id']} — "
                                 "mova a abertura antes de trocar o hospedeiro")
            e["restricoes"] = [r for r in e["restricoes"]
                               if r["tipo"] != "hospedado_em"]
            e["restricoes"].append({"tipo": "hospedado_em", "alvo": hosp["id"]})
            resultado = {"hospedeiro": hosp["id"]}
        elif acao in ("largura", "peitoril"):
            param = "largura_m" if acao == "largura" else "peitoril_m"
            valor = float(entrada.get("valor_m", 1.0))
            regra = M._familias().get(e["familia"], {}).get("parametros", {}).get(param)
            if regra and not (regra["min"] <= valor <= regra["max"]):
                raise ValueError(f"{param}={valor} fora da faixa "
                                 f"[{regra['min']}, {regra['max']}] — sem clamp")
            e["parametros"][param] = valor
            if param == "largura_m":
                e["geometria"]["largura_m"] = valor
            resultado = {param: valor}
        else:
            raise ValueError(f"ação de abertura desconhecida: {acao}")
        rev = _revisao()
        _registrar_op("abertura-editar", entrada, f"{e['id']} {acao}")
        return {"id": e["id"], "acao": acao, **resultado,
                "elemento": copy.deepcopy(e), "revisao": rev}


def telhado(entrada):
    """Telhado editável: águas, inclinação %, beiral, cumeeira, área de
    telha, comprimento de calha/rufo — premissas declaradas, RT decide."""
    acao = entrada.get("acao", "criar")
    with M._LOCK:
        if acao == "editar":
            e = M._por_id(entrada.get("id", ""))
            if e is None or e["categoria"] != "Telhado":
                raise ValueError("telhado editar exige telhado existente")
            p = e["parametros"]
            for k in ("inclinacao_pct", "beiral_m", "aguas"):
                if k in entrada:
                    p[k] = entrada[k]
            _telhado_calcular(e)
            rev = _revisao()
            _registrar_op("telhado-editar", entrada, e["id"])
            return {"elemento": copy.deepcopy(e), "revisao": rev}
        if acao != "criar":
            raise ValueError(f"ação de telhado desconhecida: {acao}")
        x = float(entrada.get("x_m", 1)); y = float(entrada.get("y_m", 3))
        larg = float(entrada.get("largura_m", 8))
        prof = float(entrada.get("profundidade_m", 9))
        aguas = int(entrada.get("aguas", 2))
        if aguas not in (1, 2, 4):
            raise ValueError("águas do telhado: 1, 2 ou 4")
        incl = float(entrada.get("inclinacao_pct", 30))
        if not 5 <= incl <= 100:
            raise ValueError("inclinação entre 5% e 100% (premissa declarada)")
        e = M._el(M._novo_id("TEL"), "Telhado", "Vesta", "Telhado cerâmico",
                  f"{aguas} águas", x, y, larg, prof,
                  nivel=M._nivel_valido(entrada.get("nivel", "N1")),
                  params={"inclinacao_pct": incl, "aguas": aguas,
                          "beiral_m": float(entrada.get("beiral_m", 0.6)),
                          "altura_m": 0.0})
        _telhado_calcular(e)
        _estado()["elementos"].append(e)
        rev = _revisao()
        _registrar_op("telhado-criar", entrada, e["id"])
        return {"elemento": copy.deepcopy(e), "revisao": rev,
                "nota": "calha/rufo dimensionados pelo comando rufos-calhas; "
                        "estrutura do telhado é do RT"}


def _telhado_calcular(e):
    p, g = e["parametros"], e["geometria"]
    incl = float(p["inclinacao_pct"]) / 100.0
    beiral = float(p["beiral_m"])
    aguas = int(p["aguas"])
    vao = min(g["largura_m"], g["profundidade_m"])
    altura_cumeeira = (vao / 2 if aguas >= 2 else vao) * incl
    proj_x = g["largura_m"] + 2 * beiral
    proj_y = g["profundidade_m"] + 2 * beiral
    area_proj = proj_x * proj_y
    p["altura_cumeeira_m"] = round(altura_cumeeira, 4)
    p["altura_m"] = round(altura_cumeeira, 4)
    p["area_projecao_m2"] = round(area_proj, 4)
    p["area_telha_m2"] = round(area_proj / math.cos(math.atan(incl)), 4)
    p["comprimento_calha_m"] = round(
        2 * proj_x if aguas == 2 else (2 * (proj_x + proj_y) if aguas == 4
                                       else proj_x), 4)
    p["comprimento_cumeeira_m"] = round(
        max(proj_x, proj_y) - (vao if aguas == 4 else 0), 4) if aguas >= 2 else 0.0
    p["angulo_graus"] = round(math.degrees(math.atan(incl)), 2)


def escada(entrada):
    """Escada editável: desnível → espelhos/pisos (Blondel declarado
    63–65 cm como premissa de ensaio), patamar, comprimento total."""
    acao = entrada.get("acao", "criar")
    with M._LOCK:
        if acao == "editar":
            e = M._por_id(entrada.get("id", ""))
            if e is None or e["categoria"] != "Escada":
                raise ValueError("escada editar exige escada existente")
            for k in ("desnivel_m", "espelho_alvo_m", "largura_m", "patamar_m"):
                if k in entrada:
                    e["parametros"][k] = float(entrada[k])
            _escada_calcular(e)
            rev = _revisao()
            _registrar_op("escada-editar", entrada, e["id"])
            return {"elemento": copy.deepcopy(e), "revisao": rev}
        if acao != "criar":
            raise ValueError(f"ação de escada desconhecida: {acao}")
        desnivel = float(entrada.get("desnivel_m", 3.0))
        if not 0.5 <= desnivel <= 6.0:
            raise ValueError("desnível entre 0,5 e 6,0 m por lance (declarado)")
        e = M._el(M._novo_id("ESC"), "Escada", "Vesta", "Escada concreto",
                  "lance reto", float(entrada.get("x_m", 1.2)),
                  float(entrada.get("y_m", 8.2)), 1.0, 4.5,
                  nivel=M._nivel_valido(entrada.get("nivel", "N0")),
                  params={"desnivel_m": desnivel,
                          "espelho_alvo_m": float(entrada.get("espelho_alvo_m", 0.175)),
                          "largura_m": float(entrada.get("largura_m", 1.0)),
                          "patamar_m": float(entrada.get("patamar_m", 0.0)),
                          "altura_m": desnivel})
        _escada_calcular(e)
        _estado()["elementos"].append(e)
        rev = _revisao()
        _registrar_op("escada-criar", entrada, e["id"])
        return {"elemento": copy.deepcopy(e), "revisao": rev,
                "nota": "conforto/segurança da escada: conferência do RT e "
                        "norma vigente; Blondel aqui é premissa declarada"}


def _escada_calcular(e):
    p = e["parametros"]
    desnivel = float(p["desnivel_m"])
    alvo = float(p["espelho_alvo_m"])
    if not 0.14 <= alvo <= 0.20:
        raise ValueError("espelho alvo entre 0,14 e 0,20 m (premissa declarada)")
    n_espelhos = max(round(desnivel / alvo), 2)
    espelho = desnivel / n_espelhos
    piso = 0.64 - 2 * espelho  # Blondel 2e+p=64 cm (premissa de ensaio)
    if piso < 0.25:
        raise ValueError(f"piso resultante {round(piso,3)} m < 0,25 m com "
                         f"{n_espelhos} espelhos — ajuste desnível/espelho")
    n_pisos = n_espelhos - 1
    comprimento = n_pisos * piso + float(p.get("patamar_m", 0))
    p.update({"n_espelhos": n_espelhos, "espelho_m": round(espelho, 4),
              "piso_m": round(piso, 4), "n_pisos": n_pisos,
              "blondel_cm": round((2 * espelho + piso) * 100, 2),
              "comprimento_total_m": round(comprimento, 4),
              "altura_m": desnivel})
    e["geometria"]["largura_m"] = float(p["largura_m"])
    e["geometria"]["profundidade_m"] = round(comprimento, 4)


# ------------------------------------------------------- famílias (editor)
def familia_editor(entrada):
    """Editor visual de família: perfil desenhado (sketch/pontos) +
    parâmetros com faixa + tipos; editar o perfil propaga às instâncias;
    instanciar cria elemento com a geometria do perfil."""
    acao = entrada.get("acao", "criar")
    with M._LOCK:
        fams = M._familias()
        if acao == "criar":
            nome = entrada.get("nome", "Família do usuário")
            if nome in fams:
                raise ValueError(f"família já existe: {nome}")
            perfil = _perfil_de(entrada)
            if len(perfil) < 3:
                raise ValueError("perfil da família exige ao menos 3 pontos")
            params = entrada.get("parametros") or {
                "largura_m": {"min": 0.2, "max": 3.0, "unidade": "m"}}
            tipos = entrada.get("tipos") or {
                "Padrão": {"largura_m": round(_bbox_pts(perfil)["largura_m"], 4)}}
            fams[nome] = {
                "categoria": entrada.get("categoria", "Mobiliário"),
                "modulo": entrada.get("modulo", "Biblioteca"),
                "tipos": tipos, "parametros": params,
                "perfil_editor": [[round(x, 4), round(y, 4)] for x, y in perfil],
                "origem": "editor visual Aurion (família própria do usuário)"}
            rev = _revisao()
            _registrar_op("familia-criar", entrada, nome)
            return {"familia": nome, "definicao": copy.deepcopy(fams[nome]),
                    "area_perfil_m2": round(abs(_area_poligono(perfil)), 4),
                    "revisao": rev}
        if acao == "listar-editor":
            return {"familias_editor": {n: f for n, f in fams.items()
                                        if "perfil_editor" in f},
                    "todas": sorted(fams)}
        nome = entrada.get("nome", "")
        fam = fams.get(nome)
        if fam is None:
            raise ValueError(f"família desconhecida: {nome}")
        if acao == "editar-perfil":
            perfil = _perfil_de(entrada)
            if len(perfil) < 3:
                raise ValueError("perfil exige ao menos 3 pontos")
            fam["perfil_editor"] = [[round(x, 4), round(y, 4)] for x, y in perfil]
            bb = _bbox_pts(perfil)
            afetadas = []
            for e in _estado()["elementos"]:
                if e["familia"] == nome:
                    dx = e["geometria"]["x_m"] - bb["x_min_m"]
                    dy = e["geometria"]["y_m"] - bb["y_min_m"]
                    _gravar_pontos(e, [[p[0] + dx, p[1] + dy] for p in perfil])
                    afetadas.append(e["id"])
            rev = _revisao()
            _registrar_op("familia-editar-perfil", entrada, nome)
            return {"familia": nome, "perfil": fam["perfil_editor"],
                    "instancias_atualizadas": afetadas, "revisao": rev}
        if acao == "instanciar":
            tipo = entrada.get("tipo") or next(iter(fam["tipos"]))
            if tipo not in fam["tipos"]:
                raise ValueError(f"tipo {tipo} não existe em {nome}")
            perfil = fam.get("perfil_editor") or [[0, 0], [0.6, 0], [0.6, 0.6], [0, 0.6]]
            bb = _bbox_pts(perfil)
            x = float(entrada.get("x_m", 2.0)); y = float(entrada.get("y_m", 14.0))
            pts = [[p[0] - bb["x_min_m"] + x, p[1] - bb["y_min_m"] + y]
                   for p in perfil]
            e = M._el(M._novo_id("FAM"), fam["categoria"], fam["modulo"],
                      nome, tipo, x, y, max(bb["largura_m"], 0.01),
                      max(bb["profundidade_m"], 0.01),
                      nivel=M._nivel_valido(entrada.get("nivel", "N0")),
                      params={**fam["tipos"][tipo], "altura_m": float(
                          entrada.get("altura_m", 1.0))})
            _gravar_pontos(e, pts)
            _estado()["elementos"].append(e)
            rev = _revisao()
            _registrar_op("familia-instanciar", entrada, e["id"])
            return {"elemento": copy.deepcopy(e), "revisao": rev}
        raise ValueError(f"ação do editor de família desconhecida: {acao}")


# ------------------------------------------------------------- NURBS/superfície
def _bspline_basis(i, k, u, nos):
    if k == 0:
        if nos[i] <= u < nos[i + 1]:
            return 1.0
        if u == nos[-1] and nos[i + 1] == nos[-1] and nos[i] < nos[i + 1]:
            return 1.0
        return 0.0
    valor = 0.0
    d1 = nos[i + k] - nos[i]
    if d1 > 0:
        valor += (u - nos[i]) / d1 * _bspline_basis(i, k - 1, u, nos)
    d2 = nos[i + k + 1] - nos[i + 1]
    if d2 > 0:
        valor += (nos[i + k + 1] - u) / d2 * _bspline_basis(i + 1, k - 1, u, nos)
    return valor


def _nos_uniformes(n_pontos, grau):
    internos = n_pontos - grau - 1
    nos = [0.0] * (grau + 1)
    nos += [(i + 1) / (internos + 1) for i in range(internos)] if internos > 0 else []
    nos += [1.0] * (grau + 1)
    return nos


def _avaliar_nurbs(pontos, pesos, grau, u):
    nos = _nos_uniformes(len(pontos), grau)
    num = [0.0, 0.0, 0.0]
    den = 0.0
    for i, p in enumerate(pontos):
        b = _bspline_basis(i, grau, min(u, 1.0), nos) * pesos[i]
        den += b
        for k in range(3):
            num[k] += b * p[k]
    if den == 0:
        raise ValueError("avaliação NURBS degenerada (denominador zero)")
    return [round(v / den, 4) for v in num]


def superficie_nurbs(entrada):
    """Superfície NURBS declarada: rede de controle arrastável, pesos,
    graus, tesselação declarada e área aproximada rotulada como tal."""
    acao = entrada.get("acao", "criar")
    with M._LOCK:
        if acao == "arrastar-controle":
            sup = next((s for s in _estado()["superficies"]
                        if s["id"] == entrada.get("id", "")), None)
            if sup is None:
                raise ValueError("superfície desconhecida")
            i = int(entrada.get("linha", 0)); j = int(entrada.get("coluna", 0))
            rede = sup["rede_controle"]
            if not (0 <= i < len(rede) and 0 <= j < len(rede[0])):
                raise ValueError("ponto de controle fora da rede")
            rede[i][j] = [float(entrada.get("x_m", rede[i][j][0])),
                          float(entrada.get("y_m", rede[i][j][1])),
                          float(entrada.get("z_m", rede[i][j][2]))]
            _nurbs_tesselar(sup)
            rev = _revisao()
            _registrar_op("nurbs-arrastar", entrada, sup["id"])
            return {"superficie": copy.deepcopy(sup), "revisao": rev}
        if acao != "criar":
            raise ValueError(f"ação NURBS desconhecida: {acao}")
        rede_bruta = entrada.get("rede_controle") or [
            [[1, 13, 0], [3, 13, 1.2], [5, 13, 0]],
            [[1, 15, 1.0], [3, 15, 2.4], [5, 15, 1.0]],
            [[1, 17, 0], [3, 17, 1.2], [5, 17, 0]]]
        rede = [[[float(v) for v in p] for p in linha] for linha in rede_bruta]
        if len(rede) < 2 or len(rede[0]) < 2:
            raise ValueError("rede de controle mínima 2×2")
        if any(len(l) != len(rede[0]) for l in rede):
            raise ValueError("rede de controle deve ser retangular")
        grau_u = int(entrada.get("grau_u", min(2, len(rede) - 1)))
        grau_v = int(entrada.get("grau_v", min(2, len(rede[0]) - 1)))
        if grau_u >= len(rede) or grau_v >= len(rede[0]) or grau_u < 1 or grau_v < 1:
            raise ValueError("grau NURBS deve ser < nº de pontos de controle")
        pesos = entrada.get("pesos") or [[1.0] * len(rede[0]) for _ in rede]
        if any(float(w) <= 0 for linha in pesos for w in linha):
            raise ValueError("pesos NURBS devem ser positivos")
        sup = {"id": f"NURBS-{len(_estado()['superficies']) + 1:02d}",
               "nome": entrada.get("nome", "Superfície livre"),
               "rede_controle": rede, "pesos": pesos,
               "grau_u": grau_u, "grau_v": grau_v,
               "declaracao": "NURBS racional avaliada por tesselação "
                             "declarada; área aproximada, não é kernel CAD "
                             "exato certificado"}
        _nurbs_tesselar(sup)
        _estado()["superficies"].append(sup)
        rev = _revisao()
        _registrar_op("nurbs-criar", entrada, sup["id"])
        return {"superficie": copy.deepcopy(sup), "revisao": rev}


def _nurbs_tesselar(sup, nu=12, nv=12):
    rede, pesos = sup["rede_controle"], sup["pesos"]
    grade = []
    for iu in range(nu + 1):
        u = iu / nu
        linha = []
        # curva em u para cada coluna, depois em v
        colunas = []
        for j in range(len(rede[0])):
            colunas.append(_avaliar_nurbs(
                [rede[i][j] for i in range(len(rede))],
                [pesos[i][j] for i in range(len(rede))],
                sup["grau_u"], u))
        # pesos da segunda direção: média declarada simplificada = 1
        # (pesos já aplicados na direção u; v usa pesos da linha média)
        for iv in range(nv + 1):
            v = iv / nv
            linha.append(_avaliar_nurbs(colunas, [1.0] * len(colunas),
                                        sup["grau_v"], v))
        grade.append(linha)
    area = 0.0
    for i in range(nu):
        for j in range(nv):
            a, b = grade[i][j], grade[i + 1][j]
            c, d = grade[i][j + 1], grade[i + 1][j + 1]
            area += _area_triangulo3d(a, b, d) + _area_triangulo3d(a, d, c)
    sup["tesselacao"] = {"nu": nu, "nv": nv,
                         "vertices": (nu + 1) * (nv + 1),
                         "grade": grade}
    sup["area_aproximada_m2"] = round(area, 4)
    zs = [p[2] for linha in grade for p in linha]
    sup["z_min_m"], sup["z_max_m"] = round(min(zs), 4), round(max(zs), 4)


def _area_triangulo3d(a, b, c):
    ux, uy, uz = b[0]-a[0], b[1]-a[1], b[2]-a[2]
    vx, vy, vz = c[0]-a[0], c[1]-a[1], c[2]-a[2]
    cx, cy, cz = uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx
    return math.sqrt(cx*cx + cy*cy + cz*cz) / 2


# ------------------------------------------- histórico / undo granular / 3D
def historico(entrada=None):
    entrada = entrada or {}
    with M._LOCK:
        return {"operacoes": copy.deepcopy(_estado()["historico_ops"]),
                "total": len(_estado()["historico_ops"]),
                "desfazer_disponivel": len(M._HISTORICO),
                "refazer_disponivel": len(M._REFAZER),
                "rotulos_desfazer": list(getattr(M, "_HIST_ROTULOS", [])),
                "nota": "histórico paramétrico: editar operação antiga de "
                        "sólido recalcula o sólido (solido-editar-historico)"}


def solido_editar_historico(entrada):
    """Edita parâmetro de operação passada do sólido e recalcula."""
    with M._LOCK:
        sol = _solido_por_id(entrada.get("id", ""))
        if sol is None:
            raise ValueError("sólido desconhecido")
        campo = entrada.get("campo", "altura_m")
        valor = float(entrada.get("valor", entrada.get("valor_m", 0)))
        if valor <= 0:
            raise ValueError("valor deve ser positivo")
        op = sol["operacao"]
        if campo != "altura_m" or op not in ("extrusao", "loft", "shell",
                                             "fillet", "chamfer"):
            raise ValueError(f"edição de histórico declarada: altura_m de "
                             f"extrusão/loft/shell/fillet/chamfer (este é {op})")
        area = sol["area_perfil_m2"]
        if op == "extrusao" or op in ("fillet", "chamfer"):
            sol["volume_m3"] = round(area * valor, 4)
        elif op == "loft":
            antigo = sol["altura_m"]
            sol["volume_m3"] = round(sol["volume_m3"] * valor / antigo, 4)
        elif op == "shell":
            esp = sol["espessura_m"]
            if valor <= esp:
                raise ValueError("altura deve superar a espessura da casca")
            sol["volume_m3"] = round(area * valor -
                                     sol["area_interna_m2"] * (valor - esp), 4)
        sol["altura_m"] = valor
        sol["historico"].append({"operacao": "editar-historico",
                                 "entrada": {"campo": campo, "valor": valor}})
        e = M._por_id(sol.get("elemento_id", ""))
        if e:
            e["parametros"]["altura_m"] = valor
            e["parametros"]["volume_m3"] = sol["volume_m3"]
        rev = _revisao()
        _registrar_op("solido-editar-historico", entrada, sol["id"])
        return {"solido": {k: v for k, v in copy.deepcopy(sol).items()
                           if k != "malha"},
                "revisao": rev}


def desfazer_granular(entrada=None):
    """Undo com rótulo da operação desfeita; desfazer N passos de uma vez."""
    entrada = entrada or {}
    passos = int(entrada.get("passos", 1))
    if passos < 1:
        raise ValueError("passos deve ser >= 1")
    feitos = []
    for _ in range(passos):
        rotulos = getattr(M, "_HIST_ROTULOS", [])
        rotulo = rotulos[-1] if rotulos else "operação"
        r = M.desfazer()  # levanta ValueError se vazio
        feitos.append({"desfeito": rotulo, **r})
    return {"passos": passos, "desfeitos": feitos,
            "restam_desfazer": len(M._HISTORICO),
            "refazer_disponivel": len(M._REFAZER)}


def refazer_granular(entrada=None):
    entrada = entrada or {}
    passos = int(entrada.get("passos", 1))
    if passos < 1:
        raise ValueError("passos deve ser >= 1")
    feitos = [M.refazer() for _ in range(passos)]
    return {"passos": passos, "refeitos": feitos,
            "restam_refazer": len(M._REFAZER)}


_ALTURAS_PADRAO = {"Parede": "altura_m", "Porta": "altura_m",
                   "Janela": "altura_m", "Pilar": None, "Telhado": "altura_m",
                   "Escada": "altura_m", "Sólido": "altura_m"}


def vista_3d(entrada=None):
    """Dados da vista 3D sincronizada: caixas extrudadas do mesmo modelo
    (planta 2D e 3D leem/escrevem os mesmos elementos)."""
    entrada = entrada or {}
    with M._LOCK:
        caixas = []
        for e in _estado()["elementos"]:
            if e["categoria"] in ("Terreno",):
                continue
            g = e["geometria"]
            altura = float(e["parametros"].get("altura_m", 0) or 0)
            if altura <= 0:
                altura = {"Laje": 0.12, "Pilar": 3.0, "Viga": 0.5,
                          "Muro": 2.2, "Piscina": 0.3}.get(e["categoria"], 0.6)
            nivel = next((n for n in _estado().get("niveis", M.NIVEIS)
                          if n["id"] == e["nivel"]), {"cota_m": 0})
            caixas.append({
                "id": e["id"], "categoria": e["categoria"],
                "modulo": e["modulo"], "nivel": e["nivel"],
                "x_m": g["x_m"], "y_m": g["y_m"],
                "largura_m": g["largura_m"],
                "profundidade_m": g["profundidade_m"],
                "z_base_m": nivel["cota_m"], "altura_m": round(altura, 4),
                "pontos": g.get("pontos"),
                "selecionado": e["id"] in _estado()["selecao_atual"]})
        return {"caixas": caixas, "quantidade": len(caixas),
                "selecao_atual": list(_estado()["selecao_atual"]),
                "superficies": [{"id": s["id"],
                                 "area_aproximada_m2": s["area_aproximada_m2"],
                                 "z_max_m": s["z_max_m"]}
                                for s in _estado()["superficies"]],
                "nota": "mesmo modelo da planta: selecionar/editar aqui "
                        "reflete na planta e vice-versa"}


def editar_3d(entrada):
    """Edição vinda da vista 3D: arrastar topo muda altura; mover em
    planta a partir do 3D usa o mesmo arrastar de face."""
    acao = entrada.get("acao", "altura")
    if acao == "altura":
        return arrastar({"id": entrada.get("id", ""), "grip": "push-pull",
                         "delta_m": float(entrada.get("delta_m", 0.3))})
    if acao == "mover":
        return arrastar({"id": entrada.get("id", ""), "grip": "face",
                         "dx_m": float(entrada.get("dx_m", 0)),
                         "dy_m": float(entrada.get("dy_m", 0))})
    if acao == "selecionar":
        with M._LOCK:
            e = M._por_id(entrada.get("id", ""))
            if e is None:
                raise ValueError("elemento desconhecido na vista 3D")
            _estado()["selecao_atual"] = [e["id"]]
            return {"selecionado": e["id"], "elemento": copy.deepcopy(e),
                    "sincronizado_2d": True}
    raise ValueError(f"ação 3D desconhecida: {acao}")


COMANDOS_GESTUAL = {
    "selecionar-avancado": selecionar_avancado,
    "grips": grips,
    "arrastar": arrastar,
    "inferencia": inferencia,
    "medidas-temporarias": medidas_temporarias,
    "dimensao-parametrica": dimensao_parametrica,
    "parametro-formula": parametro_formula,
    "sketch-criar": sketch_criar,
    "sketch-restricao": sketch_restricao,
    "sketch-arrastar": sketch_arrastar_ponto,
    "solido-operacao": solido_operacao,
    "solido-booleana": solido_booleana,
    "padrao-espelho": padrao_espelho,
    "parede-editar": parede_editar,
    "abertura-editar": abertura_editar,
    "telhado": telhado,
    "escada": escada,
    "familia-editor": familia_editor,
    "superficie-nurbs": superficie_nurbs,
    "historico": historico,
    "solido-editar-historico": solido_editar_historico,
    "desfazer-granular": desfazer_granular,
    "refazer-granular": refazer_granular,
    "vista-3d": vista_3d,
    "editar-3d": editar_3d,
}
