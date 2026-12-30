"""Kernel rodada 14 (continuação 15, 30/12/2026) — clean-room original.

Aprofunda os gaps nomeados da rodada 13 sem copiar código/assets/UI de
terceiros, só conceitos públicos clássicos: entidades DXF avançadas
(ARC/ELLIPSE/SPLINE/HATCH/MINSERT/ATTRIB), parametrização harmônica UV
(aproximação conforme) p/ atlas MVS, gate de licença/proveniência de
catálogo (recusa sem licença, nunca inventa conteúdo licenciado),
clash certificado por intervalos de incerteza, interseção
superfície-plano NURBS (marching squares + Newton), Classe-A
renderizada em SVG (painter + Lambert + zebra), nesting industrial com
defeitos de chapa/grão/kerf multi-chapa e confiabilidade Weibull com
censura (harness declarado). Só stdlib. Parcial declarado nunca é
paridade: cada função nomeia o limite e quem segue à frente.
"""
import hashlib, json, math, random, re
from . import kernel_rodada11 as k11, kernel_rodada13 as k13


def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: finito esperado")
    return v


# --------------------------------------- DXF: entidades avançadas
def _arc_bbox(cx, cy, r, a0, a1):
    pts = [(cx + r * math.cos(a), cy + r * math.sin(a))
           for a in (a0, a1)]
    sweep = (a1 - a0) % (2 * math.pi) or 2 * math.pi
    for k in range(4):
        card = k * math.pi / 2
        if (card - a0) % (2 * math.pi) <= sweep:
            pts.append((cx + r * math.cos(card),
                        cy + r * math.sin(card)))
    return [min(p[0] for p in pts), min(p[1] for p in pts),
            max(p[0] for p in pts), max(p[1] for p in pts)], sweep


