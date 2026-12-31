"""Rodada 8 (30/12/2026) — aprofundamento clean-room original.

Só conceitos públicos clássicos (bound interno de face aparada IFC4 e
área paramétrica; RANSAC e bundle adjustment de livro-texto de visão
computacional; empacotamento por retângulos máximos livres com limite
inferior por área; dano progressivo de laminado por desconto de camada
— ply discount — sobre a teoria clássica de laminados), implementação
própria, só stdlib, reusando os kernels das rodadas anteriores.
Sem código/asset/UI de terceiros.

O que entra (fecha lacunas nomeadas da rodada 7 no recorte declarado):
- Retalho curvo aparado COM FUROS: IfcAdvancedFace sobre
  IfcCylindricalSurface/IfcSphericalSurface com 1 bound externo
  (IfcFaceOuterBound) + N bounds internos retangulares em parâmetros
  (IfcFaceBound, orientação oposta), área EXATA = externo − furos
  recomputada na releitura do STEP, com furos conferidos estritamente
  dentro do externo e disjuntos entre si a partir dos parâmetros lidos.
- SfM: RANSAC sobre a matriz fundamental (amostras de 8, distância de
  Sampson, refit nos inliers, semente determinística) e bundle
  adjustment COMPLETO de poses+estrutura (Levenberg-Marquardt próprio,
  intrínsecos declarados fixos, 1ª câmera fixa como gauge e escala
  ancorada na distância inicial entre centros das 2 primeiras câmeras).
- Nesting em escala: retângulos em múltiplas chapas por retângulos
  máximos livres, várias estratégias determinísticas (ordenações ×
  critérios de encaixe), rotação/fibra por peça, folga, validação de
  não-sobreposição e CERTIFICADO de gap contra o limite inferior por
  área (ótimo só é afirmado quando chapas == limite inferior).
- Dano progressivo de laminado: eventos de falha por modo
  (fibra/matriz/cisalhamento, máxima tensão) com degradação declarada
  de rigidez por modo, redistribuição via ABD a cada evento, fator de
  carga da primeira falha (FPF) até a última fibra (LPF), cascatas no
  mesmo fator registradas, curva fator × rigidez efetiva.

O que NÃO entra (lacuna nomeada): bound arbitrário/seam de volta
completa/B-spline aparada/casca mista plano+curvo com tolerância de
costura; detecção/casamento de feições, calibração de intrínsecos e
SfM denso; nesting poligonal ótimo em escala (aqui retângulos com gap
certificado, não ótimo global); delaminação/dano interlaminar (exige
modelo 3D/coesivo e ensaio), dano validado experimentalmente, DWG
binário, Classe-A, certificação, veredito profissional
(RT/fabricante/autoridade decide; fatores de degradação e
resistências são declarados por quem chama, com fonte obrigatória).
"""
import math, random
from . import kernel_avancado as _ka
from . import kernel_rodada7 as _k7
from . import profundidade as _prof

_sub, _add, _mul = _k7._sub, _k7._add, _k7._mul
_dot, _cross, _norm, _unit = _k7._dot, _k7._cross, _k7._norm, _k7._unit
_num = _k7._num

# --------------------------------- retalho curvo aparado com furos (IFC4)
def _rect_params(spec, kind, nome):
    t0 = math.radians(float(spec["theta0_deg"]))
    t1 = math.radians(float(spec["theta1_deg"]))
    if not 0 < t1 - t0 < 2 * math.pi:
        raise ValueError(f"{nome}: 0 < theta1-theta0 < 360° (volta "
                         "completa exige costura/seam: lacuna nomeada)")
    if kind == "cylinder":
        u0, u1 = float(spec["z0"]), float(spec["z1"])
        if not u1 > u0:
            raise ValueError(f"{nome}: z1 > z0")
    else:
        u0 = math.radians(float(spec["lat0_deg"]))
        u1 = math.radians(float(spec["lat1_deg"]))
        if not -math.pi / 2 < u0 < u1 < math.pi / 2:
            raise ValueError(f"{nome}: -90° < lat0 < lat1 < 90° (polo "
                             "incluído degenera o bound: lacuna)")
    return (t0, t1, u0, u1)

def _rect_area(kind, radius, rect):
    t0, t1, u0, u1 = rect
    if kind == "cylinder":
        return radius * (t1 - t0) * (u1 - u0)
    return radius * radius * (t1 - t0) * (math.sin(u1) - math.sin(u0))

