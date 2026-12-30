"""Rodada 5 (30/12/2026) — aprofundamento clean-room original.

Só conceitos públicos clássicos (eixos separadores de Gottschalk et al.,
formas fundamentais de Gauss, limite de Catmull-Clark, busca exata com
poda, diff de federação de modelos, superfícies analíticas do IFC4),
implementação própria, só stdlib. Sem código/asset/UI de terceiros.

O que entra: clash exato OBB×OBB por SAT com vetor mínimo de translação,
volume exato caixa×caixa e esfera×esfera, folga/penetração exatas
esfera×caixa; SDF de tubo varrido por polilinha, extrusão de polígono e
revolução de perfil; curvatura NURBS por derivadas analíticas; ponto
limite Catmull-Clark; nesting retangular exato pequeno com prova de
ótimo (poda) p/ medir o gap da heurística; diff de federação entre
revisões + regressão de clash; registro STEP de superfícies analíticas
IFC (plano/cilindro/esfera/toro/B-spline) com leitor e refs conferidas.

O que NÃO entra (lacuna nomeada): B-rep analítico aparado completo
(topologia de arestas/curvas de aparo), DWG binário, Classe-A,
nesting ótimo em escala industrial, certificação buildingSMART,
veredito profissional (RT/fabricante/autoridade decide).
"""
import itertools, math, re

def _sub(a, b): return tuple(a[i] - b[i] for i in range(3))
def _dot(a, b): return sum(a[i] * b[i] for i in range(3))
def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def _norm(a): return math.sqrt(_dot(a, a))
def _unit(a):
    n = _norm(a)
    if n == 0:
        raise ValueError("vetor nulo não tem direção")
    return tuple(x / n for x in a)

