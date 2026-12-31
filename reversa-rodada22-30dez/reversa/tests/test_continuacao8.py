"""Rodada 8: retalho curvo com furos IFC4, SfM RANSAC + bundle
adjustment poses/estrutura, nesting em escala com gap certificado,
dano progressivo de laminado, fiação 44 rotas/37 botões."""
import json, math, random, re, unittest
from reversa import api, kernel_rodada8 as k8, painel

PLIES = [{"angle_deg": a, "thickness_mm": 0.25} for a in (0, 90, 90, 0)]
MAT = dict(e1_pa=120e9, e2_pa=10e9, g12_pa=5e9, nu12=0.3)
STR = {"xt": 1500e6, "xc": 1200e6, "yt": 50e6, "yc": 200e6, "s": 70e6}
DEG = {"fiber": 0.05, "matrix": 0.1, "shear": 0.1}

class TestRetalhoComFuros(unittest.TestCase):
    def test_cilindro_um_furo_area_exata_roundtrip(self):
        text, rep = k8.write_ifc_curved_patch_holes("t", {
            "type": "cylinder", "radius": 0.5, "theta0_deg": 0,
            "theta1_deg": 90, "z0": 0, "z1": 2,
            "holes": [{"theta0_deg": 30, "theta1_deg": 60,
                       "z0": 0.75, "z1": 1.25}]})
        esperado = math.pi / 2 - 0.5 * (math.pi / 6) * 0.5
        self.assertAlmostEqual(rep["area_m2"], esperado, places=12)
        back = k8.read_ifc_curved_patch_holes(text)
        self.assertAlmostEqual(back["area_m2"], esperado, places=7)
        self.assertEqual(back["hole_count"], 1)
        self.assertEqual(back["dangling_refs"], [])
        self.assertLess(back["max_endpoint_deviation_m"], 1e-9)
        self.assertIn("IFCFACEBOUND(", text)
        self.assertIn("IFCFACEOUTERBOUND(", text)

    def test_esfera_dois_furos(self):
        text, rep = k8.write_ifc_curved_patch_holes("t", {
            "type": "sphere", "radius": 2, "theta0_deg": 0,
            "theta1_deg": 90, "lat0_deg": -30, "lat1_deg": 30,
            "holes": [{"theta0_deg": 10, "theta1_deg": 40,
                       "lat0_deg": -10, "lat1_deg": 10},
                      {"theta0_deg": 50, "theta1_deg": 80,
                       "lat0_deg": 5, "lat1_deg": 25}]})
        hole = lambda dt, a, b: 4 * math.radians(dt) * (
            math.sin(math.radians(b)) - math.sin(math.radians(a)))
        esperado = 2 * math.pi - hole(30, -10, 10) - hole(30, 5, 25)
        self.assertAlmostEqual(rep["area_m2"], esperado, places=12)
        back = k8.read_ifc_curved_patch_holes(text)
        self.assertAlmostEqual(back["area_m2"], esperado, places=6)
        self.assertEqual(back["hole_count"], 2)

    def test_eixo_girado(self):
        text, rep = k8.write_ifc_curved_patch_holes("t", {
            "type": "cylinder", "radius": 1, "theta0_deg": 0,
            "theta1_deg": 180, "z0": 0, "z1": 3,
            "origin": [1, 2, 3], "axis": [0, 1, 0],
            "ref_direction": [0, 0, 1],
            "holes": [{"theta0_deg": 60, "theta1_deg": 120,
                       "z0": 1, "z1": 2}]})
        esperado = math.pi * 3 - math.radians(60)
        self.assertAlmostEqual(rep["area_m2"], esperado, places=12)
        self.assertAlmostEqual(
            k8.read_ifc_curved_patch_holes(text)["area_m2"],
            esperado, places=7)

    def test_recusas_nomeadas(self):
        base = {"type": "cylinder", "radius": 0.5, "theta0_deg": 0,
                "theta1_deg": 90, "z0": 0, "z1": 2}
        casos = [
            ({**base, "holes": []}, "holes vazio"),
            ({**base, "holes": [{"theta0_deg": 80, "theta1_deg": 120,
                                 "z0": 0.5, "z1": 1}]}, "dentro"),
            ({**base, "holes": [{"theta0_deg": 0, "theta1_deg": 30,
                                 "z0": 0.5, "z1": 1}]}, "dentro"),
            ({**base, "holes": [
                {"theta0_deg": 10, "theta1_deg": 50, "z0": 0.5, "z1": 1},
                {"theta0_deg": 40, "theta1_deg": 80, "z0": 0.5, "z1": 1}]},
             "sobrepõe"),
            ({**base, "theta1_deg": 360,
              "holes": [{"theta0_deg": 10, "theta1_deg": 20,
                         "z0": 0.5, "z1": 1}]}, "seam"),
        ]
        for patch, trecho in casos:
            with self.assertRaises(ValueError) as ctx:
                k8.write_ifc_curved_patch_holes("t", patch)
            self.assertIn(trecho, str(ctx.exception))

