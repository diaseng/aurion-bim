"""Continuação 4: penetração estimada, nesting multi-start, SfM parcial,
casca facetada validar/reparar, fiação 26 rotas/19 botões."""
import json, math, random, unittest
from reversa import api, kernel_avancado as ka, painel

CUBE_V = [[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]]
CUBE_F = [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]

class TestPenetracao(unittest.TestCase):
    def test_cubos_volume_e_depth(self):
        a = {"solid": {"type": "box", "center": [0,0,0], "half": [.5,.5,.5]}}
        b = {"solid": {"type": "box", "center": [.5,0,0], "half": [.5,.5,.5]}}
        r = ka.penetration_estimate(a, b, 20, 40)
        self.assertAlmostEqual(r["overlap_volume_m3_estimate"], 0.5, places=6)
        # profundidade verdadeira 0,25; amostrada é limite inferior próximo
        d = r["penetration_depth_m_sampled_lower_bound"]
        self.assertTrue(0.20 < d <= 0.25)
        self.assertIn("lacuna", r["gap"])

    def test_esferas_contra_analitico(self):
        a = {"solid": {"type": "sphere", "center": [0,0,0], "radius": 1}}
        b = {"solid": {"type": "sphere", "center": [1,0,0], "radius": 1}}
        r = ka.penetration_estimate(a, b, 24, 48)
        exato = 5 * math.pi / 12  # interseção de esferas r=1, d=1
        self.assertLess(abs(r["overlap_volume_m3_estimate"] - exato), 0.01)
        self.assertGreater(r["resolution_difference_m3"], 0)
        self.assertTrue(0.4 < r["penetration_depth_m_sampled_lower_bound"] <= 0.5)

    def test_disjuntos_zero_exato_e_recusa(self):
        a = {"solid": {"type": "sphere", "center": [0,0,0], "radius": 0.4}}
        b = {"solid": {"type": "sphere", "center": [3,0,0], "radius": 0.4}}
        r = ka.penetration_estimate(a, b)
        self.assertEqual(r["overlap_volume_m3_estimate"], 0.0)
        self.assertTrue(r["exact_zero"])
        with self.assertRaises(ValueError):
            ka.penetration_estimate(a, b, coarse=40, fine=20)

    def test_malha_contra_solido(self):
        mesh = {"mesh": {"vertices": CUBE_V, "faces": CUBE_F}}
        solid = {"solid": {"type": "box", "center": [1, .5, .5],
                           "half": [.5, .5, .5]}}  # sobrepõe metade do cubo
        r = ka.penetration_estimate(mesh, solid, 16, 32)
        self.assertAlmostEqual(r["overlap_volume_m3_estimate"], 0.5, delta=0.05)

class TestNestingMulti(unittest.TestCase):
    def test_diagonal_e_fibra(self):
        barra = {"name": "barra", "polygon": [[0,0],[1.8,0],[1.8,.2],[0,.2]]}
        r = ka.nesting_multistart([barra], 1.5, 1.5)
        self.assertEqual(r["sheets"][0][0]["angle_deg"], 45)
        self.assertEqual(r["attempts"], 16)
        barra["allowed_angles_deg"] = [0, 90]  # fibra proíbe diagonal
        r2 = ka.nesting_multistart([barra], 1.5, 1.5)
        self.assertEqual(r2["unplaced"], ["barra"])

    def test_deterministico_e_retalho(self):
        parts = [{"name": f"P{i}", "polygon": [[0,0],[w,0],[w,h],[0,h]]}
                 for i, (w, h) in enumerate([(1.2,.6),(.8,.8),(1.5,.4),
                                             (.5,.5),(.9,.3)])]
        r1 = ka.nesting_multistart(parts, 2, 2, spacing=0.01)
        r2 = ka.nesting_multistart(parts, 2, 2, spacing=0.01)
        self.assertEqual(r1["sheets"], r2["sheets"])  # semente declarada
        self.assertEqual(r1["unplaced"], [])
        self.assertGreater(r1["utilization"], 0.3)
        self.assertGreaterEqual(r1["remnant_last_sheet"]["area_m2"], 0)

    def test_multistart_nao_piora_area_desc(self):
        from reversa import kernel
        parts = [{"name": f"P{i}", "polygon": [[0,0],[w,0],[w,h],[0,h]]}
                 for i, (w, h) in enumerate([(1.9,.9),(.95,.95),(.95,.95),
                                             (1.9,.45),(.6,.6),(.6,.6)])]
        base = kernel.nesting_angulo_livre(parts, 2, 2, angles_deg=[0, 90])
        multi = ka.nesting_multistart(parts, 2, 2, angles_deg=[0, 90])
        self.assertLessEqual(multi["sheet_count"], base["sheet_count"])
        self.assertLessEqual(len(multi["unplaced"]), len(base["unplaced"]))

