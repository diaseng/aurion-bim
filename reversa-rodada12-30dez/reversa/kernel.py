"""Kernel geométrico aproximado declarado — continuação 3 (30/12/2026).

Clean-room, só conceitos públicos clássicos (campo de distância com sinal,
CSG, marching tetrahedra, BVH, B-spline/NURBS de Cox-de Boor, IFC faceted
B-rep), implementação própria, só stdlib.

O que isto É: sólido analítico por SDF+CSG amostrado em malha triangular
com erro controlado pela resolução declarada; clash de malha com BVH;
superfície B-spline/NURBS avaliada e tesselada com desvio medido; nesting
com ângulos livres candidatos; IFC com casca fechada facetada.
O que isto NÃO é: B-rep analítico livre (faces NURBS exatas com topologia
de arestas aparadas), DWG binário, Classe-A, nem veredito profissional.
Concorrentes seguem à frente em kernel exato/catálogo/ecossistema.
"""
import heapq, math
from collections import defaultdict

# ---------------------------------------------------------------- vetores
def _sub(a, b): return tuple(a[i] - b[i] for i in range(3))
def _add(a, b): return tuple(a[i] + b[i] for i in range(3))
def _mul(a, s): return tuple(x * s for x in a)
def _dot(a, b): return sum(a[i] * b[i] for i in range(3))
def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def _norm(a): return math.sqrt(_dot(a, a))
def _unit(a):
    n = _norm(a)
    return tuple(x / n for x in a) if n > 0 else (0.0, 0.0, 0.0)

# ---------------------------------------------------------------- SDF/CSG
def sdf(node, p):
    """Distância com sinal (negativa dentro) de primitiva ou árvore CSG.
    Primitivas: sphere{center,radius}, box{center,half,rounding?},
    cylinder{center,radius,height} (eixo z), torus{center,major,minor}
    (plano xy), halfspace{normal,offset} (d = n·p - offset).
    CSG: {op: union|intersect|subtract, a, b} — min/max clássicos;
    distância exata na primitiva, aproximada após CSG (declarado)."""
    op = node.get("op")
    if op:
        da, db = sdf(node["a"], p), sdf(node["b"], p)
        if op == "union": return min(da, db)
        if op == "intersect": return max(da, db)
        if op == "subtract": return max(da, -db)
        raise ValueError(f"op CSG desconhecida: {op}")
    t = node.get("type")
    c = node.get("center", (0.0, 0.0, 0.0))
    q = _sub(p, c)
    if t == "sphere":
        return _norm(q) - float(node["radius"])
    if t == "box":
        half = node["half"]; r = float(node.get("rounding", 0.0))
        d = tuple(abs(q[i]) - (half[i] - r) for i in range(3))
        outside = _norm(tuple(max(x, 0.0) for x in d))
        inside = min(max(d), 0.0)
        return outside + inside - r
    if t == "cylinder":
        radial = math.hypot(q[0], q[1]) - float(node["radius"])
        axial = abs(q[2]) - float(node["height"]) / 2.0
        return min(max(radial, axial), 0.0) + math.hypot(
            max(radial, 0.0), max(axial, 0.0))
    if t == "torus":
        ring = math.hypot(math.hypot(q[0], q[1]) - float(node["major"]), q[2])
        return ring - float(node["minor"])
    if t == "halfspace":
        n = _unit(tuple(node["normal"]))
        return _dot(n, p) - float(node["offset"])
    raise ValueError(f"primitiva desconhecida: {t}")

def solid_bounds(node):
    """Caixa envolvente conservadora da árvore (halfspace = sem caixa)."""
    op = node.get("op")
    if op:
        ba, bb = solid_bounds(node["a"]), solid_bounds(node["b"])
        if op == "union":
            if ba is None or bb is None: return None
            return tuple(min(ba[i], bb[i]) for i in range(3)) + \
                   tuple(max(ba[i+3], bb[i+3]) for i in range(3))
        return ba  # intersect/subtract ⊆ a
    t = node.get("type"); c = node.get("center", (0.0, 0.0, 0.0))
    if t == "sphere":
        r = float(node["radius"]); half = (r, r, r)
    elif t == "box":
        half = tuple(float(x) for x in node["half"])
    elif t == "cylinder":
        r = float(node["radius"]); half = (r, r, float(node["height"]) / 2.0)
    elif t == "torus":
        r = float(node["major"]) + float(node["minor"])
        half = (r, r, float(node["minor"]))
    elif t == "halfspace":
        return None
    else:
        raise ValueError(f"primitiva desconhecida: {t}")
    return tuple(c[i] - half[i] for i in range(3)) + \
           tuple(c[i] + half[i] for i in range(3))

def contains(node, p, tol=0.0):
    return sdf(node, p) <= tol

# ------------------------------------------------------- malha: métricas
def triangulate(vertices, faces):
    tris = []
    for f in faces:
        for k in range(1, len(f) - 1):
            tris.append((f[0], f[k], f[k + 1]))
    return [tuple(float(x) for x in v) for v in vertices], tris

