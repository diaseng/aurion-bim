"""Rodada 10 (30/12/2026) — aprofundamento clean-room original.

Só conceitos públicos clássicos, implementação própria, só stdlib:
- Seam B-rep: bound paramétrico cilindro/esfera que CRUZA a costura
  theta=0 (unwrap de ângulo) e faixa de volta completa (anular/zona),
  área exata por integral de linha (Green). Bound B-spline livre e
  tolerância de costura de produção seguem lacuna parcial.
- Superfície B-spline aparada: rede de controle, graus declarados,
  bound poligonal (possivelmente não convexo) em (u,v), área por
  quadratura de Gauss sobre triangulação do bound, com delta de
  refinamento declarado. Não é kernel NURBS aparado de produção.
- Casca mista plano+curvo: costura entre arestas 3D (reta de face
  planar x arco de face curva), gap amostrado por comprimento de
  arco, tolerância declarada, ângulo diedro se normais declaradas.
- Classe-A fairing iterativo (passo interativo): suavização
  laplaciana da rede de controle com borda fixa, energia discreta
  de fairness antes/depois. Sem highlight/fairing de produção.
- SfM denso (recorte): estéreo retificado denso por SAD em janela,
  mapa de disparidade/profundidade, confiança por razão entre
  melhor e segundo custo. Sem feições, sem MVS multi-vista.
- Nesting não convexo: polígonos simples não convexos, rotações
  0/90/180/270, candidatos bottom-left por diferença de vértices,
  colisão poligonal exata (segmentos + contenção), multi-chapa,
  gap certificado contra limite inferior por área. Ótimo global
  industrial segue lacuna.
- Fadiga: lei de Paris com integração analítica fechada (m != 2 e
  m = 2), limiar declarado, fonte obrigatória. Sem validação
  experimental nem espectro de carga real — lacuna nomeada.
- BCF: pacote zip com markup/viewpoint XML (subconjunto declarado
  inspirado no conceito público BCF), escrita e releitura com
  conferência de GUID/título. Não é certificação buildingSMART.
Sem código/asset/UI de terceiros. Veredito é do profissional
habilitado/fabricante/autoridade, nunca deste cálculo.
"""
import base64, hashlib, io, math, uuid, zipfile
from xml.sax.saxutils import escape as _xml_escape
import xml.etree.ElementTree as _ET


def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: não finito")
    return v


def _poly(spec, nome):
    if not isinstance(spec, (list, tuple)) or len(spec) < 3:
        raise ValueError(f"{nome}: polígono com >=3 vértices esperado")
    pts = [(_f(p[0], nome), _f(p[1], nome)) for p in spec]
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    if len(pts) < 3:
        raise ValueError(f"{nome}: polígono degenerado")
    return pts


def _shoelace(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1]
                     - pts[(i + 1) % len(pts)][0] * pts[i][1]
                     for i in range(len(pts)))


def _cross(o, p, q):
    return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])


def _seg_proper(a, b, c, d):
    d1, d2 = _cross(c, d, a), _cross(c, d, b)
    d3, d4 = _cross(a, b, c), _cross(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) \
        and d1 and d2 and d3 and d4


def _simple(pts, nome):
    n = len(pts)
    for i in range(n):
        for j in range(i + 1, n):
            if abs(i - j) <= 1 or (i == 0 and j == n - 1):
                continue
            if _seg_proper(pts[i], pts[(i + 1) % n],
                           pts[j], pts[(j + 1) % n]):
                raise ValueError(f"{nome}: bound auto-intersectante")
    if abs(_shoelace(pts)) < 1e-14:
        raise ValueError(f"{nome}: área paramétrica nula")


def _point_in(pts, p, strict=False):
    inside = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        if strict and abs(_cross((x1, y1), (x2, y2), p)) < 1e-12 \
                and min(x1, x2) - 1e-12 <= p[0] <= max(x1, x2) + 1e-12 \
                and min(y1, y2) - 1e-12 <= p[1] <= max(y1, y2) + 1e-12:
            return False  # sobre a borda não é interior estrito
        if (y1 > p[1]) != (y2 > p[1]):
            if p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
                inside = not inside
    return inside


# ------------------------------------------- seam: bound que cruza theta=0
def _unwrap(pts):
    out = [pts[0]]
    for u, v in pts[1:]:
        prev = out[-1][0]
        k = round((prev - u) / 360.0)
        out.append((u + 360.0 * k, v))
    return out


