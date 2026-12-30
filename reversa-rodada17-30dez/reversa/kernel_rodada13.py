"""Kernel rodada 13 (continuação 14, 30/12/2026) — clean-room original.

Aprofunda os gaps nomeados da rodada 12 sem copiar código/assets/UI de
terceiros: expansão de blocos DXF (INSERT com escala/rotação/aninhado),
atlas UV MVS com empacotamento e distorção medida, diff de versões de
catálogo com veredito de compatibilidade, checagem de requisitos de
propriedade tipo IDS, costura de casca multi-retalho NURBS com grafo de
adjacência/Euler, arrasto interativo Classe-A com fairing restrito,
nesting branch-and-bound com certificado no espaço declarado e
validação de dano (início de delaminação) contra pontos declarados.
Só stdlib. Parcial declarado nunca é paridade: cada função nomeia o
limite e quem segue à frente.
"""
import itertools, math
from . import kernel_rodada11 as k11, kernel_rodada12 as k12


def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: finito esperado")
    return v


# --------------------------------------- DXF: expansão de blocos
def _dxf_pairs(text):
    if not text or not str(text).strip():
        raise ValueError("dxf: texto ASCII esperado")
    lines = [ln.strip() for ln in str(text).splitlines()]
    if len(lines) % 2:
        lines.append("")
    return [(lines[i], lines[i + 1]) for i in range(0, len(lines), 2)]


def _dxf_entities(pairs):
    """(blocks, entities): blocks nome->{base, entities}; entities da
    seção ENTITIES. Entidade = {type, codes:[(code,val)]}."""
    blocks, entities = {}, []
    section, cur_block, cur = None, None, None

    def flush():
        nonlocal cur
        if cur is not None:
            if cur_block is not None:
                blocks[cur_block]["entities"].append(cur)
            elif section == "ENTITIES":
                entities.append(cur)
            cur = None

    i = 0
    while i < len(pairs):
        code, val = pairs[i]
        if code == "0" and val == "SECTION" and i + 1 < len(pairs):
            section = pairs[i + 1][1]
            i += 2
            continue
        if code == "0" and val == "ENDSEC":
            flush()
            section, cur_block = None, None
            i += 1
            continue
        if section == "BLOCKS" and code == "0" and val == "BLOCK":
            flush()
            cur_block = None
            cur = {"type": "BLOCK", "codes": []}
            i += 1
            continue
        if section == "BLOCKS" and code == "0" and val == "ENDBLK":
            flush()
            cur_block = None
            i += 1
            continue
        if code == "0" and section in ("BLOCKS", "ENTITIES"):
            flush()
            cur = {"type": val, "codes": []}
            i += 1
            continue
        if cur is not None and section in ("BLOCKS", "ENTITIES"):
            cur["codes"].append((code, val))
            if cur["type"] == "BLOCK" and code == "2" \
                    and cur_block is None:
                cur_block = val
                blocks.setdefault(val, {"base": [0.0, 0.0],
                                        "entities": []})
                cur = None
            elif cur_block is not None and code in ("10", "20") \
                    and not blocks[cur_block]["entities"] \
                    and cur is None:
                pass
        i += 1
    flush()
    return blocks, entities


def _vals(ent, code):
    return [float(v) for c, v in ent["codes"] if c == code]


def _first(ent, code, default=None):
    for c, v in ent["codes"]:
        if c == code:
            return v
    return default