def _cameras_e_pontos():
    rng = random.Random(11)
    pts = [[rng.uniform(-1.5, 1.5), rng.uniform(-1, 1),
            rng.uniform(4, 7)] for _ in range(20)]
    def cam(tx, ty=0.0, ry_deg=0.0):
        ry = math.radians(ry_deg); c, s = math.cos(ry), math.sin(ry)
        R = [[c, 0, s], [0, 1, 0], [-s, 0, c]]
        C = [tx, ty, 0.0]
        t = [-sum(R[i][k] * C[k] for k in range(3)) for i in range(3)]
        return {"focal_px": 800, "cx": 320, "cy": 240,
                "rotation": R, "translation": t}
    true_cams = [cam(0), cam(0.6, 0, -4), cam(1.2, 0.2, -8)]
    def proj(c, X):
        xc = [sum(c["rotation"][i][k] * X[k] for k in range(3))
              + c["translation"][i] for i in range(3)]
        return [800 * xc[0] / xc[2] + 320, 800 * xc[1] / xc[2] + 240]
    obs = [[[o[0] + 0.3 * math.sin(3 * j + i),
             o[1] + 0.3 * math.cos(2 * j - i)]
            for i, o in enumerate([proj(c, X) for c in true_cams])]
           for j, X in enumerate(pts)]
    return pts, true_cams, obs, cam, proj

class TestSfMRodada8(unittest.TestCase):
    def test_ransac_rejeita_outliers_plantados(self):
        _pts, true_cams, _obs, _cam, proj = _cameras_e_pontos()
        rng = random.Random(5)
        pts = [[rng.uniform(-1.5, 1.5), rng.uniform(-1, 1),
                rng.uniform(4, 7)] for _ in range(30)]
        q1 = [proj(true_cams[0], X) for X in pts]
        q2 = [proj(true_cams[1], X) for X in pts]
        q2[3] = [q2[3][0] + 40, q2[3][1] - 25]
        q2[17] = [q2[17][0] - 35, q2[17][1] + 30]
        q2[25] = [100.0, 400.0]
        r = k8.ransac_fundamental(q1, q2, threshold_px=1.0, seed=30)
        self.assertEqual(r["outlier_indices"], [3, 17, 25])
        self.assertEqual(len(r["inlier_indices"]), 27)
        self.assertLess(r["sampson_inlier_max_px"], 1.0)

    def test_bundle_reduz_rms_e_erro_com_trena(self):
        pts, _true, obs, cam, _proj = _cameras_e_pontos()
        init_cams = [cam(0), cam(0.62, 0.02, -3.4), cam(1.17, 0.18, -8.6)]
        init_pts = [[X[0] + 0.02 * math.sin(j), X[1] + 0.02 * math.cos(j),
                     X[2] + 0.03 * math.sin(2 * j)]
                    for j, X in enumerate(pts)]
        # trena no par mais distante (referência longa = escala firme)
        import itertools
        i, j = max(itertools.combinations(range(len(pts)), 2),
                   key=lambda ij: math.dist(pts[ij[0]], pts[ij[1]]))
        tape = {"i": i, "j": j, "real_m": math.dist(pts[i], pts[j])}
        r = k8.bundle_adjustment(init_cams, obs, init_pts,
                                 tape_reference=tape)
        self.assertLess(r["rms_after_px"], 0.25 * r["rms_before_px"])
        self.assertLess(r["rms_after_px"], 0.5)
        err = lambda ps: sum(math.dist(a, b) for a, b in zip(ps, pts)) / len(pts)
        self.assertLess(err(r["points3d"]), err(init_pts))
        self.assertEqual(r["in_front"], r["observations"])
        self.assertIsNotNone(r["tape_scale"])
        # priors declarados: RMS segue caindo e são ecoados no relatório
        r2 = k8.bundle_adjustment(
            init_cams, obs, init_pts, tape_reference=tape,
            point_prior_sigma_m=0.05, camera_prior_sigma_m=0.05)
        self.assertLess(r2["rms_after_px"], r2["rms_before_px"])
        self.assertEqual(r2["priors"]["point_sigma_m"], 0.05)

    def test_bundle_recusas(self):
        pts, true_cams, obs, _cam, _proj = _cameras_e_pontos()
        with self.assertRaises(ValueError):  # ponto atrás da câmera
            bad = [X[:] for X in pts]; bad[0][2] = -1.0
            k8.bundle_adjustment(true_cams, obs, bad)
        with self.assertRaises(ValueError):  # rotação não ortonormal
            bad_cams = [dict(c) for c in true_cams]
            bad_cams[1] = {**true_cams[1],
                           "rotation": [[2, 0, 0], [0, 1, 0], [0, 0, 1]]}
            k8.bundle_adjustment(bad_cams, obs, pts)
        with self.assertRaises(ValueError):  # RANSAC pequeno demais
            k8.ransac_fundamental([[0, 0]] * 8, [[1, 1]] * 8)

