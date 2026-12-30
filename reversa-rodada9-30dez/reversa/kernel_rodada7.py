"""Rodada 7 (30/12/2026) — aprofundamento clean-room original.

Só conceitos públicos clássicos (topologia de casca do IFC4, fórmula de
Euler V−E+F=2−2g, volume por divergência, área de retalho cilíndrico/
esférico por integração em coordenadas paramétricas, triangulação por
corte de orelhas — ear clipping — de polígono simples, inclusão-exclusão
de booleanas), implementação própria, só stdlib, reusando o clipping
convexo exato da rodada 6. Sem código/asset/UI de terceiros.

O que entra (fecha lacunas nomeadas da rodada 6):
- Casca fechada de faces planares IFC4 costurada: IfcAdvancedBrep +
  IfcClosedShell de IfcAdvancedFace/IfcPlane, vértices e arestas
  COMPARTILHADOS entre faces vizinhas (costura), validação antes de
  escrever e na releitura: cada aresta com exatamente 2 usos em
  sentidos opostos (manifold orientada), faces planares simples,
  casca conexa, Euler V−E+F e gênero g=(2−χ)/2, volume assinado > 0
  (normais para fora) por divergência.
- Superfície curva aparada IFC4: retalho retangular em parâmetros
  (θ,z) de IfcCylindricalSurface e (θ,φ) de IfcSphericalSurface, bound
  de 4 arestas reais (arcos IfcTrimmedCurve/IfcCircle + geratrizes
  IfcLine no cilindro; arcos de latitude/meridiano na esfera), área
  EXATA fechada (R·Δθ·Δz; R²·Δθ·(sinφ1−sinφ0)) recomputada na
  releitura, com extremidades das arestas conferidas sobre a
  superfície. Recusas nomeadas: volta completa (costura/seam fora),
  polo esférico incluído (bound degenerado fora).
- Booleana não convexa exata via decomposição declarada: prisma reto
  sobre polígono simples não convexo (sem furos) triangulado por ear
  clipping em prismas triangulares convexos de interiores disjuntos;
  interseção/união/diferenças com um convexo (caixa/OBB girada/
  poliedro convexo) por soma exata das interseções convexas da
  rodada 6 + inclusão-exclusão, centroides por momentos.

O que NÃO entra (lacuna nomeada): B-rep aparado geral (bound arbitrário
sobre superfície curva, furo em retalho curvo, costura de volta
completa, superfície B-spline aparada, tolerância de costura entre
superfícies distintas), auto-interseção de casca não detectada (só
manifold/Euler/planaridade), booleana entre dois não convexos gerais,
Classe-A, DWG binário, SfM completo, nesting ótimo em escala,
dano/delaminação de laminado, certificação buildingSMART, veredito
profissional (RT/fabricante/autoridade decide).
"""
import itertools, math, re
from . import kernel_rodada6 as _k6

def _sub(a, b): return tuple(a[i] - b[i] for i in range(3))
def _add(a, b): return tuple(a[i] + b[i] for i in range(3))
def _mul(a, s): return tuple(x * s for x in a)
def _dot(a, b): return sum(a[i] * b[i] for i in range(3))
def _cross(a, b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])
def _norm(a): return math.sqrt(_dot(a, a))
def _unit(a, nome="vetor"):
    n = _norm(a)
    if n == 0:
        raise ValueError(f"{nome} nulo não tem direção")
    return tuple(x / n for x in a)
def _pt(p, nome):
    p = tuple(float(x) for x in p)
    if len(p) != 3 or not all(math.isfinite(x) for x in p):
        raise ValueError(f"{nome}: ponto 3D finito")
    return p
def _num(v):
    return repr(round(float(v), 9))

# --------------------------------------- casca fechada planar (costura)
def _seg_intersect_inclusive_2d(p1, p2, p3, p4):
    def orient(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
    def on(a, b, c):  # b sobre ac (colinear já conferido)
        return min(a[0], c[0]) - 1e-12 <= b[0] <= max(a[0], c[0]) + 1e-12 \
            and min(a[1], c[1]) - 1e-12 <= b[1] <= max(a[1], c[1]) + 1e-12
    d1, d2 = orient(p3, p4, p1), orient(p3, p4, p2)
    d3, d4 = orient(p1, p2, p3), orient(p1, p2, p4)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)) \
            and d1 and d2 and d3 and d4:
        return True
    return (d1 == 0 and on(p3, p1, p4)) or (d2 == 0 and on(p3, p2, p4)) \
        or (d3 == 0 and on(p1, p3, p2)) or (d4 == 0 and on(p1, p4, p2))

