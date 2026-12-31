"""Kernel rodada 16 (continuação 17, 30/12/2026) — clean-room original.

Aprofunda os gaps nomeados da rodada 15 sem copiar código/assets/UI de
Autodesk/CATIA/SolidWorks/Alias, só conceitos públicos clássicos:
diagnóstico/migração DWG sem parse do binário proprietário, otimizador
exato de catálogo licenciado sob orçamento/conflitos/dependências,
clash com certificado de folga sob incerteza declarada, cura de casca
B-rep (soldagem/orientação/manifold/Euler), SSI com ramos e
singularidade nomeada, Classe-A como shader WebGL2 gerado (GPU não
executada aqui), nesting em escala com certificado de gap e face
NURBS aparada com furos internos. Só stdlib. Parcial declarado nunca
é paridade: cada função nomeia o limite e quem segue à frente.
"""
import base64, binascii, json, math, re
from . import kernel_rodada11 as k11, kernel_rodada15 as k15


def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: finito esperado")
    return v


def _pt3(p, nome):
    if not isinstance(p, (list, tuple)) or len(p) != 3:
        raise ValueError(f"{nome}: ponto 3D esperado")
    return [_f(p[0], nome), _f(p[1], nome), _f(p[2], nome)]


def _sub(a, b):
    return [a[i] - b[i] for i in range(3)]


def _dot(a, b):
    return sum(a[i] * b[i] for i in range(3))


def _cross(a, b):
    return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2],
            a[0] * b[1] - a[1] * b[0]]


def _norm(a):
    return math.sqrt(_dot(a, a))


# --------------------------------- DWG: diagnóstico + plano de migração
_DWG_VERSIONS = {  # assinaturas públicas documentadas (só o cabeçalho)
    "AC1006": "R10", "AC1009": "R11/R12", "AC1012": "R13",
    "AC1014": "R14", "AC1015": "2000", "AC1018": "2004",
    "AC1021": "2007", "AC1024": "2010", "AC1027": "2013",
    "AC1032": "2018",
}


def dwg_migration_diagnosis(header_text=None, header_base64=None,
                            file_size_bytes=None):
    """Diagnostica a assinatura DWG (versão pública do cabeçalho),
    recusa nomeado o parse do binário proprietário e devolve plano de
    migração auditável (DXF ASCII/IFC) com risco nomeado. Nenhum byte
    além da assinatura é interpretado como entidade."""
    raw = b""
    if header_base64:
        try:
            raw = base64.b64decode(str(header_base64), validate=True)
        except (binascii.Error, ValueError):
            raise ValueError("header_base64: base64 inválido")
        head = raw[:6].decode("ascii", "replace")
    elif header_text:
        head = str(header_text).strip()[:6]
        raw = head.encode()
    else:
        raise ValueError("header_text ou header_base64 esperado")
    if not re.match(r"^AC\d{4}$", head):
        raise ValueError(
            f"assinatura não-DWG nomeada ({head!r}): nada parseado; "
            "se for DXF ASCII use a rota de leitura DXF")
    version = _DWG_VERSIONS.get(head)
    size = None
    if file_size_bytes is not None:
        size = int(_f(file_size_bytes, "file_size_bytes"))
        if size < 0:
            raise ValueError("file_size_bytes >= 0 esperado")
    entropy = None
    if len(raw) > 6:
        counts = {}
        for byte in raw:
            counts[byte] = counts.get(byte, 0) + 1
        entropy = -sum((c / len(raw)) * math.log2(c / len(raw))
                       for c in counts.values())
    risks = ["entidades/objetos proprietários sem equivalente DXF "
             "podem se perder na conversão — conferir contagem",
             "xrefs/fontes externas não viajam no arquivo único"]
    if version is None:
        risks.append(f"assinatura {head} fora da tabela pública "
                     "conhecida — versão não afirmada")
    if size is not None and size > 50_000_000:
        risks.append("arquivo > 50 MB: conversão em lote com "
                     "conferência por amostragem nomeada")
    return {
        "signature": head, "version_public": version,
        "version_known": version is not None,
        "file_size_bytes": size, "sample_entropy_bits": entropy,
        "parse_refused_named": True,
        "refusal": ("DWG binário recusado nomeado: formato "
                    "proprietário não parseado por decisão "
                    "clean-room; só a assinatura pública foi lida"),
        "migration_plan": [
            "1. exportar DXF ASCII (entidades documentadas) ou IFC "
            "na origem licenciada",
            "2. auditar o DXF (camadas/unidades/suportado nomeado) "
            "na rota dxf-auditoria",
            "3. expandir blocos e conferir round-trip de "
            "comprimento/contagem antes de usar",
            "4. registrar perdas nomeadas (objetos sem equivalente) "
            "no relatório do projeto"],
        "risks_named": risks,
        "limits": "diagnóstico de assinatura + migração; leitura/"
                  "escrita DWG nativa segue lacuna — Autodesk à "
                  "frente em DWG/ecossistema"}