def dxf_expand_blocks(text):
    """Expande INSERT (escala/rotação/aninhado, ciclo recusado nomeado)
    de LINE/CIRCLE/LWPOLYLINE de blocos DXF ASCII para geometria plana
    com comprimento/bbox exatos da transformada. DWG binário segue
    recusado; elipse por escala não uniforme é nomeada, não fingida."""
    pairs = _dxf_pairs(text)
    # base point de cada bloco: códigos 10/20 logo após o nome (2)
    blocks, entities = _dxf_entities(pairs)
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
    expanded, unresolved, named = [], [], []

    def expand(ent, xf, stack):
        # xf: (ox, oy, cos, sin, sx, sy) p' = o + R*(s*(p))
        ox, oy, co, si, sx, sy = xf

        def tp(p):
            x, y = sx * p[0], sy * p[1]
            return [ox + co * x - si * y, oy + si * x + co * y]

        t = ent["type"]
        if t == "LINE":
            a = tp((_vals(ent, "10")[0], _vals(ent, "20")[0]))
            b = tp((_vals(ent, "11")[0], _vals(ent, "21")[0]))
            expanded.append({"type": "LINE", "points": [a, b],
                             "length": math.dist(a, b)})
        elif t == "CIRCLE":
            c = tp((_vals(ent, "10")[0], _vals(ent, "20")[0]))
            r = _vals(ent, "40")[0]
            if abs(abs(sx) - abs(sy)) > 1e-12:
                named.append("CIRCLE sob escala não uniforme viraria "
                             "elipse — nomeado, não expandido")
                return
            rr = r * abs(sx)
            expanded.append({"type": "CIRCLE", "center": c,
                             "radius": rr, "length": 2 * math.pi * rr})
        elif t == "LWPOLYLINE":
            pts = [tp(p) for p in zip(_vals(ent, "10"),
                                      _vals(ent, "20"))]
            closed = any(c == "70" and int(float(v)) & 1
                         for c, v in ent["codes"])
            seq = pts + ([pts[0]] if closed and pts else [])
            length = sum(math.dist(seq[i], seq[i + 1])
                         for i in range(len(seq) - 1))
            expanded.append({"type": "LWPOLYLINE", "points": pts,
                             "closed": closed, "length": length})
        elif t == "INSERT":
            bname = _first(ent, "2")
            if bname not in blocks:
                unresolved.append(bname)
                return
            if bname in stack:
                named.append(f"ciclo de blocos recusado: {bname}")
                return
            if len(stack) >= 8:
                named.append(f"aninhamento >8 recusado: {bname}")
                return
            ix = _vals(ent, "10")[0] if _vals(ent, "10") else 0.0
            iy = _vals(ent, "20")[0] if _vals(ent, "20") else 0.0
            isx = _vals(ent, "41")[0] if _vals(ent, "41") else 1.0
            isy = _vals(ent, "42")[0] if _vals(ent, "42") else isx
            rot = math.radians(_vals(ent, "50")[0]
                               if _vals(ent, "50") else 0.0)
            base = blocks[bname]["base"]
            # compõe: local -> bloco (p-base, escala, rotação, insert)
            # -> xf externo
            co2, si2 = math.cos(rot), math.sin(rot)

            def local(p):
                x, y = isx * (p[0] - base[0]), isy * (p[1] - base[1])
                return (ix + co2 * x - si2 * y, iy + si2 * x + co2 * y)

            # transformada composta afim geral via 3 pontos
            o = tp(local((0.0, 0.0)))
            ex = tp(local((1.0, 0.0)))
            ey = tp(local((0.0, 1.0)))
            # decompõe p/ forma (o, R, s) só se ortogonal; senão recursão
            # com matriz cheia embutida num pseudo-xf via fechamento:
            m = [[ex[0] - o[0], ey[0] - o[0]],
                 [ex[1] - o[1], ey[1] - o[1]]]
            for sub in blocks[bname]["entities"]:
                expand_matrix(sub, o, m, stack + [bname])
        else:
            named.append(f"entidade não expandida nomeada: {t}")

    def expand_matrix(ent, o, m, stack):
        # converte matriz afim 2x2 p/ (o, cos, sin, sx, sy) quando é
        # rotação×escala diagonal; senão nomeia o limite
        sx = math.hypot(m[0][0], m[1][0])
        sy = math.hypot(m[0][1], m[1][1])
        if sx == 0 or sy == 0:
            named.append("transformada degenerada recusada")
            return
        co, si = m[0][0] / sx, m[1][0] / sx
        # segunda coluna deve ser (-si*sy, co*sy) (sem cisalhamento)
        if abs(m[0][1] + si * sy) > 1e-9 or abs(m[1][1] - co * sy) > 1e-9:
            named.append("cisalhamento de bloco não suportado nomeado")
            return
        expand(ent, (o[0], o[1], co, si, sx, sy), stack)

    for ent in entities:
        expand(ent, (0.0, 0.0, 1.0, 0.0, 1.0, 1.0), [])
    bbox = None
    for e in expanded:
        pts = e.get("points") or [[e["center"][0] - e["radius"],
                                   e["center"][1] - e["radius"]],
                                  [e["center"][0] + e["radius"],
                                   e["center"][1] + e["radius"]]]
        for x, y in pts:
            bbox = [x, y, x, y] if bbox is None else [
                min(bbox[0], x), min(bbox[1], y),
                max(bbox[2], x), max(bbox[3], y)]
    return {"block_definitions": sorted(blocks),
            "expanded_entities": expanded,
            "expanded_count": len(expanded),
            "total_length": sum(e["length"] for e in expanded),
            "bbox": bbox, "unresolved_inserts": unresolved,
            "named_not_expanded": named,
            "method": "INSERT expandido com escala/rotação/aninhamento "
                      "e ciclo recusado; comprimento/bbox da "
                      "transformada exata",
            "limits": "subconjunto DXF ASCII (LINE/CIRCLE/LWPOLYLINE/"
                      "INSERT); DWG binário proprietário segue recusado "
                      "por decisão clean-room — Autodesk à frente em "
                      "DWG nativo; atributos/xrefs/hatch fora"}


