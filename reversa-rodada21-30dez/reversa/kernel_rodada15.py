"""Kernel rodada 15 (continuação 16, 30/12/2026) — clean-room original.

Aprofunda os gaps nomeados da rodada 14 sem copiar código/assets/UI de
Autodesk/CATIA/SolidWorks/Alias, só conceitos públicos clássicos:
escritor DXF ASCII com round-trip certificado (DWG binário segue
recusado nomeado), catálogo com dependências/revogação/licença efetiva
propagada, atlas UV multi-carta com bleed/mip, clash exato
triângulo×triângulo, SSI superfície×superfície NURBS (sementes +
Gauss-Newton), Classe-A interativa como HTML/JS arrastável gerado,
nesting industrial com inventário de retalhos reutilizáveis e casca
NURBS fechada com volume por divergência em duas resoluções. Só
stdlib. Parcial declarado nunca é paridade: cada função nomeia o
limite e quem segue à frente.
"""
import hashlib, json, math, re
from . import kernel_rodada11 as k11, kernel_rodada13 as k13


def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: finito esperado")
    return v


def _pt2(p, nome):
    if not isinstance(p, (list, tuple)) or len(p) != 2:
        raise ValueError(f"{nome}: ponto 2D esperado")
    return [_f(p[0], nome), _f(p[1], nome)]


# --------------------------------------- DXF: escritor + round-trip
def dxf_write_roundtrip(entities, dwg_header=None):
    """Escreve DXF ASCII (LINE/CIRCLE/ARC/LWPOLYLINE/TEXT) a partir de
    entidades declaradas, relê o próprio texto e certifica contagem,
    tipos e comprimento total contra o cálculo analítico. Cabeçalho
    DWG binário (ACxxxx) é recusado nomeado — nunca parseado."""
    if dwg_header:
        head = str(dwg_header).strip()
        if re.match(r"^AC\d{4}", head):
            raise ValueError(
                f"DWG binário recusado nomeado (assinatura {head[:6]}): "
                "formato proprietário não parseado por decisão "
                "clean-room; rota alternativa DXF ASCII/IFC — "
                "Autodesk à frente em DWG nativo")
        raise ValueError("dwg_header: assinatura ACxxxx esperada ou "
                         "ausente")
    if not entities:
        raise ValueError("entities esperadas")
    pairs = [("0", "SECTION"), ("2", "ENTITIES")]
    analytic, bbox = 0.0, None

    def grow(b):
        nonlocal bbox
        bbox = b if bbox is None else [
            min(bbox[0], b[0]), min(bbox[1], b[1]),
            max(bbox[2], b[2]), max(bbox[3], b[3])]

    def num(v):
        return repr(float(v))

    for e in entities:
        t = str(e.get("type", "")).upper()
        if t == "LINE":
            a, b = _pt2(e["p1"], "p1"), _pt2(e["p2"], "p2")
            analytic += math.dist(a, b)
            grow([min(a[0], b[0]), min(a[1], b[1]),
                  max(a[0], b[0]), max(a[1], b[1])])
            pairs += [("0", "LINE"), ("8", "0"), ("10", num(a[0])),
                      ("20", num(a[1])), ("11", num(b[0])),
                      ("21", num(b[1]))]
        elif t == "CIRCLE":
            c, r = _pt2(e["center"], "center"), _f(e["radius"], "radius")
            if r <= 0:
                raise ValueError("CIRCLE: radius > 0 esperado")
            analytic += 2 * math.pi * r
            grow([c[0] - r, c[1] - r, c[0] + r, c[1] + r])
            pairs += [("0", "CIRCLE"), ("8", "0"), ("10", num(c[0])),
                      ("20", num(c[1])), ("40", num(r))]
        elif t == "ARC":
            c, r = _pt2(e["center"], "center"), _f(e["radius"], "radius")
            a0 = _f(e["start_deg"], "start_deg")
            a1 = _f(e["end_deg"], "end_deg")
            if r <= 0:
                raise ValueError("ARC: radius > 0 esperado")
            sweep = math.radians((a1 - a0) % 360 or 360)
            analytic += r * sweep
            pts = [[c[0] + r * math.cos(math.radians(a)),
                    c[1] + r * math.sin(math.radians(a))]
                   for a in (a0, a1)]
            grow([min(p[0] for p in pts) - 0, min(p[1] for p in pts),
                  max(p[0] for p in pts), max(p[1] for p in pts)])
            pairs += [("0", "ARC"), ("8", "0"), ("10", num(c[0])),
                      ("20", num(c[1])), ("40", num(r)),
                      ("50", num(a0)), ("51", num(a1))]
        elif t == "LWPOLYLINE":
            pts = [_pt2(p, "points") for p in e["points"]]
            closed = bool(e.get("closed", False))
            if len(pts) < 2 or (closed and len(pts) < 3):
                raise ValueError("LWPOLYLINE: pontos insuficientes")
            seg = list(zip(pts, pts[1:]))
            if closed:
                seg.append((pts[-1], pts[0]))
            analytic += sum(math.dist(a, b) for a, b in seg)
            grow([min(p[0] for p in pts), min(p[1] for p in pts),
                  max(p[0] for p in pts), max(p[1] for p in pts)])
            pairs += [("0", "LWPOLYLINE"), ("8", "0"),
                      ("90", str(len(pts))),
                      ("70", "1" if closed else "0")]
            for p in pts:
                pairs += [("10", num(p[0])), ("20", num(p[1]))]
        elif t == "TEXT":
            ins = _pt2(e["insertion"], "insertion")
            value = str(e.get("value", ""))
            if not value or "\n" in value:
                raise ValueError("TEXT: value de uma linha esperado")
            pairs += [("0", "TEXT"), ("8", "0"), ("10", num(ins[0])),
                      ("20", num(ins[1])),
                      ("40", num(_f(e.get("height", 0.25), "height"))),
                      ("1", value)]
        else:
            raise ValueError(f"entidade não suportada nomeada: {t}")
    pairs += [("0", "ENDSEC"), ("0", "EOF")]
    dxf = "\n".join(f"{c}\n{v}" for c, v in pairs) + "\n"
    _blocks, read_back = k13._dxf_entities(k13._dxf_pairs(dxf))
    read_types = [e["type"] for e in read_back]
    declared_types = [str(e.get("type", "")).upper() for e in entities]
    # comprimento relido das entidades geométricas simples
    reread = 0.0
    for ent in read_back:
        vals = k13._vals
        if ent["type"] == "LINE":
            reread += math.dist((vals(ent, "10")[0], vals(ent, "20")[0]),
                                (vals(ent, "11")[0], vals(ent, "21")[0]))
        elif ent["type"] == "CIRCLE":
            reread += 2 * math.pi * vals(ent, "40")[0]
        elif ent["type"] == "ARC":
            sweep = math.radians(
                (vals(ent, "51")[0] - vals(ent, "50")[0]) % 360 or 360)
            reread += vals(ent, "40")[0] * sweep
        elif ent["type"] == "LWPOLYLINE":
            pts = list(zip(vals(ent, "10"), vals(ent, "20")))
            closed = bool(int(vals(ent, "70")[0])) if vals(ent, "70") \
                else False
            seg = list(zip(pts, pts[1:]))
            if closed:
                seg.append((pts[-1], pts[0]))
            reread += sum(math.dist(a, b) for a, b in seg)
    return {"dxf": dxf, "entity_count": len(entities),
            "types": declared_types,
            "roundtrip_types_match": read_types == declared_types,
            "analytic_length": analytic, "reread_length": reread,
            "roundtrip_length_deviation": abs(analytic - reread),
            "bbox_declared": bbox,
            "sha256": hashlib.sha256(dxf.encode()).hexdigest(),
            "method": "escritor DXF ASCII próprio + releitura com o "
                      "parser da casa; comprimento analítico × relido",
            "limits": "subconjunto DXF ASCII declarado; DWG binário "
                      "proprietário segue recusado nomeado por decisão "
                      "clean-room — Autodesk à frente em DWG nativo"}