def mesh_report(vertices, faces):
    """Volume (divergência), área, centroide, Euler, arestas não-manifold.
    Volume só é sólido se a malha for fechada e orientada — reportado."""
    vs, tris = triangulate(vertices, faces)
    if not tris:
        raise ValueError("malha sem faces")
    vol6, area = 0.0, 0.0
    cent = [0.0, 0.0, 0.0]
    edges = defaultdict(int)
    for a, b, c in tris:
        pa, pb, pc = vs[a], vs[b], vs[c]
        tet6 = _dot(pa, _cross(pb, pc))
        vol6 += tet6
        for i in range(3):
            cent[i] += tet6 * (pa[i] + pb[i] + pc[i]) / 4.0
        area += 0.5 * _norm(_cross(_sub(pb, pa), _sub(pc, pa)))
        for e in ((a, b), (b, c), (c, a)):
            edges[tuple(sorted(e))] += 1
    volume = vol6 / 6.0
    centroid = [cent[i] / vol6 if vol6 else 0.0 for i in range(3)]
    open_e = sum(1 for n in edges.values() if n == 1)
    nonman = sum(1 for n in edges.values() if n > 2)
    used = {i for t in tris for i in t}
    return {
        "vertices": len(vs), "triangles": len(tris),
        "volume_m3": abs(volume), "signed_volume_m3": volume,
        "area_m2": area, "centroid": centroid,
        "bbox": [min(v[i] for v in vs) for i in range(3)] +
                [max(v[i] for v in vs) for i in range(3)],
        "euler_V_minus_E_plus_F": len(used) - len(edges) + len(tris),
        "open_edges": open_e, "nonmanifold_edges": nonman,
        "watertight": open_e == 0 and nonman == 0,
        "note": "volume de malha fechada orientada; B-rep analítico = lacuna",
    }

# ---------------------------------------------- marching tetrahedra (CSG)
_TETS = ((0, 1, 2, 6), (0, 2, 3, 6), (0, 3, 7, 6),
         (0, 7, 4, 6), (0, 4, 5, 6), (0, 5, 1, 6))
_CORNERS = ((0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1))

def solid_to_mesh(node, resolution=20, bounds=None, pad_ratio=0.08):
    """Amostra o SDF numa grade e extrai a isosuperfície d=0 por marching
    tetrahedra, com vértices soldados por aresta de grade. Erro ~ célula;
    resolução declarada no relatório — aproximação, não B-rep exato."""
    if not 4 <= int(resolution) <= 64:
        raise ValueError("resolution entre 4 e 64 (custo cúbico declarado)")
    resolution = int(resolution)
    b = bounds or solid_bounds(node)
    if b is None:
        raise ValueError("sólido sem caixa (halfspace solto): declare bounds")
    span = [b[i + 3] - b[i] for i in range(3)]
    if min(span) <= 0:
        raise ValueError("bounds degenerada")
    lo = [b[i] - pad_ratio * span[i] for i in range(3)]
    hi = [b[i + 3] + pad_ratio * span[i] for i in range(3)]
    n = resolution
    step = [(hi[i] - lo[i]) / n for i in range(3)]
    # campo amostrado uma vez por nó da grade
    field = {}
    def node_id(i, j, k): return (i * (n + 1) + j) * (n + 1) + k
    def node_pos(i, j, k):
        return (lo[0] + i * step[0], lo[1] + j * step[1], lo[2] + k * step[2])
    for i in range(n + 1):
        for j in range(n + 1):
            for k in range(n + 1):
                field[node_id(i, j, k)] = sdf(node, node_pos(i, j, k))
    verts, faces, weld = [], [], {}
    def cut_vertex(id_a, pos_a, d_a, id_b, pos_b, d_b):
        key = (min(id_a, id_b), max(id_a, id_b))
        if key not in weld:
            t = d_a / (d_a - d_b) if d_a != d_b else 0.5
            weld[key] = len(verts)
            verts.append(tuple(pos_a[m] + t * (pos_b[m] - pos_a[m])
                               for m in range(3)))
        return weld[key]
    def emit(tri, inside_pts):
        # orienta a normal para longe do interior amostrado do tetraedro
        pa, pb, pc = (verts[tri[0]], verts[tri[1]], verts[tri[2]])
        normal = _cross(_sub(pb, pa), _sub(pc, pa))
        if _norm(normal) == 0:
            return
        centroid = tuple((pa[m] + pb[m] + pc[m]) / 3.0 for m in range(3))
        ref = tuple(sum(p[m] for p in inside_pts) / len(inside_pts)
                    for m in range(3))
        if _dot(normal, _sub(centroid, ref)) < 0:
            tri = (tri[0], tri[2], tri[1])
        faces.append(tri)
    for i in range(n):
        for j in range(n):
            for k in range(n):
                corner_ids = [node_id(i + dx, j + dy, k + dz)
                              for dx, dy, dz in _CORNERS]
                corner_pos = [node_pos(i + dx, j + dy, k + dz)
                              for dx, dy, dz in _CORNERS]
                corner_d = [field[cid] for cid in corner_ids]
                if all(d > 0 for d in corner_d) or all(d <= 0 for d in corner_d):
                    continue
                for tet in _TETS:
                    ids = [corner_ids[m] for m in tet]
                    pos = [corner_pos[m] for m in tet]
                    ds = [corner_d[m] for m in tet]
                    inside = [m for m in range(4) if ds[m] <= 0]
                    outside = [m for m in range(4) if ds[m] > 0]
                    if not inside or not outside:
                        continue
                    cut = {}
                    for a in inside:
                        for bb in outside:
                            cut[(a, bb)] = cut_vertex(ids[a], pos[a], ds[a],
                                                       ids[bb], pos[bb], ds[bb])
                    ref = [pos[m] for m in inside]
                    if len(inside) == 1:
                        a = inside[0]
                        emit(tuple(cut[(a, bb)] for bb in outside), ref)
                    elif len(inside) == 3:
                        bb = outside[0]
                        emit(tuple(cut[(a, bb)] for a in inside), ref)
                    else:  # 2x2: quad dividido em dois triângulos
                        a1, a2 = inside; b1, b2 = outside
                        quad = (cut[(a1, b1)], cut[(a1, b2)],
                                cut[(a2, b2)], cut[(a2, b1)])
                        emit((quad[0], quad[1], quad[2]), ref)
                        emit((quad[0], quad[2], quad[3]), ref)
    if not faces:
        raise ValueError("isosuperfície vazia (sólido fora da caixa?)")
    report = mesh_report(verts, faces)
    report.update({"resolution": resolution,
                   "cell_m": [round(s, 6) for s in step],
                   "method": "SDF/CSG + marching tetrahedra (aproximado declarado)",
                   "gap": "B-rep analítico livre segue lacuna"})
    return verts, faces, report