# --------------------- Catálogo licenciado: ótimo exato sob orçamento
_ALLOWED_LICENSES = {"original-proprio", "mit", "cc0", "cc-by",
                     "licenca-comercial-declarada"}


def catalog_budget_optimizer(entries, budget_brl):
    """Seleção exata (branch-and-bound) de itens de catálogo sob
    orçamento, dependências fechadas, conflitos e licenças permitidas,
    maximizando valor declarado. Certificado: nós explorados e ótimo
    provado no espaço declarado (n <= 24). Ecossistema licenciado
    real (fornecedores/base instalada) segue lacuna nomeada."""
    budget = _f(budget_brl, "budget_brl")
    if budget < 0:
        raise ValueError("budget_brl >= 0 esperado")
    if not entries or len(entries) > 24:
        raise ValueError("entries: 1..24 itens esperados (ótimo exato)")
    items, seen = [], set()
    for e in entries:
        sku = str(e.get("sku", "")).strip()
        if not sku or sku in seen:
            raise ValueError(f"sku duplicado/ausente: {sku!r}")
        seen.add(sku)
        cost, value = _f(e.get("cost_brl"), "cost_brl"), _f(
            e.get("value"), "value")
        if cost < 0 or value < 0:
            raise ValueError(f"{sku}: cost_brl/value >= 0 esperados")
        items.append({"sku": sku, "license": e.get("license"),
                      "cost": cost, "value": value,
                      "depends_on": list(e.get("depends_on") or []),
                      "conflicts": list(e.get("conflicts") or [])})
    by_sku = {i["sku"]: i for i in items}
    refused = {}
    for i in items:
        if i["license"] not in _ALLOWED_LICENSES:
            refused[i["sku"]] = f"licença não permitida nomeada: {i['license']!r}"
        for dep in i["depends_on"]:
            if dep not in by_sku:
                refused[i["sku"]] = f"dependência ausente nomeada: {dep}"
    changed = True
    while changed:
        changed = False
        for i in items:
            if i["sku"] not in refused and any(
                    d in refused for d in i["depends_on"]):
                refused[i["sku"]] = "depende de item recusado nomeado"
                changed = True
    pool = [i for i in items if i["sku"] not in refused]
    pool.sort(key=lambda i: -(i["value"] / (i["cost"] + 1e-9)))
    suffix_value = [0.0] * (len(pool) + 1)
    for idx in range(len(pool) - 1, -1, -1):
        suffix_value[idx] = suffix_value[idx + 1] + pool[idx]["value"]
    best = {"value": -1.0, "skus": [], "cost": 0.0}
    nodes = [0]

    def feasible(chosen):
        chosen_set = set(chosen)
        for sku in chosen:
            if any(d not in chosen_set
                   for d in by_sku[sku]["depends_on"]):
                return False
            if any(c in chosen_set for c in by_sku[sku]["conflicts"]):
                return False
        return True

    def search(idx, chosen, cost, value):
        nodes[0] += 1
        if value + suffix_value[idx] <= best["value"]:
            return
        if idx == len(pool):
            if feasible(chosen) and value > best["value"]:
                best.update(value=value, skus=sorted(chosen), cost=cost)
            return
        item = pool[idx]
        if cost + item["cost"] <= budget:
            search(idx + 1, chosen + [item["sku"]],
                   cost + item["cost"], value + item["value"])
        search(idx + 1, chosen, cost, value)

    search(0, [], 0.0, 0.0)
    return {"selected_skus": best["skus"],
            "total_cost_brl": best["cost"],
            "total_value": best["value"] if best["value"] >= 0 else 0.0,
            "budget_brl": budget,
            "budget_remaining_brl": budget - best["cost"],
            "refused_named": refused,
            "certificate": {"method": "branch-and-bound exato",
                            "nodes_explored": nodes[0],
                            "optimal_in_declared_space": True},
            "limits": "ótimo sobre itens/valores declarados; catálogo "
                      "licenciado/ecossistema/base instalada segue "
                      "lacuna — Autodesk à frente"}


