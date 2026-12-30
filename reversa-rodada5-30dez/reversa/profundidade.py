"""Aprofundamento continuação 2 (30/12/2026) — clean-room, conceitos
públicos clássicos, implementação própria, só stdlib.

1. Laminado ABD completo (A/B/D) + índices de falha com resistências
   DECLARADAS (máxima tensão e Tsai-Hill de livro-texto).
2. IFC geométrico: sólido extrudado (perfil retangular ou poligonal),
   placement, representação e relação de propriedades, com leitor e
   conferência de referências pendentes. DWG/B-rep exato = lacuna.
3. Nesting irregular: polígonos simples (côncavos inclusive), rotação
   em múltiplos de 90°, folga entre peças, várias chapas.
4. SubD: curvatura gaussiana discreta (déficit angular), convergência
   por nível e OBJ ida-e-volta.

Ferramenta de cálculo: veredito é do RT/fabricante/autoridade.
"""
import math, re
from . import forma

# ---------------------------------------------------------------- laminado
def _qbar(angle_deg, e1, e2, g12, nu12):
    nu21 = nu12 * e2 / e1
    den = 1 - nu12 * nu21
    q11, q22, q12, q66 = e1/den, e2/den, nu12*e2/den, g12
    t = math.radians(angle_deg); m, n = math.cos(t), math.sin(t)
    m2, n2 = m*m, n*n
    return [
        [q11*m2*m2 + 2*(q12+2*q66)*m2*n2 + q22*n2*n2,
         (q11+q22-4*q66)*m2*n2 + q12*(m2*m2+n2*n2),
         (q11-q12-2*q66)*m2*m*n - (q22-q12-2*q66)*m*n2*n],
        [(q11+q22-4*q66)*m2*n2 + q12*(m2*m2+n2*n2),
         q11*n2*n2 + 2*(q12+2*q66)*m2*n2 + q22*m2*m2,
         (q11-q12-2*q66)*m*n2*n - (q22-q12-2*q66)*m2*m*n],
        [(q11-q12-2*q66)*m2*m*n - (q22-q12-2*q66)*m*n2*n,
         (q11-q12-2*q66)*m*n2*n - (q22-q12-2*q66)*m2*m*n,
         (q11+q22-2*q12-2*q66)*m2*n2 + q66*(m2*m2+n2*n2)],
    ]

def _solve(mat, vec):
    """Eliminação de Gauss com pivotamento parcial (matriz pequena)."""
    n = len(vec)
    a = [row[:] + [vec[i]] for i, row in enumerate(mat)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(a[r][col]))
        if abs(a[piv][col]) < 1e-18:
            raise ValueError("matriz singular (laminado degenerado)")
        a[col], a[piv] = a[piv], a[col]
        for r in range(n):
            if r != col:
                f = a[r][col] / a[col][col]
                for c in range(col, n + 1):
                    a[r][c] -= f * a[col][c]
    return [a[i][n] / a[i][i] for i in range(n)]

def _invert3(mat):
    cols = [_solve(mat, [1.0 if i == j else 0.0 for i in range(3)])
            for j in range(3)]
    return [[cols[j][i] for j in range(3)] for i in range(3)]

def laminate_abd_full(plies, e1_pa, e2_pa, g12_pa, nu12):
    """Matrizes A (N/m), B (N), D (N·m) da teoria clássica de laminados.
    Empilhamento simétrico => B ≈ 0 (acoplamento membrana-flexão nulo).
    Propriedades declaradas; resistência/dano = RT/fabricante."""
    if not plies:
        raise ValueError("laminado sem camadas")
    h = sum(p["thickness_mm"] for p in plies) / 1000.0
    A = [[0.0]*3 for _ in range(3)]; B = [[0.0]*3 for _ in range(3)]
    D = [[0.0]*3 for _ in range(3)]
    z = -h / 2.0
    for p in plies:
        qb = _qbar(p["angle_deg"], e1_pa, e2_pa, g12_pa, nu12)
        z1 = z + p["thickness_mm"] / 1000.0
        for i in range(3):
            for j in range(3):
                A[i][j] += qb[i][j] * (z1 - z)
                B[i][j] += 0.5 * qb[i][j] * (z1*z1 - z*z)
                D[i][j] += (qb[i][j] / 3.0) * (z1**3 - z**3)
        z = z1
    a_inv = _invert3(A)
    b_norm = max(abs(v) for row in B for v in row)
    a_norm = max(abs(v) for row in A for v in row)
    return {
        "thickness_m": h,
        "A_N_per_m": A, "B_N": B, "D_N_m": D,
        "coupling_B_relative": b_norm / (a_norm * h) if a_norm else 0.0,
        "effective": {
            "Ex_pa": 1.0 / (h * a_inv[0][0]),
            "Ey_pa": 1.0 / (h * a_inv[1][1]),
            "Gxy_pa": 1.0 / (h * a_inv[2][2]),
            "nu_xy": -a_inv[0][1] / a_inv[0][0],
        },
        "note": "ABD clássico; falha/dano/delaminação = RT/fabricante",
    }

