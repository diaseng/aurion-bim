"""Kernel rodada 17 (continuação 18, 30/12/2026) — clean-room original.

Aprofunda os gaps nomeados da rodada 16 sem copiar código/assets/UI de
Autodesk/CATIA/SolidWorks/Alias, só conceitos públicos clássicos:
auditoria DWG em lote sem parse do binário proprietário, fronteira de
Pareto exata de catálogo sob orçamentos, clash contínuo (varredura
temporal exata entre caixas), booleana exata de caixas alinhadas por
compressão de coordenadas, offset de retalho Bézier com certificado
focal, continuidade G2 + pente de curvatura entre retalhos, nesting em
faixa exato branch-and-bound pequeno e filete rolling-ball exato entre
planos. Só stdlib. Parcial declarado nunca é paridade: cada função
nomeia o limite e quem segue à frente.
"""
import math
from . import kernel_rodada16 as k16


def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: finito esperado")
    return v


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _norm(a):
    return math.sqrt(_dot(a, a))


def _pt3(p, nome):
    if not isinstance(p, (list, tuple)) or len(p) != 3:
        raise ValueError(f"{nome}: ponto 3D esperado")
    return [_f(p[0], nome), _f(p[1], nome), _f(p[2], nome)]


# ------------------------------------------- DWG: auditoria em lote
def dwg_batch_migration_audit(files):
    """Audita um lote só pelas assinaturas públicas DWG: contagem por
    versão, tamanho total, duplicados nomeados e prontidão de
    migração. Nenhum binário proprietário é parseado; arquivo não-DWG
    é recusado nomeado sem derrubar o lote."""
    if not isinstance(files, list) or not files:
        raise ValueError("files: lista não vazia esperada")
    if len(files) > 500:
        raise ValueError("files: lote máximo declarado de 500")
    audited, refused, by_version, seen = [], [], {}, {}
    total_size = 0
    for entry in files:
        if not isinstance(entry, dict) or not entry.get("name"):
            raise ValueError("files[]: name esperado")
        name = str(entry["name"])
        try:
            diag = k16.dwg_migration_diagnosis(
                entry.get("header_text"), entry.get("header_base64"),
                entry.get("file_size_bytes"))
        except ValueError as exc:
            refused.append({"name": name, "refusal_named": str(exc)})
            continue
        size = diag["file_size_bytes"] or 0
        total_size += size
        key = (diag["signature"], size)
        duplicate_of = seen.get(key)
        seen.setdefault(key, name)
        version = diag["version_public"] or "desconhecida-nomeada"
        by_version[version] = by_version.get(version, 0) + 1
        audited.append({"name": name, "signature": diag["signature"],
                        "version_public": diag["version_public"],
                        "file_size_bytes": diag["file_size_bytes"],
                        "duplicate_of_named": duplicate_of,
                        "parse_refused_named": True})
    known = sum(1 for a in audited if a["version_public"])
    return {
        "file_count": len(files), "audited_count": len(audited),
        "refused_named": refused, "by_version_public": by_version,
        "total_size_bytes": total_size,
        "duplicate_count_named": sum(
            1 for a in audited if a["duplicate_of_named"]),
        "migration_readiness_known_fraction": (
            known / len(files) if files else 0.0),
        "files": audited,
        "migration_order_named": [
            "converter primeiro as versões conhecidas em lote",
            "isolar recusados/desconhecidos para conferência manual",
            "auditar cada DXF/IFC resultante antes de usar"],
        "limits": ("só assinaturas públicas; DWG binário proprietário "
                   "não parseado — Autodesk à frente em DWG nativo/"
                   "ecossistema; parcial, nunca paridade")}


