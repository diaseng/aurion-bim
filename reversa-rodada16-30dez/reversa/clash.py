"""NV-1/NV-2/CT-6 — interferência entre caixas envolventes de modelos
federados, folga mínima, envelope de movimento e 4D simples (cronograma).
Conceito genérico de coordenação; caixa envolvente é aproximação declarada,
não geometria exata."""


def _overlap(a, b):
    # bbox = (xmin,ymin,zmin,xmax,ymax,zmax)
    dims = []
    for i in range(3):
        lo = max(a[i], b[i]); hi = min(a[i + 3], b[i + 3])
        if hi <= lo:
            return None
        dims.append(hi - lo)
    return dims


def _gap(a, b):
    g = 0.0
    for i in range(3):
        d = max(a[i] - b[i + 3], b[i] - a[i + 3], 0.0)
        g = max(g, d)
    return g


def clash_report(elements, min_clearance=0.0):
    """elements: [{id, discipline, bbox}]. Retorna colisões e folgas violadas."""
    clashes, clearances = [], []
    for i in range(len(elements)):
        for j in range(i + 1, len(elements)):
            a, b = elements[i], elements[j]
            ov = _overlap(a["bbox"], b["bbox"])
            if ov:
                clashes.append({"a": a["id"], "b": b["id"],
                                "disciplines": [a.get("discipline"), b.get("discipline")],
                                "overlap_m": [round(x, 4) for x in ov],
                                "volume_m3": round(ov[0] * ov[1] * ov[2], 6)})
            elif min_clearance > 0:
                g = _gap(a["bbox"], b["bbox"])
                if g < min_clearance:
                    clearances.append({"a": a["id"], "b": b["id"],
                                       "gap_m": round(g, 4),
                                       "required_m": min_clearance})
    return {"clashes": clashes, "clearance_violations": clearances,
            "pairs_checked": len(elements) * (len(elements) - 1) // 2,
            "method": "caixa envolvente (aproximação declarada)"}


def motion_envelope(bbox, dx=0.0, dy=0.0, dz=0.0):
    """CT-6: envelope varrido por translação simples."""
    return (min(bbox[0], bbox[0] + dx), min(bbox[1], bbox[1] + dy),
            min(bbox[2], bbox[2] + dz), max(bbox[3], bbox[3] + dx),
            max(bbox[4], bbox[4] + dy), max(bbox[5], bbox[5] + dz))


def schedule_4d(tasks):
    """NV-2: tarefas {id, start_day, duration_days, depends_on[]} -> fim e caminho."""
    by_id = {t["id"]: t for t in tasks}
    end = {}
    def finish(tid, seen=()):
        if tid in end:
            return end[tid]
        if tid in seen:
            raise ValueError("ciclo de dependência")
        t = by_id[tid]
        start = t.get("start_day", 0)
        for dep in t.get("depends_on", []):
            start = max(start, finish(dep, seen + (tid,)))
        end[tid] = start + t["duration_days"]
        return end[tid]
    for t in tasks:
        finish(t["id"])
    return {"finish_day": end, "project_end_day": max(end.values()) if end else 0}


# --- aprofundamento 30/12 (continuação): footprint exato 2D + altura ---
import math as _math

def _seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px-ax)*dx+(py-ay)*dy)/(dx*dx+dy*dy)))
    return _math.hypot(px-(ax+t*dx), py-(ay+t*dy))

def _edges(poly):
    return list(zip(poly, poly[1:] + poly[:1]))

def _point_in_poly(p, poly):
    x, y = p; inside = False
    for (x1, y1), (x2, y2) in _edges(poly):
        if (y1 > y) != (y2 > y) and x < (x2-x1)*(y-y1)/(y2-y1)+x1:
            inside = not inside
    return inside

def polygons_intersect(p1, p2):
    """SAT p/ polígonos convexos 2D (footprint); côncavo = lacuna declarada."""
    for poly in (p1, p2):
        for (x1, y1), (x2, y2) in _edges(poly):
            nx, ny = -(y2-y1), x2-x1
            a = [nx*x+ny*y for x, y in p1]; b = [nx*x+ny*y for x, y in p2]
            if max(a) < min(b) or max(b) < min(a):
                return False
    return True

def polygon_distance(p1, p2):
    if polygons_intersect(p1, p2) or _point_in_poly(p1[0], p2) or _point_in_poly(p2[0], p1):
        return 0.0
    return min(_seg_dist(p, a, b) for p in p1 for a, b in _edges(p2))

def clash_footprints(elements, min_clearance=0.0):
    """elements: [{id,discipline,footprint:[(x,y)],z:(zmin,zmax)}].
    Mais exato que bbox no plano; ainda não é sólido B-rep (lacuna)."""
    clashes, clearances = [], []
    for i in range(len(elements)):
        for j in range(i+1, len(elements)):
            a, b = elements[i], elements[j]
            z_ov = min(a["z"][1], b["z"][1]) - max(a["z"][0], b["z"][0])
            if z_ov <= 0:
                continue
            d = polygon_distance(a["footprint"], b["footprint"])
            if d == 0.0:
                clashes.append({"a": a["id"], "b": b["id"],
                                "disciplines": [a.get("discipline"), b.get("discipline")],
                                "z_overlap_m": round(z_ov, 4),
                                "severity": "alta" if z_ov > 0.5 else "media"})
            elif min_clearance and d < min_clearance:
                clearances.append({"a": a["id"], "b": b["id"], "gap_m": round(d, 4),
                                   "required_m": min_clearance})
    return {"clashes": clashes, "clearance_violations": clearances,
            "method": "footprint SAT 2D + faixa z (convexo); B-rep exato = lacuna"}

def group_clashes(report):
    """Agrupa por par de disciplinas p/ triagem (NV-1)."""
    groups = {}
    for c in report["clashes"]:
        key = " x ".join(sorted(str(d) for d in c["disciplines"]))
        groups.setdefault(key, []).append(c)
    return {k: {"count": len(v), "pairs": [(c["a"], c["b"]) for c in v]}
            for k, v in sorted(groups.items())}
