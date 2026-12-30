"""Rodada 11 (30/12/2026) — aprofundamento clean-room original.

Só conceitos públicos clássicos, implementação própria, só stdlib:
- DWG binário: diagnóstico + recusa nomeada estruturada (assinatura
  pública ACxxxx, fingerprint do cabeçalho, rota alternativa DXF/IFC).
  Parse do binário proprietário segue recusado — não é lacuna escondida.
- NURBS livre aparada: pesos racionais + curva de aparo B-spline livre
  em (u,v) amostrada com delta de refinamento declarado, área por
  quadratura de Gauss com derivadas analíticas (Cox-de Boor).
- Classe-A de produção (passo interativo): fairing com pontos fixados
  (pinned) e peso de desvio declarado, métrica de highlight (ângulo
  entre normais de quads adjacentes) e salto de curvatura na costura.
  Sem highlight renderizado interativo de produção — lacuna nomeada.
- Feições: detector de cantos de Harris + descritor de patch
  normalizado + casamento mútuo com razão (ratio test).
- MVS multi-vista: plane-sweep fotométrico com câmeras pinhole
  declaradas (rotação identidade declarada), hipóteses de
  profundidade, confiança e fração válida. Sem malha densa
  texturizada de produção — lacuna nomeada.
- Nesting industrial (recorte): ângulos livres declarados por peça
  (fibra), kerf/espaçamento por distância poligonal exata,
  multi-restart determinístico, gap certificado, comprimento de corte.
  Ótimo global industrial segue lacuna.
- Catálogo paramétrico original: famílias genéricas próprias
  (painel/perfil-L/flange), variantes por grade de parâmetros com
  restrições validadas e recusas nomeadas, massa/área por fórmula
  fechada, SKU determinístico. Sem catálogo licenciado de terceiros.
- Espectro de fadiga: contagem rainflow (4 pontos) + dano de Miner
  com curva S-N declarada e fonte obrigatória. Sem validação
  experimental — lacuna nomeada.
Sem código/asset/UI de terceiros. Veredito é do profissional
habilitado/fabricante/autoridade, nunca deste cálculo.
"""
import base64, hashlib, itertools, math, random


def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: não finito")
    return v


def _cross2(o, p, q):
    return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])


def _shoelace(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1]
                     - pts[(i + 1) % len(pts)][0] * pts[i][1]
                     for i in range(len(pts)))


def _poly(spec, nome):
    if not isinstance(spec, (list, tuple)) or len(spec) < 3:
        raise ValueError(f"{nome}: polígono com >=3 vértices esperado")
    pts = [(_f(p[0], nome), _f(p[1], nome)) for p in spec]
    if pts[0] == pts[-1]:
        pts = pts[:-1]
    if len(pts) < 3 or abs(_shoelace(pts)) < 1e-14:
        raise ValueError(f"{nome}: polígono degenerado")
    return pts


def _point_in(pts, p, strict=False):
    inside = False
    for i in range(len(pts)):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % len(pts)]
        if strict and abs(_cross2((x1, y1), (x2, y2), p)) < 1e-12 \
                and min(x1, x2) - 1e-12 <= p[0] <= max(x1, x2) + 1e-12 \
                and min(y1, y2) - 1e-12 <= p[1] <= max(y1, y2) + 1e-12:
            return False
        if (y1 > p[1]) != (y2 > p[1]):
            if p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
                inside = not inside
    return inside


def _ear_clip(pts):
    pts = list(pts)
    if _shoelace(pts) < 0:
        pts.reverse()
    idx = list(range(len(pts)))
    tris, guard = [], 0
    while len(idx) > 3:
        guard += 1
        if guard > 20000:
            raise ValueError("trim: triangulação não convergiu")
        clipped = False
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if _cross2(pts[a], pts[b], pts[c]) <= 1e-15:
                continue
            tri = [pts[a], pts[b], pts[c]]

            def _in_or_on(p, tri=tri):
                if _point_in(tri, p, strict=True):
                    return True
                return any(
                    abs(_cross2(tri[i], tri[(i + 1) % 3], p)) < 1e-12
                    and min(tri[i][0], tri[(i + 1) % 3][0]) - 1e-12
                    <= p[0] <= max(tri[i][0], tri[(i + 1) % 3][0]) + 1e-12
                    and min(tri[i][1], tri[(i + 1) % 3][1]) - 1e-12
                    <= p[1] <= max(tri[i][1], tri[(i + 1) % 3][1]) + 1e-12
                    for i in range(3))

            if any(m not in (a, b, c) and _in_or_on(pts[m]) for m in idx):
                continue
            tris.append(tri)
            del idx[k]
            clipped = True
            break
        if not clipped:
            raise ValueError("trim: bound não triangulável "
                             "(auto-intersectante?)")
    tris.append([pts[i] for i in idx])
    return tris


# ------------------------------------------------- DWG: recusa nomeada
_DWG_VERSIONS = {"AC1009": "R12", "AC1012": "R13", "AC1014": "R14",
                 "AC1015": "2000", "AC1018": "2004", "AC1021": "2007",
                 "AC1024": "2010", "AC1027": "2013", "AC1032": "2018"}


