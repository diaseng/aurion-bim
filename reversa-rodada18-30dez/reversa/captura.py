"""RC-1/PI-1/AL-3 — realidade capturada honesta: escala por referência
medida, erro RMS/máximo sempre exibido, desvio peça x modelo.
Fotogrametria em si roda no celular/Colab (regra da casa); aqui fica a
matemática de conferência que acompanha qualquer nuvem/mesh."""
import math


def scale_from_reference(measured_model_units, real_m):
    if measured_model_units <= 0:
        raise ValueError("medida no modelo deve ser positiva")
    return {"scale_m_per_unit": real_m / measured_model_units,
            "reference_real_m": real_m}


def apply_scale(points, scale):
    return [tuple(c * scale for c in p) for p in points]


def deviation_report(model_points, captured_points):
    """PI-1/AL-3: desvio ponto a ponto (mesma ordem) com RMS e máximo."""
    if len(model_points) != len(captured_points) or not model_points:
        raise ValueError("listas de mesmo tamanho, não vazias")
    devs = [math.dist(a, b) for a, b in zip(model_points, captured_points)]
    rms = math.sqrt(sum(d * d for d in devs) / len(devs))
    return {"count": len(devs), "rms_m": round(rms, 5),
            "max_m": round(max(devs), 5), "mean_m": round(sum(devs) / len(devs), 5),
            "deviations_m": [round(d, 5) for d in devs],
            "note": "erro sempre exibido; sem selo de precisão"}


def cloud_stats(points):
    if not points:
        raise ValueError("nuvem vazia")
    mins = [min(p[i] for p in points) for i in range(3)]
    maxs = [max(p[i] for p in points) for i in range(3)]
    return {"count": len(points), "bbox": mins + maxs,
            "extent_m": [round(maxs[i] - mins[i], 4) for i in range(3)]}


def check_measurements(pairs, tolerance_m):
    """RC-1: confere medidas de trena contra modelo [(nome, modelo, trena)]."""
    rows = [{"name": n, "model_m": m, "tape_m": t,
             "error_m": round(abs(m - t), 4), "ok": abs(m - t) <= tolerance_m}
            for n, m, t in pairs]
    return {"rows": rows, "all_ok": all(r["ok"] for r in rows),
            "tolerance_m": tolerance_m}
