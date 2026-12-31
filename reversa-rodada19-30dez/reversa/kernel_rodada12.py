"""Kernel rodada 12 (continuação 13, 30/12/2026) — clean-room original.

Aprofunda os gaps nomeados da rodada 11 sem copiar código/assets/UI de
terceiros: auditoria DXF p/ rota de conversão (DWG binário segue
recusado), costura NURBS com tolerância medida, highlight Classe-A
renderizado como dados SVG, MVS com seleção de vistas/oclusão e malha
densa texturizada por vértice, nesting common-line + remanescente,
intercâmbio de catálogo com manifesto/reimportação, validação de
fadiga contra pontos declarados e validação BCF profunda. Só stdlib.
Parcial declarado nunca é paridade: cada função nomeia o limite.
"""
import base64, csv, hashlib, io, json, math, uuid, zipfile
import xml.etree.ElementTree as _ET
from . import kernel_rodada9, kernel_rodada10, kernel_rodada11 as k11


def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: finito esperado")
    return v


# --------------------------------------- DXF: auditoria p/ conversão
_SUPPORTED = {"LINE", "CIRCLE", "ARC", "LWPOLYLINE", "TEXT", "MTEXT",
              "POINT"}


def dxf_audit(text):
    """Audita DXF ASCII: seções, camadas, unidades, entidades
    suportadas/não suportadas nomeadas e prontidão de conversão.
    Não expande blocos/hatch/spline — lacuna nomeada, não silenciosa."""
    if not text or not str(text).strip():
        raise ValueError("dxf: texto ASCII esperado")
    lines = [ln.strip() for ln in str(text).splitlines()]
    if len(lines) % 2:
        lines.append("")
    pairs = [(lines[i], lines[i + 1]) for i in range(0, len(lines), 2)]
    sections, layers, insunits, blocks = [], set(), None, 0
    section = None
    for i, (code, val) in enumerate(pairs):
        if code == "0" and val == "SECTION" and i + 1 < len(pairs):
            section = pairs[i + 1][1]
            sections.append(section)
        elif code == "0" and val == "ENDSEC":
            section = None
        elif section == "HEADER" and code == "9" and val == "$INSUNITS" \
                and i + 1 < len(pairs):
            try:
                insunits = int(float(pairs[i + 1][1]))
            except ValueError:
                insunits = None
        elif section == "ENTITIES" and code == "8":
            layers.add(val)
        elif section == "BLOCKS" and code == "0" and val == "BLOCK":
            blocks += 1
    read = kernel_rodada9.dxf_read(text)
    counts = read["entity_counts"]
    unsupported = {t: n for t, n in sorted(counts.items())
                   if t not in _SUPPORTED}
    total = read["entity_total"]
    supported = total - sum(unsupported.values())
    units = {0: "sem unidade declarada", 1: "polegadas", 2: "pés",
              4: "mm", 5: "cm", 6: "m"}.get(insunits, "código não mapeado")
    return {"acadver": read["acadver"], "sections": sections,
            "layers": sorted(layers), "insunits": insunits,
            "units_declared": units, "block_definitions": blocks,
            "entity_counts": counts, "entity_total": total,
            "supported_entities": supported,
            "unsupported_named": unsupported,
            "supported_fraction": supported / total if total else 0.0,
            "bbox": read["bbox"], "total_length": read["total_length"],
            "closed_polyline_area": read["closed_polyline_area"],
            "conversion_ready": bool(total) and not unsupported
            and insunits not in (None, 0),
            "plan": ["confirmar unidade declarada antes de escalar",
                     "expandir blocos/hatch/spline na origem ou "
                     "exportar DXF simplificado",
                     "conferir bbox/comprimento após conversão"],
            "limits": "auditoria do subconjunto DXF ASCII lido; DWG "
                      "binário proprietário segue recusado por decisão "
                      "clean-room (só diagnóstico de assinatura); "
                      "blocos internos não expandidos"}