def _param_area(kind, radius, pts):
    if kind == "cylinder":  # dA = R dtheta dz
        rad = [(math.radians(u), v) for u, v in pts]
        return abs(radius * _shoelace(rad))
    total = 0.0  # esfera: area = |∮ -R^2 sin(phi) dtheta|
    n = len(pts)
    for i in range(n):
        u0, v0 = pts[i]
        u1, v1 = pts[(i + 1) % n]
        dth = math.radians(u1 - u0)
        if abs(v1 - v0) < 1e-15:
            total += dth * math.sin(math.radians(v0))
        else:
            total += dth * (math.cos(math.radians(v0))
                            - math.cos(math.radians(v1))) \
                / math.radians(v1 - v0)
    return abs(radius * radius * total)


def _surf_point(kind, radius, u_deg, v):
    th = math.radians(u_deg)
    if kind == "cylinder":
        return [radius * math.cos(th), radius * math.sin(th), v]
    phi = math.radians(v)
    return [radius * math.cos(phi) * math.cos(th),
            radius * math.cos(phi) * math.sin(th),
            radius * math.sin(phi)]


def seam_trimmed_face(spec):
    """Bound paramétrico que cruza a seam e/ou faixa de volta completa."""
    kind = spec.get("type")
    if kind not in ("cylinder", "sphere"):
        raise ValueError("type: cylinder|sphere esperado")
    radius = _f(spec.get("radius"), "radius")
    if radius <= 0:
        raise ValueError("radius: positivo esperado")
    outer_raw = _poly(spec.get("outer"), "outer")
    holes_raw = [_poly(h, "hole") for h in spec.get("holes") or []]
    us = [p[0] for p in outer_raw]
    vs = [p[1] for p in outer_raw]
    if kind == "sphere" and (max(vs) >= 90 or min(vs) <= -90):
        raise ValueError("polo: bound toca o polo, fora do recorte")
    # faixa de volta completa: retângulo 0..360 em theta
    if max(us) - min(us) >= 360.0 - 1e-9:
        if holes_raw:
            raise ValueError("volta completa com furo: fora do recorte")
        v0, v1 = min(vs), max(vs)
        rect = {(min(us), v0), (max(us), v0), (max(us), v1), (min(us), v1)}
        if set(outer_raw) != rect or abs(max(us) - min(us) - 360.0) > 1e-9:
            raise ValueError("seam: largura >=360 sem ser faixa anular")
        if kind == "cylinder":
            area = 2.0 * math.pi * radius * (v1 - v0)
        else:
            area = 2.0 * math.pi * radius * radius * (
                math.sin(math.radians(v1)) - math.sin(math.radians(v0)))
        return {"type": kind, "radius_m": radius, "area_m2": area,
                "seam_crossings": 1, "full_wrap": True,
                "unwrapped_outer_deg": [list(p) for p in outer_raw],
                "vertices_3d": [_surf_point(kind, radius, u, v)
                                for u, v in outer_raw],
                "method": "faixa anular/zona fechada exata",
                "limits": "bound B-spline livre e tolerância de costura "
                          "de produção seguem lacuna"}
    outer = _unwrap(outer_raw)
    width = max(p[0] for p in outer) - min(p[0] for p in outer)
    if width >= 360.0:
        raise ValueError("seam: bound desembrulhado com largura >=360")
    _simple(outer, "outer")
    crossings = 0
    n = len(outer)
    for i in range(n):
        a, b = outer[i][0], outer[(i + 1) % n][0]
        lo, hi = min(a, b), max(a, b)
        crossings += sum(1 for k in range(math.floor(lo / 360) - 1,
                                          math.floor(hi / 360) + 2)
                         if lo < 360.0 * k < hi)
    area = _param_area(kind, radius, outer)
    holes = []
    cu = sum(p[0] for p in outer) / n
    for h in holes_raw:
        hh = _unwrap(h)
        shift = 360.0 * round((cu - sum(p[0] for p in hh) / len(hh)) / 360.0)
        hh = [(u + shift, v) for u, v in hh]
        _simple(hh, "hole")
        if not all(_point_in(outer, p) for p in hh):
            raise ValueError("hole: furo fora do bound externo")
        area -= _param_area(kind, radius, hh)
        holes.append(hh)
    if area <= 0:
        raise ValueError("área líquida não positiva")
    return {"type": kind, "radius_m": radius, "area_m2": area,
            "seam_crossings": crossings, "full_wrap": False,
            "unwrapped_outer_deg": [list(p) for p in outer],
            "unwrapped_holes_deg": [[list(p) for p in h] for h in holes],
            "vertices_3d": [_surf_point(kind, radius, u, v)
                            for u, v in outer],
            "method": "unwrap de theta + integral de linha (Green) exata",
            "limits": "bound B-spline livre e tolerância de costura "
                      "de produção seguem lacuna"}


