"""Kernel rodada 19 (continuação 20, 31/12/2026) — clean-room original.

Aprofunda gaps nomeados das rodadas anteriores só com conceitos públicos
e stdlib, sem copiar código/texto/UI de fabricante: diagnóstico DWG
(recusa de parse binário nomeada), auditoria topológica B-rep (arestas/
Euler, sem kernel geométrico), linhas de reflexão Classe-A amostradas
em CPU (GPU não executada), nesting guilhotina com certificado de gap,
portão de licença de catálogo + SINAPI por UF/regime/data-base,
manifesto de ferramentas tipo MCP em dry-run, surrogate GP com
incerteza posterior e diff de revisões de modelo. Saída é
minuta/triagem: veredito é do profissional habilitado/autoridade;
preço sem fonte/UF/data-base é recusado; selo NÃO APROVADO, RT vazio.
Parcial declarado nunca é paridade com Autodesk/CATIA/SolidWorks/Alias.
"""
import hashlib, json, math

def _f(x, nome):
    try:
        v = float(x)
    except (TypeError, ValueError):
        raise ValueError(f"{nome}: número esperado")
    if not math.isfinite(v):
        raise ValueError(f"{nome}: finito esperado")
    return v

def _hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True,
                                     ensure_ascii=False).encode()).hexdigest()

# ---------------- DWG: diagnóstico + recusa nomeada (sem parse binário)
_DWG_VERSIONS = {"AC1009": "R12", "AC1012": "R13", "AC1014": "R14",
                 "AC1015": "2000", "AC1018": "2004", "AC1021": "2007",
                 "AC1024": "2010", "AC1027": "2013", "AC1032": "2018"}

def dwg_header_diagnostic(header, file_size_bytes=None, filename=None):
    """Lê só o código de versão do cabeçalho (6 chars públicos ACxxxx) e
    recusa o parse binário: DWG é formato proprietário; sem biblioteca
    licenciada não há leitura honesta. Recomenda DXF/IFC ou conversor
    licenciado do cliente, com quarentena do arquivo original."""
    if not isinstance(header, str) or len(header.strip()) < 6:
        raise ValueError("header: ao menos 6 caracteres do cabeçalho")
    code = header.strip()[:6].upper()
    known = code in _DWG_VERSIONS
    size = None
    if file_size_bytes is not None:
        size = _f(file_size_bytes, "file_size_bytes")
        if size < 0:
            raise ValueError("file_size_bytes: não negativo esperado")
    return {"version_code": code,
            "version_named": _DWG_VERSIONS.get(code, "desconhecida"),
            "version_known_named": known,
            "filename": filename, "file_size_bytes": size,
            "binary_parse_refused_named": True,
            "refusal_reason_named": "formato binário proprietário sem "
            "biblioteca licenciada nesta branch; parse inventado seria "
            "falso",
            "quarantine_recommended_named": True,
            "next_steps_named": ["pedir DXF/IFC ao autor",
                                 "conversor licenciado do cliente",
                                 "conferir unidades/escala após conversão"],
            "limits": "só cabeçalho; entidades/camadas não lidas — "
                      "AutoCAD/ODA seguem à frente"}

# ---------------- B-rep: auditoria topológica (sem kernel geométrico)
def brep_shell_audit(faces, vertex_count=None):
    """Audita a topologia de uma casca B-rep declarada: cada aresta não
    orientada deve aparecer 2× (casca fechada/manifold), orientações
    opostas entre faces vizinhas e Euler V-E+F quando V é declarado.
    Não avalia geometria (superfícies/tolerâncias): kernel B-rep de
    produção segue lacuna nomeada."""
    if not isinstance(faces, list) or not faces:
        raise ValueError("faces: lista não vazia esperada")
    edge_count, edge_dir, degenerate = {}, {}, 0
    for fi, face in enumerate(faces):
        edges = face.get("edges") if isinstance(face, dict) else None
        if not isinstance(edges, list) or len(edges) < 3:
            degenerate += 1
            continue
        for a, b in edges:
            key = tuple(sorted((str(a), str(b))))
            edge_count[key] = edge_count.get(key, 0) + 1
            edge_dir.setdefault(key, []).append((str(a), str(b)))
    boundary = [list(k) for k, c in edge_count.items() if c == 1]
    nonmanifold = [list(k) for k, c in edge_count.items() if c > 2]
    same_dir = [list(k) for k, ds in edge_dir.items()
                if len(ds) == 2 and ds[0] == ds[1]]
    euler = None
    if vertex_count is not None:
        v = int(vertex_count)
        euler = {"vertices": v, "edges": len(edge_count),
                 "faces": len(faces),
                 "v_minus_e_plus_f": v - len(edge_count) + len(faces),
                 "genus0_expected_2_named":
                     v - len(edge_count) + len(faces) == 2}
    closed = not boundary and not nonmanifold and degenerate == 0
    return {"face_count": len(faces), "edge_count": len(edge_count),
            "degenerate_faces_named": degenerate,
            "boundary_edges_named": boundary,
            "nonmanifold_edges_named": nonmanifold,
            "same_direction_edges_named": same_dir,
            "closed_manifold_topology_named": closed,
            "orientation_consistent_named": not same_dir,
            "euler": euler,
            "limits": "topologia declarada apenas; geometria/tolerância/"
                      "booleanas de produção não avaliadas — kernel "
                      "B-rep comercial segue à frente"}

