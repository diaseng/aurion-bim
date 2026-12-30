"""Rodada 9 (30/12/2026) — aprofundamento clean-room original.

Só conceitos públicos clássicos, implementação própria, só stdlib:
- B-rep aparado geral no recorte paramétrico: bound poligonal
  ARBITRÁRIO (não só retângulo) em (theta,z)/(theta,phi) sobre
  cilindro/esfera, furos poligonais, área EXATA por integral de linha
  (teorema de Green), IFC4 IfcAdvancedFace com IfcPcurve paramétrica
  por aresta e releitura que recomputa área e confere vértices 3D
  sobre a superfície. Seam de volta completa, bound B-spline livre,
  casca mista plano+curvo e tolerância de costura seguem lacuna.
- Classe-A (análise, não modelagem interativa): retalhos de Bézier
  bicúbicos, curvaturas principais via formas fundamentais, energia
  de fairness, continuidade G0/G1/G2 ao longo da aresta comum,
  isófotas amostradas. Sem highlight interativo nem fairing iterativo
  de produção (Alias/CATIA seguem à frente).
- DXF ASCII (formato documentado publicamente): leitura de
  HEADER/ENTITIES (LINE/CIRCLE/ARC/LWPOLYLINE/TEXT/POINT/INSERT),
  comprimentos, área de polilinha fechada, bbox. DWG binário: só
  identificação da assinatura de versão pública (AC10xx) e recusa
  nomeada do parse binário — lacuna declarada, sem engenharia
  reversa de formato proprietário.
- SfM/fotogrametria: calibração de câmera por DLT (correspondências
  3D-2D declaradas) com decomposição RQ própria (K, R, centro, RMS)
  e correção de distorção radial/tangencial de Brown iterativa.
  Detecção/casamento de feições e SfM denso seguem lacuna.
- Nesting poligonal em escala no recorte convexo: peças poligonais
  convexas, rotações declaradas, colocação bottom-left sobre
  candidatos de contato vértice-vértice, validação SAT par a par,
  multi-chapa, gap certificado contra limite inferior por área.
  Poligonal não convexo ótimo industrial segue lacuna.
- Delaminação: critério misto de Benzeggagh-Kenane com G_I/G_II
  declarados ou por derivada de complacência declarada, fonte
  obrigatória, fator crítico e crescimento passo a passo declarado.
  Sem modelo coesivo 3D nem validação experimental — lacuna.
- Clash/CDE/IFC: clash federado com BVH AABB (candidatos por árvore,
  conferido contra força bruta nos testes), folga mínima exata entre
  caixas, issues estilo BCF (GUID determinístico, viewpoint) e
  máquina de estados CDE (WIP/SHARED/PUBLISHED/ARCHIVED, subconjunto
  declarado inspirado em fluxo ISO 19650) com gate de publicação.
Sem código/asset/UI de terceiros. Veredito é do profissional
habilitado/fabricante/autoridade, nunca deste cálculo.
"""
import hashlib, math, re

# ------------------------------------------------------------ utilidades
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
    if len(pts) < 3 or len(set(pts)) != len(pts):
        raise ValueError(f"{nome}: vértice repetido ou degenerado")
    return pts

def _shoelace(pts):
    return 0.5 * sum(pts[i][0] * pts[(i + 1) % len(pts)][1]
                     - pts[(i + 1) % len(pts)][0] * pts[i][1]
                     for i in range(len(pts)))

def _seg_intersect(a, b, c, d):
    def cr(o, p, q):
        return (p[0] - o[0]) * (q[1] - o[1]) - (p[1] - o[1]) * (q[0] - o[0])
    d1, d2, d3, d4 = cr(c, d, a), cr(c, d, b), cr(a, b, c), cr(a, b, d)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) \
        and d1 and d2 and d3 and d4

def _simple(pts, nome):
    n = len(pts)
    for i in range(n):
        for j in range(i + 1, n):
            if abs(i - j) <= 1 or (i == 0 and j == n - 1):
                continue
            if _seg_intersect(pts[i], pts[(i + 1) % n],
                              pts[j], pts[(j + 1) % n]):
                raise ValueError(f"{nome}: bound auto-intersectante")
    if abs(_shoelace(pts)) < 1e-14:
        raise ValueError(f"{nome}: área paramétrica nula")

def _point_in(pts, p):
    inside = False
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        if (y1 > p[1]) != (y2 > p[1]):
            if p[0] < (x2 - x1) * (p[1] - y1) / (y2 - y1) + x1:
                inside = not inside
    return inside

def _polys_disjoint(a, b):
    for i in range(len(a)):
        for j in range(len(b)):
            if _seg_intersect(a[i], a[(i + 1) % len(a)],
                              b[j], b[(j + 1) % len(b)]):
                return False
    return not _point_in(a, b[0]) and not _point_in(b, a[0])

# ------------------------------------- B-rep aparado geral (paramétrico)
def _surf_point(kind, radius, u_deg, v):
    th = math.radians(u_deg)
    if kind == "cylinder":
        return (radius * math.cos(th), radius * math.sin(th), v)
    phi = math.radians(v)
    return (radius * math.cos(phi) * math.cos(th),
            radius * math.cos(phi) * math.sin(th),
            radius * math.sin(phi))