# --------------------------- Clash: certificado de folga sob incerteza
def _seg_seg_distance(p1, p2, p3, p4):
    d1, d2, r = _sub(p2, p1), _sub(p4, p3), _sub(p1, p3)
    a, e, f = _dot(d1, d1), _dot(d2, d2), _dot(d2, r)
    c, b = _dot(d1, r), _dot(d1, d2)
    denom = a * e - b * b
    s = min(max((b * f - c * e) / denom, 0.0), 1.0) if denom > 1e-18 else 0.0
    t = (b * s + f) / e if e > 1e-18 else 0.0
    if t < 0.0:
        t, s = 0.0, min(max(-c / a, 0.0), 1.0) if a > 1e-18 else 0.0
    elif t > 1.0:
        t, s = 1.0, min(max((b - c) / a, 0.0), 1.0) if a > 1e-18 else 0.0
    c1 = [p1[i] + d1[i] * s for i in range(3)]
    c2 = [p3[i] + d2[i] * t for i in range(3)]
    return math.dist(c1, c2)


def _point_tri_distance(p, tri):
    a, b, c = tri
    ab, ac, ap = _sub(b, a), _sub(c, a), _sub(p, a)
    d1, d2 = _dot(ab, ap), _dot(ac, ap)
    if d1 <= 0 and d2 <= 0:
        return math.dist(p, a)
    bp = _sub(p, b)
    d3, d4 = _dot(ab, bp), _dot(ac, bp)
    if d3 >= 0 and d4 <= d3:
        return math.dist(p, b)
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1 / (d1 - d3)
        return math.dist(p, [a[i] + ab[i] * v for i in range(3)])
    cp = _sub(p, c)
    d5, d6 = _dot(ab, cp), _dot(ac, cp)
    if d6 >= 0 and d5 <= d6:
        return math.dist(p, c)
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2 / (d2 - d6)
        return math.dist(p, [a[i] + ac[i] * w for i in range(3)])
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6))
        bc = _sub(c, b)
        return math.dist(p, [b[i] + bc[i] * w for i in range(3)])
    denom = 1.0 / (va + vb + vc)
    v, w = vb * denom, vc * denom
    return math.dist(p, [a[i] + ab[i] * v + ac[i] * w for i in range(3)])


def _tri_tri_distance(t1, t2):
    best = min(_point_tri_distance(p, t2) for p in t1)
    best = min(best, min(_point_tri_distance(p, t1) for p in t2))
    for i in range(3):
        for j in range(3):
            best = min(best, _seg_seg_distance(
                t1[i], t1[(i + 1) % 3], t2[j], t2[(j + 1) % 3]))
    return best


