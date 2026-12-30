"""IW-1..6/VT-1 — contexto aberto com proveniência, propostas comparáveis,
via conceitual, água indicativa, linha de visada, storyboard e vagas.
Regra da casa: estimado != levantamento; lote-base Lavras 10x20 dentro do
zoneamento (número só com fonte — aqui, geometria declarada pelo usuário)."""
import math


def ingest_layer(name, features, source, date, precision):
    if not source or not date:
        raise ValueError("camada sem fonte/data não entra (proveniência obrigatória)")
    return {"name": name, "features": features, "source": source, "date": date,
            "precision": precision,
            "label": "estimado — não é levantamento" if precision != "levantamento"
                     else "levantamento"}


def compare_proposals(proposals):
    """IW-2: propostas [{name, area_m2, cost_brl, solar_hours}] -> tabela+ranking."""
    if len(proposals) < 2:
        raise ValueError("comparar exige ao menos 2 propostas")
    rows = []
    for p in proposals:
        rows.append({**p, "cost_per_m2": round(p["cost_brl"] / p["area_m2"], 2)})
    best_cost = min(rows, key=lambda r: r["cost_per_m2"])["name"]
    best_solar = max(rows, key=lambda r: r.get("solar_hours", 0))["name"]
    return {"rows": rows, "best_cost_per_m2": best_cost, "best_solar": best_solar,
            "note": "métricas declaradas; custo SINAPI por UF entra como entrada"}


def road_profile(points):
    """IW-3: eixo [(dist_m, cota_m)] -> declividades e comprimento."""
    segs = []
    for (d1, z1), (d2, z2) in zip(points, points[1:]):
        if d2 <= d1:
            raise ValueError("distâncias devem crescer")
        segs.append({"length_m": d2 - d1, "grade_pct": round(100 * (z2 - z1) / (d2 - d1), 3)})
    return {"segments": segs, "total_length_m": points[-1][0] - points[0][0],
            "max_abs_grade_pct": max(abs(s["grade_pct"]) for s in segs)}


def earthwork_volume(area_m2, cut_depth_m, fill_depth_m):
    """Volume conceitual corte/aterro (prisma médio declarado)."""
    return {"cut_m3": round(area_m2 * cut_depth_m, 3),
            "fill_m3": round(area_m2 * fill_depth_m, 3),
            "balance_m3": round(area_m2 * (cut_depth_m - fill_depth_m), 3),
            "method": "prisma médio indicativo"}


def runoff_peak(area_ha, rain_mm_h, runoff_coeff):
    """IW-4: método racional Q=C.i.A (indicativo; RT decide drenagem)."""
    if not 0 <= runoff_coeff <= 1:
        raise ValueError("coeficiente de escoamento entre 0 e 1")
    q_m3s = runoff_coeff * rain_mm_h * area_ha / 360.0
    return {"peak_m3_s": round(q_m3s, 5), "method": "racional C.i.A indicativo"}


def line_of_sight(eye, target, obstacles):
    """IW-5: visada 2D (x,z); obstáculos [(x, altura)]."""
    (x1, z1), (x2, z2) = eye, target
    blocked = []
    for ox, oh in obstacles:
        if min(x1, x2) < ox < max(x1, x2):
            z_line = z1 + (z2 - z1) * (ox - x1) / (x2 - x1)
            if oh > z_line:
                blocked.append({"x": ox, "height": oh, "sight_z": round(z_line, 3)})
    return {"visible": not blocked, "blocked_by": blocked}


def storyboard(views):
    """IW-6: roteiro de vistas anotadas exportável (ordem + legenda)."""
    return [{"order": i + 1, "view": v["name"], "caption": v.get("caption", ""),
             "camera": list(v.get("camera", (0, 0, 0)))} for i, v in enumerate(views)]


def parking_layout(lot_width_m, lot_depth_m, stall_w=2.5, stall_d=5.0):
    """VT-1: vagas perpendiculares numa faixa do lote (geometria declarada;
    exigência legal é do zoneamento, não deste cálculo)."""
    if stall_d > lot_depth_m:
        return {"stalls": 0, "note": "profundidade insuficiente p/ vaga declarada"}
    stalls = int(lot_width_m // stall_w)
    return {"stalls": stalls, "used_width_m": stalls * stall_w,
            "note": "contagem geométrica; mínimo legal conferir no zoneamento"}


def swept_path_radius(wheelbase_m, steer_deg):
    """VT-1: raio de giro aproximado (modelo bicicleta)."""
    if steer_deg == 0:
        raise ValueError("ângulo de esterço zero = reta")
    return {"turn_radius_m": round(wheelbase_m / math.tan(math.radians(steer_deg)), 3),
            "method": "bicicleta aproximado"}