# ---------------- Classe-A: linhas de reflexão amostradas (CPU)
def _bezier(ctrl, t):
    pts = [list(p) for p in ctrl]
    while len(pts) > 1:
        pts = [[pts[i][j] + (pts[i + 1][j] - pts[i][j]) * t
                for j in range(3)] for i in range(len(pts) - 1)]
    return pts[0]

def _bezier_surface(net, u, v):
    rows = [_bezier(row, u) for row in net]
    return _bezier(rows, v)

def class_a_highlight_lines(control_net, samples=9, stripes=12,
                            view_dir=(0.0, 0.0, 1.0)):
    """Amostra superfície de Bézier (rede de controle declarada), normal
    por diferenças finitas e valor de faixa de reflexão
    sin(k·(reflexão·eixo)); mede salto máximo entre amostras vizinhas
    como proxy de descontinuidade de highlight. CPU amostrado: shader
    GPU/Classe-A de produção não executado aqui, nomeado."""
    if not isinstance(control_net, list) or len(control_net) < 2 or \
            any(not isinstance(r, list) or len(r) < 2
                for r in control_net):
        raise ValueError("control_net: rede ao menos 2x2 esperada")
    net = [[[ _f(c, "control_net") for c in p] for p in row]
           for row in control_net]
    if any(len(p) != 3 for row in net for p in row):
        raise ValueError("control_net: pontos 3D esperados")
    n = max(3, min(int(samples), 33))
    view = [_f(c, "view_dir") for c in view_dir]
    vn = math.sqrt(sum(c * c for c in view)) or 1.0
    view = [c / vn for c in view]
    eps = 1e-4
    grid = []
    for i in range(n):
        row = []
        for j in range(n):
            u, v = i / (n - 1), j / (n - 1)
            p = _bezier_surface(net, u, v)
            pu = _bezier_surface(net, min(u + eps, 1.0), v)
            pv = _bezier_surface(net, u, min(v + eps, 1.0))
            du = [pu[k] - p[k] for k in range(3)]
            dv = [pv[k] - p[k] for k in range(3)]
            normal = [du[1] * dv[2] - du[2] * dv[1],
                      du[2] * dv[0] - du[0] * dv[2],
                      du[0] * dv[1] - du[1] * dv[0]]
            nn = math.sqrt(sum(c * c for c in normal))
            if nn < 1e-12:
                row.append({"u": u, "v": v, "degenerate_named": True})
                continue
            normal = [c / nn for c in normal]
            dot = sum(normal[k] * view[k] for k in range(3))
            refl = [2 * dot * normal[k] - view[k] for k in range(3)]
            stripe = math.sin(float(stripes) * math.pi * refl[0])
            row.append({"u": u, "v": v, "point": p, "normal": normal,
                        "stripe_value": stripe})
        grid.append(row)
    max_jump = 0.0
    for i in range(n):
        for j in range(n):
            cur = grid[i][j].get("stripe_value")
            if cur is None:
                continue
            for di, dj in ((1, 0), (0, 1)):
                ni, nj = i + di, j + dj
                if ni < n and nj < n:
                    nxt = grid[ni][nj].get("stripe_value")
                    if nxt is not None:
                        max_jump = max(max_jump, abs(cur - nxt))
    return {"samples_per_side": n, "stripes": int(stripes),
            "grid": grid, "max_stripe_jump_named": max_jump,
            "gpu_executed_named": False,
            "limits": "proxy CPU amostrado de highlight; continuidade "
                      "G2/G3 e shader GPU Classe-A não provados — "
                      "Alias/ICEM seguem à frente"}