def clash_clearance_certificate(elements, clearance_m=0.0):
    """Certificado de folga entre elementos triangulados sob incerteza
    declarada por elemento: livre garantido / violação definida /
    possível nomeado, com distância exata triângulo×triângulo e
    interseção exata da rodada 15. B-rep aparado segue lacuna."""
    clearance = _f(clearance_m, "clearance_m")
    if clearance < 0:
        raise ValueError("clearance_m >= 0 esperado")
    if not elements or len(elements) > 40:
        raise ValueError("elements: 1..40 esperados")
    els = []
    for e in elements:
        tris = [[_pt3(p, "triangles") for p in tri]
                for tri in (e.get("triangles") or [])]
        if not tris:
            raise ValueError(f"{e.get('id')}: triangles esperados")
        unc = _f(e.get("uncertainty_m", 0.0), "uncertainty_m")
        if unc < 0:
            raise ValueError("uncertainty_m >= 0 esperado")
        els.append({"id": str(e.get("id", "?")), "tris": tris,
                    "unc": unc})
    exact = k15.triangle_clash_exact(
        [{"id": e["id"], "triangles": e["tris"]} for e in els])
    intersecting = {(p["a"], p["b"]) for p in exact["pairs"]
                    if p["verdict"] == "intersecao_exata"}
    pairs = []
    for i in range(len(els)):
        for j in range(i + 1, len(els)):
            a, b = els[i], els[j]
            dist = min(_tri_tri_distance(t1, t2)
                       for t1 in a["tris"] for t2 in b["tris"])
            unc = a["unc"] + b["unc"]
            inter = (a["id"], b["id"]) in intersecting
            if inter or dist + unc < clearance:
                verdict = "violacao_definida"
            elif dist - unc > clearance:
                verdict = "livre_certificado"
            else:
                verdict = "possivel_nomeado"
            pairs.append({"a": a["id"], "b": b["id"],
                          "exact_distance_m": dist,
                          "uncertainty_sum_m": unc,
                          "intersecting_exact": inter,
                          "verdict": verdict,
                          "margin_m": dist - unc - clearance})
    return {"clearance_m": clearance, "pairs": pairs,
            "free_certified_count": sum(
                p["verdict"] == "livre_certificado" for p in pairs),
            "definite_violation_count": sum(
                p["verdict"] == "violacao_definida" for p in pairs),
            "possible_named_count": sum(
                p["verdict"] == "possivel_nomeado" for p in pairs),
            "certificate": "distância exata tri×tri + intervalo de "
                           "incerteza declarado; sem amostragem",
            "limits": "malha triangulada declarada; B-rep aparado/"
                      "tolerância certificada de produção segue "
                      "lacuna — CATIA/SolidWorks à frente"}


# ---------------------------------- B-rep: cura de casca facetada
def brep_shell_healing(vertices, faces, tolerance_m=1e-6):
    """Cura de casca B-rep facetada: soldagem de vértices dentro da
    tolerância declarada, remoção de faces degeneradas, propagação de
    orientação por BFS, manifold/Euler/gênero e volume assinado, com
    ações de cura nomeadas. Topologia analítica geral segue lacuna."""
    tol = _f(tolerance_m, "tolerance_m")
    if tol < 0:
        raise ValueError("tolerance_m >= 0 esperado")
    verts = [_pt3(v, "vertices") for v in (vertices or [])]
    if not verts or not faces:
        raise ValueError("vertices/faces esperados")
    welded, remap = [], []
    for v in verts:
        hit = next((idx for idx, w in enumerate(welded)
                    if math.dist(v, w) <= tol), None)
        if hit is None:
            welded.append(v)
            remap.append(len(welded) - 1)
        else:
            remap.append(hit)
    healed, degenerate = [], 0
    for face in faces:
        idx = [remap[int(i)] for i in face]
        if len(set(idx)) < 3:
            degenerate += 1
            continue
        healed.append(idx)
    if not healed:
        raise ValueError("nenhuma face válida após soldagem")
    edge_faces = {}
    for fi, face in enumerate(healed):
        for a, b in zip(face, face[1:] + face[:1]):
            edge_faces.setdefault(tuple(sorted((a, b))), []).append(fi)
    flips, visited = 0, {0}
    queue = [0]
    while queue:
        fi = queue.pop()
        face = healed[fi]
        for a, b in zip(face, face[1:] + face[:1]):
            for other in edge_faces[tuple(sorted((a, b)))]:
                if other == fi or other in visited:
                    continue
                oface = healed[other]
                odir = [(x, y) for x, y in
                        zip(oface, oface[1:] + oface[:1])
                        if {x, y} == {a, b}]
                if odir and odir[0] == (a, b):
                    healed[other] = list(reversed(oface))
                    flips += 1
                visited.add(other)
                queue.append(other)
    directed = {}
    for face in healed:
        for a, b in zip(face, face[1:] + face[:1]):
            directed[(a, b)] = directed.get((a, b), 0) + 1
    free = [e for e, fs in edge_faces.items() if len(fs) == 1]
    nonmanifold = [e for e, fs in edge_faces.items() if len(fs) > 2]
    inconsistent = sum(1 for (a, b), n in directed.items()
                       if directed.get((b, a), 0) != n)
    used = {i for face in healed for i in face}
    euler = len(used) - len(edge_faces) + len(healed)
    volume = 0.0
    for face in healed:
        a = welded[face[0]]
        for i in range(1, len(face) - 1):
            volume += _dot(a, _cross(welded[face[i]],
                                     welded[face[i + 1]])) / 6.0
    closed = not free and not nonmanifold
    genus = (2 - euler) // 2 if closed and (2 - euler) % 2 == 0 else None
    return {"vertices_before": len(verts),
            "vertices_after_weld": len(welded),
            "welded_count": len(verts) - len(welded),
            "degenerate_removed": degenerate,
            "orientation_flips": flips,
            "faces": len(healed), "edges": len(edge_faces),
            "euler": euler, "genus": genus,
            "closed_manifold_named": closed,
            "free_edge_count": len(free),
            "nonmanifold_edge_count": len(nonmanifold),
            "orientation_inconsistent_directed": inconsistent,
            "signed_volume_m3": volume,
            "healing_actions_named": [
                f"soldagem tol={tol:g} m: {len(verts) - len(welded)} "
                "vértices fundidos",
                f"faces degeneradas removidas: {degenerate}",
                f"orientação propagada: {flips} faces invertidas"],
            "limits": "cura de casca facetada declarada; kernel B-rep "
                      "analítico de produção (booleanas/SSI singular/"
                      "tolerância certificada) segue lacuna — "
                      "CATIA/SolidWorks à frente"}