# --------------------------------------- costura NURBS medida
def _edge(net, weights, du, dv, u_fixed, samples):
    ku = k11._knots(len(net), du)
    kv = k11._knots(len(net[0]), dv)
    pts, normals = [], []
    for i in range(samples):
        v = i / (samples - 1)
        p, pu, pv = k11._nurbs_point_partials(
            net, weights, ku, kv, du, dv, u_fixed, v)
        if math.sqrt(sum(c * c for c in pu)) == 0:
            # derivada na borda u=1 degenera na base; normal avaliada
            # 1e-6 para dentro (gap segue exato na aresta)
            _, pu, pv = k11._nurbs_point_partials(
                net, weights, ku, kv, du, dv,
                u_fixed - 1e-6 if u_fixed > 0.5 else u_fixed + 1e-6, v)
        n = (pu[1] * pv[2] - pu[2] * pv[1],
             pu[2] * pv[0] - pu[0] * pv[2],
             pu[0] * pv[1] - pu[1] * pv[0])
        ln = math.sqrt(sum(c * c for c in n))
        pts.append(p)
        normals.append(tuple(c / ln for c in n) if ln > 0 else None)
    return pts, normals


def nurbs_stitch(net_a, net_b, degree_u=3, degree_v=3, weights_a=None,
                 weights_b=None, tolerance_m=1e-6, samples=33):
    """Costura de duas superfícies NURBS na aresta u=1 × u=0: gap
    amostrado (máx/médio), ângulo entre normais (G1), veredito contra
    a tolerância declarada e tolerância de costura sugerida = gap máx.
    Topologia de produção (faces aparadas múltiplas) segue lacuna."""
    tol = _f(tolerance_m, "tolerance_m")
    if tol <= 0:
        raise ValueError("tolerance_m > 0 esperado")
    samples = max(3, min(int(samples), 257))
    a = k11._net3(net_a, "net_a")
    b = k11._net3(net_b, "net_b")
    wa = weights_a or [[1.0] * len(a[0]) for _ in a]
    wb = weights_b or [[1.0] * len(b[0]) for _ in b]
    pa, na = _edge(a, wa, int(degree_u), int(degree_v), 1.0, samples)
    pb, nb = _edge(b, wb, int(degree_u), int(degree_v), 0.0, samples)
    gaps = [math.dist(x, y) for x, y in zip(pa, pb)]
    angles = []
    for x, y in zip(na, nb):
        if x and y:
            dot = max(-1.0, min(1.0, abs(sum(p * q for p, q in zip(x, y)))))
            angles.append(math.degrees(math.acos(dot)))
    gap_max = max(gaps)
    return {"samples": samples, "gap_max_m": gap_max,
            "gap_mean_m": sum(gaps) / len(gaps),
            "normal_angle_max_deg": max(angles) if angles else None,
            "tolerance_m": tol, "g0_within_tolerance": gap_max <= tol,
            "suggested_sewing_tolerance_m": gap_max,
            "g1_within_1deg": bool(angles) and max(angles) <= 1.0,
            "method": "arestas avaliadas por derivadas analíticas "
                      "Cox-de Boor (rodada 11), gap/normais amostrados",
            "limits": "costura de um par de arestas amostrada; kernel "
                      "aparado de produção (topologia geral, "
                      "tolerância certificada) segue lacuna"}


