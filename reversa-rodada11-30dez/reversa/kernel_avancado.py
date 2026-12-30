"""Kernel avançado clean-room — continuação 4 (30/12/2026).

Só conceitos públicos clássicos, implementação própria, stdlib:
penetração volumétrica ESTIMADA por amostragem voxel/SDF em duas
resoluções (diferença declarada, não é volume exato de B-rep);
nesting multi-start determinístico com direção de fibra declarada e
retalho retangular conservador; SfM PARCIAL (matriz fundamental de
8 pontos normalizada, triangulação DLT, refinamento só de estrutura,
escala por trena — sem detecção/casamento de feições nem calibração);
validação/reparo de casca facetada (soldagem, degeneradas/duplicadas,
orientação consistente por BFS, laços de borda e fechamento em leque
declarado). Nada disto é B-rep analítico, Classe-A ou veredito.
"""
import math, random
from collections import defaultdict, deque
from . import kernel
from .kernel import triangulate as _triangulate_mesh
from .kernel import (_sub, _add, _mul, _dot, _cross, _norm, _unit,
                     sdf, solid_bounds, mesh_report,
                     _BVH, _point_in_mesh, _point_tri_dist,
                     _poly_area, _rotate_poly, _poly_distance,
                     _polys_overlap)

# ------------------------------------------------- penetração estimada
def _element_inside(element):
    """(função dentro(p), caixa, sdf_ou_None)."""
    if element.get("solid"):
        node = element["solid"]
        box = solid_bounds(node)
        if box is None:
            raise ValueError("sólido sem caixa (halfspace solto)")
        return (lambda p: sdf(node, p) <= 0), box, (lambda p: sdf(node, p))
    mesh, _ = kernel.element_mesh(element)
    vs, tris = _triangulate_mesh(mesh["vertices"], mesh["faces"])
    bvh = _BVH(vs, tris)
    box = bvh.root["box"]
    def dist(p):
        return min(_point_tri_dist(p, *[vs[x] for x in t]) for t in tris)
    def signed(p):
        d = dist(p)
        return -d if _point_in_mesh(p, vs, tris, bvh) else d
    return (lambda p: _point_in_mesh(p, vs, tris, bvh)), box, signed

def penetration_estimate(element_a, element_b, coarse=20, fine=40):
    """Volume de interseção estimado por centros de voxel em duas
    resoluções + profundidade de penetração amostrada (limite inferior
    amostrado: máximo de min(-dA,-dB) nos centros dentro de ambos).
    Estimativa declarada com célula e diferença entre resoluções —
    penetração volumétrica EXATA de B-rep segue lacuna."""
    if not (4 <= coarse < fine <= 80):
        raise ValueError("resoluções: 4 <= coarse < fine <= 80")
    in_a, box_a, sd_a = _element_inside(element_a)
    in_b, box_b, sd_b = _element_inside(element_b)
    lo = [max(box_a[i], box_b[i]) for i in range(3)]
    hi = [min(box_a[i + 3], box_b[i + 3]) for i in range(3)]
    if any(hi[i] <= lo[i] for i in range(3)):
        return {"overlap_volume_m3_estimate": 0.0, "exact_zero": True,
                "reason": "caixas envolventes disjuntas",
                "penetration_depth_m_sampled_lower_bound": 0.0,
                "gap": "estimativa voxel; exato B-rep = lacuna"}
    def sample(cells_longest):
        span = [hi[i] - lo[i] for i in range(3)]
        cell = max(span) / cells_longest
        counts = [max(1, math.ceil(span[i] / cell)) for i in range(3)]
        n_in, depth = 0, 0.0
        for i in range(counts[0]):
            for j in range(counts[1]):
                for k in range(counts[2]):
                    p = tuple(lo[m] + (idx + 0.5) * cell
                              for m, idx in enumerate((i, j, k)))
                    if in_a(p) and in_b(p):
                        n_in += 1
                        depth = max(depth, min(-sd_a(p), -sd_b(p)))
        return {"cells_longest_axis": cells_longest, "cell_m": cell,
                "voxels_inside_both": n_in,
                "volume_m3": n_in * cell ** 3,
                "depth_m": depth}
    c, f = sample(coarse), sample(fine)
    return {"overlap_volume_m3_estimate": f["volume_m3"],
            "coarse": c, "fine": f,
            "resolution_difference_m3": abs(f["volume_m3"] - c["volume_m3"]),
            "penetration_depth_m_sampled_lower_bound": f["depth_m"],
            "exact_zero": False,
            "method": "centros de voxel dentro de ambos (SDF ou paridade), "
                      "duas resoluções; profundidade amostrada",
            "gap": "estimativa declarada; volume/depth exatos de B-rep = lacuna"}