def laminate_failure(plies, e1_pa, e2_pa, g12_pa, nu12, loads, strengths):
    """Índices de falha por camada sob N (N/m) e M (N·m/m) declarados.
    loads: {Nx,Ny,Nxy,Mx,My,Mxy}; strengths (Pa, declaradas):
    {xt,xc,yt,yc,s}. Sem resistência declarada, recusa."""
    for k in ("xt", "xc", "yt", "yc", "s"):
        if not strengths or not strengths.get(k):
            raise ValueError(f"resistência declarada ausente: {k}")
    abd = laminate_abd_full(plies, e1_pa, e2_pa, g12_pa, nu12)
    mat = [abd["A_N_per_m"][i] + abd["B_N"][i] for i in range(3)] + \
          [abd["B_N"][i] + abd["D_N_m"][i] for i in range(3)]
    vec = [loads.get(k, 0.0) for k in ("Nx", "Ny", "Nxy", "Mx", "My", "Mxy")]
    sol = _solve(mat, vec)
    eps0, kappa = sol[:3], sol[3:]
    h = abd["thickness_m"]; z = -h / 2.0; rows = []
    for idx, p in enumerate(plies):
        th = p["thickness_mm"] / 1000.0
        zmid = z + th / 2.0; z += th
        eps = [eps0[i] + zmid * kappa[i] for i in range(3)]
        qb = _qbar(p["angle_deg"], e1_pa, e2_pa, g12_pa, nu12)
        sx, sy, txy = (sum(qb[i][j] * eps[j] for j in range(3)) for i in range(3))
        t = math.radians(p["angle_deg"]); m, n = math.cos(t), math.sin(t)
        s1 = m*m*sx + n*n*sy + 2*m*n*txy
        s2 = n*n*sx + m*m*sy - 2*m*n*txy
        t12 = -m*n*sx + m*n*sy + (m*m - n*n)*txy
        X = strengths["xt"] if s1 >= 0 else strengths["xc"]
        Y = strengths["yt"] if s2 >= 0 else strengths["yc"]
        tsai = (s1/X)**2 - s1*s2/(X*X) + (s2/Y)**2 + (t12/strengths["s"])**2
        max_stress = max(abs(s1)/X, abs(s2)/Y, abs(t12)/strengths["s"])
        rows.append({"ply": idx, "angle_deg": p["angle_deg"],
                     "sigma1_pa": s1, "sigma2_pa": s2, "tau12_pa": t12,
                     "tsai_hill_index": tsai,
                     "reserve_factor": 1.0/math.sqrt(tsai) if tsai > 0 else None,
                     "max_stress_index": max_stress})
    worst = max(rows, key=lambda r: r["tsai_hill_index"])
    return {"plies": rows, "worst_ply": worst["ply"],
            "worst_tsai_hill": worst["tsai_hill_index"],
            "min_reserve_factor": worst["reserve_factor"],
            "midplane_strain": eps0, "curvature_per_m": kappa,
            "note": "índice com resistências declaradas; aprovação = RT/fabricante"}

# ---------------------------------------------------------------- IFC geom.
def _esc(s):
    return str(s).replace("'", "''")

def _num(v):
    return repr(round(float(v), 9))