# -------------------------------------- B-spline aparada (bound em u,v)
def _knots(n_ctrl, degree):
    if degree < 1 or n_ctrl <= degree:
        raise ValueError("grau/rede: pontos de controle > grau esperado")
    inner = n_ctrl - degree - 1
    return [0.0] * (degree + 1) \
        + [(i + 1) / (inner + 1) for i in range(inner)] \
        + [1.0] * (degree + 1)


def _basis(knots, degree, n_ctrl, t):
    t = min(max(t, 0.0), 1.0)
    N = [0.0] * n_ctrl
    if t >= 1.0:
        N[-1] = 1.0
        return N
    for i in range(n_ctrl):
        if knots[i] <= t < knots[i + 1]:
            N[i] = 1.0
    for d in range(1, degree + 1):
        M = [0.0] * n_ctrl
        for i in range(n_ctrl):
            a = knots[i + d] - knots[i]
            b = knots[i + d + 1] - knots[i + 1]
            if a > 0:
                M[i] += (t - knots[i]) / a * N[i]
            if b > 0 and i + 1 < n_ctrl:
                M[i] += (knots[i + d + 1] - t) / b * N[i + 1]
        N = M
    return N


def _bspline_point(net, ku, kv, du, dv, u, v):
    bu = _basis(ku, du, len(net), u)
    bv = _basis(kv, dv, len(net[0]), v)
    p = [0.0, 0.0, 0.0]
    for i, row in enumerate(net):
        for j, cp in enumerate(row):
            w = bu[i] * bv[j]
            for c in range(3):
                p[c] += w * cp[c]
    return p


def _ear_clip(pts):
    pts = list(pts)
    if _shoelace(pts) < 0:
        pts.reverse()
    idx = list(range(len(pts)))
    tris = []
    guard = 0
    while len(idx) > 3:
        guard += 1
        if guard > 10000:
            raise ValueError("trim: triangulação não convergiu")
        clipped = False
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if _cross(pts[a], pts[b], pts[c]) <= 1e-15:
                continue
            tri = [pts[a], pts[b], pts[c]]
            def _in_or_on(tri, p):
                if _point_in(tri, p, strict=True):
                    return True
                return any(abs(_cross(tri[i], tri[(i + 1) % 3], p)) < 1e-12
                           and min(tri[i][0], tri[(i + 1) % 3][0]) - 1e-12
                           <= p[0] <= max(tri[i][0],
                                          tri[(i + 1) % 3][0]) + 1e-12
                           and min(tri[i][1], tri[(i + 1) % 3][1]) - 1e-12
                           <= p[1] <= max(tri[i][1],
                                          tri[(i + 1) % 3][1]) + 1e-12
                           for i in range(3))
            if any(m not in (a, b, c) and _in_or_on(tri, pts[m])
                   for m in idx):
                continue
            tris.append(tri)
            del idx[k]
            clipped = True
            break
        if not clipped:
            raise ValueError("trim: bound não triangulável (auto-intersectante?)")
    tris.append([pts[i] for i in idx])
    return tris