def dxf_advanced_entities(text):
    """ARC (comprimento/bbox exatos), ELLIPSE (área exata, perímetro
    Ramanujan II no fechado / Simpson declarado no parcial), SPLINE
    B-spline avaliada (de Boor via base), HATCH (área do contorno
    declarado por shoelace), MINSERT (grade de instâncias expandindo
    LINE/CIRCLE do bloco) e ATTRIB (tag/valor). DWG binário segue
    recusado por decisão clean-room."""
    pairs = k13._dxf_pairs(text)
    blocks, entities = k13._dxf_entities(pairs)
    section, name = None, None
    for i, (code, val) in enumerate(pairs):
        if code == "0" and val == "SECTION" and i + 1 < len(pairs):
            section = pairs[i + 1][1]
        elif section == "BLOCKS" and code == "0" and val == "BLOCK":
            name = None
        elif section == "BLOCKS" and code == "2" and name is None:
            name = val
        elif section == "BLOCKS" and name in blocks \
                and code in ("10", "20") \
                and not blocks[name].get("_base_set"):
            blocks[name]["base"][0 if code == "10" else 1] = float(val)
            if code == "20":
                blocks[name]["_base_set"] = True
    out, attributes, named = [], [], []

    def grow(bbox, b):
        if b is None:
            return bbox
        return b if bbox is None else [
            min(bbox[0], b[0]), min(bbox[1], b[1]),
            max(bbox[2], b[2]), max(bbox[3], b[3])]

    bbox = None
    for ent in entities:
        t, vals, first = ent["type"], k13._vals, k13._first
        try:
            if t == "ARC":
                cx, cy = vals(ent, "10")[0], vals(ent, "20")[0]
                r = vals(ent, "40")[0]
                a0 = math.radians(vals(ent, "50")[0])
                a1 = math.radians(vals(ent, "51")[0])
                b, sweep = _arc_bbox(cx, cy, r, a0, a1)
                out.append({"type": "ARC", "center": [cx, cy],
                            "radius": r, "sweep_deg":
                            math.degrees(sweep),
                            "length": r * sweep, "bbox": b})
                bbox = grow(bbox, b)
            elif t == "ELLIPSE":
                cx, cy = vals(ent, "10")[0], vals(ent, "20")[0]
                mx, my = vals(ent, "11")[0], vals(ent, "21")[0]
                a = math.hypot(mx, my)
                ratio = vals(ent, "40")[0]
                if a <= 0 or not 0 < ratio <= 1:
                    raise ValueError("ELLIPSE: eixo/razão inválidos")
                b_ax = a * ratio
                t0 = vals(ent, "41")[0] if vals(ent, "41") else 0.0
                t1 = vals(ent, "42")[0] if vals(ent, "42") \
                    else 2 * math.pi
                sweep = (t1 - t0) % (2 * math.pi) or 2 * math.pi
                full = abs(sweep - 2 * math.pi) < 1e-12
                phi = math.atan2(my, mx)
                if full:
                    h = ((a - b_ax) / (a + b_ax)) ** 2
                    length = math.pi * (a + b_ax) * (
                        1 + 3 * h / (10 + math.sqrt(4 - 3 * h)))
                    ex = math.sqrt((a * math.cos(phi)) ** 2
                                   + (b_ax * math.sin(phi)) ** 2)
                    ey = math.sqrt((a * math.sin(phi)) ** 2
                                   + (b_ax * math.cos(phi)) ** 2)
                    b = [cx - ex, cy - ey, cx + ex, cy + ey]
                    area = math.pi * a * b_ax
                else:
                    def speed(tt):
                        return math.hypot(a * math.sin(tt),
                                          b_ax * math.cos(tt))
                    n = 400
                    length = sum(
                        (speed(t0 + sweep * i / n)
                         + 4 * speed(t0 + sweep * (i + .5) / n)
                         + speed(t0 + sweep * (i + 1) / n))
                        * sweep / n / 6 for i in range(n))
                    pts = []
                    for i in range(361):
                        tt = t0 + sweep * i / 360
                        lx, ly = a * math.cos(tt), b_ax * math.sin(tt)
                        pts.append((cx + lx * math.cos(phi)
                                    - ly * math.sin(phi),
                                    cy + lx * math.sin(phi)
                                    + ly * math.cos(phi)))
                    b = [min(p[0] for p in pts), min(p[1] for p in pts),
                         max(p[0] for p in pts), max(p[1] for p in pts)]
                    area = 0.5 * a * b_ax * sweep
                out.append({"type": "ELLIPSE", "center": [cx, cy],
                            "semi_major": a, "semi_minor": b_ax,
                            "full": full, "length": length,
                            "area": area, "bbox": b})
                bbox = grow(bbox, b)
            elif t == "SPLINE":
                degree = int(vals(ent, "70")[0]) if vals(ent, "70") \
                    else 3
                knots = vals(ent, "40")
                ctrl = list(zip(vals(ent, "10"), vals(ent, "20")))
                weights = vals(ent, "41")
                if len(weights) != len(ctrl):
                    weights = [1.0] * len(ctrl)
                if len(ctrl) <= degree or \
                        len(knots) != len(ctrl) + degree + 1:
                    raise ValueError(
                        "SPLINE: nós/controle inconsistentes nomeado")
                lo, hi = knots[degree], knots[-degree - 1]
                if hi <= lo:
                    raise ValueError("SPLINE: domínio de nós vazio")
                norm = [(k - knots[0]) / (knots[-1] - knots[0])
                        if knots[-1] > knots[0] else 0.0
                        for k in knots]
                samples = 200
                pts = []
                for s in range(samples + 1):
                    u = (lo + (hi - lo) * s / samples - knots[0]) / \
                        (knots[-1] - knots[0])
                    basis = k11._basis(norm, degree, len(ctrl),
                                       min(max(u, 0.0), 1.0))
                    den = sum(basis[i] * weights[i]
                              for i in range(len(ctrl)))
                    pts.append([sum(basis[i] * weights[i] * ctrl[i][k]
                                    for i in range(len(ctrl))) / den
                                for k in range(2)])
                length = sum(math.dist(pts[i], pts[i + 1])
                             for i in range(samples))
                b = [min(p[0] for p in pts), min(p[1] for p in pts),
                     max(p[0] for p in pts), max(p[1] for p in pts)]
                out.append({"type": "SPLINE", "degree": degree,
                            "control_count": len(ctrl),
                            "length_sampled": length,
                            "length": length, "endpoints":
                            [pts[0], pts[-1]], "bbox": b})
                bbox = grow(bbox, b)
            elif t == "HATCH":
                pts = list(zip(vals(ent, "10"), vals(ent, "20")))
                if len(pts) < 3:
                    raise ValueError("HATCH: contorno <3 vértices")
                area2 = sum(pts[i][0] * pts[(i + 1) % len(pts)][1]
                            - pts[(i + 1) % len(pts)][0] * pts[i][1]
                            for i in range(len(pts)))
                perim = sum(math.dist(pts[i], pts[(i + 1) % len(pts)])
                            for i in range(len(pts)))
                b = [min(p[0] for p in pts), min(p[1] for p in pts),
                     max(p[0] for p in pts), max(p[1] for p in pts)]
                out.append({"type": "HATCH", "vertex_count": len(pts),
                            "area": abs(area2) / 2, "length": perim,
                            "bbox": b})
                bbox = grow(bbox, b)
            elif t in ("INSERT", "MINSERT"):
                bname = first(ent, "2")
                cols = int(vals(ent, "70")[0]) if vals(ent, "70") \
                    else 1
                rows = int(vals(ent, "71")[0]) if vals(ent, "71") \
                    else 1
                if bname not in blocks:
                    named.append(f"INSERT de bloco inexistente: {bname}")
                    continue
                ix = vals(ent, "10")[0] if vals(ent, "10") else 0.0
                iy = vals(ent, "20")[0] if vals(ent, "20") else 0.0
                sx = vals(ent, "41")[0] if vals(ent, "41") else 1.0
                sy = vals(ent, "42")[0] if vals(ent, "42") else sx
                rot = math.radians(vals(ent, "50")[0]
                                   if vals(ent, "50") else 0.0)
                dx = vals(ent, "44")[0] if vals(ent, "44") else 0.0
                dy = vals(ent, "45")[0] if vals(ent, "45") else 0.0
                co, si = math.cos(rot), math.sin(rot)
                base = blocks[bname]["base"]
                instances, total_len = [], 0.0
                for row in range(rows):
                    for col in range(cols):
                        ox = ix + co * col * dx - si * row * dy
                        oy = iy + si * col * dx + co * row * dy
                        instances.append([ox, oy])

                        def tp(p, ox=ox, oy=oy):
                            x = sx * (p[0] - base[0])
                            y = sy * (p[1] - base[1])
                            return [ox + co * x - si * y,
                                    oy + si * x + co * y]
                        for sub in blocks[bname]["entities"]:
                            if sub["type"] == "LINE":
                                a = tp((vals(sub, "10")[0],
                                        vals(sub, "20")[0]))
                                bb = tp((vals(sub, "11")[0],
                                         vals(sub, "21")[0]))
                                total_len += math.dist(a, bb)
                                bbox = grow(bbox, [min(a[0], bb[0]),
                                                   min(a[1], bb[1]),
                                                   max(a[0], bb[0]),
                                                   max(a[1], bb[1])])
                            elif sub["type"] == "CIRCLE" and \
                                    abs(abs(sx) - abs(sy)) <= 1e-12:
                                c = tp((vals(sub, "10")[0],
                                        vals(sub, "20")[0]))
                                r = vals(sub, "40")[0] * abs(sx)
                                total_len += 2 * math.pi * r
                                bbox = grow(bbox, [c[0] - r, c[1] - r,
                                                   c[0] + r, c[1] + r])
                            else:
                                named.append(
                                    "MINSERT: subentidade não "
                                    f"expandida nomeada: {sub['type']}")
                out.append({"type": "MINSERT" if (rows, cols) != (1, 1)
                            else "INSERT", "block": bname,
                            "rows": rows, "cols": cols,
                            "instance_count": rows * cols,
                            "instance_origins": instances,
                            "length": total_len})
            elif t == "ATTRIB":
                attributes.append({
                    "tag": first(ent, "2"), "value": first(ent, "1"),
                    "insertion": [vals(ent, "10")[0]
                                  if vals(ent, "10") else None,
                                  vals(ent, "20")[0]
                                  if vals(ent, "20") else None]})
            elif t == "SEQEND":
                continue
            else:
                named.append(f"entidade não expandida nomeada: {t}")
        except (IndexError, ValueError) as exc:
            named.append(f"{t}: {exc}")
    return {"entities": out, "entity_count": len(out),
            "attributes": attributes, "bbox": bbox,
            "total_length": sum(e.get("length", 0.0) for e in out),
            "named_not_expanded": named,
            "method": "ARC/ELLIPSE exatos, SPLINE B-spline amostrada "
                      "200 trechos, HATCH shoelace do contorno "
                      "declarado, MINSERT grade expandida",
            "limits": "subconjunto DXF ASCII declarado (HATCH só "
                      "contorno poligonal de vértices em ordem; "
                      "MINSERT expande LINE/CIRCLE); DWG binário "
                      "proprietário segue recusado por decisão "
                      "clean-room — Autodesk à frente em DWG nativo"}