def _param_area(kind, radius, pts):
    """Área exata do bound poligonal paramétrico (Green)."""
    if kind == "cylinder":  # dA = R dtheta dz
        rad = [(math.radians(u), v) for u, v in pts]
        return radius * _shoelace(rad)
    total = 0.0  # dA = R^2 cos(phi) dtheta dphi ; A = -R^2 ∮ sin(phi) dtheta
    n = len(pts)
    for i in range(n):
        th0, ph0 = math.radians(pts[i][0]), math.radians(pts[i][1])
        th1, ph1 = math.radians(pts[(i + 1) % n][0]), \
            math.radians(pts[(i + 1) % n][1])
        dth, dph = th1 - th0, ph1 - ph0
        total += dth * (math.sin(ph0) if abs(dph) < 1e-15
                        else (math.cos(ph0) - math.cos(ph1)) / dph)
    return -radius * radius * total

def _validate_trim(kind, radius, outer, holes):
    if kind not in ("cylinder", "sphere"):
        raise ValueError("type: cylinder ou sphere (recorte declarado)")
    if radius <= 0:
        raise ValueError("radius deve ser > 0")
    if len(holes) > 16:
        raise ValueError("recorte: no máximo 16 furos")
    for nome, pts in [("outer", outer)] + \
            [(f"holes[{i}]", h) for i, h in enumerate(holes)]:
        _simple(pts, nome)
        us = [p[0] for p in pts]
        if max(us) - min(us) >= 360.0:
            raise ValueError(f"{nome}: seam/volta completa fora do recorte")
        if kind == "sphere" and any(abs(p[1]) >= 90.0 for p in pts):
            raise ValueError(f"{nome}: polo esférico fora do recorte")
    if _param_area(kind, radius, outer) <= 0:
        raise ValueError("outer: orientação deve ser CCW em (theta, v)")
    for i, h in enumerate(holes):
        if _param_area(kind, radius, h) >= 0:
            raise ValueError(f"holes[{i}]: orientação oposta (CW) esperada")
        edges_cross = any(
            _seg_intersect(outer[i], outer[(i + 1) % len(outer)],
                           h[j], h[(j + 1) % len(h)])
            for i in range(len(outer)) for j in range(len(h)))
        if not all(_point_in(outer, p) for p in h) or edges_cross:
            raise ValueError(f"holes[{i}]: deve estar estritamente dentro")
        for other in holes[:i]:
            if not _polys_disjoint(h, other):
                raise ValueError("furos sobrepostos ou tocando-se")

def trimmed_face_area(spec):
    kind = spec.get("type"); radius = _f(spec.get("radius"), "radius")
    outer = _poly(spec.get("outer"), "outer")
    holes = [_poly(h, f"holes[{i}]")
             for i, h in enumerate(spec.get("holes") or [])]
    _validate_trim(kind, radius, outer, holes)
    area = _param_area(kind, radius, outer) + sum(
        _param_area(kind, radius, h) for h in holes)
    return {"type": kind, "radius": radius, "area_m2": area,
            "outer_area_m2": _param_area(kind, radius, outer),
            "hole_count": len(holes),
            "bound_vertices": len(outer) + sum(len(h) for h in holes),
            "metodo": "integral de linha exata (Green) em parâmetros",
            "lacuna": "seam, B-spline aparada, casca mista plano+curvo"}