def section_plane(vertices, faces, axis=2, value=0.0):
    """Corte da malha por plano coordenado: segmentos, comprimento total e
    laços fechados aproximados pelo grafo de extremidades soldadas."""
    vs, tris = triangulate(vertices, faces)
    segments, seen = [], set()
    for tri in tris:
        pts = []
        for a, b in ((tri[0], tri[1]), (tri[1], tri[2]), (tri[2], tri[0])):
            da, db = vs[a][axis] - value, vs[b][axis] - value
            if (da < 0) != (db < 0):
                t = da / (da - db)
                pts.append(tuple(vs[a][m] + t * (vs[b][m] - vs[a][m])
                                 for m in range(3)))
        if len(pts) == 2 and _norm(_sub(pts[1], pts[0])) > 1e-9:
            key = tuple(sorted(tuple(round(x, 9) for x in pt) for pt in pts))
            if key not in seen:
                seen.add(key); segments.append((pts[0], pts[1]))
    total = sum(_norm(_sub(b, a)) for a, b in segments)
    degree = defaultdict(int)
    for a, b in segments:
        for p in (a, b):
            degree[tuple(round(x, 6) for x in p)] += 1
    return {"axis": axis, "value": value, "segments": len(segments),
            "total_length_m": total,
            "closed_loop_endpoints_ok": bool(segments) and
                all(d == 2 for d in degree.values()),
            "segment_list": [[list(a), list(b)] for a, b in segments]}

# ------------------------------------------------- clash de malha + BVH
def _tri_bbox(vs, tri):
    return tuple(min(vs[i][m] for i in tri) for m in range(3)) + \
           tuple(max(vs[i][m] for i in tri) for m in range(3))

def _bbox_overlap(a, b):
    return all(a[m] <= b[m + 3] and b[m] <= a[m + 3] for m in range(3))

def _bbox_gap(a, b):
    return math.sqrt(sum(max(a[m] - b[m + 3], b[m] - a[m + 3], 0.0) ** 2
                         for m in range(3)))

class _BVH:
    """Árvore de caixas envolventes sobre triângulos (broadphase)."""
    def __init__(self, vs, tris):
        self.vs, self.tris = vs, tris
        self.boxes = [_tri_bbox(vs, t) for t in tris]
        self.root = self._build(list(range(len(tris))))
    def _build(self, idx):
        box = tuple(min(self.boxes[i][m] for i in idx) for m in range(3)) + \
              tuple(max(self.boxes[i][m + 3] for i in idx) for m in range(3))
        if len(idx) <= 4:
            return {"box": box, "leaf": idx}
        cents = [tuple((self.boxes[i][m] + self.boxes[i][m + 3]) / 2
                       for m in range(3)) for i in idx]
        axis = max(range(3), key=lambda m:
                   max(c[m] for c in cents) - min(c[m] for c in cents))
        order = sorted(range(len(idx)), key=lambda r: cents[r][axis])
        mid = len(idx) // 2
        return {"box": box,
                "left": self._build([idx[r] for r in order[:mid]]),
                "right": self._build([idx[r] for r in order[mid:]])}
    def pairs(self, other):
        """Pares de triângulos com caixas sobrepostas + contagem podada."""
        found, tested = [], [0]
        def walk(a, b):
            if not _bbox_overlap(a["box"], b["box"]):
                return
            if "leaf" in a and "leaf" in b:
                for i in a["leaf"]:
                    for j in b["leaf"]:
                        tested[0] += 1
                        if _bbox_overlap(self.boxes[i], other.boxes[j]):
                            found.append((i, j))
                return
            if "leaf" in a:
                walk(a, b["left"]); walk(a, b["right"])
            elif "leaf" in b:
                walk(a["left"], b); walk(a["right"], b)
            else:
                for x in (a["left"], a["right"]):
                    for y in (b["left"], b["right"]):
                        walk(x, y)
        walk(self.root, other.root)
        return found, tested[0]