def write_ifc_curved_patch_holes(project_name, patch):
    """STEP IFC4 de UMA face curva aparada com furos retangulares em
    parâmetros: bound externo + bounds internos (IfcFaceBound) em
    orientação oposta, arestas reais sobre a superfície, área exata
    externo − furos. Furos estritamente dentro e disjuntos, conferidos
    antes de escrever. Subconjunto declarado: sem bound arbitrário,
    sem seam, sem casca, sem certificação."""
    kind = patch.get("type")
    if kind not in ("cylinder", "sphere"):
        raise ValueError(f"type desconhecido {kind!r} (cylinder|sphere)")
    radius = float(patch["radius"])
    if radius <= 0:
        raise ValueError("radius > 0")
    origin, axis, ref, ydir = _k7._frame(patch)
    outer = _rect_params(patch, kind, "patch")
    holes_spec = patch.get("holes") or []
    if not holes_spec:
        raise ValueError("holes vazio: use a rota de retalho sem furo "
                         "(rodada 7) ou declare >=1 furo")
    if len(holes_spec) > 16:
        raise ValueError("máximo de 16 furos por retalho (recorte)")
    holes = [_rect_params(h, kind, f"holes[{i}]")
             for i, h in enumerate(holes_spec)]
    for i, h in enumerate(holes):
        if not (outer[0] < h[0] and h[1] < outer[1]
                and outer[2] < h[2] and h[3] < outer[3]):
            raise ValueError(f"holes[{i}] não está estritamente dentro "
                             "do bound externo (tocar a borda recusa)")
        for j in range(i):
            o = holes[j]
            if h[0] < o[1] and o[0] < h[1] and h[2] < o[3] and o[2] < h[3]:
                raise ValueError(f"holes[{i}] sobrepõe holes[{j}]")
    def radial(theta):
        return _add(_mul(ref, math.cos(theta)), _mul(ydir, math.sin(theta)))
    def point(theta, u):
        if kind == "cylinder":
            return _add(origin, _add(_mul(radial(theta), radius),
                                     _mul(axis, u)))
        return _add(origin, _mul(_add(_mul(radial(theta), math.cos(u)),
                                      _mul(axis, math.sin(u))), radius))
    w = _k7._StepWriter(project_name,
                        "reversa rodada8: retalho curvo aparado com furos "
                        "IFC4, subconjunto declarado, nao certificado")
    surf_name = "IFCCYLINDRICALSURFACE" if kind == "cylinder" \
        else "IFCSPHERICALSURFACE"
    surface = w.emit(f"{surf_name}(#{w.placement(origin, axis, ref)},"
                     f"{_num(radius)})")
    vertices = {}
    def vertex(p):
        key = tuple(round(x, 9) for x in p)
        if key not in vertices:
            vertices[key] = w.emit(f"IFCVERTEXPOINT(#{w.cartesian(p)})")
        return vertices[key]
    def arc(center, circle_radius, z_dir, x_dir, p_start, p_end,
            param_a, param_b):
        sense = ".T." if param_b > param_a else ".F."
        circle = w.emit(f"IFCCIRCLE(#{w.placement(center, z_dir, x_dir)},"
                        f"{_num(circle_radius)})")
        trimmed = w.emit(
            f"IFCTRIMMEDCURVE(#{circle},"
            f"(IFCPARAMETERVALUE({_num(min(param_a, param_b))})),"
            f"(IFCPARAMETERVALUE({_num(max(param_a, param_b))})),"
            f"{sense},.PARAMETER.)")
        return w.emit(f"IFCEDGECURVE(#{vertex(p_start)},#{vertex(p_end)},"
                      f"#{trimmed},{sense})")
    def line(p_start, p_end):
        seg = _sub(p_end, p_start); length = _norm(seg)
        vec = w.emit(f"IFCVECTOR(#{w.direction(_mul(seg, 1/length))},"
                     f"{_num(length)})")
        geo = w.emit(f"IFCLINE(#{w.cartesian(p_start)},#{vec})")
        return w.emit(f"IFCEDGECURVE(#{vertex(p_start)},#{vertex(p_end)},"
                      f"#{geo},.T.)")
    def edge_between(a, b):
        """a,b = (theta,u) consecutivos do loop (um dos dois é fixo)."""
        pa, pb = point(*a), point(*b)
        if a[1] == b[1]:  # arco de latitude/circular (theta varia)
            u = a[1]
            if kind == "cylinder":
                return arc(_add(origin, _mul(axis, u)), radius, axis, ref,
                           pa, pb, a[0], b[0])
            return arc(_add(origin, _mul(axis, radius * math.sin(u))),
                       radius * math.cos(u), axis, ref, pa, pb, a[0], b[0])
        if a[0] == b[0]:  # geratriz (cilindro) ou meridiano (esfera)
            if kind == "cylinder":
                return line(pa, pb)
            theta = a[0]
            tang = _add(_mul(ref, -math.sin(theta)),
                        _mul(ydir, math.cos(theta)))
            return arc(origin, radius, _mul(tang, -1.0), radial(theta),
                       pa, pb, a[1], b[1])
        raise ValueError("aresta diagonal em parâmetros fora do recorte")
    def bound(rect, outer_bound):
        t0, t1, u0, u1 = rect
        corners = [(t0, u0), (t1, u0), (t1, u1), (t0, u1)]
        if not outer_bound:
            corners = list(reversed(corners))  # furo: orientação oposta
        edges = [edge_between(corners[i], corners[(i + 1) % 4])
                 for i in range(4)]
        oriented = [w.emit(f"IFCORIENTEDEDGE(*,*,#{e},.T.)")
                    for e in edges]
        loop = w.emit("IFCEDGELOOP((%s))"
                      % ",".join(f"#{o}" for o in oriented))
        kind_name = "IFCFACEOUTERBOUND" if outer_bound else "IFCFACEBOUND"
        return w.emit(f"{kind_name}(#{loop},.T.)")
    bound_ids = [bound(outer, True)] + [bound(h, False) for h in holes]
    w.emit("IFCADVANCEDFACE((%s),#%d,.T.)"
           % (",".join(f"#{b}" for b in bound_ids), surface))
    area_outer = _rect_area(kind, radius, outer)
    area_holes = [_rect_area(kind, radius, h) for h in holes]
    return w.text(), {
        "type": kind, "radius_m": radius, "hole_count": len(holes),
        "area_outer_m2": area_outer, "area_holes_m2": area_holes,
        "area_m2": area_outer - sum(area_holes), "exact": True,
        "area_formula": ("R·Δθ·Δz (externo − furos)" if kind == "cylinder"
                         else "R²·Δθ·(sinφ1−sinφ0) (externo − furos)"),
        "note": "furo retangular em parâmetros; bound arbitrário/seam/"
                "B-spline aparada/casca mista = lacuna"}

