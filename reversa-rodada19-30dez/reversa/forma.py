"""AL-1/AL-2/AL-4/CT-4/SW-4 — subdivisão Catmull-Clark (algoritmo público
clássico, implementação própria), diagnóstico de continuidade por ângulo
entre normais, folgas/raios, stack-up de tolerância e checker de regras.
Medir e reportar; nunca declarar 'Classe-A aprovado'."""
import math
from collections import defaultdict


def catmull_clark_step(vertices, faces):
    """Um passo de subdivisão em malha quad. vertices: [(x,y,z)],
    faces: [(a,b,c,d)]. Retorna nova malha (vértices, faces quad)."""
    face_points = []
    for f in faces:
        fp = tuple(sum(vertices[i][k] for i in f) / 4 for k in range(3))
        face_points.append(fp)
    edge_faces = defaultdict(list)
    for fi, f in enumerate(faces):
        for a, b in zip(f, f[1:] + f[:1]):
            edge_faces[tuple(sorted((a, b)))].append(fi)
    edge_points, edge_index = {}, {}
    new_vertices = list(face_points)
    for edge, fis in edge_faces.items():
        a, b = edge
        pts = [vertices[a], vertices[b]] + [face_points[fi] for fi in fis]
        ep = tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))
        edge_index[edge] = len(new_vertices)
        edge_points[edge] = ep
        new_vertices.append(ep)
    vert_faces = defaultdict(list)
    vert_edges = defaultdict(list)
    for fi, f in enumerate(faces):
        for v in f:
            vert_faces[v].append(fi)
    for edge in edge_faces:
        for v in edge:
            vert_edges[v].append(edge)
    vert_index = {}
    for v, pos in enumerate(vertices):
        n = len(vert_faces[v])
        if n == 0:
            vert_index[v] = len(new_vertices); new_vertices.append(pos); continue
        f_avg = tuple(sum(face_points[fi][k] for fi in vert_faces[v]) / n for k in range(3))
        r_avg = tuple(sum((vertices[a][k] + vertices[b][k]) / 2
                          for a, b in vert_edges[v]) / len(vert_edges[v]) for k in range(3))
        new_pos = tuple((f_avg[k] + 2 * r_avg[k] + (n - 3) * pos[k]) / n for k in range(3))
        vert_index[v] = len(new_vertices)
        new_vertices.append(new_pos)
    new_faces = []
    for fi, f in enumerate(faces):
        for idx, v in enumerate(f):
            prev_v, next_v = f[idx - 1], f[(idx + 1) % 4]
            e1 = edge_index[tuple(sorted((prev_v, v)))]
            e2 = edge_index[tuple(sorted((v, next_v)))]
            new_faces.append((vert_index[v], e2, fi, e1))
    return new_vertices, new_faces


def _normal(p1, p2, p3):
    u = [p2[k] - p1[k] for k in range(3)]
    v = [p3[k] - p1[k] for k in range(3)]
    n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
    norm = math.sqrt(sum(c * c for c in n)) or 1.0
    return tuple(c / norm for c in n)


def continuity_report(vertices, faces):
    """AL-2: ângulo entre normais de faces vizinhas (proxy G1; G0 = malha fechada
    na aresta). Reporta máximo/média — diagnóstico, não selo."""
    normals = [_normal(vertices[f[0]], vertices[f[1]], vertices[f[2]]) for f in faces]
    edge_faces = defaultdict(list)
    for fi, f in enumerate(faces):
        for a, b in zip(f, f[1:] + f[:1]):
            edge_faces[tuple(sorted((a, b)))].append(fi)
    angles, open_edges = [], 0
    for fis in edge_faces.values():
        if len(fis) == 1:
            open_edges += 1
        elif len(fis) == 2:
            dot = max(-1.0, min(1.0, sum(normals[fis[0]][k] * normals[fis[1]][k]
                                         for k in range(3))))
            angles.append(math.degrees(math.acos(dot)))
    return {"max_normal_angle_deg": round(max(angles), 3) if angles else None,
            "mean_normal_angle_deg": round(sum(angles) / len(angles), 3) if angles else None,
            "open_edges": open_edges, "shared_edges": len(angles),
            "note": "proxy de continuidade tangente; Classe-A exige critério/RT"}


def panel_gaps(panels, min_gap_m):
    """AL-4: folgas entre painéis vizinhos declarados [(nome, posicao_fim, proximo_inicio)]."""
    rows = [{"pair": name, "gap_m": round(start - end, 5),
             "ok": (start - end) >= min_gap_m} for name, end, start in panels]
    return {"rows": rows, "all_ok": all(r["ok"] for r in rows), "min_gap_m": min_gap_m}


def tolerance_stackup(dimensions):
    """CT-4: dimensões [(nominal, +/-tol)] -> pior caso e RSS."""
    nominal = sum(d for d, _ in dimensions)
    worst = sum(t for _, t in dimensions)
    rss = math.sqrt(sum(t * t for _, t in dimensions))
    return {"nominal": nominal, "worst_case_tol": round(worst, 6),
            "rss_tol": round(rss, 6),
            "range_worst": [nominal - worst, nominal + worst]}


def design_checker(model, rules):
    """SW-4: regras checáveis [{name, field, op, value}] sobre dict do modelo."""
    ops = {"<=": lambda a, b: a <= b, ">=": lambda a, b: a >= b,
           "==": lambda a, b: a == b, "!=": lambda a, b: a != b}
    results = []
    for r in rules:
        actual = model.get(r["field"])
        ok = actual is not None and ops[r["op"]](actual, r["value"])
        results.append({"rule": r["name"], "field": r["field"], "actual": actual,
                        "expected": f'{r["op"]} {r["value"]}', "ok": ok})
    return {"results": results, "passed": sum(r["ok"] for r in results),
            "total": len(results), "note": "relatório de regras; não é selo"}


def subdivide(vertices, faces, levels=1):
    for _ in range(levels):
        vertices, faces = catmull_clark_step(vertices, faces)
    return vertices, faces

def mesh_stats(vertices, faces):
    xs = [v[0] for v in vertices]; ys = [v[1] for v in vertices]; zs = [v[2] for v in vertices]
    area = 0.0
    for f in faces:
        for tri in ((f[0], f[1], f[2]), (f[0], f[2], f[3])):
            p1, p2, p3 = (vertices[i] for i in tri)
            u = [p2[k]-p1[k] for k in range(3)]; v = [p3[k]-p1[k] for k in range(3)]
            cx, cy, cz = u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]
            area += 0.5 * math.sqrt(cx*cx+cy*cy+cz*cz)
    return {"vertices": len(vertices), "faces": len(faces),
            "bbox": [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)],
            "area_m2": round(area, 6),
            "note": "área da malha subdividida; superfície-limite exata = lacuna"}
