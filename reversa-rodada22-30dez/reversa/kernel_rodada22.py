"""Kernel rodada 22 — reversa limpa continuação 23 (31/12/2026).

Clean-room original, só conceitos públicos, stdlib. Aprofunda gaps
nomeados sem fingir produção: healing executado sobre malha declarada
(soldagem/degeneradas/reorientação BFS/volume), refinamento SSI
cilindro×plano com resíduo certificado, retalhos retangulares máximos
de nesting verificados, auditoria de continuidade G0/G1/G2 Classe-A em
CPU, gate de risco/quarentena de inventário DWG sem parse binário,
comparação SINAPI só dentro de UF+regime+data-base (divergência em
quarentena, sem média entre estados), auditoria de idempotência tipo
MCP dry-run e validação leave-one-out de surrogate IDW. Saída =
minuta/triagem; veredito do profissional habilitado/autoridade, selo
NÃO APROVADO, RT vazio. DWG binário, kernel B-rep analítico de
produção, Classe-A GPU, nesting industrial ótimo, catálogo licenciado
e MCP real seguem lacuna nomeada.
"""
import hashlib, json, math
from collections import deque

LIMITS = ("parcial nomeado, nunca paridade; sem DWG binário, kernel "
          "B-rep analítico de produção, Classe-A GPU, nesting "
          "industrial ótimo, catálogo licenciado nem MCP real; "
          "veredito do profissional habilitado/autoridade, selo "
          "NÃO APROVADO, RT vazio")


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


def _sub(a, b):
    return [x - y for x, y in zip(a, b)]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _norm(a):
    return math.sqrt(_dot(a, a))


def _unit(a, name):
    n = _norm(a)
    if n <= 0:
        raise ValueError(f"{name} não pode ser vetor nulo")
    return [c / n for c in a]