# ------------------------------------------------------- nesting v2
def _place_in_order(parts, sheet_w, sheet_d, spacing, angles_deg):
    sheets, unplaced = [], []
    for part in parts:
        base = [(float(x), float(y)) for x, y in part["polygon"]]
        allowed = part.get("allowed_angles_deg", angles_deg)
        if not allowed:
            raise ValueError(f"peça {part.get('name')} sem ângulos permitidos")
        placed = False
        for sheet in sheets + [None]:
            existing = sheet if sheet is not None else []
            best = None
            for angle in allowed:
                rot = _rotate_poly(base, angle)
                w = max(p[0] for p in rot); d = max(p[1] for p in rot)
                if w > sheet_w + 1e-9 or d > sheet_d + 1e-9:
                    continue
                xs, ys = {0.0}, {0.0}
                for _, _, _, _, pp in existing:
                    for px, py in pp:
                        for vx, vy in rot:
                            xs.add(px - vx); ys.add(py - vy)
                for x in sorted(xs):
                    for y in sorted(ys):
                        if x < -1e-9 or y < -1e-9 or \
                                x + w > sheet_w + 1e-9 or \
                                y + d > sheet_d + 1e-9:
                            continue
                        cand = [(vx + x, vy + y) for vx, vy in rot]
                        if all(not _polys_overlap(cand, pp) and
                               _poly_distance(cand, pp) >= spacing - 1e-9
                               for _, _, _, _, pp in existing):
                            key = (round(y, 9), round(x, 9))
                            if best is None or key < best[0]:
                                best = (key, angle, x, y, cand)
            if best is not None:
                _, angle, x, y, cand = best
                entry = (part["name"], angle, x, y, cand)
                if sheet is None:
                    sheets.append([entry])
                else:
                    sheet.append(entry)
                placed = True
                break
        if not placed:
            unplaced.append(part["name"])
    return sheets, unplaced

def _largest_remnant(sheet, sheet_w, sheet_d):
    """Maior retângulo vazio eixo-alinhado (candidatos das bordas das
    caixas das peças; conservador p/ peça côncava — declarado)."""
    boxes = [(min(p[0] for p in pp), min(p[1] for p in pp),
              max(p[0] for p in pp), max(p[1] for p in pp))
             for _, _, _, _, pp in sheet]
    xs = sorted({0.0, sheet_w} | {b[0] for b in boxes} | {b[2] for b in boxes})
    ys = sorted({0.0, sheet_d} | {b[1] for b in boxes} | {b[3] for b in boxes})
    best = {"x": 0.0, "y": 0.0, "w": 0.0, "d": 0.0, "area_m2": 0.0}
    for x0 in xs:
        for x1 in xs:
            if x1 <= x0:
                continue
            for y0 in ys:
                for y1 in ys:
                    if y1 <= y0:
                        continue
                    if any(not (x1 <= b[0] or b[2] <= x0 or
                                y1 <= b[1] or b[3] <= y0) for b in boxes):
                        continue
                    area = (x1 - x0) * (y1 - y0)
                    if area > best["area_m2"]:
                        best = {"x": x0, "y": y0, "w": x1 - x0,
                                "d": y1 - y0, "area_m2": area}
    return best