def write_ifc_trimmed_face(project_name, spec):
    rep = trimmed_face_area(spec)
    kind, radius = rep["type"], rep["radius"]
    outer = _poly(spec.get("outer"), "outer")
    holes = [_poly(h, "hole") for h in (spec.get("holes") or [])]
    ents = []
    def add(text):
        ents.append(text); return len(ents)
    def fmt(v):
        return repr(float(v))
    origin = add("IFCCARTESIANPOINT((0.,0.,0.))")
    zdir = add("IFCDIRECTION((0.,0.,1.))")
    xdir = add("IFCDIRECTION((1.,0.,0.))")
    axis = add(f"IFCAXIS2PLACEMENT3D(#{origin},#{zdir},#{xdir})")
    surf_type = "IFCCYLINDRICALSURFACE" if kind == "cylinder" \
        else "IFCSPHERICALSURFACE"
    surf = add(f"{surf_type}(#{axis},{fmt(radius)})")
    def bound(pts, outer_bound):
        edges = []
        n = len(pts)
        for i in range(n):
            p0, p1 = pts[i], pts[(i + 1) % n]
            vrefs = []
            for p in (p0, p1):
                xyz = _surf_point(kind, radius, p[0], p[1])
                cp = add("IFCCARTESIANPOINT((%s,%s,%s))"
                         % tuple(fmt(c) for c in xyz))
                vrefs.append(add(f"IFCVERTEXPOINT(#{cp})"))
            pp = []
            for p in (p0, p1):
                pp.append(add(f"IFCCARTESIANPOINT(({fmt(p[0])},{fmt(p[1])}))"))
            poly = add("IFCPOLYLINE((#%d,#%d))" % tuple(pp))
            pcurve = add(f"IFCPCURVE(#{surf},#{poly})")
            edge = add(f"IFCEDGECURVE(#{vrefs[0]},#{vrefs[1]},"
                       f"#{pcurve},.T.)")
            edges.append(add(f"IFCORIENTEDEDGE(#{edge},.T.)"))
        loop = add("IFCEDGELOOP((%s))"
                   % ",".join(f"#{e}" for e in edges))
        btype = "IFCFACEOUTERBOUND" if outer_bound else "IFCFACEBOUND"
        orient = ".T." if outer_bound else ".F."
        return add(f"{btype}(#{loop},{orient})")
    bounds = [bound(outer, True)] + [bound(h, False) for h in holes]
    face = add("IFCADVANCEDFACE((%s),#%d,.T.)"
               % (",".join(f"#{b}" for b in bounds), surf))
    name = str(project_name or "reversa-rodada9").replace("'", "")
    lines = ["ISO-10303-21;", "HEADER;",
             "FILE_DESCRIPTION(('reversa rodada9 trimmed face'),'2;1');",
             f"FILE_NAME('{name}','2026-12-30T00:00:00',(''),(''),"
             "'reversa','','');",
             "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
    lines += [f"#{i + 1}={e};" for i, e in enumerate(ents)]
    lines += ["ENDSEC;", "END-ISO-10303-21;"]
    rep = dict(rep, face_entity=face)
    return "\n".join(lines) + "\n", rep

def read_ifc_trimmed_face(text):
    if "IFC4" not in text:
        raise ValueError("STEP sem FILE_SCHEMA IFC4")
    raw = {}
    for m in re.finditer(r"#(\d+)=([A-Z0-9]+)\((.*)\);\s*$", text, re.M):
        raw[int(m.group(1))] = (m.group(2), m.group(3))
    refs = lambda s: [int(x) for x in re.findall(r"#(\d+)", s)]
    dangling = sorted({r for _, a in raw.values() for r in refs(a)
                       if r not in raw})
    faces = [i for i, (t, _) in raw.items() if t == "IFCADVANCEDFACE"]
    if len(faces) != 1:
        raise ValueError("esperada exatamente 1 IfcAdvancedFace")
    fargs = raw[faces[0]][1]
    bound_refs = refs(fargs.split("),#")[0])
    surf_ref = refs(fargs)[len(bound_refs)]
    stype, sargs = raw[surf_ref]
    kind = {"IFCCYLINDRICALSURFACE": "cylinder",
            "IFCSPHERICALSURFACE": "sphere"}.get(stype)
    if kind is None:
        raise ValueError(f"superfície fora do recorte: {stype}")
    radius = float(sargs.rsplit(",", 1)[1])
    def point(ref):
        nums = raw[ref][1].strip("()").split(",")
        return tuple(float(x) for x in nums)
    polys, max_dev = [], 0.0
    for bref in bound_refs:
        loop_ref = refs(raw[bref][1])[0]
        pts = []
        for oref in refs(raw[loop_ref][1]):
            eref = refs(raw[oref][1])[0]
            v0, _v1, pcurve = refs(raw[eref][1])[:3]
            poly_ref = refs(raw[pcurve][1])[1]
            p0 = point(refs(raw[poly_ref][1])[0])
            pts.append(p0)
            xyz = point(refs(raw[v0][1])[0])
            expect = _surf_point(kind, radius, p0[0], p0[1])
            max_dev = max(max_dev, math.dist(xyz, expect))
        polys.append(pts)
    outer, holes = polys[0], polys[1:]
    _validate_trim(kind, radius, outer, holes)
    area = _param_area(kind, radius, outer) + sum(
        _param_area(kind, radius, h) for h in holes)
    return {"type": kind, "radius": radius, "area_m2": area,
            "hole_count": len(holes), "dangling_refs": dangling,
            "max_endpoint_deviation_m": max_dev,
            "bound_vertices": sum(len(p) for p in polys)}

# ------------------------------------------------- Classe-A (análise)
def _bezier_patch(net, u, v):
    """Ponto e derivadas 1ª/2ª de retalho de Bézier bicúbico 4x4."""
    def bern(t):
        return [(1 - t) ** 3, 3 * t * (1 - t) ** 2,
                3 * t * t * (1 - t), t ** 3]
    def dbern(t):
        return [-3 * (1 - t) ** 2, 3 * (1 - t) * (1 - 3 * t),
                3 * t * (2 - 3 * t), 3 * t * t]
    def ddbern(t):
        return [6 * (1 - t), -12 + 18 * t, 6 - 18 * t, 6 * t]
    bu, bv = bern(u), bern(v)
    du, dv = dbern(u), dbern(v)
    ddu, ddv = ddbern(u), ddbern(v)
    out = {k: [0.0, 0.0, 0.0] for k in
           ("p", "pu", "pv", "puu", "pvv", "puv")}
    for i in range(4):
        for j in range(4):
            c = net[i][j]
            w = {"p": bu[i] * bv[j], "pu": du[i] * bv[j],
                 "pv": bu[i] * dv[j], "puu": ddu[i] * bv[j],
                 "pvv": bu[i] * ddv[j], "puv": du[i] * dv[j]}
            for k in out:
                for a in range(3):
                    out[k][a] += w[k] * c[a]
    return out

def _dot3(a, b):
    return sum(x * y for x, y in zip(a, b))

def _cross3(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]

def _curvature(d):
    E, F, G = _dot3(d["pu"], d["pu"]), _dot3(d["pu"], d["pv"]), \
        _dot3(d["pv"], d["pv"])
    n = _cross3(d["pu"], d["pv"]); ln = math.sqrt(_dot3(n, n))
    if ln < 1e-14 or E * G - F * F < 1e-18:
        raise ValueError("retalho degenerado (normal nula)")
    n = [x / ln for x in n]
    L, M, N = _dot3(d["puu"], n), _dot3(d["puv"], n), _dot3(d["pvv"], n)
    den = E * G - F * F
    gauss = (L * N - M * M) / den
    mean = (E * N - 2 * F * M + G * L) / (2 * den)
    disc = max(0.0, mean * mean - gauss)
    return {"normal": n, "gaussian": gauss, "mean": mean,
            "k1": mean + math.sqrt(disc), "k2": mean - math.sqrt(disc),
            "area_element": math.sqrt(den)}

def _net(spec, nome):
    if not isinstance(spec, (list, tuple)) or len(spec) != 4 or \
            any(len(r) != 4 for r in spec):
        raise ValueError(f"{nome}: rede de controle 4x4 esperada")
    return [[[ _f(c, nome) for c in p] for p in row] for row in spec]

def classe_a_analysis(patch_a, patch_b=None, samples=9,
                      light_dir=(0.3, 0.4, 1.0)):
    a = _net(patch_a, "patch_a")
    if samples < 3 or samples > 65:
        raise ValueError("samples entre 3 e 65")
    grid, energy, area = [], 0.0, 0.0
    for i in range(samples):
        for j in range(samples):
            u, v = i / (samples - 1), j / (samples - 1)
            c = _curvature(_bezier_patch(a, u, v))
            w = (0.5 if i in (0, samples - 1) else 1.0) * \
                (0.5 if j in (0, samples - 1) else 1.0) / (samples - 1) ** 2
            energy += w * (c["k1"] ** 2 + c["k2"] ** 2) \
                * c["area_element"]
            area += w * c["area_element"]
            if i % max(1, samples // 4) == 0 and \
                    j % max(1, samples // 4) == 0:
                grid.append({"u": u, "v": v, "k1": c["k1"],
                             "k2": c["k2"], "gaussian": c["gaussian"]})
    light = [float(x) for x in light_dir]
    ll = math.sqrt(_dot3(light, light))
    if ll < 1e-12:
        raise ValueError("light_dir nulo")
    light = [x / ll for x in light]
    iso = []
    for j in range(samples):
        v = j / (samples - 1); row = []
        for i in range(samples):
            u = i / (samples - 1)
            n = _curvature(_bezier_patch(a, u, v))["normal"]
            row.append(round(_dot3(n, light), 6))
        iso.append(row)
    rep = {"area_m2": area, "fairness_energy": energy,
           "max_abs_k": max(max(abs(g["k1"]), abs(g["k2"]))
                            for g in grid),
           "curvature_samples": grid, "isophote_ndotl": iso,
           "lacuna": "análise apenas; sem fairing interativo/highlight "
                     "de produção (Classe-A completa segue lacuna)"}
    if patch_b is not None:
        b = _net(patch_b, "patch_b")
        g0 = g1 = g2 = 0.0
        for j in range(samples):
            v = j / (samples - 1)
            da, db = _bezier_patch(a, 1.0, v), _bezier_patch(b, 0.0, v)
            g0 = max(g0, math.dist(da["p"], db["p"]))
            ca, cb = _curvature(da), _curvature(db)
            cosang = max(-1.0, min(1.0, _dot3(ca["normal"],
                                              cb["normal"])))
            g1 = max(g1, math.degrees(math.acos(cosang)))
            # curvatura normal na direção u: L/E de cada lado
            ka = _dot3(da["puu"], ca["normal"]) / _dot3(da["pu"], da["pu"])
            kb = _dot3(db["puu"], cb["normal"]) / _dot3(db["pu"], db["pu"])
            g2 = max(g2, abs(ka - kb))
        rep["continuity"] = {
            "g0_gap_m": g0, "g1_normal_angle_deg": g1,
            "g2_normal_curvature_jump": g2,
            "g0_ok": g0 < 1e-9, "g1_ok": g1 < 0.1,
            "g2_ok": g2 < 1e-6,
            "criterio": "limiares declarados: G0<1e-9 m, G1<0,1°, "
                        "G2 salto<1e-6 1/m"}
    return rep

# ------------------------------------------- DXF ASCII / DWG assinatura
_DWG_VERSIONS = {"AC1006": "R10", "AC1009": "R11/R12",
                 "AC1012": "R13", "AC1014": "R14", "AC1015": "2000",
                 "AC1018": "2004", "AC1021": "2007", "AC1024": "2010",
                 "AC1027": "2013", "AC1032": "2018"}

def dwg_signature(header):
    """Identifica versão pela assinatura pública; NÃO parseia binário."""
    if isinstance(header, str) and re.fullmatch(r"[0-9a-fA-F ]+", header) \
            and len(header.replace(" ", "")) >= 12:
        raw = bytes.fromhex(header.replace(" ", ""))
        sig = raw[:6].decode("ascii", "replace")
    else:
        sig = str(header)[:6]
    return {"signature": sig,
            "version": _DWG_VERSIONS.get(sig, "desconhecida"),
            "binary_parse": False,
            "lacuna": "DWG binário proprietário não parseado (decisão); "
                      "use DXF ASCII documentado ou IFC"}

def dxf_read(text):
    lines = [ln.strip() for ln in str(text).splitlines()]
    if len(lines) % 2:
        lines.append("")
    pairs = [(lines[i], lines[i + 1]) for i in range(0, len(lines), 2)]
    if not any(v == "SECTION" for _, v in pairs):
        raise ValueError("DXF ASCII sem SECTION (binário fora do recorte)")
    version, section, entities, cur = None, None, [], None
    def flush():
        nonlocal cur
        if cur is not None:
            entities.append(cur); cur = None
    i = 0
    while i < len(pairs):
        code, val = pairs[i]
        if code == "0" and val == "SECTION" and i + 1 < len(pairs):
            section = pairs[i + 1][1]; i += 2; continue
        if code == "0" and val == "ENDSEC":
            flush(); section = None; i += 1; continue
        if section == "HEADER" and code == "9" and val == "$ACADVER" \
                and i + 1 < len(pairs):
            version = pairs[i + 1][1]; i += 2; continue
        if section == "ENTITIES" and code == "0":
            flush(); cur = {"type": val, "codes": []}; i += 1; continue
        if cur is not None and section == "ENTITIES":
            cur["codes"].append((code, val))
        i += 1
    flush()
    counts, total_len, bbox, closed_area, texts = {}, 0.0, None, 0.0, []
    def grow(x, y):
        nonlocal bbox
        bbox = [x, y, x, y] if bbox is None else [
            min(bbox[0], x), min(bbox[1], y),
            max(bbox[2], x), max(bbox[3], y)]
    def vals(ent, code):
        return [float(v) for c, v in ent["codes"] if c == code]
    for ent in entities:
        t = ent["type"]; counts[t] = counts.get(t, 0) + 1
        try:
            if t == "LINE":
                x1, y1 = vals(ent, "10")[0], vals(ent, "20")[0]
                x2, y2 = vals(ent, "11")[0], vals(ent, "21")[0]
                total_len += math.hypot(x2 - x1, y2 - y1)
                grow(x1, y1); grow(x2, y2)
            elif t in ("CIRCLE", "ARC"):
                cx, cy, r = vals(ent, "10")[0], vals(ent, "20")[0], \
                    vals(ent, "40")[0]
                if t == "CIRCLE":
                    total_len += 2 * math.pi * r
                    grow(cx - r, cy - r); grow(cx + r, cy + r)
                else:
                    a0, a1 = vals(ent, "50")[0], vals(ent, "51")[0]
                    sweep = math.radians((a1 - a0) % 360.0)
                    total_len += r * sweep
                    grow(cx, cy)
            elif t == "LWPOLYLINE":
                xs, ys = vals(ent, "10"), vals(ent, "20")
                pts = list(zip(xs, ys))
                closed = any(c == "70" and int(float(v)) & 1
                             for c, v in ent["codes"])
                for p in pts:
                    grow(*p)
                seq = pts + ([pts[0]] if closed and pts else [])
                total_len += sum(math.dist(seq[k], seq[k + 1])
                                 for k in range(len(seq) - 1))
                if closed and len(pts) >= 3:
                    closed_area += abs(_shoelace(pts))
            elif t in ("TEXT", "MTEXT"):
                texts += [v for c, v in ent["codes"] if c == "1"]
            elif t == "POINT":
                grow(vals(ent, "10")[0], vals(ent, "20")[0])
        except (IndexError, ValueError) as exc:
            raise ValueError(f"entidade {t} malformada: {exc}")
    return {"acadver": version, "entity_counts": counts,
            "entity_total": len(entities), "total_length": total_len,
            "closed_polyline_area": closed_area, "bbox": bbox,
            "texts": texts,
            "lacuna": "bulge/spline/hatch/blocos internos não expandidos; "
                      "DWG binário fora (só assinatura)"}

# --------------------------------------- SfM: calibração DLT + distorção
def _solve_linear(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(M[r][col]))
        if abs(M[piv][col]) < 1e-14:
            raise ValueError("sistema singular (geometria degenerada)")
        M[col], M[piv] = M[piv], M[col]
        for r in range(n):
            if r != col:
                f = M[r][col] / M[col][col]
                M[r] = [x - f * y for x, y in zip(M[r], M[col])]
    return [M[i][n] / M[i][i] for i in range(n)]

def _inv3(M):
    a, b, c = M[0]; d, e, f = M[1]; g, h, i = M[2]
    det = a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)
    if abs(det) < 1e-18:
        raise ValueError("matriz 3x3 singular")
    return [[(e * i - f * h) / det, (c * h - b * i) / det,
             (b * f - c * e) / det],
            [(f * g - d * i) / det, (a * i - c * g) / det,
             (c * d - a * f) / det],
            [(d * h - e * g) / det, (b * g - a * h) / det,
             (a * e - b * d) / det]]

def _matvec(M, v):
    return [sum(M[i][j] * v[j] for j in range(len(v)))
            for i in range(len(M))]

def _smallest_eigenvector(A):
    """Iteração inversa com shift declarado (AtA semidefinida)."""
    n = len(A)
    shift = max(1e-14, sum(abs(A[i][i]) for i in range(n)) * 1e-13)
    M = [[A[i][j] + (shift if i == j else 0.0) for j in range(n)]
         for i in range(n)]
    x = [1.0 / math.sqrt(n)] * n
    for _ in range(200):
        y = _solve_linear([row[:] for row in M], x[:])
        norm = math.sqrt(sum(v * v for v in y))
        if norm < 1e-300:
            raise ValueError("iteração inversa degenerada")
        y = [v / norm for v in y]
        if sum(a * b for a, b in zip(x, y)) < 0:
            y = [-v for v in y]
        if max(abs(a - b) for a, b in zip(x, y)) < 1e-13:
            x = y; break
        x = y
    return x

def camera_calibration_dlt(points3d, points2d):
    if len(points3d) != len(points2d) or len(points3d) < 6:
        raise ValueError("calibração DLT: >=6 correspondências 3D-2D")
    if len(points3d) > 500:
        raise ValueError("recorte: no máximo 500 correspondências")
    rows = []
    for X, uv in zip(points3d, points2d):
        x, y, z = (_f(X[0], "X"), _f(X[1], "X"), _f(X[2], "X"))
        u, v = _f(uv[0], "uv"), _f(uv[1], "uv")
        rows.append([0, 0, 0, 0, -x, -y, -z, -1,
                     v * x, v * y, v * z, v])
        rows.append([x, y, z, 1, 0, 0, 0, 0,
                     -u * x, -u * y, -u * z, -u])
    AtA = [[sum(r[i] * r[j] for r in rows) for j in range(12)]
           for i in range(12)]
    p = _smallest_eigenvector(AtA)
    P = [p[0:4], p[4:8], p[8:12]]
    if P[2][2] < 0:
        P = [[-x for x in row] for row in P]
    M = [row[:3] for row in P]
    # RQ por Gram-Schmidt nas linhas de M, de baixo p/ cima: M = K R
    K = [[0.0] * 3 for _ in range(3)]
    Rmat = [[0.0] * 3 for _ in range(3)]
    for i in (2, 1, 0):
        vec = M[i][:]
        for j in range(i + 1, 3):
            K[i][j] = _dot3(M[i], Rmat[j])
            vec = [vec[t] - K[i][j] * Rmat[j][t] for t in range(3)]
        K[i][i] = math.sqrt(_dot3(vec, vec))
        if K[i][i] < 1e-14:
            raise ValueError("decomposição RQ degenerada")
        Rmat[i] = [x / K[i][i] for x in vec]
    scale = K[2][2]
    K = [[x / scale for x in row] for row in K]
    center = [-x for x in _matvec(_inv3(M), [P[0][3], P[1][3], P[2][3]])]
    errs = []
    for X, uv in zip(points3d, points2d):
        w = _matvec(P, [X[0], X[1], X[2], 1.0])
        errs.append(math.hypot(w[0] / w[2] - uv[0], w[1] / w[2] - uv[1]))
    return {"K": K, "focal_px": [K[0][0], K[1][1]],
            "principal_point": [K[0][2], K[1][2]],
            "rotation": Rmat, "center": center, "P": P,
            "rms_px": math.sqrt(sum(e * e for e in errs) / len(errs)),
            "max_err_px": max(errs), "correspondences": len(points3d),
            "lacuna": "DLT homogêneo sem normalização de Hartley nem "
                      "distorção conjunta; feições/casamento fora"}

def undistort_points(points, focal, principal, k1=0.0, k2=0.0,
                     p1=0.0, p2=0.0, iterations=20):
    fx, fy = _f(focal[0], "focal"), _f(focal[1], "focal")
    cx, cy = _f(principal[0], "principal"), _f(principal[1], "principal")
    if fx == 0 or fy == 0:
        raise ValueError("focal nula")
    out = []
    for uv in points:
        xd, yd = (uv[0] - cx) / fx, (uv[1] - cy) / fy
        x, y = xd, yd
        for _ in range(iterations):
            r2 = x * x + y * y
            radial = 1 + k1 * r2 + k2 * r2 * r2
            if abs(radial) < 1e-12:
                raise ValueError("distorção radial singular")
            dx = 2 * p1 * x * y + p2 * (r2 + 2 * x * x)
            dy = p1 * (r2 + 2 * y * y) + 2 * p2 * x * y
            x, y = (xd - dx) / radial, (yd - dy) / radial
        out.append([fx * x + cx, fy * y + cy])
    return {"undistorted": out,
            "modelo": "Brown radial k1/k2 + tangencial p1/p2, inverso "
                      "iterativo declarado"}

# ------------------------------ nesting poligonal convexo em escala
def _convex(pts, nome):
    signs = set()
    n = len(pts)
    for i in range(n):
        a, b, c = pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
        cr = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])
        if abs(cr) > 1e-12:
            signs.add(cr > 0)
    if len(signs) != 1:
        raise ValueError(f"{nome}: recorte convexo estrito declarado")
    return pts if _shoelace(pts) > 0 else pts[::-1]