def bspline_trimmed_area(control_net, degree_u=3, degree_v=3, trim=None,
                         refine=3):
    if not isinstance(control_net, (list, tuple)) or len(control_net) < 2:
        raise ValueError("control_net: rede >=2x2 esperada")
    net = [[[_f(c, "control_net") for c in p] for p in row]
           for row in control_net]
    if any(len(row) != len(net[0]) or len(row) < 2 for row in net) \
            or any(len(p) != 3 for row in net for p in row):
        raise ValueError("control_net: rede retangular de pontos 3D esperada")
    du, dv = int(degree_u), int(degree_v)
    ku, kv = _knots(len(net), du), _knots(len(net[0]), dv)
    trim = _poly(trim or [[0, 0], [1, 0], [1, 1], [0, 1]], "trim")
    if any(not (0 <= u <= 1 and 0 <= v <= 1) for u, v in trim):
        raise ValueError("trim: (u,v) dentro de [0,1]x[0,1] esperado")
    _simple(trim, "trim")
    refine = max(0, min(int(refine), 6))

    def jacobian(u, v):
        h = 1e-6
        pu1 = _bspline_point(net, ku, kv, du, dv, min(u + h, 1), v)
        pu0 = _bspline_point(net, ku, kv, du, dv, max(u - h, 0), v)
        pv1 = _bspline_point(net, ku, kv, du, dv, u, min(v + h, 1))
        pv0 = _bspline_point(net, ku, kv, du, dv, u, max(v - h, 0))
        su = [(pu1[c] - pu0[c]) / (min(u + h, 1) - max(u - h, 0))
              for c in range(3)]
        sv = [(pv1[c] - pv0[c]) / (min(v + h, 1) - max(v - h, 0))
              for c in range(3)]
        cx = su[1] * sv[2] - su[2] * sv[1]
        cy = su[2] * sv[0] - su[0] * sv[2]
        cz = su[0] * sv[1] - su[1] * sv[0]
        return math.sqrt(cx * cx + cy * cy + cz * cz)

    def area_at(level):
        tris = _ear_clip(trim)
        for _ in range(level):
            nxt = []
            for a, b, c in tris:
                ab = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                bc = ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
                ca = ((c[0] + a[0]) / 2, (c[1] + a[1]) / 2)
                nxt += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
            tris = nxt
        total = 0.0
        for a, b, c in tris:  # Gauss 3 pontos no triângulo
            tri_area = abs(_cross(a, b, c)) / 2.0
            s = 0.0
            for wa, wb, wc in ((2/3, 1/6, 1/6), (1/6, 2/3, 1/6),
                               (1/6, 1/6, 2/3)):
                u = wa * a[0] + wb * b[0] + wc * c[0]
                v = wa * a[1] + wb * b[1] + wc * c[1]
                s += jacobian(u, v) / 3.0
            total += tri_area * s
        return total

    area = area_at(refine)
    coarser = area_at(refine - 1) if refine > 0 else area
    return {"area_m2": area, "refinement_delta_m2": abs(area - coarser),
            "degree_u": du, "degree_v": dv, "refine": refine,
            "trim_area_uv": abs(_shoelace(trim)),
            "method": "quadratura de Gauss sobre triangulação do bound; "
                      "jacobiano por diferença central declarada",
            "limits": "não é kernel NURBS aparado de produção; furos no "
                      "bound e pesos racionais seguem lacuna"}


# ------------------------------------------- casca mista: costura de arestas
def _resample(points, n):
    pts = [[_f(c, "edge") for c in p] for p in points]
    if len(pts) < 2 or any(len(p) != 3 for p in pts):
        raise ValueError("edge: polilinha 3D com >=2 pontos esperada")
    seg = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    total = sum(seg)
    if total <= 0:
        raise ValueError("edge: comprimento nulo")
    out = []
    for k in range(n):
        target = total * k / (n - 1)
        acc = 0.0
        for i, s in enumerate(seg):
            if acc + s >= target or i == len(seg) - 1:
                t = 0.0 if s == 0 else (target - acc) / s
                out.append([pts[i][c] + t * (pts[i + 1][c] - pts[i][c])
                            for c in range(3)])
                break
            acc += s
    return out, total