# --------------------------------------- MVS: parametrização harmônica UV
def harmonic_uv(vertices, faces, iterations=4000):
    """Parametrização harmônica (pesos cotangente clampados) de malha
    topologia-disco p/ círculo unitário: fronteira por comprimento de
    arco, interior por Gauss-Seidel, distorção conforme/área por face
    via valores singulares do jacobiano. Aproximação conforme — atlas
    de produção (costura/mip/bleed) segue lacuna."""
    verts = [[_f(c, "vertices") for c in v] for v in vertices or []]
    tris = [[int(i) for i in f] for f in faces or []]
    if len(verts) < 4 or not tris or \
            any(len(v) != 3 for v in verts) or \
            any(len(f) != 3 or any(i < 0 or i >= len(verts)
                                   for i in f) for f in tris):
        raise ValueError("malha triangular válida esperada")
    directed = {}
    for a, b, c in tris:
        for e in ((a, b), (b, c), (c, a)):
            directed[e] = directed.get(e, 0) + 1
    boundary_edges = [e for e in directed
                      if (e[1], e[0]) not in directed]
    if not boundary_edges:
        raise ValueError("malha fechada sem fronteira: parametrização "
                         "de disco recusada nomeada")
    nxt = {}
    for a, b in boundary_edges:
        nxt.setdefault(a, []).append(b)
    loop, cur, seen = [], boundary_edges[0][0], set()
    while cur not in seen:
        seen.add(cur)
        loop.append(cur)
        if cur not in nxt:
            break
        cur = nxt[cur][0]
    if len(loop) < 3 or cur != loop[0]:
        raise ValueError("fronteira não é um laço simples nomeado")
    # pesos cotangente por aresta
    weights = {}

    def add_w(i, j, w):
        weights.setdefault(i, {})[j] = \
            weights.setdefault(i, {}).get(j, 0.0) + w
        weights.setdefault(j, {})[i] = \
            weights.setdefault(j, {}).get(i, 0.0) + w

    for a, b, c in tris:
        for i, j, k in ((a, b, c), (b, c, a), (c, a, b)):
            u = [verts[i][m] - verts[k][m] for m in range(3)]
            v = [verts[j][m] - verts[k][m] for m in range(3)]
            cross = math.sqrt((u[1] * v[2] - u[2] * v[1]) ** 2
                              + (u[2] * v[0] - u[0] * v[2]) ** 2
                              + (u[0] * v[1] - u[1] * v[0]) ** 2)
            if cross <= 0:
                raise ValueError("face degenerada nomeada")
            cot = sum(u[m] * v[m] for m in range(3)) / cross
            add_w(i, j, max(cot, 0.0) / 2)
    for i in weights:
        for j in weights[i]:
            if weights[i][j] <= 0:
                weights[i][j] = 1e-9
    arc = [0.0]
    for s in range(1, len(loop) + 1):
        arc.append(arc[-1] + math.dist(
            verts[loop[s - 1]], verts[loop[s % len(loop)]]))
    uv = [[0.0, 0.0] for _ in verts]
    boundary = set(loop)
    for s, idx in enumerate(loop):
        ang = 2 * math.pi * arc[s] / arc[-1]
        uv[idx] = [math.cos(ang), math.sin(ang)]
    interior = [i for i in range(len(verts)) if i not in boundary]
    residual = 0.0
    for _ in range(max(1, min(int(iterations), 20000))):
        residual = 0.0
        for i in interior:
            tot = sum(weights[i].values())
            new = [sum(w * uv[j][k] for j, w in weights[i].items())
                   / tot for k in range(2)]
            residual = max(residual, math.dist(new, uv[i]))
            uv[i] = new
        if residual < 1e-12:
            break
    area3d_total = area2d_total = 0.0
    face_rows = []
    for a, b, c in tris:
        u = [verts[b][m] - verts[a][m] for m in range(3)]
        v = [verts[c][m] - verts[a][m] for m in range(3)]
        area3d = 0.5 * math.sqrt(
            (u[1] * v[2] - u[2] * v[1]) ** 2
            + (u[2] * v[0] - u[0] * v[2]) ** 2
            + (u[0] * v[1] - u[1] * v[0]) ** 2)
        det2 = ((uv[b][0] - uv[a][0]) * (uv[c][1] - uv[a][1])
                - (uv[c][0] - uv[a][0]) * (uv[b][1] - uv[a][1]))
        area3d_total += area3d
        area2d_total += abs(det2) / 2
        face_rows.append((a, b, c, area3d, det2))
    distortions, area_ratios, flipped = [], [], 0
    for a, b, c, area3d, det2 in face_rows:
        if det2 < 0:
            flipped += 1
        # jacobiano via base local ortonormal da face
        e1 = [verts[b][m] - verts[a][m] for m in range(3)]
        l1 = math.sqrt(sum(x * x for x in e1))
        e1 = [x / l1 for x in e1]
        w = [verts[c][m] - verts[a][m] for m in range(3)]
        proj = sum(w[m] * e1[m] for m in range(3))
        e2 = [w[m] - proj * e1[m] for m in range(3)]
        l2 = math.sqrt(sum(x * x for x in e2))
        e2 = [x / l2 for x in e2]
        # colunas locais: b=(l1,0), c=(proj, l2)
        du1 = [uv[b][k] - uv[a][k] for k in range(2)]
        du2 = [uv[c][k] - uv[a][k] for k in range(2)]
        f00, f10 = du1[0] / l1, du1[1] / l1
        f01 = (du2[0] - proj * f00) / l2
        f11 = (du2[1] - proj * f10) / l2
        # valores singulares de F via F F^T
        g00, g01 = f00 ** 2 + f01 ** 2, f00 * f10 + f01 * f11
        g11 = f10 ** 2 + f11 ** 2
        tr, det = g00 + g11, g00 * g11 - g01 ** 2
        disc = math.sqrt(max(tr * tr / 4 - det, 0.0))
        s1 = math.sqrt(max(tr / 2 + disc, 0.0))
        s2 = math.sqrt(max(tr / 2 - disc, 1e-300))
        distortions.append(0.5 * (s1 / s2 + s2 / s1))
        area_ratios.append((abs(det2) / 2 / area3d)
                           / (area2d_total / area3d_total))
    return {"vertex_count": len(verts), "face_count": len(tris),
            "boundary_count": len(loop),
            "interior_count": len(interior),
            "uv": uv, "uv_in_unit_disk": all(
                x * x + y * y <= 1 + 1e-9 for x, y in uv),
            "solver_residual": residual,
            "conformal_distortion_mean":
                sum(distortions) / len(distortions),
            "conformal_distortion_max": max(distortions),
            "area_ratio_min": min(area_ratios),
            "area_ratio_max": max(area_ratios),
            "flipped_faces": flipped,
            "method": "harmônica cotangente clampada, fronteira no "
                      "círculo por arco, Gauss-Seidel; distorção por "
                      "valores singulares do jacobiano",
            "limits": "disco único, aproximação conforme (não LSCM/"
                      "ABF de produção); costuras entre cartas, mip/"
                      "bleed e atlas de produção seguem lacuna"}


