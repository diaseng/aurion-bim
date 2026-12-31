"""Fiação UI/API dos módulos reversa (continuação 2, 30/12/2026).

Rotas/handlers reais sobre os adaptadores e a profundidade — nenhum
handler decorativo: cada rota executa código dos módulos e devolve o
resultado. WSGI puro (stdlib), sem framework; `reversa.server` serve
localmente. Lançamento segurado; Verilastro não antecipado (status
declara segurado, sem billing/dado real); nada publicado.
"""
import io, json
from . import (clash, forma, interop, kernel, kernel_avancado,
               kernel_rodada5, kernel_rodada6, kernel_rodada7, kernel_rodada8,
               kernel_rodada9, kernel_rodada10, kernel_rodada11,
               kernel_rodada12, kernel_rodada13, kernel_rodada14,
               kernel_rodada15, kernel_rodada16, kernel_rodada17,
               kernel_rodada18, kernel_rodada19, kernel_rodada20,
               kernel_rodada21, kernel_rodada22,
               painel,
               profundidade)
from .integracao import aurion, harpya, verilastro

def _req(body, *fields):
    missing = [f for f in fields if body.get(f) is None]
    if missing:
        raise ValueError("campo(s) ausente(s): " + ", ".join(missing))
    return [body[f] for f in fields]

def _aurion_coordenar(body):
    project_id, elements, secret = _req(body, "project_id", "elements", "secret")
    return aurion.coordenar_modelo(
        project_id, elements, secret,
        base_url=body.get("base_url", "https://viewer.local"),
        min_clearance=body.get("min_clearance", 0.05))

def _aurion_clash(body):
    (elements,) = _req(body, "elements")
    report = clash.clash_report(elements, body.get("min_clearance", 0.0))
    fp = [e for e in elements if e.get("footprint") and e.get("z")]
    return {"clash": report, "groups": clash.group_clashes(report),
            "clash_footprint": clash.clash_footprints(fp, body.get("min_clearance", 0.0))
            if len(fp) > 1 else None, "dwg": interop.dwg_status()}

def _aurion_ifc(body):
    project_name, elements = _req(body, "project_name", "elements")
    text = profundidade.write_ifc_geometric(project_name, elements)
    return {"ifc": text, "leitura": profundidade.read_ifc_geometric(text),
            "validacao": interop.validate_step(text),
            "propriedades": interop.read_ifc_properties(text),
            "dwg": interop.dwg_status()}

def _harpya_avaliar(body):
    part, source = _req(body, "part", "material_source")
    result = harpya.avaliar_peca(part, source)
    if part.get("plies") and part.get("material"):
        result["laminate_abd_full"] = profundidade.laminate_abd_full(
            part["plies"], **part["material"])
    return result

def _harpya_laminado(body):
    plies, material = _req(body, "plies", "material")
    result = {"abd_full": profundidade.laminate_abd_full(plies, **material)}
    if body.get("loads") is not None or body.get("strengths") is not None:
        loads, strengths = _req(body, "loads", "strengths")
        result["failure"] = profundidade.laminate_failure(
            plies, loads=loads, strengths=strengths, **material)
    return result

def _harpya_nesting(body):
    parts, sheet_w, sheet_d = _req(body, "parts", "sheet_w", "sheet_d")
    return profundidade.nesting_irregular(
        parts, sheet_w, sheet_d, spacing=body.get("spacing", 0.0),
        allow_rotate=body.get("allow_rotate", True))

def _harpya_subd(body):
    vertices, faces = _req(body, "vertices", "faces")
    levels = int(body.get("levels", 1))
    if not 0 <= levels <= 4:
        raise ValueError("levels entre 0 e 4")
    v, f = forma.subdivide([tuple(p) for p in vertices],
                           [tuple(x) for x in faces], levels)
    obj = profundidade.write_obj(v, f, name=body.get("name", "reversa"))
    back_v, back_f = profundidade.read_obj(obj)
    return {"convergence": profundidade.subd_convergence(vertices, faces, levels),
            "mesh": forma.mesh_stats(v, f),
            "continuity": forma.continuity_report(v, f),
            "curvature": profundidade.curvature_report(v, f),
            "obj": obj, "obj_roundtrip_ok": len(back_v) == len(v)
            and len(back_f) == len(f)}

def _harpya_dossie(body):
    parts, bom, assembly = _req(body, "parts", "bom", "assembly")
    return harpya.dossie_configuracao(parts, bom, assembly,
                                      variant=body.get("variant"),
                                      serial=body.get("serial"))

def _verilastro_fluxo(body):
    documents, changes = _req(body, "documents", "changes")
    return verilastro.fluxo_documental(documents, changes)


def _aurion_clash_solido(body):
    (elements,) = _req(body, "elements")
    return kernel.clash_solids(elements, int(body.get("resolution", 16)),
                               body.get("min_clearance", 0.0))

def _aurion_ifc_brep(body):
    project_name, elements = _req(body, "project_name", "elements")
    text = kernel.write_ifc_brep(project_name, elements,
                                 int(body.get("resolution", 14)))
    return {"ifc": text, "leitura": kernel.read_ifc_brep(text),
            "validacao": interop.validate_step(text),
            "propriedades": interop.read_ifc_properties(text),
            "dwg": interop.dwg_status()}

def _harpya_kernel_solido(body):
    (solid,) = _req(body, "solid")
    verts, faces, report = kernel.solid_to_mesh(
        solid, int(body.get("resolution", 20)))
    result = {"report": report,
              "mesh": {"vertices": [list(v) for v in verts],
                       "faces": [list(f) for f in faces]}}
    if body.get("section") is not None:
        sec = body["section"]
        section = kernel.section_plane(verts, faces, int(sec.get("axis", 2)),
                                       float(sec.get("value", 0.0)))
        section.pop("segment_list", None)
        result["section"] = section
    return result

def _harpya_nurbs(body):
    (control_net,) = _req(body, "control_net")
    return kernel.nurbs_report(control_net, int(body.get("degree_u", 3)),
                               int(body.get("degree_v", 3)),
                               body.get("weights"),
                               int(body.get("samples", 9)))

def _harpya_nesting_angulo(body):
    parts, sheet_w, sheet_d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel.nesting_angulo_livre(
        parts, sheet_w, sheet_d, spacing=body.get("spacing", 0.0),
        angles_deg=body.get("angles_deg"))

def _verilastro_integridade(body):
    documents, changes = _req(body, "documents", "changes")
    chain = verilastro.cadeia_integridade(changes)
    return {"fluxo": verilastro.fluxo_documental(documents, changes),
            "cadeia": chain, "verificacao": verilastro.verificar_cadeia(chain)}


def _aurion_penetracao(body):
    a, b = _req(body, "a", "b")
    return kernel_avancado.penetration_estimate(
        a, b, int(body.get("coarse", 20)), int(body.get("fine", 40)))

def _camera(spec):
    if isinstance(spec, list):
        return spec
    return kernel_avancado.make_camera(
        float(spec["focal_px"]), float(spec.get("cx", 0)),
        float(spec.get("cy", 0)), spec.get("rotation"),
        tuple(spec.get("translation", (0, 0, 0))))

def _aurion_sfm(body):
    p1, p2, c1, c2 = _req(body, "points1", "points2", "camera1", "camera2")
    return kernel_avancado.sfm_partial(
        [tuple(p) for p in p1], [tuple(p) for p in p2],
        _camera(c1), _camera(c2), body.get("tape_reference"))

def _harpya_nesting_multi(body):
    parts, sheet_w, sheet_d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_avancado.nesting_multistart(
        parts, sheet_w, sheet_d, spacing=body.get("spacing", 0.0),
        angles_deg=body.get("angles_deg"),
        shuffles=int(body.get("shuffles", 12)),
        seed=int(body.get("seed", 30)))

def _harpya_casca(body):
    vertices, faces = _req(body, "vertices", "faces")
    return kernel_avancado.repair_shell(
        vertices, faces, float(body.get("weld_tol", 1e-9)),
        bool(body.get("fill_holes", False)))


def _aurion_clash_exato(body):
    a, b = _req(body, "a", "b")
    result = {"obb": kernel_rodada5.obb_clash(a, b)}
    if a.get("type") and b.get("type"):
        result["volume_exato"] = kernel_rodada5.exact_overlap_volume(a, b)
    return result

def _aurion_federacao(body):
    antes, depois = _req(body, "antes", "depois")
    result = {"diff": kernel_rodada5.federacao_diff(
        antes, depois, float(body.get("tol_m", 1e-6)))}
    if body.get("clash_antes") is not None or body.get("clash_depois") is not None:
        ca, cd = _req(body, "clash_antes", "clash_depois")
        result["regressao"] = kernel_rodada5.clash_regressao(ca, cd)
    return result