def mixed_shell_stitch(edge_a, edge_b, tolerance_m, normal_a=None,
                       normal_b=None, samples=65):
    tol = _f(tolerance_m, "tolerance_m")
    if tol < 0:
        raise ValueError("tolerance_m: >=0 esperado")
    n = max(3, min(int(samples), 2001))
    if n % 2 == 0:
        n += 1
    a, len_a = _resample(edge_a, n)
    b, len_b = _resample(edge_b, n)
    gaps_fwd = [math.dist(a[i], b[i]) for i in range(n)]
    gaps_rev = [math.dist(a[i], b[n - 1 - i]) for i in range(n)]
    reversed_b = max(gaps_rev) < max(gaps_fwd)
    gaps = gaps_rev if reversed_b else gaps_fwd
    result = {"max_gap_m": max(gaps), "mean_gap_m": sum(gaps) / n,
              "endpoint_gaps_m": [gaps[0], gaps[-1]],
              "length_a_m": len_a, "length_b_m": len_b,
              "reversed_b": reversed_b, "samples": n,
              "tolerance_m": tol, "within_tolerance": max(gaps) <= tol,
              "method": "reamostragem por comprimento de arco, gap "
                        "amostrado declarado (não Hausdorff exato)",
              "limits": "costura topológica de produção e tolerância "
                        "de kernel seguem lacuna"}
    if normal_a is not None and normal_b is not None:
        na = [_f(c, "normal_a") for c in normal_a]
        nb = [_f(c, "normal_b") for c in normal_b]
        la, lb = math.sqrt(sum(c * c for c in na)), \
            math.sqrt(sum(c * c for c in nb))
        if la == 0 or lb == 0:
            raise ValueError("normal: vetor nulo")
        cosang = max(-1.0, min(1.0, sum(na[c] * nb[c] for c in range(3))
                               / (la * lb)))
        result["dihedral_deg"] = math.degrees(math.acos(cosang))
    return result


# ------------------------------------------------ Classe-A fairing iterativo
def _fairness_energy(net):
    e = 0.0
    for i in range(1, len(net) - 1):
        for j in range(len(net[0])):
            for c in range(3):
                e += (net[i - 1][j][c] - 2 * net[i][j][c]
                      + net[i + 1][j][c]) ** 2
    for i in range(len(net)):
        for j in range(1, len(net[0]) - 1):
            for c in range(3):
                e += (net[i][j - 1][c] - 2 * net[i][j][c]
                      + net[i][j + 1][c]) ** 2
    return e


def classe_a_fairing(control_net, iterations=20, step=0.5):
    if not isinstance(control_net, (list, tuple)) or len(control_net) < 3:
        raise ValueError("control_net: rede >=3x3 esperada")
    net = [[[_f(c, "control_net") for c in p] for p in row]
           for row in control_net]
    if any(len(row) != len(net[0]) or len(row) < 3 for row in net):
        raise ValueError("control_net: rede retangular >=3x3 esperada")
    step = _f(step, "step")
    if not 0 < step <= 1:
        raise ValueError("step: (0,1] esperado")
    iterations = max(1, min(int(iterations), 1000))
    before = _fairness_energy(net)
    original = [[list(p) for p in row] for row in net]
    history = [before]
    for _ in range(iterations):
        nxt = [[list(p) for p in row] for row in net]
        for i in range(1, len(net) - 1):
            for j in range(1, len(net[0]) - 1):
                for c in range(3):
                    avg = (net[i - 1][j][c] + net[i + 1][j][c]
                           + net[i][j - 1][c] + net[i][j + 1][c]) / 4.0
                    nxt[i][j][c] = net[i][j][c] \
                        + step * (avg - net[i][j][c])
        net = nxt
        history.append(_fairness_energy(net))
    max_disp = max(math.dist(net[i][j], original[i][j])
                   for i in range(len(net)) for j in range(len(net[0])))
    boundary_moved = any(
        net[i][j] != original[i][j]
        for i in range(len(net)) for j in range(len(net[0]))
        if i in (0, len(net) - 1) or j in (0, len(net[0]) - 1))
    return {"energy_before": before, "energy_after": history[-1],
            "energy_history": history, "iterations": iterations,
            "step": step, "max_displacement_m": max_disp,
            "boundary_fixed": not boundary_moved,
            "control_net": net,
            "method": "fairing laplaciano discreto, borda fixa, passo "
                      "interativo declarado",
            "limits": "sem highlight interativo nem fairing de produção "
                      "(Alias/CATIA seguem à frente)"}