class TestNestingEscala(unittest.TestCase):
    def test_escala_240_pecas_gap_certificado(self):
        rng = random.Random(7)
        parts = [{"name": f"P{i}", "w": round(rng.uniform(0.2, 1.2), 3),
                  "d": round(rng.uniform(0.2, 1.0), 3)}
                 for i in range(240)]
        r = k8.nesting_escala(parts, 2.44, 1.22, spacing=0.003)
        self.assertEqual(r["parts"], 240)
        self.assertGreater(r["utilization"], 0.85)
        self.assertEqual(r["gap_sheets_vs_lower_bound"],
                         r["sheets_used"] - r["lower_bound_sheets_by_area"])
        self.assertLessEqual(r["gap_sheets_vs_lower_bound"], 4)
        # conferência independente de sobreposição/folga
        for sheet in r["sheets"]:
            pls = sheet["placements"]
            for i in range(len(pls)):
                a = pls[i]
                self.assertLessEqual(a["x"] + a["w"], 2.44 + 1e-9)
                self.assertLessEqual(a["y"] + a["d"], 1.22 + 1e-9)
                for b in pls[i + 1:]:
                    overlap = (a["x"] < b["x"] + b["w"] + 0.003 - 1e-9
                               and b["x"] < a["x"] + a["w"] + 0.003 - 1e-9
                               and a["y"] < b["y"] + b["d"] + 0.003 - 1e-9
                               and b["y"] < a["y"] + a["d"] + 0.003 - 1e-9)
                    self.assertFalse(overlap)

    def test_otimo_provado_quando_iguala_limite(self):
        r = k8.nesting_escala([{"name": "A", "w": 1, "d": 1, "qty": 4}],
                              2, 2)
        self.assertEqual(r["sheets_used"], 1)
        self.assertTrue(r["optimal_proven"])
        self.assertAlmostEqual(r["utilization"], 1.0)

    def test_fibra_sem_rotacao_e_recusas(self):
        r = k8.nesting_escala(
            [{"name": "longa", "w": 1.8, "d": 0.4, "rotatable": False,
              "qty": 3}], 2, 1)
        for sheet in r["sheets"]:
            for p in sheet["placements"]:
                self.assertFalse(p["rotated"])
        with self.assertRaises(ValueError):  # não cabe sem rotação
            k8.nesting_escala([{"name": "X", "w": 0.4, "d": 1.8,
                                "rotatable": False}], 2, 1)
        with self.assertRaises(ValueError):  # maior que a chapa
            k8.nesting_escala([{"name": "X", "w": 3, "d": 3}], 2, 1)
        with self.assertRaises(ValueError):  # recorte de escala
            k8.nesting_escala([{"name": "X", "w": 0.1, "d": 0.1,
                                "qty": 2001}], 2, 1)

