"""Rodada 6 (30/12/2026) — aprofundamento clean-room original.

Só conceitos públicos clássicos (clipping de Sutherland–Hodgman estendido
a poliedro convexo, volume/centroide por teorema da divergência, área
disco×retângulo por antiderivada circular, Simpson adaptativo, distância
entre convexos por pares de feições vértice/face/aresta, topologia de
face aparada do IFC4), implementação própria, só stdlib. Sem
código/asset/UI de terceiros.

O que entra (fecha lacunas nomeadas da rodada 5):
- Volume EXATO (analítico, ponto flutuante) da interseção de dois
  poliedros convexos — inclui OBB girada×OBB — por clipping poliédrico
  contra os semi-espaços do outro, com centroide e malha da interseção.
- Distância euclidiana exata entre convexos separados (a rodada 5 só
  dava a folga ao longo do eixo separador, limite inferior).
- Volume esfera×caixa parcial (inclusive OBB girada, via referencial da
  caixa): casos triviais exatos; parcial por integração adaptativa 1D
  com área disco×retângulo analítica e estimativa de erro declarada —
  não é forma fechada e não se apresenta como tal.
- Face planar aparada IFC4 (IfcAdvancedFace + IfcPlane + bounds
  poligonais/circulares com furo) escrita e relida com validação de
  fechamento de loop, simplicidade, orientação, contenção do furo e
  área recomputada.

O que NÃO entra (lacuna nomeada): B-rep aparado geral (superfície
B-spline/cilíndrica aparada, casca fechada de sólidos, tolerâncias de
costura), Classe-A, DWG binário, SfM completo, nesting ótimo em
escala, dano/delaminação de laminado, certificação buildingSMART,
veredito profissional (RT/fabricante/autoridade decide).
"""
import itertools, math, re

def _sub(a, b): return tuple(a[i] - b[i] for i in range(3))
def _add(a, b): return tuple(a[i] + b[i] for i in range(3))
def _mul(a, s): return tuple(x * s for x in a)
def _dot(a, b): return sum(a[i] * b[i] for i in range(3))
def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def _norm(a): return math.sqrt(_dot(a, a))
def _unit(a, nome="vetor"):
    n = _norm(a)
    if n == 0:
        raise ValueError(f"{nome} nulo não tem direção")
    return tuple(x / n for x in a)
def _pt(p, nome):
    p = tuple(float(x) for x in p)
    if len(p) != 3 or not all(math.isfinite(x) for x in p):
        raise ValueError(f"{nome}: ponto 3D finito")
    return p

# ------------------------------------------- poliedro convexo: base
def _obb_frame(spec, nome):
    center = _pt(spec["center"], nome + ".center")
    half = tuple(float(x) for x in spec["half"])
    if len(half) != 3 or any(h <= 0 for h in half):
        raise ValueError(f"{nome}: half 3D com componentes > 0")
    axes = spec.get("axes") or [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
    axes = [_pt(ax, nome + ".axes") for ax in axes]
    if len(axes) != 3:
        raise ValueError(f"{nome}: axes precisa de 3 eixos")
    for i in range(3):
        if abs(_norm(axes[i]) - 1) > 1e-6:
            raise ValueError(f"{nome}: eixo {i} não é unitário")
        for j in range(i + 1, 3):
            if abs(_dot(axes[i], axes[j])) > 1e-6:
                raise ValueError(f"{nome}: eixos {i},{j} não são ortogonais")
    return center, half, axes

def obb_polyhedron(spec, nome="obb"):
    """OBB (centro, semi-extensões, eixos ortonormais) como poliedro
    convexo de faces orientadas para fora."""
    center, half, axes = _obb_frame(spec, nome)
    corners = {}
    for sx, sy, sz in itertools.product((-1, 1), repeat=3):
        corners[(sx, sy, sz)] = _add(center, _add(
            _mul(axes[0], sx * half[0]),
            _add(_mul(axes[1], sy * half[1]), _mul(axes[2], sz * half[2]))))
    # faces por eixo/sinal, ordem cíclica; orientação conferida pelo
    # volume assinado (eixos canhotos invertem as faces).
    faces = []
    for axis in range(3):
        others = [i for i in range(3) if i != axis]
        for sign in (-1, 1):
            ring = []
            for s1, s2 in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                key = [0, 0, 0]
                key[axis] = sign; key[others[0]] = s1; key[others[1]] = s2
                ring.append(corners[tuple(key)])
            # orienta cada face para fora (paridade do eixo e sinal
            # mudam o sentido do anel; eixos canhotos também)
            fc = tuple(sum(p[i] for p in ring) / 4 for i in range(3))
            if _dot(_newell(ring), _sub(fc, center)) < 0:
                ring = list(reversed(ring))
            faces.append(ring)
    return faces

def _newell(face):
    n = [0.0, 0.0, 0.0]
    for i in range(len(face)):
        a, b = face[i], face[(i + 1) % len(face)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2])
        n[1] += (a[2] - b[2]) * (a[0] + b[0])
        n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return tuple(n)