def _harpya_curvatura(body):
    (net,) = _req(body, "control_net")
    result = {"curvatura": kernel_rodada5.nurbs_curvature(
        net, float(body.get("u", 0.5)), float(body.get("v", 0.5)),
        int(body.get("degree_u", 3)), int(body.get("degree_v", 3)),
        body.get("weights"))}
    if body.get("vertices") is not None:
        vertices, faces = _req(body, "vertices", "faces")
        result["limite_subd"] = kernel_rodada5.catmull_clark_limit(
            vertices, faces)
    return result

def _harpya_nesting_exato(body):
    parts, sheet_w, sheet_d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_rodada5.nesting_exato_retangulos(
        parts, sheet_w, sheet_d, spacing=body.get("spacing", 0.0),
        allow_rotate=body.get("allow_rotate", True))

def _harpya_ifc_superficies(body):
    project_name, faces = _req(body, "project_name", "faces")
    text = kernel_rodada5.write_ifc_superficies(project_name, faces)
    return {"ifc": text, "leitura": kernel_rodada5.read_ifc_superficies(text),
            "dwg": interop.dwg_status()}

def _harpya_varredura(body):
    (kind,) = _req(body, "kind")
    if kind == "pipe":
        points, radius = _req(body, "points", "radius")
        fn = lambda p: kernel_rodada5.pipe_sdf(points, radius, p)
    elif kind == "extrude":
        polygon, z0, z1 = _req(body, "polygon", "z0", "z1")
        fn = lambda p: kernel_rodada5.extruded_polygon_sdf(polygon, z0, z1, p)
    elif kind == "revolve":
        (profile,) = _req(body, "profile_rz")
        fn = lambda p: kernel_rodada5.revolved_profile_sdf(profile, p)
    else:
        raise ValueError(f"kind desconhecido: {kind} (pipe|extrude|revolve)")
    result = {"kind": kind,
              "probes": [{"point": q, "sdf_m": fn(tuple(q)),
                          "inside": fn(tuple(q)) <= 0}
                         for q in body.get("probes", [])]}
    if body.get("bounds") is not None:
        result["volume"] = kernel_rodada5.sample_volume(
            fn, body["bounds"], int(body.get("n", 40)))
    return result


def _aurion_volume_convexo(body):
    a, b = _req(body, "a", "b")
    result = {"intersecao": kernel_rodada6.convex_intersection(a, b)}
    if result["intersecao"]["empty"]:
        result["distancia"] = kernel_rodada6.convex_distance(a, b)
    return result

def _aurion_esfera_caixa(body):
    sphere, box = _req(body, "sphere", "box")
    return kernel_rodada6.sphere_box_volume(
        sphere, box, float(body.get("tol", 1e-11)))

def _harpya_distancia_exata(body):
    a, b = _req(body, "a", "b")
    return kernel_rodada6.convex_distance(a, b)

def _harpya_face_aparada(body):
    project_name, face = _req(body, "project_name", "face")
    text = kernel_rodada6.write_ifc_face_aparada(project_name, face)
    return {"ifc": text,
            "leitura": kernel_rodada6.read_ifc_face_aparada(text),
            "dwg": interop.dwg_status()}


def _aurion_casca_fechada(body):
    project_name, vertices, faces = _req(body, "project_name",
                                         "vertices", "faces")
    text, report = kernel_rodada7.write_ifc_closed_shell(
        project_name, vertices, faces)
    return {"ifc": text, "validacao": report,
            "leitura": kernel_rodada7.read_ifc_closed_shell(text),
            "dwg": interop.dwg_status()}

def _aurion_booleana_nao_convexa(body):
    polygon, z0, z1, other = _req(body, "polygon", "z0", "z1", "other")
    return kernel_rodada7.prism_convex_boolean(polygon, z0, z1, other)

def _harpya_superficie_aparada(body):
    project_name, patch = _req(body, "project_name", "patch")
    text, report = kernel_rodada7.write_ifc_curved_patch(project_name,
                                                         patch)
    return {"ifc": text, "retalho": report,
            "leitura": kernel_rodada7.read_ifc_curved_patch(text),
            "dwg": interop.dwg_status()}

def _harpya_casca_validar(body):
    vertices, faces = _req(body, "vertices", "faces")
    return kernel_rodada7.validate_closed_shell(vertices, faces)


def _harpya_superficie_furo(body):
    project_name, patch = _req(body, "project_name", "patch")
    text, report = kernel_rodada8.write_ifc_curved_patch_holes(
        project_name, patch)
    return {"ifc": text, "retalho": report,
            "leitura": kernel_rodada8.read_ifc_curved_patch_holes(text),
            "dwg": interop.dwg_status()}

def _aurion_sfm_bundle(body):
    result = {}
    if body.get("points1") is not None:
        p1, p2 = _req(body, "points1", "points2")
        result["ransac"] = kernel_rodada8.ransac_fundamental(
            [tuple(p) for p in p1], [tuple(p) for p in p2],
            float(body.get("threshold_px", 1.0)),
            int(body.get("iterations", 300)), int(body.get("seed", 30)))
    if body.get("cameras") is not None:
        cameras, observations, points3d = _req(
            body, "cameras", "observations", "points3d")
        result["bundle"] = kernel_rodada8.bundle_adjustment(
            cameras, observations, points3d,
            int(body.get("bundle_iterations", 30)),
            body.get("tape_reference"),
            body.get("point_prior_sigma_m"),
            body.get("camera_prior_sigma_m"),
            float(body.get("prior_weight_px", 1.0)))
    if not result:
        raise ValueError("declare points1/points2 (RANSAC) e/ou "
                         "cameras/observations/points3d (bundle)")
    return result

def _harpya_nesting_escala(body):
    parts, sheet_w, sheet_d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_rodada8.nesting_escala(
        parts, sheet_w, sheet_d, spacing=body.get("spacing", 0.0),
        allow_rotate=body.get("allow_rotate", True),
        seed=int(body.get("seed", 30)))

def _harpya_dano_laminado(body):
    plies, material, loads, strengths = _req(
        body, "plies", "material", "loads", "strengths")
    return kernel_rodada8.laminate_progressive_damage(
        plies, loads=loads, strengths=strengths,
        degradation=body.get("degradation"),
        source=body.get("source"),
        max_load_factor=float(body.get("max_load_factor", 100.0)),
        stiffness_collapse_ratio=float(
            body.get("stiffness_collapse_ratio", 0.10)),
        **material)


def _aurion_brep_aparado(body):
    project_name, spec = _req(body, "project_name", "spec")
    text, report = kernel_rodada9.write_ifc_trimmed_face(project_name, spec)
    return {"ifc": text, "face": report,
            "leitura": kernel_rodada9.read_ifc_trimmed_face(text)}

def _aurion_dxf(body):
    result = {}
    if body.get("dxf") is not None:
        result["dxf"] = kernel_rodada9.dxf_read(body["dxf"])
    if body.get("dwg_header") is not None:
        result["dwg"] = kernel_rodada9.dwg_signature(body["dwg_header"])
    if not result:
        raise ValueError("declare dxf (ASCII) e/ou dwg_header (assinatura)")
    return result

def _aurion_sfm_calibracao(body):
    result = {}
    if body.get("points3d") is not None:
        p3, p2 = _req(body, "points3d", "points2d")
        result["calibracao"] = kernel_rodada9.camera_calibration_dlt(p3, p2)
    if body.get("distorted") is not None:
        pts, focal, principal = _req(body, "distorted", "focal", "principal")
        result["distorcao"] = kernel_rodada9.undistort_points(
            pts, focal, principal, float(body.get("k1", 0)),
            float(body.get("k2", 0)), float(body.get("p1", 0)),
            float(body.get("p2", 0)))
    if not result:
        raise ValueError("declare points3d/points2d e/ou distorted/focal/principal")
    return result

def _aurion_clash_bvh(body):
    (elements,) = _req(body, "elements")
    return kernel_rodada9.clash_bvh_cde(
        elements, body.get("min_clearance", 0.0), body.get("cde_sequence"),
        body.get("publish_requires_zero_clash", True))

def _harpya_classe_a(body):
    (patch_a,) = _req(body, "patch_a")
    return kernel_rodada9.classe_a_analysis(
        patch_a, body.get("patch_b"), int(body.get("samples", 9)),
        tuple(body.get("light_dir", (0.3, 0.4, 1.0))))

def _harpya_nesting_poligonal(body):
    parts, sheet_w, sheet_d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_rodada9.nesting_poligonal(
        parts, sheet_w, sheet_d, spacing=body.get("spacing", 0.0))

def _harpya_delaminacao(body):
    return kernel_rodada9.delamination_bk(
        g_i=body.get("g_i"), g_ii=body.get("g_ii"),
        g_ic=body.get("g_ic"), g_iic=body.get("g_iic"),
        eta=body.get("eta"), source=body.get("source"),
        load_n=body.get("load_n"), width_m=body.get("width_m"),
        compliance_poly=body.get("compliance_poly"),
        crack_m=body.get("crack_m"),
        steps=int(body.get("steps", 10)),
        crack_step_m=float(body.get("crack_step_m", 0.001)))