class TestDanoProgressivo(unittest.TestCase):
    def test_cross_ply_fpf_matriz_antes_do_colapso(self):
        r = k8.laminate_progressive_damage(
            PLIES, loads={"Nx": 100000}, strengths=STR,
            degradation=DEG, source="declarado teste", **MAT)
        self.assertEqual(r["first_event"]["mode"], "matrix")
        self.assertEqual(r["first_event"]["angle_deg"], 90)
        self.assertLess(r["first_ply_failure_factor"],
                        r["ultimate_factor"])
        self.assertIn("colapso de rigidez", r["ultimate_criterion"])
        factors = [e["load_factor"] for e in r["events"]]
        self.assertEqual(factors, sorted(factors))
        self.assertLess(r["stiffness_retained_ratio"], 0.10)
        # Ex inicial confere com o ABD da profundidade (mesma CLT)
        from reversa import profundidade
        abd = profundidade.laminate_abd_full(PLIES, **MAT)
        self.assertAlmostEqual(r["Ex_initial_pa"],
                               abd["effective"]["Ex_pa"], places=3)

    def test_angle_ply_cisalhamento_primeiro(self):
        plies = [{"angle_deg": a, "thickness_mm": 0.25}
                 for a in (45, -45, -45, 45)]
        r = k8.laminate_progressive_damage(
            plies, loads={"Nx": 100000}, strengths=STR,
            degradation=DEG, source="declarado", **MAT)
        self.assertEqual(r["first_event"]["mode"], "shear")
        self.assertAlmostEqual(r["first_ply_failure_factor"], 1.4,
                               places=6)
        self.assertGreater(r["ultimate_factor"], 5)

    def test_recusas_sem_fonte_ou_fator_invalido(self):
        with self.assertRaises(ValueError):
            k8.laminate_progressive_damage(
                PLIES, loads={"Nx": 1}, strengths=STR, degradation=DEG,
                source="", **MAT)
        with self.assertRaises(ValueError):
            k8.laminate_progressive_damage(
                PLIES, loads={"Nx": 1}, strengths=STR,
                degradation={"fiber": 1.5}, source="x", **MAT)
        with self.assertRaises(ValueError):
            k8.laminate_progressive_damage(
                PLIES, loads={}, strengths=STR, degradation=DEG,
                source="x", **MAT)

class TestFiacaoRodada8(unittest.TestCase):
    def test_44_rotas_37_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 155)  # atualizado rodada10: 51+8
        total = sum(len(c) for c in painel.SAMPLES.values())
        self.assertEqual(total, 148)  # atualizado rodada10: 44+8
        paths = {(m, p) for m, p, _prod, _d, _h in api.ROUTES}
        for product, cards in painel.SAMPLES.items():
            html = painel.render_panel(product)
            buttons = re.findall(r'data-rota="([^"]+)"', html)
            self.assertEqual(len(buttons), len(cards))
            for _title, route, payload in cards:
                self.assertIn(("POST", route), paths)
                status, _ctype, text = api.dispatch("POST", route, payload)
                self.assertEqual(status, 200, f"{route}: {text[:200]}")
                json.loads(text)

    def test_erros_nomeados(self):
        status, _c, text = api.dispatch(
            "POST", "/api/harpya/dano-laminado",
            {"plies": PLIES, "material": MAT, "loads": {"Nx": 1},
             "strengths": STR})  # sem source
        self.assertEqual(status, 400)
        self.assertIn("fonte", text)
        status, _c, _t = api.dispatch("GET", "/api/harpya/nesting-escala")
        self.assertEqual(status, 405)
        status, _c, _t = api.dispatch("POST", "/api/aurion/sfm-bundle", {})
        self.assertEqual(status, 400)

if __name__ == "__main__":
    unittest.main()