# ------------------------------------ Catálogo: fronteira de Pareto
def catalog_pareto_frontier(entries, budgets_brl):
    """Fronteira de Pareto custo×valor do catálogo: ótimo exato da
    rodada 16 em cada orçamento declarado, pontos dominados removidos
    nomeados. Ótimo só sobre itens/valores declarados."""
    if not isinstance(budgets_brl, list) or not budgets_brl:
        raise ValueError("budgets_brl: lista não vazia esperada")
    if len(budgets_brl) > 25:
        raise ValueError("budgets_brl: máximo declarado de 25 pontos")
    budgets = sorted({_f(b, "budgets_brl[]") for b in budgets_brl})
    if budgets[0] < 0:
        raise ValueError("budgets_brl >= 0 esperado")
    points = []
    for budget in budgets:
        opt = k16.catalog_budget_optimizer(entries, budget)
        points.append({"budget_brl": budget,
                       "total_cost_brl": opt["total_cost_brl"],
                       "total_value": opt["total_value"],
                       "selected_skus": opt["selected_skus"],
                       "refused_named": opt["refused_named"]})
    frontier, dominated = [], []
    for p in points:
        if any(q is not p and q["total_cost_brl"] <= p["total_cost_brl"]
               and q["total_value"] >= p["total_value"]
               and (q["total_cost_brl"] < p["total_cost_brl"]
                    or q["total_value"] > p["total_value"])
               for q in points):
            dominated.append(p["budget_brl"])
        elif not any(q["total_cost_brl"] == p["total_cost_brl"]
                     and q["total_value"] == p["total_value"]
                     for q in frontier):
            frontier.append(p)
    values = [p["total_value"] for p in frontier]
    return {
        "frontier": frontier, "dominated_budgets_named": dominated,
        "frontier_point_count": len(frontier),
        "value_monotonic_non_decreasing": all(
            values[i] <= values[i + 1] + 1e-12
            for i in range(len(values) - 1)),
        "certificate": {"method": "ótimo exato por orçamento "
                                   "(branch-and-bound rodada 16) + "
                                   "filtro de dominância de Pareto",
                        "optimal_in_declared_space": True},
        "limits": ("ótimo sobre itens/valores declarados; catálogo "
                   "licenciado/ecossistema/base instalada seguem "
                   "lacuna — Autodesk à frente; parcial, nunca "
                   "paridade")}


# --------------------------------- Clash contínuo: varredura temporal
def _box(box, nome):
    if not isinstance(box, (list, tuple)) or len(box) != 6:
        raise ValueError(f"{nome}: caixa [xmin,ymin,zmin,xmax,ymax,zmax]")
    b = [_f(v, nome) for v in box]
    if any(b[i] > b[i + 3] for i in range(3)):
        raise ValueError(f"{nome}: mínimo maior que máximo")
    return b


def _overlap_interval(moving, velocity, static, duration):
    lo, hi = 0.0, duration
    for i in range(3):
        a0, a1 = moving[i], moving[i + 3]
        b0, b1 = static[i], static[i + 3]
        v = velocity[i]
        if abs(v) < 1e-15:
            if a1 < b0 or b1 < a0:
                return None
            continue
        # a0+v t <= b1  e  b0 <= a1+v t
        t1 = (b0 - a1) / v
        t2 = (b1 - a0) / v
        lo = max(lo, min(t1, t2))
        hi = min(hi, max(t1, t2))
        if lo > hi:
            return None
    return [lo, hi]


def _box_distance(a, b):
    d2 = 0.0
    for i in range(3):
        gap = max(b[i] - a[i + 3], a[i] - b[i + 3], 0.0)
        d2 += gap * gap
    return math.sqrt(d2)