# ------------------------------------------------ clash exato OBB (SAT)
def _obb(spec, nome):
    center = tuple(float(x) for x in spec["center"])
    half = tuple(float(x) for x in spec["half"])
    if len(center) != 3 or len(half) != 3 or any(h <= 0 for h in half):
        raise ValueError(f"{nome}: center/half 3D com half>0")
    axes = spec.get("axes") or [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
    axes = [tuple(float(x) for x in ax) for ax in axes]
    if len(axes) != 3:
        raise ValueError(f"{nome}: axes precisa de 3 eixos")
    for i in range(3):
        if abs(_norm(axes[i]) - 1) > 1e-6:
            raise ValueError(f"{nome}: eixo {i} não é unitário")
        for j in range(i + 1, 3):
            if abs(_dot(axes[i], axes[j])) > 1e-6:
                raise ValueError(f"{nome}: eixos {i},{j} não são ortogonais")
    return center, half, axes

def obb_clash(a, b):
    """SAT exato OBB×OBB (15 eixos candidatos). Separado: devolve o eixo
    separador e a folga ao longo dele (limite inferior da folga euclidiana,
    declarado). Sobreposto: profundidade = menor sobreposição entre os
    eixos testados e MTV orientado de A para B."""
    ca, ha, aa = _obb(a, "a"); cb, hb, ab = _obb(b, "b")
    d = _sub(cb, ca)
    candidates = [("a%d" % i, aa[i]) for i in range(3)] + \
                 [("b%d" % i, ab[i]) for i in range(3)]
    for i in range(3):
        for j in range(3):
            cr = _cross(aa[i], ab[j])
            if _norm(cr) > 1e-9:  # eixos paralelos: eixo degenerado, pula
                candidates.append((f"a{i}xb{j}", _unit(cr)))
    worst = None  # (overlap, nome, eixo)
    for nome, axis in candidates:
        ra = sum(ha[i] * abs(_dot(aa[i], axis)) for i in range(3))
        rb = sum(hb[i] * abs(_dot(ab[i], axis)) for i in range(3))
        overlap = ra + rb - abs(_dot(d, axis))
        if worst is None or overlap < worst[0]:
            worst = (overlap, nome, axis)
    overlap, nome, axis = worst
    if overlap < 0:
        return {"clash": False, "separating_axis": nome,
                "axis_gap_m": -overlap,
                "note": "folga ao longo do eixo separador (limite inferior "
                        "da folga euclidiana); SAT exato p/ OBB"}
    sign = 1.0 if _dot(d, axis) >= 0 else -1.0
    mtv = tuple(sign * overlap * x for x in axis)
    return {"clash": True, "penetration_depth_m": overlap,
            "mtv_axis": nome, "mtv_m": list(mtv),
            "note": "profundidade = menor sobreposição SAT; mover B pelo "
                    "MTV separa (tocando); volume exato de OBB girada = lacuna"}

def exact_overlap_volume(a, b):
    """Volume de interseção exato onde há forma fechada simples:
    caixa alinhada×caixa alinhada e esfera×esfera. Esfera×caixa só nos
    casos exatos triviais (disjunto/contido); parcial devolve None com
    motivo — não estima disfarçado de exato."""
    ta, tb = a.get("type"), b.get("type")
    if ta == "box" and tb == "box":
        if a.get("axes") or b.get("axes"):
            raise ValueError("caixa girada: use obb_clash (volume = lacuna)")
        vol = 1.0
        for i in range(3):
            lo = max(a["center"][i] - a["half"][i], b["center"][i] - b["half"][i])
            hi = min(a["center"][i] + a["half"][i], b["center"][i] + b["half"][i])
            vol *= max(0.0, hi - lo)
        return {"volume_m3": vol, "exact": True, "method": "caixa×caixa alinhada"}
    if ta == "sphere" and tb == "sphere":
        r1, r2 = float(a["radius"]), float(b["radius"])
        dist = _norm(_sub(tuple(b["center"]), tuple(a["center"])))
        if dist >= r1 + r2:
            vol = 0.0
        elif dist <= abs(r1 - r2):
            vol = 4.0 / 3.0 * math.pi * min(r1, r2) ** 3
        else:
            vol = (math.pi * (r1 + r2 - dist) ** 2 *
                   (dist ** 2 + 2 * dist * (r1 + r2) - 3 * (r1 - r2) ** 2)
                   / (12 * dist))
        return {"volume_m3": vol, "exact": True, "method": "lente esfera×esfera"}
    if {ta, tb} == {"sphere", "box"}:
        sph, box = (a, b) if ta == "sphere" else (b, a)
        if box.get("axes"):
            raise ValueError("caixa girada: volume esfera×OBB = lacuna")
        clearance = sphere_box_clearance(sph, box)
        r = float(sph["radius"])
        inside_all = all(abs(sph["center"][i] - box["center"][i]) + r
                         <= box["half"][i] for i in range(3))
        if clearance["clearance_m"] >= 0:
            return {"volume_m3": 0.0, "exact": True, "method": "disjunto"}
        if inside_all:
            return {"volume_m3": 4.0 / 3.0 * math.pi * r ** 3,
                    "exact": True, "method": "esfera contida na caixa"}
        return {"volume_m3": None, "exact": False,
                "method": "esfera×caixa parcial sem forma fechada aqui; "
                          "use penetration_estimate (voxel declarado)",
                "clearance": clearance}
    raise ValueError(f"par sem volume exato implementado: {ta}×{tb}")

def sphere_box_clearance(sphere, box):
    """Folga exata esfera×caixa alinhada: distância do centro à caixa − r.
    Centro dentro: penetração = r + menor distância do centro a uma face."""
    c, r = sphere["center"], float(sphere["radius"])
    if r <= 0:
        raise ValueError("radius>0")
    if box.get("axes"):
        raise ValueError("caixa girada: transforme p/ o referencial da caixa")
    delta = [abs(c[i] - box["center"][i]) - box["half"][i] for i in range(3)]
    outside = math.sqrt(sum(max(x, 0.0) ** 2 for x in delta))
    if outside > 0:
        return {"clearance_m": outside - r, "center_inside": False,
                "clash": outside < r}
    depth_face = min(-x for x in delta)
    return {"clearance_m": -(r + depth_face), "center_inside": True,
            "clash": True, "penetration_depth_m": r + depth_face}

# --------------------------------------- SDF: tubo, extrusão, revolução
def _seg_dist_3d(p, a, b):
    ab = _sub(b, a); t = 0.0
    denom = _dot(ab, ab)
    if denom > 0:
        t = max(0.0, min(1.0, _dot(_sub(p, a), ab) / denom))
    q = tuple(a[i] + t * ab[i] for i in range(3))
    return _norm(_sub(p, q))

def pipe_sdf(points, radius, p):
    """Tubo de raio constante varrido por polilinha (junções esféricas).
    Distância exata ao eixo − raio."""
    if len(points) < 2 or radius <= 0:
        raise ValueError("pipe: >=2 pontos e radius>0")
    pts = [tuple(float(x) for x in q) for q in points]
    return min(_seg_dist_3d(tuple(p), pts[i], pts[i + 1])
               for i in range(len(pts) - 1)) - float(radius)

def _poly_sdf_2d(polygon, p):
    """SDF 2D de polígono simples (sinal por paridade de raio)."""
    if len(polygon) < 3:
        raise ValueError("polígono com >=3 vértices")
    dist = min(_seg_dist_3d((p[0], p[1], 0), (polygon[i][0], polygon[i][1], 0),
                            (polygon[(i + 1) % len(polygon)][0],
                             polygon[(i + 1) % len(polygon)][1], 0))
               for i in range(len(polygon)))
    inside, n = False, len(polygon)
    for i in range(n):
        x1, y1 = polygon[i]; x2, y2 = polygon[(i + 1) % n]
        if (y1 > p[1]) != (y2 > p[1]) and \
                p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
            inside = not inside
    return -dist if inside else dist

def extruded_polygon_sdf(polygon, z0, z1, p):
    """Prisma reto: SDF 2D do perfil combinado com o intervalo em z
    (combinação exata fora dos cantos, padrão clássico de extrusão)."""
    if not z1 > z0:
        raise ValueError("z1>z0")
    d2 = _poly_sdf_2d(polygon, (p[0], p[1]))
    dz = max(z0 - p[2], p[2] - z1)
    w = (d2, dz)
    return min(max(w), 0.0) + math.hypot(max(w[0], 0.0), max(w[1], 0.0))

def revolved_profile_sdf(profile_rz, p):
    """Sólido de revolução em torno do eixo z: perfil fechado (r,z), r>=0.
    Distância no plano meridiano (rho,z); exata longe do eixo, declarada
    aproximada perto dele (rho pequeno)."""
    if any(q[0] < 0 for q in profile_rz):
        raise ValueError("perfil de revolução exige r>=0")
    rho = math.hypot(p[0], p[1])
    return _poly_sdf_2d([tuple(q) for q in profile_rz], (rho, p[2]))

def sample_volume(sdf_fn, bounds, n=40):
    """Volume por centros de voxel (estimativa declarada, célula nomeada)."""
    if not 4 <= n <= 120:
        raise ValueError("n entre 4 e 120")
    lo, hi = bounds[:3], bounds[3:]
    cell = [(hi[i] - lo[i]) / n for i in range(3)]
    inside = 0
    for i in range(n):
        x = lo[0] + (i + 0.5) * cell[0]
        for j in range(n):
            y = lo[1] + (j + 0.5) * cell[1]
            for k in range(n):
                if sdf_fn((x, y, lo[2] + (k + 0.5) * cell[2])) <= 0:
                    inside += 1
    return {"volume_m3_estimate": inside * cell[0] * cell[1] * cell[2],
            "cell_m": cell, "inside_voxels": inside, "n_per_axis": n,
            "note": "estimativa por voxel; não é volume exato de B-rep"}

# ------------------------------------------- NURBS: derivadas/curvatura
def _clamped_knots(n_ctrl, degree):
    inner = n_ctrl - degree - 1
    if inner < 0:
        raise ValueError("rede menor que grau+1")
    knots = [0.0] * (degree + 1) + \
            [(i + 1) / (inner + 1) for i in range(inner)] + \
            [1.0] * (degree + 1)
    return knots

def _basis_all(n_ctrl, degree, u, knots):
    """Bases B-spline e derivadas 1ª/2ª em u (recorrência de Cox-de Boor
    com derivada clássica). Devolve listas (N, dN, ddN) de tamanho n_ctrl."""
    u = min(max(u, 0.0), 1.0)
    if u == 1.0:
        u = 1.0 - 1e-12
    # grau 0
    N = [0.0] * (len(knots) - 1)
    for i in range(len(knots) - 1):
        if knots[i] <= u < knots[i + 1]:
            N[i] = 1.0
    levels = [N]
    for deg in range(1, degree + 1):
        prev = levels[-1]
        cur = [0.0] * (len(knots) - 1 - deg)
        for i in range(len(cur)):
            d1 = knots[i + deg] - knots[i]
            d2 = knots[i + deg + 1] - knots[i + 1]
            if d1 > 0:
                cur[i] += (u - knots[i]) / d1 * prev[i]
            if d2 > 0:
                cur[i] += (knots[i + deg + 1] - u) / d2 * prev[i + 1]
        levels.append(cur)
    def deriv(level):
        """Derivada das bases de grau `level` a partir das de grau level-1."""
        if level == 0:
            return [0.0] * len(levels[0])
        prev = levels[level - 1]
        out = [0.0] * (len(knots) - 1 - level)
        for i in range(len(out)):
            d1 = knots[i + level] - knots[i]
            d2 = knots[i + level + 1] - knots[i + 1]
            if d1 > 0:
                out[i] += level / d1 * prev[i]
            if d2 > 0:
                out[i] -= level / d2 * prev[i + 1]
        return out
    base = levels[degree][:n_ctrl]
    d1 = deriv(degree)[:n_ctrl] if degree >= 1 else [0.0] * n_ctrl
    # 2ª derivada: derivar a expressão da 1ª (bases de grau-1 derivadas)
    if degree >= 2:
        dprev = deriv(degree - 1)
        dd = [0.0] * (len(knots) - 1 - degree)
        for i in range(len(dd)):
            a = knots[i + degree] - knots[i]
            b = knots[i + degree + 1] - knots[i + 1]
            if a > 0:
                dd[i] += degree / a * dprev[i]
            if b > 0:
                dd[i] -= degree / b * dprev[i + 1]
        d2 = dd[:n_ctrl]
    else:
        d2 = [0.0] * n_ctrl
    return base, d1, d2

def nurbs_curvature(control_net, u=0.5, v=0.5, degree_u=3, degree_v=3,
                    weights=None):
    """Ponto, derivadas parciais e curvaturas gaussiana/média/principais
    por formas fundamentais (derivadas analíticas da base, regra do
    quociente no caso racional). Sinal de H segue a normal Su×Sv."""
    nu, nv = len(control_net), len(control_net[0])
    if any(len(row) != nv for row in control_net):
        raise ValueError("rede de controle retangular")
    w = weights or [[1.0] * nv for _ in range(nu)]
    ku, kv = _clamped_knots(nu, degree_u), _clamped_knots(nv, degree_v)
    Bu, dBu, ddBu = _basis_all(nu, degree_u, u, ku)
    Bv, dBv, ddBv = _basis_all(nv, degree_v, v, kv)
    # somas ponderadas A (vetor) e W (escalar) e derivadas
    def acc(fu, fv):
        vec, scal = [0.0] * 3, 0.0
        for i in range(nu):
            for j in range(nv):
                c = fu[i] * fv[j] * w[i][j]
                scal += c
                for k in range(3):
                    vec[k] += c * float(control_net[i][j][k])
        return vec, scal
    A, W = acc(Bu, Bv); Au, Wu = acc(dBu, Bv); Av, Wv = acc(Bu, dBv)
    Auu, Wuu = acc(ddBu, Bv); Avv, Wvv = acc(Bu, ddBv); Auv, Wuv = acc(dBu, dBv)
    if abs(W) < 1e-14:
        raise ValueError("peso total nulo no ponto")
    S = [A[k] / W for k in range(3)]
    Su = [(Au[k] - S[k] * Wu) / W for k in range(3)]
    Sv = [(Av[k] - S[k] * Wv) / W for k in range(3)]
    Suu = [(Auu[k] - 2 * Su[k] * Wu - S[k] * Wuu) / W for k in range(3)]
    Svv = [(Avv[k] - 2 * Sv[k] * Wv - S[k] * Wvv) / W for k in range(3)]
    Suv = [(Auv[k] - Su[k] * Wv - Sv[k] * Wu - S[k] * Wuv) / W
           for k in range(3)]
    nvec = _cross(tuple(Su), tuple(Sv)); nn = _norm(nvec)
    if nn < 1e-14:
        raise ValueError("ponto singular (Su×Sv≈0): curvatura indefinida")
    normal = tuple(x / nn for x in nvec)
    E, F, G = _dot(Su, Su), _dot(Su, Sv), _dot(Sv, Sv)
    L, M, Nn = _dot(Suu, normal), _dot(Suv, normal), _dot(Svv, normal)
    denom = E * G - F * F
    K = (L * Nn - M * M) / denom
    H = (E * Nn - 2 * F * M + G * L) / (2 * denom)
    disc = max(H * H - K, 0.0)
    return {"point": S, "normal": list(normal),
            "gaussian_curvature": K, "mean_curvature": H,
            "principal_curvatures": [H - math.sqrt(disc), H + math.sqrt(disc)],
            "first_form": {"E": E, "F": F, "G": G},
            "second_form": {"L": L, "M": M, "N": Nn},
            "note": "curvatura analítica no ponto; Classe-A/aparo = lacuna"}

def catmull_clark_limit(vertices, faces):
    """Ponto limite de cada vértice (fórmula clássica do limite
    Catmull-Clark p/ malha quad dominante): (n²P + 4Σvizinhos de aresta
    + Σvértices opostos das faces) / (n(n+5)), n = valência."""
    vs = [tuple(float(x) for x in v) for v in vertices]
    edge_nb = [set() for _ in vs]; face_opp = [[] for _ in vs]
    valence = [0] * len(vs)
    for f in faces:
        if len(f) != 4:
            raise ValueError("limite implementado p/ faces quad")
        for idx, vi in enumerate(f):
            valence[vi] += 1
            edge_nb[vi].add(f[(idx + 1) % 4]); edge_nb[vi].add(f[(idx - 1) % 4])
            face_opp[vi].append(f[(idx + 2) % 4])
    limits, extraordinary = [], 0
    for i, p in enumerate(vs):
        n = valence[i]
        if n == 0:
            raise ValueError(f"vértice {i} sem face")
        if n != 4:
            extraordinary += 1
        acc = [n * n * p[k] for k in range(3)]
        for j in edge_nb[i]:
            for k in range(3):
                acc[k] += 4 * vs[j][k]
        for j in face_opp[i]:
            for k in range(3):
                acc[k] += vs[j][k]
        limits.append([x / (n * (n + 5)) for x in acc])
    return {"limit_points": limits, "valences": valence,
            "extraordinary_vertices": extraordinary,
            "note": "limite SubD; conversão SubD→NURBS aparado = lacuna"}

# -------------------------------- nesting exato pequeno (prova de ótimo)
def nesting_exato_retangulos(parts, sheet_w, sheet_d, spacing=0.0,
                             allow_rotate=True, max_parts=9):
    """Ótimo provado p/ retângulos pequenos: tenta k chapas a partir do
    limite inferior por área e busca com poda (posições candidatas nas
    bordas das já colocadas). Recusa acima de max_parts — escala
    industrial segue heurística declarada (multi-start da rodada 4)."""
    if len(parts) > max_parts:
        raise ValueError(f"exato limitado a {max_parts} peças (recebido "
                         f"{len(parts)}); use nesting_multistart")
    if sheet_w <= 0 or sheet_d <= 0 or spacing < 0:
        raise ValueError("chapa positiva e spacing>=0")
    items = []
    for p in parts:
        w, d = float(p["w"]), float(p["d"])
        if w <= 0 or d <= 0:
            raise ValueError("peça com w/d>0")
        fits = (w <= sheet_w and d <= sheet_d) or \
               (allow_rotate and d <= sheet_w and w <= sheet_d)
        if not fits:
            return {"feasible": False, "reason": f"peça {p.get('name')} não "
                    "cabe na chapa em nenhuma orientação permitida",
                    "proven": True}
        items.append({"name": p.get("name", "?"), "w": w, "d": d})
    items.sort(key=lambda p: -(p["w"] * p["d"]))
    area_lb = math.ceil(sum(p["w"] * p["d"] for p in items)
                        / (sheet_w * sheet_d) - 1e-12)
    nodes = [0]
    def overlaps(x, y, w, d, placed):
        for q in placed:
            if not (x + w + spacing <= q["x"] + 1e-12 or
                    q["x"] + q["w"] + spacing <= x + 1e-12 or
                    y + d + spacing <= q["y"] + 1e-12 or
                    q["y"] + q["d"] + spacing <= y + 1e-12):
                return True
        return False
    def search(idx, sheets):
        nodes[0] += 1
        if idx == len(items):
            return sheets
        p = items[idx]
        orientations = [(p["w"], p["d"], False)]
        if allow_rotate and p["w"] != p["d"]:
            orientations.append((p["d"], p["w"], True))
        tried_empty = False
        for si, placed in enumerate(sheets):
            if not placed:
                if tried_empty:
                    continue  # simetria: chapas vazias são iguais
                tried_empty = True
            xs = sorted({0.0} | {q["x"] + q["w"] + spacing for q in placed})
            ys = sorted({0.0} | {q["y"] + q["d"] + spacing for q in placed})
            seen = set()
            for w, d, rot in orientations:
                for x in xs:
                    for y in ys:
                        if x + w > sheet_w + 1e-12 or y + d > sheet_d + 1e-12:
                            continue
                        key = (x, y, w, d)
                        if key in seen or overlaps(x, y, w, d, placed):
                            continue
                        seen.add(key)
                        placed.append({"name": p["name"], "x": x, "y": y,
                                       "w": w, "d": d, "rotated": rot})
                        got = search(idx + 1, sheets)
                        if got is not None:
                            return got
                        placed.pop()
        return None
    for k in range(max(area_lb, 1), len(items) + 1):
        got = search(0, [[] for _ in range(k)])
        if got is not None:
            used = [s for s in got if s]
            return {"feasible": True, "sheets": len(used),
                    "placements_per_sheet": used,
                    "area_lower_bound": area_lb,
                    "proven_optimal": True, "search_nodes": nodes[0],
                    "note": "ótimo provado p/ este tamanho; gap da "
                            "heurística = chapas dela − este número"}
    raise AssertionError("inalcançável: 1 peça/chapa sempre cabe")

# --------------------------- federação: diff de revisões + regressão
def federacao_diff(antes, depois, tol_m=1e-6):
    """Diff entre duas revisões federadas (elementos por id, bbox
    [xmin,ymin,zmin,xmax,ymax,zmax]): novos, removidos, movidos
    (deslocamento do centro), redimensionados e props alteradas."""
    def index(elems, nome):
        out = {}
        for e in elems:
            if e["id"] in out:
                raise ValueError(f"id duplicado em {nome}: {e['id']}")
            if len(e["bbox"]) != 6:
                raise ValueError(f"bbox de {e['id']} precisa de 6 valores")
            out[e["id"]] = e
        return out
    a, b = index(antes, "antes"), index(depois, "depois")
    added = sorted(set(b) - set(a)); removed = sorted(set(a) - set(b))
    moved, resized, props_changed, unchanged = [], [], [], []
    max_disp = 0.0
    for eid in sorted(set(a) & set(b)):
        ba, bb = a[eid]["bbox"], b[eid]["bbox"]
        ca = [(ba[i] + ba[i + 3]) / 2 for i in range(3)]
        cb = [(bb[i] + bb[i + 3]) / 2 for i in range(3)]
        disp = math.sqrt(sum((cb[i] - ca[i]) ** 2 for i in range(3)))
        size_a = [ba[i + 3] - ba[i] for i in range(3)]
        size_b = [bb[i + 3] - bb[i] for i in range(3)]
        changed = False
        if disp > tol_m:
            moved.append({"id": eid, "displacement_m": disp,
                          "from_center": ca, "to_center": cb})
            max_disp = max(max_disp, disp); changed = True
        if any(abs(size_b[i] - size_a[i]) > tol_m for i in range(3)):
            resized.append({"id": eid, "from_size": size_a, "to_size": size_b})
            changed = True
        pa, pb = a[eid].get("props", {}), b[eid].get("props", {})
        keys = sorted(k for k in set(pa) | set(pb) if pa.get(k) != pb.get(k))
        if keys:
            props_changed.append({"id": eid, "keys": keys}); changed = True
        if not changed:
            unchanged.append(eid)
    return {"added": added, "removed": removed, "moved": moved,
            "resized": resized, "props_changed": props_changed,
            "unchanged": unchanged, "max_displacement_m": max_disp,
            "summary": {"antes": len(a), "depois": len(b),
                        "added": len(added), "removed": len(removed),
                        "moved": len(moved), "resized": len(resized),
                        "props_changed": len(props_changed),
                        "unchanged": len(unchanged)}}

def clash_regressao(antes, depois):
    """Compara conjuntos de clash por par de ids (ordem irrelevante):
    novos = regressão, resolvidos, persistentes."""
    def pairs(rows):
        out = set()
        for r in rows:
            pair = tuple(sorted((r["a"], r["b"])))
            if pair[0] == pair[1]:
                raise ValueError("clash de elemento consigo mesmo")
            out.add(pair)
        return out
    pa, pb = pairs(antes), pairs(depois)
    new = sorted(pb - pa); resolved = sorted(pa - pb)
    return {"new_clashes": [list(p) for p in new],
            "resolved_clashes": [list(p) for p in resolved],
            "persistent_clashes": [list(p) for p in sorted(pa & pb)],
            "regression": bool(new),
            "summary": {"antes": len(pa), "depois": len(pb),
                        "new": len(new), "resolved": len(resolved),
                        "persistent": len(pa & pb)}}

# ---------------- IFC: superfícies analíticas (registro STEP + leitura)
_SURFACE_TYPES = {"plane": "IFCPLANE", "cylinder": "IFCCYLINDRICALSURFACE",
                  "sphere": "IFCSPHERICALSURFACE",
                  "torus": "IFCTOROIDALSURFACE",
                  "bspline": "IFCBSPLINESURFACEWITHKNOTS"}

def _num(v):
    return repr(round(float(v), 9))

def write_ifc_superficies(project_name, faces):
    """STEP IFC4 com superfícies analíticas nomeadas (placement + parâmetro).
    Sem curvas de aparo/topologia de casca — registro de superfícies, não
    B-rep aparado completo nem certificação; declarado no cabeçalho."""
    lines = ["ISO-10303-21;", "HEADER;",
             "FILE_DESCRIPTION(('reversa rodada5: superficies analiticas, "
             "sem aparo/topologia, nao certificado'),'2;1');",
             f"FILE_NAME('{str(project_name).replace(chr(39), chr(39)*2)}',"
             "'2026-12-30T00:00:00',('reversa'),(''),'', '', '');",
             "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
    nxt = itertools.count(1)
    def emit(text):
        i = next(nxt); lines.append(f"#{i}={text};"); return i
    for face in faces:
        t = face.get("type")
        if t not in _SURFACE_TYPES:
            raise ValueError(f"superfície desconhecida: {t} "
                             f"(aceitas: {sorted(_SURFACE_TYPES)})")
        origin = face.get("origin", (0, 0, 0))
        axis = _unit(tuple(face.get("axis", (0, 0, 1))))
        ref = face.get("ref_direction", (1, 0, 0))
        if abs(_dot(axis, _unit(tuple(ref)))) > 1 - 1e-9:
            raise ValueError("ref_direction paralela ao eixo")
        p = emit("IFCCARTESIANPOINT((%s))" % ",".join(_num(x) for x in origin))
        d1 = emit("IFCDIRECTION((%s))" % ",".join(_num(x) for x in axis))
        d2 = emit("IFCDIRECTION((%s))" % ",".join(_num(x) for x in ref))
        place = emit(f"IFCAXIS2PLACEMENT3D(#{p},#{d1},#{d2})")
        if t == "plane":
            emit(f"IFCPLANE(#{place})")
        elif t == "cylinder":
            emit(f"IFCCYLINDRICALSURFACE(#{place},{_num(face['radius'])})")
        elif t == "sphere":
            emit(f"IFCSPHERICALSURFACE(#{place},{_num(face['radius'])})")
        elif t == "torus":
            emit(f"IFCTOROIDALSURFACE(#{place},{_num(face['major_radius'])},"
                 f"{_num(face['minor_radius'])})")
        else:  # bspline: rede de pontos + nós clampados uniformes
            net = face["control_net"]; du = int(face.get("degree_u", 3))
            dv = int(face.get("degree_v", 3))
            rows = []
            for row in net:
                ids = [emit("IFCCARTESIANPOINT((%s))"
                            % ",".join(_num(x) for x in pt)) for pt in row]
                rows.append("(" + ",".join(f"#{i}" for i in ids) + ")")
            def knots(n_ctrl, deg):
                inner = n_ctrl - deg - 1
                if inner < 0:
                    raise ValueError("rede B-spline menor que grau+1")
                mult = [deg + 1] + [1] * inner + [deg + 1]
                vals = [0.0] + [(i + 1) / (inner + 1)
                                 for i in range(inner)] + [1.0]
                return mult, vals
            mu, ku = knots(len(net), du); mv, kv = knots(len(net[0]), dv)
            emit("IFCBSPLINESURFACEWITHKNOTS(%d,%d,(%s),.UNSPECIFIED.,"
                 ".F.,.F.,.F.,(%s),(%s),(%s),(%s),.UNSPECIFIED.)" % (
                     du, dv, ",".join(rows),
                     ",".join(map(str, mu)), ",".join(map(str, mv)),
                     ",".join(_num(x) for x in ku),
                     ",".join(_num(x) for x in kv)))
    lines += ["ENDSEC;", "END-ISO-10303-21;"]
    return "\n".join(lines) + "\n"

_ENTITY_RE = re.compile(r"^#(\d+)=([A-Z0-9]+)\((.*)\);$")

def read_ifc_superficies(text):
    """Lê o registro acima: entidades, superfícies com parâmetros,
    referências pendentes (deve ser zero) e schema declarado."""
    entities, refs = {}, set()
    for raw in text.splitlines():
        m = _ENTITY_RE.match(raw.strip())
        if not m:
            continue
        eid, etype, args = int(m.group(1)), m.group(2), m.group(3)
        if eid in entities:
            raise ValueError(f"entidade duplicada #{eid}")
        entities[eid] = (etype, args)
        refs.update(int(x) for x in re.findall(r"#(\d+)", args))
    surfaces = []
    for eid, (etype, args) in sorted(entities.items()):
        if etype in _SURFACE_TYPES.values():
            nums = [float(x) for x in
                    re.findall(r"(?<![#\w])-?\d+\.\d+(?:e-?\d+)?", args)]
            surfaces.append({"id": eid, "type": etype, "numbers": nums})
    return {"entities": len(entities), "surfaces": surfaces,
            "surface_counts": {t: sum(1 for s in surfaces if s["type"] == t)
                               for t in sorted({s["type"] for s in surfaces})},
            "dangling_refs": sorted(refs - set(entities)),
            "schema_ifc4": "FILE_SCHEMA(('IFC4'))" in text,
            "note": "superfícies sem aparo/topologia; B-rep aparado e "
                    "certificação buildingSMART = lacuna"}