def dwg_refusal_diagnostic(header_text=None, header_base64=None,
                           size_bytes=None):
    """Diagnóstico sem parse: identifica assinatura pública, recusa o
    binário proprietário nomeando o motivo e a rota alternativa."""
    if header_base64 is not None:
        try:
            raw = base64.b64decode(str(header_base64), validate=True)
        except Exception:
            raise ValueError("header_base64: base64 inválido")
    elif header_text is not None:
        raw = str(header_text).encode("ascii", "replace")
    else:
        raise ValueError("declare header_text ou header_base64 "
                         "(só o cabeçalho, nunca o arquivo inteiro)")
    if len(raw) > 4096:
        raise ValueError("cabeçalho: máximo 4096 bytes para diagnóstico; "
                         "o binário completo não é aceito nem parseado")
    sig = raw[:6].decode("ascii", "replace")
    known = sig in _DWG_VERSIONS
    is_dwg_like = sig.startswith("AC") and sig[2:].isdigit()
    return {
        "signature": sig,
        "version": _DWG_VERSIONS.get(sig, "desconhecida"),
        "is_dwg_signature": bool(is_dwg_like),
        "known_version": known,
        "header_bytes_examined": len(raw),
        "size_bytes_declared": (int(size_bytes)
                                if size_bytes is not None else None),
        "header_sha256": hashlib.sha256(raw).hexdigest(),
        "binary_parse_attempted": False,
        "refusal": ("DWG binário proprietário recusado por decisão "
                    "clean-room: formato não documentado publicamente "
                    "de forma completa; nenhum parse, nenhuma "
                    "engenharia reversa do formato"),
        "alternative_route": ("exportar DXF ASCII documentado ou IFC "
                              "na origem e usar as rotas de leitura "
                              "DXF/IFC existentes"),
        "limits": "diagnóstico de assinatura apenas; entidades, "
                  "camadas e geometria do DWG não são lidas",
    }


# ------------------------------------------- NURBS livre aparada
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
        if i + 1 < len(knots) and knots[i] <= t < knots[i + 1]:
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


def _basis_deriv(knots, degree, n_ctrl, t):
    """Derivada analítica das bases (fórmula clássica de Cox-de Boor)."""
    if degree < 1:
        return [0.0] * n_ctrl
    lower = _basis(knots, degree - 1, n_ctrl + 1, t)
    out = [0.0] * n_ctrl
    for i in range(n_ctrl):
        a = knots[i + degree] - knots[i]
        b = knots[i + degree + 1] - knots[i + 1]
        if a > 0:
            out[i] += degree * lower[i] / a
        if b > 0:
            out[i] -= degree * lower[i + 1] / b
    return out


def _nurbs_point_partials(net, weights, ku, kv, du, dv, u, v):
    bu, bv = _basis(ku, du, len(net), u), _basis(kv, dv, len(net[0]), v)
    dbu = _basis_deriv(ku, du, len(net), u)
    dbv = _basis_deriv(kv, dv, len(net[0]), v)
    A = [0.0, 0.0, 0.0]
    Au = [0.0, 0.0, 0.0]
    Av = [0.0, 0.0, 0.0]
    w = wu = wv = 0.0
    for i, row in enumerate(net):
        for j, cp in enumerate(row):
            wij = weights[i][j]
            c = bu[i] * bv[j] * wij
            cu = dbu[i] * bv[j] * wij
            cv = bu[i] * dbv[j] * wij
            w += c
            wu += cu
            wv += cv
            for k in range(3):
                A[k] += c * cp[k]
                Au[k] += cu * cp[k]
                Av[k] += cv * cp[k]
    if w <= 0:
        raise ValueError("weights: denominador racional não positivo")
    S = [A[k] / w for k in range(3)]
    Su = [(Au[k] - S[k] * wu) / w for k in range(3)]
    Sv = [(Av[k] - S[k] * wv) / w for k in range(3)]
    return S, Su, Sv


def _trim_curve_points(trim_curve, samples):
    """Curva de aparo B-spline livre em (u,v), fechada por construção
    do chamador (primeiro/último podem coincidir ou não)."""
    if not isinstance(trim_curve, dict):
        raise ValueError("trim_curve: objeto {control_points, degree} "
                         "esperado")
    cps = [(_f(p[0], "trim_curve"), _f(p[1], "trim_curve"))
           for p in trim_curve.get("control_points") or []]
    degree = int(trim_curve.get("degree", 3))
    if len(cps) <= degree or degree < 1:
        raise ValueError("trim_curve: pontos de controle > grau esperado")
    if any(not (0 <= u <= 1 and 0 <= v <= 1) for u, v in cps):
        raise ValueError("trim_curve: (u,v) dentro de [0,1]x[0,1] esperado")
    knots = _knots(len(cps), degree)
    pts = []
    for s in range(samples):
        t = s / samples
        b = _basis(knots, degree, len(cps), t)
        pts.append((sum(b[i] * cps[i][0] for i in range(len(cps))),
                    sum(b[i] * cps[i][1] for i in range(len(cps)))))
    # remove duplicados consecutivos (curva fechada amostrada)
    out = [p for i, p in enumerate(pts)
           if i == 0 or math.dist(p, pts[i - 1]) > 1e-12]
    if len(out) > 1 and math.dist(out[0], out[-1]) < 1e-12:
        out.pop()
    return out