def write_ifc_geometric(project_name, elements):
    """IFC4 STEP com geometria extrudada por elemento.

    elements: [{id,type,discipline?,props?, bbox:[x0,y0,z0,x1,y1,z1]}]
    ou {id,type,footprint:[[x,y],...],z:[z0,z1],props?}.
    Cadeia: ponto/eixos -> placement local; perfil (retângulo ou
    poligonal fechado) -> sólido extrudado -> representação -> forma do
    produto -> elemento; propriedades ligadas por relação.
    Subconjunto honesto: extrusão prismática, não B-rep livre."""
    rows = ["ISO-10303-21;", "HEADER;",
            "FILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');",
            f"FILE_NAME('{_esc(project_name)}.ifc','2026-12-30',('Reversa'),(''),'','','');",
            "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
    n = 0
    def add(body):
        nonlocal n
        n += 1
        rows.append(f"#{n}={body};")
        return n
    def guid(k):
        return f"0rev{k:018d}"  # 22 caracteres, determinístico
    proj = add(f"IFCPROJECT('{guid(1)}',$,'{_esc(project_name)}',$,$,$,$,$,$)")
    unit_len = add("IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.)")
    unit_assign = add(f"IFCUNITASSIGNMENT((#{unit_len}))")
    # contexto geométrico mínimo
    origin = add("IFCCARTESIANPOINT((0.,0.,0.))")
    axis_z = add("IFCDIRECTION((0.,0.,1.))")
    axis_x = add("IFCDIRECTION((1.,0.,0.))")
    world = add(f"IFCAXIS2PLACEMENT3D(#{origin},#{axis_z},#{axis_x})")
    context = add(f"IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.0E-5,#{world},"
                  f"#{add('IFCDIRECTION((0.,1.,0.))')})")
    for e in elements:
        if e.get("bbox"):
            x0, y0, z0, x1, y1, z1 = [float(v) for v in e["bbox"]]
            if x1 <= x0 or y1 <= y0 or z1 <= z0:
                raise ValueError(f"bbox inválida em {e.get('id')}")
            cx, cy, w, d, depth, base_z = (x0+x1)/2, (y0+y1)/2, x1-x0, y1-y0, z1-z0, z0
            profile_pts = None
        elif e.get("footprint") and e.get("z"):
            pts = [(float(x), float(y)) for x, y in e["footprint"]]
            if len(pts) < 3:
                raise ValueError(f"footprint com menos de 3 pontos em {e.get('id')}")
            z0, z1 = [float(v) for v in e["z"]]
            if z1 <= z0:
                raise ValueError(f"faixa z inválida em {e.get('id')}")
            cx = sum(p[0] for p in pts)/len(pts); cy = sum(p[1] for p in pts)/len(pts)
            profile_pts = [(x-cx, y-cy) for x, y in pts]
            depth, base_z = z1-z0, z0
        else:
            raise ValueError(f"elemento sem bbox nem footprint+z: {e.get('id')}")
        loc = add(f"IFCCARTESIANPOINT(({_num(cx)},{_num(cy)},{_num(base_z)}))")
        placement_axes = add(f"IFCAXIS2PLACEMENT3D(#{loc},$,$)")
        local = add(f"IFCLOCALPLACEMENT($,#{placement_axes})")
        if profile_pts is None:
            prof_loc = add("IFCCARTESIANPOINT((0.,0.))")
            prof_axes = add(f"IFCAXIS2PLACEMENT2D(#{prof_loc},$)")
            profile = add(f"IFCRECTANGLEPROFILEDEF(.AREA.,$,#{prof_axes},"
                          f"{_num(w)},{_num(d)})")
        else:
            point_ids = [add(f"IFCCARTESIANPOINT(({_num(x)},{_num(y)}))")
                         for x, y in profile_pts + [profile_pts[0]]]
            polyline = add("IFCPOLYLINE((" + ",".join(f"#{i}" for i in point_ids) + "))")
            profile = add(f"IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,#{polyline})")
        solid_loc = add("IFCCARTESIANPOINT((0.,0.,0.))")
        solid_axes = add(f"IFCAXIS2PLACEMENT3D(#{solid_loc},$,$)")
        extrude_dir = add("IFCDIRECTION((0.,0.,1.))")
        solid = add(f"IFCEXTRUDEDAREASOLID(#{profile},#{solid_axes},"
                    f"#{extrude_dir},{_num(depth)})")
        rep = add(f"IFCSHAPEREPRESENTATION(#{context},'Body','SweptSolid',(#{solid}))")
        shape = add(f"IFCPRODUCTDEFINITIONSHAPE($,$,(#{rep}))")
        elem = add(f"IFCBUILDINGELEMENTPROXY('{guid(n+1)}',$,'{_esc(e['id'])}',"
                   f"'{_esc(e.get('type','generico'))}',$ ,#{local},#{shape},$,$)"
                   .replace("$ ,", "$,"))
        props = e.get("props") or {}
        if props:
            prop_ids = []
            for key in sorted(props):
                prop_ids.append(add(
                    f"IFCPROPERTYSINGLEVALUE('{_esc(key)}',$,"
                    f"IFCLABEL('{_esc(props[key])}'),$)"))
            pset = add(f"IFCPROPERTYSET('{guid(n+1)}',$,'Pset_{_esc(e['id'])}',$,"
                       "(" + ",".join(f"#{i}" for i in prop_ids) + "))")
            add(f"IFCRELDEFINESBYPROPERTIES('{guid(n+1)}',$,$,$,(#{elem}),#{pset})")
    rows += ["ENDSEC;", "END-ISO-10303-21;"]
    return "\n".join(rows) + "\n"

def read_ifc_geometric(text):
    """Leitor do subconjunto geométrico: contagens, profundidades de
    extrusão, dimensões de perfil retangular e referências pendentes."""
    defined = set()
    for line in text.splitlines():
        m = re.match(r"#(\d+)=", line)
        if m:
            defined.add(int(m.group(1)))
    refs = set()
    for line in text.splitlines():
        if re.match(r"#\d+=", line):
            refs.update(int(r) for r in re.findall(r"#(\d+)", line.split("=", 1)[1]))
    depths = [float(v) for v in re.findall(
        r"IFCEXTRUDEDAREASOLID\(#\d+,#\d+,#\d+,([0-9.eE+-]+)\)", text)]
    rects = [(float(a), float(b)) for a, b in re.findall(
        r"IFCRECTANGLEPROFILEDEF\(\.AREA\.,\$,#\d+,([0-9.eE+-]+),([0-9.eE+-]+)\)",
        text)]
    return {
        "entities": len(defined),
        "extruded_solids": text.count("IFCEXTRUDEDAREASOLID"),
        "rectangle_profiles": text.count("IFCRECTANGLEPROFILEDEF"),
        "polygon_profiles": text.count("IFCARBITRARYCLOSEDPROFILEDEF"),
        "local_placements": text.count("IFCLOCALPLACEMENT"),
        "property_relations": text.count("IFCRELDEFINESBYPROPERTIES"),
        "extrusion_depths_m": depths,
        "rectangle_dims_m": rects,
        "dangling_refs": sorted(refs - defined),
        "note": "extrusão prismática; B-rep livre/material completo = lacuna",
    }

# ---------------------------------------------------------------- nesting
def _poly_area(poly):
    return abs(sum(poly[i][0]*poly[(i+1) % len(poly)][1]
                   - poly[(i+1) % len(poly)][0]*poly[i][1]
                   for i in range(len(poly)))) / 2.0

def _seg_intersect(p1, p2, p3, p4):
    def orient(a, b, c):
        v = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
        return 0 if abs(v) < 1e-12 else (1 if v > 0 else -1)
    def on(a, b, c):  # b sobre ac (colinear)
        return min(a[0], c[0])-1e-9 <= b[0] <= max(a[0], c[0])+1e-9 and \
               min(a[1], c[1])-1e-9 <= b[1] <= max(a[1], c[1])+1e-9
    o1, o2, o3, o4 = orient(p1, p2, p3), orient(p1, p2, p4), \
                     orient(p3, p4, p1), orient(p3, p4, p2)
    if o1 != o2 and o3 != o4:
        return True
    return (o1 == 0 and on(p1, p3, p2)) or (o2 == 0 and on(p1, p4, p2)) or \
           (o3 == 0 and on(p3, p1, p4)) or (o4 == 0 and on(p3, p2, p4))

def _point_in_poly(pt, poly):
    x, y = pt; inside = False
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i+1) % len(poly)]
        if (y1 > y) != (y2 > y):
            if x < (x2-x1)*(y-y1)/(y2-y1) + x1:
                inside = not inside
    return inside