# --------------------------------------- catálogo: gate de licença
_SHA_RE = re.compile(r"^[0-9a-f]{64}$")


def catalog_license_gate(entries, as_of="2026-12-30",
                         allowed_licenses=None):
    """Gate de proveniência/licença p/ catálogo: aceita só entrada com
    licença permitida declarada, fonte, SHA-256 bem-formado e validade
    vigente em as_of; o resto é recusado nomeado. Não inventa nem
    distribui conteúdo licenciado — ecossistema segue lacuna."""
    if not entries:
        raise ValueError("entries esperadas")
    allowed = set(allowed_licenses or
                  ["original-proprio", "cc0", "cc-by", "mit",
                   "licenca-comercial-declarada"])
    accepted, refused, seen = [], [], set()
    for e in entries:
        sku = e.get("sku")
        reasons = []
        if not sku:
            reasons.append("sku ausente")
        elif sku in seen:
            reasons.append("sku duplicado")
        seen.add(sku)
        lic = e.get("license")
        if not lic:
            reasons.append("licença ausente")
        elif lic not in allowed:
            reasons.append(f"licença não permitida declarada: {lic}")
        if not e.get("source"):
            reasons.append("fonte ausente")
        if not _SHA_RE.match(str(e.get("sha256") or "")):
            reasons.append("sha256 malformado")
        expires = e.get("expires")
        if expires and str(expires) < str(as_of):
            reasons.append(f"licença expirada em {expires}")
        (refused if reasons else accepted).append(
            {"sku": sku, "license": lic, "reasons": reasons}
            if reasons else
            {"sku": sku, "license": lic, "source": e.get("source"),
             "sha256": e.get("sha256"), "expires": expires})
    canonical = json.dumps(accepted, sort_keys=True,
                           ensure_ascii=False)
    return {"as_of": as_of, "entry_count": len(entries),
            "accepted": accepted, "refused": refused,
            "accepted_count": len(accepted),
            "refused_count": len(refused),
            "publishable": bool(accepted) and not refused,
            "manifest_sha256": hashlib.sha256(
                canonical.encode()).hexdigest(),
            "allowed_licenses": sorted(allowed),
            "limits": "gate de proveniência declarado; catálogo "
                      "licenciado real/ecossistema/base instalada "
                      "segue lacuna — nenhum conteúdo de terceiro "
                      "é inventado ou distribuído"}