# --------------------------------------- catálogo: dependências/revogação
_LICENSE_RANK = {"cc0": 0, "original-proprio": 0, "mit": 1,
                 "cc-by": 2, "licenca-comercial-declarada": 3}


def catalog_dependency_gate(entries, revoked_skus=None,
                            as_of="2026-12-30"):
    """Resolve dependências de catálogo: ordem topológica de
    instalação, licença efetiva propagada (a mais restritiva da
    cadeia), revogação/expiração/dependência ausente recusam o item e
    quem depende dele, nomeado; ciclo recusado nomeado. Nenhum
    conteúdo licenciado é inventado — ecossistema segue lacuna."""
    if not entries:
        raise ValueError("entries esperadas")
    revoked = set(revoked_skus or [])
    by_sku = {}
    for e in entries:
        sku = e.get("sku")
        if not sku or sku in by_sku:
            raise ValueError(f"sku ausente/duplicado nomeado: {sku}")
        if e.get("license") not in _LICENSE_RANK:
            raise ValueError(
                f"{sku}: licença não permitida declarada: "
                f"{e.get('license')}")
        by_sku[sku] = e
    state, order, refused = {}, [], {}

    def visit(sku, stack):
        if sku in state:
            return state[sku]
        if sku in stack:
            raise ValueError("ciclo de dependências nomeado: "
                             + " -> ".join(stack + [sku]))
        e = by_sku[sku]
        reasons = []
        if sku in revoked:
            reasons.append("sku revogado declarado")
        if e.get("expires") and str(e["expires"]) < str(as_of):
            reasons.append(f"licença expirada em {e['expires']}")
        eff_rank, eff_license = _LICENSE_RANK[e["license"]], e["license"]
        for dep in e.get("depends_on") or []:
            if dep not in by_sku:
                reasons.append(f"dependência ausente nomeada: {dep}")
                continue
            dep_ok, dep_rank, dep_license = visit(dep, stack + [sku])
            if not dep_ok:
                reasons.append(f"dependência recusada: {dep}")
            elif dep_rank > eff_rank:
                eff_rank, eff_license = dep_rank, dep_license
        ok = not reasons
        if ok:
            order.append(sku)
        else:
            refused[sku] = reasons
        state[sku] = (ok, eff_rank, eff_license)
        return state[sku]

    for sku in by_sku:
        visit(sku, [])
    accepted = [{"sku": sku, "license": by_sku[sku]["license"],
                 "effective_license": state[sku][2],
                 "depends_on": list(by_sku[sku].get("depends_on")
                                    or [])}
                for sku in order]
    canonical = json.dumps(
        {"accepted": accepted, "revoked": sorted(revoked),
         "as_of": as_of}, sort_keys=True, ensure_ascii=False)
    return {"as_of": as_of, "install_order": order,
            "accepted": accepted,
            "refused": [{"sku": s, "reasons": r}
                        for s, r in sorted(refused.items())],
            "accepted_count": len(accepted),
            "refused_count": len(refused),
            "manifest_sha256": hashlib.sha256(
                canonical.encode()).hexdigest(),
            "method": "topologia DFS + propagação de licença mais "
                      "restritiva + revogação/expiração transitivas",
            "limits": "gate sobre metadados declarados; catálogo "
                      "licenciado real/ecossistema/base instalada "
                      "segue lacuna — nenhum conteúdo de terceiro é "
                      "inventado ou distribuído"}


