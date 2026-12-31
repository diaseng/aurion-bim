"""Kernel rodada 21 — reversa limpa continuação 22 (31/12/2026).

Clean-room original, só conceitos públicos, stdlib. Aprofunda gaps
nomeados sem fingir produção: plano de healing B-rep sobre malha
declarada, refinamento SSI esfera×plano com resíduo certificado,
verificador independente de certificado de nesting, pente de
curvatura Classe-A em CPU, diagnóstico DWG por assinatura com recusa
de parse nomeada, gate de compatibilidade de versão de catálogo,
plano transacional dry-run tipo MCP e intervalo conformal de
surrogate a partir de resíduos declarados. Saída = minuta/triagem;
veredito do profissional habilitado/autoridade, selo NÃO APROVADO,
RT vazio. DWG binário, kernel B-rep de produção, Classe-A GPU,
nesting industrial ótimo, catálogo licenciado e MCP real seguem
lacuna nomeada.
"""
import hashlib, json, math

LIMITS = ("parcial nomeado, nunca paridade; sem DWG binário, kernel "
          "B-rep de produção, Classe-A GPU, nesting industrial ótimo, "
          "catálogo licenciado nem MCP real; veredito do profissional "
          "habilitado/autoridade, selo NÃO APROVADO, RT vazio")


def _num(v, name):
    if isinstance(v, bool) or not isinstance(v, (int, float)) \
            or not math.isfinite(v):
        raise ValueError(f"{name} deve ser número finito")
    return float(v)


def _pt(v, dim, name):
    if not isinstance(v, (list, tuple)) or len(v) != dim:
        raise ValueError(f"{name} deve ter {dim} coordenadas")
    return [_num(c, name) for c in v]