def _seg_tri(p, q, a, b, c):
    """Segmento × triângulo (Möller–Trumbore clássico)."""
    d = _sub(q, p); e1, e2 = _sub(b, a), _sub(c, a)
    h = _cross(d, e2); det = _dot(e1, h)
    if abs(det) < 1e-14:
        return False
    inv = 1.0 / det; s = _sub(p, a)
    u = inv * _dot(s, h)
    if u < -1e-9 or u > 1 + 1e-9:
        return False
    qq = _cross(s, e1); v = inv * _dot(d, qq)
    if v < -1e-9 or u + v > 1 + 1e-9:
        return False
    t = inv * _dot(e2, qq)
    return 1e-9 < t < 1 - 1e-9

def _tris_intersect(vs_a, ta, vs_b, tb):
    pa = [vs_a[i] for i in ta]; pb = [vs_b[i] for i in tb]
    for m in range(3):
        if _seg_tri(pa[m], pa[(m + 1) % 3], *pb):
            return True
        if _seg_tri(pb[m], pb[(m + 1) % 3], *pa):
            return True
    return False

def _ray_hits_box(p, d, box):
    t_lo, t_hi = 0.0, float("inf")
    for m in range(3):
        if abs(d[m]) < 1e-15:
            if p[m] < box[m] or p[m] > box[m + 3]:
                return False
        else:
            t1 = (box[m] - p[m]) / d[m]; t2 = (box[m + 3] - p[m]) / d[m]
            t_lo = max(t_lo, min(t1, t2)); t_hi = min(t_hi, max(t1, t2))
            if t_lo > t_hi:
                return False
    return True

def _point_in_mesh(p, vs, tris, bvh=None):
    """Paridade de raio (malha fechada pressuposta; declarado), podada
    pela BVH quando fornecida."""
    diag = _norm(tuple(max(v[m] for v in vs) - min(v[m] for v in vs)
                       for m in range(3))) + 1.0
    # direção levemente inclinada evita raio sobre aresta/vértice (degenerado)
    direction = _unit((1.0, 0.00137, 0.00211))
    far = _add(p, _mul(direction, diag))
    if bvh is None:
        candidates = range(len(tris))
    else:
        candidates = []
        stack = [bvh.root]
        while stack:
            node = stack.pop()
            if not _ray_hits_box(p, direction, node["box"]):
                continue
            if "leaf" in node:
                candidates.extend(node["leaf"])
            else:
                stack += [node["left"], node["right"]]
    hits = sum(1 for i in candidates
               if _seg_tri(p, far, vs[tris[i][0]], vs[tris[i][1]],
                           vs[tris[i][2]]))
    return hits % 2 == 1

def _point_tri_dist(p, a, b, c):
    # projeção no plano; se fora, distância às arestas
    n = _unit(_cross(_sub(b, a), _sub(c, a)))
    proj = _sub(p, _mul(n, _dot(_sub(p, a), n)))
    def seg_dist(x, y):
        d = _sub(y, x); L2 = _dot(d, d)
        t = 0.0 if L2 == 0 else max(0.0, min(1.0, _dot(_sub(p, x), d) / L2))
        return _norm(_sub(p, _add(x, _mul(d, t))))
    # coordenadas baricêntricas da projeção
    v0, v1, v2 = _sub(b, a), _sub(c, a), _sub(proj, a)
    den = _dot(v0, v0) * _dot(v1, v1) - _dot(v0, v1) ** 2
    if den > 0:
        u = (_dot(v2, v0) * _dot(v1, v1) - _dot(v2, v1) * _dot(v0, v1)) / den
        v = (_dot(v2, v1) * _dot(v0, v0) - _dot(v2, v0) * _dot(v0, v1)) / den
        if u >= 0 and v >= 0 and u + v <= 1:
            return abs(_dot(_sub(p, a), n))
    return min(seg_dist(a, b), seg_dist(b, c), seg_dist(c, a))


def _min_clearance(vs_a, tris_a, bvh_a, vs_b, tris_b, bvh_b):
    """Folga vértice×triângulo com branch-and-bound sobre as BVHs:
    poda pares cuja distância entre caixas já não melhora o melhor."""
    best = float("inf")
    heap = [(_bbox_gap(bvh_a.root["box"], bvh_b.root["box"]), 0,
             bvh_a.root, bvh_b.root)]
    counter = 1
    while heap:
        gap, _, a, b = heapq.heappop(heap)
        if gap >= best:
            break
        if "leaf" in a and "leaf" in b:
            for i in a["leaf"]:
                for j in b["leaf"]:
                    if _bbox_gap(bvh_a.boxes[i], bvh_b.boxes[j]) >= best:
                        continue
                    for v in tris_a[i]:
                        best = min(best, _point_tri_dist(
                            vs_a[v], *[vs_b[x] for x in tris_b[j]]))
                    for v in tris_b[j]:
                        best = min(best, _point_tri_dist(
                            vs_b[v], *[vs_a[x] for x in tris_a[i]]))
            continue
        pairs = []
        if "leaf" in a:
            pairs = [(a, b["left"]), (a, b["right"])]
        elif "leaf" in b:
            pairs = [(a["left"], b), (a["right"], b)]
        else:
            pairs = [(x, y) for x in (a["left"], a["right"])
                     for y in (b["left"], b["right"])]
        for x, y in pairs:
            g = _bbox_gap(x["box"], y["box"])
            if g < best:
                heapq.heappush(heap, (g, counter, x, y)); counter += 1
    return best