def _offset_convex(pts, d):
    if d == 0:
        return pts
    n = len(pts); lines = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        ex, ey = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(ex, ey)
        nx, ny = ey / ln, -ex / ln  # normal externa (CCW)
        lines.append((nx, ny, nx * a[0] + ny * a[1] + d))
    out = []
    for i in range(n):
        n1, n2 = lines[i - 1], lines[i]
        det = n1[0] * n2[1] - n2[0] * n1[1]
        out.append(((n1[2] * n2[1] - n2[2] * n1[1]) / det,
                    (n1[0] * n2[2] - n2[0] * n1[2]) / det))
    return out

def _sat_overlap(a, b):
    for pts in (a, b):
        n = len(pts)
        for i in range(n):
            ex = pts[(i + 1) % n][0] - pts[i][0]
            ey = pts[(i + 1) % n][1] - pts[i][1]
            ax, ay = -ey, ex
            pa = [ax * x + ay * y for x, y in a]
            pb = [ax * x + ay * y for x, y in b]
            if max(pa) <= min(pb) + 1e-10 or max(pb) <= min(pa) + 1e-10:
                return False
    return True

def nesting_poligonal(parts, sheet_w, sheet_d, spacing=0.0):
    sheet_w, sheet_d = _f(sheet_w, "sheet_w"), _f(sheet_d, "sheet_d")
    spacing = _f(spacing, "spacing")
    if sheet_w <= 0 or sheet_d <= 0 or spacing < 0:
        raise ValueError("chapa/folga inválidas")
    items = []
    for spec in parts:
        poly = _convex(_poly(spec.get("polygon"),
                              spec.get("name", "peça")), "peça")
        qty = int(spec.get("qty", 1))
        angles = spec.get("allowed_angles_deg") or [0]
        if qty < 1 or len(items) + qty > 400:
            raise ValueError("recorte: 1..400 peças no total")
        for _ in range(qty):
            items.append({"name": spec.get("name", "peça"),
                          "polygon": poly, "angles": angles,
                          "area": abs(_shoelace(poly))})
    def rotated(poly, deg):
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        pts = [(c * x - s * y, s * x + c * y) for x, y in poly]
        mx = min(p[0] for p in pts); my = min(p[1] for p in pts)
        return [(x - mx, y - my) for x, y in pts]
    def attempt(order):
        sheets = []
        for item in order:
            placed = False
            variants = []
            for ang in item["angles"]:
                base = rotated(item["polygon"], float(ang))
                variants.append((ang, _offset_convex(base, spacing / 2)))
            for si, sheet in enumerate(sheets + [None]):
                existing = sheet or []
                cands = {(0.0, 0.0)}
                for _, var in variants:
                    cands.add((round(-min(q[0] for q in var), 9),
                               round(-min(q[1] for q in var), 9)))
                for placed_poly, _ in existing:
                    for vx, vy in placed_poly:
                        for _, var in variants:
                            for px, py in var:
                                cands.add((round(vx - px, 9),
                                           round(vy - py, 9)))
                best = None
                for ang, var in variants:
                    for cx, cy in cands:
                        moved = [(x + cx, y + cy) for x, y in var]
                        if any(x < -1e-9 or y < -1e-9 or
                               x > sheet_w + 1e-9 or y > sheet_d + 1e-9
                               for x, y in moved):
                            continue
                        if any(_sat_overlap(moved, pp)
                               for pp, _ in existing):
                            continue
                        key = (round(cy, 9), round(cx, 9))
                        if best is None or key < best[0]:
                            best = (key, moved, ang, cx, cy)
                if best is not None:
                    if sheet is None:
                        sheets.append([])
                        sheet = sheets[-1]
                    sheet.append((best[1], {"name": item["name"],
                                            "sheet": si, "angle_deg":
                                            best[2], "x": best[3],
                                            "y": best[4]}))
                    placed = True
                    break
            if not placed:
                raise ValueError(f"peça {item['name']} não cabe na chapa")
        return sheets
    orders = [sorted(items, key=lambda i: -i["area"]),
              items[:],
              sorted(items, key=lambda i: -max(
                  p[0] for p in i["polygon"]) )]
    results = [attempt(o) for o in orders]
    sheets = min(results, key=len)
    placements = [meta for sheet in sheets for _, meta in sheet]
    total_area = sum(i["area"] for i in items)
    lower = math.ceil(total_area / (sheet_w * sheet_d) - 1e-12)
    # validação independente par a par
    for sheet in sheets:
        for i in range(len(sheet)):
            for j in range(i + 1, len(sheet)):
                if _sat_overlap(sheet[i][0], sheet[j][0]):
                    raise ValueError("validação: sobreposição detectada")
    return {"sheets": len(sheets), "lower_bound_sheets": lower,
            "gap_sheets": len(sheets) - lower,
            "optimal_proved": len(sheets) == lower,
            "utilization": total_area / (len(sheets) * sheet_w * sheet_d),
            "parts": len(items), "placements": placements,
            "lacuna": "convexo + bottom-left por candidatos; ótimo "
                      "poligonal industrial/NFP completo segue lacuna"}