def _read_bound(entities, bound_ref, surf_type, center, axis, radius):
    _id, (btype, bargs) = _k7._deref(entities, bound_ref)
    if btype not in ("IFCFACEOUTERBOUND", "IFCFACEBOUND"):
        raise ValueError(f"bound inesperado {btype}")
    _id, (ltype, largs) = _k7._deref(entities, bargs[0])
    if ltype != "IFCEDGELOOP":
        raise ValueError(f"esperava IFCEDGELOOP, veio {ltype}")
    edges = []
    for oriented_ref in largs[0]:
        _id, (otype, oargs) = _k7._deref(entities, oriented_ref)
        if otype != "IFCORIENTEDEDGE":
            raise ValueError(f"esperava IFCORIENTEDEDGE, veio {otype}")
        _id, (etype, eargs) = _k7._deref(entities, oargs[2])
        if etype != "IFCEDGECURVE":
            raise ValueError(f"esperava IFCEDGECURVE, veio {etype}")
        start = _k7._point_of(entities, eargs[0])
        end = _k7._point_of(entities, eargs[1])
        if oargs[3] == ".F.":
            start, end = end, start
        _id, (gtype, gargs) = _k7._deref(entities, eargs[2])
        edge = {"start_m": list(start), "end_m": list(end),
                "geometry": gtype}
        if gtype == "IFCTRIMMEDCURVE":
            _id, (ctype, cargs) = _k7._deref(entities, gargs[0])
            if ctype != "IFCCIRCLE":
                raise ValueError(f"trimmed de {ctype} não suportado")
            c_center, _cz, _cx = _k7._placement_of(entities, cargs[0])
            edge["circle_center_m"] = list(c_center)
            edge["circle_radius_m"] = float(cargs[1])
            edge["param0"] = float(gargs[1][0][1][0])
            edge["param1"] = float(gargs[2][0][1][0])
            edge["trim_sense"] = gargs[3]
        edges.append(edge)
    if len(edges) != 4:
        raise ValueError(f"bound retangular exige 4 arestas, "
                         f"veio {len(edges)}")
    if not all(_norm(_sub(tuple(edges[i]["end_m"]),
                          tuple(edges[(i + 1) % 4]["start_m"]))) < 1e-7
               for i in range(4)):
        raise ValueError("loop do bound não fecha")
    def on_surface(p):
        rel = _sub(p, center)
        if surf_type == "IFCSPHERICALSURFACE":
            return abs(_norm(rel) - radius)
        radial = _sub(rel, _mul(axis, _dot(rel, axis)))
        return abs(_norm(radial) - radius)
    max_dev = max(on_surface(tuple(e[k])) for e in edges
                  for k in ("start_m", "end_m"))
    if max_dev > 1e-6:
        raise ValueError(f"extremidade fora da superfície: {max_dev} m")
    arcs = [e for e in edges if e["geometry"] == "IFCTRIMMEDCURVE"]
    if surf_type == "IFCCYLINDRICALSURFACE":
        lines = [e for e in edges if e["geometry"] == "IFCLINE"]
        if len(arcs) != 2 or len(lines) != 2:
            raise ValueError("cilindro: esperava 2 arcos + 2 geratrizes")
        theta = sorted({round(e["param0"], 9) for e in arcs}
                       | {round(e["param1"], 9) for e in arcs})
        if len(theta) != 2:
            raise ValueError("cilindro: arcos com intervalos θ distintos")
        zs = sorted(_dot(_sub(tuple(e[k]), center), axis)
                    for e in edges for k in ("start_m", "end_m"))
        rect = (theta[0], theta[1], zs[0], zs[-1])
        area = radius * (rect[1] - rect[0]) * (rect[3] - rect[2])
    else:
        if len(arcs) != 4:
            raise ValueError("esfera: esperava 4 arcos")
        lat_arcs = [e for e in arcs
                    if abs(e["circle_radius_m"] - radius) > 1e-9]
        if len(lat_arcs) != 2:
            raise ValueError("esfera: esperava 2 arcos de latitude")
        theta = sorted({round(e["param0"], 9) for e in lat_arcs}
                       | {round(e["param1"], 9) for e in lat_arcs})
        if len(theta) != 2:
            raise ValueError("esfera: latitudes com intervalos θ distintos")
        sins = sorted(_dot(_sub(tuple(e["circle_center_m"]), center),
                           axis) / radius for e in lat_arcs)
        rect = (theta[0], theta[1], math.asin(sins[0]), math.asin(sins[1]))
        area = radius * radius * (rect[1] - rect[0]) * (sins[1] - sins[0])
    return {"bound_type": btype, "rect_params": list(rect),
            "area_m2": area, "max_endpoint_deviation_m": max_dev,
            "edges": edges}

def read_ifc_curved_patch_holes(text):
    """Relê o retalho com furos: 1 bound externo + N internos, loops
    fechados, extremidades sobre a superfície, furos estritamente
    dentro e disjuntos (dos parâmetros do STEP) e área líquida exata
    recomputada — não dos valores de quem escreveu."""
    entities, refs = _k7._parse_entities(text)
    faces = [args for t, args in entities.values()
             if t == "IFCADVANCEDFACE"]
    if len(faces) != 1:
        raise ValueError(f"esperava 1 IFCADVANCEDFACE, veio {len(faces)}")
    bound_refs, surface_ref, _sense = faces[0]
    _id, (surf_type, sargs) = _k7._deref(entities, surface_ref)
    if surf_type not in ("IFCCYLINDRICALSURFACE", "IFCSPHERICALSURFACE"):
        raise ValueError(f"superfície {surf_type} fora do subconjunto")
    center, axis, _ref = _k7._placement_of(entities, sargs[0])
    radius = float(sargs[1])
    if len(bound_refs) < 2:
        raise ValueError("retalho sem furo: fora deste leitor (rodada 7)")
    bounds = [_read_bound(entities, r, surf_type, center, axis, radius)
              for r in bound_refs]
    outers = [b for b in bounds if b["bound_type"] == "IFCFACEOUTERBOUND"]
    holes = [b for b in bounds if b["bound_type"] == "IFCFACEBOUND"]
    if len(outers) != 1 or len(holes) != len(bounds) - 1:
        raise ValueError("esperava 1 bound externo + N internos")
    o = outers[0]["rect_params"]
    for i, h in enumerate(holes):
        r = h["rect_params"]
        if not (o[0] < r[0] and r[1] < o[1] and o[2] < r[2] and r[3] < o[3]):
            raise ValueError(f"furo {i} fora do externo na releitura")
        for j in range(i):
            q = holes[j]["rect_params"]
            if r[0] < q[1] and q[0] < r[1] and r[2] < q[3] and q[2] < r[3]:
                raise ValueError(f"furos {i} e {j} sobrepostos na releitura")
    area = outers[0]["area_m2"] - sum(h["area_m2"] for h in holes)
    if area <= 0:
        raise ValueError("área líquida não positiva na releitura")
    return {"entities": len(entities), "surface_type": surf_type,
            "radius_m": radius, "hole_count": len(holes),
            "area_outer_m2": outers[0]["area_m2"],
            "area_holes_m2": [h["area_m2"] for h in holes],
            "area_m2": area,
            "max_endpoint_deviation_m": max(
                b["max_endpoint_deviation_m"] for b in bounds),
            "bounds": [{k: b[k] for k in
                        ("bound_type", "rect_params", "area_m2")}
                       for b in bounds],
            "dangling_refs": sorted(refs - set(entities)),
            "schema_ifc4": "FILE_SCHEMA(('IFC4'))" in text,
            "note": "retalho curvo com furos revalidado do STEP; bound "
                    "arbitrário/seam/B-spline aparada/casca mista e "
                    "certificação = lacuna"}

# ------------------------------------------------------------- SfM: RANSAC
def _sampson_errors(F, points1, points2):
    errs = []
    for (x, y), (xp, yp) in zip(points1, points2):
        fx = [F[i][0] * x + F[i][1] * y + F[i][2] for i in range(3)]
        ftx = [F[0][j] * xp + F[1][j] * yp + F[2][j] for j in range(3)]
        num = (xp * fx[0] + yp * fx[1] + fx[2]) ** 2
        den = fx[0] ** 2 + fx[1] ** 2 + ftx[0] ** 2 + ftx[1] ** 2
        errs.append(math.sqrt(num / den) if den else float("inf"))
    return errs