# --------------------------------------- clash certificado por intervalos
def clash_interval_certified(elements, clearance_m=0.0):
    """Clash com incerteza declarada por elemento: caixas expandidas
    pela incerteza decidem 'garantido livre' (folga certificada),
    caixas encolhidas decidem 'colisão definitiva'; entre os dois,
    'possível' nomeado — nunca falso-negativo silencioso."""
    clearance = _f(clearance_m, "clearance_m")
    elems = []
    for e in elements or []:
        bb = [_f(v, "bbox") for v in e.get("bbox") or []]
        if len(bb) != 6 or any(bb[k] > bb[k + 3] for k in range(3)):
            raise ValueError("bbox [xmin,ymin,zmin,xmax,ymax,zmax] "
                             "válida esperada")
        unc = _f(e.get("uncertainty_m", 0.0), "uncertainty_m")
        if unc < 0:
            raise ValueError("uncertainty_m >= 0 esperado")
        elems.append({"id": e.get("id"), "bbox": bb, "unc": unc})
    if len(elems) < 2:
        raise ValueError("elements >= 2 esperados")
    pairs = []
    for i in range(len(elems)):
        for j in range(i + 1, len(elems)):
            a, b = elems[i], elems[j]
            u = a["unc"] + b["unc"] + clearance
            gaps = [max(b["bbox"][k] - a["bbox"][k + 3],
                        a["bbox"][k] - b["bbox"][k + 3])
                    for k in range(3)]
            nominal_gap = math.sqrt(sum(max(g, 0.0) ** 2
                                        for g in gaps))
            shrunk_overlap = all(
                min(a["bbox"][k + 3] - a["unc"],
                    b["bbox"][k + 3] - b["unc"])
                > max(a["bbox"][k] + a["unc"],
                      b["bbox"][k] + b["unc"]) for k in range(3))
            expanded_overlap = all(g < u for g in gaps)
            if shrunk_overlap:
                verdict, certified = "colisao_definitiva", None
            elif not expanded_overlap:
                verdict = "garantido_livre"
                certified = nominal_gap - u
            else:
                verdict, certified = "possivel_incerteza", None
            pairs.append({"a": a["id"], "b": b["id"],
                          "verdict": verdict,
                          "nominal_gap_m": nominal_gap,
                          "certified_gap_m": certified,
                          "uncertainty_sum_m": a["unc"] + b["unc"]})
    counts = {}
    for p in pairs:
        counts[p["verdict"]] = counts.get(p["verdict"], 0) + 1
    certified_gaps = [p["certified_gap_m"] for p in pairs
                      if p["certified_gap_m"] is not None]
    return {"pairs": pairs, "pair_count": len(pairs),
            "verdict_counts": counts,
            "min_certified_gap_m": min(certified_gaps)
            if certified_gaps else None,
            "clearance_m": clearance,
            "method": "intervalos: expandido decide livre garantido, "
                      "encolhido decide colisão definitiva",
            "limits": "caixas envolventes com incerteza declarada; "
                      "kernel B-rep aparado de produção segue lacuna "
                      "— CATIA/SolidWorks à frente"}