def _signed_volume(faces):
    total = 0.0
    for face in faces:
        for i in range(1, len(face) - 1):
            total += _dot(face[0], _cross(face[i], face[i + 1])) / 6.0
    return total

def polyhedron_volume_centroid(faces):
    """Volume, centroide e área superficial por divergência (leque de
    triângulos por face). Faces orientadas para fora => volume > 0."""
    vol, cx, cy, cz, area = 0.0, 0.0, 0.0, 0.0, 0.0
    for face in faces:
        area += _norm(_newell(face)) / 2.0
        for i in range(1, len(face) - 1):
            a, b, c = face[0], face[i], face[i + 1]
            v = _dot(a, _cross(b, c)) / 6.0
            vol += v
            cx += v * (a[0] + b[0] + c[0]) / 4.0
            cy += v * (a[1] + b[1] + c[1]) / 4.0
            cz += v * (a[2] + b[2] + c[2]) / 4.0
    centroid = [cx / vol, cy / vol, cz / vol] if vol != 0 else None
    return vol, centroid, area

def _validate_convex(faces, nome):
    """Recusa poliedro aberto, não convexo ou com face invertida —
    clipping exato só vale para convexo fechado orientado."""
    if len(faces) < 4:
        raise ValueError(f"{nome}: poliedro precisa de >= 4 faces")
    verts = []
    for face in faces:
        if len(face) < 3:
            raise ValueError(f"{nome}: face com < 3 vértices")
        verts.extend(face)
    center = tuple(sum(v[i] for v in verts) / len(verts) for i in range(3))
    scale = max(_norm(_sub(v, center)) for v in verts) or 1.0
    tol = 1e-9 * scale
    edges = {}
    for face in faces:
        for i in range(len(face)):
            a = tuple(round(x, 9) for x in face[i])
            b = tuple(round(x, 9) for x in face[(i + 1) % len(face)])
            edges.setdefault(frozenset((a, b)), []).append((a, b))
    for (a, b), uses in edges.items():
        if a == b or len(uses) != 2 or uses[0] == uses[1]:
            raise ValueError(f"{nome}: casca não fechada/orientada "
                             "(aresta sem par oposto)")
    for face in faces:
        n = _newell(face)
        if _norm(n) <= tol:
            raise ValueError(f"{nome}: face degenerada (área nula)")
        n = _unit(n)
        d = _dot(n, face[0])
        fc = tuple(sum(v[i] for v in face) / len(face) for i in range(3))
        if _dot(n, _sub(fc, center)) <= 0:
            raise ValueError(f"{nome}: face com normal para dentro")
        for v in verts:
            if _dot(n, v) > d + 1e-7 * scale:
                raise ValueError(f"{nome}: poliedro não convexo "
                                 "(vértice fora do semi-espaço de uma face)")
    if _signed_volume(faces) <= 0:
        raise ValueError(f"{nome}: volume assinado <= 0 (orientação)")
    return faces

def spec_to_polyhedron(spec, nome):
    """Aceita {type: box|obb, center, half, axes?} ou
    {type: polyhedron, vertices, faces} (convexo fechado orientado)."""
    t = spec.get("type")
    if t in ("box", "obb"):
        return _validate_convex(obb_polyhedron(spec, nome), nome)
    if t == "polyhedron":
        verts = [_pt(v, nome + ".vertices") for v in spec["vertices"]]
        faces = []
        for f in spec["faces"]:
            if any(not (0 <= int(i) < len(verts)) for i in f):
                raise ValueError(f"{nome}: índice de face fora dos vértices")
            faces.append([verts[int(i)] for i in f])
        return _validate_convex(faces, nome)
    raise ValueError(f"{nome}: type desconhecido {t!r} (box|obb|polyhedron)")

# --------------------------------- clipping poliédrico (interseção)
def _clip_face(face, n, d):
    """Sutherland–Hodgman de um polígono contra n·x <= d."""
    out = []
    for i in range(len(face)):
        cur, nxt = face[i], face[(i + 1) % len(face)]
        dc, dn = _dot(n, cur) - d, _dot(n, nxt) - d
        if dc <= 0:
            out.append(cur)
        if (dc < 0 < dn) or (dn < 0 < dc):
            t = dc / (dc - dn)
            out.append(_add(cur, _mul(_sub(nxt, cur), t)))
    dedup = []
    for p in out:
        if not dedup or _norm(_sub(p, dedup[-1])) > 1e-12:
            dedup.append(p)
    if len(dedup) > 1 and _norm(_sub(dedup[0], dedup[-1])) <= 1e-12:
        dedup.pop()
    return dedup