def ransac_fundamental(points1, points2, threshold_px=1.0,
                       iterations=300, seed=30):
    """RANSAC determinístico sobre a matriz fundamental de 8 pontos:
    amostras mínimas, inliers por distância de Sampson, refit final em
    todos os inliers. Correspondências são entrada declarada (detecção/
    casamento de feições = lacuna)."""
    p1 = [(float(x), float(y)) for x, y in points1]
    p2 = [(float(x), float(y)) for x, y in points2]
    if len(p1) != len(p2) or len(p1) < 12:
        raise ValueError("RANSAC exige >=12 correspondências de mesmo tamanho")
    if threshold_px <= 0 or iterations < 1:
        raise ValueError("threshold_px > 0 e iterations >= 1")
    rng = random.Random(seed)
    best_inliers, best_F = [], None
    tried = 0
    for _ in range(iterations):
        idx = rng.sample(range(len(p1)), 8)
        try:
            F = _ka.fundamental_matrix([p1[i] for i in idx],
                                       [p2[i] for i in idx])["F"]
        except ValueError:
            continue
        tried += 1
        errs = _sampson_errors(F, p1, p2)
        inliers = [i for i, e in enumerate(errs) if e <= threshold_px]
        if len(inliers) > len(best_inliers):
            best_inliers, best_F = inliers, F
            if len(inliers) == len(p1):
                break
    if len(best_inliers) < 8:
        raise ValueError("RANSAC sem consenso de >=8 inliers no limiar "
                         "declarado (correspondências incompatíveis?)")
    # refit nos inliers e reclassifica uma vez (consenso final)
    for _ in range(2):
        F = _ka.fundamental_matrix([p1[i] for i in best_inliers],
                                   [p2[i] for i in best_inliers])["F"]
        errs = _sampson_errors(F, p1, p2)
        inliers = [i for i, e in enumerate(errs) if e <= threshold_px]
        if len(inliers) < 8:
            break
        if inliers == best_inliers:
            best_F = F
            break
        best_inliers, best_F = inliers, F
    errs = _sampson_errors(best_F, p1, p2)
    inlier_errs = [errs[i] for i in best_inliers]
    return {"F": best_F, "correspondences": len(p1),
            "inlier_indices": best_inliers,
            "outlier_indices": [i for i in range(len(p1))
                                if i not in set(best_inliers)],
            "inlier_ratio": len(best_inliers) / len(p1),
            "threshold_px": threshold_px, "samples_tried": tried,
            "sampson_inlier_mean_px": sum(inlier_errs) / len(inlier_errs),
            "sampson_inlier_max_px": max(inlier_errs),
            "method": "RANSAC 8 pontos + Sampson + refit nos inliers "
                      "(semente determinística)",
            "gap": "detecção/casamento de feições, calibração e cena "
                   "planar degenerada = lacunas declaradas"}

# ------------------------------------------- SfM: bundle adjustment poses+3D
def _rot_exp(omega):
    """Exp de Rodrigues: vetor de rotação -> matriz 3x3."""
    theta = _norm(omega)
    if theta < 1e-14:
        return [[1.0, -omega[2], omega[1]],
                [omega[2], 1.0, -omega[0]],
                [-omega[1], omega[0], 1.0]]
    k = [v / theta for v in omega]
    K = [[0.0, -k[2], k[1]], [k[2], 0.0, -k[0]], [-k[1], k[0], 0.0]]
    K2 = _ka._matmul(K, K)
    s, c = math.sin(theta), math.cos(theta)
    return [[(1.0 if i == j else 0.0) + s * K[i][j] + (1 - c) * K2[i][j]
             for j in range(3)] for i in range(3)]

def _camera_state(spec, nome):
    focal = float(spec["focal_px"]); cx = float(spec.get("cx", 0.0))
    cy = float(spec.get("cy", 0.0))
    if focal <= 0:
        raise ValueError(f"{nome}: focal_px > 0")
    R = spec.get("rotation") or [[1, 0, 0], [0, 1, 0], [0, 0, 1]]
    R = [[float(v) for v in row] for row in R]
    if len(R) != 3 or any(len(r) != 3 for r in R):
        raise ValueError(f"{nome}: rotation 3x3")
    # ortonormalidade conferida (pose declarada tem de ser rotação)
    for i in range(3):
        for j in range(3):
            d = sum(R[i][k] * R[j][k] for k in range(3))
            if abs(d - (1.0 if i == j else 0.0)) > 1e-6:
                raise ValueError(f"{nome}: rotation não ortonormal")
    det = (R[0][0] * (R[1][1] * R[2][2] - R[1][2] * R[2][1])
           - R[0][1] * (R[1][0] * R[2][2] - R[1][2] * R[2][0])
           + R[0][2] * (R[1][0] * R[2][1] - R[1][1] * R[2][0]))
    if abs(det - 1.0) > 1e-6:
        raise ValueError(f"{nome}: rotation com determinante != 1")
    t = [float(v) for v in spec.get("translation", (0, 0, 0))]
    if len(t) != 3:
        raise ValueError(f"{nome}: translation 3D")
    return {"focal_px": focal, "cx": cx, "cy": cy, "R": R, "t": t}

def _center(cam):
    # C = -R^T t
    return [-sum(cam["R"][k][i] * cam["t"][k] for k in range(3))
            for i in range(3)]

def _project_cam(cam, X):
    xc = [sum(cam["R"][i][k] * X[k] for k in range(3)) + cam["t"][i]
          for i in range(3)]
    if xc[2] == 0:
        raise ValueError("ponto no plano da câmera (z=0)")
    return (cam["focal_px"] * xc[0] / xc[2] + cam["cx"],
            cam["focal_px"] * xc[1] / xc[2] + cam["cy"], xc[2])