# ---------------- Nesting guilhotina + certificado de gap
def nesting_guillotine_certificate(parts, sheet_w_m, sheet_d_m,
                                   kerf_m=0.0, allow_rotation=True):
    """Empacota retângulos em prateleiras guilhotina (cortes retos),
    várias chapas, com kerf declarado; certificado compara chapas
    usadas × limite inferior por área. Nesting irregular/industrial
    segue lacuna: aqui só retângulo e prateleira."""
    sw, sd = _f(sheet_w_m, "sheet_w_m"), _f(sheet_d_m, "sheet_d_m")
    kerf = _f(kerf_m, "kerf_m")
    if sw <= 0 or sd <= 0 or kerf < 0:
        raise ValueError("chapa positiva e kerf não negativo esperados")
    if not isinstance(parts, list) or not parts:
        raise ValueError("parts: lista não vazia esperada")
    items = []
    for p in parts:
        w, d = _f(p["w"], "parts.w"), _f(p["d"], "parts.d")
        qty = int(p.get("qty", 1))
        if w <= 0 or d <= 0 or qty < 1:
            raise ValueError("parts: dimensões/qty positivas esperadas")
        for _ in range(qty):
            items.append({"name": str(p.get("name", "peca")),
                          "w": w, "d": d})
    items.sort(key=lambda it: -max(it["w"], it["d"]))
    sheets, unplaced = [], []
    for it in items:
        placed = False
        orientations = [(it["w"], it["d"], False)]
        if allow_rotation and it["w"] != it["d"]:
            orientations.append((it["d"], it["w"], True))
        for sheet in sheets:
            for shelf in sheet["shelves"]:
                for w, d, rot in orientations:
                    if d <= shelf["depth"] + 1e-9 and \
                            shelf["x"] + w <= sw + 1e-9:
                        shelf["placements"].append(
                            {"name": it["name"], "x": shelf["x"],
                             "y": shelf["y"], "w": w, "d": d,
                             "rotated_named": rot})
                        shelf["x"] += w + kerf
                        placed = True
                        break
                if placed:
                    break
            if placed:
                break
            used_d = sum(s["depth"] + kerf for s in sheet["shelves"])
            for w, d, rot in orientations:
                if w <= sw + 1e-9 and used_d + d <= sd + 1e-9:
                    sheet["shelves"].append(
                        {"y": used_d, "depth": d, "x": w + kerf,
                         "placements": [{"name": it["name"], "x": 0.0,
                                          "y": used_d, "w": w, "d": d,
                                          "rotated_named": rot}]})
                    placed = True
                    break
            if placed:
                break
        if not placed:
            fits = any(w <= sw + 1e-9 and d <= sd + 1e-9
                       for w, d, _ in orientations)
            if not fits:
                unplaced.append(it["name"])
                continue
            w, d, rot = next(o for o in orientations
                             if o[0] <= sw + 1e-9 and o[1] <= sd + 1e-9)
            sheets.append({"shelves": [
                {"y": 0.0, "depth": d, "x": w + kerf,
                 "placements": [{"name": it["name"], "x": 0.0, "y": 0.0,
                                  "w": w, "d": d,
                                  "rotated_named": rot}]}]})
    parts_area = sum(it["w"] * it["d"] for it in items)
    lower = math.ceil(parts_area / (sw * sd) - 1e-9) if parts_area else 0
    used = len(sheets)
    return {"sheet_count": used, "parts_count": len(items),
            "unplaced_named": unplaced, "sheets": sheets,
            "parts_area_m2": parts_area, "sheet_area_m2": sw * sd,
            "area_lower_bound_sheets": lower,
            "gap_sheets_named": used - lower,
            "utilization_0_1": parts_area / (used * sw * sd) if used else 0,
            "kerf_m": kerf, "allow_rotation_named": bool(allow_rotation),
            "limits": "guilhotina retangular por prateleira; forma "
                      "irregular, veio e nesting industrial seguem "
                      "lacuna — otimizadores comerciais à frente"}