# ------------------------------------------ delaminação (B-K declarado)
def delamination_bk(g_i=None, g_ii=None, g_ic=None, g_iic=None,
                    eta=None, source=None, load_n=None, width_m=None,
                    compliance_poly=None, crack_m=None, steps=10,
                    crack_step_m=0.001):
    if not source or not str(source).strip():
        raise ValueError("source obrigatória (parâmetros declarados)")
    for nome, v in (("g_ic", g_ic), ("g_iic", g_iic), ("eta", eta)):
        if v is None or _f(v, nome) <= 0:
            raise ValueError(f"{nome} > 0 declarado esperado")
    if compliance_poly is not None:
        if load_n is None or width_m is None or crack_m is None:
            raise ValueError("complacência exige load_n/width_m/crack_m")
        coeffs = [_f(c, "compliance_poly") for c in compliance_poly]
        def g_of_a(a):
            dC = sum(k * coeffs[k] * a ** (k - 1)
                     for k in range(1, len(coeffs)))
            return load_n ** 2 / (2 * width_m) * dC
        g_total0 = g_of_a(float(crack_m))
        if g_i is None and g_ii is None:
            g_i, g_ii = g_total0, 0.0
    if g_i is None or g_ii is None:
        raise ValueError("declare g_i/g_ii ou compliance_poly")
    g_i, g_ii = _f(g_i, "g_i"), _f(g_ii, "g_ii")
    if g_i < 0 or g_ii < 0 or g_i + g_ii <= 0:
        raise ValueError("G_I/G_II >= 0 e soma > 0")
    mix = g_ii / (g_i + g_ii)
    g_c = g_ic + (g_iic - g_ic) * mix ** eta
    crit = math.sqrt(g_c / (g_i + g_ii))
    curve = []
    if compliance_poly is not None:
        a = float(crack_m)
        for s in range(int(steps) + 1):
            g = g_of_a(a)
            curve.append({"crack_m": a, "g_total": g,
                          "g_c": g_c, "grows": g >= g_c})
            if g < g_c:
                break
            a += float(crack_step_m)
    return {"mode_mixity": mix, "g_c_bk": g_c, "g_total": g_i + g_ii,
            "critical_load_factor": crit,
            "grows_at_declared_load": (g_i + g_ii) >= g_c,
            "growth_curve": curve, "source": source,
            "criterio": "Benzeggagh-Kenane declarado; G por complacência "
                        "G=P²/(2b)·dC/da quando declarada",
            "lacuna": "sem coesivo 3D/fadiga/impacto nem validação "
                      "experimental; veredito do fabricante/autoridade"}