# --------------------------------------- atlas UV multi-carta
def uv_atlas_multichart(vertices, faces, atlas_px=1024, padding_px=4):
    """Atlas multi-carta: faces agrupadas por eixo dominante da
    normal (até 6 cartas), projeção planar por carta, escala comum
    px/m máxima por busca binária com empacotamento em prateleiras
    incluindo padding (bleed), UV por canto de face, distorção de
    área por face e níveis de mip do atlas. Parametrização conforme
    por carta segue lacuna nomeada."""
    verts = [[_f(c, "vertices") for c in v] for v in vertices or []]
    tris = [[int(i) for i in f] for f in faces or []]
    atlas = int(atlas_px)
    pad = _f(padding_px, "padding_px")
    if len(verts) < 4 or not tris or atlas < 64 or pad < 0 or \
            any(len(v) != 3 for v in verts) or \
            any(len(f) != 3 or any(i < 0 or i >= len(verts)
                                   for i in f) for f in tris):
        raise ValueError("malha triangular/atlas válidos esperados")
    charts = {}
    for fi, (a, b, c) in enumerate(tris):
        u = [verts[b][k] - verts[a][k] for k in range(3)]
        v = [verts[c][k] - verts[a][k] for k in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
             u[0] * v[1] - u[1] * v[0]]
        nl = math.sqrt(sum(x * x for x in n))
        if nl <= 0:
            raise ValueError("face degenerada nomeada")
        axis = max(range(3), key=lambda k: abs(n[k]))
        key = (axis, 1 if n[axis] > 0 else -1)
        charts.setdefault(key, []).append(fi)
    chart_rows = []
    for (axis, sign), fis in sorted(charts.items()):
        keep = [k for k in range(3) if k != axis]
        pts = {i: (verts[i][keep[0]], verts[i][keep[1]])
               for fi in fis for i in tris[fi]}
        minx = min(p[0] for p in pts.values())
        miny = min(p[1] for p in pts.values())
        maxx = max(p[0] for p in pts.values())
        maxy = max(p[1] for p in pts.values())
        chart_rows.append({"axis": axis, "sign": sign, "faces": fis,
                           "keep": keep, "origin": (minx, miny),
                           "size_m": (maxx - minx, maxy - miny)})
    if any(w <= 0 or h <= 0 for w, h in
           (r["size_m"] for r in chart_rows)):
        raise ValueError("carta degenerada nomeada")

    def pack(scale):
        x = y = shelf_h = 0.0
        placed = []
        for r in chart_rows:
            w = r["size_m"][0] * scale + 2 * pad
            h = r["size_m"][1] * scale + 2 * pad
            if w > atlas or h > atlas:
                return None
            if x + w > atlas:
                y += shelf_h
                x, shelf_h = 0.0, 0.0
            if y + h > atlas:
                return None
            placed.append((x, y))
            x += w
            shelf_h = max(shelf_h, h)
        return placed

    lo, hi = 0.0, atlas / min(min(r["size_m"]) for r in chart_rows)
    for _ in range(60):
        mid = (lo + hi) / 2
        if pack(mid) is not None:
            lo = mid
        else:
            hi = mid
    scale, placed = lo, pack(lo)
    if placed is None or scale <= 0:
        raise ValueError("atlas não comporta as cartas nomeado")
    face_uv, distortions = [None] * len(tris), []
    chart_out, used_px = [], 0.0
    for r, (ox, oy) in zip(chart_rows, placed):
        w_px = r["size_m"][0] * scale
        h_px = r["size_m"][1] * scale
        used_px += w_px * h_px
        chart_out.append({
            "axis": "xyz"[r["axis"]],
            "sign": "+" if r["sign"] > 0 else "-",
            "face_count": len(r["faces"]),
            "rect_px": [ox + pad, oy + pad, w_px, h_px]})
        for fi in r["faces"]:
            a, b, c = tris[fi]
            uvs = []
            for i in tris[fi]:
                px = verts[i][r["keep"][0]] - r["origin"][0]
                py = verts[i][r["keep"][1]] - r["origin"][1]
                uvs.append([(ox + pad + px * scale) / atlas,
                            (oy + pad + py * scale) / atlas])
            face_uv[fi] = uvs
            u = [verts[b][k] - verts[a][k] for k in range(3)]
            v = [verts[c][k] - verts[a][k] for k in range(3)]
            area3d = 0.5 * math.sqrt(
                (u[1] * v[2] - u[2] * v[1]) ** 2
                + (u[2] * v[0] - u[0] * v[2]) ** 2
                + (u[0] * v[1] - u[1] * v[0]) ** 2)
            det2 = ((uvs[1][0] - uvs[0][0]) * (uvs[2][1] - uvs[0][1])
                    - (uvs[2][0] - uvs[0][0])
                    * (uvs[1][1] - uvs[0][1]))
            distortions.append(abs(det2) / 2 / area3d
                               / (scale / atlas) ** 2)
    return {"chart_count": len(chart_rows), "charts": chart_out,
            "face_count": len(tris), "face_uv": face_uv,
            "uv_in_unit_square": all(
                0 <= u <= 1 and 0 <= v <= 1
                for uvs in face_uv for u, v in uvs),
            "px_per_m": scale, "atlas_px": atlas,
            "padding_px": pad,
            "occupancy": used_px / atlas ** 2,
            "mip_levels": int(math.log2(atlas)) + 1,
            "area_distortion_mean": sum(distortions) / len(distortions),
            "area_distortion_max": max(distortions),
            "method": "cartas por eixo dominante + projeção planar + "
                      "escala comum máxima (busca binária) + "
                      "prateleiras com padding/bleed",
            "limits": "projeção planar por carta (costuras visíveis "
                      "entre cartas); parametrização conforme de "
                      "produção/atlas com mip-bleed validado em GPU "
                      "segue lacuna"}