def clash_meshes(mesh_a, mesh_b):
    """Clash sólido de malha: BVH broadphase + triângulo×triângulo +
    contenção por paridade + folga mínima vértice×triângulo (aprox.
    declarada p/ folga; interseção é do nível da malha, não do B-rep)."""
    vs_a, tris_a = triangulate(mesh_a["vertices"], mesh_a["faces"])
    vs_b, tris_b = triangulate(mesh_b["vertices"], mesh_b["faces"])
    bvh_a, bvh_b = _BVH(vs_a, tris_a), _BVH(vs_b, tris_b)
    candidates, tested = bvh_a.pairs(bvh_b)
    hits = [(i, j) for i, j in candidates
            if _tris_intersect(vs_a, tris_a[i], vs_b, tris_b[j])]
    box_a, box_b = bvh_a.root["box"], bvh_b.root["box"]
    def _in_box(p, box):
        return all(box[m] < p[m] < box[m + 3] for m in range(3))
    a_in_b = [i for i, p in enumerate(vs_a)
              if _in_box(p, box_b) and _point_in_mesh(p, vs_b, tris_b, bvh_b)]
    b_in_a = [i for i, p in enumerate(vs_b)
              if _in_box(p, box_a) and _point_in_mesh(p, vs_a, tris_a, bvh_a)]
    clash = bool(hits or a_in_b or b_in_a)
    clearance = None
    if not clash:
        clearance = _min_clearance(vs_a, tris_a, bvh_a, vs_b, tris_b, bvh_b)
    return {"clash": clash, "intersecting_triangle_pairs": len(hits),
            "vertices_a_inside_b": len(a_in_b),
            "vertices_b_inside_a": len(b_in_a),
            "clearance_m": clearance,
            "bvh_candidate_pairs": len(candidates),
            "bvh_leaf_pairs_tested": tested,
            "triangle_pairs_total": len(tris_a) * len(tris_b),
            "method": "BVH + triângulo×triângulo + paridade (nível da malha)",
            "gap": "penetração volumétrica exata/B-rep = lacuna"}

def element_mesh(element, resolution=16):
    """Elemento {mesh} direto ou {solid: árvore CSG} amostrado."""
    if element.get("mesh"):
        return element["mesh"], None
    if element.get("solid"):
        vs, fs, rep = solid_to_mesh(element["solid"], resolution)
        return {"vertices": [list(v) for v in vs],
                "faces": [list(f) for f in fs]}, rep
    raise ValueError(f"elemento sem mesh nem solid: {element.get('id')}")

def clash_solids(elements, resolution=16, min_clearance=0.0):
    meshes, reports = [], {}
    for e in elements:
        mesh, rep = element_mesh(e, resolution)
        meshes.append(mesh)
        if rep:
            reports[e["id"]] = rep
    rows = []
    for i in range(len(elements)):
        for j in range(i + 1, len(elements)):
            r = clash_meshes(meshes[i], meshes[j])
            r.update({"a": elements[i]["id"], "b": elements[j]["id"],
                      "disciplines": [elements[i].get("discipline"),
                                      elements[j].get("discipline")],
                      "clearance_violation": bool(
                          min_clearance and not r["clash"]
                          and r["clearance_m"] is not None
                          and r["clearance_m"] < min_clearance)})
            rows.append(r)
    return {"pairs": rows,
            "clashes": [r for r in rows if r["clash"]],
            "clearance_violations": [r for r in rows
                                     if r["clearance_violation"]],
            "solid_reports": reports,
            "method": "clash sólido de malha (CSG amostrado quando solid)",
            "gap": "B-rep analítico exato segue lacuna"}

# ---------------------------------------------------- B-spline / NURBS
def _clamped_knots(n_ctrl, degree):
    if degree < 1 or n_ctrl <= degree:
        raise ValueError("grau deve ser >=1 e menor que nº de controles")
    inner = n_ctrl - degree - 1
    return [0.0] * (degree + 1) + \
           [(i + 1) / (inner + 1) for i in range(inner)] + \
           [1.0] * (degree + 1)

def _basis(i, degree, u, knots):
    """Cox-de Boor recursivo (clássico)."""
    if degree == 0:
        if knots[i] <= u < knots[i + 1]:
            return 1.0
        return 1.0 if u == 1.0 and knots[i + 1] == 1.0 and \
            knots[i] < 1.0 else 0.0
    value = 0.0
    den1 = knots[i + degree] - knots[i]
    if den1 > 0:
        value += (u - knots[i]) / den1 * _basis(i, degree - 1, u, knots)
    den2 = knots[i + degree + 1] - knots[i + 1]
    if den2 > 0:
        value += (knots[i + degree + 1] - u) / den2 * \
            _basis(i + 1, degree - 1, u, knots)
    return value

