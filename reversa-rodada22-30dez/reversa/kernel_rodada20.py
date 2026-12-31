"""Kernel rodada 20 — reversa limpa continuação 21 (31/12/2026).

Clean-room original, só conceitos públicos, stdlib. Aprofunda gaps
nomeados sem fingir produção: tolerância/costura B-rep declarada,
saúde de modelo sem inventar dado, registro ICP de pontos declarados,
isófotas Classe-A em CPU, sequência de corte de nesting, substituição
de catálogo com licença/SINAPI por UF, aprendizado ativo p/ solver e
replay auditável de sessão tipo MCP. Saída = minuta/triagem; veredito
do profissional habilitado/autoridade, selo NÃO APROVADO, RT vazio.
DWG binário, kernel B-rep de produção, Classe-A GPU, nesting
industrial ótimo, catálogo licenciado e MCP real seguem lacuna.
"""
import hashlib, json, math

LIMITS = ("parcial nomeado, nunca paridade; sem DWG binário, kernel "
          "B-rep de produção, Classe-A GPU, nesting industrial ótimo, "
          "catálogo licenciado nem MCP real; veredito do profissional "
          "habilitado/autoridade, selo NÃO APROVADO, RT vazio")


def _num(v, name):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v):
        raise ValueError(f"{name} deve ser número finito")
    return float(v)


def _pt(v, dim, name):
    if not isinstance(v, (list, tuple)) or len(v) != dim:
        raise ValueError(f"{name} deve ter {dim} coordenadas")
    return [_num(c, name) for c in v]