def _clip_polyhedron(faces, n, d):
    """Recorta o poliedro pelo semi-espaço e fecha com a tampa no
    plano de corte (normal externa +n). Devolve [] se vazio."""
    scale = max((_norm(p) for f in faces for p in f), default=1.0) or 1.0
    tol = 1e-9 * scale
    if all(_dot(n, p) - d > tol for f in faces for p in f):
        return []
    cut = any(_dot(n, p) - d > tol for f in faces for p in f)
    kept = []
    for face in faces:
        clipped = _clip_face(face, n, d)
        if len(clipped) >= 3 and _norm(_newell(clipped)) > tol * tol:
            kept.append(clipped)
    if not kept:
        return []
    if cut:
        cap_pts = []
        for face in kept:
            for p in face:
                if abs(_dot(n, p) - d) <= 1e-7 * scale and all(
                        _norm(_sub(p, q)) > 1e-9 * scale for q in cap_pts):
                    cap_pts.append(p)
        if len(cap_pts) >= 3:
            c = tuple(sum(p[i] for p in cap_pts) / len(cap_pts)
                      for i in range(3))
            seed = (1, 0, 0) if abs(n[0]) < 0.9 else (0, 1, 0)
            u = _unit(_sub(seed, _mul(n, _dot(seed, n))))
            v = _cross(n, u)  # (u, v, n) destro: ângulo crescente = CCW em n
            cap_pts.sort(key=lambda p: math.atan2(_dot(_sub(p, c), v),
                                                  _dot(_sub(p, c), u)))
            if _norm(_newell(cap_pts)) > tol * tol:
                kept.append(cap_pts)
    return kept

def convex_intersection(a, b):
    """Volume exato da interseção de dois convexos (OBB girada inclusa):
    recorta A contra cada semi-espaço de B e mede por divergência.
    Analítico em ponto flutuante — sem amostragem/voxel."""
    fa = spec_to_polyhedron(a, "a")
    fb = spec_to_polyhedron(b, "b")
    faces = fa
    for face in fb:
        n = _unit(_newell(face))
        faces = _clip_polyhedron(faces, n, _dot(n, face[0]))
        if not faces:
            break
    if not faces:
        return {"volume_m3": 0.0, "exact": True, "empty": True,
                "centroid_m": None, "vertices": [], "faces": [],
                "method": "clipping poliédrico convexo (semi-espaços)",
                "note": "convexos disjuntos ou só tocando"}
    vol, centroid, area = polyhedron_volume_centroid(faces)
    if vol <= 0:  # toque degenerado (face/aresta comum): volume nulo
        return {"volume_m3": 0.0, "exact": True, "empty": True,
                "centroid_m": None, "vertices": [], "faces": [],
                "method": "clipping poliédrico convexo (semi-espaços)",
                "note": "interseção degenerada (toque), volume nulo"}
    index, verts, idx_faces = {}, [], []
    for face in faces:
        ring = []
        for p in face:
            key = tuple(round(x, 9) for x in p)
            if key not in index:
                index[key] = len(verts)
                verts.append([round(x, 12) for x in p])
            ring.append(index[key])
        idx_faces.append(ring)
    return {"volume_m3": vol, "exact": True, "empty": False,
            "centroid_m": centroid, "surface_area_m2": area,
            "vertices": verts, "faces": idx_faces,
            "vertex_count": len(verts), "face_count": len(idx_faces),
            "method": "clipping poliédrico convexo (semi-espaços) + "
                      "divergência",
            "note": "exato analítico em ponto flutuante; vale p/ convexos "
                    "(OBB girada inclusa). Não convexo/B-rep aparado = lacuna"}

# --------------------------- distância exata entre convexos separados
def _seg_seg_closest(p1, p2, p3, p4):
    d1, d2, r = _sub(p2, p1), _sub(p4, p3), _sub(p1, p3)
    a, e, f = _dot(d1, d1), _dot(d2, d2), _dot(d2, r)
    c, b = _dot(d1, r), _dot(d1, d2)
    denom = a * e - b * b
    s = max(0.0, min(1.0, (b * f - c * e) / denom)) if denom > 0 else 0.0
    t = (b * s + f) / e if e > 0 else 0.0
    if t < 0:
        t, s = 0.0, max(0.0, min(1.0, -c / a)) if a > 0 else 0.0
    elif t > 1:
        t, s = 1.0, max(0.0, min(1.0, (b - c) / a)) if a > 0 else 0.0
    q1 = _add(p1, _mul(d1, s)); q2 = _add(p3, _mul(d2, t))
    return _norm(_sub(q1, q2)), q1, q2