def nurbs_free_trimmed(control_net, degree_u=3, degree_v=3, weights=None,
                       trim=None, trim_curve=None, trim_samples=64,
                       refine=3):
    if not isinstance(control_net, (list, tuple)) or len(control_net) < 2:
        raise ValueError("control_net: rede >=2x2 esperada")
    net = [[[_f(c, "control_net") for c in p] for p in row]
           for row in control_net]
    if any(len(row) != len(net[0]) or len(row) < 2 for row in net) \
            or any(len(p) != 3 for row in net for p in row):
        raise ValueError("control_net: rede retangular de pontos 3D esperada")
    if weights is None:
        weights = [[1.0] * len(net[0]) for _ in net]
    weights = [[_f(w, "weights") for w in row] for row in weights]
    if len(weights) != len(net) or any(len(r) != len(net[0])
                                       for r in weights):
        raise ValueError("weights: mesma forma da rede esperada")
    if any(w <= 0 for row in weights for w in row):
        raise ValueError("weights: pesos racionais > 0 esperados")
    du, dv = int(degree_u), int(degree_v)
    ku, kv = _knots(len(net), du), _knots(len(net[0]), dv)
    trim_samples = max(8, min(int(trim_samples), 512))
    if trim_curve is not None:
        bound = _trim_curve_points(trim_curve, trim_samples)
        bound_kind = "curva B-spline livre em (u,v) amostrada"
    else:
        bound = _poly(trim or [[0, 0], [1, 0], [1, 1], [0, 1]], "trim")
        bound_kind = "polígono em (u,v)"
    if any(not (-1e-9 <= u <= 1 + 1e-9 and -1e-9 <= v <= 1 + 1e-9)
           for u, v in bound):
        raise ValueError("trim: (u,v) dentro de [0,1]x[0,1] esperado")
    bound = [(min(max(u, 0.0), 1.0), min(max(v, 0.0), 1.0))
             for u, v in bound]
    refine = max(0, min(int(refine), 5))

    def jacobian(u, v):
        _, su, sv = _nurbs_point_partials(net, weights, ku, kv, du, dv,
                                          u, v)
        cx = su[1] * sv[2] - su[2] * sv[1]
        cy = su[2] * sv[0] - su[0] * sv[2]
        cz = su[0] * sv[1] - su[1] * sv[0]
        return math.sqrt(cx * cx + cy * cy + cz * cz)

    def area_at(level, bound_pts):
        tris = _ear_clip(bound_pts)
        for _ in range(level):
            nxt = []
            for a, b, c in tris:
                ab = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                bc = ((b[0] + c[0]) / 2, (b[1] + c[1]) / 2)
                ca = ((c[0] + a[0]) / 2, (c[1] + a[1]) / 2)
                nxt += [[a, ab, ca], [ab, b, bc], [ca, bc, c], [ab, bc, ca]]
            tris = nxt
        total = 0.0
        for a, b, c in tris:
            tri_area = abs(_cross2(a, b, c)) / 2.0
            s = 0.0
            for wa, wb, wc in ((2 / 3, 1 / 6, 1 / 6), (1 / 6, 2 / 3, 1 / 6),
                               (1 / 6, 1 / 6, 2 / 3)):
                s += jacobian(wa * a[0] + wb * b[0] + wc * c[0],
                              wa * a[1] + wb * b[1] + wc * c[1]) / 3.0
            total += tri_area * s
        return total

    area = area_at(refine, bound)
    coarser = area_at(refine - 1, bound) if refine > 0 else area
    delta = abs(area - coarser)
    trim_delta = None
    if trim_curve is not None:
        half = _trim_curve_points(trim_curve, max(8, trim_samples // 2))
        trim_delta = abs(area - area_at(refine, half))
    center, _, _ = _nurbs_point_partials(net, weights, ku, kv, du, dv,
                                         0.5, 0.5)
    return {"area_m2": area, "refinement_delta_m2": delta,
            "trim_sampling_delta_m2": trim_delta,
            "bound_kind": bound_kind, "bound_points": len(bound),
            "trim_area_uv": abs(_shoelace(bound)),
            "rational": any(abs(w - 1.0) > 1e-12
                            for row in weights for w in row),
            "center_point": center, "degree_u": du, "degree_v": dv,
            "method": "Gauss sobre triangulação do bound; derivadas "
                      "analíticas Cox-de Boor com pesos racionais",
            "limits": "aparo amostrado com delta declarado; não é "
                      "kernel NURBS aparado de produção (topologia/"
                      "tolerância de costura seguem lacuna)"}


# ------------------------------------------- Classe-A produção (passo)
def _net3(spec, nome):
    if not isinstance(spec, (list, tuple)) or len(spec) < 3:
        raise ValueError(f"{nome}: rede >=3x3 esperada")
    net = [[[_f(c, nome) for c in p] for p in row] for row in spec]
    if any(len(row) != len(net[0]) or len(row) < 3 for row in net) \
            or any(len(p) != 3 for row in net for p in row):
        raise ValueError(f"{nome}: rede retangular de pontos 3D esperada")
    return net


def _fairness(net):
    total = 0.0
    for i in range(1, len(net) - 1):
        for j in range(1, len(net[0]) - 1):
            for k in range(3):
                lap = (net[i - 1][j][k] + net[i + 1][j][k]
                       + net[i][j - 1][k] + net[i][j + 1][k]
                       - 4 * net[i][j][k])
                total += lap * lap
    return total


def _highlight_jump_deg(net):
    """Maior ângulo entre normais de quads adjacentes (proxy de
    descontinuidade de highlight/zebra sobre a rede)."""
    def quad_normal(i, j):
        a, b = net[i][j], net[i + 1][j]
        c, d = net[i][j + 1], net[i + 1][j + 1]
        u = [b[k] - a[k] for k in range(3)]
        v = [c[k] - a[k] for k in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
             u[0] * v[1] - u[1] * v[0]]
        norm = math.sqrt(sum(x * x for x in n))
        return [x / norm for x in n] if norm > 0 else None

    normals = {(i, j): quad_normal(i, j)
               for i in range(len(net) - 1) for j in range(len(net[0]) - 1)}
    worst = 0.0
    for (i, j), n in normals.items():
        if n is None:
            continue
        for di, dj in ((1, 0), (0, 1)):
            m = normals.get((i + di, j + dj))
            if m is None:
                continue
            dot = max(-1.0, min(1.0, sum(n[k] * m[k] for k in range(3))))
            worst = max(worst, math.degrees(math.acos(dot)))
    return worst


def classe_a_production(control_net, pinned=None, iterations=30,
                        step=0.4, deviation_weight=0.05, patch_b=None):
    net = _net3(control_net, "control_net")
    original = [[list(p) for p in row] for row in net]
    ni, nj = len(net), len(net[0])
    pinned_set = set()
    for pair in pinned or []:
        i, j = int(pair[0]), int(pair[1])
        if not (0 <= i < ni and 0 <= j < nj):
            raise ValueError("pinned: índice fora da rede")
        pinned_set.add((i, j))
    iterations = max(0, min(int(iterations), 500))
    step = _f(step, "step")
    lam = _f(deviation_weight, "deviation_weight")
    if not (0 < step <= 1) or lam < 0:
        raise ValueError("step em (0,1] e deviation_weight >= 0 esperados")
    energy_before = _fairness(net)
    highlight_before = _highlight_jump_deg(net)
    for _ in range(iterations):
        nxt = [[list(p) for p in row] for row in net]
        for i in range(1, ni - 1):
            for j in range(1, nj - 1):
                if (i, j) in pinned_set:
                    continue
                for k in range(3):
                    avg = (net[i - 1][j][k] + net[i + 1][j][k]
                           + net[i][j - 1][k] + net[i][j + 1][k]) / 4.0
                    nxt[i][j][k] = net[i][j][k] + step * (
                        (avg - net[i][j][k])
                        - lam * (net[i][j][k] - original[i][j][k]))
        net = nxt
    pinned_ok = all(net[i][j] == original[i][j] for i, j in pinned_set)
    boundary_ok = all(
        net[i][j] == original[i][j]
        for i in range(ni) for j in range(nj)
        if i in (0, ni - 1) or j in (0, nj - 1))
    max_dev = max(math.dist(net[i][j], original[i][j])
                  for i in range(ni) for j in range(nj))
    result = {"control_net": net, "iterations": iterations,
              "pinned": sorted(list(p) for p in pinned_set),
              "pinned_preserved": pinned_ok,
              "boundary_preserved": boundary_ok,
              "energy_before": energy_before,
              "energy_after": _fairness(net),
              "highlight_jump_deg_before": highlight_before,
              "highlight_jump_deg_after": _highlight_jump_deg(net),
              "max_deviation_m": max_dev,
              "deviation_weight": lam,
              "limits": "passo interativo com restrições declaradas; "
                        "highlight renderizado e fairing de produção "
                        "interativo seguem lacuna"}
    if patch_b is not None:
        other = _net3(patch_b, "patch_b")
        if len(other[0]) != nj:
            raise ValueError("patch_b: mesma largura da rede esperada")
        # salto de segunda diferença através da costura (proxy G2):
        # última linha de A, primeira de B, segunda de B
        jumps = []
        for j in range(nj):
            for k in range(3):
                left = net[-1][j][k] - net[-2][j][k]
                right = other[1][j][k] - other[0][j][k]
                jumps.append(abs(right - left))
        gap = max(math.dist(net[-1][j], other[0][j]) for j in range(nj))
        result["seam"] = {"max_gap_m": gap,
                          "curvature_jump_proxy_max": max(jumps),
                          "g0_within_1e-9": gap <= 1e-9}
    return result


# ------------------------------------------- feições Harris + casamento
def _image(spec, nome):
    if not isinstance(spec, (list, tuple)) or len(spec) < 5:
        raise ValueError(f"{nome}: imagem >=5x5 esperada")
    img = [[_f(v, nome) for v in row] for row in spec]
    if any(len(row) != len(img[0]) or len(row) < 5 for row in img):
        raise ValueError(f"{nome}: imagem retangular esperada")
    if len(img) > 256 or len(img[0]) > 256:
        raise ValueError(f"{nome}: máximo 256x256 neste recorte")
    return img


def _harris(img, threshold_rel, max_features, patch_radius):
    h, w = len(img), len(img[0])
    resp = [[0.0] * w for _ in range(h)]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            sxx = syy = sxy = 0.0
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    ix = (img[y + dy][x + dx + 1] - img[y + dy][x + dx - 1]) \
                        if 0 < x + dx < w - 1 else 0.0
                    iy = (img[y + dy + 1][x + dx] - img[y + dy - 1][x + dx]) \
                        if 0 < y + dy < h - 1 else 0.0
                    sxx += ix * ix
                    syy += iy * iy
                    sxy += ix * iy
            resp[y][x] = (sxx * syy - sxy * sxy) - 0.04 * (sxx + syy) ** 2
    peak = max(max(row) for row in resp)
    if peak <= 0:
        return []
    cands = []
    r = patch_radius
    for y in range(r, h - r):
        for x in range(r, w - r):
            v = resp[y][x]
            if v < threshold_rel * peak:
                continue
            if all(resp[y + dy][x + dx] <= v
                   for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                   if (dx, dy) != (0, 0)):
                patch = [img[y + dy][x + dx]
                         for dy in range(-r, r + 1)
                         for dx in range(-r, r + 1)]
                mean = sum(patch) / len(patch)
                norm = math.sqrt(sum((p - mean) ** 2 for p in patch))
                if norm < 1e-9:
                    continue
                cands.append({"x": x, "y": y, "response": v,
                              "descriptor": [(p - mean) / norm
                                             for p in patch]})
    cands.sort(key=lambda c: -c["response"])
    return cands[:max_features]


def harris_match(image_a, image_b, threshold_rel=0.01, max_features=80,
                 patch_radius=3, ratio=0.8):
    a = _image(image_a, "image_a")
    b = _image(image_b, "image_b")
    max_features = max(1, min(int(max_features), 200))
    patch_radius = max(1, min(int(patch_radius), 6))
    ratio = _f(ratio, "ratio")
    if not (0 < ratio < 1):
        raise ValueError("ratio em (0,1) esperado")
    fa = _harris(a, _f(threshold_rel, "threshold_rel"), max_features,
                 patch_radius)
    fb = _harris(b, _f(threshold_rel, "threshold_rel"), max_features,
                 patch_radius)

    def dist(p, q):
        return math.sqrt(sum((x - y) ** 2 for x, y in zip(p, q)))

    best_b_for_a = {}
    matches = []
    for i, p in enumerate(fa):
        if not fb:
            break
        ranked = sorted(((dist(p["descriptor"], q["descriptor"]), j)
                         for j, q in enumerate(fb)))
        d1, j1 = ranked[0]
        d2 = ranked[1][0] if len(ranked) > 1 else float("inf")
        best_b_for_a[i] = j1
        if d2 > 0 and d1 / d2 < ratio:
            # mútuo: o melhor de fb[j1] em fa tem de ser i
            back = min(range(len(fa)),
                       key=lambda ii: dist(fb[j1]["descriptor"],
                                           fa[ii]["descriptor"]))
            if back == i:
                matches.append({
                    "a": [p["x"], p["y"]],
                    "b": [fb[j1]["x"], fb[j1]["y"]],
                    "shift": [fb[j1]["x"] - p["x"], fb[j1]["y"] - p["y"]],
                    "distance": d1, "ratio": d1 / d2 if d2 else 0.0})
    shifts = [tuple(m["shift"]) for m in matches]
    median_shift = None
    if shifts:
        sx = sorted(s[0] for s in shifts)
        sy = sorted(s[1] for s in shifts)
        median_shift = [sx[len(sx) // 2], sy[len(sy) // 2]]
    return {"features_a": len(fa), "features_b": len(fb),
            "matches": matches, "match_count": len(matches),
            "median_shift_px": median_shift,
            "method": "Harris + patch normalizado + mútuo + ratio test",
            "limits": "descritor de patch sem invariância a escala/"
                      "rotação; feições de produção seguem lacuna"}


# ------------------------------------------- MVS plane-sweep
def _bilinear(img, x, y):
    h, w = len(img), len(img[0])
    if x < 0 or y < 0 or x > w - 1 or y > h - 1:
        return None
    x0, y0 = int(math.floor(x)), int(math.floor(y))
    x1, y1 = min(x0 + 1, w - 1), min(y0 + 1, h - 1)
    fx, fy = x - x0, y - y0
    return (img[y0][x0] * (1 - fx) * (1 - fy) + img[y0][x1] * fx * (1 - fy)
            + img[y1][x0] * (1 - fx) * fy + img[y1][x1] * fx * fy)


def mvs_plane_sweep(images, cameras, depths, max_cost=400.0):
    if not isinstance(images, (list, tuple)) or len(images) < 3:
        raise ValueError("images: >=3 vistas esperadas (MVS multi-vista)")
    imgs = [_image(im, f"images[{i}]") for i, im in enumerate(images)]
    if len(cameras) != len(imgs):
        raise ValueError("cameras: uma por imagem esperada")
    cams = []
    for c in cameras:
        cams.append({"f": _f(c["focal_px"], "focal_px"),
                     "cx": _f(c.get("cx", 0), "cx"),
                     "cy": _f(c.get("cy", 0), "cy"),
                     "center": [_f(v, "center")
                                for v in c.get("center", (0, 0, 0))]})
        if cams[-1]["f"] <= 0 or len(cams[-1]["center"]) != 3:
            raise ValueError("cameras: focal > 0 e center 3D esperados")
    depths = sorted(_f(d, "depths") for d in depths)
    if len(depths) < 2 or depths[0] <= 0:
        raise ValueError("depths: >=2 hipóteses positivas esperadas")
    ref, cam0 = imgs[0], cams[0]
    h, w = len(ref), len(ref[0])
    depth_map, valid_depths, confidences = [], [], []
    for y in range(h):
        row = []
        for x in range(w):
            costs = []
            for depth in depths:
                X = [cam0["center"][0] + depth * (x - cam0["cx"]) / cam0["f"],
                     cam0["center"][1] + depth * (y - cam0["cy"]) / cam0["f"],
                     cam0["center"][2] + depth]
                total, n = 0.0, 0
                for img, cam in zip(imgs[1:], cams[1:]):
                    dz = X[2] - cam["center"][2]
                    if dz <= 0:
                        continue
                    px = cam["cx"] + cam["f"] * (X[0] - cam["center"][0]) / dz
                    py = cam["cy"] + cam["f"] * (X[1] - cam["center"][1]) / dz
                    val = _bilinear(img, px, py)
                    if val is None:
                        continue
                    total += (val - ref[y][x]) ** 2
                    n += 1
                costs.append(total / n if n == len(imgs) - 1 else None)
            usable = [(c, d) for c, d in zip(costs, depths) if c is not None]
            if not usable:
                row.append(None)
                continue
            usable.sort()
            best_cost, best_depth = usable[0]
            second = usable[1][0] if len(usable) > 1 else best_cost + 1
            if best_cost > max_cost:
                row.append(None)
                continue
            row.append(best_depth)
            valid_depths.append(best_depth)
            confidences.append(1.0 - best_cost / second if second > 0
                               else 0.0)
        depth_map.append(row)
    valid_depths.sort()
    return {"depth_map_m": depth_map,
            "median_depth_m": (valid_depths[len(valid_depths) // 2]
                               if valid_depths else None),
            "valid_fraction": len(valid_depths) / (w * h),
            "mean_confidence": (sum(confidences) / len(confidences)
                                if confidences else 0.0),
            "views": len(imgs), "depth_hypotheses": depths,
            "method": "plane-sweep fotométrico SSD, câmeras pinhole "
                      "declaradas, rotação identidade declarada",
            "limits": "sem seleção de vistas/oclusão de produção nem "
                      "malha densa texturizada — lacuna nomeada"}


# ------------------------------------------- nesting industrial
def _seg_dist(p, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    denom = dx * dx + dy * dy
    t = 0.0 if denom == 0 else max(0.0, min(1.0,
        ((p[0] - ax) * dx + (p[1] - ay) * dy) / denom))
    return math.hypot(p[0] - (ax + t * dx), p[1] - (ay + t * dy))


def _polys_overlap(a, b):
    def proper(p1, p2, p3, p4):
        d1, d2 = _cross2(p3, p4, p1), _cross2(p3, p4, p2)
        d3, d4 = _cross2(p1, p2, p3), _cross2(p1, p2, p4)
        return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) \
            and d1 and d2 and d3 and d4

    for i in range(len(a)):
        for j in range(len(b)):
            if proper(a[i], a[(i + 1) % len(a)], b[j], b[(j + 1) % len(b)]):
                return True
    # vértice ou ponto médio de aresta estritamente dentro do outro
    # (pega contenção e polígono idêntico/coincidente, cujo centroide
    # pode cair no entalhe de uma peça não convexa)
    def probes(poly):
        return list(poly) + [((poly[i][0] + poly[(i + 1) % len(poly)][0]) / 2,
                              (poly[i][1] + poly[(i + 1) % len(poly)][1]) / 2)
                             for i in range(len(poly))]

    if any(_point_in(b, p, strict=True) for p in probes(a)):
        return True
    if any(_point_in(a, p, strict=True) for p in probes(b)):
        return True
    # idênticos: mesmos vértices (a menos de ordem/rotação)
    return {(round(x, 9), round(y, 9)) for x, y in a} == \
        {(round(x, 9), round(y, 9)) for x, y in b}


def _poly_dist(a, b):
    if _polys_overlap(a, b):
        return 0.0
    return min(_seg_dist(p, b[j], b[(j + 1) % len(b)])
               for p in a for j in range(len(b)))


def _rotate_norm(pts, angle_deg):
    th = math.radians(angle_deg)
    c, s = math.cos(th), math.sin(th)
    # snap de 1e-9: ângulos retos não podem gerar epsilon que vire
    # cruzamento próprio falso entre arestas coincidentes
    rot = [(round(x * c - y * s, 9), round(x * s + y * c, 9))
           for x, y in pts]
    mx = min(p[0] for p in rot)
    my = min(p[1] for p in rot)
    return [(round(x - mx, 9), round(y - my, 9)) for x, y in rot]


def nesting_industrial(parts, sheet_w, sheet_d, spacing=0.0,
                       angles_deg=None, seed=30, restarts=8):
    sheet_w, sheet_d = _f(sheet_w, "sheet_w"), _f(sheet_d, "sheet_d")
    spacing = _f(spacing, "spacing")
    if sheet_w <= 0 or sheet_d <= 0 or spacing < 0:
        raise ValueError("chapa positiva e spacing >= 0 esperados")
    default_angles = angles_deg if angles_deg is not None else \
        [0, 45, 90, 135, 180, 225, 270, 315]
    items = []
    for part in parts or []:
        poly = _poly(part["polygon"], "polygon")
        qty = int(part.get("qty", 1))
        if qty < 1:
            raise ValueError("qty >= 1 esperado")
        allowed = part.get("allowed_angles_deg", default_angles)
        allowed = [_f(a, "allowed_angles_deg") % 360 for a in allowed]
        if not allowed:
            raise ValueError("allowed_angles_deg não vazio esperado")
        for _ in range(qty):
            items.append({"name": str(part.get("name", "peca")),
                          "polygon": poly, "angles": allowed,
                          "area": abs(_shoelace(poly))})
    if not items or len(items) > 60:
        raise ValueError("parts: 1..60 peças neste recorte")
    restarts = max(1, min(int(restarts), 24))

    def place(order):
        placed = []  # dicts com sheet/polygon
        for item in order:
            best = None
            for angle in item["angles"]:
                shape = _rotate_norm(item["polygon"], angle)
                if max(p[0] for p in shape) > sheet_w + 1e-9 \
                        or max(p[1] for p in shape) > sheet_d + 1e-9:
                    continue
                cand_x = {0.0}
                cand_y = {0.0}
                for pl in placed:
                    for vx, vy in pl["polygon"]:
                        for px, py in shape:
                            cand_x.add(round(vx - px, 9))
                            cand_y.add(round(vy - py, 9))
                            if spacing > 0:  # candidatos deslocados do kerf
                                cand_x.add(round(vx - px + spacing, 9))
                                cand_x.add(round(vx - px - spacing, 9))
                                cand_y.add(round(vy - py + spacing, 9))
                                cand_y.add(round(vy - py - spacing, 9))
                sheets = sorted({pl["sheet"] for pl in placed}
                                | {len({pl["sheet"] for pl in placed})})
                for sheet in sheets:
                    for cy in sorted(cand_y):
                        for cx in sorted(cand_x):
                            if cx < -1e-9 or cy < -1e-9:
                                continue
                            moved = [(x + cx, y + cy) for x, y in shape]
                            if max(p[0] for p in moved) > sheet_w + 1e-9 \
                                    or max(p[1] for p in moved) \
                                    > sheet_d + 1e-9:
                                continue
                            ok = True
                            for pl in placed:
                                if pl["sheet"] != sheet:
                                    continue
                                if _polys_overlap(moved, pl["polygon"]):
                                    ok = False
                                    break
                                if spacing > 0 and _poly_dist(
                                        moved, pl["polygon"]) \
                                        < spacing - 1e-9:
                                    ok = False
                                    break
                            if ok:
                                key = (sheet, cy, cx, angle)
                                if best is None or key < best[0]:
                                    best = (key, {"name": item["name"],
                                                  "sheet": sheet,
                                                  "angle_deg": angle,
                                                  "polygon": moved,
                                                  "area": item["area"]})
                                break  # menor cx p/ este cy/sheet/ângulo
                        # segue p/ comparar ângulos/sheets pelo key
            if best is None:
                raise ValueError(
                    f"peça {item['name']} não cabe na chapa nos ângulos "
                    "declarados")
            placed.append(best[1])
        return placed

    orders = [sorted(items, key=lambda it: -it["area"]),
              list(items),
              sorted(items, key=lambda it: it["area"])]
    rng = random.Random(int(seed))
    for _ in range(max(0, restarts - len(orders))):
        shuffled = list(items)
        rng.shuffle(shuffled)
        orders.append(shuffled)
    best_placed, best_key = None, None
    for order in orders[:restarts]:
        placed = place(order)
        sheets = max(pl["sheet"] for pl in placed) + 1
        # desempate: menor área envolvente somada das chapas usadas
        waste = 0.0
        for sheet in range(sheets):
            pts = [p for pl in placed if pl["sheet"] == sheet
                   for p in pl["polygon"]]
            waste += (max(p[0] for p in pts) * max(p[1] for p in pts))
        key = (sheets, waste)
        if best_key is None or key < best_key:
            best_key, best_placed = key, placed
    sheets = best_key[0]
    total_area = sum(it["area"] for it in items)
    lower = max(1, math.ceil(total_area / (sheet_w * sheet_d) - 1e-12))
    cut = 0.0
    for pl in best_placed:
        poly = pl["polygon"]
        cut += sum(math.dist(poly[i], poly[(i + 1) % len(poly)])
                   for i in range(len(poly)))
    return {"placements": [{"name": pl["name"], "sheet": pl["sheet"],
                            "angle_deg": pl["angle_deg"],
                            "polygon": [list(p) for p in pl["polygon"]]}
                           for pl in best_placed],
            "sheets_used": sheets,
            "utilization": total_area / (sheets * sheet_w * sheet_d),
            "lower_bound_sheets": lower,
            "gap_sheets": sheets - lower,
            "optimal_proved": sheets == lower,
            "spacing_m": spacing, "restarts": min(restarts, len(orders)),
            "cut_length_m": cut,
            "method": "bottom-left por vértice, ângulos livres "
                      "declarados, kerf por distância poligonal exata, "
                      "multi-restart determinístico",
            "limits": "ótimo global industrial (ângulo contínuo, "
                      "common-line, remanescente) segue lacuna"}


# ------------------------------------------- catálogo paramétrico
_CATALOG = {
    "painel-retangular": ("w_m", "d_m", "t_m", "density_kg_m3"),
    "perfil-l": ("a_m", "b_m", "t_m", "length_m", "density_kg_m3"),
    "flange-circular": ("outer_d_m", "inner_d_m", "t_m", "n_holes",
                        "hole_d_m", "density_kg_m3"),
}


def _catalog_variant(family, p):
    if family == "painel-retangular":
        if min(p["w_m"], p["d_m"], p["t_m"]) <= 0:
            return None, "dimensões positivas esperadas"
        area = p["w_m"] * p["d_m"]
        volume = area * p["t_m"]
        extra = {"face_area_m2": area,
                 "perimeter_m": 2 * (p["w_m"] + p["d_m"])}
    elif family == "perfil-l":
        if min(p["a_m"], p["b_m"], p["t_m"], p["length_m"]) <= 0:
            return None, "dimensões positivas esperadas"
        if p["t_m"] >= min(p["a_m"], p["b_m"]):
            return None, "t_m menor que as abas esperado"
        cross = p["a_m"] * p["t_m"] + (p["b_m"] - p["t_m"]) * p["t_m"]
        volume = cross * p["length_m"]
        extra = {"cross_area_m2": cross}
    else:  # flange-circular
        if min(p["outer_d_m"], p["inner_d_m"], p["t_m"],
               p["hole_d_m"]) <= 0 or int(p["n_holes"]) < 0:
            return None, "dimensões positivas esperadas"
        if p["inner_d_m"] >= p["outer_d_m"]:
            return None, "inner_d_m < outer_d_m esperado"
        n = int(p["n_holes"])
        pitch_d = (p["outer_d_m"] + p["inner_d_m"]) / 2
        if n > 0 and (pitch_d / 2 - p["hole_d_m"] / 2
                      <= p["inner_d_m"] / 2
                      or pitch_d / 2 + p["hole_d_m"] / 2
                      >= p["outer_d_m"] / 2):
            return None, "furos fora do anel da flange"
        if n > 1 and math.pi * pitch_d / n <= p["hole_d_m"]:
            return None, "furos se sobrepõem no círculo primitivo"
        area = math.pi / 4 * (p["outer_d_m"] ** 2 - p["inner_d_m"] ** 2
                              - n * p["hole_d_m"] ** 2)
        if area <= 0:
            return None, "área líquida não positiva"
        volume = area * p["t_m"]
        extra = {"face_area_m2": area, "pitch_d_m": pitch_d}
    if p["density_kg_m3"] <= 0:
        return None, "density_kg_m3 declarada > 0 esperada"
    return {"parameters": p, "volume_m3": volume,
            "mass_kg": volume * p["density_kg_m3"], **extra}, None


def parametric_catalog(family, parameter_grid, qty_per_variant=1,
                       mass_min_kg=None, mass_max_kg=None):
    if family not in _CATALOG:
        raise ValueError(f"family desconhecida: {family} "
                         f"({'|'.join(sorted(_CATALOG))})")
    fields = _CATALOG[family]
    if not isinstance(parameter_grid, dict):
        raise ValueError("parameter_grid: objeto de listas esperado")
    missing = [f for f in fields if not parameter_grid.get(f)]
    if missing:
        raise ValueError("parameter_grid sem: " + ", ".join(missing))
    grids = [[_f(v, f) for v in parameter_grid[f]] for f in fields]
    total = 1
    for g in grids:
        total *= len(g)
    if total > 500:
        raise ValueError("parameter_grid: máximo 500 combinações")
    qty = int(qty_per_variant)
    if qty < 1:
        raise ValueError("qty_per_variant >= 1 esperado")
    variants, rejected = [], []
    for combo in itertools.product(*grids):
        p = dict(zip(fields, combo))
        if family == "flange-circular":
            p["n_holes"] = int(p["n_holes"])
        variant, reason = _catalog_variant(family, p)
        if variant is None:
            rejected.append({"parameters": p, "reason": reason})
            continue
        if mass_min_kg is not None and variant["mass_kg"] < mass_min_kg:
            continue
        if mass_max_kg is not None and variant["mass_kg"] > mass_max_kg:
            continue
        key = family + "|" + "|".join(f"{f}={p[f]:.9g}" for f in fields)
        variant["sku"] = "REV11-" + hashlib.sha256(
            key.encode()).hexdigest()[:10].upper()
        variant["qty"] = qty
        variants.append(variant)
    return {"family": family, "variants": variants,
            "variant_count": len(variants),
            "rejected": rejected, "rejected_count": len(rejected),
            "bom_total_mass_kg": sum(v["mass_kg"] * qty for v in variants),
            "bom_total_qty": qty * len(variants),
            "limits": "famílias genéricas originais por fórmula fechada; "
                      "catálogo licenciado/ecossistema de terceiros "
                      "segue lacuna; densidade é declarada pelo usuário"}


# ------------------------------------------- rainflow + Miner
def rainflow_miner(series, sn_c=None, sn_m=None, source=None):
    if not source:
        raise ValueError("source: fonte da curva S-N é obrigatória")
    c, m = _f(sn_c, "sn_c"), _f(sn_m, "sn_m")
    if c <= 0 or m <= 0:
        raise ValueError("sn_c/sn_m > 0 esperados (N = sn_c / faixa^sn_m)")
    values = [_f(v, "series") for v in series or []]
    if len(values) < 3:
        raise ValueError("series: >=3 pontos esperados")
    # reversões (remove platôs e pontos não extremos)
    pts = [values[0]]
    for v in values[1:]:
        if v != pts[-1]:
            pts.append(v)
    reversals = [pts[0]]
    for i in range(1, len(pts) - 1):
        if (pts[i] - pts[i - 1]) * (pts[i + 1] - pts[i]) < 0:
            reversals.append(pts[i])
    reversals.append(pts[-1])
    cycles = []
    stack = []
    for x in reversals:
        stack.append(x)
        while len(stack) >= 4:
            x_rng = abs(stack[-1] - stack[-2])
            y_rng = abs(stack[-2] - stack[-3])
            z_rng = abs(stack[-3] - stack[-4])
            if y_rng <= x_rng and y_rng <= z_rng:
                cycles.append({"range": y_rng,
                               "mean": (stack[-2] + stack[-3]) / 2,
                               "count": 1.0})
                del stack[-3:-1]
            else:
                break
    for i in range(len(stack) - 1):
        cycles.append({"range": abs(stack[i + 1] - stack[i]),
                       "mean": (stack[i + 1] + stack[i]) / 2,
                       "count": 0.5})
    damage = 0.0
    for cyc in cycles:
        if cyc["range"] <= 0:
            cyc["cycles_to_failure"] = None
            cyc["damage"] = 0.0
            continue
        n_fail = c / cyc["range"] ** m
        cyc["cycles_to_failure"] = n_fail
        cyc["damage"] = cyc["count"] / n_fail
        damage += cyc["damage"]
    return {"cycles": cycles, "cycle_count_total": sum(
                cyc["count"] for cyc in cycles),
            "miner_damage_per_block": damage,
            "blocks_to_failure": (1.0 / damage if damage > 0 else None),
            "source": source,
            "method": "rainflow 4 pontos sobre reversões + Miner linear",
            "limits": "sem correção de tensão média nem validação "
                      "experimental; espectro e S-N são declarados"}