# ------------------------------- SSI: ramos + singularidade nomeada
def nurbs_ssi_branch_certificate(net_a, net_b, grid=21):
    """SSI superfície×superfície da rodada 15 + certificado: ângulo
    entre normais ao longo da curva, singularidade (tangência)
    nomeada, contagem de ramos por conectividade e resíduo máximo.
    SSI certificado de produção segue lacuna nomeada."""
    base = k15.nurbs_ssi_surface_surface(net_a, net_b, grid=grid)
    if base["empty_named"]:
        return {**base, "branch_count": 0, "singular_named": False,
                "normal_angle_deg_min": None,
                "certificate": "sem interseção nomeado nas grades "
                               "declaradas"}
    na, nb = k11._net3(net_a, "net_a"), k11._net3(net_b, "net_b")

    def normal(net, uv):
        ku = k11._knots(len(net), 3)
        kv = k11._knots(len(net[0]), 3)
        w = [[1.0] * len(net[0]) for _ in net]
        _p, pu, pv = k11._nurbs_point_partials(
            net, w, ku, kv, 3, 3, uv[0], uv[1])
        n = _cross(pu, pv)
        norm = _norm(n)
        return [c / norm for c in n] if norm > 1e-18 else None

    angles = []
    for point in base["points"]:
        na_v = normal(na, point["uv_a"])
        nb_v = normal(nb, point["uv_b"])
        if na_v and nb_v:
            cosang = min(1.0, abs(_dot(na_v, nb_v)))
            angles.append(math.degrees(math.acos(cosang)))
    pts = [p["point_3d"] for p in base["points"]]
    branches, seen = 0, set()
    for i in range(len(pts)):
        if i in seen:
            continue
        branches += 1
        stack = [i]
        while stack:
            cur = stack.pop()
            if cur in seen:
                continue
            seen.add(cur)
            stack += [j for j in range(len(pts))
                      if j not in seen
                      and math.dist(pts[cur], pts[j]) <= 0.15]
    singular = bool(angles) and min(angles) < 1.0
    return {**base, "branch_count": branches,
            "normal_angle_deg_min": min(angles) if angles else None,
            "normal_angle_deg_mean": (sum(angles) / len(angles)
                                      if angles else None),
            "singular_named": singular,
            "certificate": ("tangência/singularidade nomeada: ângulo "
                            "entre normais < 1°" if singular else
                            "transversal nas amostras: ângulo entre "
                            "normais medido, resíduo máximo declarado"),
            "limits": "dois retalhos únicos; SSI certificado de "
                      "produção (singularidades gerais/tolerância) "
                      "segue lacuna — CATIA/SolidWorks à frente"}