# --------------------------------------- Classe-A highlight (dados)
def classe_a_highlight(control_net, light_dir=(0.3, 0.4, 1.0), bands=8):
    """Highlight/zebra como dados: normais por diferença finita da
    rede declarada, intensidade de reflexão, faixas e SVG renderizável,
    mais pente de curvatura da seção central. Interação de produção
    (arrastar ponto e ver ao vivo) segue lacuna nomeada."""
    net = k11._net3(control_net, "control_net")
    light = [_f(v, "light_dir") for v in light_dir]
    ln = math.sqrt(sum(c * c for c in light))
    if ln == 0 or len(light) != 3:
        raise ValueError("light_dir: vetor 3D não nulo esperado")
    light = [c / ln for c in light]
    bands = max(2, min(int(bands), 32))
    nu, nv = len(net), len(net[0])
    if nu < 3 or nv < 3:
        raise ValueError("control_net: >=3x3 esperado p/ highlight")
    intensity, band_grid = [], []
    for i in range(nu):
        row_i, row_b = [], []
        for j in range(nv):
            du = [net[min(i + 1, nu - 1)][j][k]
                  - net[max(i - 1, 0)][j][k] for k in range(3)]
            dv = [net[i][min(j + 1, nv - 1)][k]
                  - net[i][max(j - 1, 0)][k] for k in range(3)]
            n = (du[1] * dv[2] - du[2] * dv[1],
                 du[2] * dv[0] - du[0] * dv[2],
                 du[0] * dv[1] - du[1] * dv[0])
            mag = math.sqrt(sum(c * c for c in n))
            val = abs(sum(n[k] * light[k] for k in range(3)) / mag) \
                if mag > 0 else 0.0
            row_i.append(val)
            row_b.append(min(bands - 1, int(val * bands)))
        intensity.append(row_i)
        band_grid.append(row_b)
    flat = [v for row in intensity for v in row]
    cell = 24
    rects = []
    for i in range(nu):
        for j in range(nv):
            shade = round(255 * intensity[i][j])
            rects.append(
                f'<rect x="{j * cell}" y="{i * cell}" width="{cell}" '
                f'height="{cell}" fill="rgb({shade},{shade},{shade})"/>')
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" '
           f'width="{nv * cell}" height="{nu * cell}">'
           + "".join(rects) + "</svg>")
    mid = nv // 2
    comb = []
    for i in range(1, nu - 1):
        comb.append(math.dist(
            [net[i - 1][mid][k] - 2 * net[i][mid][k]
             + net[i + 1][mid][k] for k in range(3)], (0, 0, 0)))
    return {"intensity": intensity, "band_grid": band_grid,
            "bands_used": len({b for row in band_grid for b in row}),
            "intensity_min": min(flat), "intensity_max": max(flat),
            "curvature_comb_mid_section": comb,
            "comb_max": max(comb) if comb else 0.0, "svg": svg,
            "method": "normais por diferença finita da rede declarada; "
                      "intensidade |n·l|; SVG é dado renderizável",
            "limits": "highlight calculado da rede de controle, não "
                      "render interativo de produção (Alias/CATIA à "
                      "frente); rede não é a superfície avaliada"}