# --------------------------------------- MVS: atlas UV
def mvs_uv_atlas(images, cameras, depths, atlas_px=1024, gutter_px=2,
                 max_cost=400.0):
    """Malha densa MVS (rodada 12) + atlas UV: cartas por eixo dominante
    da normal, projeção planar por carta, empacotamento em prateleiras
    com maior densidade (px/m) que cabe no atlas e distorção de área
    medida por face. Atlas de produção segue lacuna nomeada."""
    atlas_px = int(atlas_px)
    gutter = _f(gutter_px, "gutter_px")
    if atlas_px < 64 or gutter < 0:
        raise ValueError("atlas_px>=64 e gutter_px>=0 esperados")
    mesh = k12.mvs_dense_mesh(images, cameras, depths, max_cost)
    verts, faces = mesh["mesh"]["vertices"], mesh["mesh"]["faces"]
    if not faces:
        raise ValueError("malha MVS sem faces p/ atlas")
    charts = {}
    for fi, (a, b, c) in enumerate(faces):
        u = [verts[b][k] - verts[a][k] for k in range(3)]
        v = [verts[c][k] - verts[a][k] for k in range(3)]
        n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2],
             u[0] * v[1] - u[1] * v[0]]
        axis = max(range(3), key=lambda k: abs(n[k]))
        charts.setdefault(axis, []).append(fi)
    chart_list = []
    for axis, fis in sorted(charts.items()):
        others = [k for k in range(3) if k != axis]
        used = sorted({idx for fi in fis for idx in faces[fi]})
        proj = {idx: (verts[idx][others[0]], verts[idx][others[1]])
                for idx in used}
        xs = [p[0] for p in proj.values()]
        ys = [p[1] for p in proj.values()]
        chart_list.append({"axis": axis, "faces": fis, "proj": proj,
                           "min": (min(xs), min(ys)),
                           "size_m": (max(xs) - min(xs),
                                      max(ys) - min(ys))})

    def pack(scale):
        # prateleiras: ordena por altura desc, devolve offsets ou None
        order = sorted(range(len(chart_list)),
                       key=lambda i: -chart_list[i]["size_m"][1])
        offsets, x, y, row_h = {}, 0.0, 0.0, 0.0
        for i in order:
            w = chart_list[i]["size_m"][0] * scale + gutter
            h = chart_list[i]["size_m"][1] * scale + gutter
            if w > atlas_px or h > atlas_px:
                return None
            if x + w > atlas_px:
                x, y, row_h = 0.0, y + row_h, 0.0
            if y + h > atlas_px:
                return None
            offsets[i] = (x, y)
            x += w
            row_h = max(row_h, h)
        return offsets

    lo, hi = 0.0, 1.0
    while pack(hi) is not None and hi < 1e7:
        lo, hi = hi, hi * 2
    for _ in range(50):
        mid = (lo + hi) / 2
        if pack(mid) is not None:
            lo = mid
        else:
            hi = mid
    scale, offsets = lo, pack(lo)
    uv = {}
    for i, ch in enumerate(chart_list):
        ox, oy = offsets[i]
        for idx, (px, py) in ch["proj"].items():
            uv.setdefault(idx, []).append(
                [(ox + gutter / 2 + (px - ch["min"][0]) * scale)
                 / atlas_px,
                 (oy + gutter / 2 + (py - ch["min"][1]) * scale)
                 / atlas_px])
    distortions = []
    for i, ch in enumerate(chart_list):
        for fi in ch["faces"]:
            a, b, c = faces[fi]
            pa, pb, pc = (ch["proj"][a], ch["proj"][b], ch["proj"][c])
            area2d = abs((pb[0] - pa[0]) * (pc[1] - pa[1])
                         - (pc[0] - pa[0]) * (pb[1] - pa[1])) / 2
            u = [verts[b][k] - verts[a][k] for k in range(3)]
            v = [verts[c][k] - verts[a][k] for k in range(3)]
            area3d = 0.5 * math.sqrt(
                (u[1] * v[2] - u[2] * v[1]) ** 2
                + (u[2] * v[0] - u[0] * v[2]) ** 2
                + (u[0] * v[1] - u[1] * v[0]) ** 2)
            if area3d > 0:
                distortions.append(area2d / area3d)
    used_px = sum((ch["size_m"][0] * scale + gutter)
                  * (ch["size_m"][1] * scale + gutter)
                  for ch in chart_list)
    return {"chart_count": len(chart_list),
            "charts": [{"axis": ch["axis"], "face_count": len(ch["faces"]),
                        "size_m": list(ch["size_m"])}
                       for ch in chart_list],
            "atlas_px": atlas_px, "texel_density_px_per_m": scale,
            "atlas_occupancy_fraction": used_px / atlas_px ** 2,
            "vertex_count": len(verts), "face_count": len(faces),
            "uv_vertex_entries": sum(len(v) for v in uv.values()),
            "uv_sample": [uv[k][0] for k in sorted(uv)[:5]],
            "uv_all_in_unit_square": all(
                0 <= c <= 1 for entries in uv.values()
                for entry in entries for c in entry),
            "area_distortion_mean": (sum(distortions) / len(distortions)
                                     if distortions else None),
            "area_distortion_min": min(distortions) if distortions
            else None,
            "median_depth_m": mesh["median_depth_m"],
            "method": "cartas por eixo dominante + projeção planar + "
                      "prateleiras com densidade máxima binária",
            "limits": "atlas por projeção planar de carta (costuras "
                      "entre cartas, sem parametrização conforme nem "
                      "mip/bleed de produção); fotogrametria de "
                      "produto segue à frente"}