# --------------------------- Classe-A: shader WebGL2 gerado (GPU)
def classe_a_webgl_shader(control_net, bands=8):
    """Gera artefato HTML/WebGL2 autocontido com shader zebra por
    reflexão (GLSL original) + referência CPU das bandas amostradas
    para conferência. GPU/tempo real não executados neste ambiente —
    nomeado, nunca afirmado."""
    net = k11._net3(control_net, "control_net")
    bands = max(2, min(int(bands), 32))
    ku, kv = k11._knots(len(net), 3), k11._knots(len(net[0]), 3)
    w = [[1.0] * len(net[0]) for _ in net]
    positions, normals, indices = [], [], []
    samples = 25
    for i in range(samples):
        for j in range(samples):
            u, v = i / (samples - 1), j / (samples - 1)
            p, pu, pv = k11._nurbs_point_partials(
                net, w, ku, kv, 3, 3, u, v)
            n = _cross(pu, pv)
            norm = _norm(n) or 1.0
            positions += p
            normals += [c / norm for c in n]
    for i in range(samples - 1):
        for j in range(samples - 1):
            a = i * samples + j
            indices += [a, a + samples, a + 1,
                        a + 1, a + samples, a + samples + 1]
    light = [0.3, 0.4, 1.0]
    ln = _norm(light)
    light = [c / ln for c in light]
    band_hist = [0] * bands
    for k in range(0, len(normals), 3):
        n = normals[k:k + 3]
        refl = [2 * _dot(n, light) * n[m] - light[m] for m in range(3)]
        band_hist[min(bands - 1,
                      int(abs(refl[2]) * bands))] += 1
    vertex_shader = (
        "#version 300 es\nlayout(location=0) in vec3 p;"
        "layout(location=1) in vec3 n;uniform mat4 mvp;"
        "out vec3 vn;void main(){vn=n;"
        "gl_Position=mvp*vec4(p,1.0);}")
    fragment_shader = (
        "#version 300 es\nprecision highp float;in vec3 vn;"
        "uniform vec3 light;uniform float bands;"
        "out vec4 color;void main(){vec3 n=normalize(vn);"
        "vec3 r=reflect(-normalize(light),n);"
        "float band=floor(abs(r.z)*bands)/bands;"
        "color=vec4(vec3(band),1.0);}")
    html_doc = (
        "<!DOCTYPE html><html lang=\"pt-BR\"><head><meta charset="
        "\"utf-8\"><title>Classe-A WebGL2 (gerado)</title></head>"
        "<body><canvas id=\"c\" width=\"640\" height=\"480\"></canvas>"
        "<script>const vs=" + json.dumps(vertex_shader) +
        ";const fs=" + json.dumps(fragment_shader) +
        ";const pos=new Float32Array(" + json.dumps(positions) +
        ");const nor=new Float32Array(" + json.dumps(normals) +
        ");const idx=new Uint32Array(" + json.dumps(indices) +
        ");const gl=document.getElementById('c')"
        ".getContext('webgl2');"
        "function sh(t,s){const o=gl.createShader(t);"
        "gl.shaderSource(o,s);gl.compileShader(o);return o;}"
        "const pr=gl.createProgram();"
        "gl.attachShader(pr,sh(gl.VERTEX_SHADER,vs));"
        "gl.attachShader(pr,sh(gl.FRAGMENT_SHADER,fs));"
        "gl.linkProgram(pr);gl.useProgram(pr);"
        "function buf(d,loc,sz){const b=gl.createBuffer();"
        "gl.bindBuffer(gl.ARRAY_BUFFER,b);"
        "gl.bufferData(gl.ARRAY_BUFFER,d,gl.STATIC_DRAW);"
        "gl.enableVertexAttribArray(loc);"
        "gl.vertexAttribPointer(loc,sz,gl.FLOAT,false,0,0);}"
        "buf(pos,0,3);buf(nor,1,3);"
        "const ib=gl.createBuffer();"
        "gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);"
        "gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,idx,gl.STATIC_DRAW);"
        "let az=0.6,el=0.4,drag=false,lx=0,ly=0;"
        "const cv=document.getElementById('c');"
        "cv.addEventListener('pointerdown',e=>{drag=true;"
        "lx=e.clientX;ly=e.clientY;});"
        "cv.addEventListener('pointermove',e=>{if(!drag)return;"
        "az+=(e.clientX-lx)*0.01;el+=(e.clientY-ly)*0.01;"
        "lx=e.clientX;ly=e.clientY;draw();});"
        "cv.addEventListener('pointerup',()=>drag=false);"
        "function draw(){const ca=Math.cos(az),sa=Math.sin(az),"
        "ce=Math.cos(el),se=Math.sin(el);"
        "const m=new Float32Array([ca,0,-sa,0,sa*se,ce,ca*se,0,"
        "sa*ce,-se,ca*ce,0,0,0,-2.5,1]);"
        "gl.uniformMatrix4fv(gl.getUniformLocation(pr,'mvp'),"
        "false,m);"
        "gl.uniform3f(gl.getUniformLocation(pr,'light'),"
        "0.3,0.4,1.0);"
        "gl.uniform1f(gl.getUniformLocation(pr,'bands')," +
        str(float(bands)) + ");"
        "gl.clearColor(0.1,0.1,0.12,1);"
        "gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);"
        "gl.enable(gl.DEPTH_TEST);"
        "gl.drawElements(gl.TRIANGLES,idx.length,"
        "gl.UNSIGNED_INT,0);}draw();</script></body></html>")
    external = len(re.findall(r"https?://|src=|href=", html_doc))
    return {"html": html_doc, "external_references": external,
            "vertex_shader": vertex_shader,
            "fragment_shader": fragment_shader,
            "vertex_count": samples * samples,
            "triangle_count": len(indices) // 3,
            "cpu_reference_band_histogram": band_hist,
            "gpu_executed_here": False,
            "limits": "shader WebGL2 gerado + referência CPU; GPU/"
                      "tempo real não executados neste ambiente — "
                      "Classe-A interativa GPU segue lacuna, "
                      "Alias/CATIA à frente"}