# --------------------------------- clash BVH + issues BCF + CDE gate
def _aabb_gap(a, b):
    """Folga euclidiana exata entre AABBs (0 se sobrepõem)."""
    d = []
    for i in range(3):
        d.append(max(0.0, max(a[i], b[i]) - min(a[i + 3], b[i + 3])))
    return math.sqrt(sum(x * x for x in d))

def _aabb_overlap_vol(a, b):
    vol = 1.0
    for i in range(3):
        vol *= max(0.0, min(a[i + 3], b[i + 3]) - max(a[i], b[i]))
    return vol

class _BVH:
    def __init__(self, items):
        self.items = items
        xs = [e["bbox"] for e in items]
        self.box = [min(b[i] for b in xs) for i in range(3)] + \
                   [max(b[i + 3] for b in xs) for i in range(3)]
        self.left = self.right = None
        if len(items) > 4:
            cents = [[(e["bbox"][i] + e["bbox"][i + 3]) / 2
                      for i in range(3)] for e in items]
            axis = max(range(3), key=lambda i:
                       max(c[i] for c in cents) - min(c[i] for c in cents))
            order = sorted(range(len(items)), key=lambda k: cents[k][axis])
            half = len(items) // 2
            self.left = _BVH([items[k] for k in order[:half]])
            self.right = _BVH([items[k] for k in order[half:]])
            self.items = []