# ---------------- Catálogo: licença + SINAPI por UF/regime/data-base
def catalog_license_gate(items):
    """Portão de catálogo: item sem licença/fonte declarada vai p/
    quarentena nomeada (nunca entra como se fosse licenciado); preço
    SINAPI só é aceito com UF + regime + data-base declarados —
    divergência não vira média entre estados."""
    if not isinstance(items, list) or not items:
        raise ValueError("items: lista não vazia esperada")
    accepted, quarantine = [], []
    for it in items:
        name = str(it.get("name", "item"))
        reasons = []
        if not it.get("license"):
            reasons.append("sem_licenca_declarada")
        if not it.get("source"):
            reasons.append("sem_fonte_declarada")
        price = it.get("sinapi_price_brl")
        price_ok = None
        if price is not None:
            missing = [f for f in ("uf", "regime", "data_base")
                       if not it.get(f)]
            if missing:
                reasons.append("preco_sinapi_sem_" + "_".join(missing))
                price_ok = False
            else:
                price_ok = True
        row = {"name": name, "license": it.get("license"),
               "source": it.get("source"),
               "manufacturer": it.get("manufacturer"),
               "sinapi_price_accepted_named": price_ok,
               "uf": it.get("uf"), "regime": it.get("regime"),
               "data_base": it.get("data_base"),
               "reasons_named": reasons}
        (quarantine if reasons else accepted).append(row)
    return {"accepted": accepted, "quarantine_named": quarantine,
            "accepted_count": len(accepted),
            "quarantine_count": len(quarantine),
            "limits": "declaração conferida, licença não auditada "
                      "juridicamente; catálogo licenciado de fabricante "
                      "segue lacuna — veredito do profissional"}

# ---------------- Manifesto tipo MCP (dry-run, nada executado)
_WRITE_ACTIONS = {"create", "update", "delete", "publish", "send", "pay"}

def mcp_tool_manifest(tools, allowlist):
    """Gera manifesto de ferramentas tipo MCP a partir de declarações,
    validando allowlist, schema mínimo de argumentos e marcando ação
    de escrita como aprovação obrigatória. Dry-run: nenhum servidor
    MCP real é ligado nem ferramenta executada."""
    if not isinstance(tools, list) or not tools:
        raise ValueError("tools: lista não vazia esperada")
    allowed = {str(a.get("tool")): a for a in (allowlist or [])}
    manifest, refused = [], []
    for tool in tools:
        name = str(tool.get("name", ""))
        action = str(tool.get("action", "read")).lower()
        if name not in allowed:
            refused.append({"tool": name,
                            "reason_named": "fora_da_allowlist"})
            continue
        props = {}
        for arg in tool.get("args") or []:
            props[str(arg["name"])] = {
                "type": str(arg.get("type", "string"))}
        required = [str(a["name"]) for a in (tool.get("args") or [])
                    if a.get("required")]
        manifest.append({
            "name": name, "action": action,
            "description": str(tool.get("description", "")),
            "input_schema": {"type": "object", "properties": props,
                             "required": required},
            "approval_required_named": action in _WRITE_ACTIONS,
            "dry_run_named": True})
    return {"manifest": manifest, "refused_named": refused,
            "tool_count": len(manifest), "executed_named": False,
            "manifest_hash": _hash(manifest),
            "limits": "manifesto dry-run; servidor MCP real ligado ao "
                      "solver/modelo segue lacuna nomeada"}

# ---------------- Surrogate GP com incerteza posterior
def _solve(matrix, vector):
    n = len(vector)
    aug = [row[:] + [vector[i]] for i, row in enumerate(matrix)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) < 1e-12:
            raise ValueError("matriz singular: amostras degeneradas")
        aug[col], aug[piv] = aug[piv], aug[col]
        for r in range(n):
            if r != col:
                factor = aug[r][col] / aug[col][col]
                for c in range(col, n + 1):
                    aug[r][c] -= factor * aug[col][c]
    return [aug[i][n] / aug[i][i] for i in range(n)]