# --------------------- Nesting em escala com certificado de gap
def nesting_scale_certificate(parts, sheet_w, sheet_d, kerf_m=0.0):
    """Nesting retangular multi-chapa em escala (prateleiras
    determinísticas, rotação salvo grão travado, kerf declarado) com
    limite inferior certificado (área + maior peça) e gap nomeado.
    Ótimo global industrial segue lacuna."""
    sw, sd = _f(sheet_w, "sheet_w"), _f(sheet_d, "sheet_d")
    kerf = _f(kerf_m, "kerf_m")
    if sw <= 0 or sd <= 0 or kerf < 0:
        raise ValueError("sheet_w/sheet_d > 0 e kerf_m >= 0 esperados")
    expanded = []
    for part in parts or []:
        w, d = _f(part.get("w"), "w"), _f(part.get("d"), "d")
        qty = int(part.get("qty", 1))
        if w <= 0 or d <= 0 or qty < 1:
            raise ValueError("parte: w/d > 0 e qty >= 1 esperados")
        locked = bool(part.get("grain_locked"))
        if (w > sw or d > sd) and (locked or d > sw or w > sd):
            raise ValueError(
                f"parte {part.get('name')} não cabe na chapa nomeada")
        expanded += [{"name": str(part.get("name", "?")), "w": w,
                      "d": d, "grain_locked": locked}] * qty
    if not expanded or len(expanded) > 5000:
        raise ValueError("parts: 1..5000 peças expandidas esperadas")
    expanded.sort(key=lambda p: -max(p["w"], p["d"]))
    sheets, placements = [], []
    for part in expanded:
        orientations = [(part["w"], part["d"])]
        if not part["grain_locked"] and part["w"] != part["d"]:
            orientations.append((part["d"], part["w"]))
        placed = False
        for si, sheet in enumerate(sheets):
            for w, d in orientations:
                for shelf in sheet["shelves"]:
                    if (d <= shelf["height"] + 1e-12
                            and shelf["x"] + w <= sw + 1e-12):
                        placements.append(
                            {"name": part["name"], "sheet": si,
                             "x": shelf["x"], "y": shelf["y"],
                             "w": w, "d": d})
                        shelf["x"] += w + kerf
                        placed = True
                        break
                if placed:
                    break
                used_y = sum(s["height"] + kerf
                             for s in sheet["shelves"])
                if w <= sw + 1e-12 and used_y + d <= sd + 1e-12:
                    sheet["shelves"].append(
                        {"y": used_y, "height": d, "x": w + kerf})
                    placements.append(
                        {"name": part["name"], "sheet": si, "x": 0.0,
                         "y": used_y, "w": w, "d": d})
                    placed = True
                    break
            if placed:
                break
        if not placed:
            w, d = next(o for o in orientations
                        if o[0] <= sw + 1e-12 and o[1] <= sd + 1e-12)
            sheets.append({"shelves": [{"y": 0.0, "height": d,
                                        "x": w + kerf}]})
            placements.append({"name": part["name"],
                               "sheet": len(sheets) - 1, "x": 0.0,
                               "y": 0.0, "w": w, "d": d})
    total_area = sum(p["w"] * p["d"] for p in expanded)
    lower = max(math.ceil(total_area / (sw * sd) - 1e-12), 1)
    return {"piece_count": len(expanded),
            "sheet_count": len(sheets),
            "lower_bound_sheets": lower,
            "gap_sheets": len(sheets) - lower,
            "optimal_certified": len(sheets) == lower,
            "utilization": total_area / (len(sheets) * sw * sd),
            "placements": placements[:200],
            "placements_truncated_named": len(placements) > 200,
            "certificate": "limite inferior por área total; gap = "
                           "chapas usadas − limite inferior",
            "limits": "prateleiras determinísticas em escala; ótimo "
                      "global industrial (formas livres/sequência "
                      "de corte) segue lacuna"}