def _bvh_pairs(node_a, node_b, clearance, out, counter):
    counter[0] += 1
    if _aabb_gap(node_a.box, node_b.box) > clearance:
        return
    if node_a is node_b:
        if node_a.left is None:
            items = node_a.items
            for i in range(len(items)):
                for j in range(i + 1, len(items)):
                    out.append((items[i], items[j]))
        else:
            _bvh_pairs(node_a.left, node_a.left, clearance, out, counter)
            _bvh_pairs(node_a.right, node_a.right, clearance, out, counter)
            _bvh_pairs(node_a.left, node_a.right, clearance, out, counter)
        return
    if node_a.left is None and node_b.left is None:
        for a in node_a.items:
            for b in node_b.items:
                out.append((a, b))
    elif node_a.left is not None and (node_b.left is None or
            _aabb_overlap_vol(node_a.box, node_a.box) >=
            _aabb_overlap_vol(node_b.box, node_b.box)):
        _bvh_pairs(node_a.left, node_b, clearance, out, counter)
        _bvh_pairs(node_a.right, node_b, clearance, out, counter)
    else:
        _bvh_pairs(node_a, node_b.left, clearance, out, counter)
        _bvh_pairs(node_a, node_b.right, clearance, out, counter)

_CDE_TRANSITIONS = {
    "WIP": {"SHARED", "ARCHIVED"},
    "SHARED": {"WIP", "PUBLISHED", "ARCHIVED"},
    "PUBLISHED": {"ARCHIVED", "SHARED"},
    "ARCHIVED": set(),
}