def nesting_multistart(parts, sheet_w, sheet_d, spacing=0.0,
                       angles_deg=None, shuffles=12, seed=30):
    """Multi-start determinístico: ordenações por área/perímetro/maior
    dimensão/largura + embaralhamentos com semente declarada; ângulos
    por peça (fibra) respeitados. Objetivo lexicográfico: não
    colocadas, nº de chapas, área ocupada da última chapa (bbox).
    Heurística — ótimo global segue lacuna."""
    angles = angles_deg if angles_deg is not None else list(range(0, 180, 15))
    if not parts:
        raise ValueError("parts vazio")
    def poly(p): return [(float(x), float(y)) for x, y in p["polygon"]]
    def perim(p):
        q = poly(p)
        return sum(math.dist(q[i], q[(i + 1) % len(q)]) for i in range(len(q)))
    def maxdim(p):
        q = poly(p)
        return max(max(v[0] for v in q) - min(v[0] for v in q),
                   max(v[1] for v in q) - min(v[1] for v in q))
    strategies = [
        ("area_desc", sorted(parts, key=lambda p: -_poly_area(poly(p)))),
        ("perimetro_desc", sorted(parts, key=lambda p: -perim(p))),
        ("maior_dimensao_desc", sorted(parts, key=lambda p: -maxdim(p))),
        ("area_asc", sorted(parts, key=lambda p: _poly_area(poly(p)))),
    ]
    rng = random.Random(seed)
    for s in range(max(0, int(shuffles))):
        order = list(parts); rng.shuffle(order)
        strategies.append((f"embaralhado_seed{seed}_{s}", order))
    best = None
    for name, order in strategies:
        sheets, unplaced = _place_in_order(order, sheet_w, sheet_d,
                                           spacing, angles)
        last_bbox_area = 0.0
        if sheets:
            pts = [pt for *_, pp in sheets[-1] for pt in pp]
            last_bbox_area = ((max(p[0] for p in pts) - min(p[0] for p in pts)) *
                              (max(p[1] for p in pts) - min(p[1] for p in pts)))
        score = (len(unplaced), len(sheets), round(last_bbox_area, 9))
        if best is None or score < best[0]:
            best = (score, name, sheets, unplaced)
    score, name, sheets, unplaced = best
    used = sum(_poly_area(poly(p)) for p in parts
               if p["name"] not in unplaced)
    return {
        "strategy": name, "attempts": len(strategies), "seed": seed,
        "sheets": [[{"name": n, "angle_deg": a, "x": round(x, 6),
                     "y": round(y, 6)} for n, a, x, y, _ in sheet]
                   for sheet in sheets],
        "sheet_count": len(sheets), "unplaced": unplaced,
        "utilization": used / (len(sheets) * sheet_w * sheet_d)
                       if sheets else 0.0,
        "remnant_last_sheet": _largest_remnant(sheets[-1], sheet_w, sheet_d)
                              if sheets else None,
        "spacing_m": spacing,
        "method": "bottom-left multi-start determinístico, fibra por peça",
        "gap": "heurística; ótimo global/no-fit exato = lacuna"}

# ---------------------------------------------------------- SfM parcial
def _jacobi_eig(matrix):
    """Autodecomposição de matriz simétrica (Jacobi clássico)."""
    n = len(matrix)
    a = [list(map(float, row)) for row in matrix]
    v = [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]
    for _ in range(200):
        off = max((abs(a[p][q]), p, q) for p in range(n)
                  for q in range(p + 1, n)) if n > 1 else (0, 0, 0)
        if off[0] < 1e-14:
            break
        _, p, q = off
        theta = 0.5 * math.atan2(2 * a[p][q], a[q][q] - a[p][p]) \
            if a[p][p] != a[q][q] else math.pi / 4
        c, s = math.cos(theta), math.sin(theta)
        for k in range(n):
            akp, akq = a[k][p], a[k][q]
            a[k][p] = c * akp - s * akq
            a[k][q] = s * akp + c * akq
        for k in range(n):
            apk, aqk = a[p][k], a[q][k]
            a[p][k] = c * apk - s * aqk
            a[q][k] = s * apk + c * aqk
        for k in range(n):
            vkp, vkq = v[k][p], v[k][q]
            v[k][p] = c * vkp - s * vkq
            v[k][q] = s * vkp + c * vkq
    order = sorted(range(n), key=lambda i: a[i][i])
    return ([a[i][i] for i in order],
            [[v[k][i] for k in range(n)] for i in order])  # autovetores