def _point_face_closest(p, face):
    n = _unit(_newell(face))
    proj = _sub(p, _mul(n, _dot(n, _sub(p, face[0]))))
    # dentro do polígono convexo? mesmo sinal em cada aresta
    inside = True
    for i in range(len(face)):
        edge = _sub(face[(i + 1) % len(face)], face[i])
        if _dot(_cross(edge, _sub(proj, face[i])), n) < -1e-12:
            inside = False
            break
    if inside:
        return _norm(_sub(p, proj)), proj
    best = None
    for i in range(len(face)):
        dist, q1, q2 = _seg_seg_closest(p, p, face[i],
                                        face[(i + 1) % len(face)])
        if best is None or dist < best[0]:
            best = (dist, q2)
    return best

def convex_distance(a, b):
    """Distância euclidiana exata entre convexos: mínimo sobre pares de
    feições (vértice×face e aresta×aresta). Sobreposto/tocando => 0 com
    o volume de interseção. Fecha o 'limite inferior' do SAT da rodada 5."""
    fa = spec_to_polyhedron(a, "a")
    fb = spec_to_polyhedron(b, "b")
    inter = convex_intersection(a, b)
    if not inter["empty"]:
        return {"distance_m": 0.0, "exact": True, "overlapping": True,
                "overlap_volume_m3": inter["volume_m3"],
                "witness_a_m": None, "witness_b_m": None,
                "note": "convexos sobrepostos; distância nula"}
    verts_a = list({tuple(round(x, 9) for x in p): p
                    for f in fa for p in f}.values())
    verts_b = list({tuple(round(x, 9) for x in p): p
                    for f in fb for p in f}.values())
    edges_a = {(f[i], f[(i + 1) % len(f)]) for f in fa for i in range(len(f))}
    edges_b = {(f[i], f[(i + 1) % len(f)]) for f in fb for i in range(len(f))}
    best = None  # (dist, pa, pb, feição)
    for p in verts_a:
        for face in fb:
            dist, q = _point_face_closest(p, face)
            if best is None or dist < best[0]:
                best = (dist, p, q, "vértice A × face B")
    for p in verts_b:
        for face in fa:
            dist, q = _point_face_closest(p, face)
            if best is None or dist < best[0]:
                best = (dist, q, p, "face A × vértice B")
    for e1 in edges_a:
        for e2 in edges_b:
            dist, q1, q2 = _seg_seg_closest(e1[0], e1[1], e2[0], e2[1])
            if dist < best[0]:
                best = (dist, q1, q2, "aresta A × aresta B")
    dist, pa, pb, feature = best
    return {"distance_m": dist, "exact": True, "overlapping": dist == 0.0,
            "overlap_volume_m3": 0.0, "witness_a_m": list(pa),
            "witness_b_m": list(pb), "feature_pair": feature,
            "note": "mínimo exato por pares de feições de convexos; "
                    "testemunhas nos dois sólidos"}

# --------------------------------------- esfera × caixa (OBB inclusa)
def _sphere_box_local(sphere, box):
    center, half, axes = _obb_frame(box, "box")
    c = _pt(sphere["center"], "sphere.center")
    r = float(sphere["radius"])
    if r <= 0:
        raise ValueError("sphere.radius > 0")
    local = tuple(_dot(_sub(c, center), axes[i]) for i in range(3))
    return local, half, r

def sphere_obb_clearance(sphere, box):
    """Folga exata esfera×OBB no referencial da caixa (a rodada 5
    recusava caixa girada). Negativa = penetração."""
    local, half, r = _sphere_box_local(sphere, box)
    delta = [abs(local[i]) - half[i] for i in range(3)]
    outside = math.sqrt(sum(max(x, 0.0) ** 2 for x in delta))
    if outside > 0:
        return {"clearance_m": outside - r, "center_inside": False,
                "clash": outside < r, "local_center_m": list(local)}
    depth = min(-x for x in delta)
    return {"clearance_m": -(r + depth), "center_inside": True,
            "clash": True, "penetration_depth_m": r + depth,
            "local_center_m": list(local)}

def _disk_quadrant_area(a, b, radius):
    """Área exata de disco(0,radius) ∩ [0,a]×[0,b], a,b >= 0, pela
    antiderivada de sqrt(R²−y²)."""
    if a <= 0 or b <= 0 or radius <= 0:
        return 0.0
    def antideriv(y):
        y = min(y, radius)
        return 0.5 * (y * math.sqrt(max(radius * radius - y * y, 0.0))
                      + radius * radius * math.asin(y / radius))
    a = min(a, radius)
    if b >= radius:
        return antideriv(a)
    yb = math.sqrt(radius * radius - b * b)  # onde sqrt(R²−y²) = b
    if a <= yb:
        return a * b
    return yb * b + (antideriv(a) - antideriv(yb))

def _disk_rect_area(radius, y0, y1, z0, z1):
    """Área disco centrado na origem ∩ retângulo, por inclusão-exclusão
    com quadrantes assinados."""
    def g(a, b):
        sign = (1 if a >= 0 else -1) * (1 if b >= 0 else -1)
        return sign * _disk_quadrant_area(abs(a), abs(b), radius)
    return g(y1, z1) - g(y0, z1) - g(y1, z0) + g(y0, z0)