def _polygon_simple_2d(pts, nome):
    n = len(pts)
    for i in range(n):
        if pts[i] == pts[(i + 1) % n]:
            raise ValueError(f"{nome}: vértice repetido consecutivo")
        for j in range(i + 1, n):
            if j == i + 1 or (i == 0 and j == n - 1):
                continue  # arestas vizinhas compartilham um vértice
            if _seg_intersect_inclusive_2d(
                    pts[i], pts[(i + 1) % n], pts[j], pts[(j + 1) % n]):
                raise ValueError(f"{nome}: polígono auto-intersectante/"
                                 "auto-tocante")

def validate_closed_shell(vertices, faces):
    """Valida casca fechada de faces planares: manifold orientada (cada
    aresta dirigida aparece 1× e a reversa 1×), faces planares simples,
    conexa, Euler/gênero, volume > 0. Devolve relatório; recusa nomeada
    em qualquer violação. Auto-interseção entre faces NÃO é detectada
    (lacuna declarada)."""
    verts = [_pt(v, "vertices") for v in vertices]
    if len(verts) < 4:
        raise ValueError("casca precisa de >= 4 vértices")
    keys = [tuple(round(x, 9) for x in v) for v in verts]
    if len(set(keys)) != len(keys):
        raise ValueError("vértices duplicados (costura exige vértice único)")
    if len(faces) < 4:
        raise ValueError("casca fechada precisa de >= 4 faces")
    idx_faces = []
    for fi, f in enumerate(faces):
        ring = [int(i) for i in f]
        if len(ring) < 3 or len(set(ring)) != len(ring):
            raise ValueError(f"faces[{fi}]: >= 3 vértices distintos")
        if any(not (0 <= i < len(verts)) for i in ring):
            raise ValueError(f"faces[{fi}]: índice fora dos vértices")
        idx_faces.append(ring)
    used = {i for ring in idx_faces for i in ring}
    if used != set(range(len(verts))):
        raise ValueError("vértice não usado por nenhuma face")
    directed = {}
    for ring in idx_faces:
        for i in range(len(ring)):
            e = (ring[i], ring[(i + 1) % len(ring)])
            directed[e] = directed.get(e, 0) + 1
    for (a, b), count in directed.items():
        if count != 1 or directed.get((b, a), 0) != 1:
            raise ValueError(
                f"aresta {a}->{b}: {count} uso(s), reversa "
                f"{directed.get((b, a), 0)} — casca aberta, não manifold "
                "ou face virada (costura exige par oposto único)")
    edge_count = len(directed) // 2
    # conexidade por adjacência de faces via aresta compartilhada
    edge_faces = {}
    for fi, ring in enumerate(idx_faces):
        for i in range(len(ring)):
            key = frozenset((ring[i], ring[(i + 1) % len(ring)]))
            edge_faces.setdefault(key, []).append(fi)
    adjacency = {fi: set() for fi in range(len(idx_faces))}
    for fis in edge_faces.values():
        adjacency[fis[0]].add(fis[1]); adjacency[fis[1]].add(fis[0])
    seen, stack = {0}, [0]
    while stack:
        for nb in adjacency[stack.pop()]:
            if nb not in seen:
                seen.add(nb); stack.append(nb)
    if len(seen) != len(idx_faces):
        raise ValueError("casca desconexa (mais de uma componente); "
                         "uma IfcClosedShell por componente")
    scale = max(_norm(v) for v in verts) or 1.0
    face_pts, areas = [], []
    for fi, ring in enumerate(idx_faces):
        pts = [verts[i] for i in ring]
        normal = _k6._newell(pts)
        if _norm(normal) <= 1e-12 * scale * scale:
            raise ValueError(f"faces[{fi}]: área nula/degenerada")
        n = _unit(normal)
        d = _dot(n, pts[0])
        if any(abs(_dot(n, p) - d) > 1e-7 * scale for p in pts):
            raise ValueError(f"faces[{fi}]: não planar "
                             "(ponto fora do plano da face)")
        drop = max(range(3), key=lambda i: abs(n[i]))
        axes = [i for i in range(3) if i != drop]
        _polygon_simple_2d([(p[axes[0]], p[axes[1]]) for p in pts],
                           f"faces[{fi}]")
        face_pts.append(pts)
        areas.append(_norm(normal) / 2.0)
    vol, centroid, area = _k6.polyhedron_volume_centroid(face_pts)
    if vol <= 0:
        raise ValueError("volume assinado <= 0: normais para dentro "
                         "(inverta a ordem de todas as faces)")
    chi = len(verts) - edge_count + len(idx_faces)
    if chi > 2 or (2 - chi) % 2:
        raise ValueError(f"característica de Euler χ={chi} incompatível "
                         "com casca orientável conexa (χ=2−2g)")
    return {"vertex_count": len(verts), "edge_count": edge_count,
            "face_count": len(idx_faces), "euler_characteristic": chi,
            "genus": (2 - chi) // 2, "volume_m3": vol,
            "centroid_m": centroid, "surface_area_m2": area,
            "face_areas_m2": areas, "closed_manifold_oriented": True,
            "connected": True,
            "note": "manifold/Euler/planaridade provados; auto-"
                    "interseção entre faces não detectada (lacuna)"}