def nurbs_surface_point(control_net, u, v, degree_u=3, degree_v=3,
                        weights=None):
    """control_net[i][j] = (x,y,z); weights opcionais (NURBS racional).
    Nós clamped uniformes gerados; superfície aproxima os controles
    internos e interpola as bordas."""
    ni, nj = len(control_net), len(control_net[0])
    ku = _clamped_knots(ni, degree_u); kv = _clamped_knots(nj, degree_v)
    u = min(max(u, 0.0), 1.0); v = min(max(v, 0.0), 1.0)
    num, den = [0.0, 0.0, 0.0], 0.0
    for i in range(ni):
        bu = _basis(i, degree_u, u, ku)
        if bu == 0: continue
        for j in range(nj):
            w = (weights[i][j] if weights else 1.0) * bu * \
                _basis(j, degree_v, v, kv)
            if w == 0: continue
            den += w
            for m in range(3):
                num[m] += w * float(control_net[i][j][m])
    if den == 0:
        raise ValueError("avaliação NURBS degenerada (pesos?)")
    return tuple(x / den for x in num)

def nurbs_report(control_net, degree_u=3, degree_v=3, weights=None,
                 samples=9):
    """Tesselação samples×samples, área, desvio máximo da tesselação contra
    amostragem densa (4×) e curvatura média aproximada no centro por
    formas fundamentais via diferenças finitas. Classe-A = lacuna/RT."""
    if samples < 2 or samples > 33:
        raise ValueError("samples entre 2 e 33")
    def pt(u, v):
        return nurbs_surface_point(control_net, u, v, degree_u, degree_v,
                                   weights)
    grid = [[pt(i / (samples - 1), j / (samples - 1))
             for j in range(samples)] for i in range(samples)]
    verts = [list(grid[i][j]) for i in range(samples) for j in range(samples)]
    faces = []
    for i in range(samples - 1):
        for j in range(samples - 1):
            a = i * samples + j
            faces.append([a, a + samples, a + samples + 1, a + 1])
    area = mesh_report(verts, faces)["area_m2"]
    # desvio: ponto denso vs interpolação bilinear da célula da tesselação
    dense, max_dev = 4 * (samples - 1) + 1, 0.0
    for di in range(dense):
        for dj in range(dense):
            u, v = di / (dense - 1), dj / (dense - 1)
            ci = min(int(u * (samples - 1)), samples - 2)
            cj = min(int(v * (samples - 1)), samples - 2)
            fu, fv = u * (samples - 1) - ci, v * (samples - 1) - cj
            approx = tuple(
                (1-fu)*(1-fv)*grid[ci][cj][m] + fu*(1-fv)*grid[ci+1][cj][m] +
                (1-fu)*fv*grid[ci][cj+1][m] + fu*fv*grid[ci+1][cj+1][m]
                for m in range(3))
            max_dev = max(max_dev, _norm(_sub(pt(u, v), approx)))
    # curvatura média no centro (diferenças finitas, h declarado)
    h = 1e-3
    def deriv(u, v):
        pu = _mul(_sub(pt(u + h, v), pt(u - h, v)), 1 / (2 * h))
        pv = _mul(_sub(pt(u, v + h), pt(u, v - h)), 1 / (2 * h))
        puu = _mul(_add(_sub(pt(u + h, v), _mul(pt(u, v), 2)), pt(u - h, v)),
                   1 / h ** 2)
        pvv = _mul(_add(_sub(pt(u, v + h), _mul(pt(u, v), 2)), pt(u, v - h)),
                   1 / h ** 2)
        puv = _mul(_add(_sub(pt(u + h, v + h), pt(u + h, v - h)),
                        _sub(pt(u - h, v - h), pt(u - h, v + h))),
                   1 / (4 * h ** 2))
        return pu, pv, puu, puv, pvv
    pu, pv, puu, puv, pvv = deriv(0.5, 0.5)
    E, F, G = _dot(pu, pu), _dot(pu, pv), _dot(pv, pv)
    nvec = _unit(_cross(pu, pv))
    L, M, N = _dot(puu, nvec), _dot(puv, nvec), _dot(pvv, nvec)
    den = E * G - F * F
    mean_curv = (E * N - 2 * F * M + G * L) / (2 * den) if den else None
    gauss = (L * N - M * M) / den if den else None
    return {"samples": samples, "area_m2": area,
            "tessellation_max_deviation_m": max_dev,
            "center_point": list(pt(0.5, 0.5)),
            "center_normal": list(nvec),
            "center_mean_curvature_per_m": mean_curv,
            "center_gaussian_curvature_per_m2": gauss,
            "mesh": {"vertices": verts, "faces": faces},
            "method": "B-spline/NURBS Cox-de Boor, nós clamped uniformes",
            "gap": "aparagem/topologia B-rep e Classe-A = lacuna/RT"}