# --------------------------------------- clash exato triângulo×triângulo
def _tri_plane_segment(tri, point, normal):
    d = [sum(normal[k] * (p[k] - point[k]) for k in range(3))
         for p in tri]
    if all(abs(x) < 1e-12 for x in d):
        return "coplanar"
    pts = []
    for i in range(3):
        a, b, da, db = tri[i], tri[(i + 1) % 3], d[i], d[(i + 1) % 3]
        if abs(da) < 1e-12:
            pts.append(list(a))
        if (da < 0) != (db < 0) and abs(da) >= 1e-12 \
                and abs(db) >= 1e-12:
            t = da / (da - db)
            pts.append([a[k] + t * (b[k] - a[k]) for k in range(3)])
    uniq = []
    for p in pts:
        if not any(math.dist(p, q) < 1e-12 for q in uniq):
            uniq.append(p)
    return uniq[:2] if len(uniq) >= 2 else uniq


def triangle_clash_exact(elements):
    """Clash exato entre malhas triangulares declaradas: segmento de
    interseção triângulo×triângulo pela sobreposição dos segmentos
    plano×triângulo sobre a reta comum; coplanar nomeado, nunca
    fingido. Kernel B-rep aparado de produção segue lacuna."""
    elems = []
    for e in elements or []:
        tris = []
        for t in e.get("triangles") or []:
            tri = [[_f(c, "triangles") for c in p] for p in t]
            if len(tri) != 3 or any(len(p) != 3 for p in tri):
                raise ValueError("triangles 3x3 esperados")
            tris.append(tri)
        if not tris:
            raise ValueError("elements com triangles esperados")
        elems.append({"id": e.get("id"), "triangles": tris})
    if len(elems) < 2:
        raise ValueError("elements >= 2 esperados")
    pairs = []
    for i in range(len(elems)):
        for j in range(i + 1, len(elems)):
            hits, coplanar = [], 0
            for ta in elems[i]["triangles"]:
                ua = [ta[1][k] - ta[0][k] for k in range(3)]
                va = [ta[2][k] - ta[0][k] for k in range(3)]
                na = [ua[1] * va[2] - ua[2] * va[1],
                      ua[2] * va[0] - ua[0] * va[2],
                      ua[0] * va[1] - ua[1] * va[0]]
                la = math.sqrt(sum(x * x for x in na))
                if la <= 0:
                    raise ValueError("triângulo degenerado nomeado")
                na = [x / la for x in na]
                for tb in elems[j]["triangles"]:
                    ub = [tb[1][k] - tb[0][k] for k in range(3)]
                    vb = [tb[2][k] - tb[0][k] for k in range(3)]
                    nb = [ub[1] * vb[2] - ub[2] * vb[1],
                          ub[2] * vb[0] - ub[0] * vb[2],
                          ub[0] * vb[1] - ub[1] * vb[0]]
                    lb = math.sqrt(sum(x * x for x in nb))
                    if lb <= 0:
                        raise ValueError("triângulo degenerado nomeado")
                    nb = [x / lb for x in nb]
                    seg_b = _tri_plane_segment(tb, ta[0], na)
                    seg_a = _tri_plane_segment(ta, tb[0], nb)
                    if seg_b == "coplanar" or seg_a == "coplanar":
                        coplanar += 1
                        continue
                    if len(seg_b) < 2 or len(seg_a) < 2:
                        continue
                    direction = [na[1] * nb[2] - na[2] * nb[1],
                                 na[2] * nb[0] - na[0] * nb[2],
                                 na[0] * nb[1] - na[1] * nb[0]]
                    dl = math.sqrt(sum(x * x for x in direction))
                    if dl < 1e-12:
                        continue
                    direction = [x / dl for x in direction]
                    origin = seg_a[0]
                    def proj(p):
                        return sum(direction[k] * (p[k] - origin[k])
                                   for k in range(3))
                    lo = max(min(proj(seg_a[0]), proj(seg_a[1])),
                             min(proj(seg_b[0]), proj(seg_b[1])))
                    hi = min(max(proj(seg_a[0]), proj(seg_a[1])),
                             max(proj(seg_b[0]), proj(seg_b[1])))
                    if hi - lo > 1e-12:
                        hits.append({
                            "segment": [
                                [origin[k] + lo * direction[k]
                                 for k in range(3)],
                                [origin[k] + hi * direction[k]
                                 for k in range(3)]],
                            "length_m": hi - lo})
            pairs.append({
                "a": elems[i]["id"], "b": elems[j]["id"],
                "verdict": "intersecao_exata" if hits else
                           ("coplanar_nomeado" if coplanar
                            else "sem_intersecao"),
                "hit_count": len(hits), "hits": hits,
                "coplanar_pairs": coplanar,
                "total_intersection_length_m":
                    sum(h["length_m"] for h in hits)})
    return {"pairs": pairs, "pair_count": len(pairs),
            "method": "segmentos plano×triângulo sobrepostos na reta "
                      "comum (interseção exata declarada)",
            "limits": "malhas triangulares declaradas; kernel B-rep "
                      "aparado/booleanas de produção segue lacuna — "
                      "CATIA/SolidWorks à frente"}