# --------------------------------------- MVS: vistas/oclusão/malha
def mvs_dense_mesh(images, cameras, depths, max_cost=400.0,
                   consistency_tol=30.0, max_depth_jump_m=1.0):
    """Plane-sweep da rodada 11 + seleção de vistas por consistência
    fotométrica, fração ocluída declarada e malha densa triangulada
    com cor por vértice da vista de referência."""
    sweep = k11.mvs_plane_sweep(images, cameras, depths, max_cost)
    imgs = [k11._image(im, f"images[{i}]")
            for i, im in enumerate(images)]
    ref, cam0 = imgs[0], cameras[0]
    f0, cx0, cy0 = (_f(cam0["focal_px"], "focal_px"),
                    _f(cam0.get("cx", 0), "cx"), _f(cam0.get("cy", 0), "cy"))
    c0 = cam0.get("center", (0, 0, 0))
    depth_map = sweep["depth_map_m"]
    h, w = len(ref), len(ref[0])
    # consistência por vista e oclusão (alguma vista discorda, outra ok)
    view_ok = [0] * (len(imgs) - 1)
    view_tot = [0] * (len(imgs) - 1)
    occluded = valid = 0
    for y in range(h):
        for x in range(w):
            d = depth_map[y][x]
            if d is None:
                continue
            valid += 1
            X = [c0[0] + d * (x - cx0) / f0, c0[1] + d * (y - cy0) / f0,
                 c0[2] + d]
            oks = []
            for vi, (img, cam) in enumerate(zip(imgs[1:], cameras[1:])):
                dz = X[2] - cam.get("center", (0, 0, 0))[2]
                if dz <= 0:
                    continue
                px = cam.get("cx", 0) + cam["focal_px"] * (
                    X[0] - cam.get("center", (0, 0, 0))[0]) / dz
                py = cam.get("cy", 0) + cam["focal_px"] * (
                    X[1] - cam.get("center", (0, 0, 0))[1]) / dz
                val = k11._bilinear(img, px, py)
                if val is None:
                    continue
                ok = abs(val - ref[y][x]) <= consistency_tol
                view_tot[vi] += 1
                view_ok[vi] += 1 if ok else 0
                oks.append(ok)
            if oks and any(oks) and not all(oks):
                occluded += 1
    ranking = sorted(
        ({"view": vi + 1,
          "consistency_fraction": view_ok[vi] / view_tot[vi]
          if view_tot[vi] else 0.0, "samples": view_tot[vi]}
         for vi in range(len(imgs) - 1)),
        key=lambda r: -r["consistency_fraction"])
    # malha densa: vértice por pixel válido, quad onde 4 válidos e
    # salto de profundidade dentro do declarado
    index, vertices, colors = {}, [], []
    for y in range(h):
        for x in range(w):
            d = depth_map[y][x]
            if d is None:
                continue
            index[(x, y)] = len(vertices)
            vertices.append([c0[0] + d * (x - cx0) / f0,
                             c0[1] + d * (y - cy0) / f0, c0[2] + d])
            colors.append(ref[y][x])
    faces, area = [], 0.0
    for y in range(h - 1):
        for x in range(w - 1):
            quad = [(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)]
            if not all(q in index for q in quad):
                continue
            ds = [depth_map[qy][qx] for qx, qy in quad]
            if max(ds) - min(ds) > max_depth_jump_m:
                continue
            idx = [index[q] for q in quad]
            for tri in ((idx[0], idx[1], idx[2]), (idx[0], idx[2], idx[3])):
                faces.append(list(tri))
                a, b, c = (vertices[tri[0]], vertices[tri[1]],
                           vertices[tri[2]])
                u = [b[k] - a[k] for k in range(3)]
                v = [c[k] - a[k] for k in range(3)]
                area += 0.5 * math.sqrt(
                    (u[1] * v[2] - u[2] * v[1]) ** 2
                    + (u[2] * v[0] - u[0] * v[2]) ** 2
                    + (u[0] * v[1] - u[1] * v[0]) ** 2)
    return {"median_depth_m": sweep["median_depth_m"],
            "valid_fraction": sweep["valid_fraction"],
            "mean_confidence": sweep["mean_confidence"],
            "view_ranking": ranking,
            "best_views": [r["view"] for r in ranking
                           if r["consistency_fraction"] >= 0.5],
            "occluded_fraction_of_valid": occluded / valid if valid else 0.0,
            "mesh": {"vertices": vertices, "faces": faces,
                     "vertex_gray": colors,
                     "vertex_count": len(vertices),
                     "face_count": len(faces), "area_m2": area},
            "method": "plane-sweep + consistência por vista + malha "
                      "triangulada com cor por vértice (cinza ref.)",
            "limits": "textura é cor por vértice da referência, não "
                      "atlas UV de produção; seleção/oclusão por "
                      "consistência fotométrica declarada, sem "
                      "descritor invariante a escala/rotação"}


# --------------------------------------- nesting common-line/remanescente
def _seg_overlap_len(a, b, c, d):
    """Comprimento de sobreposição colinear entre segmentos ab e cd."""
    ab = (b[0] - a[0], b[1] - a[1])
    lab = math.hypot(*ab)
    if lab == 0:
        return 0.0
    ux, uy = ab[0] / lab, ab[1] / lab
    for p in (c, d):
        if abs((p[0] - a[0]) * uy - (p[1] - a[1]) * ux) > 1e-9:
            return 0.0
    t = sorted(((p[0] - a[0]) * ux + (p[1] - a[1]) * uy) for p in (c, d))
    lo, hi = max(0.0, t[0]), min(lab, t[1])
    return max(0.0, hi - lo)


def _rect_hits_poly(rect, poly):
    x0, y0, x1, y1 = rect
    for x, y in poly:
        if x0 + 1e-9 < x < x1 - 1e-9 and y0 + 1e-9 < y < y1 - 1e-9:
            return True
    for fx in (0.25, 0.5, 0.75):
        for fy in (0.25, 0.5, 0.75):
            if k11._point_in(poly, (x0 + fx * (x1 - x0),
                                    y0 + fy * (y1 - y0)), strict=True):
                return True
    # aresta do polígono cruzando o interior do retângulo
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        for s in range(1, 8):
            px = a[0] + (b[0] - a[0]) * s / 8
            py = a[1] + (b[1] - a[1]) * s / 8
            if x0 + 1e-9 < px < x1 - 1e-9 and y0 + 1e-9 < py < y1 - 1e-9:
                return True
    return False