# --------------------------------------- catálogo: diff de versões
def catalog_diff(family, grid_a, grid_b, qty_per_variant=1):
    """Diff auditável entre duas versões do catálogo paramétrico:
    SKUs adicionados/removidos/alterados, delta de massa BOM e
    veredito de compatibilidade (remoção = quebra nomeada)."""
    a = k12.catalog_exchange(family, grid_a, qty_per_variant)
    b = k12.catalog_exchange(family, grid_b, qty_per_variant)
    va = {v["sku"]: v for v in a["variants"]}
    vb = {v["sku"]: v for v in b["variants"]}
    added = sorted(set(vb) - set(va))
    removed = sorted(set(va) - set(vb))
    changed = [{"sku": sku, "mass_a_kg": va[sku]["mass_kg"],
                "mass_b_kg": vb[sku]["mass_kg"]}
               for sku in sorted(set(va) & set(vb))
               if abs(va[sku]["mass_kg"] - vb[sku]["mass_kg"]) > 1e-12]
    return {"family": family,
            "variant_count_a": a["variant_count"],
            "variant_count_b": b["variant_count"],
            "added_skus": added, "removed_skus": removed,
            "changed": changed,
            "bom_mass_a_kg": a["bom_total_mass_kg"],
            "bom_mass_b_kg": b["bom_total_mass_kg"],
            "bom_mass_delta_kg": b["bom_total_mass_kg"]
            - a["bom_total_mass_kg"],
            "manifest_a_sha256": a["manifest_sha256"],
            "manifest_b_sha256": b["manifest_sha256"],
            "breaking": bool(removed),
            "verdict": ("quebra: SKU removido nomeado" if removed else
                        "compatível: só adições/alterações nomeadas"),
            "limits": "diff do catálogo genérico original; catálogo "
                      "licenciado/ecossistema/base instalada segue "
                      "lacuna"}