# --------------------------------------- SSI superfície×superfície
def _solve3(m, b):
    a = [row[:] + [b[i]] for i, row in enumerate(m)]
    for col in range(3):
        piv = max(range(col, 3), key=lambda r: abs(a[r][col]))
        if abs(a[piv][col]) < 1e-18:
            return None
        a[col], a[piv] = a[piv], a[col]
        for r in range(3):
            if r != col:
                f = a[r][col] / a[col][col]
                for c in range(col, 4):
                    a[r][c] -= f * a[col][c]
    return [a[i][3] / a[i][i] for i in range(3)]


def nurbs_ssi_surface_surface(net_a, net_b, grid=21):
    """SSI geral (recorte): sementes por proximidade em grade nos dois
    retalhos NURBS + refinamento Gauss-Newton em (u1,v1,u2,v2) com
    resíduo medido, deduplicação e encadeamento por projeção no eixo
    principal declarado. SSI de produção (tolerância certificada,
    singularidades) segue lacuna."""
    na = k11._net3(net_a, "net_a")
    nb = k11._net3(net_b, "net_b")
    grid = max(5, min(int(grid), 41))

    def make(net):
        ku = k11._knots(len(net), 3)
        kv = k11._knots(len(net[0]), 3)
        w = [[1.0] * len(net[0]) for _ in net]
        return lambda u, v: k11._nurbs_point_partials(
            net, w, ku, kv, 3, 3, u, v)

    fa, fb = make(na), make(nb)
    samples_a = [(i / (grid - 1), j / (grid - 1),
                  fa(i / (grid - 1), j / (grid - 1))[0])
                 for i in range(grid) for j in range(grid)]
    samples_b = [(i / (grid - 1), j / (grid - 1),
                  fb(i / (grid - 1), j / (grid - 1))[0])
                 for i in range(grid) for j in range(grid)]
    spacing = max(math.dist(samples_a[s][2], samples_a[s + grid][2])
                  for s in range(len(samples_a) - grid))
    threshold = 3 * spacing
    seeds = []
    for ua, va, pa in samples_a:
        best = min(samples_b, key=lambda s: math.dist(pa, s[2]))
        if math.dist(pa, best[2]) < threshold:
            seeds.append([ua, va, best[0], best[1]])
    points = []
    for seed in seeds:
        x = list(seed)
        for _ in range(30):
            sa, sua, sva = fa(x[0], x[1])
            sb, sub, svb = fb(x[2], x[3])
            f = [sa[k] - sb[k] for k in range(3)]
            if math.sqrt(sum(v * v for v in f)) < 1e-13:
                break
            jac = [[sua[k], sva[k], -sub[k], -svb[k]]
                   for k in range(3)]
            jjt = [[sum(jac[r][c] * jac[s][c] for c in range(4))
                    + (1e-12 if r == s else 0.0)
                    for s in range(3)] for r in range(3)]
            y = _solve3(jjt, f)
            if y is None:
                break
            step = [-sum(jac[r][c] * y[r] for r in range(3))
                    for c in range(4)]
            x = [min(max(x[c] + step[c], 0.0), 1.0) for c in range(4)]
        sa = fa(x[0], x[1])[0]
        sb = fb(x[2], x[3])[0]
        residual = math.dist(sa, sb)
        if residual < 1e-9 and not any(
                math.dist(sa, p["point_3d"]) < 0.02 for p in points):
            points.append({"point_3d": sa, "uv_a": x[:2],
                           "uv_b": x[2:], "residual_m": residual})
    if points:
        first, last = points[0]["point_3d"], points[-1]["point_3d"]
        axis = [last[k] - first[k] for k in range(3)]
        if math.sqrt(sum(v * v for v in axis)) < 1e-12:
            axis = [1.0, 1.0, 1.0]
        points.sort(key=lambda p: sum(axis[k] * p["point_3d"][k]
                                      for k in range(3)))
    length = sum(math.dist(points[i]["point_3d"],
                           points[i + 1]["point_3d"])
                 for i in range(len(points) - 1))
    return {"point_count": len(points), "points": points,
            "polyline_length_m": length,
            "max_residual_m": max((p["residual_m"] for p in points),
                                  default=None),
            "seed_count": len(seeds), "empty_named": not points,
            "method": "sementes em grade + Gauss-Newton (u1,v1,u2,v2) "
                      "+ dedupe/encadeamento declarados",
            "limits": "SSI de dois retalhos únicos sem singularidade "
                      "declarada; kernel B-rep aparado/SSI certificado "
                      "de produção segue lacuna — CATIA/SolidWorks "
                      "à frente"}