def nesting_common_remnant(parts, sheet_w, sheet_d, seed=30, restarts=8):
    """Nesting industrial (rodada 11, spacing 0 p/ common-line) +
    comprimento de corte compartilhado exato por sobreposição colinear
    e maior retângulo remanescente livre por candidatos de vértice."""
    base = k11.nesting_industrial(parts, sheet_w, sheet_d, 0.0,
                                  seed=seed, restarts=restarts)
    placed = base["placements"]
    common = 0.0
    pairs = []
    for i in range(len(placed)):
        for j in range(i + 1, len(placed)):
            if placed[i]["sheet"] != placed[j]["sheet"]:
                continue
            pa, pb = placed[i]["polygon"], placed[j]["polygon"]
            shared = 0.0
            for a in range(len(pa)):
                for b in range(len(pb)):
                    shared += _seg_overlap_len(
                        pa[a], pa[(a + 1) % len(pa)],
                        pb[b], pb[(b + 1) % len(pb)])
            if shared > 1e-9:
                common += shared
                pairs.append({"a": placed[i]["name"],
                              "b": placed[j]["name"],
                              "shared_m": shared})
    remnant = None
    for sheet in range(base["sheets_used"]):
        polys = [p["polygon"] for p in placed if p["sheet"] == sheet]
        xs = sorted({0.0, float(sheet_w)}
                    | {round(p[0], 9) for poly in polys for p in poly})
        ys = sorted({0.0, float(sheet_d)}
                    | {round(p[1], 9) for poly in polys for p in poly})
        for xi in range(len(xs)):
            for xj in range(xi + 1, len(xs)):
                for yi in range(len(ys)):
                    for yj in range(yi + 1, len(ys)):
                        rect = (xs[xi], ys[yi], xs[xj], ys[yj])
                        area = (rect[2] - rect[0]) * (rect[3] - rect[1])
                        if remnant and area <= remnant["area_m2"]:
                            continue
                        if any(_rect_hits_poly(rect, poly)
                               for poly in polys):
                            continue
                        remnant = {"sheet": sheet, "rect": list(rect),
                                   "area_m2": area}
    return {**{k: base[k] for k in ("placements", "sheets_used",
                                    "utilization", "lower_bound_sheets",
                                    "gap_sheets", "optimal_proved",
                                    "cut_length_m")},
            "common_line_m": common, "common_pairs": pairs,
            "effective_cut_length_m": base["cut_length_m"] - common,
            "largest_remnant": remnant,
            "method": "common-line exato por sobreposição colinear; "
                      "remanescente retangular por candidatos de "
                      "vértice com teste polígono×retângulo",
            "limits": "ótimo global industrial (ângulo contínuo, "
                      "busca exaustiva em escala) segue lacuna; "
                      "common-line exige spacing 0 declarado"}


# --------------------------------------- catálogo: intercâmbio
def catalog_exchange(family, parameter_grid, qty_per_variant=1):
    """Catálogo paramétrico original exportado com manifesto CSV +
    SHA-256 e reimportado com conferência SKU/massa — intercâmbio
    auditável sem conteúdo licenciado de terceiros."""
    cat = k11.parametric_catalog(family, parameter_grid, qty_per_variant)
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["sku", "family", "mass_kg", "area_m2", "qty",
                     "parameters_json"])
    for v in cat["variants"]:
        writer.writerow([v["sku"], family, f"{v['mass_kg']:.12g}",
                         f"{v.get('area_m2', 0):.12g}", v["qty"],
                         json.dumps(v["parameters"], sort_keys=True)])
    text = buf.getvalue()
    rows = list(csv.DictReader(io.StringIO(text)))
    reimport_mass = sum(float(r["mass_kg"]) * int(r["qty"]) for r in rows)
    skus = [r["sku"] for r in rows]
    return {"family": family, "variant_count": cat["variant_count"],
            "rejected_count": cat["rejected_count"],
            "csv": text, "manifest_sha256": hashlib.sha256(
                text.encode()).hexdigest(),
            "reimport_rows": len(rows),
            "reimport_mass_kg": reimport_mass,
            "bom_total_mass_kg": cat["bom_total_mass_kg"],
            "roundtrip_ok": len(rows) == cat["variant_count"]
            and abs(reimport_mass - cat["bom_total_mass_kg"]) < 1e-9
            and len(set(skus)) == len(skus),
            "variants": cat["variants"],
            "limits": "famílias genéricas originais; catálogo "
                      "licenciado/ecossistema/base instalada de "
                      "terceiros segue lacuna"}