# --------------------------------------- requisitos tipo IDS
def ids_check(elements, requirements):
    """Checagem de requisitos de propriedade (conceito público tipo
    IDS): aplicabilidade por tipo, presença, tipo de dado, valores
    permitidos e faixa numérica — falha nomeada por elemento/regra.
    Não é certificação buildingSMART."""
    if not elements or not requirements:
        raise ValueError("elements e requirements esperados")
    failures, checked = [], 0
    for el in elements:
        props = el.get("props") or {}
        for req in requirements:
            applies = req.get("applies_to_type")
            if applies and el.get("type") != applies:
                continue
            checked += 1
            prop = req.get("property")
            val = props.get(prop)
            reason = None
            if val is None:
                if req.get("required", True):
                    reason = "propriedade obrigatória ausente"
            else:
                dt = req.get("datatype")
                if dt == "number" and not isinstance(val, (int, float)):
                    reason = "tipo esperado number"
                elif dt == "string" and not isinstance(val, str):
                    reason = "tipo esperado string"
                elif dt == "boolean" and not isinstance(val, bool):
                    reason = "tipo esperado boolean"
                elif req.get("allowed_values") is not None \
                        and val not in req["allowed_values"]:
                    reason = "valor fora dos permitidos declarados"
                elif isinstance(val, (int, float)) and (
                        (req.get("min") is not None and val < req["min"])
                        or (req.get("max") is not None
                            and val > req["max"])):
                    reason = "valor fora da faixa declarada"
            if reason:
                failures.append({"element_id": el.get("id"),
                                 "property": prop, "reason": reason,
                                 "value": val})
    return {"elements": len(elements), "requirements": len(requirements),
            "checks": checked, "failures": failures,
            "failure_count": len(failures),
            "pass_fraction": (checked - len(failures)) / checked
            if checked else 0.0,
            "all_pass": not failures,
            "limits": "subconjunto declarado de requisitos; não é "
                      "IDS certificado nem validação buildingSMART"}


# --------------------------------------- casca NURBS multi-retalho
def _patch_edges(net, weights, du, dv, samples):
    ku = k11._knots(len(net), du)
    kv = k11._knots(len(net[0]), dv)
    edges = {}
    for name, fixed_u in (("u0", 0.0), ("u1", 1.0)):
        edges[name] = [k11._nurbs_point_partials(
            net, weights, ku, kv, du, dv, fixed_u,
            i / (samples - 1))[0] for i in range(samples)]
    for name, fixed_v in (("v0", 0.0), ("v1", 1.0)):
        edges[name] = [k11._nurbs_point_partials(
            net, weights, ku, kv, du, dv, i / (samples - 1),
            fixed_v)[0] for i in range(samples)]
    return edges


def nurbs_sew_shell(patches, degree_u=3, degree_v=3,
                    tolerance_m=1e-6, samples=17):
    """Costura de casca multi-retalho: arestas amostradas dos 4 lados,
    casamento par a par dentro da tolerância (ambas orientações),
    grafo de adjacência, arestas livres nomeadas, cantos agrupados e
    característica de Euler do complexo de retalhos."""
    tol = _f(tolerance_m, "tolerance_m")
    if tol <= 0 or not patches or len(patches) < 2:
        raise ValueError("patches>=2 e tolerance_m>0 esperados")
    samples = max(3, min(int(samples), 129))
    nets = [k11._net3(p, f"patches[{i}]")
            for i, p in enumerate(patches)]
    all_edges = []
    for pi, net in enumerate(nets):
        w = [[1.0] * len(net[0]) for _ in net]
        for name, pts in _patch_edges(net, w, int(degree_u),
                                      int(degree_v), samples).items():
            all_edges.append({"patch": pi, "edge": name, "points": pts,
                              "matched": None})
    sewn = []
    for i in range(len(all_edges)):
        if all_edges[i]["matched"] is not None:
            continue
        for j in range(i + 1, len(all_edges)):
            if all_edges[j]["matched"] is not None \
                    or all_edges[j]["patch"] == all_edges[i]["patch"]:
                continue
            pa, pb = all_edges[i]["points"], all_edges[j]["points"]
            gap = min(max(math.dist(x, y) for x, y in zip(pa, pb)),
                      max(math.dist(x, y)
                          for x, y in zip(pa, reversed(pb))))
            if gap <= tol:
                all_edges[i]["matched"] = j
                all_edges[j]["matched"] = i
                sewn.append({"a": [all_edges[i]["patch"],
                                   all_edges[i]["edge"]],
                             "b": [all_edges[j]["patch"],
                                   all_edges[j]["edge"]],
                             "gap_max_m": gap})
                break
    free = [{"patch": e["patch"], "edge": e["edge"]}
            for e in all_edges if e["matched"] is None]
    corners = []
    for net in nets:
        for p in (net[0][0], net[-1][0], net[-1][-1], net[0][-1]):
            if not any(math.dist(p, c) <= max(tol, 1e-9)
                       for c in corners):
                corners.append(list(p))
    unique_edges = len(sewn) + len(free)
    euler = len(corners) - unique_edges + len(nets)
    adjacency = {}
    for s in sewn:
        adjacency.setdefault(s["a"][0], []).append(s["b"][0])
        adjacency.setdefault(s["b"][0], []).append(s["a"][0])
    return {"patch_count": len(nets), "sewn_pairs": sewn,
            "sewn_count": len(sewn), "free_edges": free,
            "free_edge_count": len(free),
            "closed_shell": not free,
            "corner_clusters": len(corners),
            "unique_edges": unique_edges,
            "euler_characteristic": euler,
            "adjacency": {str(k): sorted(v)
                          for k, v in sorted(adjacency.items())},
            "tolerance_m": tol,
            "method": "arestas NURBS amostradas casadas par a par; "
                      "Euler do complexo de retalhos",
            "limits": "costura amostrada de retalhos retangulares; "
                      "kernel B-rep aparado de produção (topologia "
                      "geral, tolerância certificada, booleanas) "
                      "segue lacuna — CATIA/SolidWorks à frente"}