def surrogate_gp_uncertainty(samples, candidates, length_scale=1.0,
                             noise=1e-6):
    """Processo gaussiano RBF (kernel ridge) sobre simulações já
    feitas: média e desvio posterior por candidato; desvio alto ou
    longe do envelope = conferir no solver. Sem treino em
    geometria/CFD e sem certificação — triagem apenas."""
    if not isinstance(samples, list) or len(samples) < 3:
        raise ValueError("samples: ao menos 3 simulações de treino")
    xs = [[_f(c, "samples.x") for c in s["x"]] for s in samples]
    ys = [_f(s["y"], "samples.y") for s in samples]
    dim = len(xs[0])
    if any(len(x) != dim for x in xs):
        raise ValueError("samples.x: dimensões inconsistentes")
    if not isinstance(candidates, list) or not candidates:
        raise ValueError("candidates: lista não vazia esperada")
    cands = [[_f(c, "candidates") for c in cand] for cand in candidates]
    if any(len(c) != dim for c in cands):
        raise ValueError("candidates: dimensão difere do treino")
    ls = _f(length_scale, "length_scale")
    if ls <= 0:
        raise ValueError("length_scale: positivo esperado")
    y_mean = sum(ys) / len(ys)
    yc = [y - y_mean for y in ys]
    def kernel(a, b):
        return math.exp(-sum((a[i] - b[i]) ** 2 for i in range(dim))
                        / (2 * ls * ls))
    kmat = [[kernel(xs[i], xs[j]) + (noise if i == j else 0.0)
             for j in range(len(xs))] for i in range(len(xs))]
    alpha = _solve(kmat, yc)
    rows = []
    for idx, cand in enumerate(cands):
        kvec = [kernel(cand, x) for x in xs]
        mean = y_mean + sum(kvec[i] * alpha[i] for i in range(len(xs)))
        kinv_k = _solve(kmat, kvec)
        var = max(0.0, 1.0 - sum(kvec[i] * kinv_k[i]
                                 for i in range(len(xs))))
        std = math.sqrt(var)
        dmin = min(math.sqrt(sum((cand[i] - x[i]) ** 2
                                 for i in range(dim))) for x in xs)
        rows.append({"index": idx, "x": cand, "predicted_mean": mean,
                     "posterior_std_named": std,
                     "nearest_train_distance": dmin,
                     "needs_solver_check_named":
                         bool(std > 0.5 or dmin > 2 * ls)})
    return {"train_count": len(xs), "dimension": dim,
            "length_scale": ls, "candidates": rows,
            "solver_check_count_named": sum(
                1 for r in rows if r["needs_solver_check_named"]),
            "limits": "GP tabular sobre amostras declaradas; sem "
                      "geometria/CFD, conferir no solver — SimAI/"
                      "PhysicsAI seguem à frente"}

# ---------------- Diff de revisões de modelo
def revision_diff_audit(revision_a, revision_b):
    """Compara duas revisões declaradas de elementos (id + props):
    adicionados, removidos e alterados com campos mudados e hash por
    elemento. Comparação de dados declarados, não leitura visual de
    prancha/modelo — conferência do profissional."""
    def index(rev, nome):
        if not isinstance(rev, list):
            raise ValueError(f"{nome}: lista esperada")
        out = {}
        for el in rev:
            eid = str(el.get("id", ""))
            if not eid:
                raise ValueError(f"{nome}: elemento sem id")
            if eid in out:
                raise ValueError(f"{nome}: id duplicado {eid}")
            out[eid] = el
        return out
    a, b = index(revision_a, "revision_a"), index(revision_b, "revision_b")
    added = sorted(set(b) - set(a))
    removed = sorted(set(a) - set(b))
    changed = []
    for eid in sorted(set(a) & set(b)):
        if _hash(a[eid]) == _hash(b[eid]):
            continue
        fields = sorted(k for k in set(a[eid]) | set(b[eid])
                        if a[eid].get(k) != b[eid].get(k))
        changed.append({"id": eid, "changed_fields_named": fields,
                        "hash_a": _hash(a[eid])[:16],
                        "hash_b": _hash(b[eid])[:16]})
    return {"added_named": added, "removed_named": removed,
            "changed_named": changed,
            "unchanged_count": len(set(a) & set(b)) - len(changed),
            "total_a": len(a), "total_b": len(b),
            "limits": "diff de dados declarados; impacto geométrico/"
                      "normativo não julgado — veredito do profissional"}