def loft_sections(sections):
    """Loft declarado: seções viram rede de controle (aproxima, interpola
    bordas); não é skinning interpolante exato — lacuna nomeada."""
    if len(sections) < 2 or len({len(s) for s in sections}) != 1:
        raise ValueError("seções com mesmo nº de pontos (>=2 seções)")
    return {"control_net": sections,
            "note": "rede de controle do loft; interpolação exata = lacuna"}

# ------------------------------------------------- IFC faceted B-rep
def _esc(s): return str(s).replace("'", "''")
def _num(v): return repr(round(float(v), 9))

def write_ifc_brep(project_name, elements, resolution=14):
    """IFC4 com IfcFacetedBrep/IfcClosedShell por elemento (mesh ou solid
    CSG amostrado). Facetado declarado: faces planas, não superfícies
    analíticas/NURBS do B-rep livre — essa segue lacuna."""
    rows = ["ISO-10303-21;", "HEADER;",
            "FILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');",
            f"FILE_NAME('{_esc(project_name)}.ifc','2026-12-30',"
            "('Reversa'),(''),'','','');",
            "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
    counter = [0]
    def add(body):
        counter[0] += 1
        rows.append(f"#{counter[0]}={body};")
        return counter[0]
    def guid(k): return f"0rev{k:018d}"
    add(f"IFCPROJECT('{guid(1)}',$,'{_esc(project_name)}',$,$,$,$,$,$)")
    unit = add("IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)")
    add(f"IFCUNITASSIGNMENT((#{unit}))")
    origin = add("IFCCARTESIANPOINT((0.,0.,0.))")
    axis_z = add("IFCDIRECTION((0.,0.,1.))")
    axis_x = add("IFCDIRECTION((1.,0.,0.))")
    world = add(f"IFCAXIS2PLACEMENT3D(#{origin},#{axis_z},#{axis_x})")
    axis_y = add("IFCDIRECTION((0.,1.,0.))")
    context = add("IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.0E-5,"
                  f"#{world},#{axis_y})")
    for e in elements:
        mesh, _ = element_mesh(e, resolution)
        vs, tris = triangulate(mesh["vertices"], mesh["faces"])
        point_ids = {}
        def point_id(idx):
            if idx not in point_ids:
                x, y, z = vs[idx]
                point_ids[idx] = add(
                    f"IFCCARTESIANPOINT(({_num(x)},{_num(y)},{_num(z)}))")
            return point_ids[idx]
        face_ids = []
        for tri in tris:
            loop = add("IFCPOLYLOOP((" + ",".join(
                f"#{point_id(i)}" for i in tri) + "))")
            bound = add(f"IFCFACEOUTERBOUND(#{loop},.T.)")
            face_ids.append(add(f"IFCFACE((#{bound}))"))
        shell = add("IFCCLOSEDSHELL((" + ",".join(
            f"#{i}" for i in face_ids) + "))")
        brep = add(f"IFCFACETEDBREP(#{shell})")
        rep = add(f"IFCSHAPEREPRESENTATION(#{context},'Body','Brep',"
                  f"(#{brep}))")
        shape = add(f"IFCPRODUCTDEFINITIONSHAPE($,$,(#{rep}))")
        loc = add("IFCCARTESIANPOINT((0.,0.,0.))")
        axes = add(f"IFCAXIS2PLACEMENT3D(#{loc},$,$)")
        local = add(f"IFCLOCALPLACEMENT($,#{axes})")
        elem = add(f"IFCBUILDINGELEMENTPROXY('{guid(counter[0]+1)}',$,'"
                   f"{_esc(e['id'])}','{_esc(e.get('type','generico'))}',$"
                   f",#{local},#{shape},$,$)")
        props = e.get("props") or {}
        if props:
            prop_ids = [add("IFCPROPERTYSINGLEVALUE('"
                            f"{_esc(k)}',$,IFCLABEL('{_esc(props[k])}'),$)")
                        for k in sorted(props)]
            pset = add(f"IFCPROPERTYSET('{guid(counter[0]+1)}',$,'"
                       f"Pset_{_esc(e['id'])}',$,(" + ",".join(
                           f"#{i}" for i in prop_ids) + "))")
            add(f"IFCRELDEFINESBYPROPERTIES('{guid(counter[0]+1)}',$,$,$,"
                f"(#{elem}),#{pset})")
    rows += ["ENDSEC;", "END-ISO-10303-21;"]
    return "\n".join(rows) + "\n"

def read_ifc_brep(text):
    import re
    defined = {int(m.group(1)) for m in
               (re.match(r"#(\d+)=", line) for line in text.splitlines())
               if m}
    refs = set()
    for line in text.splitlines():
        if re.match(r"#\d+=", line):
            refs.update(int(r) for r in
                        re.findall(r"#(\d+)", line.split("=", 1)[1]))
    def count(name): return text.count(name + "(")
    return {"faceted_breps": count("IFCFACETEDBREP"),
            "closed_shells": count("IFCCLOSEDSHELL"),
            "faces": count("IFCFACE"), "polyloops": count("IFCPOLYLOOP"),
            "cartesian_points": count("IFCCARTESIANPOINT"),
            "elements": count("IFCBUILDINGELEMENTPROXY"),
            "dangling_refs": sorted(refs - defined),
            "note": "facetado conferido; superfície analítica = lacuna"}

# ------------------------------------------- nesting com ângulo livre
def _poly_area(poly):
    return abs(sum(poly[i][0] * poly[(i + 1) % len(poly)][1] -
                   poly[(i + 1) % len(poly)][0] * poly[i][1]
                   for i in range(len(poly)))) / 2.0

def _rotate_poly(poly, angle_deg):
    t = math.radians(angle_deg); c, s = math.cos(t), math.sin(t)
    rot = [(x * c - y * s, x * s + y * c) for x, y in poly]
    minx = min(p[0] for p in rot); miny = min(p[1] for p in rot)
    return [(x - minx, y - miny) for x, y in rot]

def _orient(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])