# 1) B-rep healing executado sobre malha declarada (não kernel analítico)
def brep_healing_execute_mesh(vertices, faces, weld_tolerance_m=1e-4):
    """Executa soldagem, remoção de degeneradas/duplicadas e
    reorientação consistente (BFS por aresta compartilhada) sobre a
    malha declarada; devolve a malha curada, volume assinado, Euler,
    bordas e não-manifold restantes. Costura analítica/booleanas de
    kernel B-rep de produção seguem lacuna nomeada."""
    tol = _num(weld_tolerance_m, "weld_tolerance_m")
    if tol <= 0:
        raise ValueError("weld_tolerance_m deve ser > 0")
    if not isinstance(vertices, list) or not vertices:
        raise ValueError("vertices deve ser lista não vazia")
    if not isinstance(faces, list) or not faces:
        raise ValueError("faces deve ser lista não vazia")
    pts = [_pt(v, 3, "vertex") for v in vertices]
    parent = list(range(len(pts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            if _norm(_sub(pts[i], pts[j])) <= tol:
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[max(ri, rj)] = min(ri, rj)
    roots = sorted({find(i) for i in range(len(pts))})
    remap = {r: k for k, r in enumerate(roots)}
    # representante = vértice de menor índice do cluster (determinístico)
    healed_v = [list(pts[r]) for r in roots]
    healed_f, dropped_deg, dropped_dup, seen = [], 0, 0, set()
    for fi, face in enumerate(faces):
        if not isinstance(face, (list, tuple)) or len(face) < 3:
            raise ValueError(f"face {fi} precisa de >=3 índices")
        idx = []
        for v in face:
            if isinstance(v, bool) or not isinstance(v, int) \
                    or not 0 <= v < len(pts):
                raise ValueError(f"face {fi}: índice inválido {v!r}")
            idx.append(remap[find(v)])
        # remove vértices consecutivos repetidos após soldagem
        clean = [a for a, b in zip(idx, idx[1:] + idx[:1]) if a != b]
        area2 = 0.0
        if len(clean) >= 3:
            for a, b in zip(clean[1:], clean[2:]):
                area2 += _norm(_cross(_sub(healed_v[a], healed_v[clean[0]]),
                                      _sub(healed_v[b], healed_v[clean[0]])))
        if len(set(clean)) < 3 or area2 <= tol * tol:
            dropped_deg += 1
            continue
        key = frozenset(clean)
        if key in seen:
            dropped_dup += 1
            continue
        seen.add(key)
        healed_f.append(clean)
    if not healed_f:
        raise ValueError("nenhuma face válida após soldagem")
    # reorientação BFS: vizinhas devem percorrer a aresta em sentidos opostos
    edge_faces = {}
    for fi, f in enumerate(healed_f):
        for a, b in zip(f, f[1:] + f[:1]):
            edge_faces.setdefault((min(a, b), max(a, b)), []).append(fi)
    flipped = [False] * len(healed_f)
    visited = [False] * len(healed_f)
    components = 0
    for seed in range(len(healed_f)):
        if visited[seed]:
            continue
        components += 1
        visited[seed] = True
        queue = deque([seed])
        while queue:
            fi = queue.popleft()
            f = healed_f[fi][::-1] if flipped[fi] else healed_f[fi]
            directed = {(a, b) for a, b in zip(f, f[1:] + f[:1])}
            for a, b in list(directed):
                for gj in edge_faces[(min(a, b), max(a, b))]:
                    if gj == fi or visited[gj]:
                        continue
                    g = healed_f[gj]
                    gdir = {(x, y) for x, y in zip(g, g[1:] + g[:1])}
                    # se percorre no mesmo sentido, precisa virar
                    flipped[gj] = (a, b) in gdir
                    visited[gj] = True
                    queue.append(gj)
    healed_f = [f[::-1] if flipped[i] else f
                for i, f in enumerate(healed_f)]
    edge_count = {}
    for f in healed_f:
        for a, b in zip(f, f[1:] + f[:1]):
            edge_count[(min(a, b), max(a, b))] = \
                edge_count.get((min(a, b), max(a, b)), 0) + 1
    boundary = sorted([list(e) for e, c in edge_count.items() if c == 1])
    non_manifold = sorted([list(e) for e, c in edge_count.items()
                           if c > 2])
    volume = 0.0
    for f in healed_f:
        for a, b in zip(f[1:], f[2:]):
            volume += _dot(healed_v[f[0]],
                           _cross(healed_v[a], healed_v[b])) / 6.0
    closed = not boundary and not non_manifold
    outward_flip = False
    if closed and volume < 0:
        healed_f = [f[::-1] for f in healed_f]
        volume = -volume
        outward_flip = True
    used = sorted({i for f in healed_f for i in f})
    return {
        "healed_vertices": healed_v, "healed_faces": healed_f,
        "vertices_before_named": len(pts),
        "vertices_after_weld_named": len(healed_v),
        "faces_before_named": len(faces),
        "faces_after_named": len(healed_f),
        "degenerate_dropped_named": dropped_deg,
        "duplicate_dropped_named": dropped_dup,
        "faces_flipped_named": sum(flipped),
        "outward_flip_named": outward_flip,
        "components_named": components,
        "boundary_edges_named": boundary,
        "non_manifold_edges_named": non_manifold,
        "closed_manifold_named": closed,
        "signed_volume_m3": volume if closed else None,
        "volume_named": ("assinado da malha fechada curada" if closed
                         else "não alegado: malha aberta/não-manifold"),
        "euler_characteristic_named":
            len(used) - len(edge_count) + len(healed_f),
        "healing_executed_on_declared_mesh_named": True,
        "analytic_brep_production_named": False,
        "limits_named": LIMITS,
    }


# 2) SSI cilindro×plano: refinamento Gauss-Newton, resíduo certificado
def ssi_cylinder_plane_refine(points, axis_point, axis_direction,
                              radius_m, plane_normal, plane_offset_m,
                              iterations=30):
    """Refina pontos declarados para a curva cilindro∩plano (círculo,
    elipse, retas ou tangência nomeados) por Gauss-Newton nos dois
    vínculos; devolve resíduo máximo certificado. SSI NURBS aparada de
    produção não é alegado."""
    if not isinstance(points, list) or not points:
        raise ValueError("points deve ser lista não vazia")
    radius = _num(radius_m, "radius_m")
    if radius <= 0:
        raise ValueError("radius_m deve ser > 0")
    offset = _num(plane_offset_m, "plane_offset_m")
    axis_pt = _pt(axis_point, 3, "axis_point")
    axis = _unit(_pt(axis_direction, 3, "axis_direction"),
                 "axis_direction")
    normal = _unit(_pt(plane_normal, 3, "plane_normal"), "plane_normal")
    # distância do eixo ao plano e tipo da interseção
    axis_plane_dist = _dot(normal, axis_pt) - offset
    cos_na = _dot(normal, axis)
    if abs(cos_na) < 1e-12:
        kind = ("retas_paralelas" if abs(axis_plane_dist) < radius
                else "tangente" if abs(abs(axis_plane_dist) - radius)
                < 1e-12 else "vazia")
        semi_major = None
    elif abs(abs(cos_na) - 1.0) < 1e-12:
        kind, semi_major = "circulo", radius
    else:
        kind, semi_major = "elipse", radius / abs(cos_na)
    if kind == "vazia":
        raise ValueError("cilindro e plano não se intersectam")
    refined, residuals = [], []
    for raw in points:
        p = _pt(raw, 3, "point")
        for _ in range(int(iterations)):
            rel = _sub(p, axis_pt)
            axial = _dot(rel, axis)
            radial_vec = [rel[c] - axial * axis[c] for c in range(3)]
            dist = _norm(radial_vec)
            if dist < 1e-15:
                raise ValueError("ponto sobre o eixo: projeção radial "
                                 "indefinida")
            radial = [c / dist for c in radial_vec]
            f = [dist - radius, _dot(normal, p) - offset]
            if max(abs(f[0]), abs(f[1])) < 1e-14:
                break
            # delta = -J^T (J J^T)^-1 f, J = [radial; normal]
            g = _dot(radial, normal)
            det = 1.0 - g * g
            if abs(det) < 1e-14:
                raise ValueError("tangência: gradientes paralelos, "
                                 "refinamento singular nomeado")
            lam = [(-f[0] + g * f[1]) / det, (g * f[0] - f[1]) / det]
            p = [p[c] + lam[0] * radial[c] + lam[1] * normal[c]
                 for c in range(3)]
        rel = _sub(p, axis_pt)
        axial = _dot(rel, axis)
        dist = _norm([rel[c] - axial * axis[c] for c in range(3)])
        residuals.append(max(abs(dist - radius),
                             abs(_dot(normal, p) - offset)))
        refined.append(p)
    return {
        "refined_points": refined,
        "max_residual_m_named": max(residuals),
        "intersection_kind_named": kind,
        "semi_minor_m": radius, "semi_major_m": semi_major,
        "nurbs_ssi_production_named": False,
        "limits_named": LIMITS,
    }


# 3) Nesting: retalhos retangulares máximos verificados (sem G-code)
def nesting_remnant_maximal_rectangles(placements, sheet_w_m, sheet_d_m,
                                       min_w_m=0.0, min_d_m=0.0):
    """Enumera retângulos livres máximos (não contidos em outro livre)
    da chapa após as colocações declaradas, p/ reaproveitamento de
    retalho. Candidatos se sobrepõem entre si (escolher um invalida
    vizinhos); otimalidade de nesting e G-code não são alegados."""
    w = _num(sheet_w_m, "sheet_w_m")
    d = _num(sheet_d_m, "sheet_d_m")
    if w <= 0 or d <= 0:
        raise ValueError("sheet_w_m/sheet_d_m devem ser > 0")
    min_w, min_d = _num(min_w_m, "min_w_m"), _num(min_d_m, "min_d_m")
    if not isinstance(placements, list) or len(placements) > 60:
        raise ValueError("placements deve ser lista com até 60 itens")
    rects = []
    for i, pl in enumerate(placements):
        if not isinstance(pl, dict):
            raise ValueError(f"placement {i} deve ser objeto")
        x, y = _num(pl.get("x"), "x"), _num(pl.get("y"), "y")
        pw, pd = _num(pl.get("w"), "w"), _num(pl.get("d"), "d")
        if pw <= 0 or pd <= 0 or x < 0 or y < 0 \
                or x + pw > w + 1e-12 or y + pd > d + 1e-12:
            raise ValueError(f"placement {i} fora da chapa ou inválido")
        rects.append((x, y, x + pw, y + pd))
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            if a[0] < b[2] - 1e-12 and b[0] < a[2] - 1e-12 \
                    and a[1] < b[3] - 1e-12 and b[1] < a[3] - 1e-12:
                raise ValueError("placements sobrepostos: retalho não "
                                 "alegado sobre layout inválido")
    xs = sorted({0.0, w} | {r[0] for r in rects} | {r[2] for r in rects})
    ys = sorted({0.0, d} | {r[1] for r in rects} | {r[3] for r in rects})
    free = []
    for xi in range(len(xs)):
        for xj in range(xi + 1, len(xs)):
            for yi in range(len(ys)):
                for yj in range(yi + 1, len(ys)):
                    cand = (xs[xi], ys[yi], xs[xj], ys[yj])
                    if cand[2] - cand[0] < min_w - 1e-12 \
                            or cand[3] - cand[1] < min_d - 1e-12:
                        continue
                    if any(cand[0] < r[2] - 1e-12
                           and r[0] < cand[2] - 1e-12
                           and cand[1] < r[3] - 1e-12
                           and r[1] < cand[3] - 1e-12 for r in rects):
                        continue
                    free.append(cand)
    maximal = [c for c in free if not any(
        o is not c and o[0] <= c[0] + 1e-12 and o[1] <= c[1] + 1e-12
        and o[2] >= c[2] - 1e-12 and o[3] >= c[3] - 1e-12
        and o != c for o in free)]
    remnants = [{"x": c[0], "y": c[1], "w": c[2] - c[0],
                 "d": c[3] - c[1], "area_m2": (c[2] - c[0])
                 * (c[3] - c[1])} for c in maximal]
    remnants.sort(key=lambda r: -r["area_m2"])
    used_area = sum((r[2] - r[0]) * (r[3] - r[1]) for r in rects)
    return {
        "remnants_maximal_named": remnants,
        "largest_remnant_named": remnants[0] if remnants else None,
        "sheet_area_m2": w * d, "used_area_m2": used_area,
        "free_area_m2": w * d - used_area,
        "candidates_overlap_each_other_named": True,
        "optimality_proven_named": False, "gcode_generated_named": False,
        "limits_named": LIMITS,
    }


# 4) Classe-A: auditoria G0/G1/G2 na junção de duas Bézier cúbicas (CPU)
def class_a_g2_join_audit(curve_a, curve_b, gap_tol_m=1e-6,
                          angle_tol_deg=0.5, kappa_tol_1_m=0.05):
    """Mede salto de posição (G0), ângulo entre tangentes (G1) e salto
    de curvatura analítica (G2) na junção fim de A × início de B.
    Auditoria CPU amostrada na junção; Classe-A GPU interativa segue
    lacuna nomeada."""
    def parse(curve, name):
        if not isinstance(curve, list) or len(curve) != 4:
            raise ValueError(f"{name} deve ter 4 pontos de controle 2D")
        return [_pt(p, 2, name) for p in curve]

    a, b = parse(curve_a, "curve_a"), parse(curve_b, "curve_b")
    gap_tol = _num(gap_tol_m, "gap_tol_m")
    angle_tol = _num(angle_tol_deg, "angle_tol_deg")
    kappa_tol = _num(kappa_tol_1_m, "kappa_tol_1_m")

    def end_state(pts, at_start):
        if at_start:
            d1 = [3 * (pts[1][c] - pts[0][c]) for c in range(2)]
            d2 = [6 * (pts[2][c] - 2 * pts[1][c] + pts[0][c])
                  for c in range(2)]
            point = pts[0]
        else:
            d1 = [3 * (pts[3][c] - pts[2][c]) for c in range(2)]
            d2 = [6 * (pts[3][c] - 2 * pts[2][c] + pts[1][c])
                  for c in range(2)]
            point = pts[3]
        speed = _norm(d1)
        if speed < 1e-15:
            raise ValueError("tangente nula na junção: G1/G2 indefinidos")
        kappa = (d1[0] * d2[1] - d1[1] * d2[0]) / speed ** 3
        return point, [c / speed for c in d1], kappa

    pa, ta, ka = end_state(a, False)
    pb, tb, kb = end_state(b, True)
    gap = _norm(_sub(pb, pa))
    cosang = max(-1.0, min(1.0, _dot(ta, tb)))
    angle = math.degrees(math.acos(cosang))
    return {
        "gap_m": gap, "tangent_angle_deg": angle,
        "kappa_a_1_m": ka, "kappa_b_1_m": kb,
        "kappa_jump_1_m": abs(kb - ka),
        "g0_named": gap <= gap_tol,
        "g1_named": gap <= gap_tol and angle <= angle_tol,
        "g2_named": gap <= gap_tol and angle <= angle_tol
        and abs(kb - ka) <= kappa_tol,
        "tolerances_named": {"gap_tol_m": gap_tol,
                             "angle_tol_deg": angle_tol,
                             "kappa_tol_1_m": kappa_tol},
        "gpu_executed_named": False,
        "limits_named": LIMITS,
    }


# 5) DWG: gate de risco/quarentena de inventário, sem parse binário
_DWG_VERSIONS = {"AC1009": "R11/R12", "AC1012": "R13", "AC1014": "R14",
                 "AC1015": "2000", "AC1018": "2004", "AC1021": "2007",
                 "AC1024": "2010", "AC1027": "2013", "AC1032": "2018"}


def dwg_inventory_risk_gate(files):
    """Triagem de inventário DWG declarado: assinatura pública
    ACxxxx→versão, fonte obrigatória, duplicado por hash declarado e
    quarentena nomeada; pronto p/ conversão só conhecido+com fonte,
    pela rota DXF ASCII/IFC via ferramenta licenciada do dono. Parse
    do binário proprietário é recusado, nunca executado."""
    if not isinstance(files, list) or not files:
        raise ValueError("files deve ser lista não vazia")
    seen_hash, ready, quarantine, report = {}, [], [], []
    for i, item in enumerate(files):
        if not isinstance(item, dict) or not item.get("name"):
            raise ValueError(f"arquivo {i} precisa de name")
        name = str(item["name"])
        reasons = []
        sig = None
        header = item.get("header_hex")
        if header:
            try:
                sig = bytes.fromhex(str(header)).decode(
                    "ascii", "replace")[:6]
            except ValueError:
                reasons.append("cabecalho_hex_invalido")
        if not sig or len(sig) < 6:
            reasons.append("assinatura_truncada_ou_ausente")
            sig = sig or None
        version = _DWG_VERSIONS.get(sig) if sig else None
        if sig and len(sig) == 6 and version is None:
            reasons.append("assinatura_desconhecida")
        if not item.get("source"):
            reasons.append("fonte_ausente")
        size = item.get("size_bytes")
        if size is not None and (_num(size, "size_bytes") <= 0):
            reasons.append("tamanho_invalido")
        digest = item.get("sha256")
        duplicate_of = None
        if digest:
            if digest in seen_hash:
                duplicate_of = seen_hash[digest]
                reasons.append("duplicado_por_hash_declarado")
            else:
                seen_hash[digest] = name
        entry = {"name": name, "signature_named": sig,
                 "version_named": version, "reasons_named": reasons,
                 "duplicate_of_named": duplicate_of}
        report.append(entry)
        (ready if not reasons else quarantine).append(name)
    return {
        "files_named": report,
        "ready_for_conversion_named": ready,
        "quarantine_named": quarantine,
        "conversion_route_named": ("exportar DXF ASCII/IFC na "
                                   "ferramenta licenciada do dono; "
                                   "aqui só diagnóstico"),
        "binary_parse_executed_named": False,
        "limits_named": LIMITS,
    }


# 6) Catálogo/SINAPI: comparação só dentro de UF+regime+data-base
def catalog_sinapi_quarantine_compare(items, reference,
                                      divergence_tol_pct=20.0):
    """Compara preços declarados apenas dentro do mesmo
    UF+regime+data-base da referência e com fonte; divergência de
    UF/regime/data-base/fonte vai p/ quarentena nomeada e média entre
    estados é recusada. Dentro do grupo, mediana e divergentes do
    limiar são nomeados, sem apagar a divergência."""
    if not isinstance(reference, dict):
        raise ValueError("reference deve ser objeto")
    ref = {k: reference.get(k) for k in ("uf", "regime", "data_base")}
    if not all(ref.values()):
        raise ValueError("reference precisa de uf, regime e data_base")
    tol_pct = _num(divergence_tol_pct, "divergence_tol_pct")
    if tol_pct <= 0:
        raise ValueError("divergence_tol_pct deve ser > 0")
    if not isinstance(items, list) or not items:
        raise ValueError("items deve ser lista não vazia")
    comparable, quarantine = [], []
    for i, item in enumerate(items):
        if not isinstance(item, dict) or not item.get("name"):
            raise ValueError(f"item {i} precisa de name")
        price = _num(item.get("price_brl"), "price_brl")
        if price <= 0:
            raise ValueError(f"item {i}: price_brl deve ser > 0")
        reasons = []
        for k in ("uf", "regime", "data_base"):
            if item.get(k) != ref[k]:
                reasons.append(f"{k}_divergente_ou_ausente")
        if not item.get("source"):
            reasons.append("fonte_ausente")
        entry = {"name": str(item["name"]), "price_brl": price,
                 "reasons_named": reasons}
        (quarantine if reasons else comparable).append(entry)
    median = None
    divergent = []
    if comparable:
        prices = sorted(e["price_brl"] for e in comparable)
        mid = len(prices) // 2
        median = prices[mid] if len(prices) % 2 else \
            (prices[mid - 1] + prices[mid]) / 2
        divergent = [e["name"] for e in comparable
                     if abs(e["price_brl"] - median) / median * 100
                     > tol_pct]
    return {
        "reference_named": ref,
        "comparable_named": comparable,
        "quarantine_named": quarantine,
        "median_comparable_brl": median,
        "divergent_from_median_named": divergent,
        "cross_state_average_named": False,
        "cross_state_average_refusal_named": (
            "média entre UF/regime/data-base diferentes recusada; "
            "divergência em quarentena, sem média entre estados"),
        "limits_named": LIMITS,
    }


# 7) MCP dry-run: auditoria de idempotência/replay, nada executado
def mcp_idempotency_audit(steps):
    """Audita plano tipo MCP: escrita/publicação/exclusão sem chave de
    idempotência é recusada; mesma chave+mesmo payload = replay seguro
    deduplicado; mesma chave+payload diverso = conflito recusado.
    Nada é executado; MCP real ligado a modelo/solver segue lacuna."""
    if not isinstance(steps, list) or not steps:
        raise ValueError("steps deve ser lista não vazia")
    write_actions = {"write", "publish", "delete", "update", "create"}
    accepted, refused, seen = [], [], {}
    for i, step in enumerate(steps):
        if not isinstance(step, dict) or not step.get("id") \
                or not step.get("tool"):
            raise ValueError(f"passo {i} precisa de id e tool")
        sid, action = str(step["id"]), str(step.get("action", "read"))
        key = step.get("idempotency_key")
        payload_hash = _hash(step.get("args") or {})
        if action in write_actions and not key:
            refused.append({"id": sid,
                            "reason_named":
                                "escrita_sem_chave_idempotencia"})
            continue
        if key:
            prior = seen.get(key)
            if prior is not None:
                if prior["payload_hash"] == payload_hash \
                        and prior["tool"] == step["tool"]:
                    accepted.append({"id": sid,
                                     "replay_of_named": prior["id"],
                                     "deduplicated_named": True})
                else:
                    refused.append({"id": sid,
                                    "reason_named":
                                        "chave_reutilizada_payload_"
                                        "diverso"})
                continue
            seen[key] = {"id": sid, "tool": step["tool"],
                         "payload_hash": payload_hash}
        accepted.append({"id": sid, "deduplicated_named": False})
    return {
        "accepted_named": accepted, "refused_named": refused,
        "safe_to_replay_named": not refused,
        "plan_hash": _hash({"accepted": accepted, "refused": refused}),
        "executed_named": False,
        "limits_named": LIMITS,
    }


# 8) Surrogate: validação leave-one-out IDW contra baseline média
def surrogate_loo_validation(samples, power=2.0):
    """Valida surrogate IDW por leave-one-out sobre amostras
    declaradas: resíduo por ponto, RMSE/MAE/máximo e habilidade contra
    baseline da média LOO. Extrapolação fora do envelope das amostras
    não é validada; solver real não é substituído."""
    if not isinstance(samples, list) or len(samples) < 4:
        raise ValueError("samples precisa de >=4 amostras p/ LOO")
    p = _num(power, "power")
    if p <= 0:
        raise ValueError("power deve ser > 0")
    pts, ys = [], []
    for i, s in enumerate(samples):
        if not isinstance(s, dict) or not isinstance(s.get("x"), list) \
                or not s["x"]:
            raise ValueError(f"amostra {i} precisa de x não vazio")
        pts.append([_num(c, "x") for c in s["x"]])
        ys.append(_num(s.get("y"), "y"))
    if len({len(x) for x in pts}) != 1:
        raise ValueError("amostras com dimensões divergentes")
    duplicates = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            if pts[i] == pts[j] and ys[i] != ys[j]:
                duplicates.append([i, j])
    residuals, baseline_residuals = [], []
    for i in range(len(pts)):
        num = den = 0.0
        exact = None
        for j in range(len(pts)):
            if i == j:
                continue
            dist = _norm(_sub(pts[i], pts[j]))
            if dist < 1e-15:
                exact = ys[j]
                break
            weight = 1.0 / dist ** p
            num += weight * ys[j]
            den += weight
        pred = exact if exact is not None else num / den
        residuals.append(ys[i] - pred)
        others = [ys[j] for j in range(len(pts)) if j != i]
        baseline_residuals.append(ys[i] - sum(others) / len(others))

    def stats(res):
        return {"rmse": math.sqrt(sum(r * r for r in res) / len(res)),
                "mae": sum(abs(r) for r in res) / len(res),
                "max_abs": max(abs(r) for r in res)}

    loo, base = stats(residuals), stats(baseline_residuals)
    return {
        "residuals_named": residuals, "loo_named": loo,
        "baseline_mean_loo_named": base,
        "skill_vs_baseline_named":
            1.0 - loo["rmse"] / base["rmse"] if base["rmse"] > 0 else None,
        "duplicate_x_divergent_y_named": duplicates,
        "extrapolation_validated_named": False,
        "solver_replaced_named": False,
        "limits_named": LIMITS,
    }