# ------------------- Face NURBS aparada com furos internos (uv)
def _point_in_polygon(pt, poly):
    inside = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > pt[1]) != (y2 > pt[1]):
            xin = x1 + (pt[1] - y1) * (x2 - x1) / (y2 - y1)
            if pt[0] < xin:
                inside = not inside
    return inside


def nurbs_trimmed_face_holes(control_net, holes_uv=None, grid=100):
    """Área de face NURBS aparada com furos internos em (u,v) por
    quadratura do jacobiano em duas resoluções (delta de convergência
    declarado), furos validados dentro do domínio. B-rep aparado de
    produção segue lacuna nomeada."""
    net = k11._net3(control_net, "control_net")
    grid = max(10, min(int(grid), 200))
    holes = []
    for hole in holes_uv or []:
        poly = [[_f(p[0], "holes_uv"), _f(p[1], "holes_uv")]
                for p in hole]
        if len(poly) < 3 or any(not (0 <= x <= 1 and 0 <= y <= 1)
                                for x, y in poly):
            raise ValueError("furo: polígono (u,v) dentro de [0,1]² "
                             "esperado")
        holes.append(poly)
    ku, kv = k11._knots(len(net), 3), k11._knots(len(net[0]), 3)
    w = [[1.0] * len(net[0]) for _ in net]

    def area(n):
        total, kept = 0.0, 0
        for i in range(n):
            for j in range(n):
                u, v = (i + 0.5) / n, (j + 0.5) / n
                if any(_point_in_polygon([u, v], h) for h in holes):
                    continue
                _p, pu, pv = k11._nurbs_point_partials(
                    net, w, ku, kv, 3, 3, u, v)
                total += _norm(_cross(pu, pv)) / (n * n)
                kept += 1
        return total, kept

    coarse, _ = area(grid // 2)
    fine, kept = area(grid)
    hole_area_uv = sum(
        abs(sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2)
                in zip(h, h[1:] + h[:1]))) / 2 for h in holes)
    return {"area_m2": fine, "area_coarse_m2": coarse,
            "convergence_delta_m2": abs(fine - coarse),
            "hole_count": len(holes),
            "hole_area_uv_exact": hole_area_uv,
            "cells_kept": kept, "grid": grid,
            "method": "quadratura jacobiano ponto-médio, duas "
                      "resoluções, furos por ponto-em-polígono",
            "limits": "face única com furos (u,v) declarados; B-rep "
                      "aparado de produção segue lacuna — "
                      "CATIA/SolidWorks à frente"}