def sphere_box_volume(sphere, box, tol=1e-11):
    """Volume esfera∩caixa (OBB girada via referencial local). Trivial
    (disjunto/contido) exato; parcial por Simpson adaptativo sobre x
    com área disco×retângulo analítica — numérico declarado, com
    estimativa de erro, não forma fechada."""
    local, half, r = _sphere_box_local(sphere, box)
    clearance = sphere_obb_clearance(sphere, box)
    sphere_vol = 4.0 / 3.0 * math.pi * r ** 3
    box_vol = 8.0 * half[0] * half[1] * half[2]
    base = {"clearance": clearance, "sphere_volume_m3": sphere_vol,
            "box_volume_m3": box_vol}
    if clearance["clearance_m"] >= 0:
        return {**base, "volume_m3": 0.0, "exact": True,
                "method": "disjunto/tangente (folga exata >= 0)"}
    if all(abs(local[i]) + r <= half[i] for i in range(3)):
        return {**base, "volume_m3": sphere_vol, "exact": True,
                "method": "esfera contida na caixa"}
    corner = math.sqrt(sum((abs(local[i]) + half[i]) ** 2 for i in range(3)))
    if corner <= r:
        return {**base, "volume_m3": box_vol, "exact": True,
                "method": "caixa contida na esfera"}
    if not (0 < tol < 1e-3):
        raise ValueError("tol entre 0 e 1e-3")
    cx, cy, cz = local
    x0, x1 = max(-half[0], cx - r), min(half[0], cx + r)
    y0, y1 = -half[1] - cy, half[1] - cy
    z0, z1 = -half[2] - cz, half[2] - cz
    evals = [0]
    def area_at(x):
        evals[0] += 1
        dx = x - cx
        if abs(dx) >= r:
            return 0.0
        return _disk_rect_area(math.sqrt(r * r - dx * dx), y0, y1, z0, z1)
    def simpson(fa, fm, fb, a, b):
        return (b - a) / 6.0 * (fa + 4 * fm + fb)
    def adapt(a, b, fa, fm, fb, whole, eps, depth):
        m = 0.5 * (a + b)
        lm, rm = 0.5 * (a + m), 0.5 * (m + b)
        flm, frm = area_at(lm), area_at(rm)
        left = simpson(fa, flm, fm, a, m)
        right = simpson(fm, frm, fb, m, b)
        err = abs(left + right - whole) / 15.0
        if depth <= 0 or err <= eps:
            return left + right + (left + right - whole) / 15.0, err
        lv, le = adapt(a, m, fa, flm, fm, left, eps / 2, depth - 1)
        rv, re = adapt(m, b, fm, frm, fb, right, eps / 2, depth - 1)
        return lv + rv, le + re
    fa, fb = area_at(x0), area_at(x1)
    fm = area_at(0.5 * (x0 + x1))
    whole = simpson(fa, fm, fb, x0, x1)
    vol, err = adapt(x0, x1, fa, fm, fb, whole, tol, 24)
    return {**base, "volume_m3": vol, "exact": False,
            "method": "Simpson adaptativo 1D + área disco×retângulo "
                      "analítica (referencial da caixa)",
            "error_estimate_m3": err, "tol_m3": tol,
            "integrand_evaluations": evals[0],
            "note": "numérico com erro estimado declarado; não é forma "
                    "fechada nem voxel"}

# --------------------------- IFC4: face planar aparada (validada)
def _num(v):
    return repr(round(float(v), 9))

def _seg_intersect_2d(p1, p2, p3, p4):
    def orient(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    d1, d2 = orient(p3, p4, p1), orient(p3, p4, p2)
    d3, d4 = orient(p1, p2, p3), orient(p1, p2, p4)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) \
        and d1 != 0 and d2 != 0 and d3 != 0 and d4 != 0

def _polygon_area2(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1]
               - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts)))