def bundle_adjustment(cameras, observations, points3d, iterations=30,
                      tape_reference=None, point_prior_sigma_m=None,
                      camera_prior_sigma_m=None, prior_weight_px=1.0):
    """Bundle adjustment de poses (câmeras 2..N) + estrutura por
    Levenberg-Marquardt próprio com Jacobiano numérico esparso por
    observação. Intrínsecos declarados fixos (calibração = lacuna);
    câmera 1 fixa (gauge) e escala ancorada na distância inicial
    entre os centros das câmeras 1 e 2 (reescala a cada passo aceito).
    observations[j][i] = [x,y] px ou None (ponto j na câmera i)."""
    cams = [_camera_state(c, f"cameras[{i}]")
            for i, c in enumerate(cameras)]
    if len(cams) < 2:
        raise ValueError("bundle exige >=2 câmeras")
    pts = [[float(v) for v in X] for X in points3d]
    if not pts or any(len(X) != 3 for X in pts):
        raise ValueError("points3d: lista de pontos 3D não vazia")
    obs = []
    for j, row in enumerate(observations):
        if len(row) != len(cams):
            raise ValueError(f"observations[{j}]: uma entrada por câmera")
        seen = 0
        for i, o in enumerate(row):
            if o is None:
                continue
            seen += 1
            obs.append((i, j, float(o[0]), float(o[1])))
        if seen < 2:
            raise ValueError(f"ponto {j} observado em <2 câmeras")
    if len(obs) != sum(1 for row in observations for o in row if o):
        raise ValueError("observations inconsistentes")
    n_param = 6 * (len(cams) - 1) + 3 * len(pts)
    if n_param > 400:
        raise ValueError(f"recorte: {n_param} parâmetros > 400 "
                         "(escala maior = lacuna declarada)")
    for i, j, _x, _y in obs:
        if _project_cam(cams[i], pts[j])[2] <= 0:
            raise ValueError(f"ponto {j} atrás da câmera {i} na entrada "
                             "(quiralidade recusada)")
    if (point_prior_sigma_m is not None and point_prior_sigma_m <= 0) or \
            (camera_prior_sigma_m is not None
             and camera_prior_sigma_m <= 0) or prior_weight_px <= 0:
        raise ValueError("sigmas de prior e prior_weight_px > 0")
    pts0 = [X[:] for X in pts]
    centers0 = [_center(c) for c in cams]
    c0 = _center(cams[0])
    d_anchor = math.dist(c0, _center(cams[1]))
    if d_anchor == 0:
        raise ValueError("centros das câmeras 1 e 2 coincidentes "
                         "(sem base/escala)")
    def residuals(cams_, pts_):
        out = []
        for i, j, x, y in obs:
            px, py, _z = _project_cam(cams_[i], pts_[j])
            out += [px - x, py - y]
        # priors declarados opcionais (ex.: GNSS/IMU/trena): seguram
        # profundidade fraca contra sobreajuste de ruído
        if point_prior_sigma_m:
            w = prior_weight_px / point_prior_sigma_m
            for X, X0 in zip(pts_, pts0):
                out += [w * (X[k] - X0[k]) for k in range(3)]
        if camera_prior_sigma_m:
            w = prior_weight_px / camera_prior_sigma_m
            for cam, C0 in zip(cams_[1:], centers0[1:]):
                C = _center(cam)
                out += [w * (C[k] - C0[k]) for k in range(3)]
        return out
    n_obs_res = 2 * len(obs)
    def cost(r):
        return sum(v * v for v in r)
    def apply_delta(cams_, pts_, delta):
        new_cams = [dict(c, R=[row[:] for row in c["R"]], t=c["t"][:])
                    for c in cams_]
        new_pts = [X[:] for X in pts_]
        for i in range(1, len(cams_)):
            base = 6 * (i - 1)
            dR = _rot_exp(delta[base:base + 3])
            new_cams[i]["R"] = _ka._matmul(dR, cams_[i]["R"])
            new_cams[i]["t"] = [cams_[i]["t"][k] + delta[base + 3 + k]
                                for k in range(3)]
        off = 6 * (len(cams_) - 1)
        for j in range(len(pts_)):
            for k in range(3):
                new_pts[j][k] += delta[off + 3 * j + k]
        # âncora de escala: restaura |C2-C1| inicial reescalando em C1
        d_now = math.dist(c0, _center(new_cams[1]))
        if d_now > 0 and abs(d_now - d_anchor) > 1e-15:
            s = d_anchor / d_now
            for i in range(1, len(new_cams)):
                C = _center(new_cams[i])
                C = [c0[k] + s * (C[k] - c0[k]) for k in range(3)]
                new_cams[i]["t"] = [-sum(new_cams[i]["R"][r][k] * C[k]
                                         for k in range(3))
                                    for r in range(3)]
            new_pts = [[c0[k] + s * (X[k] - c0[k]) for k in range(3)]
                       for X in new_pts]
        return new_cams, new_pts
    r = residuals(cams, pts)
    rms_before = math.sqrt(cost(r[:n_obs_res]) / n_obs_res)
    lam, accepted, converged = 1e-3, 0, False
    for _step in range(iterations):
        # Jacobiano: cada observação toca só sua câmera e seu ponto
        J = [[0.0] * n_param for _ in r]
        off = 6 * (len(cams) - 1)
        for n, (i, j, x, y) in enumerate(obs):
            cols = []
            if i > 0:
                cols += list(range(6 * (i - 1), 6 * (i - 1) + 6))
            cols += [off + 3 * j + k for k in range(3)]
            for col in cols:
                delta = [0.0] * n_param
                h = 1e-7 if col < off else 1e-7
                delta[col] = h
                cams_p, pts_p = apply_delta(cams, pts, delta)
                px, py, _z = _project_cam(cams_p[i], pts_p[j])
                J[2 * n][col] = (px - x - r[2 * n]) / h
                J[2 * n + 1][col] = (py - y - r[2 * n + 1]) / h
        row_idx = n_obs_res
        if point_prior_sigma_m:
            w = prior_weight_px / point_prior_sigma_m
            for j in range(len(pts)):
                for k in range(3):
                    J[row_idx][off + 3 * j + k] = w
                    row_idx += 1
        if camera_prior_sigma_m:
            w = prior_weight_px / camera_prior_sigma_m
            for i in range(1, len(cams)):
                C = _center(cams[i])
                for col in range(6 * (i - 1), 6 * (i - 1) + 6):
                    delta = [0.0] * n_param; delta[col] = 1e-7
                    cams_p, _pts_p = apply_delta(cams, pts, delta)
                    Cp = _center(cams_p[i])
                    for k in range(3):
                        J[row_idx + k][col] = w * (Cp[k] - C[k]) / 1e-7
                row_idx += 3
        jtj = [[0.0] * n_param for _ in range(n_param)]
        jtr = [0.0] * n_param
        for row, rv in zip(J, r):
            nz = [(c, v) for c, v in enumerate(row) if v != 0.0]
            for c, v in nz:
                jtr[c] += v * rv
                for c2, v2 in nz:
                    jtj[c][c2] += v * v2
        improved = False
        for _try in range(12):
            damped = [row[:] for row in jtj]
            for c in range(n_param):
                damped[c][c] += lam * (jtj[c][c] if jtj[c][c] > 0 else 1.0)
            try:
                delta = _prof._solve(damped, [-v for v in jtr])
            except ValueError:
                lam *= 10
                continue
            try:
                cams_new, pts_new = apply_delta(cams, pts, delta)
                r_new = residuals(cams_new, pts_new)
            except ValueError:
                lam *= 10
                continue
            if cost(r_new) < cost(r):
                rel = (cost(r) - cost(r_new)) / max(cost(r), 1e-300)
                cams, pts, r = cams_new, pts_new, r_new
                lam = max(lam / 3, 1e-12)
                accepted += 1
                improved = True
                if rel < 1e-12:
                    converged = True
                break
            lam *= 10
            if lam > 1e12:
                break
        if converged or not improved:
            break
    rms_after = math.sqrt(cost(r[:n_obs_res]) / n_obs_res)
    scale_info = None
    if tape_reference:
        i, j = int(tape_reference["i"]), int(tape_reference["j"])
        real_m = float(tape_reference["real_m"])
        model = math.dist(pts[i], pts[j])
        if model == 0 or real_m <= 0:
            raise ValueError("referência de trena inválida")
        s = real_m / model
        for cam in cams[1:]:
            C = _center(cam)
            C = [c0[k] + s * (C[k] - c0[k]) for k in range(3)]
            cam["t"] = [-sum(cam["R"][r][k] * C[k] for k in range(3))
                        for r in range(3)]
        pts = [[c0[k] + s * (X[k] - c0[k]) for k in range(3)] for X in pts]
        scale_info = {"scale_m_per_unit": s, "reference_real_m": real_m,
                      "note": "escala da trena declarada aplicada pós-BA; "
                              "erro da referência propaga p/ tudo"}
    front = sum(1 for i, j, _x, _y in obs
                if _project_cam(cams[i], pts[j])[2] > 0)
    return {"cameras": [{"focal_px": c["focal_px"], "cx": c["cx"],
                         "cy": c["cy"], "rotation": c["R"],
                         "translation": c["t"], "center_m": _center(c)}
                        for c in cams],
            "points3d": pts, "observations": len(obs),
            "parameters": n_param,
            "rms_before_px": rms_before, "rms_after_px": rms_after,
            "max_residual_px": max(abs(v) for v in r[:n_obs_res]),
            "priors": {"point_sigma_m": point_prior_sigma_m,
                       "camera_sigma_m": camera_prior_sigma_m,
                       "weight_px": prior_weight_px
                       if (point_prior_sigma_m or camera_prior_sigma_m)
                       else None},
            "steps_accepted": accepted, "converged": converged,
            "in_front": front,
            "scale_anchor_m": d_anchor, "tape_scale": scale_info,
            "method": "Levenberg-Marquardt poses+estrutura, intrínsecos "
                      "fixos declarados, câmera 1 fixa, escala ancorada",
            "gap": "calibração de intrínsecos, detecção/casamento, "
                   "distorção de lente e SfM denso = lacunas"}