class _StepWriter:
    def __init__(self, project_name, description):
        self.lines = ["ISO-10303-21;", "HEADER;",
            f"FILE_DESCRIPTION(('{description}'),'2;1');",
            f"FILE_NAME('{str(project_name).replace(chr(39), chr(39)*2)}',"
            "'2026-12-30T00:00:00',('reversa'),(''),'', '', '');",
            "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
        self._next = itertools.count(1)
    def emit(self, text):
        i = next(self._next); self.lines.append(f"#{i}={text};"); return i
    def cartesian(self, p):
        return self.emit("IFCCARTESIANPOINT((%s))"
                         % ",".join(_num(x) for x in p))
    def direction(self, v):
        return self.emit("IFCDIRECTION((%s))"
                         % ",".join(_num(x) for x in v))
    def placement(self, org, z, x):
        return self.emit(f"IFCAXIS2PLACEMENT3D(#{self.cartesian(org)},"
                         f"#{self.direction(z)},#{self.direction(x)})")
    def text(self):
        return "\n".join(self.lines + ["ENDSEC;", "END-ISO-10303-21;"]) + "\n"

def write_ifc_closed_shell(project_name, vertices, faces):
    """STEP IFC4: IfcAdvancedBrep(IfcClosedShell(IfcAdvancedFace...))
    com vértices/arestas compartilhados na costura — cada aresta é UMA
    IfcEdgeCurve usada pelas duas faces vizinhas em sentidos opostos.
    Valida a casca antes de escrever. Subconjunto declarado: faces
    planares sem furos, sem tolerância de costura, sem certificação."""
    report = validate_closed_shell(vertices, faces)
    verts = [_pt(v, "vertices") for v in vertices]
    w = _StepWriter(project_name,
                    "reversa rodada7: casca fechada planar IFC4 costurada, "
                    "subconjunto declarado, nao certificado")
    vertex_ids = [w.emit(f"IFCVERTEXPOINT(#{w.cartesian(v)})")
                  for v in verts]
    edge_ids = {}  # (min,max) -> id, geometria orientada min->max
    def edge_id(a, b):
        key = (min(a, b), max(a, b))
        if key not in edge_ids:
            pa, pb = verts[key[0]], verts[key[1]]
            seg = _sub(pb, pa); length = _norm(seg)
            vec = w.emit(f"IFCVECTOR(#{w.direction(_mul(seg, 1/length))},"
                         f"{_num(length)})")
            line = w.emit(f"IFCLINE(#{w.cartesian(pa)},#{vec})")
            edge_ids[key] = w.emit(
                f"IFCEDGECURVE(#{vertex_ids[key[0]]},"
                f"#{vertex_ids[key[1]]},#{line},.T.)")
        return edge_ids[key]
    face_ids = []
    for ring in faces:
        ring = [int(i) for i in ring]
        pts = [verts[i] for i in ring]
        normal = _unit(_k6._newell(pts))
        ref = _unit(_sub(pts[1], pts[0]))
        plane = w.emit(f"IFCPLANE(#{w.placement(pts[0], normal, ref)})")
        oriented = []
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            sense = ".T." if a < b else ".F."
            oriented.append(w.emit(
                f"IFCORIENTEDEDGE(*,*,#{edge_id(a, b)},{sense})"))
        loop = w.emit("IFCEDGELOOP((%s))"
                      % ",".join(f"#{o}" for o in oriented))
        bound = w.emit(f"IFCFACEOUTERBOUND(#{loop},.T.)")
        face_ids.append(w.emit(f"IFCADVANCEDFACE((#{bound}),#{plane},.T.)"))
    shell = w.emit("IFCCLOSEDSHELL((%s))"
                   % ",".join(f"#{i}" for i in face_ids))
    w.emit(f"IFCADVANCEDBREP(#{shell})")
    return w.text(), report

def _parse_entities(text):
    entities, refs = {}, set()
    for raw in text.splitlines():
        m = _k6._ENTITY_RE.match(raw.strip())
        if not m:
            continue
        eid = int(m.group(1))
        if eid in entities:
            raise ValueError(f"entidade duplicada #{eid}")
        entities[eid] = (m.group(2),
                         _k6._parse_step_args("(" + m.group(3) + ")"))
        refs.update(int(x) for x in re.findall(r"#(\d+)", m.group(3)))
    return entities, refs

def _deref(entities, value):
    if isinstance(value, tuple) and value[0] == "ref":
        if value[1] not in entities:
            raise ValueError(f"referência pendente #{value[1]}")
        return value[1], entities[value[1]]
    raise ValueError("esperava referência STEP")

def _point_of(entities, vertex_ref):
    _id, (etype, args) = _deref(entities, vertex_ref)
    if etype != "IFCVERTEXPOINT":
        raise ValueError(f"esperava IFCVERTEXPOINT, veio {etype}")
    _id, (ptype, pargs) = _deref(entities, args[0])
    if ptype != "IFCCARTESIANPOINT":
        raise ValueError(f"esperava IFCCARTESIANPOINT, veio {ptype}")
    return tuple(pargs[0])

def _placement_of(entities, ref):
    _id, (etype, args) = _deref(entities, ref)
    if etype != "IFCAXIS2PLACEMENT3D":
        raise ValueError(f"esperava IFCAXIS2PLACEMENT3D, veio {etype}")
    _i, (_t, pargs) = _deref(entities, args[0])
    origin = tuple(pargs[0])
    def dir_of(value, default):
        if value is None:
            return default
        _i, (_t, dargs) = _deref(entities, value)
        return _unit(tuple(dargs[0]))
    return origin, dir_of(args[1], (0, 0, 1)), dir_of(args[2], (1, 0, 0))

def read_ifc_closed_shell(text):
    """Relê a casca acima e REVALIDA do zero a partir do STEP: costura
    (cada IfcEdgeCurve com 2 usos opostos), Euler/gênero, volume e área
    recomputados dos loops, refs pendentes."""
    entities, refs = _parse_entities(text)
    breps = [args for t, args in entities.values() if t == "IFCADVANCEDBREP"]
    if len(breps) != 1:
        raise ValueError(f"esperava 1 IFCADVANCEDBREP, veio {len(breps)}")
    _id, (stype, sargs) = _deref(entities, breps[0][0])
    if stype != "IFCCLOSEDSHELL":
        raise ValueError(f"esperava IFCCLOSEDSHELL, veio {stype}")
    edge_uses, vertex_keys, face_pts = {}, set(), []
    for face_ref in sargs[0]:
        _id, (ftype, fargs) = _deref(entities, face_ref)
        if ftype != "IFCADVANCEDFACE":
            raise ValueError(f"esperava IFCADVANCEDFACE, veio {ftype}")
        _id, (surf_type, _sa) = _deref(entities, fargs[1])
        if surf_type != "IFCPLANE":
            raise ValueError(f"face da casca sobre {surf_type}, não plano")
        if len(fargs[0]) != 1:
            raise ValueError("face da casca com furo: fora do subconjunto")
        _id, (btype, bargs) = _deref(entities, fargs[0][0])
        if btype != "IFCFACEOUTERBOUND":
            raise ValueError(f"bound inesperado {btype}")
        _id, (ltype, largs) = _deref(entities, bargs[0])
        if ltype != "IFCEDGELOOP":
            raise ValueError(f"esperava IFCEDGELOOP, veio {ltype}")
        ring = []
        for oriented_ref in largs[0]:
            _id, (otype, oargs) = _deref(entities, oriented_ref)
            if otype != "IFCORIENTEDEDGE":
                raise ValueError(f"esperava IFCORIENTEDEDGE, veio {otype}")
            edge_ref_id, (etype, eargs) = _deref(entities, oargs[2])
            if etype != "IFCEDGECURVE":
                raise ValueError(f"esperava IFCEDGECURVE, veio {etype}")
            start, end = _point_of(entities, eargs[0]), \
                _point_of(entities, eargs[1])
            sense = oargs[3]
            if sense not in (".T.", ".F."):
                raise ValueError("orientação de aresta não booleana")
            edge_uses.setdefault(edge_ref_id, []).append(sense)
            vertex_keys.add(tuple(round(x, 9) for x in start))
            vertex_keys.add(tuple(round(x, 9) for x in end))
            ring.append(start if sense == ".T." else end)
        face_pts.append(ring)
    bad = {e: u for e, u in edge_uses.items()
           if sorted(u) != [".F.", ".T."]}
    if bad:
        raise ValueError(f"costura quebrada: arestas sem par oposto {bad}")
    vol, centroid, area = _k6.polyhedron_volume_centroid(face_pts)
    chi = len(vertex_keys) - len(edge_uses) + len(face_pts)
    return {"entities": len(entities),
            "vertex_count": len(vertex_keys),
            "edge_count": len(edge_uses), "face_count": len(face_pts),
            "euler_characteristic": chi,
            "genus": (2 - chi) // 2 if chi <= 2 and not (2 - chi) % 2
                     else None,
            "volume_m3": vol, "centroid_m": centroid,
            "surface_area_m2": area,
            "seam_edge_uses_opposite": True,
            "dangling_refs": sorted(refs - set(entities)),
            "schema_ifc4": "FILE_SCHEMA(('IFC4'))" in text,
            "note": "casca planar fechada costurada revalidada do STEP; "
                    "face curva/furo na casca e certificação = lacuna"}

# --------------------------- superfície curva aparada (cilindro/esfera)
def _frame(spec, nome="patch"):
    origin = _pt(spec.get("origin", (0, 0, 0)), nome + ".origin")
    axis = _unit(_pt(spec.get("axis", (0, 0, 1)), nome + ".axis"),
                 nome + ".axis")
    ref = _unit(_pt(spec.get("ref_direction", (1, 0, 0)),
                    nome + ".ref_direction"), nome + ".ref_direction")
    if abs(_dot(axis, ref)) > 1e-9:
        raise ValueError("ref_direction deve ser perpendicular ao eixo")
    return origin, axis, ref, _cross(axis, ref)

def write_ifc_curved_patch(project_name, patch):
    """STEP IFC4 de UMA face curva aparada: retalho retangular em
    parâmetros de IfcCylindricalSurface (θ,z) ou IfcSphericalSurface
    (θ,φ), bound de 4 arestas sobre a superfície, área exata fechada.
    Recusa volta completa (seam) e polo esférico. Subconjunto
    declarado: sem furo no retalho, sem bound arbitrário, sem casca."""
    kind = patch.get("type")
    if kind not in ("cylinder", "sphere"):
        raise ValueError(f"type desconhecido {kind!r} (cylinder|sphere)")
    radius = float(patch["radius"])
    if radius <= 0:
        raise ValueError("radius > 0")
    origin, axis, ref, ydir = _frame(patch)
    t0, t1 = (math.radians(float(patch["theta0_deg"])),
              math.radians(float(patch["theta1_deg"])))
    if not 0 < t1 - t0 < 2 * math.pi:
        raise ValueError("0 < theta1-theta0 < 360° (volta completa exige "
                         "costura/seam: lacuna nomeada)")
    def radial(theta):
        return _add(_mul(ref, math.cos(theta)), _mul(ydir, math.sin(theta)))
    w = _StepWriter(project_name,
                    "reversa rodada7: superficie curva aparada IFC4, "
                    "subconjunto declarado, nao certificado")
    surf_name = "IFCCYLINDRICALSURFACE" if kind == "cylinder" \
        else "IFCSPHERICALSURFACE"
    surface = w.emit(f"{surf_name}(#{w.placement(origin, axis, ref)},"
                     f"{_num(radius)})")
    vertices = {}
    def vertex(point):
        key = tuple(round(x, 9) for x in point)
        if key not in vertices:
            vertices[key] = w.emit(f"IFCVERTEXPOINT(#{w.cartesian(point)})")
        return vertices[key]
    def arc(center, circle_radius, z_dir, x_dir, p_start, p_end,
            param0, param1, sense):
        circle = w.emit(f"IFCCIRCLE(#{w.placement(center, z_dir, x_dir)},"
                        f"{_num(circle_radius)})")
        trimmed = w.emit(
            f"IFCTRIMMEDCURVE(#{circle},(IFCPARAMETERVALUE({_num(param0)})),"
            f"(IFCPARAMETERVALUE({_num(param1)})),{sense},.PARAMETER.)")
        return w.emit(f"IFCEDGECURVE(#{vertex(p_start)},#{vertex(p_end)},"
                      f"#{trimmed},{sense})")
    def line(p_start, p_end):
        seg = _sub(p_end, p_start); length = _norm(seg)
        vec = w.emit(f"IFCVECTOR(#{w.direction(_mul(seg, 1/length))},"
                     f"{_num(length)})")
        geo = w.emit(f"IFCLINE(#{w.cartesian(p_start)},#{vec})")
        return w.emit(f"IFCEDGECURVE(#{vertex(p_start)},#{vertex(p_end)},"
                      f"#{geo},.T.)")
    if kind == "cylinder":
        z0, z1 = float(patch["z0"]), float(patch["z1"])
        if not z1 > z0:
            raise ValueError("z1 > z0")
        def point(theta, z):
            return _add(origin, _add(_mul(radial(theta), radius),
                                     _mul(axis, z)))
        corners = [point(t0, z0), point(t1, z0), point(t1, z1),
                   point(t0, z1)]
        edges = [
            arc(_add(origin, _mul(axis, z0)), radius, axis, ref,
                corners[0], corners[1], t0, t1, ".T."),
            line(corners[1], corners[2]),
            arc(_add(origin, _mul(axis, z1)), radius, axis, ref,
                corners[2], corners[3], t0, t1, ".F."),
            line(corners[3], corners[0]),
        ]
        area = radius * (t1 - t0) * (z1 - z0)
        formula = "R·Δθ·Δz"
    else:
        lat0, lat1 = (math.radians(float(patch["lat0_deg"])),
                      math.radians(float(patch["lat1_deg"])))
        if not -math.pi / 2 < lat0 < lat1 < math.pi / 2:
            raise ValueError("-90° < lat0 < lat1 < 90° (polo incluído "
                             "degenera o bound: lacuna nomeada)")
        def point(theta, lat):
            return _add(origin, _mul(_add(
                _mul(radial(theta), math.cos(lat)),
                _mul(axis, math.sin(lat))), radius))
        corners = [point(t0, lat0), point(t1, lat0), point(t1, lat1),
                   point(t0, lat1)]
        def latitude_arc(lat, p_start, p_end, sense):
            return arc(_add(origin, _mul(axis, radius * math.sin(lat))),
                       radius * math.cos(lat), axis, ref,
                       p_start, p_end, t0, t1, sense)
        def meridian_arc(theta, p_start, p_end, sense):
            # círculo no plano (radial, eixo): X=radial, Y=eixo =>
            # normal do placement Z com Z×X=eixo é Z=-tangencial
            tang = _add(_mul(ref, -math.sin(theta)),
                        _mul(ydir, math.cos(theta)))
            return arc(origin, radius, _mul(tang, -1.0), radial(theta),
                       p_start, p_end, lat0, lat1, sense)
        edges = [
            latitude_arc(lat0, corners[0], corners[1], ".T."),
            meridian_arc(t1, corners[1], corners[2], ".T."),
            latitude_arc(lat1, corners[2], corners[3], ".F."),
            meridian_arc(t0, corners[3], corners[0], ".F."),
        ]
        area = radius * radius * (t1 - t0) * (math.sin(lat1)
                                              - math.sin(lat0))
        formula = "R²·Δθ·(sinφ1−sinφ0)"
    oriented = [w.emit(f"IFCORIENTEDEDGE(*,*,#{e},.T.)") for e in edges]
    loop = w.emit("IFCEDGELOOP((%s))" % ",".join(f"#{o}" for o in oriented))
    bound = w.emit(f"IFCFACEOUTERBOUND(#{loop},.T.)")
    w.emit(f"IFCADVANCEDFACE((#{bound}),#{surface},.T.)")
    return w.text(), {"type": kind, "radius_m": radius, "area_m2": area,
                      "area_formula": formula, "exact": True,
                      "theta_span_deg": math.degrees(t1 - t0)}

def read_ifc_curved_patch(text):
    """Relê o retalho curvo: confere loop fechado de 4 arestas,
    extremidades SOBRE a superfície, e recomputa a área exata dos
    parâmetros lidos do STEP (não dos valores de quem escreveu)."""
    entities, refs = _parse_entities(text)
    faces = [args for t, args in entities.values()
             if t == "IFCADVANCEDFACE"]
    if len(faces) != 1:
        raise ValueError(f"esperava 1 IFCADVANCEDFACE, veio {len(faces)}")
    bound_refs, surface_ref, _sense = faces[0]
    _id, (surf_type, sargs) = _deref(entities, surface_ref)
    if surf_type not in ("IFCCYLINDRICALSURFACE", "IFCSPHERICALSURFACE"):
        raise ValueError(f"superfície {surf_type} fora do subconjunto")
    center, axis, _ref = _placement_of(entities, sargs[0])
    radius = float(sargs[1])
    if len(bound_refs) != 1:
        raise ValueError("retalho com furo: fora do subconjunto")
    _id, (btype, bargs) = _deref(entities, bound_refs[0])
    if btype != "IFCFACEOUTERBOUND":
        raise ValueError(f"bound inesperado {btype}")
    _id, (ltype, largs) = _deref(entities, bargs[0])
    if ltype != "IFCEDGELOOP":
        raise ValueError(f"esperava IFCEDGELOOP, veio {ltype}")
    edges = []
    for oriented_ref in largs[0]:
        _id, (otype, oargs) = _deref(entities, oriented_ref)
        if otype != "IFCORIENTEDEDGE":
            raise ValueError(f"esperava IFCORIENTEDEDGE, veio {otype}")
        _id, (etype, eargs) = _deref(entities, oargs[2])
        if etype != "IFCEDGECURVE":
            raise ValueError(f"esperava IFCEDGECURVE, veio {etype}")
        start, end = _point_of(entities, eargs[0]), \
            _point_of(entities, eargs[1])
        if oargs[3] == ".F.":
            start, end = end, start
        _id, (gtype, gargs) = _deref(entities, eargs[2])
        edge = {"start_m": list(start), "end_m": list(end),
                "geometry": gtype}
        if gtype == "IFCTRIMMEDCURVE":
            _id, (ctype, cargs) = _deref(entities, gargs[0])
            if ctype != "IFCCIRCLE":
                raise ValueError(f"trimmed de {ctype} não suportado")
            c_center, _cz, _cx = _placement_of(entities, cargs[0])
            edge["circle_center_m"] = list(c_center)
            edge["circle_radius_m"] = float(cargs[1])
            edge["param0"] = float(gargs[1][0][1][0])
            edge["param1"] = float(gargs[2][0][1][0])
            edge["trim_sense"] = gargs[3]
        edges.append(edge)
    if len(edges) != 4:
        raise ValueError(f"retalho retangular exige 4 arestas, "
                         f"veio {len(edges)}")
    closed = all(_norm(_sub(tuple(edges[i]["end_m"]),
                            tuple(edges[(i + 1) % 4]["start_m"]))) < 1e-7
                 for i in range(4))
    if not closed:
        raise ValueError("loop do retalho não fecha")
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
        dtheta = abs(arcs[0]["param1"] - arcs[0]["param0"])
        dz = _norm(_sub(tuple(lines[0]["end_m"]),
                        tuple(lines[0]["start_m"])))
        area = radius * dtheta * dz
        detail = {"theta_span_deg": math.degrees(dtheta), "height_m": dz}
    else:
        if len(arcs) != 4:
            raise ValueError("esfera: esperava 4 arcos")
        lat_arcs = [e for e in arcs
                    if abs(e["circle_radius_m"] - radius) > 1e-9]
        if len(lat_arcs) != 2:
            raise ValueError("esfera: esperava 2 arcos de latitude")
        dtheta = abs(lat_arcs[0]["param1"] - lat_arcs[0]["param0"])
        sins = sorted(_dot(_sub(tuple(e["circle_center_m"]), center),
                           axis) / radius for e in lat_arcs)
        area = radius * radius * dtheta * (sins[1] - sins[0])
        detail = {"theta_span_deg": math.degrees(dtheta),
                  "lat_deg": [math.degrees(math.asin(s)) for s in sins]}
    return {"entities": len(entities), "surface_type": surf_type,
            "radius_m": radius, "edges": edges, "loop_closed": closed,
            "max_endpoint_deviation_m": max_dev, "area_m2": area,
            **detail, "dangling_refs": sorted(refs - set(entities)),
            "schema_ifc4": "FILE_SCHEMA(('IFC4'))" in text,
            "note": "retalho curvo retangular em parâmetros, área exata "
                    "recomputada do STEP; furo/bound arbitrário/seam/"
                    "B-spline aparada e certificação = lacuna"}

# ----------------- booleana não convexa: prisma × convexo (exata)
def _signed_area2(pts):
    return sum(pts[i][0] * pts[(i + 1) % len(pts)][1]
               - pts[(i + 1) % len(pts)][0] * pts[i][1]
               for i in range(len(pts)))

def triangulate_polygon(points):
    """Ear clipping de polígono simples CCW (sem furos). Devolve lista
    de triângulos (índices). Recusa CW, auto-intersectante e degenerado."""
    pts = [(float(p[0]), float(p[1])) for p in points]
    if len(pts) < 3 or any(len(p) != 2 for p in points):
        raise ValueError("polígono com >= 3 pontos 2D")
    if _signed_area2(pts) <= 0:
        raise ValueError("polígono deve ser CCW (área assinada > 0)")
    _polygon_simple_2d(pts, "polígono")
    def cross(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0])
    def in_triangle(p, a, b, c):
        # sobre a borda também bloqueia: vértice sobre a diagonal da
        # orelha geraria triângulos sobrepostos (ex.: entalhe do L)
        return cross(a, b, p) > -1e-12 and cross(b, c, p) > -1e-12 \
            and cross(c, a, p) > -1e-12
    ring = list(range(len(pts)))
    triangles = []
    guard = 0
    while len(ring) > 3:
        guard += 1
        if guard > 100 * len(pts):
            raise ValueError("triangulação não convergiu (polígono "
                             "degenerado/colinear?)")
        clipped = False
        for pos in range(len(ring)):
            prev, cur, nxt = ring[pos - 1], ring[pos], \
                ring[(pos + 1) % len(ring)]
            a, b, c = pts[prev], pts[cur], pts[nxt]
            if cross(a, b, c) <= 1e-15:
                continue  # vértice reflexo ou colinear: não é orelha
            if any(in_triangle(pts[i], a, b, c) for i in ring
                   if i not in (prev, cur, nxt)):
                continue
            triangles.append((prev, cur, nxt))
            del ring[pos]
            clipped = True
            break
        if not clipped:
            raise ValueError("nenhuma orelha encontrada (polígono não "
                             "simples ou degenerado)")
    triangles.append(tuple(ring))
    total = sum(abs(_signed_area2([pts[i] for i in t])) / 2.0
                for t in triangles)
    if abs(total - _signed_area2(pts) / 2.0) > 1e-9 * max(1.0, total):
        raise ValueError("área dos triângulos não fecha com o polígono")
    return triangles