def _aurion_seam_brep(body):
    (spec,) = _req(body, "spec")
    return kernel_rodada10.seam_trimmed_face(spec)

def _aurion_casca_mista(body):
    edge_a, edge_b, tol = _req(body, "edge_a", "edge_b", "tolerance_m")
    return kernel_rodada10.mixed_shell_stitch(
        edge_a, edge_b, tol, body.get("normal_a"), body.get("normal_b"),
        int(body.get("samples", 65)))

def _aurion_sfm_denso(body):
    left, right, focal, base = _req(
        body, "left", "right", "focal_px", "baseline_m")
    return kernel_rodada10.dense_stereo(
        left, right, focal, base, int(body.get("max_disparity", 16)),
        int(body.get("window", 5)),
        float(body.get("min_confidence", 0.05)))

def _aurion_bcf(body):
    (issues,) = _req(body, "issues")
    return kernel_rodada10.bcf_package(
        issues, body.get("project_name", "reversa"))

def _harpya_bspline_aparada(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada10.bspline_trimmed_area(
        net, int(body.get("degree_u", 3)), int(body.get("degree_v", 3)),
        body.get("trim"), int(body.get("refine", 3)))

def _harpya_classe_a_fairing(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada10.classe_a_fairing(
        net, int(body.get("iterations", 20)), float(body.get("step", 0.5)))

def _harpya_nesting_nao_convexo(body):
    parts, w, d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_rodada10.nesting_nonconvex(
        parts, w, d, float(body.get("spacing", 0.0)))

def _harpya_fadiga(body):
    return kernel_rodada10.paris_fatigue(
        c=body.get("c"), m=body.get("m"),
        delta_sigma_mpa=body.get("delta_sigma_mpa"),
        geometry_factor_y=body.get("geometry_factor_y"),
        a0_m=body.get("a0_m"), ac_m=body.get("ac_m"),
        source=body.get("source"),
        threshold_dk=body.get("threshold_dk"),
        steps=int(body.get("steps", 10)))

def _aurion_dwg_diagnostico(body):
    return kernel_rodada11.dwg_refusal_diagnostic(
        body.get("header_text"), body.get("header_base64"),
        body.get("size_bytes"))

def _aurion_sfm_feicoes(body):
    a, b = _req(body, "image_a", "image_b")
    return kernel_rodada11.harris_match(
        a, b, float(body.get("threshold_rel", 0.01)),
        int(body.get("max_features", 80)),
        int(body.get("patch_radius", 3)),
        float(body.get("ratio", 0.8)))

def _aurion_mvs(body):
    images, cameras, depths = _req(body, "images", "cameras", "depths")
    return kernel_rodada11.mvs_plane_sweep(
        images, cameras, depths, float(body.get("max_cost", 400.0)))

def _aurion_catalogo(body):
    family, grid = _req(body, "family", "parameter_grid")
    return kernel_rodada11.parametric_catalog(
        family, grid, int(body.get("qty_per_variant", 1)),
        body.get("mass_min_kg"), body.get("mass_max_kg"))

def _harpya_nurbs_livre(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada11.nurbs_free_trimmed(
        net, int(body.get("degree_u", 3)), int(body.get("degree_v", 3)),
        body.get("weights"), body.get("trim"), body.get("trim_curve"),
        int(body.get("trim_samples", 64)), int(body.get("refine", 3)))

def _harpya_classe_a_producao(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada11.classe_a_production(
        net, body.get("pinned"), int(body.get("iterations", 30)),
        float(body.get("step", 0.4)),
        float(body.get("deviation_weight", 0.05)), body.get("patch_b"))

def _harpya_nesting_industrial(body):
    parts, w, d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_rodada11.nesting_industrial(
        parts, w, d, float(body.get("spacing", 0.0)),
        body.get("angles_deg"), int(body.get("seed", 30)),
        int(body.get("restarts", 8)))

def _harpya_fadiga_espectro(body):
    (series,) = _req(body, "series")
    return kernel_rodada11.rainflow_miner(
        series, body.get("sn_c"), body.get("sn_m"), body.get("source"))


def _aurion_dxf_auditoria(body):
    (dxf,) = _req(body, "dxf")
    return kernel_rodada12.dxf_audit(dxf)

def _aurion_mvs_malha(body):
    images, cameras, depths = _req(body, "images", "cameras", "depths")
    return kernel_rodada12.mvs_dense_mesh(
        images, cameras, depths, float(body.get("max_cost", 400.0)),
        float(body.get("consistency_tol", 30.0)),
        float(body.get("max_depth_jump_m", 1.0)))

def _aurion_catalogo_intercambio(body):
    family, grid = _req(body, "family", "parameter_grid")
    return kernel_rodada12.catalog_exchange(
        family, grid, int(body.get("qty_per_variant", 1)))

def _aurion_bcf_validacao(body):
    (issues,) = _req(body, "issues")
    return kernel_rodada12.bcf_validate(
        issues, body.get("project_name", "reversa"))

def _harpya_costura_nurbs(body):
    a, b = _req(body, "net_a", "net_b")
    return kernel_rodada12.nurbs_stitch(
        a, b, int(body.get("degree_u", 3)), int(body.get("degree_v", 3)),
        body.get("weights_a"), body.get("weights_b"),
        float(body.get("tolerance_m", 1e-6)), int(body.get("samples", 33)))

def _harpya_classe_a_highlight(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada12.classe_a_highlight(
        net, tuple(body.get("light_dir", (0.3, 0.4, 1.0))),
        int(body.get("bands", 8)))

def _harpya_nesting_common(body):
    parts, w, d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_rodada12.nesting_common_remnant(
        parts, w, d, int(body.get("seed", 30)),
        int(body.get("restarts", 8)))

def _harpya_fadiga_validacao(body):
    (pts,) = _req(body, "test_points")
    return kernel_rodada12.fatigue_validation(
        body.get("sn_c"), body.get("sn_m"), body.get("source"), pts)

def _aurion_dxf_blocos(body):
    (dxf,) = _req(body, "dxf")
    return kernel_rodada13.dxf_expand_blocks(dxf)

def _aurion_mvs_atlas(body):
    images, cameras, depths = _req(body, "images", "cameras", "depths")
    return kernel_rodada13.mvs_uv_atlas(
        images, cameras, depths, int(body.get("atlas_px", 1024)),
        float(body.get("gutter_px", 2)))

def _aurion_catalogo_diff(body):
    family, ga, gb = _req(body, "family", "grid_a", "grid_b")
    return kernel_rodada13.catalog_diff(
        family, ga, gb, int(body.get("qty_per_variant", 1)))

def _aurion_ids(body):
    elements, reqs = _req(body, "elements", "requirements")
    return kernel_rodada13.ids_check(elements, reqs)

def _harpya_casca_costura(body):
    (patches,) = _req(body, "patches")
    return kernel_rodada13.nurbs_sew_shell(
        patches, int(body.get("degree_u", 3)),
        int(body.get("degree_v", 3)),
        float(body.get("tolerance_m", 1e-6)),
        int(body.get("samples", 17)))

def _harpya_classe_a_arrasto(body):
    net, point, delta = _req(body, "control_net", "point", "delta")
    return kernel_rodada13.classe_a_drag(
        net, point, delta, int(body.get("iterations", 50)),
        float(body.get("step", 0.5)),
        float(body.get("deviation_weight", 0.05)))

def _harpya_nesting_bb(body):
    parts, w = _req(body, "parts", "strip_w")
    return kernel_rodada13.nesting_branch_bound(
        parts, w, bool(body.get("allow_rotation", True)))

def _harpya_dano_validacao(body):
    (pts,) = _req(body, "test_points")
    return kernel_rodada13.damage_validation(body.get("source"), pts)

def _aurion_dxf_avancado(body):
    (dxf,) = _req(body, "dxf")
    return kernel_rodada14.dxf_advanced_entities(dxf)

def _aurion_uv_harmonico(body):
    verts, faces = _req(body, "vertices", "faces")
    return kernel_rodada14.harmonic_uv(
        verts, faces, int(body.get("iterations", 4000)))

def _aurion_catalogo_licenca(body):
    (entries,) = _req(body, "entries")
    return kernel_rodada14.catalog_license_gate(
        entries, body.get("as_of", "2026-12-30"),
        body.get("allowed_licenses"))

def _aurion_clash_intervalo(body):
    (elements,) = _req(body, "elements")
    return kernel_rodada14.clash_interval_certified(
        elements, float(body.get("clearance_m", 0.0)))

def _harpya_ssi_plano(body):
    net, point, normal = _req(body, "control_net", "plane_point",
                              "plane_normal")
    return kernel_rodada14.nurbs_plane_intersection(
        net, point, normal, int(body.get("degree_u", 3)),
        int(body.get("degree_v", 3)), int(body.get("grid", 41)))

def _harpya_classe_a_render(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada14.classe_a_render_svg(
        net, float(body.get("azimuth_deg", 35.0)),
        float(body.get("elevation_deg", 25.0)),
        int(body.get("samples", 17)), int(body.get("bands", 8)))

def _harpya_nesting_defeitos(body):
    parts, w, d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_rodada14.nesting_defects_grain(
        parts, w, d, body.get("defects"),
        float(body.get("kerf_m", 0.0)), int(body.get("seed", 30)),
        int(body.get("restarts", 12)))

def _harpya_weibull(body):
    (times,) = _req(body, "failure_times")
    return kernel_rodada14.weibull_reliability(
        body.get("source"), times, body.get("censored_times"))


def _aurion_dxf_roundtrip(body):
    (entities,) = _req(body, "entities")
    return kernel_rodada15.dxf_write_roundtrip(
        entities, body.get("dwg_header"))

def _aurion_catalogo_dependencias(body):
    (entries,) = _req(body, "entries")
    return kernel_rodada15.catalog_dependency_gate(
        entries, body.get("revoked_skus"),
        body.get("as_of", "2026-12-30"))

def _aurion_atlas_multicarta(body):
    verts, faces = _req(body, "vertices", "faces")
    return kernel_rodada15.uv_atlas_multichart(
        verts, faces, int(body.get("atlas_px", 1024)),
        float(body.get("padding_px", 4)))

def _aurion_clash_triangulos(body):
    (elements,) = _req(body, "elements")
    return kernel_rodada15.triangle_clash_exact(elements)

def _harpya_ssi_superficies(body):
    net_a, net_b = _req(body, "net_a", "net_b")
    return kernel_rodada15.nurbs_ssi_surface_surface(
        net_a, net_b, int(body.get("grid", 21)))

def _harpya_classe_a_interativa(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada15.classe_a_interactive_html(
        net, body.get("drag_point"), body.get("drag_delta"))

def _harpya_nesting_retalhos(body):
    parts, w, d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_rodada15.nesting_remnants(
        parts, w, d, body.get("remnants"),
        float(body.get("kerf_m", 0.0)),
        float(body.get("min_remnant_m", 0.1)))

def _harpya_casca_volume(body):
    (patches,) = _req(body, "patches")
    return kernel_rodada15.shell_volume_convergence(
        patches, int(body.get("samples", 9)))


def _aurion_dwg_migracao(body):
    return kernel_rodada16.dwg_migration_diagnosis(
        body.get("header_text"), body.get("header_base64"),
        body.get("file_size_bytes"))

def _aurion_catalogo_orcamento(body):
    entries, budget = _req(body, "entries", "budget_brl")
    return kernel_rodada16.catalog_budget_optimizer(entries, budget)

def _aurion_clash_folga(body):
    (elements,) = _req(body, "elements")
    return kernel_rodada16.clash_clearance_certificate(
        elements, float(body.get("clearance_m", 0.0)))

def _aurion_brep_cura(body):
    verts, faces = _req(body, "vertices", "faces")
    return kernel_rodada16.brep_shell_healing(
        verts, faces, float(body.get("tolerance_m", 1e-6)))

def _harpya_ssi_ramos(body):
    net_a, net_b = _req(body, "net_a", "net_b")
    return kernel_rodada16.nurbs_ssi_branch_certificate(
        net_a, net_b, int(body.get("grid", 21)))

def _harpya_classe_a_webgl(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada16.classe_a_webgl_shader(
        net, int(body.get("bands", 8)))

def _harpya_nesting_escala_cert(body):
    parts, w, d = _req(body, "parts", "sheet_w", "sheet_d")
    return kernel_rodada16.nesting_scale_certificate(
        parts, w, d, float(body.get("kerf_m", 0.0)))

def _harpya_face_furos(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada16.nurbs_trimmed_face_holes(
        net, body.get("holes_uv"), int(body.get("grid", 100)))

def _aurion_dwg_lote(body):
    (files,) = _req(body, "files")
    return kernel_rodada17.dwg_batch_migration_audit(files)

def _aurion_catalogo_pareto(body):
    entries, budgets = _req(body, "entries", "budgets_brl")
    return kernel_rodada17.catalog_pareto_frontier(entries, budgets)

def _aurion_clash_varredura(body):
    moving, vel, static, dur = _req(
        body, "moving_box", "velocity_m_s", "static_box", "duration_s")
    return kernel_rodada17.clash_sweep_continuous(
        moving, vel, static, dur, float(body.get("clearance_m", 0.0)))

def _aurion_booleana_caixas(body):
    a, b = _req(body, "boxes_a", "boxes_b")
    return kernel_rodada17.brep_boolean_boxes_exact(
        a, b, body.get("operation", "union"))

def _harpya_offset(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada17.nurbs_offset_certificate(
        net, body.get("offset_m", 0.1), int(body.get("samples", 9)))

def _harpya_g2_pente(body):
    a, b = _req(body, "net_a", "net_b")
    return kernel_rodada17.classe_a_g2_comb_certificate(
        a, b, int(body.get("samples", 9)))

def _harpya_nesting_faixa(body):
    parts, width = _req(body, "parts", "strip_width_m")
    return kernel_rodada17.nesting_strip_exact(
        parts, width, float(body.get("kerf_m", 0.0)))

def _harpya_filete(body):
    return kernel_rodada17.fillet_rolling_ball_planes(
        body.get("dihedral_deg", 90), body.get("radius_m", 0.05),
        body.get("edge_length_m", 1.0))


def _aurion_layout(body):
    w, d, uw, ud = _req(body, "site_w_m", "site_d_m", "unit_w_m",
                        "unit_d_m")
    return kernel_rodada18.generative_layout(
        w, d, uw, ud, body.get("setback_m", 0.0), body.get("keepouts"),
        body.get("max_units"))

def _aurion_cronograma(body):
    (tasks,) = _req(body, "tasks")
    return kernel_rodada18.schedule_risk(
        tasks, int(body.get("trials", 2000)), int(body.get("seed", 30)))

def _aurion_quantitativo(body):
    (elements,) = _req(body, "elements")
    return kernel_rodada18.quantity_takeoff(
        elements, body.get("waste_factor", 0.0), body.get("unit_prices"),
        body.get("price_source"))

def _aurion_avanco(body):
    planned, observed = _req(body, "planned_pct", "observed_pct")
    return kernel_rodada18.progress_vs_plan(
        planned, observed, body.get("budget_brl"),
        body.get("actual_cost_brl"), body.get("planned_days"),
        body.get("elapsed_days"))

def _harpya_surrogate(body):
    samples, candidates = _req(body, "samples", "candidates")
    return kernel_rodada18.surrogate_triage(
        samples, candidates, body.get("solver_values"),
        int(body.get("top_k", 3)), body.get("power", 2.0))

def _harpya_validacao_config(body):
    (config,) = _req(body, "config")
    return kernel_rodada18.config_validation(config)

def _harpya_manutencao(body):
    (series,) = _req(body, "series")
    return kernel_rodada18.predictive_maintenance(
        series, body.get("threshold"), int(body.get("window", 10)),
        body.get("z_limit", 3.0))

def _verilastro_agente(body):
    steps, allowlist = _req(body, "steps", "allowlist")
    return kernel_rodada18.agent_allowlist_plan(steps, allowlist)


def _aurion_dwg_cabecalho(body):
    (header,) = _req(body, "header")
    return kernel_rodada19.dwg_header_diagnostic(
        header, body.get("file_size_bytes"), body.get("filename"))

def _aurion_brep_auditoria(body):
    (faces,) = _req(body, "faces")
    return kernel_rodada19.brep_shell_audit(faces, body.get("vertex_count"))

def _aurion_catalogo_licenca_sinapi(body):
    (items,) = _req(body, "items")
    return kernel_rodada19.catalog_license_gate(items)

def _aurion_diff_revisoes(body):
    a, b = _req(body, "revision_a", "revision_b")
    return kernel_rodada19.revision_diff_audit(a, b)

def _harpya_classe_a_reflexo(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada19.class_a_highlight_lines(
        net, int(body.get("samples", 9)), int(body.get("stripes", 12)),
        tuple(body.get("view_dir", (0.0, 0.0, 1.0))))

def _harpya_nesting_guilhotina(body):
    parts, w, d = _req(body, "parts", "sheet_w_m", "sheet_d_m")
    return kernel_rodada19.nesting_guillotine_certificate(
        parts, w, d, float(body.get("kerf_m", 0.0)),
        bool(body.get("allow_rotation", True)))

def _harpya_surrogate_gp(body):
    samples, candidates = _req(body, "samples", "candidates")
    return kernel_rodada19.surrogate_gp_uncertainty(
        samples, candidates, body.get("length_scale", 1.0),
        body.get("noise", 1e-6))

def _verilastro_mcp_manifesto(body):
    tools, allowlist = _req(body, "tools", "allowlist")
    return kernel_rodada19.mcp_tool_manifest(tools, allowlist)

def _aurion_brep_tolerancia(body):
    (edges,) = _req(body, "edges")
    return kernel_rodada20.brep_tolerance_stack_audit(
        edges, body.get("tolerance_m", 1e-4))

def _aurion_saude_modelo(body):
    (elements,) = _req(body, "elements")
    return kernel_rodada20.model_health_scorecard(
        elements, body.get("required_fields"))

def _aurion_icp_nuvem(body):
    source, target = _req(body, "source", "target")
    return kernel_rodada20.pointcloud_registration_icp(
        source, target, int(body.get("iterations", 20)))

def _aurion_substituicao_catalogo(body):
    original, substitute = _req(body, "original", "substitute")
    return kernel_rodada20.catalog_substitution_gate(
        original, substitute, body.get("dim_tolerance_m", 0.005))

def _harpya_classe_a_isofotas(body):
    (net,) = _req(body, "control_net")
    return kernel_rodada20.class_a_isophote_bands(
        net, int(body.get("samples", 9)),
        tuple(body.get("light_dir", (0.0, 0.0, 1.0))),
        body.get("band_deg", 10.0))

def _harpya_nesting_sequencia_corte(body):
    (placements,) = _req(body, "placements")
    return kernel_rodada20.nesting_cut_sequence_estimate(
        placements, body.get("kerf_m", 0.0),
        body.get("cut_speed_m_min"), body.get("pierce_seconds"))

def _harpya_aprendizado_ativo(body):
    samples, candidates = _req(body, "samples", "candidates")
    return kernel_rodada20.surrogate_active_learning_plan(
        samples, candidates, int(body.get("budget", 3)))

def _verilastro_mcp_replay(body):
    manifest, events = _req(body, "manifest", "events")
    return kernel_rodada20.mcp_session_replay_audit(manifest, events)


def _aurion_brep_healing(body):
    vertices, faces = _req(body, "vertices", "faces")
    return kernel_rodada21.brep_healing_plan(
        vertices, faces, body.get("weld_tolerance_m", 1e-4))

def _harpya_ssi_esfera_plano(body):
    points, center, radius, normal, offset = _req(
        body, "points", "sphere_center", "sphere_radius_m",
        "plane_normal", "plane_offset_m")
    return kernel_rodada21.ssi_sphere_plane_refine(
        points, center, radius, normal, offset,
        int(body.get("iterations", 20)))

def _harpya_nesting_verificar_certificado(body):
    placements, w, d = _req(body, "placements", "sheet_w_m", "sheet_d_m")
    return kernel_rodada21.nesting_certificate_verify(
        placements, w, d, body.get("kerf_m", 0.0),
        body.get("claimed_utilization"))

def _harpya_classe_a_pente(body):
    (points,) = _req(body, "control_points")
    return kernel_rodada21.class_a_curvature_comb(
        points, int(body.get("samples", 17)))

def _aurion_dwg_assinatura(body):
    (header_hex,) = _req(body, "header_hex")
    return kernel_rodada21.dwg_signature_diagnosis(
        header_hex, body.get("size_bytes"))

def _aurion_catalogo_compatibilidade(body):
    installed, candidate = _req(body, "installed", "candidate")
    return kernel_rodada21.catalog_version_compatibility_gate(
        installed, candidate)

def _verilastro_mcp_transacao(body):
    steps, allowlist = _req(body, "steps", "allowlist")
    return kernel_rodada21.mcp_transaction_plan(steps, allowlist)

def _harpya_surrogate_conformal(body):
    residuals, prediction = _req(body, "residuals", "prediction")
    return kernel_rodada21.surrogate_conformal_interval(
        residuals, prediction, body.get("alpha", 0.1))


def _aurion_brep_healing_executar(body):
    vertices, faces = _req(body, "vertices", "faces")
    return kernel_rodada22.brep_healing_execute_mesh(
        vertices, faces, body.get("weld_tolerance_m", 1e-4))

def _harpya_ssi_cilindro_plano(body):
    points, ap, ad, radius, normal, offset = _req(
        body, "points", "axis_point", "axis_direction", "radius_m",
        "plane_normal", "plane_offset_m")
    return kernel_rodada22.ssi_cylinder_plane_refine(
        points, ap, ad, radius, normal, offset,
        int(body.get("iterations", 30)))

def _harpya_nesting_retalho_maximo(body):
    placements, w, d = _req(body, "placements", "sheet_w_m", "sheet_d_m")
    return kernel_rodada22.nesting_remnant_maximal_rectangles(
        placements, w, d, body.get("min_w_m", 0.0),
        body.get("min_d_m", 0.0))

def _harpya_classe_a_g2(body):
    curve_a, curve_b = _req(body, "curve_a", "curve_b")
    return kernel_rodada22.class_a_g2_join_audit(
        curve_a, curve_b, body.get("gap_tol_m", 1e-6),
        body.get("angle_tol_deg", 0.5), body.get("kappa_tol_1_m", 0.05))

def _aurion_dwg_inventario_risco(body):
    (files,) = _req(body, "files")
    return kernel_rodada22.dwg_inventory_risk_gate(files)

def _aurion_catalogo_sinapi_quarentena(body):
    items, reference = _req(body, "items", "reference")
    return kernel_rodada22.catalog_sinapi_quarantine_compare(
        items, reference, body.get("divergence_tol_pct", 20.0))

def _verilastro_mcp_idempotencia(body):
    (steps,) = _req(body, "steps")
    return kernel_rodada22.mcp_idempotency_audit(steps)

def _harpya_surrogate_loo(body):
    (samples,) = _req(body, "samples")
    return kernel_rodada22.surrogate_loo_validation(
        samples, body.get("power", 2.0))


# (método, caminho, produto, descrição, handler|None p/ páginas)
ROUTES = [
    ("GET", "/", None, "índice dos painéis", None),
    ("GET", "/api/health", None, "saúde + limites declarados", None),
    ("GET", "/api/routes", None, "lista de rotas reais", None),
    ("GET", "/painel/aurion", "aurion", "painel Aurion", None),
    ("GET", "/painel/harpya", "harpya", "painel Harpya", None),
    ("GET", "/painel/verilastro", "verilastro", "painel Verilastro", None),
    ("POST", "/api/aurion/coordenar", "aurion",
     "clash→CDE→gate→viewer→IFC/DXF", _aurion_coordenar),
    ("POST", "/api/aurion/clash", "aurion", "clash bbox+footprint", _aurion_clash),
    ("POST", "/api/aurion/ifc-geometrico", "aurion",
     "IFC extrudado + leitura", _aurion_ifc),
    ("POST", "/api/harpya/avaliar-peca", "harpya",
     "forma/fabricação/sistemas/custo + ABD", _harpya_avaliar),
    ("POST", "/api/harpya/laminado", "harpya",
     "ABD completo + falha declarada", _harpya_laminado),
    ("POST", "/api/harpya/nesting-irregular", "harpya",
     "nesting poligonal côncavo", _harpya_nesting),
    ("POST", "/api/harpya/subd", "harpya",
     "SubD convergência/curvatura/OBJ", _harpya_subd),
    ("POST", "/api/harpya/dossie", "harpya", "BOM/dossiê por configuração",
     _harpya_dossie),
    ("POST", "/api/verilastro/fluxo-documental", "verilastro",
     "CDE + mudança com aprovador (segurado)", _verilastro_fluxo),
    ("POST", "/api/aurion/clash-solido", "aurion",
     "clash sólido de malha BVH (mesh/solid CSG)", _aurion_clash_solido),
    ("POST", "/api/aurion/ifc-brep", "aurion",
     "IFC faceted B-rep (casca fechada) + leitura", _aurion_ifc_brep),
    ("POST", "/api/harpya/kernel-solido", "harpya",
     "SDF/CSG -> malha, volume/área/Euler, corte", _harpya_kernel_solido),
    ("POST", "/api/harpya/nurbs", "harpya",
     "B-spline/NURBS: área, desvio, curvatura", _harpya_nurbs),
    ("POST", "/api/harpya/nesting-angulo", "harpya",
     "nesting poligonal com ângulos livres", _harpya_nesting_angulo),
    ("POST", "/api/verilastro/integridade", "verilastro",
     "cadeia de integridade documental (segurado)", _verilastro_integridade),
    ("POST", "/api/aurion/penetracao", "aurion",
     "penetração volumétrica estimada (voxel/SDF, 2 resoluções)",
     _aurion_penetracao),
    ("POST", "/api/aurion/sfm-parcial", "aurion",
     "SfM parcial: F 8 pontos + triangulação + escala trena", _aurion_sfm),
    ("POST", "/api/harpya/nesting-multistart", "harpya",
     "nesting multi-start determinístico + fibra + retalho",
     _harpya_nesting_multi),
    ("POST", "/api/harpya/casca-facetada", "harpya",
     "validar/reparar casca facetada (orientação, borda)", _harpya_casca),
    ("POST", "/api/aurion/clash-exato", "aurion",
     "clash exato OBB SAT + MTV + volume exato caixa/esfera",
     _aurion_clash_exato),
    ("POST", "/api/aurion/federacao-diff", "aurion",
     "diff de revisões federadas + regressão de clash", _aurion_federacao),
    ("POST", "/api/harpya/nurbs-curvatura", "harpya",
     "curvatura NURBS analítica + limite Catmull-Clark", _harpya_curvatura),
    ("POST", "/api/harpya/nesting-exato", "harpya",
     "nesting retangular exato pequeno (ótimo provado)",
     _harpya_nesting_exato),
    ("POST", "/api/harpya/ifc-superficies", "harpya",
     "IFC superfícies analíticas (sem aparo) + leitura",
     _harpya_ifc_superficies),
    ("POST", "/api/harpya/varredura", "harpya",
     "SDF tubo varrido/extrusão/revolução + volume amostrado",
     _harpya_varredura),
    ("POST", "/api/aurion/volume-convexo", "aurion",
     "volume exato interseção convexos/OBB girada (clipping) + distância",
     _aurion_volume_convexo),
    ("POST", "/api/aurion/esfera-caixa", "aurion",
     "volume esfera×caixa/OBB parcial (Simpson declarado) + folga exata",
     _aurion_esfera_caixa),
    ("POST", "/api/harpya/distancia-exata", "harpya",
     "distância euclidiana exata entre convexos + testemunhas",
     _harpya_distancia_exata),
    ("POST", "/api/harpya/face-aparada-ifc", "harpya",
     "IFC4 face planar aparada validada (bound + furo) + leitura",
     _harpya_face_aparada),
    ("POST", "/api/aurion/casca-fechada-ifc", "aurion",
     "IFC4 casca fechada planar costurada (Euler/manifold) + leitura",
     _aurion_casca_fechada),
    ("POST", "/api/aurion/booleana-nao-convexa", "aurion",
     "booleana exata prisma não convexo × convexo (ear clipping)",
     _aurion_booleana_nao_convexa),
    ("POST", "/api/harpya/superficie-aparada-ifc", "harpya",
     "IFC4 retalho cilíndrico/esférico aparado, área exata + leitura",
     _harpya_superficie_aparada),
    ("POST", "/api/harpya/casca-fechada-validar", "harpya",
     "validar casca fechada (costura/Euler/gênero/volume)",
     _harpya_casca_validar),
    ("POST", "/api/harpya/superficie-furo-ifc", "harpya",
     "IFC4 retalho cilíndrico/esférico com furos, área exata + leitura",
     _harpya_superficie_furo),
    ("POST", "/api/aurion/sfm-bundle", "aurion",
     "SfM RANSAC (F+Sampson) + bundle adjustment poses/estrutura",
     _aurion_sfm_bundle),
    ("POST", "/api/harpya/nesting-escala", "harpya",
     "nesting retangular em escala multi-chapa + gap certificado",
     _harpya_nesting_escala),
    ("POST", "/api/harpya/dano-laminado", "harpya",
     "dano progressivo de laminado (ply discount, FPF→colapso)",
     _harpya_dano_laminado),
    ("POST", "/api/aurion/brep-aparado-geral", "aurion",
     "IFC4 bound poligonal arbitrário cilindro/esfera, área exata Green",
     _aurion_brep_aparado),
    ("POST", "/api/aurion/dxf-leitura", "aurion",
     "DXF ASCII documentado + assinatura DWG (binário fora)", _aurion_dxf),
    ("POST", "/api/aurion/sfm-calibracao", "aurion",
     "calibração DLT K/R/centro + distorção Brown", _aurion_sfm_calibracao),
    ("POST", "/api/aurion/clash-bvh-cde", "aurion",
     "clash federado BVH + issues BCF + gate CDE", _aurion_clash_bvh),
    ("POST", "/api/harpya/classe-a", "harpya",
     "Classe-A análise: curvatura/fairness/G0-G1-G2/isófotas",
     _harpya_classe_a),
    ("POST", "/api/harpya/nesting-poligonal", "harpya",
     "nesting poligonal convexo em escala + gap certificado",
     _harpya_nesting_poligonal),
    ("POST", "/api/harpya/delaminacao", "harpya",
     "delaminação Benzeggagh-Kenane declarado", _harpya_delaminacao),
    ("POST", "/api/aurion/seam-brep", "aurion",
     "bound cilindro/esfera cruzando seam + volta completa, área exata",
     _aurion_seam_brep),
    ("POST", "/api/aurion/casca-mista-costura", "aurion",
     "costura casca mista plano+curvo: gap amostrado + tolerância",
     _aurion_casca_mista),
    ("POST", "/api/aurion/sfm-denso", "aurion",
     "estéreo denso SAD: disparidade/profundidade/confiança",
     _aurion_sfm_denso),
    ("POST", "/api/aurion/bcf-pacote", "aurion",
     "pacote BCF zip/XML (subconjunto) escrita + releitura", _aurion_bcf),
    ("POST", "/api/harpya/bspline-aparada", "harpya",
     "superfície B-spline aparada: área Gauss + delta refinamento",
     _harpya_bspline_aparada),
    ("POST", "/api/harpya/classe-a-fairing", "harpya",
     "Classe-A fairing iterativo, borda fixa, energia antes/depois",
     _harpya_classe_a_fairing),
    ("POST", "/api/harpya/nesting-nao-convexo", "harpya",
     "nesting não convexo bottom-left + gap certificado",
     _harpya_nesting_nao_convexo),
    ("POST", "/api/harpya/fadiga-paris", "harpya",
     "fadiga Paris analítica declarada (fonte obrigatória)",
     _harpya_fadiga),
    ("POST", "/api/aurion/dwg-diagnostico", "aurion",
     "DWG: diagnóstico de assinatura + recusa nomeada (sem parse)",
     _aurion_dwg_diagnostico),
    ("POST", "/api/aurion/sfm-feicoes", "aurion",
     "feições Harris + casamento mútuo com ratio test",
     _aurion_sfm_feicoes),
    ("POST", "/api/aurion/mvs-multivista", "aurion",
     "MVS plane-sweep multi-vista: profundidade/confiança",
     _aurion_mvs),
    ("POST", "/api/aurion/catalogo-parametrico", "aurion",
     "catálogo paramétrico original: variantes/BOM/recusas",
     _aurion_catalogo),
    ("POST", "/api/harpya/nurbs-livre-aparada", "harpya",
     "NURBS racional aparada por curva B-spline livre (u,v)",
     _harpya_nurbs_livre),
    ("POST", "/api/harpya/classe-a-producao", "harpya",
     "Classe-A passo interativo: pinned/desvio/highlight",
     _harpya_classe_a_producao),
    ("POST", "/api/harpya/nesting-industrial", "harpya",
     "nesting ângulos livres + kerf + multi-restart + gap",
     _harpya_nesting_industrial),
    ("POST", "/api/harpya/fadiga-espectro", "harpya",
     "rainflow + dano de Miner (S-N declarada, fonte obrigatória)",
     _harpya_fadiga_espectro),
    ("POST", "/api/aurion/dxf-auditoria", "aurion",
     "DXF ASCII: camadas/unidades/suportado nomeado/prontidão",
     _aurion_dxf_auditoria),
    ("POST", "/api/aurion/mvs-malha-densa", "aurion",
     "MVS seleção de vistas/oclusão + malha densa cor por vértice",
     _aurion_mvs_malha),
    ("POST", "/api/aurion/catalogo-intercambio", "aurion",
     "catálogo CSV+manifesto SHA-256 com reimportação conferida",
     _aurion_catalogo_intercambio),
    ("POST", "/api/aurion/bcf-validacao", "aurion",
     "BCF validação profunda GUID/câmera/status (sem certificação)",
     _aurion_bcf_validacao),
    ("POST", "/api/harpya/costura-nurbs", "harpya",
     "costura NURBS: gap amostrado, ângulo G1, tolerância sugerida",
     _harpya_costura_nurbs),
    ("POST", "/api/harpya/classe-a-highlight", "harpya",
     "Classe-A highlight/zebra como dados SVG + pente de curvatura",
     _harpya_classe_a_highlight),
    ("POST", "/api/harpya/nesting-common-line", "harpya",
     "nesting common-line exato + maior remanescente retangular",
     _harpya_nesting_common),
    ("POST", "/api/harpya/fadiga-validacao", "harpya",
     "fadiga: previsto×observado declarado, resíduo log10/fator 2",
     _harpya_fadiga_validacao),
    ("POST", "/api/aurion/dxf-blocos", "aurion",
     "DXF expansão de blocos INSERT escala/rotação/aninhado",
     _aurion_dxf_blocos),
    ("POST", "/api/aurion/mvs-atlas-uv", "aurion",
     "MVS atlas UV: cartas/prateleiras/distorção medida",
     _aurion_mvs_atlas),
    ("POST", "/api/aurion/catalogo-diff", "aurion",
     "catálogo diff de versões + compatibilidade nomeada",
     _aurion_catalogo_diff),
    ("POST", "/api/aurion/ids-requisitos", "aurion",
     "requisitos de propriedade tipo IDS (sem certificação)",
     _aurion_ids),
    ("POST", "/api/harpya/casca-nurbs-costura", "harpya",
     "casca NURBS multi-retalho: costura/Euler/arestas livres",
     _harpya_casca_costura),
    ("POST", "/api/harpya/classe-a-arrasto", "harpya",
     "Classe-A arrasto interativo + fairing restrito medido",
     _harpya_classe_a_arrasto),
    ("POST", "/api/harpya/nesting-branch-bound", "harpya",
     "nesting branch-and-bound com certificado no espaço declarado",
     _harpya_nesting_bb),
    ("POST", "/api/harpya/dano-validacao", "harpya",
     "dano: início de delaminação previsto×observado declarado",
     _harpya_dano_validacao),
    ("POST", "/api/aurion/dxf-entidades-avancadas", "aurion",
     "DXF ARC/ELLIPSE/SPLINE/HATCH/MINSERT/ATTRIB (DWG fora)",
     _aurion_dxf_avancado),
    ("POST", "/api/aurion/mvs-uv-harmonico", "aurion",
     "parametrização harmônica UV cotangente + distorção medida",
     _aurion_uv_harmonico),
    ("POST", "/api/aurion/catalogo-licenca-gate", "aurion",
     "gate licença/proveniência catálogo (recusa nomeada)",
     _aurion_catalogo_licenca),
    ("POST", "/api/aurion/clash-intervalo-certificado", "aurion",
     "clash por intervalos: livre garantido/definitivo/possível",
     _aurion_clash_intervalo),
    ("POST", "/api/harpya/nurbs-intersecao-plano", "harpya",
     "SSI plano×NURBS marching squares + Newton, resíduo medido",
     _harpya_ssi_plano),
    ("POST", "/api/harpya/classe-a-render-svg", "harpya",
     "Classe-A renderizada SVG painter/Lambert/zebra",
     _harpya_classe_a_render),
    ("POST", "/api/harpya/nesting-defeitos-grao", "harpya",
     "nesting defeitos de chapa + grão travado + kerf + gap",
     _harpya_nesting_defeitos),
    ("POST", "/api/harpya/confiabilidade-weibull", "harpya",
     "Weibull MLE com censura declarada (fonte obrigatória)",
     _harpya_weibull),
    ("POST", "/api/aurion/dxf-roundtrip", "aurion",
     "escritor DXF ASCII + round-trip certificado (DWG recusado)",
     _aurion_dxf_roundtrip),
    ("POST", "/api/aurion/catalogo-dependencias", "aurion",
     "catálogo dependências/revogação/licença efetiva propagada",
     _aurion_catalogo_dependencias),
    ("POST", "/api/aurion/mvs-atlas-multicarta", "aurion",
     "atlas UV multi-carta bleed/mip, distorção medida",
     _aurion_atlas_multicarta),
    ("POST", "/api/aurion/clash-triangulos-exato", "aurion",
     "clash exato triângulo×triângulo (segmento de interseção)",
     _aurion_clash_triangulos),
    ("POST", "/api/harpya/nurbs-ssi-superficies", "harpya",
     "SSI superfície×superfície NURBS Gauss-Newton, resíduo medido",
     _harpya_ssi_superficies),
    ("POST", "/api/harpya/classe-a-interativa-html", "harpya",
     "Classe-A interativa HTML/JS arrastável gerada + prova fairing",
     _harpya_classe_a_interativa),
    ("POST", "/api/harpya/nesting-retalhos", "harpya",
     "nesting com inventário de retalhos reutilizáveis",
     _harpya_nesting_retalhos),
    ("POST", "/api/harpya/casca-volume-convergencia", "harpya",
     "casca NURBS fechada volume/Euler em duas resoluções",
     _harpya_casca_volume),
    ("POST", "/api/aurion/dwg-migracao-diagnostico", "aurion",
     "DWG diagnóstico de assinatura + plano de migração (sem parse)",
     _aurion_dwg_migracao),
    ("POST", "/api/aurion/catalogo-orcamento-otimo", "aurion",
     "catálogo licenciado: ótimo exato sob orçamento/conflitos",
     _aurion_catalogo_orcamento),
    ("POST", "/api/aurion/clash-folga-certificada", "aurion",
     "clash certificado de folga sob incerteza declarada",
     _aurion_clash_folga),
    ("POST", "/api/aurion/brep-casca-cura", "aurion",
     "cura de casca B-rep: soldagem/orientação/manifold/Euler",
     _aurion_brep_cura),
    ("POST", "/api/harpya/ssi-ramos-certificado", "harpya",
     "SSI ramos + singularidade nomeada + resíduo certificado",
     _harpya_ssi_ramos),
    ("POST", "/api/harpya/classe-a-webgl-shader", "harpya",
     "Classe-A shader WebGL2 zebra gerado (GPU não executada aqui)",
     _harpya_classe_a_webgl),
    ("POST", "/api/harpya/nesting-escala-certificado", "harpya",
     "nesting multi-chapa em escala + certificado de gap",
     _harpya_nesting_escala_cert),
    ("POST", "/api/harpya/nurbs-face-furos", "harpya",
     "face NURBS aparada com furos internos, área convergida",
     _harpya_face_furos),
    ("POST", "/api/aurion/dwg-lote-auditoria", "aurion",
     "DWG lote: versões/duplicados/prontidão (sem parse binário)",
     _aurion_dwg_lote),
    ("POST", "/api/aurion/catalogo-pareto-orcamento", "aurion",
     "catálogo fronteira de Pareto custo×valor exata",
     _aurion_catalogo_pareto),
    ("POST", "/api/aurion/clash-varredura-continua", "aurion",
     "clash contínuo caixas: intervalo temporal exato + folga",
     _aurion_clash_varredura),
    ("POST", "/api/aurion/brep-booleana-caixas-exata", "aurion",
     "booleana exata caixas alinhadas: volume/área/componentes",
     _aurion_booleana_caixas),
    ("POST", "/api/harpya/nurbs-offset-certificado", "harpya",
     "offset Bézier normal analítica + certificado focal amostrado",
     _harpya_offset),
    ("POST", "/api/harpya/classe-a-g2-pente", "harpya",
     "Classe-A G0/G1/G2 costura + pente de curvatura amostrado",
     _harpya_g2_pente),
    ("POST", "/api/harpya/nesting-faixa-exato", "harpya",
     "nesting faixa largura fixa exato pequeno + gap certificado",
     _harpya_nesting_faixa),
    ("POST", "/api/harpya/filete-rolling-ball", "harpya",
     "filete rolling-ball exato entre planos (seção transversal)",
     _harpya_filete),
    ("POST", "/api/aurion/layout-generativo", "aurion",
     "implantação generativa sob restrições (minuta, ART do profissional)",
     _aurion_layout),
    ("POST", "/api/aurion/cronograma-risco", "aurion",
     "CPM + Monte Carlo P50/P80/criticidade (sem promessa de prazo)",
     _aurion_cronograma),
    ("POST", "/api/aurion/quantitativo", "aurion",
     "quantitativo por tipo; preço só com fonte/UF/data-base declarada",
     _aurion_quantitativo),
    ("POST", "/api/aurion/avanco-obra", "aurion",
     "avanço observado × plano, SPI/CPI valor agregado declarado",
     _aurion_avanco),
    ("POST", "/api/harpya/surrogate-triagem", "harpya",
     "surrogate IDW confiança/extrapolação + conferência solver",
     _harpya_surrogate),
    ("POST", "/api/harpya/validacao-configuracao", "harpya",
     "validação de configuração de análise (achados nomeados)",
     _harpya_validacao_config),
    ("POST", "/api/harpya/manutencao-preditiva", "harpya",
     "anomalia z rolante + tendência + limiar (alerta, sem certificação)",
     _harpya_manutencao),
    ("POST", "/api/verilastro/agente-allowlist", "verilastro",
     "plano de agente allowlist dry-run hash (segurado, nada executado)",
     _verilastro_agente),
    ("POST", "/api/aurion/dwg-cabecalho-quarentena", "aurion",
     "DWG cabeçalho versão + quarentena + recusa parse binário nomeada",
     _aurion_dwg_cabecalho),
    ("POST", "/api/aurion/brep-auditoria-topologica", "aurion",
     "B-rep auditoria topológica arestas/Euler (sem kernel geométrico)",
     _aurion_brep_auditoria),
    ("POST", "/api/aurion/catalogo-licenca-sinapi", "aurion",
     "catálogo licença/fonte + SINAPI só com UF/regime/data-base",
     _aurion_catalogo_licenca_sinapi),
    ("POST", "/api/aurion/diff-revisoes", "aurion",
     "diff revisões declaradas adicionados/removidos/alterados",
     _aurion_diff_revisoes),
    ("POST", "/api/harpya/classe-a-linhas-reflexo", "harpya",
     "Classe-A linhas de reflexão CPU amostrado (GPU não executada)",
     _harpya_classe_a_reflexo),
    ("POST", "/api/harpya/nesting-guilhotina-certificado", "harpya",
     "nesting guilhotina retangular + certificado gap por área",
     _harpya_nesting_guilhotina),
    ("POST", "/api/harpya/surrogate-gp-incerteza", "harpya",
     "surrogate GP RBF média + desvio posterior + conferência solver",
     _harpya_surrogate_gp),
    ("POST", "/api/verilastro/mcp-manifesto-dryrun", "verilastro",
     "manifesto ferramentas tipo MCP dry-run hash (segurado, nada executado)",
     _verilastro_mcp_manifesto),
    ("POST", "/api/aurion/brep-tolerancia-costura", "aurion",
     "B-rep tolerância/costura declarada (sem kernel de produção)",
     _aurion_brep_tolerancia),
    ("POST", "/api/aurion/saude-modelo", "aurion",
     "saúde do modelo: completude declarada, nada inventado",
     _aurion_saude_modelo),
    ("POST", "/api/aurion/icp-nuvem-declarada", "aurion",
     "registro ICP rígido de pontos declarados (sem levantamento)",
     _aurion_icp_nuvem),
    ("POST", "/api/aurion/substituicao-catalogo", "aurion",
     "substituição catálogo licença + SINAPI UF/regime/data-base",
     _aurion_substituicao_catalogo),
    ("POST", "/api/harpya/classe-a-isofotas", "harpya",
     "Classe-A faixas isófotas CPU amostrado (GPU não executada)",
     _harpya_classe_a_isofotas),
    ("POST", "/api/harpya/nesting-sequencia-corte", "harpya",
     "nesting sequência de corte/linha comum (sem G-code)",
     _harpya_nesting_sequencia_corte),
    ("POST", "/api/harpya/aprendizado-ativo-solver", "harpya",
     "aprendizado ativo maximin: próximos pontos p/ solver real",
     _harpya_aprendizado_ativo),
    ("POST", "/api/verilastro/mcp-replay-auditoria", "verilastro",
     "replay sessão tipo MCP dry-run hash (segurado, nada executado)",
     _verilastro_mcp_replay),
    ("POST", "/api/aurion/brep-healing-plano", "aurion",
     "healing B-rep: plano ordenado soldar/degeneradas/bordas (sem executar)",
     _aurion_brep_healing),
    ("POST", "/api/aurion/dwg-assinatura-diagnostico", "aurion",
     "DWG assinatura ACxxxx + recusa parse binário nomeada",
     _aurion_dwg_assinatura),
    ("POST", "/api/aurion/catalogo-compatibilidade-versao", "aurion",
     "catálogo compatibilidade semver/licença (sem baixar/instalar)",
     _aurion_catalogo_compatibilidade),
    ("POST", "/api/harpya/ssi-esfera-plano", "harpya",
     "SSI esfera×plano refinamento + resíduo certificado",
     _harpya_ssi_esfera_plano),
    ("POST", "/api/harpya/nesting-verificar-certificado", "harpya",
     "nesting verificador independente contenção/kerf/utilização",
     _harpya_nesting_verificar_certificado),
    ("POST", "/api/harpya/classe-a-pente-curvatura", "harpya",
     "Classe-A pente de curvatura Bézier CPU (GPU não executada)",
     _harpya_classe_a_pente),
    ("POST", "/api/harpya/surrogate-conformal", "harpya",
     "surrogate intervalo conformal de resíduos declarados",
     _harpya_surrogate_conformal),
    ("POST", "/api/verilastro/mcp-transacao-dryrun", "verilastro",
     "plano transacional tipo MCP dry-run + rollback (segurado)",
     _verilastro_mcp_transacao),
    ("POST", "/api/aurion/brep-healing-executar", "aurion",
     "healing executado em malha declarada: soldar/reorientar/volume",
     _aurion_brep_healing_executar),
    ("POST", "/api/aurion/dwg-inventario-risco", "aurion",
     "DWG inventário: risco/quarentena/duplicado (sem parse binário)",
     _aurion_dwg_inventario_risco),
    ("POST", "/api/aurion/catalogo-sinapi-quarentena", "aurion",
     "SINAPI só mesmo UF/regime/data-base; divergência em quarentena",
     _aurion_catalogo_sinapi_quarentena),
    ("POST", "/api/harpya/ssi-cilindro-plano", "harpya",
     "SSI cilindro×plano refinamento + resíduo certificado",
     _harpya_ssi_cilindro_plano),
    ("POST", "/api/harpya/nesting-retalho-maximo", "harpya",
     "nesting retalhos retangulares máximos verificados (sem G-code)",
     _harpya_nesting_retalho_maximo),
    ("POST", "/api/harpya/classe-a-g2-juncao", "harpya",
     "Classe-A auditoria G0/G1/G2 junção Bézier CPU (GPU fora)",
     _harpya_classe_a_g2),
    ("POST", "/api/harpya/surrogate-loo", "harpya",
     "surrogate IDW validação leave-one-out × baseline média",
     _harpya_surrogate_loo),
    ("POST", "/api/verilastro/mcp-idempotencia-dryrun", "verilastro",
     "auditoria idempotência/replay tipo MCP dry-run (segurado)",
     _verilastro_mcp_idempotencia),
    ("GET", "/api/verilastro/status", "verilastro",
     "lançamento segurado, sem billing/dado real", None),
]

def routes_listing():
    return [{"method": m, "path": p, "product": prod, "description": d}
            for m, p, prod, d, _ in ROUTES]

def dispatch(method, path, body=None):
    """Retorna (status, content_type, corpo_str)."""
    path = path.split("?", 1)[0].rstrip("/") or "/"
    known_paths = {p for _, p, _, _, _ in ROUTES}
    match = [r for r in ROUTES if r[0] == method and r[1] == path]
    if not match:
        if path in known_paths:
            return 405, "application/json", json.dumps(
                {"erro": f"método {method} não aceito em {path}"})
        return 404, "application/json", json.dumps(
            {"erro": f"rota inexistente: {method} {path}"})
    _, _, product, _, handler = match[0]
    try:
        if path == "/":
            return 200, "text/html; charset=utf-8", painel.render_index()
        if path.startswith("/painel/"):
            return 200, "text/html; charset=utf-8", painel.render_panel(product)
        if path == "/api/health":
            payload = {"ok": True, "lancamento_segurado": True,
                       "verilastro_segurado": verilastro.LANCAMENTO_SEGURADO,
                       "dwg": interop.dwg_status(),
                       "routes": len(ROUTES)}
        elif path == "/api/routes":
            payload = {"routes": routes_listing()}
        elif path == "/api/verilastro/status":
            payload = {"lancamento_segurado": verilastro.LANCAMENTO_SEGURADO,
                       "billing": False, "dado_real": False,
                       "note": "não antecipar 31/12"}
        else:
            if not isinstance(body, dict):
                raise ValueError("corpo JSON (objeto) é obrigatório")
            payload = handler(body)
        return 200, "application/json", json.dumps(payload, ensure_ascii=False)
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        return 400, "application/json", json.dumps(
            {"erro": f"{type(exc).__name__}: {exc}"}, ensure_ascii=False)

def wsgi_app(environ, start_response):
    method = environ.get("REQUEST_METHOD", "GET")
    path = environ.get("PATH_INFO", "/")
    body = None
    if method == "POST":
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        raw = environ["wsgi.input"].read(length) if length else b""
        try:
            body = json.loads(raw.decode("utf-8")) if raw else None
        except (ValueError, UnicodeDecodeError):
            status, ctype, text = 400, "application/json", \
                json.dumps({"erro": "JSON inválido"})
            start_response("400 Bad Request",
                           [("Content-Type", ctype),
                            ("Content-Length", str(len(text.encode())))])
            return [text.encode()]
    status, ctype, text = dispatch(method, path, body)
    data = text.encode("utf-8")
    reasons = {200: "OK", 400: "Bad Request", 404: "Not Found",
               405: "Method Not Allowed"}
    start_response(f"{status} {reasons.get(status, 'Error')}",
                   [("Content-Type", ctype),
                    ("Content-Length", str(len(data)))])
    return [data]

def call_wsgi(method, path, payload=None):
    """Cliente WSGI em processo (testes E2E sem socket)."""
    raw = json.dumps(payload).encode() if payload is not None else b""
    environ = {"REQUEST_METHOD": method, "PATH_INFO": path,
               "CONTENT_LENGTH": str(len(raw)),
               "wsgi.input": io.BytesIO(raw)}
    captured = {}
    chunks = wsgi_app(environ, lambda s, h: captured.update(status=s, headers=h))
    return int(captured["status"].split()[0]), b"".join(chunks).decode()