def _matmul(A, B):
    return [[sum(A[i][k] * B[k][j] for k in range(len(B)))
             for j in range(len(B[0]))] for i in range(len(A))]

def _transpose(A):
    return [list(row) for row in zip(*A)]

def _normalize_points(points):
    cx = sum(p[0] for p in points) / len(points)
    cy = sum(p[1] for p in points) / len(points)
    mean_dist = sum(math.hypot(p[0] - cx, p[1] - cy)
                    for p in points) / len(points)
    if mean_dist == 0:
        raise ValueError("pontos degenerados (todos iguais)")
    s = math.sqrt(2) / mean_dist
    T = [[s, 0, -s * cx], [0, s, -s * cy], [0, 0, 1]]
    return [(s * (p[0] - cx), s * (p[1] - cy)) for p in points], T

def fundamental_matrix(points1, points2):
    """8 pontos normalizado (Hartley) + posto 2 forçado. Correspondências
    são ENTRADA declarada: detecção/casamento de feições = lacuna."""
    if len(points1) != len(points2) or len(points1) < 8:
        raise ValueError(">=8 correspondências de mesmo tamanho")
    n1, T1 = _normalize_points(points1)
    n2, T2 = _normalize_points(points2)
    rows = []
    for (x, y), (xp, yp) in zip(n1, n2):
        rows.append([xp * x, xp * y, xp, yp * x, yp * y, yp, x, y, 1.0])
    ata = [[sum(r[i] * r[j] for r in rows) for j in range(9)]
           for i in range(9)]
    _, vecs = _jacobi_eig(ata)
    f = vecs[0]
    F = [f[0:3], f[3:6], f[6:9]]
    # posto 2: SVD via autodecomposição de F^T F
    vals, V = _jacobi_eig(_matmul(_transpose(F), F))
    order = sorted(range(3), key=lambda i: -vals[i])
    sig = [math.sqrt(max(vals[i], 0.0)) for i in order]
    Vt = [V[i] for i in order]
    U = []
    for idx in range(2):
        col = [sum(F[r][k] * Vt[idx][k] for k in range(3)) / sig[idx]
               if sig[idx] > 0 else 0.0 for r in range(3)]
        U.append(col)
    F2 = [[sum(U[m][i] * sig[m] * Vt[m][j] for m in range(2))
           for j in range(3)] for i in range(3)]
    F = _matmul(_transpose(T2), _matmul(F2, T1))
    norm = math.sqrt(sum(x * x for row in F for x in row))
    F = [[x / norm for x in row] for row in F]
    # erro de Sampson médio/máximo (px)
    errs = []
    for (x, y), (xp, yp) in zip(points1, points2):
        Fx = [F[i][0] * x + F[i][1] * y + F[i][2] for i in range(3)]
        Ftx = [F[0][j] * xp + F[1][j] * yp + F[2][j] for j in range(3)]
        num = (xp * Fx[0] + yp * Fx[1] + Fx[2]) ** 2
        den = Fx[0] ** 2 + Fx[1] ** 2 + Ftx[0] ** 2 + Ftx[1] ** 2
        errs.append(math.sqrt(num / den) if den else 0.0)
    return {"F": F, "correspondences": len(points1),
            "sampson_mean_px": sum(errs) / len(errs),
            "sampson_max_px": max(errs),
            "method": "8 pontos normalizado, posto 2 forçado",
            "gap": "detecção/casamento, calibração, cena planar degenerada "
                   "e escala absoluta = lacunas declaradas"}