class TestSfM(unittest.TestCase):
    def _cena(self, noise=0.0, seed=1):
        rng = random.Random(seed)
        pts = [[rng.uniform(-1,1), rng.uniform(-1,1), rng.uniform(4,7)]
               for _ in range(30)]
        P1 = ka.make_camera(800, 320, 240)
        P2 = ka.make_camera(800, 320, 240, translation=(-0.5, 0.05, 0))
        p1 = [ka._project(P1, X)[:2] for X in pts]
        p2 = [(x + rng.gauss(0, noise), y + rng.gauss(0, noise))
              for x, y in (ka._project(P2, X)[:2] for X in pts)]
        return pts, p1, p2, P1, P2

    def test_exato(self):
        pts, p1, p2, P1, P2 = self._cena()
        r = ka.sfm_partial(p1, p2, P1, P2,
                           {"i": 0, "j": 1,
                            "real_m": math.dist(pts[0], pts[1])})
        self.assertLess(r["fundamental"]["sampson_max_px"], 1e-6)
        self.assertLess(r["triangulation"]["reprojection_rms_px"], 1e-6)
        self.assertEqual(r["triangulation"]["in_front_of_both"], 30)
        self.assertAlmostEqual(r["scale"]["scale_m_per_unit"], 1.0, places=6)
        erro = max(math.dist(x, y)
                   for x, y in zip(r["scale"]["points3d_m"], pts))
        self.assertLess(erro, 1e-6)

    def test_ruido_e_refinamento(self):
        _, p1, p2, P1, P2 = self._cena(noise=0.5)
        r = ka.sfm_partial(p1, p2, P1, P2)
        self.assertLess(r["fundamental"]["sampson_mean_px"], 1.0)
        self.assertLessEqual(r["refinement"]["rms_after_px"],
                             r["refinement"]["rms_before_px"] + 1e-9)
        self.assertIn("lacuna", r["refinement"]["gap"])

    def test_recusas(self):
        with self.assertRaises(ValueError):
            ka.fundamental_matrix([(0,0)] * 7, [(0,0)] * 7)
        with self.assertRaises(ValueError):
            ka.fundamental_matrix([(1,1)] * 8, [(2,2)] * 8)

class TestCasca(unittest.TestCase):
    def test_cubo_valido(self):
        r = ka.validate_shell(CUBE_V, CUBE_F)
        self.assertTrue(r["watertight"])
        self.assertTrue(r["orientation_consistent"])
        self.assertEqual(r["genus_estimate"], 0)
        self.assertAlmostEqual(r["signed_volume_m3"], 1.0)

    def test_face_virada_reparada(self):
        faces = [list(f) for f in CUBE_F]
        faces[1] = list(reversed(faces[1]))
        self.assertEqual(ka.validate_shell(CUBE_V, faces)
                         ["inconsistent_directed_edges"], 4)
        r = ka.repair_shell(CUBE_V, faces)
        self.assertEqual(r["flipped_faces"], 1)
        self.assertTrue(r["after"]["orientation_consistent"])
        self.assertAlmostEqual(r["after"]["signed_volume_m3"], 1.0)

    def test_buraco_laco_e_fechamento(self):
        aberto = CUBE_F[:-1]
        r = ka.repair_shell(CUBE_V, aberto)
        self.assertEqual(r["boundary_loops"], [4])
        self.assertFalse(r["after"]["watertight"])  # sem fill não inventa
        r2 = ka.repair_shell(CUBE_V, aberto, fill_holes=True)
        self.assertEqual(r2["filled_faces"], 4)
        self.assertTrue(r2["after"]["watertight"])
        self.assertAlmostEqual(r2["after"]["signed_volume_m3"], 1.0)

    def test_soldagem_duplicada_degenerada(self):
        verts = CUBE_V + [[1,1,1]]  # duplicado do vértice 6
        faces = [list(f) for f in CUBE_F] + [list(CUBE_F[0]), [0, 1, 1]]
        faces[1] = [4, 5, 8, 7]
        r = ka.repair_shell(verts, faces)
        self.assertEqual(r["removed_faces"], 2)
        self.assertTrue(r["after"]["watertight"])
        self.assertAlmostEqual(r["after"]["signed_volume_m3"], 1.0)

    def test_casca_invertida(self):
        faces = [list(reversed(f)) for f in CUBE_F]
        r = ka.repair_shell(CUBE_V, faces)
        self.assertTrue(r["inverted_all"])
        self.assertAlmostEqual(r["after"]["signed_volume_m3"], 1.0)

class TestFiacao4(unittest.TestCase):
    def test_rotas_e_botoes(self):
        self.assertEqual(len(api.ROUTES), 51)  # 26 + 6 rodada5 + 4 rodada6 + 4 rodada7 + 4 rodada8
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 44)  # 19 + 6 rodada5 + 4 rodada6 + 4 rodada7 + 4 rodada8
        for cards in painel.SAMPLES.values():
            for _, route, payload in cards:
                status, _, _ = api.dispatch("POST", route, payload)
                self.assertEqual(status, 200, route)

    def test_painel_html_botoes(self):
        for product, cards in painel.SAMPLES.items():
            html = painel.render_panel(product)
            self.assertEqual(html.count("data-rota="), len(cards))

    def test_erros_nomeados(self):
        status, _, body = api.dispatch("POST", "/api/aurion/penetracao",
                                       {"a": {"solid": {"type": "sphere",
                                                         "radius": 1}}})
        self.assertEqual(status, 400)
        self.assertIn("ausente", json.loads(body)["erro"])
        status, _, _ = api.dispatch("POST", "/api/aurion/sfm-parcial",
                                    {"points1": [[0,0]], "points2": [[0,0]],
                                     "camera1": {"focal_px": 800},
                                     "camera2": {"focal_px": 800}})
        self.assertEqual(status, 400)

if __name__ == "__main__":
    unittest.main()