def _point_in_polygon(pt, pts):
    inside = False
    for i in range(len(pts)):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
        if (y1 > pt[1]) != (y2 > pt[1]) and \
                pt[0] < (x2 - x1) * (pt[1] - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside

def _dist_point_seg_2d(p, a, b):
    ab = (b[0] - a[0], b[1] - a[1])
    denom = ab[0] ** 2 + ab[1] ** 2
    t = 0.0 if denom == 0 else max(0.0, min(1.0,
        ((p[0] - a[0]) * ab[0] + (p[1] - a[1]) * ab[1]) / denom))
    return math.hypot(p[0] - (a[0] + t * ab[0]), p[1] - (a[1] + t * ab[1]))

def _validate_bound(bound, nome, outer):
    """Valida um bound no plano local (u,v): polígono simples orientado
    (externo CCW, furo CW) ou círculo. Devolve área positiva."""
    t = bound.get("type")
    if t == "polygon":
        pts = [tuple(float(x) for x in p) for p in bound["points"]]
        if len(pts) < 3 or any(len(p) != 2 for p in pts):
            raise ValueError(f"{nome}: polígono com >= 3 pontos 2D")
        for i in range(len(pts)):
            if pts[i] == pts[(i + 1) % len(pts)]:
                raise ValueError(f"{nome}: vértice repetido consecutivo")
            for j in range(i + 2, len(pts)):
                if i == 0 and j == len(pts) - 1:
                    continue
                if _seg_intersect_2d(pts[i], pts[(i + 1) % len(pts)],
                                     pts[j], pts[(j + 1) % len(pts)]):
                    raise ValueError(f"{nome}: polígono auto-intersectante")
        area2 = _polygon_area2(pts)
        if abs(area2) < 1e-15:
            raise ValueError(f"{nome}: polígono com área nula")
        if outer and area2 < 0:
            raise ValueError(f"{nome}: bound externo deve ser CCW "
                             "(área assinada > 0)")
        if not outer and area2 > 0:
            raise ValueError(f"{nome}: furo poligonal deve ser CW "
                             "(área assinada < 0)")
        return abs(area2) / 2.0
    if t == "circle":
        radius = float(bound["radius"])
        center = tuple(float(x) for x in bound["center"])
        if radius <= 0 or len(center) != 2:
            raise ValueError(f"{nome}: círculo com center 2D e radius > 0")
        return math.pi * radius * radius
    raise ValueError(f"{nome}: bound desconhecido {t!r} (polygon|circle)")

def _hole_inside_outer(outer, hole):
    if outer["type"] == "polygon":
        pts = [tuple(p) for p in outer["points"]]
        if hole["type"] == "circle":
            c, r = tuple(hole["center"]), float(hole["radius"])
            return _point_in_polygon(c, pts) and all(
                _dist_point_seg_2d(c, pts[i], pts[(i + 1) % len(pts)]) >= r
                for i in range(len(pts)))
        hpts = [tuple(p) for p in hole["points"]]
        if not all(_point_in_polygon(p, pts) for p in hpts):
            return False
        return not any(
            _seg_intersect_2d(hpts[i], hpts[(i + 1) % len(hpts)],
                              pts[j], pts[(j + 1) % len(pts)])
            for i in range(len(hpts)) for j in range(len(pts)))
    oc, orr = tuple(outer["center"]), float(outer["radius"])
    if hole["type"] == "circle":
        return math.hypot(hole["center"][0] - oc[0],
                          hole["center"][1] - oc[1]) \
            + float(hole["radius"]) <= orr
    return all(math.hypot(p[0] - oc[0], p[1] - oc[1]) <= orr
               for p in hole["points"])

def write_ifc_face_aparada(project_name, face):
    """STEP IFC4 de UMA face planar aparada: IfcAdvancedFace sobre
    IfcPlane, bound externo + furos (polígono de retas IfcLine ou
    círculo IfcTrimmedCurve/IfcCircle), coordenadas locais (u,v) no
    plano (origin, ref_direction=X, axis=Z, Y=Z×X). Valida antes de
    escrever. Subconjunto declarado: sem casca/sólido, sem superfície
    curva aparada, sem certificação."""
    origin = _pt(face.get("origin", (0, 0, 0)), "origin")
    axis = _unit(_pt(face.get("axis", (0, 0, 1)), "axis"), "axis")
    ref = _unit(_pt(face.get("ref_direction", (1, 0, 0)), "ref_direction"),
                "ref_direction")
    if abs(_dot(axis, ref)) > 1e-9:
        raise ValueError("ref_direction deve ser perpendicular ao eixo")
    ydir = _cross(axis, ref)
    outer, holes = face["outer"], face.get("holes", [])
    area = _validate_bound(outer, "outer", True)
    for i, hole in enumerate(holes):
        area -= _validate_bound(hole, f"holes[{i}]", False)
        if not _hole_inside_outer(outer, hole):
            raise ValueError(f"holes[{i}] fora do bound externo")
    for i in range(len(holes)):
        for j in range(i + 1, len(holes)):
            hi, hj = holes[i], holes[j]
            if hi["type"] == hj["type"] == "circle" and math.hypot(
                    hi["center"][0] - hj["center"][0],
                    hi["center"][1] - hj["center"][1]) \
                    < float(hi["radius"]) + float(hj["radius"]):
                raise ValueError("furos circulares sobrepostos")
    if area <= 0:
        raise ValueError("área líquida da face <= 0")

    def to3d(uv):
        return _add(origin, _add(_mul(ref, uv[0]), _mul(ydir, uv[1])))

    lines = ["ISO-10303-21;", "HEADER;",
             "FILE_DESCRIPTION(('reversa rodada6: face planar aparada "
             "IFC4, subconjunto declarado, nao certificado'),'2;1');",
             f"FILE_NAME('{str(project_name).replace(chr(39), chr(39)*2)}',"
             "'2026-12-30T00:00:00',('reversa'),(''),'', '', '');",
             "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
    nxt = itertools.count(1)
    def emit(text):
        i = next(nxt); lines.append(f"#{i}={text};"); return i
    def cartesian(p):
        return emit("IFCCARTESIANPOINT((%s))"
                    % ",".join(_num(x) for x in p))
    def direction(v):
        return emit("IFCDIRECTION((%s))" % ",".join(_num(x) for x in v))
    def placement(org, z, x):
        return emit(f"IFCAXIS2PLACEMENT3D(#{cartesian(org)},"
                    f"#{direction(z)},#{direction(x)})")
    plane = emit(f"IFCPLANE(#{placement(origin, axis, ref)})")

    def bound_id(bound, is_outer):
        if bound["type"] == "polygon":
            pts = [to3d(tuple(p)) for p in bound["points"]]
            verts = [emit(f"IFCVERTEXPOINT(#{cartesian(p)})") for p in pts]
            oriented = []
            for i in range(len(pts)):
                a, b = pts[i], pts[(i + 1) % len(pts)]
                seg = _sub(b, a); length = _norm(seg)
                vec = emit(f"IFCVECTOR(#{direction(_mul(seg, 1/length))},"
                           f"{_num(length)})")
                line = emit(f"IFCLINE(#{cartesian(a)},#{vec})")
                edge = emit(f"IFCEDGECURVE(#{verts[i]},"
                            f"#{verts[(i + 1) % len(pts)]},#{line},.T.)")
                oriented.append(emit(f"IFCORIENTEDEDGE(*,*,#{edge},.T.)"))
            loop = emit("IFCEDGELOOP((%s))"
                        % ",".join(f"#{o}" for o in oriented))
        else:
            c2, r = tuple(bound["center"]), float(bound["radius"])
            start = to3d((c2[0] + r, c2[1]))
            vertex = emit(f"IFCVERTEXPOINT(#{cartesian(start)})")
            circle = emit(f"IFCCIRCLE(#{placement(to3d(c2), axis, ref)},"
                          f"{_num(r)})")
            sense = ".T." if is_outer else ".F."
            trimmed = emit(f"IFCTRIMMEDCURVE(#{circle},"
                           f"(IFCPARAMETERVALUE(0.)),"
                           f"(IFCPARAMETERVALUE({_num(2 * math.pi)})),"
                           f"{sense},.PARAMETER.)")
            edge = emit(f"IFCEDGECURVE(#{vertex},#{vertex},#{trimmed},"
                        f"{sense})")
            oriented = emit(f"IFCORIENTEDEDGE(*,*,#{edge},.T.)")
            loop = emit(f"IFCEDGELOOP((#{oriented}))")
        kind = "IFCFACEOUTERBOUND" if is_outer else "IFCFACEBOUND"
        return emit(f"{kind}(#{loop},.T.)")

    bound_ids = [bound_id(outer, True)] + [bound_id(h, False) for h in holes]
    emit("IFCADVANCEDFACE((%s),#%d,.T.)"
         % (",".join(f"#{i}" for i in bound_ids), plane))
    lines += ["ENDSEC;", "END-ISO-10303-21;"]
    return "\n".join(lines) + "\n"

_ENTITY_RE = re.compile(r"^#(\d+)=([A-Z0-9]+)\((.*)\);$")

def _parse_step_args(text):
    """Parser mínimo de argumentos STEP: #ref, número, 'string', .ENUM.,
    *, listas aninhadas e valores tipados NOME(...)."""
    pos = [0]
    def parse():
        skip()
        ch = text[pos[0]]
        if ch == "(":
            pos[0] += 1; items = []
            skip()
            if text[pos[0]] == ")":
                pos[0] += 1; return items
            while True:
                items.append(parse()); skip()
                if text[pos[0]] == ",":
                    pos[0] += 1; continue
                pos[0] += 1; return items
        if ch == "#":
            m = re.match(r"#(\d+)", text[pos[0]:]); pos[0] += m.end()
            return ("ref", int(m.group(1)))
        if ch == "'":
            end = text.index("'", pos[0] + 1)
            value = text[pos[0] + 1:end]; pos[0] = end + 1; return value
        if ch == "*":
            pos[0] += 1; return None
        m = re.match(r"\.[A-Z]+\.", text[pos[0]:])
        if m:
            pos[0] += m.end(); return m.group(0)
        m = re.match(r"[A-Z][A-Z0-9]*\(", text[pos[0]:])
        if m:
            name = m.group(0)[:-1]; pos[0] += m.end() - 1
            return (name, parse())
        m = re.match(r"-?\d+(?:\.\d*)?(?:[eE]-?\d+)?", text[pos[0]:])
        if not m:
            raise ValueError(f"argumento STEP não reconhecido em {pos[0]}")
        pos[0] += m.end(); return float(m.group(0))
    def skip():
        while pos[0] < len(text) and text[pos[0]] == " ":
            pos[0] += 1
    result = parse()
    return result

def read_ifc_face_aparada(text):
    """Relê a face aparada acima: resolve bounds/loops/arestas, confere
    fechamento de cada loop, refs pendentes e área líquida recomputada
    (Newell p/ polígono, πr² p/ círculo)."""
    entities, refs = {}, set()
    for raw in text.splitlines():
        m = _ENTITY_RE.match(raw.strip())
        if not m:
            continue
        eid = int(m.group(1))
        if eid in entities:
            raise ValueError(f"entidade duplicada #{eid}")
        entities[eid] = (m.group(2), _parse_step_args("(" + m.group(3) + ")"))
        refs.update(int(x) for x in re.findall(r"#(\d+)", m.group(3)))
    def deref(value):
        if isinstance(value, tuple) and value[0] == "ref":
            if value[1] not in entities:
                raise ValueError(f"referência pendente #{value[1]}")
            return entities[value[1]]
        raise ValueError("esperava referência STEP")
    def point_of(vertex_ref):
        etype, args = deref(vertex_ref)
        if etype != "IFCVERTEXPOINT":
            raise ValueError(f"esperava IFCVERTEXPOINT, veio {etype}")
        ptype, pargs = deref(args[0])
        if ptype != "IFCCARTESIANPOINT":
            raise ValueError(f"esperava IFCCARTESIANPOINT, veio {ptype}")
        return tuple(pargs[0])
    faces = [args for etype, args in entities.values()
             if etype == "IFCADVANCEDFACE"]
    if len(faces) != 1:
        raise ValueError(f"esperava 1 IFCADVANCEDFACE, veio {len(faces)}")
    bound_refs, surface_ref, _sense = faces[0]
    stype, _sargs = deref(surface_ref)
    bounds, net_area = [], 0.0
    for bound_ref in bound_refs:
        btype, bargs = deref(bound_ref)
        if btype not in ("IFCFACEOUTERBOUND", "IFCFACEBOUND"):
            raise ValueError(f"bound inesperado {btype}")
        ltype, largs = deref(bargs[0])
        if ltype != "IFCEDGELOOP":
            raise ValueError(f"esperava IFCEDGELOOP, veio {ltype}")
        edges = []
        for oriented_ref in largs[0]:
            otype, oargs = deref(oriented_ref)
            if otype != "IFCORIENTEDEDGE":
                raise ValueError(f"esperava IFCORIENTEDEDGE, veio {otype}")
            etype, eargs = deref(oargs[2])
            if etype != "IFCEDGECURVE":
                raise ValueError(f"esperava IFCEDGECURVE, veio {etype}")
            start, end = point_of(eargs[0]), point_of(eargs[1])
            gtype, gargs = deref(eargs[2])
            edge = {"start_m": list(start), "end_m": list(end),
                    "geometry": gtype}
            if gtype == "IFCTRIMMEDCURVE":
                ctype, cargs = deref(gargs[0])
                if ctype != "IFCCIRCLE":
                    raise ValueError(f"trimmed de {ctype} não suportado")
                ptype, pargs = deref(cargs[0])
                cpt_type, cpt_args = deref(pargs[0])
                edge["circle_center_m"] = list(cpt_args[0])
                edge["radius_m"] = cargs[1]
            edges.append(edge)
        closed = all(
            _norm(_sub(tuple(edges[i]["end_m"]),
                       tuple(edges[(i + 1) % len(edges)]["start_m"]))) < 1e-7
            for i in range(len(edges)))
        if len(edges) == 1 and edges[0]["geometry"] == "IFCTRIMMEDCURVE":
            area = math.pi * edges[0]["radius_m"] ** 2
            kind = "circle"
        else:
            ring = [tuple(e["start_m"]) for e in edges]
            area = _norm(_newell(ring)) / 2.0
            kind = "polygon"
        is_outer = btype == "IFCFACEOUTERBOUND"
        net_area += area if is_outer else -area
        bounds.append({"outer": is_outer, "kind": kind, "edges": edges,
                       "closed": closed, "area_m2": area})
    return {"entities": len(entities), "surface_type": stype,
            "bounds": bounds, "net_area_m2": net_area,
            "all_loops_closed": all(b["closed"] for b in bounds),
            "dangling_refs": sorted(refs - set(entities)),
            "schema_ifc4": "FILE_SCHEMA(('IFC4'))" in text,
            "note": "face planar aparada (subconjunto); casca/sólido, "
                    "superfície curva aparada e certificação = lacuna"}