def make_camera(focal_px, cx, cy, rotation=None, translation=(0, 0, 0)):
    R = rotation or [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    K = [[focal_px, 0, cx], [0, focal_px, cy], [0, 0, 1]]
    Rt = [list(R[i]) + [float(translation[i])] for i in range(3)]
    return _matmul(K, Rt)

def _project(P, X):
    w = P[2][0] * X[0] + P[2][1] * X[1] + P[2][2] * X[2] + P[2][3]
    if w == 0:
        raise ValueError("ponto no plano da câmera (w=0)")
    return ((P[0][0] * X[0] + P[0][1] * X[1] + P[0][2] * X[2] + P[0][3]) / w,
            (P[1][0] * X[0] + P[1][1] * X[1] + P[1][2] * X[2] + P[1][3]) / w,
            w)

def triangulate(points1, points2, P1, P2):
    """DLT por correspondência + erro de reprojeção + quiralidade."""
    if len(points1) != len(points2) or not points1:
        raise ValueError("correspondências de mesmo tamanho, não vazias")
    out, errs, front = [], [], 0
    for (x, y), (xp, yp) in zip(points1, points2):
        A = [[x * P1[2][j] - P1[0][j] for j in range(4)],
             [y * P1[2][j] - P1[1][j] for j in range(4)],
             [xp * P2[2][j] - P2[0][j] for j in range(4)],
             [yp * P2[2][j] - P2[1][j] for j in range(4)]]
        ata = [[sum(r[i] * r[j] for r in A) for j in range(4)]
               for i in range(4)]
        _, vecs = _jacobi_eig(ata)
        X = vecs[0]
        if abs(X[3]) < 1e-12:
            raise ValueError("ponto no infinito (paralaxe nula?)")
        X = [v / X[3] for v in X[:3]]
        p1, p2 = _project(P1, X), _project(P2, X)
        errs.append(math.hypot(p1[0] - x, p1[1] - y))
        errs.append(math.hypot(p2[0] - xp, p2[1] - yp))
        front += 1 if p1[2] > 0 and p2[2] > 0 else 0
        out.append(X)
    rms = math.sqrt(sum(e * e for e in errs) / len(errs))
    return {"points3d": out, "reprojection_rms_px": rms,
            "reprojection_max_px": max(errs),
            "in_front_of_both": front, "count": len(out),
            "method": "triangulação DLT (câmeras declaradas)",
            "gap": "escala só com referência medida; pose/calibração = entrada"}

def refine_structure(points1, points2, P1, P2, points3d, iterations=8):
    """Gauss-Newton numérico só sobre os pontos 3D (câmeras fixas):
    bundle adjustment PARCIAL declarado — poses/intrínsecos não refinam."""
    def residuals(X, obs):
        r = []
        for P, (x, y) in zip((P1, P2), obs):
            px, py, _ = _project(P, X)
            r += [px - x, py - y]
        return r
    def rms_all(pts):
        es = [e for X, o in zip(pts, zip(points1, points2))
              for e in residuals(X, o)]
        return math.sqrt(sum(e * e for e in es) / len(es))
    before = rms_all(points3d)
    refined = []
    for X0, obs in zip(points3d, zip(points1, points2)):
        X = list(X0)
        for _ in range(iterations):
            r = residuals(X, obs)
            J = []
            for m in range(3):
                h = 1e-6 * max(1.0, abs(X[m]))
                Xp = list(X); Xp[m] += h
                rp = residuals(Xp, obs)
                J.append([(rp[i] - r[i]) / h for i in range(4)])
            # (J^T J) dx = -J^T r, J aqui é 3 colunas x 4 linhas
            jtj = [[sum(J[i][k] * J[j][k] for k in range(4))
                    for j in range(3)] for i in range(3)]
            jtr = [sum(J[i][k] * r[k] for k in range(4)) for i in range(3)]
            vals, vecs = _jacobi_eig(jtj)
            dx = [0.0] * 3
            for val, vec in zip(vals, vecs):
                if val < 1e-14:
                    continue
                coef = -sum(vec[i] * jtr[i] for i in range(3)) / val
                for i in range(3):
                    dx[i] += coef * vec[i]
            X = [X[i] + dx[i] for i in range(3)]
            if _norm(dx) < 1e-12:
                break
        refined.append(X)
    return {"points3d": refined, "rms_before_px": before,
            "rms_after_px": rms_all(refined),
            "method": "Gauss-Newton só estrutura (câmeras fixas)",
            "gap": "bundle completo (poses/intrínsecos) = lacuna"}

def sfm_partial(points1, points2, camera1, camera2,
                tape_reference=None):
    """Pipeline parcial: F + triangulação + refinamento de estrutura +
    escala por trena opcional {i, j, real_m}. Entradas declaradas."""
    f = fundamental_matrix(points1, points2)
    tri = triangulate(points1, points2, camera1, camera2)
    ref = refine_structure(points1, points2, camera1, camera2,
                           tri["points3d"])
    result = {"fundamental": f, "triangulation": tri,
              "refinement": ref, "scale": None}
    if tape_reference:
        i, j = tape_reference["i"], tape_reference["j"]
        model = math.dist(ref["points3d"][i], ref["points3d"][j])
        if model == 0:
            raise ValueError("referência de trena com distância nula no modelo")
        scale = float(tape_reference["real_m"]) / model
        result["scale"] = {"scale_m_per_unit": scale,
                           "reference_real_m": tape_reference["real_m"],
                           "points3d_m": [[c * scale for c in X]
                                          for X in ref["points3d"]],
                           "note": "escala da trena declarada; erro da "
                                   "referência propaga p/ tudo"}
    return result

# ------------------------------------------- casca facetada: validar/reparar
def _directed_edges(faces):
    counts = defaultdict(int)
    for f in faces:
        for a, b in zip(f, f[1:] + f[:1]):
            counts[(a, b)] += 1
    return counts

def validate_shell(vertices, faces):
    """Diagnóstico de casca facetada: degeneradas, duplicadas, arestas
    abertas/não-manifold, orientação inconsistente (aresta dirigida
    repetida), componentes, Euler/gênero estimado, volume sinalizado."""
    vs = [tuple(float(x) for x in v) for v in vertices]
    degenerate, seen, duplicates = [], set(), 0
    for idx, f in enumerate(faces):
        if len(set(f)) < 3:
            degenerate.append(idx); continue
        pts = [vs[i] for i in f]
        area2 = _norm(_cross(_sub(pts[1], pts[0]), _sub(pts[2], pts[0])))
        if area2 < 1e-14:
            degenerate.append(idx)
        key = frozenset(f)
        if key in seen:
            duplicates += 1
        seen.add(key)
    directed = _directed_edges(faces)
    undirected = defaultdict(int)
    for (a, b), n in directed.items():
        undirected[tuple(sorted((a, b)))] += n
    open_e = [e for e, n in undirected.items() if n == 1]
    nonman = [e for e, n in undirected.items() if n > 2]
    inconsistent = [e for e, n in directed.items() if n > 1]
    # componentes por adjacência de faces via aresta
    edge_faces = defaultdict(list)
    for idx, f in enumerate(faces):
        for a, b in zip(f, f[1:] + f[:1]):
            edge_faces[tuple(sorted((a, b)))].append(idx)
    adjacency = defaultdict(set)
    for idxs in edge_faces.values():
        for i in idxs:
            adjacency[i].update(j for j in idxs if j != i)
    visited, components = set(), 0
    for i in range(len(faces)):
        if i in visited:
            continue
        components += 1
        queue = deque([i]); visited.add(i)
        while queue:
            for j in adjacency[queue.popleft()]:
                if j not in visited:
                    visited.add(j); queue.append(j)
    report = mesh_report(vs, faces) if faces else {}
    euler = report.get("euler_V_minus_E_plus_F")
    genus = (2 * components - euler) // 2 if euler is not None and \
        not open_e and not nonman else None
    return {"vertices": len(vs), "faces": len(faces),
            "degenerate_faces": degenerate, "duplicate_faces": duplicates,
            "open_edges": len(open_e), "nonmanifold_edges": len(nonman),
            "inconsistent_directed_edges": len(inconsistent),
            "components": components, "euler_V_minus_E_plus_F": euler,
            "genus_estimate": genus,
            "signed_volume_m3": report.get("signed_volume_m3"),
            "watertight": bool(faces) and not open_e and not nonman,
            "orientation_consistent": not inconsistent,
            "note": "facetado; gênero só p/ casca fechada manifold"}

def _boundary_loops(faces):
    directed = _directed_edges(faces)
    nxt = {}
    for (a, b), n in directed.items():
        if n == 1 and directed.get((b, a), 0) == 0:
            nxt.setdefault(a, []).append(b)
    loops, used = [], set()
    for a in list(nxt):
        for b in nxt[a]:
            if (a, b) in used:
                continue
            loop, cur = [a], (a, b)
            while cur not in used:
                used.add(cur)
                loop.append(cur[1])
                candidates = [c for c in nxt.get(cur[1], [])
                              if (cur[1], c) not in used]
                if not candidates:
                    break
                cur = (cur[1], candidates[0])
            if len(loop) > 2 and loop[0] == loop[-1]:
                loops.append(loop[:-1])
    return loops

def repair_shell(vertices, faces, weld_tol=1e-9, fill_holes=False):
    """Reparo declarado: solda vértices por tolerância, remove
    degeneradas/duplicadas, orienta por BFS (vira face vizinha que
    compartilha aresta no mesmo sentido) e, se pedido, fecha laços de
    borda em leque pelo centroide (face nova declarada, pode não ser
    plana). Buraco sem fill_holes continua aberto — não inventa."""
    welded, remap = [], {}
    grid = {}
    for i, v in enumerate(vertices):
        key = tuple(round(float(x) / weld_tol) for x in v) \
            if weld_tol > 0 else tuple(v)
        if key not in grid:
            grid[key] = len(welded)
            welded.append([float(x) for x in v])
        remap[i] = grid[key]
    cleaned, seen = [], set()
    removed = 0
    for f in faces:
        nf = [remap[i] for i in f]
        if len(set(nf)) < 3 or frozenset(nf) in seen:
            removed += 1; continue
        pts = [welded[i] for i in nf]
        if _norm(_cross(_sub(pts[1], pts[0]),
                        _sub(pts[2], pts[0]))) < 1e-14:
            removed += 1; continue
        seen.add(frozenset(nf)); cleaned.append(nf)
    # orientação consistente por BFS
    edge_faces = defaultdict(list)
    for idx, f in enumerate(cleaned):
        for a, b in zip(f, f[1:] + f[:1]):
            edge_faces[tuple(sorted((a, b)))].append((idx, a, b))
    adjacency = defaultdict(list)
    for idxs in edge_faces.values():
        if len(idxs) == 2:
            (i, a1, b1), (j, a2, b2) = idxs
            same = (a1, b1) == (a2, b2)
            adjacency[i].append((j, same))
            adjacency[j].append((i, same))
    flipped = [False] * len(cleaned)
    visited = set()
    for start in range(len(cleaned)):
        if start in visited:
            continue
        visited.add(start); queue = deque([start])
        while queue:
            i = queue.popleft()
            for j, same in adjacency[i]:
                want = flipped[i] ^ same
                if j not in visited:
                    flipped[j] = want; visited.add(j); queue.append(j)
    oriented = [list(reversed(f)) if flipped[i] else list(f)
                for i, f in enumerate(cleaned)]
    # volume negativo => casca virada p/ dentro: inverte tudo (declarado)
    inverted_all = False
    if oriented and validate_shell(welded, oriented)["watertight"]:
        if mesh_report(welded, oriented)["signed_volume_m3"] < 0:
            oriented = [list(reversed(f)) for f in oriented]
            inverted_all = True
    loops = _boundary_loops(oriented)
    filled = 0
    if fill_holes:
        for loop in loops:
            centroid = [sum(welded[i][m] for i in loop) / len(loop)
                        for m in range(3)]
            ci = len(welded); welded.append(centroid)
            for a, b in zip(loop, loop[1:] + loop[:1]):
                oriented.append([ci, b, a]); filled += 1
    return {"vertices": welded, "faces": oriented,
            "before": validate_shell(vertices, faces),
            "after": validate_shell(welded, oriented),
            "welded_vertices": len(vertices) - len(
                {remap[i] for i in remap}),
            "removed_faces": removed,
            "flipped_faces": sum(flipped),
            "inverted_all": inverted_all,
            "boundary_loops": [len(l) for l in loops],
            "filled_faces": filled,
            "note": "leque de fechamento é face nova declarada; "
                    "superfície analítica segue lacuna"}
