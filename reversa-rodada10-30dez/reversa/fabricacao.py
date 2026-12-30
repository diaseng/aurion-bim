"""SW-1/2/3, FU-1, NF-1, FB-1, AS-1, nesting — fabricação com parâmetros
declarados (K-factor, densidades, taxas com fonte do usuário). G-code
genérico simples; pós-processador de máquina específica é lacuna nomeada."""
import math
from .interop import write_dxf


def bend_allowance(angle_deg, radius_m, thickness_m, k_factor):
    """SW-1: BA = ângulo(rad) x (raio + K x espessura). K declarado."""
    if not 0 < k_factor < 1:
        raise ValueError("K-factor entre 0 e 1, declarado pelo processo")
    return math.radians(angle_deg) * (radius_m + k_factor * thickness_m)


def flat_pattern(legs_m, bends):
    """legs: trechos retos; bends: [(ângulo, raio, espessura, K)]."""
    if len(bends) != len(legs_m) - 1:
        raise ValueError("dobras = trechos - 1")
    total = sum(legs_m) + sum(bend_allowance(*b) for b in bends)
    return {"flat_length_m": round(total, 6),
            "bend_allowances_m": [round(bend_allowance(*b), 6) for b in bends]}


def flat_pattern_dxf(width_m, flat_length_m, bend_positions_m):
    lines = [(0, 0, flat_length_m, 0, "CONTORNO"),
             (flat_length_m, 0, flat_length_m, width_m, "CONTORNO"),
             (flat_length_m, width_m, 0, width_m, "CONTORNO"),
             (0, width_m, 0, 0, "CONTORNO")]
    lines += [(x, 0, x, width_m, "DOBRA") for x in bend_positions_m]
    return write_dxf(lines)


def cut_list(profiles):
    """SW-2: perfis [(nome, comprimento_m, massa_kg_m, qtd)] -> lista de corte."""
    rows = [{"name": n, "length_m": l, "qty": q,
             "mass_kg": round(l * m * q, 4)} for n, l, m, q in profiles]
    return {"rows": rows, "total_mass_kg": round(sum(r["mass_kg"] for r in rows), 4),
            "total_pieces": sum(r["qty"] for r in rows)}


def part_cost(material_kg, material_brl_kg, process_hours, rate_brl_h, source):
    """SW-3: custo de peça em faixa declarada; taxa sem fonte é recusada."""
    if not source:
        raise ValueError("taxa/custo sem fonte declarada não entra")
    material = material_kg * material_brl_kg
    process = process_hours * rate_brl_h
    return {"material_brl": round(material, 2), "process_brl": round(process, 2),
            "total_brl": round(material + process, 2), "source": source}


def cam_pocket_gcode(width_mm, depth_mm, stepover_mm, feed_mm_min, z_mm=-1.0):
    """FU-1: bolso retangular em zigue-zague, G-code genérico (sem pós específico)."""
    lines = ["G21 (mm)", "G90 (absoluto)", f"F{feed_mm_min}"]
    y = 0.0
    direction = 1
    lines.append(f"G0 X0 Y0 Z5")
    lines.append(f"G1 Z{z_mm}")
    while y <= depth_mm:
        x_end = width_mm if direction > 0 else 0
        lines.append(f"G1 X{x_end:.3f} Y{y:.3f}")
        y += stepover_mm
        if y <= depth_mm:
            lines.append(f"G1 X{x_end:.3f} Y{y:.3f}")
        direction *= -1
    lines += ["G0 Z5", "M30"]
    return "\n".join(lines) + "\n"


def additive_estimate(volume_cm3, density_g_cm3, infill_pct, print_rate_cm3_h):
    """NF-1: massa/tempo indicativos de impressão (suporte não incluído)."""
    effective = volume_cm3 * infill_pct / 100.0
    return {"mass_g": round(effective * density_g_cm3, 2),
            "time_h": round(effective / print_rate_cm3_h, 3),
            "note": "sem suportes; orientação é decisão do operador"}


def duct_flat(width_m, height_m, length_m, seam_allowance_m=0.02):
    """FB-1: duto retangular planificado (perímetro + costura declarada)."""
    flat_width = 2 * (width_m + height_m) + seam_allowance_m
    return {"flat_width_m": round(flat_width, 4), "flat_length_m": length_m,
            "area_m2": round(flat_width * length_m, 4)}


def bolted_connection(n_bolts, bolt_area_mm2, allowable_mpa):
    """AS-1: capacidade indicativa = n x A x tensão admissível DECLARADA
    (não é dimensionamento de norma; RT decide)."""
    capacity_kn = n_bolts * bolt_area_mm2 * allowable_mpa / 1000.0
    return {"capacity_kn_indicative": round(capacity_kn, 3),
            "note": "admissível declarado pelo usuário; conexão real é do RT"}


def nesting_1d(parts_m, bar_m):
    """Nesting 1D first-fit decrescente (barras/perfis)."""
    bars = []
    for part in sorted(parts_m, reverse=True):
        if part > bar_m:
            raise ValueError("peça maior que a barra")
        for bar in bars:
            if sum(bar) + part <= bar_m:
                bar.append(part); break
        else:
            bars.append([part])
    waste = [round(bar_m - sum(b), 4) for b in bars]
    return {"bars": bars, "bar_count": len(bars), "waste_m": waste}


def nesting_2d(parts, sheet_w, sheet_d):
    """Nesting 2D por prateleiras (shelf): parts [(nome,w,d)] -> chapas/usos.
    Heurística declarada; ótimo/irregular = lacuna."""
    sheets, shelf_y, shelf_h, x = [[]], 0.0, 0.0, 0.0
    for name, w, d in sorted(parts, key=lambda p: -p[2]):
        if w > sheet_w or d > sheet_d:
            raise ValueError(f"peça maior que a chapa: {name}")
        if x + w > sheet_w:
            shelf_y += shelf_h; shelf_h = 0.0; x = 0.0
        if shelf_y + d > sheet_d:
            sheets.append([]); shelf_y = 0.0; shelf_h = 0.0; x = 0.0
        sheets[-1].append({"name": name, "x": round(x, 4), "y": round(shelf_y, 4),
                           "w": w, "d": d})
        x += w; shelf_h = max(shelf_h, d)
    used = sum(w*d for _, w, d in parts)
    return {"sheets": len(sheets), "placements": sheets,
            "utilization": round(used / (len(sheets)*sheet_w*sheet_d), 4),
            "method": "prateleiras (heurística); nesting irregular = lacuna"}