# --------------------------------------- NURBS: interseção com plano (SSI)
def nurbs_plane_intersection(control_net, plane_point, plane_normal,
                             degree_u=3, degree_v=3, grid=41):
    """Interseção superfície-plano: marching squares sobre a distância
    assinada em (u,v), encadeamento dos segmentos e refinamento de
    Newton com derivadas analíticas; resíduo máximo medido. SSI geral
    superfície-superfície de produção segue lacuna."""
    net = k11._net3(control_net, "control_net")
    p0 = [_f(v, "plane_point") for v in plane_point]
    n = [_f(v, "plane_normal") for v in plane_normal]
    if len(p0) != 3 or len(n) != 3:
        raise ValueError("plane_point/plane_normal 3D esperados")
    norm = math.sqrt(sum(x * x for x in n))
    if norm <= 0:
        raise ValueError("plane_normal não nulo esperado")
    n = [x / norm for x in n]
    du, dv = int(degree_u), int(degree_v)
    ku, kv = k11._knots(len(net), du), k11._knots(len(net[0]), dv)
    w = [[1.0] * len(net[0]) for _ in net]
    grid = max(5, min(int(grid), 161))

    def surf(u, v):
        return k11._nurbs_point_partials(net, w, ku, kv, du, dv, u, v)

    def dist(u, v):
        s = surf(u, v)[0]
        return sum(n[k] * (s[k] - p0[k]) for k in range(3))

    # perturbação simbólica: zero exato no nó vira +eps p/ não duplicar
    # segmentos quando o plano passa exatamente por uma coluna da grade
    def _perturbed(u, v):
        d = dist(u, v)
        return 1e-12 if abs(d) < 1e-12 else d

    f = [[_perturbed(i / (grid - 1), j / (grid - 1))
          for j in range(grid)] for i in range(grid)]
    segments = []
    for i in range(grid - 1):
        for j in range(grid - 1):
            corners = [((i, j), f[i][j]), ((i + 1, j), f[i + 1][j]),
                       ((i + 1, j + 1), f[i + 1][j + 1]),
                       ((i, j + 1), f[i][j + 1])]
            crossings = []
            for s in range(4):
                (ia, ja), fa = corners[s]
                (ib, jb), fb = corners[(s + 1) % 4]
                if (fa < 0) != (fb < 0):
                    t = fa / (fa - fb)
                    crossings.append(((ia + t * (ib - ia)) / (grid - 1),
                                      (ja + t * (jb - ja))
                                      / (grid - 1)))
            for s in range(0, len(crossings) - 1, 2):
                segments.append((crossings[s], crossings[s + 1]))

    def refine(uv):
        u, v = uv
        for _ in range(8):
            s, su, sv = surf(u, v)
            fv = sum(n[k] * (s[k] - p0[k]) for k in range(3))
            gu = sum(n[k] * su[k] for k in range(3))
            gv = sum(n[k] * sv[k] for k in range(3))
            den = gu * gu + gv * gv
            if den <= 0 or abs(fv) < 1e-14:
                break
            u = min(max(u - fv * gu / den, 0.0), 1.0)
            v = min(max(v - fv * gv / den, 0.0), 1.0)
        return (u, v)

    refined = [(refine(a), refine(b)) for a, b in segments]
    # encadeia por extremidade próxima em (u,v)
    chains, used = [], [False] * len(refined)
    for s in range(len(refined)):
        if used[s]:
            continue
        used[s] = True
        chain = [refined[s][0], refined[s][1]]
        grew = True
        while grew:
            grew = False
            for t in range(len(refined)):
                if used[t]:
                    continue
                a, b = refined[t]
                if math.dist(a, chain[-1]) < 2.5 / grid:
                    chain.append(b)
                elif math.dist(b, chain[-1]) < 2.5 / grid:
                    chain.append(a)
                elif math.dist(b, chain[0]) < 2.5 / grid:
                    chain.insert(0, a)
                elif math.dist(a, chain[0]) < 2.5 / grid:
                    chain.insert(0, b)
                else:
                    continue
                used[t] = True
                grew = True
        chains.append(chain)
    polylines, total_length, max_residual = [], 0.0, 0.0
    for chain in chains:
        pts3d = [surf(u, v)[0] for u, v in chain]
        length = sum(math.dist(pts3d[i], pts3d[i + 1])
                     for i in range(len(pts3d) - 1))
        total_length += length
        max_residual = max(max_residual,
                           max(abs(dist(u, v)) for u, v in chain))
        polylines.append({"point_count": len(chain),
                          "length_m": length,
                          "points_uv": [list(p) for p in chain],
                          "points_3d": pts3d})
    return {"segment_count": len(segments),
            "polyline_count": len(polylines),
            "polylines": polylines, "total_length_m": total_length,
            "max_plane_residual_m": max_residual,
            "empty_named": not segments,
            "method": "marching squares em (u,v) + Newton com "
                      "derivadas analíticas + encadeamento",
            "limits": "SSI plano×NURBS de retalho único; SSI geral "
                      "superfície-superfície/kernel B-rep de produção "
                      "segue lacuna — CATIA/SolidWorks à frente"}