def clash_bvh_cde(elements, min_clearance=0.0, cde_sequence=None,
                  publish_requires_zero_clash=True):
    if not elements or len(elements) > 5000:
        raise ValueError("elements: 1..5000 esperado")
    clearance = _f(min_clearance, "min_clearance")
    if clearance < 0:
        raise ValueError("min_clearance >= 0")
    items, seen = [], set()
    for e in elements:
        eid = str(e.get("id") or "")
        if not eid or eid in seen:
            raise ValueError("id de elemento ausente/duplicado")
        seen.add(eid)
        box = [_f(v, "bbox") for v in e.get("bbox") or []]
        if len(box) != 6 or any(box[i] > box[i + 3] for i in range(3)):
            raise ValueError(f"bbox inválida: {eid}")
        items.append({"id": eid, "bbox": box,
                      "discipline": e.get("discipline")})
    root = _BVH(items)
    pairs, counter = [], [0]
    _bvh_pairs(root, root, clearance, pairs, counter)
    clashes = []
    for a, b in pairs:
        gap = _aabb_gap(a["bbox"], b["bbox"])
        vol = _aabb_overlap_vol(a["bbox"], b["bbox"])
        if vol > 0 or gap < clearance:
            key = "|".join(sorted([a["id"], b["id"]]))
            guid = hashlib.sha1(key.encode()).hexdigest()[:22]
            center = [(max(a["bbox"][i], b["bbox"][i]) +
                       min(a["bbox"][i + 3], b["bbox"][i + 3])) / 2
                      if vol > 0 else
                      (a["bbox"][i] + a["bbox"][i + 3] +
                       b["bbox"][i] + b["bbox"][i + 3]) / 4
                      for i in range(3)]
            clashes.append({
                "a": a["id"], "b": b["id"],
                "kind": "overlap" if vol > 0 else "clearance",
                "overlap_volume_m3": vol, "gap_m": gap,
                "issue": {"guid": guid, "title": f"Clash {key}",
                          "status": "Open",
                          "viewpoint": {"camera": [center[0] + 5,
                                                   center[1] - 5,
                                                   center[2] + 3],
                                        "target": center}}})
    clashes.sort(key=lambda c: (c["a"], c["b"]))
    cde = None
    if cde_sequence:
        seq = [str(s).upper() for s in cde_sequence]
        for s in seq:
            if s not in _CDE_TRANSITIONS:
                raise ValueError(f"estado CDE desconhecido: {s}")
        invalid = [f"{seq[i]}->{seq[i + 1]}" for i in range(len(seq) - 1)
                   if seq[i + 1] not in _CDE_TRANSITIONS[seq[i]]]
        gate_blocked = bool(publish_requires_zero_clash and clashes
                            and "PUBLISHED" in seq)
        cde = {"sequence": seq, "invalid_transitions": invalid,
               "valid": not invalid and not gate_blocked,
               "publish_gate_blocked_by_clash": gate_blocked,
               "modelo": "subconjunto declarado WIP/SHARED/PUBLISHED/"
                         "ARCHIVED; não é certificação ISO 19650"}
    return {"elements": len(items), "candidate_pairs": len(pairs),
            "bvh_node_visits": counter[0],
            "brute_force_pairs": len(items) * (len(items) - 1) // 2,
            "clashes": clashes, "clash_count": len(clashes), "cde": cde,
            "lacuna": "AABB federado; clash sólido exato segue nas "
                      "rodadas anteriores, BCF completo (zip/XML) fora"}