def _hash(obj):
    return hashlib.sha256(json.dumps(
        obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _sub(a, b):
    return [x - y for x, y in zip(a, b)]


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def _norm(a):
    return math.sqrt(_dot(a, a))


# 1) B-rep healing: plano ordenado sobre malha declarada, sem executar
def brep_healing_plan(vertices, faces, weld_tolerance_m=1e-4):
    """Diagnostica e ordena reparos; não executa healing geométrico.

    Agrupa vértices dentro da tolerância de soldagem (union-find),
    nomeia faces degeneradas (área ~0 ou índice repetido), arestas de
    borda (1 face) e não-manifold (>2 faces) e devolve plano ordenado
    soldar→remover degeneradas→reorientar→fechar bordas. Kernel B-rep
    de produção (costura analítica/booleanas) segue lacuna.
    """
    tol = _num(weld_tolerance_m, "weld_tolerance_m")
    if tol <= 0:
        raise ValueError("weld_tolerance_m deve ser > 0")
    if not isinstance(vertices, list) or not vertices:
        raise ValueError("vertices deve ser lista não vazia")
    if not isinstance(faces, list) or not faces:
        raise ValueError("faces deve ser lista não vazia")
    pts = [_pt(v, 3, "vertex") for v in vertices]
    parent = list(range(len(pts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    weld_pairs = []
    for i in range(len(pts)):
        for j in range(i + 1, len(pts)):
            if _norm(_sub(pts[i], pts[j])) <= tol:
                weld_pairs.append([i, j])
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[max(ri, rj)] = min(ri, rj)
    clusters = {}
    for i in range(len(pts)):
        clusters.setdefault(find(i), []).append(i)
    weld_clusters = [c for c in clusters.values() if len(c) > 1]
    degenerate, edge_count = [], {}
    for fi, face in enumerate(faces):
        if not isinstance(face, (list, tuple)) or len(face) < 3:
            raise ValueError(f"face {fi} precisa de >=3 índices")
        idx = []
        for v in face:
            if isinstance(v, bool) or not isinstance(v, int) \
                    or not 0 <= v < len(pts):
                raise ValueError(f"face {fi}: índice inválido {v!r}")
            idx.append(v)
        area2 = 0.0
        for a, b in zip(idx, idx[1:] + idx[:1]):
            area2 += _norm(_cross(_sub(pts[a], pts[idx[0]]),
                                  _sub(pts[b], pts[idx[0]])))
        if len(set(idx)) < 3 or area2 <= tol * tol:
            degenerate.append(fi)
        for a, b in zip(idx, idx[1:] + idx[:1]):
            key = (min(a, b), max(a, b))
            edge_count[key] = edge_count.get(key, 0) + 1
    boundary = sorted([list(e) for e, c in edge_count.items() if c == 1])
    non_manifold = sorted([list(e) for e, c in edge_count.items()
                           if c > 2])
    euler = len(clusters) - len(edge_count) + len(faces)
    plan = []
    if weld_clusters:
        plan.append({"step": "soldar_vertices", "count": len(weld_pairs),
                     "clusters_named": weld_clusters})
    if degenerate:
        plan.append({"step": "remover_faces_degeneradas",
                     "faces_named": degenerate})
    if non_manifold:
        plan.append({"step": "resolver_nao_manifold",
                     "edges_named": non_manifold})
    if boundary:
        plan.append({"step": "fechar_bordas_ou_declarar_aberta",
                     "edges_named": boundary})
    return {"vertex_count": len(pts), "face_count": len(faces),
            "weld_clusters_named": weld_clusters,
            "degenerate_faces_named": degenerate,
            "boundary_edges_named": boundary,
            "non_manifold_edges_named": non_manifold,
            "euler_characteristic_after_weld_named": euler,
            "closed_manifold_named": not boundary and not non_manifold
            and not degenerate,
            "healing_plan_ordered": plan,
            "healing_executed_named": False, "limits": LIMITS}


# 2) SSI: refinamento de pontos declarados sobre esfera×plano
def ssi_sphere_plane_refine(points, sphere_center, sphere_radius_m,
                            plane_normal, plane_offset_m,
                            iterations=20):
    """Projeta pontos declarados na curva esfera∩plano (Newton/Gauss).

    Cada iteração corrige nas direções dos gradientes das duas
    superfícies implícitas declaradas; resíduo final certificado por
    ponto. Não é SSI NURBS de produção nem aparo B-rep.
    """
    center = _pt(sphere_center, 3, "sphere_center")
    radius = _num(sphere_radius_m, "sphere_radius_m")
    if radius <= 0:
        raise ValueError("sphere_radius_m deve ser > 0")
    normal = _pt(plane_normal, 3, "plane_normal")
    nlen = _norm(normal)
    if nlen == 0:
        raise ValueError("plane_normal não pode ser nulo")
    normal = [c / nlen for c in normal]
    offset = _num(plane_offset_m, "plane_offset_m")
    dist_center = _dot(normal, center) - offset
    if abs(dist_center) > radius:
        raise ValueError("plano não intersecta a esfera declarada")
    circle_radius = math.sqrt(max(radius * radius
                                  - dist_center * dist_center, 0.0))
    if not isinstance(points, list) or not points:
        raise ValueError("points deve ser lista não vazia")
    refined, residuals = [], []
    for raw in points:
        p = _pt(raw, 3, "point")
        for _ in range(max(1, int(iterations))):
            d = _sub(p, center)
            f1 = _dot(d, d) - radius * radius
            f2 = _dot(normal, p) - offset
            if abs(f1) < 1e-18 and abs(f2) < 1e-12:
                break
            # resolve [2d; n] delta = -[f1; f2] no espaço gerado
            g1 = [2 * c for c in d]
            a11, a12, a22 = _dot(g1, g1), _dot(g1, normal), 1.0
            det = a11 * a22 - a12 * a12
            if abs(det) < 1e-18:
                raise ValueError("ponto singular: gradientes paralelos")
            l1 = (-f1 * a22 + f2 * a12) / det
            l2 = (-a11 * f2 + a12 * f1) / det
            p = [p[i] + l1 * g1[i] + l2 * normal[i] for i in range(3)]
        d = _sub(p, center)
        residuals.append(max(abs(_norm(d) - radius),
                             abs(_dot(normal, p) - offset)))
        refined.append(p)
    return {"refined_points": refined,
            "max_residual_m_named": max(residuals),
            "intersection_circle_radius_m": circle_radius,
            "tangent_named": circle_radius == 0.0,
            "nurbs_ssi_production_named": False, "limits": LIMITS}


# 3) Nesting: verificador independente de certificado declarado
def nesting_certificate_verify(placements, sheet_w_m, sheet_d_m,
                               kerf_m=0.0, claimed_utilization=None):
    """Confere placements retangulares declarados, sem otimizar.

    Verifica contenção na chapa, sobreposição par a par com folga de
    kerf, utilização real e divergência contra utilização alegada;
    gap certificado contra o teto trivial de área (100%). Não prova
    otimalidade industrial nem gera G-code.
    """
    w = _num(sheet_w_m, "sheet_w_m")
    d = _num(sheet_d_m, "sheet_d_m")
    kerf = _num(kerf_m, "kerf_m")
    if w <= 0 or d <= 0 or kerf < 0:
        raise ValueError("chapa deve ser > 0 e kerf >= 0")
    if not isinstance(placements, list) or not placements:
        raise ValueError("placements deve ser lista não vazia")
    rects, seen = [], set()
    for p in placements:
        if not isinstance(p, dict) or not p.get("name"):
            raise ValueError("cada placement precisa de name")
        if p["name"] in seen:
            raise ValueError(f"placement duplicado: {p['name']}")
        seen.add(p["name"])
        x, y = _num(p.get("x"), "x"), _num(p.get("y"), "y")
        pw, pd = _num(p.get("w"), "w"), _num(p.get("d"), "d")
        if pw <= 0 or pd <= 0:
            raise ValueError(f"{p['name']}: w/d devem ser > 0")
        rects.append({"name": p["name"], "x": x, "y": y, "w": pw,
                      "d": pd})
    outside = [r["name"] for r in rects
               if r["x"] < 0 or r["y"] < 0 or r["x"] + r["w"] > w
               or r["y"] + r["d"] > d]
    overlaps = []
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            gap_x = max(b["x"] - (a["x"] + a["w"]),
                        a["x"] - (b["x"] + b["w"]))
            gap_y = max(b["y"] - (a["y"] + a["d"]),
                        a["y"] - (b["y"] + b["d"]))
            if gap_x < kerf and gap_y < kerf:
                overlaps.append({"a": a["name"], "b": b["name"],
                                 "gap_x_m": gap_x, "gap_y_m": gap_y})
    used = sum(r["w"] * r["d"] for r in rects)
    utilization = used / (w * d)
    claim_delta = None
    if claimed_utilization is not None:
        claim_delta = utilization - _num(claimed_utilization,
                                         "claimed_utilization")
    valid = not outside and not overlaps
    return {"valid_named": valid, "outside_named": outside,
            "overlap_or_kerf_violation_named": overlaps,
            "utilization": utilization,
            "gap_to_area_upper_bound_named": 1.0 - utilization,
            "claimed_delta_named": claim_delta,
            "claim_matches_named": None if claim_delta is None
            else abs(claim_delta) <= 1e-9,
            "optimality_proven_named": False,
            "gcode_generated_named": False, "limits": LIMITS}


# 4) Classe-A: pente de curvatura de seção Bézier cúbica (CPU)
def class_a_curvature_comb(control_points, samples=17):
    """Curvatura analítica κ(t) de Bézier cúbica declarada, amostrada.

    Devolve pente (vetores normais × κ), extremos e variação relativa;
    salto brusco de κ nomeado como candidato a quebra de fairness.
    CPU amostrado — GPU interativa não executada, nomeado.
    """
    if not isinstance(control_points, list) \
            or len(control_points) != 4:
        raise ValueError("control_points deve ter 4 pontos (cúbica)")
    p = [_pt(c, 2, "control_point") for c in control_points]
    n = int(samples)
    if n < 3:
        raise ValueError("samples deve ser >= 3")
    comb, kappas = [], []
    for i in range(n):
        t = i / (n - 1)
        mt = 1 - t
        pos = [mt**3 * p[0][k] + 3 * mt * mt * t * p[1][k]
               + 3 * mt * t * t * p[2][k] + t**3 * p[3][k]
               for k in range(2)]
        d1 = [3 * mt * mt * (p[1][k] - p[0][k])
              + 6 * mt * t * (p[2][k] - p[1][k])
              + 3 * t * t * (p[3][k] - p[2][k]) for k in range(2)]
        d2 = [6 * mt * (p[2][k] - 2 * p[1][k] + p[0][k])
              + 6 * t * (p[3][k] - 2 * p[2][k] + p[1][k])
              for k in range(2)]
        speed = _norm(d1)
        if speed == 0:
            raise ValueError(f"derivada nula em t={t}: cúspide nomeada")
        kappa = (d1[0] * d2[1] - d1[1] * d2[0]) / speed**3
        kappas.append(kappa)
        normal = [-d1[1] / speed, d1[0] / speed]
        comb.append({"t": t, "point": pos, "kappa_1_m": kappa,
                     "comb_tip": [pos[k] + normal[k] * kappa
                                  for k in range(2)]})
    jumps = [abs(kappas[i + 1] - kappas[i]) for i in range(n - 1)]
    sign_changes = sum(1 for i in range(n - 1)
                       if kappas[i] * kappas[i + 1] < 0)
    return {"comb": comb, "kappa_min_1_m": min(kappas),
            "kappa_max_1_m": max(kappas),
            "max_kappa_jump_named": max(jumps),
            "inflection_sign_changes_named": sign_changes,
            "gpu_executed_named": False, "limits": LIMITS}


# 5) DWG: diagnóstico por assinatura + recusa de parse nomeada
_DWG_VERSIONS = {"AC1009": "R11/R12", "AC1012": "R13", "AC1014": "R14",
                 "AC1015": "2000", "AC1018": "2004", "AC1021": "2007",
                 "AC1024": "2010", "AC1027": "2013", "AC1032": "2018"}


def dwg_signature_diagnosis(header_hex, size_bytes=None):
    """Diagnostica cabeçalho DWG declarado (hex) e recusa o parse.

    Só lê a assinatura pública ACxxxx dos primeiros bytes declarados;
    nenhum parse binário é executado nem biblioteca proprietária é
    usada. Rota nomeada: exportar DXF ASCII/IFC na origem licenciada.
    """
    if not isinstance(header_hex, str) or not header_hex.strip():
        raise ValueError("header_hex deve ser texto hex não vazio")
    cleaned = "".join(header_hex.split()).lower()
    if len(cleaned) % 2 or any(c not in "0123456789abcdef"
                               for c in cleaned):
        raise ValueError("header_hex deve ser hexadecimal par")
    raw = bytes.fromhex(cleaned)
    signature = raw[:6].decode("ascii", "replace")
    version = _DWG_VERSIONS.get(signature)
    truncated = len(raw) < 6
    size = None
    if size_bytes is not None:
        size = _num(size_bytes, "size_bytes")
        if size < 0:
            raise ValueError("size_bytes deve ser >= 0")
    return {"signature_named": None if truncated else signature,
            "version_named": version,
            "known_dwg_named": version is not None,
            "truncated_header_named": truncated,
            "size_bytes_declared": size,
            "binary_parse_executed_named": False,
            "refusal_named": ("parse DWG binário recusado: sem "
                              "biblioteca licenciada; exportar DXF "
                              "ASCII/IFC na origem"),
            "migration_route_named": ["DXF ASCII", "IFC"],
            "limits": LIMITS}


# 6) Catálogo: gate de compatibilidade de versão declarada
def catalog_version_compatibility_gate(installed, candidate):
    """Compatibilidade semver + licença/fonte entre versões declaradas.

    Major diferente = quebra nomeada; licença/fonte ausentes recusam;
    downgrade recusado sem flag declarada. Catálogo licenciado de
    fabricante segue lacuna — nada é baixado nem instalado.
    """
    def parse(item, label):
        if not isinstance(item, dict) or not item.get("name") \
                or not item.get("version"):
            raise ValueError(f"{label} precisa de name e version")
        parts = str(item["version"]).split(".")
        if len(parts) != 3 or not all(x.isdigit() for x in parts):
            raise ValueError(f"{label}.version deve ser semver x.y.z")
        return item["name"], tuple(int(x) for x in parts)

    name_a, ver_a = parse(installed, "installed")
    name_b, ver_b = parse(candidate, "candidate")
    reasons = []
    if name_a != name_b:
        reasons.append("nome_divergente")
    if ver_b[0] != ver_a[0]:
        reasons.append("major_quebra_compatibilidade")
    if ver_b < ver_a and not candidate.get("allow_downgrade_named"):
        reasons.append("downgrade_sem_declaracao")
    if not candidate.get("license"):
        reasons.append("licenca_ausente")
    if not candidate.get("source"):
        reasons.append("fonte_ausente")
    return {"compatible_named": not reasons, "reasons_named": reasons,
            "installed_version": ".".join(map(str, ver_a)),
            "candidate_version": ".".join(map(str, ver_b)),
            "upgrade_kind_named": (
                "major" if ver_b[0] != ver_a[0] else
                "minor" if ver_b[1] != ver_a[1] else
                "patch" if ver_b[2] != ver_a[2] else "igual"),
            "downloaded_or_installed_named": False, "limits": LIMITS}


# 7) MCP: plano transacional dry-run com rollback nomeado
def mcp_transaction_plan(steps, allowlist):
    """Ordena passos declarados (dependências) sem executar nada.

    Escrita/publicação/exclusão exige aprovação nomeada por passo;
    fora da allowlist recusa; ciclo de dependência recusa; rollback
    é a ordem inversa dos passos aceitos de escrita. MCP real ligado
    a solver/modelo segue lacuna.
    """
    if not isinstance(steps, list) or not steps:
        raise ValueError("steps deve ser lista não vazia")
    if not isinstance(allowlist, list):
        raise ValueError("allowlist deve ser lista")
    allowed = {a.get("tool") if isinstance(a, dict) else a
               for a in allowlist}
    by_id, refused = {}, []
    for s in steps:
        if not isinstance(s, dict) or not s.get("id") \
                or not s.get("tool"):
            raise ValueError("cada passo precisa de id e tool")
        if s["id"] in by_id:
            raise ValueError(f"passo duplicado: {s['id']}")
        by_id[s["id"]] = s
        action = s.get("action", "read")
        if s["tool"] not in allowed:
            refused.append({"id": s["id"],
                            "reason_named": "fora_da_allowlist"})
        elif action != "read" and not s.get("approval_named"):
            refused.append({"id": s["id"],
                            "reason_named":
                            "escrita_sem_aprovacao_nomeada"})
    refused_ids = {r["id"] for r in refused}
    order, state = [], {}

    def visit(sid, stack):
        if state.get(sid) == "done":
            return
        if state.get(sid) == "visiting":
            raise ValueError("ciclo de dependência: "
                             + "->".join(stack + [sid]))
        state[sid] = "visiting"
        for dep in by_id[sid].get("depends_on", []):
            if dep not in by_id:
                raise ValueError(f"dependência inexistente: {dep}")
            if dep in refused_ids:
                raise ValueError(f"passo {sid} depende de recusado "
                                 f"{dep}")
            visit(dep, stack + [sid])
        state[sid] = "done"
        if sid not in refused_ids:
            order.append(sid)

    for sid in by_id:
        if sid not in refused_ids:
            visit(sid, [])
    rollback = [sid for sid in reversed(order)
                if by_id[sid].get("action", "read") != "read"]
    plan = {"order": order, "refused_named": refused,
            "rollback_order_named": rollback}
    return {**plan, "plan_hash": _hash(plan),
            "executed_named": False, "limits": LIMITS}


# 8) Surrogate: intervalo conformal a partir de resíduos declarados
def surrogate_conformal_interval(residuals, prediction, alpha=0.1):
    """Intervalo split-conformal sobre resíduos declarados do solver.

    Quantil conformal ceil((n+1)(1-alpha)) dos |resíduos|; sem
    resíduos suficientes o intervalo é recusado nomeado. Não treina
    modelo nem substitui o solver real.
    """
    a = _num(alpha, "alpha")
    if not 0 < a < 1:
        raise ValueError("alpha deve estar em (0,1)")
    pred = _num(prediction, "prediction")
    if not isinstance(residuals, list) or not residuals:
        raise ValueError("residuals deve ser lista não vazia")
    abs_res = sorted(abs(_num(r, "residual")) for r in residuals)
    n = len(abs_res)
    rank = math.ceil((n + 1) * (1 - a))
    if rank > n:
        return {"interval_named": None, "prediction": pred,
                "refusal_named": (f"resíduos insuficientes p/ "
                                  f"alpha={a}: n={n}, posto={rank}"),
                "solver_replaced_named": False, "limits": LIMITS}
    half = abs_res[rank - 1]
    return {"interval_named": [pred - half, pred + half],
            "prediction": pred, "half_width": half,
            "coverage_target_named": 1 - a, "residual_count": n,
            "conformal_rank_named": rank,
            "solver_replaced_named": False, "limits": LIMITS}
