"""CT-2/CT-3/FU-2/IN-1 — laminado conceitual, chicote, caixa p/ PCB e
layout de oficina. Propriedades de material são entrada declarada;
cálculo aberto e auditável, sem banco proprietário."""
import math


def laminate(plies):
    """plies: [{angle_deg, thickness_mm, density_kg_m3, area_m2}]."""
    total_t = sum(p["thickness_mm"] for p in plies)
    mass = sum(p["thickness_mm"] / 1000 * p["area_m2"] * p["density_kg_m3"]
               for p in plies)
    by_angle = {}
    for p in plies:
        by_angle[p["angle_deg"]] = by_angle.get(p["angle_deg"], 0) + 1
    symmetric = [p["angle_deg"] for p in plies] == \
                [p["angle_deg"] for p in reversed(plies)]
    return {"ply_count": len(plies), "thickness_mm": round(total_t, 4),
            "mass_kg": round(mass, 4), "plies_by_angle": by_angle,
            "symmetric_stack": symmetric,
            "note": "massa/espessura; resistência é cálculo do RT/fabricante"}


def harness(segments):
    """CT-3: segmentos [{from,to,length_m,awg,resistivity_ohm_m_mm2,area_mm2,
    current_a}] -> comprimento, queda de tensão e lista de fios."""
    rows, total_len = [], 0.0
    for s in segments:
        resistance = s["resistivity_ohm_m_mm2"] * s["length_m"] / s["area_mm2"]
        drop = resistance * s.get("current_a", 0)
        total_len += s["length_m"]
        rows.append({**s, "resistance_ohm": round(resistance, 6),
                     "voltage_drop_v": round(drop, 6)})
    return {"wires": rows, "total_length_m": round(total_len, 4),
            "note": "resistividade/área declaradas; proteção é do projetista"}


def pcb_enclosure(pcb_w_mm, pcb_d_mm, component_h_mm, wall_mm=2.0, clearance_mm=2.0):
    """FU-2: caixa mínima p/ placa com folga declarada."""
    return {"outer_w_mm": pcb_w_mm + 2 * (wall_mm + clearance_mm),
            "outer_d_mm": pcb_d_mm + 2 * (wall_mm + clearance_mm),
            "outer_h_mm": component_h_mm + 2 * wall_mm + clearance_mm,
            "note": "folga/parede declaradas; térmico/EMC fora do protótipo"}


def workshop_layout(room_w_m, room_d_m, items):
    """IN-1: itens [(nome,largura,profundidade)] em prateleira simples —
    cabem ou não cabem, com área livre."""
    area_room = room_w_m * room_d_m
    area_items = sum(w * d for _, w, d in items)
    return {"room_area_m2": area_room, "items_area_m2": round(area_items, 3),
            "free_area_m2": round(area_room - area_items, 3),
            "fits_by_area": area_items <= area_room,
            "note": "área apenas; circulação/acesso são do layout detalhado"}


def laminate_abd(plies, e1_pa, e2_pa, g12_pa, nu12):
    """Teoria clássica de laminados (livro-texto): matriz A (membrana).
    Propriedades declaradas pelo usuário; resistência/dano = RT/fabricante."""
    nu21 = nu12 * e2_pa / e1_pa
    den = 1 - nu12 * nu21
    q11, q22, q12, q66 = e1_pa/den, e2_pa/den, nu12*e2_pa/den, g12_pa
    A = [[0.0]*3 for _ in range(3)]
    for p in plies:
        t = math.radians(p["angle_deg"]); m, n = math.cos(t), math.sin(t)
        qb11 = q11*m**4 + 2*(q12+2*q66)*m*m*n*n + q22*n**4
        qb22 = q11*n**4 + 2*(q12+2*q66)*m*m*n*n + q22*m**4
        qb12 = (q11+q22-4*q66)*m*m*n*n + q12*(m**4+n**4)
        qb66 = (q11+q22-2*q12-2*q66)*m*m*n*n + q66*(m**4+n**4)
        th = p["thickness_mm"] / 1000.0
        for i, row in enumerate(((qb11, qb12, 0.0), (qb12, qb22, 0.0), (0.0, 0.0, qb66))):
            for j in range(3):
                A[i][j] += row[j] * th
    return {"A_N_per_m": [[round(v, 1) for v in row] for row in A],
            "note": "membrana (A) apenas; B/D, falha e dano = lacuna/RT"}