def clash_sweep_continuous(moving_box, velocity_m_s, static_box,
                           duration_s, clearance_m=0.0):
    """Clash contínuo exato entre caixa móvel (velocidade constante
    declarada) e caixa fixa: intervalo temporal de sobreposição pelo
    método das lajes, intervalo de violação de folga e distância
    mínima (função convexa, busca dourada). Caixas alinhadas; malha/
    B-rep em movimento segue lacuna."""
    moving = _box(moving_box, "moving_box")
    static = _box(static_box, "static_box")
    velocity = _pt3(velocity_m_s, "velocity_m_s")
    duration = _f(duration_s, "duration_s")
    clearance = _f(clearance_m, "clearance_m")
    if duration <= 0 or clearance < 0:
        raise ValueError("duration_s > 0 e clearance_m >= 0 esperados")
    overlap = _overlap_interval(moving, velocity, static, duration)
    expanded = [static[i] - clearance for i in range(3)] + \
               [static[i + 3] + clearance for i in range(3)]
    breach = _overlap_interval(moving, velocity, expanded, duration)

    def dist_at(t):
        moved = [moving[i] + velocity[i] * t for i in range(3)] + \
                [moving[i + 3] + velocity[i] * t for i in range(3)]
        return _box_distance(moved, static)

    lo_t, hi_t = 0.0, duration
    inv_phi = (math.sqrt(5) - 1) / 2
    c = hi_t - inv_phi * (hi_t - lo_t)
    d = lo_t + inv_phi * (hi_t - lo_t)
    for _ in range(200):
        if dist_at(c) < dist_at(d):
            hi_t, d = d, c
            c = hi_t - inv_phi * (hi_t - lo_t)
        else:
            lo_t, c = c, d
            d = lo_t + inv_phi * (hi_t - lo_t)
    t_min = (lo_t + hi_t) / 2
    return {
        "overlap_interval_s": overlap,
        "overlap_duration_s": (overlap[1] - overlap[0]
                               if overlap else 0.0),
        "collides_named": overlap is not None,
        "clearance_m": clearance,
        "clearance_breach_interval_s": breach,
        "min_distance_m": dist_at(t_min), "t_min_distance_s": t_min,
        "distance_at_start_m": dist_at(0.0),
        "distance_at_end_m": dist_at(duration),
        "certificate": {"method": "lajes exatas por eixo (intervalo "
                                   "analítico) + busca dourada sobre "
                                   "distância convexa",
                        "exact_for_aligned_boxes": True},
        "limits": ("caixas alinhadas e velocidade constante "
                   "declarados; clash de malha/B-rep aparado em "
                   "movimento segue lacuna — CATIA/SolidWorks à "
                   "frente; parcial, nunca paridade")}