# ------------------------------------------ nesting em escala (retângulos)
def _free_rects_split(free, placed):
    """Retângulos máximos livres: corta cada livre que intersecta a peça
    e poda contidos (conceito clássico de empacotamento 2D)."""
    px, py, pw, pd = placed
    out = []
    for (x, y, w, d) in free:
        if px >= x + w or px + pw <= x or py >= y + d or py + pd <= y:
            out.append((x, y, w, d))
            continue
        if px > x:
            out.append((x, y, px - x, d))
        if px + pw < x + w:
            out.append((px + pw, y, x + w - px - pw, d))
        if py > y:
            out.append((x, y, w, py - y))
        if py + pd < y + d:
            out.append((x, py + pd, w, y + d - py - pd))
    pruned = []
    for i, a in enumerate(out):
        if a[2] <= 1e-12 or a[3] <= 1e-12:
            continue
        contained = False
        for j, b in enumerate(out):
            if i != j and a[0] >= b[0] - 1e-12 and a[1] >= b[1] - 1e-12 \
                    and a[0] + a[2] <= b[0] + b[2] + 1e-12 \
                    and a[1] + a[3] <= b[1] + b[3] + 1e-12:
                contained = True
                break
        if not contained and a not in pruned:
            pruned.append(a)
    return pruned

def _nest_once(order, sheet_w, sheet_d, spacing, fit_rule):
    sheets = []  # cada: {"free": [...], "placements": [...]}
    for part in order:
        orientations = [(part["w"], part["d"], False)]
        if part["rotatable"] and part["w"] != part["d"]:
            orientations.append((part["d"], part["w"], True))
        best = None  # (score, sheet_idx, x, y, w, d, rotated)
        for si, sheet in enumerate(sheets):
            for (x, y, fw, fd) in sheet["free"]:
                for (w, d, rot) in orientations:
                    ew, ed = w + spacing, d + spacing
                    if ew <= fw + 1e-12 and ed <= fd + 1e-12:
                        if fit_rule == "area":
                            score = fw * fd - ew * ed
                        elif fit_rule == "short":
                            score = min(fw - ew, fd - ed)
                        else:  # long
                            score = max(fw - ew, fd - ed)
                        cand = (score, si, x, y, w, d, rot)
                        if best is None or cand < best:
                            best = cand
        if best is None:
            sheets.append({"free": [(0.0, 0.0, sheet_w + spacing,
                                     sheet_d + spacing)],
                           "placements": []})
            si = len(sheets) - 1
            for (w, d, rot) in orientations:
                if w + spacing <= sheet_w + spacing + 1e-12 \
                        and d + spacing <= sheet_d + spacing + 1e-12:
                    best = (0.0, si, 0.0, 0.0, w, d, rot)
                    break
            if best is None:
                raise ValueError(f"peça {part['name']} não cabe na chapa")
        _score, si, x, y, w, d, rot = best
        sheets[si]["placements"].append(
            {"name": part["name"], "x": x, "y": y, "w": w, "d": d,
             "rotated": rot})
        sheets[si]["free"] = _free_rects_split(
            sheets[si]["free"], (x, y, w + spacing, d + spacing))
    return sheets

