"""Encaixe Harpya: forma + fabricação + sistemas + benchmarks + PLM."""
from .. import benchmarks, config_plm, fabricacao, forma, kernel, sistemas


def avaliar_peca(part, material_source):
    """part: {id,vertices,faces,legs_m,bends,width_m,plies,material{...},
    harness_segments,beam{...}} -> relatório de forma/fabricação/sistemas."""
    v2, f2 = forma.subdivide(part["vertices"], part["faces"], levels=1)
    flat = fabricacao.flat_pattern(part["legs_m"], part["bends"])
    lam = sistemas.laminate(part["plies"]) if part.get("plies") else None
    abd = (sistemas.laminate_abd(part["plies"], **part["material"])
           if part.get("plies") and part.get("material") else None)
    har = sistemas.harness(part["harness_segments"]) if part.get("harness_segments") else None
    bench = None
    if part.get("beam"):
        conv = benchmarks.beam_convergence(**part["beam"])
        bench = {"convergence": conv, "order": benchmarks.convergence_order(conv["rows"]),
                 "ladder": benchmarks.simulation_ladder()}
    cost = fabricacao.part_cost(part.get("mass_kg", 0), part.get("material_brl_kg", 0),
                                part.get("process_hours", 0), part.get("rate_brl_h", 0),
                                source=material_source)
    kernel_report = None
    if part.get("solid"):
        _, _, kernel_report = kernel.solid_to_mesh(
            part["solid"], int(part.get("kernel_resolution", 18)))
    elif part.get("mesh"):
        kernel_report = kernel.mesh_report(part["mesh"]["vertices"],
                                           part["mesh"]["faces"])
    nurbs = None
    if part.get("nurbs"):
        spec = part["nurbs"]
        nurbs = kernel.nurbs_report(
            spec["control_net"], spec.get("degree_u", 3),
            spec.get("degree_v", 3), spec.get("weights"),
            int(spec.get("samples", 9)))
        nurbs = {k: v for k, v in nurbs.items() if k != "mesh"}
    return {"part_id": part["id"], "kernel": kernel_report, "nurbs": nurbs, "mesh": forma.mesh_stats(v2, f2),
            "continuity": forma.continuity_report(v2, f2), "flat_pattern": flat,
            "laminate": lam, "laminate_abd": abd, "harness": har,
            "benchmarks": bench, "cost": cost,
            "note": "ferramenta; veredito/certificação = fabricante/autoridade"}


def dossie_configuracao(parts, bom, assembly, variant=None, serial=None):
    """parts: [(id,nome,rev,massa)]; bom: [(pai,filho,qtd,variantes,s_de,s_ate)]"""
    cm = config_plm.ConfigManager()
    for pid, name, rev, mass in parts:
        cm.add_part(pid, name, rev, mass)
    for parent, child, qty, variants, s_from, s_to in bom:
        cm.add_bom_line(parent, child, qty, variants, s_from, s_to)
    flat = cm.explode(assembly, variant=variant, serial=serial)
    return {"flat_bom": flat, "dossier": cm.dossier(assembly, variant),
            "where_used": {p: cm.where_used_recursive(p) for p in flat}}