# --------------------------------------- Classe-A: arrasto interativo
def classe_a_drag(control_net, point, delta, iterations=50, step=0.5,
                  deviation_weight=0.05):
    """Passo interativo Classe-A como dados: arrasta um ponto de
    controle pelo delta declarado, fixa-o e faz fairing restrito dos
    vizinhos; salto de highlight antes/arrasto bruto/depois medido.
    Render interativo de produção segue lacuna."""
    net = k11._net3(control_net, "control_net")
    i, j = int(point[0]), int(point[1])
    if not (0 <= i < len(net) and 0 <= j < len(net[0])):
        raise ValueError("point fora da rede")
    d = [_f(v, "delta") for v in delta]
    if len(d) != 3:
        raise ValueError("delta 3D esperado")
    dragged = [[list(p) for p in row] for row in net]
    for k in range(3):
        dragged[i][j][k] += d[k]
    jump_before = k11._highlight_jump_deg(net)
    jump_raw = k11._highlight_jump_deg(dragged)
    faired = k11.classe_a_production(
        dragged, pinned=[[i, j]], iterations=iterations, step=step,
        deviation_weight=deviation_weight)
    return {"control_net": faired["control_net"],
            "dragged_point": [i, j], "delta": d,
            "dragged_point_preserved":
                faired["control_net"][i][j] == dragged[i][j],
            "highlight_jump_deg_before": jump_before,
            "highlight_jump_deg_raw_drag": jump_raw,
            "highlight_jump_deg_after_fairing":
                faired["highlight_jump_deg_after"],
            "energy_after": faired["energy_after"],
            "max_deviation_from_dragged_m": faired["max_deviation_m"],
            "method": "arrasto declarado + fairing laplaciano restrito "
                      "com ponto fixado (rodada 11)",
            "limits": "passo interativo calculado como dados; "
                      "Classe-A interativa renderizada de produção "
                      "segue lacuna — Alias/CATIA à frente"}