# --------------------------------------- Classe-A: render SVG
def classe_a_render_svg(control_net, azimuth_deg=35.0,
                        elevation_deg=25.0, samples=17, bands=8,
                        width=640, height=480):
    """Classe-A renderizada como SVG: amostragem NURBS, projeção
    ortográfica azimute/elevação, painter por profundidade, Lambert +
    zebra pela direção refletida. Render estático — interativo GPU
    de produção segue lacuna (Alias/CATIA à frente)."""
    net = k11._net3(control_net, "control_net")
    samples = max(4, min(int(samples), 33))
    bands = max(1, int(bands))
    az, el = math.radians(_f(azimuth_deg, "azimuth_deg")), \
        math.radians(_f(elevation_deg, "elevation_deg"))
    # base da câmera: right, up, view (olhando p/ origem)
    view = [math.cos(el) * math.cos(az), math.cos(el) * math.sin(az),
            math.sin(el)]
    right = [-math.sin(az), math.cos(az), 0.0]
    up = [view[1] * right[2] - view[2] * right[1],
          view[2] * right[0] - view[0] * right[2],
          view[0] * right[1] - view[1] * right[0]]
    ku, kv = k11._knots(len(net), 3), k11._knots(len(net[0]), 3)
    w = [[1.0] * len(net[0]) for _ in net]
    grid_pts = []
    for i in range(samples):
        row = []
        for j in range(samples):
            s = k11._nurbs_point_partials(
                net, w, ku, kv, 3, 3, i / (samples - 1),
                j / (samples - 1))[0]
            row.append(s)
        grid_pts.append(row)
    light = [0.4, 0.3, 0.85]
    ln = math.sqrt(sum(x * x for x in light))
    light = [x / ln for x in light]
    quads = []
    for i in range(samples - 1):
        for j in range(samples - 1):
            pts = [grid_pts[i][j], grid_pts[i + 1][j],
                   grid_pts[i + 1][j + 1], grid_pts[i][j + 1]]
            u = [pts[1][k] - pts[0][k] for k in range(3)]
            v = [pts[3][k] - pts[0][k] for k in range(3)]
            nrm = [u[1] * v[2] - u[2] * v[1],
                   u[2] * v[0] - u[0] * v[2],
                   u[0] * v[1] - u[1] * v[0]]
            nl = math.sqrt(sum(x * x for x in nrm)) or 1.0
            nrm = [x / nl for x in nrm]
            if sum(nrm[k] * view[k] for k in range(3)) < 0:
                nrm = [-x for x in nrm]
            lambert = max(0.0, sum(nrm[k] * light[k]
                                   for k in range(3)))
            # zebra: coordenada angular da direção refletida
            d = sum(view[k] * nrm[k] for k in range(3))
            refl = [2 * d * nrm[k] - view[k] for k in range(3)]
            stripe = int(math.floor(
                math.atan2(refl[1], refl[0]) / math.pi * bands)) % 2
            shade = (0.22 + 0.78 * lambert) * (0.72 if stripe else 1.0)
            depth = sum(sum(p[k] * view[k] for k in range(3))
                        for p in pts) / 4
            quads.append((depth, pts, shade))
    proj = []
    for _depth, pts, _shade in quads:
        for p in pts:
            proj.append((sum(p[k] * right[k] for k in range(3)),
                         sum(p[k] * up[k] for k in range(3))))
    minx = min(p[0] for p in proj)
    maxx = max(p[0] for p in proj)
    miny = min(p[1] for p in proj)
    maxy = max(p[1] for p in proj)
    scale = min((width - 40) / max(maxx - minx, 1e-12),
                (height - 40) / max(maxy - miny, 1e-12))
    polys = []
    for depth, pts, shade in sorted(quads, key=lambda q: q[0]):
        coords = []
        for p in pts:
            x = 20 + (sum(p[k] * right[k] for k in range(3))
                      - minx) * scale
            y = height - 20 - (sum(p[k] * up[k] for k in range(3))
                               - miny) * scale
            coords.append(f"{x:.1f},{y:.1f}")
        g = int(round(60 + 170 * min(shade, 1.0)))
        polys.append(f'<polygon points="{" ".join(coords)}" '
                     f'fill="rgb({g},{int(g * 0.88)},'
                     f'{int(g * 0.55)})" stroke="none"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" '
           f'width="{int(width)}" height="{int(height)}" '
           f'viewBox="0 0 {int(width)} {int(height)}">'
           f'<rect width="100%" height="100%" fill="#1b1f24"/>'
           + "".join(polys) + "</svg>")
    return {"svg": svg, "polygon_count": len(polys),
            "samples": samples, "bands": bands,
            "azimuth_deg": azimuth_deg, "elevation_deg": elevation_deg,
            "depth_range_m": [min(q[0] for q in quads),
                              max(q[0] for q in quads)],
            "highlight_jump_deg": k11._highlight_jump_deg(net),
            "method": "NURBS amostrada + ortográfica + painter + "
                      "Lambert + zebra por reflexão, SVG estático",
            "limits": "render SVG calculado no servidor; Classe-A "
                      "interativa GPU/tempo real de produção segue "
                      "lacuna — Alias/CATIA à frente"}