def nesting_escala(parts, sheet_w, sheet_d, spacing=0.0,
                   allow_rotate=True, seed=30):
    """Nesting retangular em escala, múltiplas chapas: retângulos
    máximos livres com estratégias determinísticas (ordenações por
    área/lado/perímetro + embaralhamentos com semente × critérios de
    encaixe), fibra por peça (rotatable=False), folga entre peças,
    validação de não-sobreposição e gap certificado contra o limite
    inferior por área. Ótimo só afirmado se chapas == limite inferior;
    poligonal ótimo em escala segue lacuna."""
    sheet_w, sheet_d, spacing = float(sheet_w), float(sheet_d), float(spacing)
    if sheet_w <= 0 or sheet_d <= 0 or spacing < 0:
        raise ValueError("chapa positiva e spacing >= 0")
    expanded = []
    for p in parts:
        qty = int(p.get("qty", 1))
        if qty < 1:
            raise ValueError(f"qty inválida em {p.get('name')}")
        w, d = float(p["w"]), float(p["d"])
        if w <= 0 or d <= 0:
            raise ValueError(f"peça {p.get('name')} com dimensão <= 0")
        rotatable = bool(allow_rotate and p.get("rotatable", True))
        fits = (w <= sheet_w + 1e-12 and d <= sheet_d + 1e-12) or \
            (rotatable and d <= sheet_w + 1e-12 and w <= sheet_d + 1e-12)
        if not fits:
            raise ValueError(f"peça {p.get('name')} ({w}×{d}) não cabe na "
                             f"chapa {sheet_w}×{sheet_d}"
                             + ("" if rotatable else " sem rotação (fibra)"))
        for k in range(qty):
            expanded.append({"name": f"{p.get('name', 'peca')}#{k + 1}"
                             if qty > 1 else str(p.get("name", "peca")),
                             "w": w, "d": d, "rotatable": rotatable})
    if not expanded:
        raise ValueError("nenhuma peça")
    if len(expanded) > 2000:
        raise ValueError(f"recorte: {len(expanded)} peças > 2000 "
                         "(escala maior = lacuna declarada)")
    orders = [
        sorted(expanded, key=lambda p: (-p["w"] * p["d"], p["name"])),
        sorted(expanded, key=lambda p: (-max(p["w"], p["d"]), p["name"])),
        sorted(expanded, key=lambda p: (-(p["w"] + p["d"]), p["name"])),
        sorted(expanded, key=lambda p: (-min(p["w"], p["d"]), p["name"])),
    ]
    rng = random.Random(seed)
    shuffles = 24 if len(expanded) <= 120 else 8 if len(expanded) <= 400 else 3
    base = orders[0]
    for _ in range(shuffles):
        shuffled = base[:]
        # embaralha em blocos de tamanhos próximos (mantém grandes cedo)
        block = max(4, len(shuffled) // 8)
        for s in range(0, len(shuffled), block):
            chunk = shuffled[s:s + block]
            rng.shuffle(chunk)
            shuffled[s:s + block] = chunk
        orders.append(shuffled)
    best = None
    tried = 0
    for order in orders:
        for fit_rule in ("area", "short", "long"):
            sheets = _nest_once(order, sheet_w, sheet_d, spacing, fit_rule)
            tried += 1
            last_used = 0.0
            if sheets:
                last_used = sum(p["w"] * p["d"]
                                for p in sheets[-1]["placements"])
            key = (len(sheets), -last_used)
            if best is None or key < best[0]:
                best = (key, sheets)
    sheets = best[1]
    # validação independente: dentro da chapa e sem sobreposição c/ folga
    for si, sheet in enumerate(sheets):
        pls = sheet["placements"]
        for p in pls:
            if p["x"] < -1e-9 or p["y"] < -1e-9 \
                    or p["x"] + p["w"] > sheet_w + 1e-9 \
                    or p["y"] + p["d"] > sheet_d + 1e-9:
                raise ValueError(f"validação: peça fora da chapa {si}")
        for i in range(len(pls)):
            for j in range(i + 1, len(pls)):
                a, b = pls[i], pls[j]
                if a["x"] < b["x"] + b["w"] + spacing - 1e-9 \
                        and b["x"] < a["x"] + a["w"] + spacing - 1e-9 \
                        and a["y"] < b["y"] + b["d"] + spacing - 1e-9 \
                        and b["y"] < a["y"] + a["d"] + spacing - 1e-9:
                    raise ValueError(f"validação: sobreposição na chapa {si}")
    parts_area = sum(p["w"] * p["d"] for p in expanded)
    inflated_area = sum((p["w"] + spacing) * (p["d"] + spacing)
                        for p in expanded)
    sheet_area = sheet_w * sheet_d
    lower_bound = max(1, math.ceil(
        inflated_area / ((sheet_w + spacing) * (sheet_d + spacing))
        - 1e-12))
    used = len(sheets)
    return {"sheets_used": used, "parts": len(expanded),
            "sheet_w": sheet_w, "sheet_d": sheet_d, "spacing": spacing,
            "utilization": parts_area / (used * sheet_area),
            "waste_area": used * sheet_area - parts_area,
            "lower_bound_sheets_by_area": lower_bound,
            "gap_sheets_vs_lower_bound": used - lower_bound,
            "gap_pct_vs_lower_bound": (used - lower_bound) / lower_bound,
            "optimal_proven": used == lower_bound,
            "strategies_tried": tried,
            "validation": "sem sobreposição (com folga) e dentro da chapa, "
                          "conferido peça a peça",
            "sheets": [{"placements": s["placements"],
                        "utilization": sum(p["w"] * p["d"]
                                           for p in s["placements"])
                        / sheet_area} for s in sheets],
            "method": "retângulos máximos livres, multi-estratégia "
                      "determinística, gap contra limite inferior por área",
            "gap": "ótimo global e nesting poligonal em escala = lacuna; "
                   "gap certificado é contra limite inferior, não ótimo"}

# ------------------------------------- dano progressivo de laminado (CLT)
def _abd_with_damage(plies, damage, e1, e2, g12, nu12, degradation):
    h = sum(p["thickness_mm"] for p in plies) / 1000.0
    A = [[0.0] * 3 for _ in range(3)]; B = [[0.0] * 3 for _ in range(3)]
    D = [[0.0] * 3 for _ in range(3)]
    z = -h / 2.0
    for p, dmg in zip(plies, damage):
        pe1 = e1 * (degradation["fiber"] if "fiber" in dmg else 1.0)
        pe2 = e2 * (degradation["matrix"] if "matrix" in dmg else 1.0)
        pg = g12 * (degradation["shear"] if "shear" in dmg else 1.0)
        qb = _prof._qbar(p["angle_deg"], pe1, pe2, pg, nu12)
        z1 = z + p["thickness_mm"] / 1000.0
        for i in range(3):
            for j in range(3):
                A[i][j] += qb[i][j] * (z1 - z)
                B[i][j] += 0.5 * qb[i][j] * (z1 * z1 - z * z)
                D[i][j] += (qb[i][j] / 3.0) * (z1 ** 3 - z ** 3)
        z = z1
    return A, B, D, h

def _ply_stresses(plies, damage, e1, e2, g12, nu12, degradation, loads):
    A, B, D, h = _abd_with_damage(plies, damage, e1, e2, g12, nu12,
                                  degradation)
    mat = [A[i] + B[i] for i in range(3)] + [B[i] + D[i] for i in range(3)]
    vec = [loads.get(k, 0.0)
           for k in ("Nx", "Ny", "Nxy", "Mx", "My", "Mxy")]
    sol = _prof._solve(mat, vec)
    eps0, kappa = sol[:3], sol[3:]
    rows, z = [], -h / 2.0
    for p, dmg in zip(plies, damage):
        th = p["thickness_mm"] / 1000.0
        zmid = z + th / 2.0; z += th
        pe1 = e1 * (degradation["fiber"] if "fiber" in dmg else 1.0)
        pe2 = e2 * (degradation["matrix"] if "matrix" in dmg else 1.0)
        pg = g12 * (degradation["shear"] if "shear" in dmg else 1.0)
        qb = _prof._qbar(p["angle_deg"], pe1, pe2, pg, nu12)
        eps = [eps0[i] + zmid * kappa[i] for i in range(3)]
        sx, sy, txy = (sum(qb[i][j] * eps[j] for j in range(3))
                       for i in range(3))
        t = math.radians(p["angle_deg"]); m, n = math.cos(t), math.sin(t)
        rows.append({
            "sigma1_pa": m * m * sx + n * n * sy + 2 * m * n * txy,
            "sigma2_pa": n * n * sx + m * m * sy - 2 * m * n * txy,
            "tau12_pa": -m * n * sx + m * n * sy + (m * m - n * n) * txy})
    a_inv = _prof._invert3(A)
    ex_eff = 1.0 / (h * a_inv[0][0])
    return rows, ex_eff, eps0

def laminate_progressive_damage(plies, e1_pa, e2_pa, g12_pa, nu12,
                                loads, strengths, degradation, source,
                                max_load_factor=100.0,
                                stiffness_collapse_ratio=0.10):
    """Dano progressivo no plano por desconto de camada: direção de
    carga declarada (loads em λ=1), eventos de máxima tensão por modo
    (fibra/matriz/cisalhamento), rigidez degradada pelos fatores
    declarados, redistribuição via ABD a cada evento, do FPF (primeira
    falha) ao colapso de rigidez declarado (LPF). Resistências/fatores sem fonte
    declarada são recusados. Delaminação interlaminar NÃO é calculada
    (lacuna: exige modelo 3D/coesivo + ensaio); veredito é do
    fabricante/RT."""
    if not plies:
        raise ValueError("laminado sem camadas")
    if not source or not str(source).strip():
        raise ValueError("fonte declarada obrigatória p/ resistências e "
                         "fatores de degradação")
    for k in ("xt", "xc", "yt", "yc", "s"):
        if not strengths or not strengths.get(k):
            raise ValueError(f"resistência declarada ausente: {k}")
    degradation = dict(degradation or {})
    for k in ("fiber", "matrix", "shear"):
        v = float(degradation.get(k, 0.1))
        if not 0 < v <= 1:
            raise ValueError(f"degradation.{k} em (0,1], veio {v}")
        degradation[k] = v
    if not 0 < stiffness_collapse_ratio < 1:
        raise ValueError("stiffness_collapse_ratio em (0,1)")
    if not any(loads.get(k) for k in
               ("Nx", "Ny", "Nxy", "Mx", "My", "Mxy")):
        raise ValueError("direção de carga nula")
    damage = [set() for _ in plies]
    events, curve = [], []
    lam_current = 0.0
    _rows, ex0, _eps = _ply_stresses(plies, damage, e1_pa, e2_pa, g12_pa,
                                     nu12, degradation, loads)
    curve.append({"load_factor": 0.0, "Ex_effective_pa": ex0,
                  "damaged_modes": 0})
    ultimate, ultimate_criterion = None, None
    for _guard in range(3 * len(plies) + 2):
        rows, ex_eff, _eps = _ply_stresses(
            plies, damage, e1_pa, e2_pa, g12_pa, nu12, degradation, loads)
        # próximo evento: menor λ que leva um modo íntegro ao limite
        best = None  # (lambda, ply, mode, index_at_lambda1)
        for idx, (row, dmg) in enumerate(zip(rows, damage)):
            checks = []
            if "fiber" not in dmg:
                X = strengths["xt"] if row["sigma1_pa"] >= 0 \
                    else strengths["xc"]
                checks.append(("fiber", abs(row["sigma1_pa"]) / X))
            if "matrix" not in dmg:
                Y = strengths["yt"] if row["sigma2_pa"] >= 0 \
                    else strengths["yc"]
                checks.append(("matrix", abs(row["sigma2_pa"]) / Y))
            if "shear" not in dmg:
                checks.append(("shear",
                               abs(row["tau12_pa"]) / strengths["s"]))
            for mode, index in checks:
                if index > 0:
                    lam_event = 1.0 / index
                    if best is None or lam_event < best[0] - 1e-15:
                        best = (lam_event, idx, mode, index)
        if best is None:
            ultimate, ultimate_criterion = lam_current, \
                "todos os modos degradados"
            break
        lam_event, idx, mode, index = best
        cascade = lam_event <= lam_current + 1e-12 and events
        lam_current = max(lam_current, lam_event)
        if lam_current > max_load_factor:
            raise ValueError(f"fator de carga excedeu o teto declarado "
                             f"{max_load_factor} antes do LPF")
        damage[idx].add(mode)
        _r, ex_after, _e = _ply_stresses(
            plies, damage, e1_pa, e2_pa, g12_pa, nu12, degradation, loads)
        events.append({"load_factor": lam_current, "ply": idx,
                       "angle_deg": plies[idx]["angle_deg"], "mode": mode,
                       "cascade": bool(cascade),
                       "Ex_before_pa": ex_eff, "Ex_after_pa": ex_after})
        curve.append({"load_factor": lam_current,
                      "Ex_effective_pa": ex_after,
                      "damaged_modes": sum(len(d) for d in damage)})
        if ex_after <= stiffness_collapse_ratio * ex0:
            ultimate, ultimate_criterion = lam_current, (
                f"colapso de rigidez: Ex <= {stiffness_collapse_ratio:.0%} "
                "do inicial (critério declarado)")
            break
        if all("fiber" in d for d in damage):
            ultimate, ultimate_criterion = lam_current, \
                "fibra de todas as camadas degradada"
            break
    if ultimate is None:
        raise ValueError("LPF não alcançado (fibra nunca falha na direção "
                         "declarada?)")
    return {"first_ply_failure_factor": events[0]["load_factor"],
            "first_event": events[0],
            "ultimate_factor": ultimate,
            "ultimate_criterion": ultimate_criterion,
            "events": events, "curve": curve,
            "Ex_initial_pa": ex0,
            "Ex_final_pa": curve[-1]["Ex_effective_pa"],
            "stiffness_retained_ratio": curve[-1]["Ex_effective_pa"] / ex0,
            "damage_final": [sorted(d) for d in damage],
            "degradation_declared": degradation, "source": source,
            "method": "ply discount por modo (máxima tensão) + ABD a "
                      "cada evento, direção de carga proporcional",
            "gap": "delaminação/dano interlaminar, fadiga, impacto e "
                   "validação experimental = lacuna; aprovação = "
                   "fabricante/RT/autoridade"}