def _triangular_prism_spec(triangle_pts, z0, z1):
    verts = [[p[0], p[1], z0] for p in triangle_pts] + \
            [[p[0], p[1], z1] for p in triangle_pts]
    faces = [[2, 1, 0], [3, 4, 5],
             [0, 1, 4, 3], [1, 2, 5, 4], [2, 0, 3, 5]]
    return {"type": "polyhedron", "vertices": verts, "faces": faces}

def prism_convex_boolean(polygon, z0, z1, other):
    """Booleana EXATA prisma reto não convexo × convexo: triangula a
    base (ear clipping), soma as interseções convexas exatas dos
    prismas triangulares (interiores disjuntos) e deriva união/
    diferenças por inclusão-exclusão, centroides por momentos.
    `other`: box/obb/polyhedron convexo (rodada 6 recusa não convexo).
    Sem furos na base, sem dois não convexos gerais (lacuna)."""
    z0, z1 = float(z0), float(z1)
    if not z1 > z0:
        raise ValueError("z1 > z0")
    pts = [(float(p[0]), float(p[1])) for p in polygon]
    triangles = triangulate_polygon(pts)
    area2 = _signed_area2(pts)
    cx = sum((pts[i][0] + pts[(i + 1) % len(pts)][0])
             * (pts[i][0] * pts[(i + 1) % len(pts)][1]
                - pts[(i + 1) % len(pts)][0] * pts[i][1])
             for i in range(len(pts))) / (3.0 * area2)
    cy = sum((pts[i][1] + pts[(i + 1) % len(pts)][1])
             * (pts[i][0] * pts[(i + 1) % len(pts)][1]
                - pts[(i + 1) % len(pts)][0] * pts[i][1])
             for i in range(len(pts))) / (3.0 * area2)
    prism_vol = area2 / 2.0 * (z1 - z0)
    prism_centroid = [cx, cy, (z0 + z1) / 2.0]
    other_faces = _k6.spec_to_polyhedron(other, "other")
    other_vol, other_centroid, _area = \
        _k6.polyhedron_volume_centroid(other_faces)
    inter_vol, moment = 0.0, [0.0, 0.0, 0.0]
    piece_volumes = []
    for tri in triangles:
        piece = _triangular_prism_spec([pts[i] for i in tri], z0, z1)
        hit = _k6.convex_intersection(piece, other)
        piece_volumes.append(hit["volume_m3"])
        inter_vol += hit["volume_m3"]
        if hit["centroid_m"]:
            for i in range(3):
                moment[i] += hit["volume_m3"] * hit["centroid_m"][i]
    inter_centroid = [m / inter_vol for m in moment] if inter_vol > 0 \
        else None
    def combine(vol, centroid, sign, vol2, centroid2):
        total = vol + sign * vol2
        if total <= 0:
            return {"volume_m3": max(total, 0.0), "centroid_m": None}
        return {"volume_m3": total,
                "centroid_m": [(vol * centroid[i]
                                 + sign * vol2 * centroid2[i]) / total
                                if centroid2 else list(centroid)
                                for i in range(3)]}
    union = combine(prism_vol, prism_centroid, 1, other_vol,
                    other_centroid)
    if inter_vol > 0:  # união = A + B − A∩B (momentos idem)
        union = {"volume_m3": prism_vol + other_vol - inter_vol,
                 "centroid_m": [(prism_vol * prism_centroid[i]
                                  + other_vol * other_centroid[i]
                                  - moment[i])
                                 / (prism_vol + other_vol - inter_vol)
                                 for i in range(3)]}
    return {
        "exact": True,
        "method": "ear clipping da base + soma de interseções convexas "
                  "exatas (rodada 6) + inclusão-exclusão",
        "triangle_count": len(triangles),
        "piece_intersection_volumes_m3": piece_volumes,
        "prism": {"volume_m3": prism_vol, "centroid_m": prism_centroid,
                  "base_area_m2": area2 / 2.0},
        "other": {"volume_m3": other_vol, "centroid_m": other_centroid},
        "intersection": {"volume_m3": inter_vol,
                         "centroid_m": inter_centroid},
        "union": union,
        "prism_minus_other": combine(prism_vol, prism_centroid, -1,
                                     inter_vol, inter_centroid),
        "other_minus_prism": combine(other_vol, other_centroid, -1,
                                     inter_vol, inter_centroid),
        "note": "prisma reto sobre polígono simples sem furos × convexo; "
                "dois não convexos gerais/furo na base = lacuna"}