# ------------------------------------------------------ SfM denso (estéreo)
def dense_stereo(left, right, focal_px, baseline_m, max_disparity=16,
                 window=5, min_confidence=0.05):
    def image(spec, nome):
        if not isinstance(spec, (list, tuple)) or not spec:
            raise ValueError(f"{nome}: imagem (linhas) esperada")
        img = [[_f(v, nome) for v in row] for row in spec]
        if any(len(r) != len(img[0]) for r in img) \
                or len(img) > 128 or len(img[0]) > 128:
            raise ValueError(f"{nome}: retangular, até 128x128 neste recorte")
        return img
    L, R = image(left, "left"), image(right, "right")
    if len(L) != len(R) or len(L[0]) != len(R[0]):
        raise ValueError("left/right: mesmo tamanho esperado")
    focal, base = _f(focal_px, "focal_px"), _f(baseline_m, "baseline_m")
    if focal <= 0 or base <= 0:
        raise ValueError("focal_px/baseline_m: positivos esperados")
    max_d = max(1, min(int(max_disparity), len(L[0]) - 1))
    win = max(1, int(window))
    if win % 2 == 0:
        win += 1
    half = win // 2
    h, w = len(L), len(L[0])
    disparity, depth, valid = [], [], 0
    depths = []
    for y in range(h):
        drow, zrow = [], []
        for x in range(w):
            if y < half or y >= h - half or x < half + max_d or x >= w - half:
                drow.append(None); zrow.append(None); continue
            costs = []
            for d in range(1, max_d + 1):
                sad = 0.0
                for dy in range(-half, half + 1):
                    for dx in range(-half, half + 1):
                        sad += abs(L[y + dy][x + dx]
                                   - R[y + dy][x + dx - d])
                costs.append((sad, d))
            costs.sort()
            best, second = costs[0], costs[1] if len(costs) > 1 else costs[0]
            conf = 1.0 - best[0] / second[0] if second[0] > 0 else 1.0
            if conf < min_confidence and best[0] > 0:
                drow.append(None); zrow.append(None); continue
            z = focal * base / best[1]
            drow.append(best[1]); zrow.append(z)
            depths.append(z); valid += 1
        disparity.append(drow); depth.append(zrow)
    depths.sort()
    return {"disparity_px": disparity, "depth_m": depth,
            "valid_pixels": valid, "total_pixels": h * w,
            "valid_fraction": valid / (h * w),
            "median_depth_m": depths[len(depths) // 2] if depths else None,
            "method": "SAD em janela, par retificado declarado, "
                      "z=f*B/d, confiança por razão de custos",
            "limits": "sem detecção de feições, sem MVS multi-vista, "
                      "sem malha densa texturizada — lacuna"}


# ------------------------------------------------- nesting não convexo
def _rotate_poly(pts, angle):
    a = math.radians(angle)
    ca, sa = round(math.cos(a)), round(math.sin(a))
    rot = [(x * ca - y * sa, x * sa + y * ca) for x, y in pts]
    minx = min(p[0] for p in rot)
    miny = min(p[1] for p in rot)
    return [(x - minx, y - miny) for x, y in rot]


def _polys_overlap(a, b):
    for i in range(len(a)):
        for j in range(len(b)):
            if _seg_proper(a[i], a[(i + 1) % len(a)],
                           b[j], b[(j + 1) % len(b)]):
                return True
    def interior_point(pts):
        tri = _ear_clip(pts)[0]
        return (sum(p[0] for p in tri) / 3, sum(p[1] for p in tri) / 3)
    def midpoints(pts):
        return [((pts[i][0] + pts[(i + 1) % len(pts)][0]) / 2,
                 (pts[i][1] + pts[(i + 1) % len(pts)][1]) / 2)
                for i in range(len(pts))]
    return any(_point_in(b, p, strict=True) for p in a + midpoints(a)) \
        or any(_point_in(a, p, strict=True) for p in b + midpoints(b)) \
        or _point_in(b, interior_point(a)) \
        or _point_in(a, interior_point(b))


def _seg_dist(p, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    t = 0.0 if vx * vx + vy * vy == 0 else max(
        0.0, min(1.0, ((p[0] - a[0]) * vx + (p[1] - a[1]) * vy)
                 / (vx * vx + vy * vy)))
    return math.hypot(p[0] - a[0] - t * vx, p[1] - a[1] - t * vy)


def _poly_dist(a, b):
    return min(_seg_dist(p, b[j], b[(j + 1) % len(b)])
               for p in a for j in range(len(b)))


def nesting_nonconvex(parts, sheet_w, sheet_d, spacing=0.0):
    sheet_w, sheet_d = _f(sheet_w, "sheet_w"), _f(sheet_d, "sheet_d")
    spacing = _f(spacing, "spacing")
    if sheet_w <= 0 or sheet_d <= 0 or spacing < 0:
        raise ValueError("sheet/spacing inválidos")
    items = []
    for part in parts or []:
        pts = _poly(part.get("polygon"), "polygon")
        _simple(pts, "polygon")
        qty = int(part.get("qty", 1))
        angles = part.get("allowed_angles_deg") or [0, 90, 180, 270]
        for q in range(qty):
            items.append({"name": part.get("name", "peca"),
                          "polygon": pts, "angles": angles,
                          "area": abs(_shoelace(pts))})
    if not items or len(items) > 200:
        raise ValueError("parts: 1..200 peças neste recorte")
    items.sort(key=lambda it: -it["area"])
    sheets = [[]]  # por chapa: [(poligono_posicionado, registro)]
    placements = []
    for it in items:
        placed = False
        for si, sheet in enumerate(sheets):
            options = []
            for angle in it["angles"]:
                base = _rotate_poly(it["polygon"], angle)
                xs = {0.0}
                ys = {0.0}
                for placed_poly, _ in sheet:
                    for px, py in placed_poly:
                        for bx, by in base:
                            xs.add(px - bx + spacing)
                            xs.add(px - bx - spacing)
                            ys.add(py - by + spacing)
                            ys.add(py - by - spacing)
                    xs.add(max(p[0] for p in placed_poly) + spacing)
                    ys.add(max(p[1] for p in placed_poly) + spacing)
                for x in xs:
                    for y in ys:
                        if x < -1e-9 or y < -1e-9:
                            continue
                        cand = [(px + x, py + y) for px, py in base]
                        if max(p[0] for p in cand) > sheet_w + 1e-9 \
                                or max(p[1] for p in cand) > sheet_d + 1e-9:
                            continue
                        if any(_polys_overlap(cand, pp)
                               or (spacing > 0 and _poly_dist(cand, pp)
                                   < spacing - 1e-9)
                               for pp, _ in sheet):
                            continue
                        options.append((y, x, angle, cand))
            if options:
                options.sort(key=lambda o: (o[0], o[1], o[2]))
                y, x, angle, cand = options[0]
                rec = {"name": it["name"], "sheet": si, "x": x, "y": y,
                       "angle_deg": angle,
                       "polygon": [list(p) for p in cand]}
                sheet.append((cand, rec))
                placements.append(rec)
                placed = True
                break
        if not placed:
            base = _rotate_poly(it["polygon"], it["angles"][0])
            if max(p[0] for p in base) > sheet_w \
                    or max(p[1] for p in base) > sheet_d:
                raise ValueError(f"peça {it['name']} não cabe na chapa")
            sheets.append([])
            rec = {"name": it["name"], "sheet": len(sheets) - 1,
                   "x": 0.0, "y": 0.0, "angle_deg": it["angles"][0],
                   "polygon": [list(p) for p in base]}
            sheets[-1].append((base, rec))
            placements.append(rec)
    total_area = sum(it["area"] for it in items)
    sheet_area = sheet_w * sheet_d
    lower = math.ceil(total_area / sheet_area - 1e-12)
    return {"placements": placements, "sheets_used": len(sheets),
            "utilization": total_area / (len(sheets) * sheet_area),
            "lower_bound_sheets": lower,
            "gap_sheets": len(sheets) - lower,
            "optimal_proved": len(sheets) == lower,
            "method": "bottom-left por candidatos de vértice, colisão "
                      "poligonal exata, gap contra limite por área",
            "limits": "ótimo global industrial e ângulos livres seguem "
                      "lacuna"}


# ------------------------------------------------------------ fadiga Paris
def paris_fatigue(c, m, delta_sigma_mpa, geometry_factor_y, a0_m, ac_m,
                  source, threshold_dk=None, steps=10):
    if not source or not str(source).strip():
        raise ValueError("source: fonte dos parâmetros é obrigatória")
    c, m = _f(c, "c"), _f(m, "m")
    ds = _f(delta_sigma_mpa, "delta_sigma_mpa")  # MPa; C nas unidades declaradas da fonte
    y = _f(geometry_factor_y, "geometry_factor_y")
    a0, ac = _f(a0_m, "a0_m"), _f(ac_m, "ac_m")
    if min(c, m, ds, y, a0) <= 0 or ac <= a0:
        raise ValueError("parâmetros positivos e ac>a0 esperados")
    kcoef = y * ds * math.sqrt(math.pi)
    dk0 = kcoef * math.sqrt(a0)
    if threshold_dk is not None and dk0 <= _f(threshold_dk, "threshold_dk"):
        return {"grows": False, "delta_k_a0": dk0,
                "threshold_dk": float(threshold_dk), "cycles": None,
                "source": source,
                "method": "Paris com limiar declarado: sem crescimento",
                "limits": "sem validação experimental — lacuna"}
    denom = c * kcoef ** m
    if abs(m - 2.0) < 1e-12:
        cycles = math.log(ac / a0) / denom
    else:
        exp = 1.0 - m / 2.0
        cycles = (ac ** exp - a0 ** exp) / (exp * denom)
    curve = []
    steps = max(1, min(int(steps), 100))
    for i in range(steps + 1):
        a = a0 + (ac - a0) * i / steps
        if abs(m - 2.0) < 1e-12:
            n = math.log(a / a0) / denom
        else:
            exp = 1.0 - m / 2.0
            n = (a ** exp - a0 ** exp) / (exp * denom)
        curve.append({"a_m": a, "cycles": n})
    return {"grows": True, "cycles_to_critical": cycles,
            "delta_k_a0": dk0, "delta_k_ac": kcoef * math.sqrt(ac),
            "curve": curve, "source": source,
            "method": "integração analítica fechada da lei de Paris, "
                      "amplitude constante declarada",
            "limits": "sem espectro real, sem fechamento de trinca, sem "
                      "validação experimental — lacuna nomeada"}


# ------------------------------------------------------------ BCF zip/XML
def bcf_package(issues, project_name="reversa"):
    if not issues:
        raise ValueError("issues: ao menos uma issue esperada")
    buf = io.BytesIO()
    records = []
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("bcf.version",
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<Version VersionId="2.1" '
                    'DetailedVersion="subset-declarado-reversa"/>\n')
        for issue in issues:
            title = str(issue.get("title") or "").strip()
            if not title:
                raise ValueError("issue.title: obrigatório")
            guid = str(uuid.uuid5(uuid.NAMESPACE_URL,
                                  f"{project_name}:{title}:"
                                  f"{issue.get('element_id', '')}"))
            camera = issue.get("camera") or [0, 0, 10]
            cam = [_f(v, "camera") for v in camera]
            markup = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<Markup><Topic Guid="{guid}" TopicType="Issue" '
                f'TopicStatus="{_xml_escape(str(issue.get("status", "Open")))}">'
                f'<Title>{_xml_escape(title)}</Title>'
                f'<Description>{_xml_escape(str(issue.get("description", "")))}</Description>'
                f'<ReferenceLink>{_xml_escape(str(issue.get("element_id", "")))}</ReferenceLink>'
                '<Viewpoints><ViewPoint Guid="'
                f'{guid}-vp"><Viewpoint>viewpoint.bcfv</Viewpoint>'
                '</ViewPoint></Viewpoints></Topic></Markup>\n')
            viewpoint = (
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<VisualizationInfo Guid="{guid}-vp"><PerspectiveCamera>'
                f'<CameraViewPoint><X>{cam[0]}</X><Y>{cam[1]}</Y>'
                f'<Z>{cam[2]}</Z></CameraViewPoint>'
                '</PerspectiveCamera></VisualizationInfo>\n')
            zf.writestr(f"{guid}/markup.bcf", markup)
            zf.writestr(f"{guid}/viewpoint.bcfv", viewpoint)
            records.append({"guid": guid, "title": title})
    data = buf.getvalue()
    # releitura: parse do XML de volta, conferindo GUID/título
    readback = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
        for rec in records:
            root = _ET.fromstring(zf.read(f"{rec['guid']}/markup.bcf"))
            topic = root.find("Topic")
            readback.append({"guid": topic.get("Guid"),
                             "title": topic.findtext("Title"),
                             "status": topic.get("TopicStatus")})
    if readback != [{**r, "status": readback[i]["status"]}
                    for i, r in enumerate(records)]:
        raise ValueError("BCF: releitura divergiu da escrita")
    return {"zip_base64": base64.b64encode(data).decode(),
            "sha256": hashlib.sha256(data).hexdigest(),
            "files": names, "issues": readback,
            "method": "zip + markup/viewpoint XML escritos e relidos "
                      "com parse, GUID determinístico",
            "limits": "subconjunto declarado; não é certificação "
                      "buildingSMART nem BCF completo de produção"}