def _pt_seg_dist(p, a, b):
    vx, vy = b[0]-a[0], b[1]-a[1]
    t = 0.0 if vx == vy == 0 else max(0.0, min(1.0,
        ((p[0]-a[0])*vx + (p[1]-a[1])*vy) / (vx*vx + vy*vy)))
    return math.hypot(p[0]-(a[0]+t*vx), p[1]-(a[1]+t*vy))

def _strictly_in(pt, poly):
    return _point_in_poly(pt, poly) and all(
        _pt_seg_dist(pt, poly[i], poly[(i+1) % len(poly)]) > 1e-9
        for i in range(len(poly)))

def _polys_collide(a, b, spacing):
    # encostar é permitido com spacing=0; colide só sobreposição de interior
    def orient(p, q, r):
        v = (q[0]-p[0])*(r[1]-p[1]) - (q[1]-p[1])*(r[0]-p[0])
        return 0 if abs(v) < 1e-12 else (1 if v > 0 else -1)
    for i in range(len(a)):
        for j in range(len(b)):
            p1, p2 = a[i], a[(i+1) % len(a)]
            p3, p4 = b[j], b[(j+1) % len(b)]
            if orient(p1, p2, p3) * orient(p1, p2, p4) < 0 and \
                    orient(p3, p4, p1) * orient(p3, p4, p2) < 0:
                return True
    ca = (sum(p[0] for p in a)/len(a), sum(p[1] for p in a)/len(a))
    cb = (sum(p[0] for p in b)/len(b), sum(p[1] for p in b)/len(b))
    if any(_strictly_in(p, b) for p in a) or any(_strictly_in(p, a) for p in b) \
            or _strictly_in(ca, b) or _strictly_in(cb, a):
        return True
    if spacing > 0:
        for p in a:
            for j in range(len(b)):
                if _pt_seg_dist(p, b[j], b[(j+1) % len(b)]) < spacing - 1e-9:
                    return True
        for p in b:
            for i in range(len(a)):
                if _pt_seg_dist(p, a[i], a[(i+1) % len(a)]) < spacing - 1e-9:
                    return True
    return False