# --------------------------------------- nesting branch-and-bound
def nesting_branch_bound(parts, strip_w, allow_rotation=True):
    """Branch-and-bound exato no espaço declarado: retângulos em faixa
    de largura fixa, colocação bottom-left sobre todas as permutações
    (com rotação opcional), poda por limite inferior de área/altura.
    Certificado vale p/ esse espaço — ótimo global industrial segue
    lacuna nomeada."""
    width = _f(strip_w, "strip_w")
    if width <= 0:
        raise ValueError("strip_w > 0 esperado")
    rects = []
    for p in parts or []:
        for _ in range(int(p.get("qty", 1))):
            w, d = _f(p["w"], "w"), _f(p["d"], "d")
            if w <= 0 or d <= 0 or min(w, d) > width:
                raise ValueError("peça retangular que caiba na faixa "
                                 "esperada")
            rects.append((p.get("name", "?"), w, d))
    if not rects or len(rects) > 9:
        raise ValueError("1..9 peças esperadas p/ busca exata declarada")
    area_lb = sum(w * d for _, w, d in rects) / width
    height_lb = max(min(d, w) if allow_rotation else d
                    for _, w, d in rects)
    lower = max(area_lb, height_lb)
    best = {"height": math.inf, "placements": None}
    nodes = pruned = 0

    def place(order):
        placed = []
        for name, w0, d0 in order:
            options = [(w0, d0)] + ([(d0, w0)] if allow_rotation
                                    and w0 != d0 else [])
            chosen = None
            for w, d in options:
                if w > width:
                    continue
                xs = sorted({0.0} | {p[1] + p[3] for p in placed})
                ys = sorted({0.0} | {p[2] + p[4] for p in placed})
                for y in ys:
                    for x in xs:
                        if x + w > width + 1e-12:
                            continue
                        if any(x < p[1] + p[3] - 1e-12
                               and p[1] < x + w - 1e-12
                               and y < p[2] + p[4] - 1e-12
                               and p[2] < y + d - 1e-12
                               for p in placed):
                            continue
                        cand = (y + d, y, x, name, w, d)
                        if chosen is None or cand < chosen:
                            chosen = cand
            if chosen is None:
                return None
            _, y, x, name, w, d = chosen
            placed.append((name, x, y, w, d))
        return placed

    seen = set()
    for order in itertools.permutations(rects):
        key = tuple(order)
        if key in seen:
            continue
        seen.add(key)
        nodes += 1
        if lower >= best["height"] - 1e-12 and best["placements"]:
            pruned += 1
            continue
        placed = place(order)
        if placed is None:
            continue
        height = max(p[2] + p[4] for p in placed)
        if height < best["height"] - 1e-12:
            best = {"height": height, "placements": placed}
    return {"strip_w": width, "piece_count": len(rects),
            "height_m": best["height"],
            "placements": [{"name": n, "x": x, "y": y, "w": w, "d": d}
                           for n, x, y, w, d in best["placements"]],
            "lower_bound_m": lower, "area_lower_bound_m": area_lb,
            "gap_m": best["height"] - lower,
            "optimal_in_declared_space": True,
            "bound_tight": abs(best["height"] - lower) <= 1e-9,
            "permutations_examined": nodes, "pruned_by_bound": pruned,
            "utilization": sum(w * d for _, w, d in rects)
            / (width * best["height"]),
            "method": "branch-and-bound sobre permutações com "
                      "colocação bottom-left e limite de área/altura",
            "limits": "ótimo provado só no espaço declarado (faixa, "
                      "bottom-left, <=9 peças); nesting ótimo global "
                      "industrial em escala segue lacuna"}


# --------------------------------------- dano: validação declarada
def damage_validation(source, test_points):
    """Valida início de delaminação: G = k·P² declarado, P previsto =
    sqrt(Gc/k) contra carga observada declarada; resíduo log10/viés/
    RMS/fator 2. Sem fonte ou <3 pontos recusa — ensaio real segue
    lacuna."""
    if not source:
        raise ValueError("source: fonte de Gc/k é obrigatória")
    pts = test_points or []
    if len(pts) < 3:
        raise ValueError("test_points: >=3 pontos declarados esperados")
    rows = []
    for p in pts:
        k = _f(p.get("k_per_n2"), "k_per_n2")
        gc = _f(p.get("g_c"), "g_c")
        obs = _f(p.get("load_observed_n"), "load_observed_n")
        if k <= 0 or gc <= 0 or obs <= 0:
            raise ValueError("k_per_n2/g_c/load_observed_n > 0 "
                             "esperados")
        pred = math.sqrt(gc / k)
        rows.append({"k_per_n2": k, "g_c": gc,
                     "load_observed_n": obs,
                     "load_predicted_n": pred,
                     "ratio_pred_obs": pred / obs,
                     "log10_residual": math.log10(pred / obs),
                     "within_factor_2": 0.5 <= pred / obs <= 2.0})
    residuals = [r["log10_residual"] for r in rows]
    return {"points": rows, "point_count": len(rows), "source": source,
            "bias_log10": sum(residuals) / len(residuals),
            "rms_log10": math.sqrt(
                sum(r * r for r in residuals) / len(residuals)),
            "within_factor_2_fraction": sum(
                r["within_factor_2"] for r in rows) / len(rows),
            "method": "P previsto = sqrt(Gc/k) sobre pontos declarados",
            "limits": "harness de comparação declarado; dano validado "
                      "experimentalmente (ensaio, dispersão, modo "
                      "misto) segue lacuna"}