# --------------------------------------- Classe-A interativa HTML/JS
def classe_a_interactive_html(control_net, drag_point=None,
                              drag_delta=None):
    """Classe-A interativa como artefato: HTML/JS autocontido gerado
    (canvas, arrasto de ponto de controle por pointer events, zebra
    recalculada no cliente a cada movimento, sem referência externa)
    + prova em Python do passo arrasto→fairing com salto de highlight
    medido. GPU/tempo real de produção segue lacuna."""
    net = k11._net3(control_net, "control_net")
    point = list(drag_point or [1, 1])
    delta = list(drag_delta or [0, 0, 0.3])
    drag = k13.classe_a_drag(net, point, delta)
    net_json = json.dumps(net)
    html = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>Classe-A interativa (reversa limpa)</title>
<style>body{font-family:system-ui;background:#1b1f24;color:#e8eaed}
canvas{background:#23272e;touch-action:none}</style></head><body>
<h1>Classe-A — arraste um ponto de controle</h1>
<canvas id="cv" width="640" height="480"></canvas>
<p id="info">zebra recalculada a cada movimento</p>
<script>
"use strict";
var net = __NET__;
var cv = document.getElementById("cv"), ctx = cv.getContext("2d");
function proj(p){ return [60 + p[0]*520, 420 - p[1]*360 - p[2]*90]; }
function draw(){
  ctx.clearRect(0,0,640,480);
  for(var i=0;i<net.length-1;i++) for(var j=0;j<net[0].length-1;j++){
    var a=net[i][j], b=net[i+1][j], c=net[i][j+1];
    var u=[b[0]-a[0],b[1]-a[1],b[2]-a[2]], v=[c[0]-a[0],c[1]-a[1],c[2]-a[2]];
    var n=[u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]];
    var nl=Math.hypot(n[0],n[1],n[2])||1; n=n.map(function(x){return x/nl;});
    var stripe=Math.floor(Math.atan2(n[1],n[0])/Math.PI*8)%2;
    var shade=Math.round(70+160*Math.abs(n[2])*(stripe?0.72:1));
    ctx.fillStyle="rgb("+shade+","+Math.round(shade*0.88)+","+
      Math.round(shade*0.55)+")";
    ctx.beginPath();
    [net[i][j],net[i+1][j],net[i+1][j+1],net[i][j+1]].forEach(
      function(p,k){ var q=proj(p);
        if(k===0) ctx.moveTo(q[0],q[1]); else ctx.lineTo(q[0],q[1]); });
    ctx.closePath(); ctx.fill();
  }
  ctx.fillStyle="#c8a24a";
  net.forEach(function(row){ row.forEach(function(p){
    var q=proj(p); ctx.beginPath(); ctx.arc(q[0],q[1],5,0,7); ctx.fill();
  }); });
}
var dragging=null;
cv.addEventListener("pointerdown", function(ev){
  var best=1e9;
  net.forEach(function(row,i){ row.forEach(function(p,j){
    var q=proj(p), d=Math.hypot(q[0]-ev.offsetX,q[1]-ev.offsetY);
    if(d<best){ best=d; dragging=[i,j]; }
  }); });
  if(best>24) dragging=null; else cv.setPointerCapture(ev.pointerId);
});
cv.addEventListener("pointermove", function(ev){
  if(!dragging) return;
  var p=net[dragging[0]][dragging[1]];
  p[0]=(ev.offsetX-60)/520; p[1]=(420-ev.offsetY-p[2]*90)/360;
  draw();
  document.getElementById("info").textContent=
    "ponto "+dragging+" em "+p.map(function(x){return x.toFixed(3);});
});
cv.addEventListener("pointerup", function(){ dragging=null; });
draw();
</script></body></html>""".replace("__NET__", net_json)
    return {"html": html, "html_bytes": len(html.encode()),
            "external_references": html.count("http://")
            + html.count("https://"),
            "interactive_hooks": ["pointerdown", "pointermove",
                                  "pointerup", "canvas"],
            "drag_proof": {
                "dragged_point": drag["dragged_point"],
                "dragged_point_preserved":
                    drag["dragged_point_preserved"],
                "highlight_jump_deg_before":
                    drag["highlight_jump_deg_before"],
                "highlight_jump_deg_raw_drag":
                    drag["highlight_jump_deg_raw_drag"],
                "highlight_jump_deg_after_fairing":
                    drag["highlight_jump_deg_after_fairing"]},
            "method": "HTML/JS original gerado (canvas + pointer "
                      "events + zebra por normal) + prova "
                      "arrasto/fairing em Python",
            "limits": "interativo 2D projetado no cliente; Classe-A "
                      "interativa GPU/tempo real de produção segue "
                      "lacuna — Alias/CATIA à frente"}


# --------------------------------------- nesting com retalhos
def nesting_remnants(parts, sheet_w, sheet_d, remnants=None,
                     kerf_m=0.0, min_remnant_m=0.1):
    """Nesting industrial com inventário: peças retangulares (grão
    travado respeitado) entram primeiro nos retalhos declarados
    (best-fit guilhotina), depois em chapas novas; sobras >= mínimo
    voltam como retalhos gerados nomeados. Ótimo global industrial
    em escala segue lacuna."""
    sw, sd = _f(sheet_w, "sheet_w"), _f(sheet_d, "sheet_d")
    kerf, min_r = _f(kerf_m, "kerf_m"), _f(min_remnant_m,
                                           "min_remnant_m")
    if sw <= 0 or sd <= 0 or kerf < 0 or min_r < 0:
        raise ValueError("sheet/kerf/min_remnant válidos esperados")
    rects = []
    for p in parts or []:
        for _ in range(int(p.get("qty", 1))):
            w, d = _f(p["w"], "w"), _f(p["d"], "d")
            locked = bool(p.get("grain_locked", False))
            if w <= 0 or d <= 0 or not (
                    (w <= sw and d <= sd)
                    or (not locked and d <= sw and w <= sd)):
                raise ValueError(
                    f"peça {p.get('name', '?')} não cabe na chapa"
                    + (" com grão travado (rotação recusada nomeada)"
                       if locked else ""))
            rects.append((p.get("name", "?"), w, d, locked))
    if not rects or len(rects) > 400:
        raise ValueError("1..400 peças esperadas")
    bins = []
    for r in remnants or []:
        w, d = _f(r["w"], "remnants.w"), _f(r["d"], "remnants.d")
        if w <= 0 or d <= 0:
            raise ValueError("retalho positivo esperado")
        bins.append({"id": str(r.get("id", f"RET-{len(bins) + 1}")),
                     "kind": "retalho", "w": w, "d": d,
                     "free": [(0.0, 0.0, w, d)], "used_area": 0.0})
    rects.sort(key=lambda r: -r[1] * r[2])
    placements, new_sheets = [], 0
    for name, w0, d0, locked in rects:
        options = [(w0, d0)] + ([] if locked or w0 == d0
                                else [(d0, w0)])
        best = None
        for bi, b in enumerate(bins):
            for fi, (fx, fy, fw, fd) in enumerate(b["free"]):
                for w, d in options:
                    if w <= fw + 1e-12 and d <= fd + 1e-12:
                        key = (fw * fd - w * d, bi, fi)
                        if best is None or key < best[0]:
                            best = (key, bi, fi, w, d)
        if best is None:
            new_sheets += 1
            bins.append({"id": f"CHAPA-{new_sheets}", "kind": "nova",
                         "w": sw, "d": sd,
                         "free": [(0.0, 0.0, sw, sd)],
                         "used_area": 0.0})
            bi = len(bins) - 1
            w, d = next((w, d) for w, d in options
                        if w <= sw and d <= sd)
            best = (None, bi, 0, w, d)
        _key, bi, fi, w, d = best
        b = bins[bi]
        fx, fy, fw, fd = b["free"].pop(fi)
        placements.append({"name": name, "bin": b["id"],
                           "bin_kind": b["kind"], "x": fx, "y": fy,
                           "w": w, "d": d})
        b["used_area"] += w * d
        right_w = fw - w - kerf
        top_d = fd - d - kerf
        if right_w > 1e-12:
            b["free"].append((fx + w + kerf, fy, right_w, d))
        if top_d > 1e-12:
            b["free"].append((fx, fy + d + kerf, fw, top_d))
    generated = [{"bin": b["id"], "x": fx, "y": fy, "w": fw, "d": fd}
                 for b in bins for fx, fy, fw, fd in b["free"]
                 if fw >= min_r and fd >= min_r]
    used_bins = [b for b in bins if b["used_area"] > 0]
    total_area = sum(b["w"] * b["d"] for b in used_bins)
    parts_area = sum(w * d for _n, w, d, _l in rects)
    return {"placements": placements, "piece_count": len(rects),
            "new_sheet_count": new_sheets,
            "remnant_bins_used": sum(1 for b in used_bins
                                     if b["kind"] == "retalho"),
            "remnants_generated": generated,
            "remnant_generated_count": len(generated),
            "utilization_of_used_bins": parts_area / total_area
            if total_area else 0.0,
            "lower_bound_new_sheets": max(0, math.ceil(
                (parts_area - sum(_f(r["w"], "w") * _f(r["d"], "d")
                                  for r in remnants or []))
                / (sw * sd) - 1e-12)),
            "method": "best-fit guilhotina retalhos-primeiro + kerf + "
                      "grão travado + sobras nomeadas",
            "limits": "retângulos/guillhotina declarados; nesting "
                      "ótimo global industrial em escala segue lacuna"}


# --------------------------------------- casca fechada: volume/Euler
def shell_volume_convergence(patches, samples=9):
    """Casca multi-retalho NURBS: amostragem em duas resoluções,
    soldagem de vértices, manifold/Euler do complexo, área e volume
    por divergência (Σ a·(b×c)/6) com delta de convergência. Casca
    aberta é nomeada (volume não é sólido). Kernel B-rep aparado de
    produção segue lacuna."""
    if not patches:
        raise ValueError("patches esperados")
    nets = [k11._net3(p, "patches") for p in patches]
    base = max(3, min(int(samples), 25))

    def build(n):
        verts, index, tris = [], {}, []
        for net in nets:
            ku = k11._knots(len(net), 3)
            kv = k11._knots(len(net[0]), 3)
            w = [[1.0] * len(net[0]) for _ in net]
            grid_idx = []
            for i in range(n):
                row = []
                for j in range(n):
                    p = k11._nurbs_point_partials(
                        net, w, ku, kv, 3, 3, i / (n - 1),
                        j / (n - 1))[0]
                    key = tuple(round(c, 9) for c in p)
                    if key not in index:
                        index[key] = len(verts)
                        verts.append(p)
                    row.append(index[key])
                grid_idx.append(row)
            for i in range(n - 1):
                for j in range(n - 1):
                    a, b = grid_idx[i][j], grid_idx[i + 1][j]
                    c, d = grid_idx[i + 1][j + 1], grid_idx[i][j + 1]
                    if len({a, b, c}) == 3:
                        tris.append((a, b, c))
                    if len({a, c, d}) == 3:
                        tris.append((a, c, d))
        volume6, area = 0.0, 0.0
        edges = {}
        for a, b, c in tris:
            pa, pb, pc = verts[a], verts[b], verts[c]
            cross = [pb[1] * pc[2] - pb[2] * pc[1],
                     pb[2] * pc[0] - pb[0] * pc[2],
                     pb[0] * pc[1] - pb[1] * pc[0]]
            volume6 += sum(pa[k] * cross[k] for k in range(3))
            u = [pb[k] - pa[k] for k in range(3)]
            v = [pc[k] - pa[k] for k in range(3)]
            area += 0.5 * math.sqrt(
                (u[1] * v[2] - u[2] * v[1]) ** 2
                + (u[2] * v[0] - u[0] * v[2]) ** 2
                + (u[0] * v[1] - u[1] * v[0]) ** 2)
            for e in ((a, b), (b, c), (c, a)):
                key = tuple(sorted(e))
                edges[key] = edges.get(key, 0) + 1
        return {"samples": n, "vertex_count": len(verts),
                "face_count": len(tris), "edge_count": len(edges),
                "euler": len(verts) - len(edges) + len(tris),
                "closed_manifold": all(v == 2 for v in edges.values()),
                "open_edge_count": sum(1 for v in edges.values()
                                       if v != 2),
                "area_m2": area, "volume_m3": abs(volume6) / 6}
    coarse, fine = build(base), build(2 * base - 1)
    return {"patch_count": len(nets), "coarse": coarse, "fine": fine,
            "volume_convergence_delta_m3":
                abs(fine["volume_m3"] - coarse["volume_m3"]),
            "closed_named": fine["closed_manifold"],
            "method": "amostragem NURBS soldada + divergência + "
                      "Euler/manifold em duas resoluções",
            "limits": "casca amostrada declarada; kernel B-rep "
                      "aparado/booleanas de produção segue lacuna — "
                      "CATIA/SolidWorks à frente"}