def _rotate(poly, deg):
    pts = poly
    for _ in range((deg // 90) % 4):
        pts = [(-y, x) for x, y in pts]
    minx = min(p[0] for p in pts); miny = min(p[1] for p in pts)
    return [(x-minx, y-miny) for x, y in pts]

def nesting_irregular(parts, sheet_w, sheet_d, spacing=0.0, allow_rotate=True):
    """Nesting de polígonos simples (côncavos ok) por bottom-left com
    candidatos derivados dos vértices já colocados — peça em L aceita
    outra no entalhe. parts: [{name,polygon:[[x,y]..],qty?}].
    Heurística declarada; ótimo global/ângulo livre = lacuna."""
    queue = []
    for part in parts:
        poly = [(float(x), float(y)) for x, y in part["polygon"]]
        if len(poly) < 3 or _poly_area(poly) <= 0:
            raise ValueError(f"polígono inválido: {part.get('name')}")
        minx = min(p[0] for p in poly); miny = min(p[1] for p in poly)
        poly = [(x-minx, y-miny) for x, y in poly]
        for k in range(int(part.get("qty", 1))):
            queue.append({"name": part["name"] if part.get("qty", 1) == 1
                          else f"{part['name']}#{k+1}", "polygon": poly})
    queue.sort(key=lambda p: -_poly_area(p["polygon"]))
    rotations = (0, 90, 180, 270) if allow_rotate else (0,)
    sheets = [[]]  # cada folha: [{name,polygon,colocado}]
    for part in queue:
        placed = False
        for sheet in sheets:
            best = None
            for deg in rotations:
                shape = _rotate(part["polygon"], deg)
                w = max(p[0] for p in shape); d = max(p[1] for p in shape)
                if w > sheet_w + 1e-9 or d > sheet_d + 1e-9:
                    continue
                xs = {0.0}; ys = {0.0}
                for other in sheet:
                    for vx, vy in other["polygon"]:
                        xs.update((vx, vx + spacing, vx - w - spacing))
                        ys.update((vy, vy + spacing, vy - d - spacing))
                    xs.add(max(p[0] for p in other["polygon"]) + spacing)
                    ys.add(max(p[1] for p in other["polygon"]) + spacing)
                for y in sorted(ys):
                    for x in sorted(xs):
                        if x < -1e-9 or y < -1e-9 or x+w > sheet_w+1e-9 \
                                or y+d > sheet_d+1e-9:
                            continue
                        cand = [(px+x, py+y) for px, py in shape]
                        if any(_polys_collide(cand, o["polygon"], spacing)
                               for o in sheet):
                            continue
                        key = (round(y, 9), round(x, 9), deg)
                        if best is None or key < best[0]:
                            best = (key, cand, deg)
            if best is not None:
                sheet.append({"name": part["name"], "rotation_deg": best[2],
                              "polygon": [[round(x, 6), round(y, 6)]
                                          for x, y in best[1]]})
                placed = True
                break
        if not placed:
            # tenta folha nova; se nem vazia cabe, erro nomeado
            shape = None
            for deg in rotations:
                cand = _rotate(part["polygon"], deg)
                if max(p[0] for p in cand) <= sheet_w+1e-9 and \
                        max(p[1] for p in cand) <= sheet_d+1e-9:
                    shape = (cand, deg); break
            if shape is None:
                raise ValueError(f"peça maior que a chapa: {part['name']}")
            sheets.append([{"name": part["name"], "rotation_deg": shape[1],
                            "polygon": [[round(x, 6), round(y, 6)]
                                        for x, y in shape[0]]}])
    used = sum(_poly_area([(float(x), float(y)) for x, y in p["polygon"]])
               for sheet in sheets for p in sheet)
    return {"sheets": len(sheets), "placements": sheets,
            "utilization": round(used / (len(sheets)*sheet_w*sheet_d), 4),
            "spacing_m": spacing,
            "method": "bottom-left poligonal, rotação 90°; ótimo/ângulo livre = lacuna"}

# ---------------------------------------------------------------- SubD
def curvature_report(vertices, faces):
    """Curvatura gaussiana discreta por vértice (déficit angular / área
    mista aproximada). Diagnóstico de forma; Classe-A = critério/RT."""
    deficit = [2*math.pi]*len(vertices)
    area = [0.0]*len(vertices)
    for f in faces:
        for tri in ((f[0], f[1], f[2]), (f[0], f[2], f[3])):
            pts = [vertices[i] for i in tri]
            u = [pts[1][k]-pts[0][k] for k in range(3)]
            v = [pts[2][k]-pts[0][k] for k in range(3)]
            cx = u[1]*v[2]-u[2]*v[1]; cy = u[2]*v[0]-u[0]*v[2]
            cz = u[0]*v[1]-u[1]*v[0]
            tri_area = 0.5*math.sqrt(cx*cx+cy*cy+cz*cz)
            for idx, vi in enumerate(tri):
                a = pts[idx]; b = pts[(idx+1) % 3]; c = pts[(idx+2) % 3]
                v1 = [b[k]-a[k] for k in range(3)]
                v2 = [c[k]-a[k] for k in range(3)]
                n1 = math.sqrt(sum(t*t for t in v1)) or 1.0
                n2 = math.sqrt(sum(t*t for t in v2)) or 1.0
                cosang = max(-1.0, min(1.0,
                    sum(v1[k]*v2[k] for k in range(3))/(n1*n2)))
                deficit[vi] -= math.acos(cosang)
                area[vi] += tri_area/3.0
    gauss = [deficit[i]/area[i] if area[i] > 0 else 0.0
             for i in range(len(vertices))]
    return {"vertices": len(vertices),
            "gaussian_min": min(gauss), "gaussian_max": max(gauss),
            "gaussian_mean_abs": sum(abs(g) for g in gauss)/len(gauss),
            "total_deficit_rad": sum(deficit),
            "note": "déficit angular discreto; superfície-limite exata = lacuna"}

def subd_convergence(vertices, faces, max_level=3):
    """Estatísticas por nível de subdivisão + variação de área (proxy de
    convergência p/ a superfície-limite)."""
    rows = []
    v, f = [tuple(p) for p in vertices], [tuple(x) for x in faces]
    prev_area = None
    for level in range(max_level + 1):
        stats = forma.mesh_stats(v, f)
        rows.append({"level": level, "vertices": stats["vertices"],
                     "faces": stats["faces"], "area_m2": stats["area_m2"],
                     "area_delta_pct": None if prev_area is None else
                     round(100*(stats["area_m2"]-prev_area)/prev_area, 4)})
        prev_area = stats["area_m2"]
        if level < max_level:
            v, f = forma.catmull_clark_step(v, f)
    return {"levels": rows,
            "note": "convergência observada; limite analítico = lacuna"}

def write_obj(vertices, faces, name="reversa"):
    lines = [f"o {name}"]
    lines += [f"v {x} {y} {z}" for x, y, z in vertices]
    lines += ["f " + " ".join(str(i+1) for i in f) for f in faces]
    return "\n".join(lines) + "\n"

def read_obj(text):
    vertices, faces = [], []
    for line in text.splitlines():
        parts = line.split()
        if not parts:
            continue
        if parts[0] == "v":
            vertices.append(tuple(float(v) for v in parts[1:4]))
        elif parts[0] == "f":
            faces.append(tuple(int(p.split("/")[0])-1 for p in parts[1:]))
    return vertices, faces