def _seg_cross(a, b, c, d):
    return (_orient(a, b, c) * _orient(a, b, d) < -1e-12 and
            _orient(c, d, a) * _orient(c, d, b) < -1e-12)

def _point_in_poly_strict(p, poly):
    x, y = p; inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if abs(_orient((x1, y1), (x2, y2), p)) < 1e-12 and \
                min(x1, x2) - 1e-12 <= x <= max(x1, x2) + 1e-12 and \
                min(y1, y2) - 1e-12 <= y <= max(y1, y2) + 1e-12:
            return False  # sobre a borda: encostar é permitido
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside

def _seg_seg_dist(a, b, c, d):
    if _seg_cross(a, b, c, d):
        return 0.0
    def pt_seg(p, x, y):
        dx, dy = y[0] - x[0], y[1] - x[1]
        t = 0.0 if dx == dy == 0 else max(0.0, min(1.0,
            ((p[0]-x[0])*dx + (p[1]-x[1])*dy) / (dx*dx + dy*dy)))
        return math.hypot(p[0] - (x[0] + t*dx), p[1] - (x[1] + t*dy))
    return min(pt_seg(a, c, d), pt_seg(b, c, d),
               pt_seg(c, a, b), pt_seg(d, a, b))

def _polys_overlap(p1, p2):
    for a, b in zip(p1, p1[1:] + p1[:1]):
        for c, d in zip(p2, p2[1:] + p2[:1]):
            if _seg_cross(a, b, c, d):
                return True
    return any(_point_in_poly_strict(p, p2) for p in p1) or \
           any(_point_in_poly_strict(p, p1) for p in p2)

def _poly_distance(p1, p2):
    if _polys_overlap(p1, p2):
        return 0.0
    return min(_seg_seg_dist(a, b, c, d)
               for a, b in zip(p1, p1[1:] + p1[:1])
               for c, d in zip(p2, p2[1:] + p2[:1]))

def nesting_angulo_livre(parts, sheet_w, sheet_d, spacing=0.0,
                         angles_deg=None):
    """Nesting poligonal (côncavo ok) testando ângulos candidatos livres
    (padrão 0..165 passo 15°), bottom-left por candidatos de vértices,
    várias chapas. Heurística declarada: ótimo global = lacuna."""
    angles = angles_deg if angles_deg is not None else \
        list(range(0, 180, 15))
    if not angles:
        raise ValueError("angles_deg vazio")
    ordered = sorted(parts, key=lambda p: -_poly_area(
        [(float(x), float(y)) for x, y in p["polygon"]]))
    sheets = []  # cada: lista de (nome, ângulo, x, y, polígono absoluto)
    unplaced = []
    for part in ordered:
        base = [(float(x), float(y)) for x, y in part["polygon"]]
        placed = False
        for sheet in sheets + [None]:
            existing = sheet if sheet is not None else []
            best = None  # (y, x, ângulo, polígono absoluto)
            for angle in angles:
                rot = _rotate_poly(base, angle)
                w = max(p[0] for p in rot); d = max(p[1] for p in rot)
                if w > sheet_w + 1e-9 or d > sheet_d + 1e-9:
                    continue
                xs = {0.0}; ys = {0.0}
                for _, _, _, _, placed_poly in existing:
                    for px, py in placed_poly:
                        for vx, vy in rot:
                            xs.add(px - vx); ys.add(py - vy)
                for x in sorted(xs):
                    for y in sorted(ys):
                        if x < -1e-9 or y < -1e-9 or \
                                x + w > sheet_w + 1e-9 or \
                                y + d > sheet_d + 1e-9:
                            continue
                        cand = [(vx + x, vy + y) for vx, vy in rot]
                        if all(_poly_distance(cand, pp) >= spacing - 1e-9
                               and not _polys_overlap(cand, pp)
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
    sheet_area = sheet_w * sheet_d
    used = sum(_poly_area([(float(x), float(y)) for x, y in p["polygon"]])
               for p in parts if p["name"] not in unplaced)
    return {
        "sheets": [[{"name": n, "angle_deg": a, "x": round(x, 6),
                     "y": round(y, 6)} for n, a, x, y, _ in sheet]
                   for sheet in sheets],
        "sheet_count": len(sheets), "unplaced": unplaced,
        "utilization": used / (len(sheets) * sheet_area) if sheets else 0.0,
        "angles_tested_deg": list(angles), "spacing_m": spacing,
        "method": "bottom-left candidatos de vértices × ângulos livres",
        "gap": "heurística; ótimo global/no-fit-polygon exato = lacuna"}