def _hash(obj):
    return hashlib.sha256(json.dumps(
        obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# 1) B-rep: orçamento de tolerância e pares de costura declarados
def brep_tolerance_stack_audit(edges, tolerance_m=1e-4):
    """Arestas declaradas (id, comprimento, folga entre faces vizinhas).

    Classifica costura possível dentro da tolerância, folga excessiva
    nomeada e aresta degenerada; não executa costura geométrica nem
    booleanas — kernel de produção segue lacuna.
    """
    tol = _num(tolerance_m, "tolerance_m")
    if tol <= 0:
        raise ValueError("tolerance_m deve ser > 0")
    if not isinstance(edges, list) or not edges:
        raise ValueError("edges deve ser lista não vazia")
    sewable, excess, degenerate, seen = [], [], [], set()
    worst = 0.0
    for e in edges:
        if not isinstance(e, dict) or not e.get("id"):
            raise ValueError("cada aresta precisa de id")
        if e["id"] in seen:
            raise ValueError(f"aresta duplicada: {e['id']}")
        seen.add(e["id"])
        length = _num(e.get("length_m"), "length_m")
        gap = _num(e.get("gap_m"), "gap_m")
        if length < 0 or gap < 0:
            raise ValueError("length_m/gap_m não podem ser negativos")
        worst = max(worst, gap)
        if length <= tol:
            degenerate.append(e["id"])
        elif gap <= tol:
            sewable.append({"id": e["id"], "gap_m": gap,
                            "budget_used_ratio": round(gap / tol, 6)})
        else:
            excess.append({"id": e["id"], "gap_m": gap,
                           "excess_m": round(gap - tol, 9)})
    return {"edge_count": len(edges), "tolerance_m": tol,
            "sewable_named": sewable, "excess_gap_named": excess,
            "degenerate_named": degenerate,
            "worst_gap_m": worst,
            "within_tolerance_named": not excess and not degenerate,
            "sewing_executed_named": False,
            "production_kernel_named": False, "limits": LIMITS}


# 2) Saúde do modelo: completude declarada, nada inventado
def model_health_scorecard(elements, required_fields=None):
    """Pontua completude de campos declarados por elemento.

    Campo ausente/vazio conta como falta nomeada; nenhum valor é
    inferido ou preenchido. Não é validação normativa nem IDS.
    """
    required = required_fields or ["type", "material", "level",
                                   "classification"]
    if not isinstance(required, list) or not required \
            or not all(isinstance(f, str) and f for f in required):
        raise ValueError("required_fields deve ser lista de nomes")
    if not isinstance(elements, list) or not elements:
        raise ValueError("elements deve ser lista não vazia")
    per_element, missing_by_field, seen = [], {f: 0 for f in required}, set()
    complete = 0
    for el in elements:
        if not isinstance(el, dict) or not el.get("id"):
            raise ValueError("cada elemento precisa de id")
        if el["id"] in seen:
            raise ValueError(f"elemento duplicado: {el['id']}")
        seen.add(el["id"])
        missing = [f for f in required
                   if el.get(f) is None or el.get(f) == ""]
        for f in missing:
            missing_by_field[f] += 1
        if not missing:
            complete += 1
        per_element.append({"id": el["id"], "missing_named": missing,
                            "score": round(1 - len(missing)
                                           / len(required), 6)})
    total_cells = len(elements) * len(required)
    filled = total_cells - sum(missing_by_field.values())
    return {"element_count": len(elements), "required_fields": required,
            "complete_count": complete,
            "completeness_ratio": round(filled / total_cells, 6),
            "missing_by_field_named": missing_by_field,
            "per_element": per_element,
            "values_invented_named": False,
            "normative_validation_named": False, "limits": LIMITS}


# 3) Registro rígido ICP-lite de pontos declarados (Kabsch 2D/3D)
def _centroid(pts):
    return [sum(p[i] for p in pts) / len(pts) for i in range(len(pts[0]))]


def _kabsch_2d(src, dst):
    cs, cd = _centroid(src), _centroid(dst)
    sxx = sxy = 0.0
    for a, b in zip(src, dst):
        ax, ay = a[0] - cs[0], a[1] - cs[1]
        bx, by = b[0] - cd[0], b[1] - cd[1]
        sxx += ax * bx + ay * by
        sxy += ax * by - ay * bx
    theta = math.atan2(sxy, sxx)
    c, s = math.cos(theta), math.sin(theta)
    t = [cd[0] - (c * cs[0] - s * cs[1]),
         cd[1] - (s * cs[0] + c * cs[1])]
    return theta, t


def pointcloud_registration_icp(source, target, iterations=20):
    """ICP 2D ponto-a-ponto mais próximo sobre pontos declarados.

    Sem nuvem real, sem sensor, sem escala (rígido): devolve rotação,
    translação e RMS final; não é levantamento nem fotogrametria.
    """
    if not isinstance(source, list) or len(source) < 3:
        raise ValueError("source precisa de >= 3 pontos")
    if not isinstance(target, list) or len(target) < 3:
        raise ValueError("target precisa de >= 3 pontos")
    src = [_pt(p, 2, "source") for p in source]
    tgt = [_pt(p, 2, "target") for p in target]
    iters = int(iterations)
    if iters < 1 or iters > 200:
        raise ValueError("iterations entre 1 e 200")
    theta_total, trans_total = 0.0, [0.0, 0.0]
    cur = [list(p) for p in src]
    rms = None
    for _ in range(iters):
        pairs = []
        for p in cur:
            best = min(tgt, key=lambda q: (p[0] - q[0]) ** 2
                       + (p[1] - q[1]) ** 2)
            pairs.append(best)
        theta, t = _kabsch_2d(cur, pairs)
        c, s = math.cos(theta), math.sin(theta)
        cur = [[c * p[0] - s * p[1] + t[0],
                s * p[0] + c * p[1] + t[1]] for p in cur]
        # compõe transformação acumulada
        ct, st = math.cos(theta_total), math.sin(theta_total)
        trans_total = [c * trans_total[0] - s * trans_total[1] + t[0],
                       s * trans_total[0] + c * trans_total[1] + t[1]]
        theta_total += theta
        rms = math.sqrt(sum((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2
                            for p, q in zip(cur, pairs)) / len(cur))
        if rms < 1e-12:
            break
    return {"point_count": len(src), "target_count": len(tgt),
            "rotation_deg": round(math.degrees(theta_total), 6),
            "translation": [round(v, 9) for v in trans_total],
            "rms_m": rms, "rigid_only_named": True,
            "local_convergence_named": "ICP local: exige alinhamento inicial próximo; rotação grande pode cair em mínimo local",
            "scale_estimated_named": False,
            "real_scan_named": False, "limits": LIMITS}


# 4) Classe-A: faixas isófotas em CPU sobre rede de controle Bézier
def _bezier_net_point(net, u, v):
    def bern(n, i, t):
        return math.comb(n, i) * t ** i * (1 - t) ** (n - i)
    nu, nv = len(net) - 1, len(net[0]) - 1
    p = [0.0, 0.0, 0.0]
    for i in range(nu + 1):
        for j in range(nv + 1):
            w = bern(nu, i, u) * bern(nv, j, v)
            for k in range(3):
                p[k] += w * net[i][j][k]
    return p


def class_a_isophote_bands(control_net, samples=9, light_dir=(0.0, 0.0, 1.0),
                           band_deg=10.0):
    """Ângulo normal×luz amostrado e quantizado em faixas (CPU).

    Salto de faixa entre vizinhos nomeia descontinuidade candidata;
    GPU/interativo de produção segue lacuna nomeada.
    """
    if not isinstance(control_net, list) or len(control_net) < 2 \
            or any(not isinstance(r, list) or len(r) < 2
                   for r in control_net):
        raise ValueError("control_net deve ser grade >= 2x2")
    net = [[_pt(p, 3, "control_net") for p in row]
           for row in control_net]
    if any(len(r) != len(net[0]) for r in net):
        raise ValueError("control_net deve ser retangular")
    n = int(samples)
    if n < 3 or n > 41:
        raise ValueError("samples entre 3 e 41")
    light = _pt(list(light_dir), 3, "light_dir")
    ln = math.sqrt(sum(c * c for c in light))
    if ln == 0:
        raise ValueError("light_dir nulo")
    light = [c / ln for c in light]
    band = _num(band_deg, "band_deg")
    if band <= 0 or band > 90:
        raise ValueError("band_deg entre 0 e 90")
    eps = 1e-4
    angles, bands = [], []
    for i in range(n):
        row_a, row_b = [], []
        for j in range(n):
            u, v = i / (n - 1), j / (n - 1)
            pu = _bezier_net_point(net, min(u + eps, 1.0), v)
            pu0 = _bezier_net_point(net, max(u - eps, 0.0), v)
            pv = _bezier_net_point(net, u, min(v + eps, 1.0))
            pv0 = _bezier_net_point(net, u, max(v - eps, 0.0))
            du = [pu[k] - pu0[k] for k in range(3)]
            dv = [pv[k] - pv0[k] for k in range(3)]
            normal = [du[1] * dv[2] - du[2] * dv[1],
                      du[2] * dv[0] - du[0] * dv[2],
                      du[0] * dv[1] - du[1] * dv[0]]
            nn = math.sqrt(sum(c * c for c in normal))
            if nn == 0:
                raise ValueError("superfície degenerada na amostragem")
            cosang = abs(sum(normal[k] / nn * light[k]
                             for k in range(3)))
            ang = math.degrees(math.acos(max(-1.0, min(1.0, cosang))))
            row_a.append(round(ang, 4))
            row_b.append(int(ang // band))
        angles.append(row_a)
        bands.append(row_b)
    max_jump = 0
    for i in range(n):
        for j in range(n):
            if i + 1 < n:
                max_jump = max(max_jump,
                               abs(bands[i + 1][j] - bands[i][j]))
            if j + 1 < n:
                max_jump = max(max_jump,
                               abs(bands[i][j + 1] - bands[i][j]))
    return {"samples": n, "band_deg": band, "angles_deg": angles,
            "bands": bands, "max_band_jump_named": max_jump,
            "gpu_executed_named": False,
            "production_class_a_named": False, "limits": LIMITS}


# 5) Nesting: sequência de corte estimada a partir de retângulos postos
def nesting_cut_sequence_estimate(placements, kerf_m=0.0,
                                  cut_speed_m_min=None,
                                  pierce_seconds=None):
    """Perímetro de corte, perfurações e tempo só com taxas declaradas.

    Linha comum entre retângulos adjacentes (aresta coincidente) é
    descontada uma vez; sem taxa declarada, tempo é recusado nomeado.
    Não gera G-code nem caminho de máquina.
    """
    if not isinstance(placements, list) or not placements:
        raise ValueError("placements deve ser lista não vazia")
    kerf = _num(kerf_m, "kerf_m")
    if kerf < 0:
        raise ValueError("kerf_m não pode ser negativo")
    rects, seen = [], set()
    for p in placements:
        if not isinstance(p, dict) or not p.get("name"):
            raise ValueError("cada placement precisa de name")
        if p["name"] in seen:
            raise ValueError(f"placement duplicado: {p['name']}")
        seen.add(p["name"])
        x, y = _num(p.get("x"), "x"), _num(p.get("y"), "y")
        w, d = _num(p.get("w"), "w"), _num(p.get("d"), "d")
        if w <= 0 or d <= 0:
            raise ValueError("w/d devem ser > 0")
        rects.append((p["name"], x, y, w, d))
    perimeter = sum(2 * (w + d) for _, _, _, w, d in rects)
    common = 0.0
    tol = 1e-9
    for a in range(len(rects)):
        for b in range(a + 1, len(rects)):
            _, ax, ay, aw, ad = rects[a]
            _, bx, by, bw, bd = rects[b]
            if abs(ax + aw - bx) < tol or abs(bx + bw - ax) < tol:
                ov = min(ay + ad, by + bd) - max(ay, by)
                if ov > tol:
                    common += ov
            if abs(ay + ad - by) < tol or abs(by + bd - ay) < tol:
                ov = min(ax + aw, bx + bw) - max(ax, bx)
                if ov > tol:
                    common += ov
    cut_length = perimeter - common
    result = {"part_count": len(rects), "kerf_m": kerf,
              "gross_perimeter_m": round(perimeter, 9),
              "common_line_saved_m": round(common, 9),
              "cut_length_m": round(cut_length, 9),
              "pierce_count": len(rects),
              "gcode_generated_named": False, "limits": LIMITS}
    if cut_speed_m_min is None or pierce_seconds is None:
        result["time_estimate_min"] = None
        result["time_refused_named"] = (
            "sem velocidade/perfuração declaradas, tempo não estimado")
    else:
        speed = _num(cut_speed_m_min, "cut_speed_m_min")
        pierce = _num(pierce_seconds, "pierce_seconds")
        if speed <= 0 or pierce < 0:
            raise ValueError("taxas de corte inválidas")
        result["time_estimate_min"] = round(
            cut_length / speed + len(rects) * pierce / 60.0, 6)
        result["time_refused_named"] = None
    return result


# 6) Catálogo: substituição equivalente com licença e SINAPI por UF
def catalog_substitution_gate(original, substitute, dim_tolerance_m=0.005):
    """Aceita substituição só com dimensões dentro da tolerância,
    licença/fonte declaradas e preço SINAPI com UF+regime+data-base
    iguais aos do original (sem média entre estados)."""
    tol = _num(dim_tolerance_m, "dim_tolerance_m")
    if tol < 0:
        raise ValueError("dim_tolerance_m não pode ser negativo")
    for label, item in (("original", original),
                        ("substitute", substitute)):
        if not isinstance(item, dict) or not item.get("name"):
            raise ValueError(f"{label} precisa de name")
    reasons = []
    dims_o = original.get("dims_m") or {}
    dims_s = substitute.get("dims_m") or {}
    if not dims_o:
        reasons.append("original_sem_dimensoes_declaradas")
    deltas = {}
    for key, value in dims_o.items():
        if key not in dims_s:
            reasons.append(f"dimensao_ausente:{key}")
            continue
        delta = abs(_num(dims_s[key], key) - _num(value, key))
        deltas[key] = round(delta, 9)
        if delta > tol:
            reasons.append(f"dimensao_fora_tolerancia:{key}")
    if not substitute.get("license") or not substitute.get("source"):
        reasons.append("substituto_sem_licenca_ou_fonte")
    price_delta = None
    if substitute.get("sinapi_price_brl") is not None:
        for field in ("uf", "regime", "data_base"):
            if not substitute.get(field):
                reasons.append(f"preco_sinapi_sem_{field}")
            elif original.get(field) \
                    and substitute[field] != original[field]:
                reasons.append(f"sinapi_{field}_divergente_sem_media")
        if original.get("sinapi_price_brl") is not None:
            price_delta = round(
                _num(substitute["sinapi_price_brl"], "sinapi_price_brl")
                - _num(original["sinapi_price_brl"],
                       "sinapi_price_brl"), 2)
    return {"original": original["name"],
            "substitute": substitute["name"],
            "accepted_named": not reasons,
            "reasons_named": reasons, "dim_deltas_m": deltas,
            "dim_tolerance_m": tol, "price_delta_brl": price_delta,
            "cross_state_average_named": False,
            "licensed_catalog_named": False, "limits": LIMITS}


# 7) Aprendizado ativo: próximos pontos p/ solver (maximin declarado)
def surrogate_active_learning_plan(samples, candidates, budget=3):
    """Escolhe candidatos longe das amostras e entre si (maximin).

    Proxy de incerteza por distância normalizada; não treina modelo
    nem substitui solver — plano de onde gastar avaliação real.
    """
    if not isinstance(samples, list) or not samples:
        raise ValueError("samples deve ser lista não vazia")
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("candidates deve ser lista não vazia")
    pts = []
    for s in samples:
        x = s.get("x") if isinstance(s, dict) else s
        if not isinstance(x, (list, tuple)) or not x:
            raise ValueError("cada amostra precisa de x")
        pts.append([_num(c, "x") for c in x])
    dim = len(pts[0])
    if any(len(p) != dim for p in pts):
        raise ValueError("amostras com dimensões divergentes")
    cands = [_pt(c, dim, "candidates") for c in candidates]
    k = int(budget)
    if k < 1 or k > len(cands):
        raise ValueError("budget entre 1 e nº de candidatos")
    chosen, pool = [], list(range(len(cands)))
    reference = list(pts)
    while len(chosen) < k:
        best_i, best_d = None, -1.0
        for i in pool:
            d = min(math.dist(cands[i], r) for r in reference)
            if d > best_d:
                best_i, best_d = i, d
        chosen.append({"candidate_index": best_i,
                       "x": cands[best_i],
                       "min_distance_named": round(best_d, 9)})
        reference.append(cands[best_i])
        pool.remove(best_i)
    return {"sample_count": len(pts), "candidate_count": len(cands),
            "budget": k, "next_solver_points": chosen,
            "model_trained_named": False,
            "solver_replaced_named": False, "limits": LIMITS}


# 8) Replay auditável de sessão tipo MCP (dry-run, nada executado)
def mcp_session_replay_audit(manifest, events):
    """Confere eventos declarados contra manifesto/allowlist.

    Escrita sem aprovação nomeada e ferramenta fora do manifesto são
    recusadas no replay; nenhum evento é executado de verdade.
    """
    if not isinstance(manifest, list) or not manifest:
        raise ValueError("manifest deve ser lista não vazia")
    if not isinstance(events, list):
        raise ValueError("events deve ser lista")
    tools = {}
    for t in manifest:
        if not isinstance(t, dict) or not t.get("name"):
            raise ValueError("cada ferramenta precisa de name")
        if t["name"] in tools:
            raise ValueError(f"ferramenta duplicada: {t['name']}")
        tools[t["name"]] = t
    accepted, refused = [], []
    for idx, ev in enumerate(events):
        if not isinstance(ev, dict) or not ev.get("tool"):
            raise ValueError("cada evento precisa de tool")
        name = ev["tool"]
        tool = tools.get(name)
        if tool is None:
            refused.append({"index": idx, "tool": name,
                            "reason_named": "fora_do_manifesto"})
            continue
        action = tool.get("action", "read")
        if action != "read" and not ev.get("approval_named"):
            refused.append({"index": idx, "tool": name,
                            "reason_named":
                            "escrita_sem_aprovacao_nomeada"})
            continue
        accepted.append({"index": idx, "tool": name, "action": action})
    return {"manifest_hash": _hash(manifest),
            "event_count": len(events),
            "accepted_named": accepted, "refused_named": refused,
            "executed_named": False, "real_mcp_named": False,
            "limits": LIMITS}