# --------------------------------------- nesting: defeitos/grão/kerf
def nesting_defects_grain(parts, sheet_w, sheet_d, defects=None,
                          kerf_m=0.0, seed=30, restarts=12):
    """Nesting retangular industrial declarado: defeitos retangulares
    proibidos em cada chapa, kerf entre peças, grão travado (sem
    rotação p/ grain_locked), multi-chapa, multi-restart determinístico
    e limite inferior de área com gap de chapas. Ótimo global
    industrial em escala segue lacuna."""
    sw, sd = _f(sheet_w, "sheet_w"), _f(sheet_d, "sheet_d")
    kerf = _f(kerf_m, "kerf_m")
    if sw <= 0 or sd <= 0 or kerf < 0:
        raise ValueError("sheet_w/sheet_d > 0 e kerf_m >= 0 esperados")
    defect_rects = []
    for d in defects or []:
        x, y, w, dd = [_f(v, "defects") for v in d]
        if w <= 0 or dd <= 0 or x < 0 or y < 0 or \
                x + w > sw or y + dd > sd:
            raise ValueError("defeito dentro da chapa esperado")
        defect_rects.append((x, y, w, dd))
    rects = []
    for p in parts or []:
        for _ in range(int(p.get("qty", 1))):
            w, d = _f(p["w"], "w"), _f(p["d"], "d")
            locked = bool(p.get("grain_locked", False))
            fits = (w <= sw and d <= sd) or \
                (not locked and d <= sw and w <= sd)
            if w <= 0 or d <= 0 or not fits:
                raise ValueError(
                    f"peça {p.get('name', '?')} não cabe na chapa"
                    + (" com grão travado (rotação recusada nomeada)"
                       if locked else ""))
            rects.append((p.get("name", "?"), w, d, locked))
    if not rects or len(rects) > 400:
        raise ValueError("1..400 peças esperadas")

    def overlaps(x, y, w, d, placed):
        return any(x < px + pw + kerf - 1e-12
                   and px < x + w + kerf - 1e-12
                   and y < py + pd + kerf - 1e-12
                   and py < y + d + kerf - 1e-12
                   for _n, px, py, pw, pd in placed) or \
            any(x < dx + dw - 1e-12 and dx < x + w - 1e-12
                and y < dy + dd - 1e-12 and dy < y + d - 1e-12
                for dx, dy, dw, dd in defect_rects)

    def attempt(order):
        sheets = []
        for name, w0, d0, locked in order:
            options = [(w0, d0)] + ([] if locked or w0 == d0
                                    else [(d0, w0)])
            placed_ok = False
            for sheet in sheets + [None]:
                placed = sheet if sheet is not None else []
                xs = sorted({0.0}
                            | {p[1] + p[3] + kerf for p in placed}
                            | {d[0] + d[2] for d in defect_rects})
                ys = sorted({0.0}
                            | {p[2] + p[4] + kerf for p in placed}
                            | {d[1] + d[3] for d in defect_rects})
                best = None
                for w, d in options:
                    for y in ys:
                        for x in xs:
                            if x + w > sw + 1e-12 or \
                                    y + d > sd + 1e-12:
                                continue
                            if overlaps(x, y, w, d, placed):
                                continue
                            cand = (y, x, name, w, d)
                            if best is None or cand < best:
                                best = cand
                if best is not None:
                    y, x, _n, w, d = best
                    if sheet is None:
                        sheets.append([(name, x, y, w, d)])
                    else:
                        sheet.append((name, x, y, w, d))
                    placed_ok = True
                    break
            if not placed_ok:
                return None
        return sheets

    rng = random.Random(int(seed))
    base = sorted(rects, key=lambda r: -r[1] * r[2])
    best = None
    for r in range(max(1, min(int(restarts), 60))):
        order = list(base)
        if r:
            rng.shuffle(order)
            order.sort(key=lambda p: -p[1] * p[2]
                       * (0.7 + 0.6 * rng.random()))
        sheets = attempt(order)
        if sheets is None:
            continue
        waste = len(sheets) * sw * sd - sum(w * d for _n, w, d, _l
                                            in rects)
        key = (len(sheets), waste)
        if best is None or key < best[0]:
            best = (key, sheets)
    if best is None:
        raise ValueError("nenhuma colocação válida com defeitos/grão "
                         "declarados")
    sheets = best[1]
    usable = sw * sd - sum(w * d for _x, _y, w, d in defect_rects)
    lower_sheets = math.ceil(
        sum(w * d for _n, w, d, _l in rects) / usable - 1e-12)
    return {"sheet_count": len(sheets),
            "placements": [{"sheet": si, "name": n, "x": x, "y": y,
                            "w": w, "d": d}
                           for si, sheet in enumerate(sheets)
                           for n, x, y, w, d in sheet],
            "piece_count": len(rects),
            "defect_count": len(defect_rects), "kerf_m": kerf,
            "utilization": sum(w * d for _n, w, d, _l in rects)
            / (len(sheets) * sw * sd),
            "lower_bound_sheets": lower_sheets,
            "sheet_gap": len(sheets) - lower_sheets,
            "method": "bottom-left por candidatos (peças+defeitos) "
                      "multi-chapa, kerf, grão travado, "
                      "multi-restart determinístico",
            "limits": "retângulos com defeitos retangulares iguais "
                      "por chapa declarados; nesting ótimo global "
                      "industrial em escala segue lacuna"}


# --------------------------------------- confiabilidade Weibull
def weibull_reliability(source, failure_times, censored_times=None):
    """Weibull 2 parâmetros por máxima verossimilhança com censura à
    direita declarada: beta por bisseção da equação de perfil, eta,
    B10/B50, média e log-verossimilhança. Sem fonte ou <3 falhas
    recusa — ensaio experimental real segue lacuna."""
    if not source:
        raise ValueError("source: fonte dos tempos é obrigatória")
    fails = [_f(t, "failure_times") for t in failure_times or []]
    cens = [_f(t, "censored_times") for t in censored_times or []]
    if len(fails) < 3 or any(t <= 0 for t in fails + cens):
        raise ValueError(">=3 falhas com tempos > 0 esperadas")
    r = len(fails)
    all_t = fails + cens
    sum_log_fail = sum(math.log(t) for t in fails)

    def g(beta):
        tb = [t ** beta for t in all_t]
        return (r / beta + sum_log_fail
                - r * sum(tb[i] * math.log(all_t[i])
                          for i in range(len(all_t))) / sum(tb))

    lo, hi = 0.05, 60.0
    if g(lo) < 0 or g(hi) > 0:
        raise ValueError("beta fora do intervalo declarado nomeado")
    for _ in range(200):
        mid = (lo + hi) / 2
        if g(mid) > 0:
            lo = mid
        else:
            hi = mid
    beta = (lo + hi) / 2
    eta = (sum(t ** beta for t in all_t) / r) ** (1 / beta)
    loglik = (r * math.log(beta) - r * beta * math.log(eta)
              + (beta - 1) * sum_log_fail
              - sum((t / eta) ** beta for t in all_t))
    return {"source": source, "failure_count": r,
            "censored_count": len(cens), "beta": beta, "eta": eta,
            "b10_life": eta * (-math.log(0.9)) ** (1 / beta),
            "b50_life": eta * (math.log(2)) ** (1 / beta),
            "mean_life": eta * math.gamma(1 + 1 / beta),
            "log_likelihood": loglik,
            "beta_se_approx": 0.78 * beta / math.sqrt(r),
            "method": "MLE Weibull 2P com censura à direita; beta por "
                      "bisseção da equação de perfil",
            "limits": "harness estatístico sobre tempos declarados; "
                      "dano/fadiga validado experimentalmente "
                      "(ensaio, dispersão, modo misto) segue lacuna"}