# --------------------------------------- fadiga: validação declarada
def fatigue_validation(sn_c, sn_m, source, test_points):
    """Compara N previsto (S-N declarada) com ciclos observados
    declarados: resíduo log10, viés, RMS e fração dentro do fator 2.
    Sem fonte ou sem pontos, recusa — validação experimental real
    exige ensaio, não este harness."""
    if not source:
        raise ValueError("source: fonte da curva S-N é obrigatória")
    c, m = _f(sn_c, "sn_c"), _f(sn_m, "sn_m")
    if c <= 0 or m <= 0:
        raise ValueError("sn_c/sn_m > 0 esperados")
    pts = test_points or []
    if len(pts) < 3:
        raise ValueError("test_points: >=3 pontos declarados esperados")
    rows = []
    for p in pts:
        rng = _f(p.get("range"), "range")
        obs = _f(p.get("cycles_observed"), "cycles_observed")
        if rng <= 0 or obs <= 0:
            raise ValueError("range/cycles_observed > 0 esperados")
        pred = c / rng ** m
        rows.append({"range": rng, "cycles_observed": obs,
                     "cycles_predicted": pred,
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
            "method": "resíduo log10 previsto/observado sobre pontos "
                      "declarados pelo usuário",
            "limits": "harness de comparação; não é validação "
                      "experimental — ensaio real e dispersão "
                      "estatística seguem lacuna"}


# --------------------------------------- BCF: validação profunda
def bcf_validate(issues, project_name="reversa"):
    """Escreve o pacote BCF (rodada 10) e valida fundo: versão,
    GUIDs únicos/válidos, viewpoint com câmera finita, status e
    campos ausentes nomeados. Certificação segue lacuna."""
    pkg = kernel_rodada10.bcf_package(issues, project_name)
    data = base64.b64decode(pkg["zip_base64"])
    checks, warnings = [], []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
        version = _ET.fromstring(zf.read("bcf.version"))
        checks.append({"check": "bcf.version presente",
                       "ok": version.get("VersionId") == "2.1"})
        guids = []
        for name in names:
            if name.endswith("/markup.bcf"):
                root = _ET.fromstring(zf.read(name))
                topic = root.find("Topic")
                guid = topic.get("Guid")
                try:
                    uuid.UUID(guid)
                    ok = True
                except (ValueError, TypeError):
                    ok = False
                guids.append(guid)
                checks.append({"check": f"GUID válido {guid}", "ok": ok})
                checks.append({
                    "check": f"status declarado {guid}",
                    "ok": topic.get("TopicStatus")
                    in ("Open", "In Progress", "Closed", "ReOpened")})
                vp_name = name.rsplit("/", 1)[0] + "/viewpoint.bcfv"
                vp = _ET.fromstring(zf.read(vp_name))
                cam = vp.find(".//CameraViewPoint")
                coords = [float(cam.findtext(axis))
                          for axis in ("X", "Y", "Z")]
                checks.append({"check": f"câmera finita {guid}",
                               "ok": all(math.isfinite(v)
                                         for v in coords)})
        checks.append({"check": "GUIDs únicos",
                       "ok": len(set(guids)) == len(guids)})
    for issue in issues:
        for field in ("assignee", "due_date", "labels"):
            if not issue.get(field):
                warnings.append(
                    f"issue '{issue.get('title')}': campo {field} "
                    "ausente (subconjunto declarado)")
    return {"sha256": pkg["sha256"], "files": pkg["files"],
            "issues": pkg["issues"], "checks": checks,
            "checks_passed": sum(c["ok"] for c in checks),
            "checks_total": len(checks),
            "all_checks_ok": all(c["ok"] for c in checks),
            "warnings_named": warnings,
            "limits": "validação do subconjunto escrito/relido; não é "
                      "certificação buildingSMART nem BCF completo"}