# --------------------------- Booleana exata de caixas alinhadas
def brep_boolean_boxes_exact(boxes_a, boxes_b, operation="union"):
    """Booleana exata (união/interseção/diferença) de conjuntos de
    caixas alinhadas por compressão de coordenadas: volume e área
    exposta exatos por células, componentes nomeados. B-rep curvo/
    aparado geral segue lacuna."""
    if operation not in ("union", "intersection", "difference"):
        raise ValueError("operation: union|intersection|difference")
    sets = []
    for nome, boxes in (("boxes_a", boxes_a), ("boxes_b", boxes_b)):
        if not isinstance(boxes, list) or not boxes:
            raise ValueError(f"{nome}: lista não vazia esperada")
        if len(boxes) > 64:
            raise ValueError(f"{nome}: máximo declarado de 64 caixas")
        sets.append([_box(b, nome) for b in boxes])
    coords = []
    for axis in range(3):
        vals = sorted({b[axis] for s in sets for b in s} |
                      {b[axis + 3] for s in sets for b in s})
        coords.append(vals)

    def inside(box_set, center):
        return any(all(b[i] <= center[i] <= b[i + 3] for i in range(3))
                   for b in box_set)

    cells = {}
    volume = 0.0
    for i in range(len(coords[0]) - 1):
        for j in range(len(coords[1]) - 1):
            for k in range(len(coords[2]) - 1):
                center = [(coords[a][idx] + coords[a][idx + 1]) / 2
                          for a, idx in enumerate((i, j, k))]
                in_a, in_b = inside(sets[0], center), \
                    inside(sets[1], center)
                keep = {"union": in_a or in_b,
                        "intersection": in_a and in_b,
                        "difference": in_a and not in_b}[operation]
                if keep:
                    dims = [coords[a][idx + 1] - coords[a][idx]
                            for a, idx in enumerate((i, j, k))]
                    cells[(i, j, k)] = dims
                    volume += dims[0] * dims[1] * dims[2]
    area = 0.0
    for (i, j, k), dims in cells.items():
        for axis, step in enumerate(((1, 0, 0), (-1, 0, 0), (0, 1, 0),
                                     (0, -1, 0), (0, 0, 1),
                                     (0, 0, -1))):
            neighbor = (i + step[0], j + step[1], k + step[2])
            if neighbor not in cells:
                others = [a for a in range(3) if a != axis // 2]
                area += dims[others[0]] * dims[others[1]]
    seen, components = set(), 0
    for cell in cells:
        if cell in seen:
            continue
        components += 1
        stack = [cell]
        while stack:
            cur = stack.pop()
            if cur in seen or cur not in cells:
                continue
            seen.add(cur)
            for step in ((1, 0, 0), (-1, 0, 0), (0, 1, 0),
                         (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                stack.append((cur[0] + step[0], cur[1] + step[1],
                              cur[2] + step[2]))
    return {
        "operation": operation, "volume_m3": volume,
        "exposed_area_m2": area, "cell_count": len(cells),
        "component_count_named": components,
        "empty_named": not cells,
        "certificate": {"method": "compressão de coordenadas: "
                                   "células exatas entre planos das "
                                   "caixas declaradas",
                        "exact_for_aligned_boxes": True},
        "limits": ("só caixas alinhadas aos eixos; booleanas B-rep "
                   "curvo/aparado de produção seguem lacuna — "
                   "CATIA/SolidWorks à frente; parcial, nunca "
                   "paridade")}


# --------------------------------- Bézier cúbico: base analítica
def _bernstein(t):
    u = 1 - t
    return [u ** 3, 3 * u * u * t, 3 * u * t * t, t ** 3]


def _bernstein_d(t):
    u = 1 - t
    return [-3 * u * u, 3 * u * u - 6 * u * t,
            6 * u * t - 3 * t * t, 3 * t * t]


def _bernstein_dd(t):
    return [6 * (1 - t), -12 + 18 * t, 6 - 18 * t, 6 * t]


def _net(control_net):
    if not isinstance(control_net, list) or len(control_net) != 4 or \
            any(not isinstance(r, list) or len(r) != 4
                for r in control_net):
        raise ValueError("control_net: rede Bézier cúbica 4×4 esperada")
    return [[_pt3(p, "control_net") for p in row]
            for row in control_net]


def _bezier(net, u, v, du_order=0, dv_order=0):
    bu = (_bernstein, _bernstein_d, _bernstein_dd)[du_order](u)
    bv = (_bernstein, _bernstein_d, _bernstein_dd)[dv_order](v)
    return [sum(bu[i] * bv[j] * net[i][j][a]
                for i in range(4) for j in range(4))
            for a in range(3)]


def _surface_frame(net, u, v):
    p = _bezier(net, u, v)
    pu, pv = _bezier(net, u, v, 1, 0), _bezier(net, u, v, 0, 1)
    puu = _bezier(net, u, v, 2, 0)
    puv = _bezier(net, u, v, 1, 1)
    pvv = _bezier(net, u, v, 0, 2)
    n_raw = _cross(pu, pv)
    n_len = _norm(n_raw)
    if n_len < 1e-14:
        raise ValueError("superfície singular nomeada na amostra")
    n = [x / n_len for x in n_raw]
    e, f_, g = _dot(pu, pu), _dot(pu, pv), _dot(pv, pv)
    l_, m_, n_ = _dot(puu, n), _dot(puv, n), _dot(pvv, n)
    denom = e * g - f_ * f_
    if abs(denom) < 1e-18:
        raise ValueError("métrica degenerada nomeada na amostra")
    gauss = (l_ * n_ - m_ * m_) / denom
    mean = (e * n_ - 2 * f_ * m_ + g * l_) / (2 * denom)
    disc = max(mean * mean - gauss, 0.0)
    k1, k2 = mean + math.sqrt(disc), mean - math.sqrt(disc)
    return {"p": p, "pu": pu, "pv": pv, "normal": n,
            "gauss": gauss, "mean": mean, "k1": k1, "k2": k2,
            "normal_curvature_u": l_ / e if e else 0.0}


def nurbs_offset_certificate(control_net, offset_m, samples=9):
    """Offset de retalho Bézier cúbico ao longo da normal analítica,
    com certificado focal: offset seguro nomeado quando |d| fica
    abaixo do menor raio principal amostrado; risco de auto-
    interseção nomeado quando cruza. Offset NURBS aparado de
    produção segue lacuna."""
    net = _net(control_net)
    offset = _f(offset_m, "offset_m")
    samples = int(samples)
    if not 3 <= samples <= 33:
        raise ValueError("samples entre 3 e 33 esperado")
    max_abs_k, offset_points, gauss_values = 0.0, [], []
    for iu in range(samples):
        row = []
        for iv in range(samples):
            frame = _surface_frame(net, iu / (samples - 1),
                                   iv / (samples - 1))
            max_abs_k = max(max_abs_k, abs(frame["k1"]),
                            abs(frame["k2"]))
            gauss_values.append(frame["gauss"])
            row.append([frame["p"][a] + offset * frame["normal"][a]
                        for a in range(3)])
        offset_points.append(row)
    focal_radius = (1.0 / max_abs_k) if max_abs_k > 1e-14 else None
    safe = focal_radius is None or abs(offset) < focal_radius
    return {
        "offset_m": offset, "samples": samples,
        "offset_points": offset_points,
        "max_abs_principal_curvature_sampled": max_abs_k,
        "focal_radius_min_sampled_m": focal_radius,
        "offset_safe_named": safe,
        "self_intersection_risk_named": not safe,
        "gauss_curvature_range_sampled": [min(gauss_values),
                                          max(gauss_values)],
        "certificate": {"method": "derivadas analíticas de Bézier + "
                                   "formas fundamentais I/II; raio "
                                   "focal amostrado declarado",
                        "sampled_not_global_proof": True},
        "limits": ("retalho Bézier cúbico único amostrado; offset "
                   "NURBS aparado/costurado de produção segue "
                   "lacuna — CATIA/Alias à frente; parcial, nunca "
                   "paridade")}


def classe_a_g2_comb_certificate(net_a, net_b, samples=9):
    """Continuidade G0/G1/G2 na costura u=1 de A × u=0 de B (Bézier
    cúbicos) + pente de curvatura da seção: saltos de posição, ângulo
    tangente e curvatura normal amostrados nomeados. Classe-A GPU/
    interativa segue lacuna."""
    a, b = _net(net_a), _net(net_b)
    samples = int(samples)
    if not 3 <= samples <= 33:
        raise ValueError("samples entre 3 e 33 esperado")
    pos_jumps, angles, curv_jumps, comb = [], [], [], []
    for iv in range(samples):
        v = iv / (samples - 1)
        fa = _surface_frame(a, 1.0, v)
        fb = _surface_frame(b, 0.0, v)
        pos_jumps.append(_norm(_sub(fa["p"], fb["p"])))
        cosang = _dot(fa["pu"], fb["pu"]) / (
            _norm(fa["pu"]) * _norm(fb["pu"]) + 1e-18)
        angles.append(math.degrees(math.acos(
            max(-1.0, min(1.0, cosang)))))
        curv_jumps.append(abs(fa["normal_curvature_u"] -
                              fb["normal_curvature_u"]))
        comb.append({"v": v,
                     "curvature_a": fa["normal_curvature_u"],
                     "curvature_b": fb["normal_curvature_u"]})
    return {
        "samples": samples,
        "g0_position_jump_max_m": max(pos_jumps),
        "g1_tangent_angle_max_deg": max(angles),
        "g2_normal_curvature_jump_max": max(curv_jumps),
        "g0_named": max(pos_jumps) < 1e-9,
        "g1_named": max(angles) < 1e-6,
        "g2_named": max(curv_jumps) < 1e-9,
        "curvature_comb": comb,
        "certificate": {"method": "derivadas analíticas de Bézier na "
                                   "costura declarada; saltos "
                                   "amostrados, não prova global",
                        "sampled_not_global_proof": True},
        "limits": ("dois retalhos cúbicos amostrados; Classe-A "
                   "interativa GPU/tempo real segue lacuna — "
                   "Alias/CATIA à frente; parcial, nunca paridade")}


# ------------------------------ Nesting em faixa exato (pequeno)
def nesting_strip_exact(parts, strip_width_m, kerf_m=0.0):
    """Nesting em faixa de largura fixa minimizando comprimento:
    branch-and-bound exato pequeno (sequências × posições candidatas
    de bordas, rotações 0/90 se permitidas), limite inferior por área
    e gap certificado. Escala industrial/formas livres segue lacuna."""
    width = _f(strip_width_m, "strip_width_m")
    kerf = _f(kerf_m, "kerf_m")
    if width <= 0 or kerf < 0:
        raise ValueError("strip_width_m > 0 e kerf_m >= 0 esperados")
    if not isinstance(parts, list) or not parts:
        raise ValueError("parts: lista não vazia esperada")
    rects = []
    for part in parts:
        if not isinstance(part, dict):
            raise ValueError("parts[]: objeto esperado")
        w = _f(part.get("w"), "parts[].w") + kerf
        d = _f(part.get("d"), "parts[].d") + kerf
        qty = int(part.get("qty", 1))
        if w <= 0 or d <= 0 or qty < 1:
            raise ValueError("parts[]: w/d/qty positivos esperados")
        for _ in range(qty):
            rects.append({"name": str(part.get("name", "peca")),
                          "w": w, "d": d,
                          "rotatable": bool(part.get(
                              "rotatable", True))})
    if len(rects) > 9:
        raise ValueError("máximo declarado de 9 peças p/ exato")
    eff_width = width + kerf
    for r in rects:
        if min(r["w"], r["d"]) > eff_width + 1e-12 or \
                (not r["rotatable"] and r["w"] > eff_width + 1e-12):
            raise ValueError(f"peça {r['name']} maior que a faixa")
    rects.sort(key=lambda r: -r["w"] * r["d"])
    area = sum(r["w"] * r["d"] for r in rects)
    lower = max(area / eff_width,
                max(min(r["w"], r["d"]) if r["rotatable"]
                    else r["d"] for r in rects))
    best = {"length": float("inf"), "placements": None}
    nodes = [0]
    node_cap = 300000

    def overlaps(x, y, w, d, placed):
        return any(x < px + pw - 1e-12 and px < x + w - 1e-12 and
                   y < py + pd - 1e-12 and py < y + d - 1e-12
                   for px, py, pw, pd, _ in placed)

    def search(remaining, placed, length):
        nodes[0] += 1
        if nodes[0] > node_cap or length >= best["length"] - 1e-12:
            return
        if not remaining:
            best["length"] = length
            best["placements"] = list(placed)
            return
        seen_sig = set()
        for idx, rect in enumerate(remaining):
            sig = (round(rect["w"], 9), round(rect["d"], 9),
                   rect["rotatable"])
            if sig in seen_sig:
                continue
            seen_sig.add(sig)
            orientations = [(rect["w"], rect["d"])]
            if rect["rotatable"] and abs(rect["w"] - rect["d"]) > 1e-12:
                orientations.append((rect["d"], rect["w"]))
            for w, d in orientations:
                if w > eff_width + 1e-12:
                    continue
                xs = sorted({0.0} | {p[0] + p[2] for p in placed})
                ys = sorted({0.0} | {p[1] + p[3] for p in placed})
                for x in xs:
                    if x + w > eff_width + 1e-12:
                        continue
                    for y in ys:
                        if overlaps(x, y, w, d, placed):
                            continue
                        new_length = max(length, y + d)
                        if new_length >= best["length"] - 1e-12 and \
                                len(remaining) > 1:
                            continue
                        placed.append((x, y, w, d, rect["name"]))
                        search(remaining[:idx] + remaining[idx + 1:],
                               placed, new_length)
                        placed.pop()

    search(rects, [], 0.0)
    if best["placements"] is None:
        raise ValueError("sem arranjo na faixa declarada")
    length = best["length"] - kerf if kerf else best["length"]
    certified = nodes[0] <= node_cap
    return {
        "strip_width_m": width, "kerf_m": kerf,
        "length_m": length, "lower_bound_length_m": lower - kerf
        if kerf else lower,
        "gap_m": max(length - (lower - kerf if kerf else lower), 0.0),
        "optimal_certified": certified,
        "nodes_explored": nodes[0], "node_cap_named": node_cap,
        "placements": [{"name": name, "x": x, "y": y,
                        "w": w - kerf, "d": d - kerf}
                       for x, y, w, d, name in best["placements"]],
        "utilization": (sum((r["w"] - kerf) * (r["d"] - kerf)
                            for r in rects) / (width * length)
                        if length else 0.0),
        "certificate": {"method": "branch-and-bound sobre sequências "
                                   "e posições candidatas de bordas; "
                                   "limite inferior por área",
                        "optimal_in_declared_space": certified},
        "limits": ("retângulos pequenos declarados; nesting ótimo "
                   "global industrial/formas livres em escala segue "
                   "lacuna; parcial, nunca paridade")}


# --------------------------- Filete rolling-ball entre planos
def fillet_rolling_ball_planes(dihedral_deg, radius_m, edge_length_m=1.0):
    """Filete rolling-ball exato entre duas faces planas com ângulo
    diedro interno declarado: distância de tangência, arco, área de
    seção removida/adicionada e volume ao longo da aresta reta.
    Filete superfície×superfície geral segue lacuna."""
    phi_deg = _f(dihedral_deg, "dihedral_deg")
    radius = _f(radius_m, "radius_m")
    edge = _f(edge_length_m, "edge_length_m")
    if not 0 < phi_deg < 360 or abs(phi_deg - 180) < 1e-9:
        raise ValueError("dihedral_deg interno (0,360) exceto 180")
    if radius <= 0 or edge <= 0:
        raise ValueError("radius_m/edge_length_m > 0 esperados")
    phi = math.radians(phi_deg)
    convex = phi_deg < 180
    half = phi / 2 if convex else (2 * math.pi - phi) / 2
    tangent_distance = radius / math.tan(half)
    arc_angle = math.pi - 2 * half
    arc_length = radius * arc_angle
    section_area = abs(radius * tangent_distance -
                       radius * radius * arc_angle / 2)
    return {
        "dihedral_deg": phi_deg, "radius_m": radius,
        "edge_length_m": edge,
        "kind_named": "convexo_arredondamento" if convex
        else "concavo_filete",
        "tangent_distance_from_edge_m": tangent_distance,
        "arc_angle_deg": math.degrees(arc_angle),
        "arc_length_m": arc_length,
        "section_area_m2": section_area,
        "volume_along_edge_m3": section_area * edge,
        "certificate": {"method": "geometria exata da seção "
                                   "transversal (círculo tangente "
                                   "aos dois planos)",
                        "exact_for_planar_faces": True},
        "limits": ("faces planas e aresta reta declaradas; filete "
                   "superfície×superfície geral/variável segue "
                   "lacuna — CATIA/SolidWorks à frente; parcial, "
                   "nunca paridade")}
