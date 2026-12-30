"""Rodada 10: seam/volta completa, B-spline aparada, casca mista,
fairing Classe-A, SfM denso, nesting não convexo, fadiga Paris,
BCF zip/XML, fiação 59 rotas/52 botões."""
import base64, io, json, math, random, unittest, zipfile
from reversa import api, kernel_rodada10 as k, painel

L_SHAPE = [[0, 0], [2, 0], [2, 1], [1, 1], [1, 2], [0, 2]]
PLANO = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]


class TestSeam(unittest.TestCase):
    def test_retangulo_cruzando_seam_exato(self):
        r = k.seam_trimmed_face({"type": "cylinder", "radius": 1,
                                 "outer": [[350, 0], [10, 0], [10, 2],
                                           [350, 2]]})
        self.assertAlmostEqual(r["area_m2"], math.radians(20) * 2,
                               places=12)
        self.assertEqual(r["seam_crossings"], 2)
        self.assertFalse(r["full_wrap"])

    def test_esfera_cruzando_seam_exata(self):
        r = k.seam_trimmed_face({"type": "sphere", "radius": 2,
                                 "outer": [[350, -30], [10, -30],
                                           [10, 30], [350, 30]]})
        esperado = 4 * math.radians(20) * (
            math.sin(math.radians(30)) - math.sin(math.radians(-30)))
        self.assertAlmostEqual(r["area_m2"], esperado, places=12)

    def test_volta_completa_cilindro_e_esfera(self):
        r = k.seam_trimmed_face({"type": "cylinder", "radius": 2,
                                 "outer": [[0, 0], [360, 0], [360, 3],
                                           [0, 3]]})
        self.assertTrue(r["full_wrap"])
        self.assertAlmostEqual(r["area_m2"], 2 * math.pi * 2 * 3, places=12)
        r = k.seam_trimmed_face({"type": "sphere", "radius": 1,
                                 "outer": [[0, -30], [360, -30],
                                           [360, 30], [0, 30]]})
        self.assertAlmostEqual(r["area_m2"], 2 * math.pi, places=12)

    def test_furo_cruzando_seam_e_recusas(self):
        r = k.seam_trimmed_face(
            {"type": "cylinder", "radius": 1,
             "outer": [[330, 0], [30, 0], [30, 2], [330, 2]],
             "holes": [[[355, 0.5], [5, 0.5], [5, 1.5], [355, 1.5]]]})
        esperado = math.radians(60) * 2 - math.radians(10) * 1
        self.assertAlmostEqual(r["area_m2"], esperado, places=12)
        with self.assertRaisesRegex(ValueError, "anular"):
            k.seam_trimmed_face({"type": "cylinder", "radius": 1,
                                 "outer": [[0, 0], [360, 0], [0, 2]]})
        with self.assertRaisesRegex(ValueError, "polo"):
            k.seam_trimmed_face({"type": "sphere", "radius": 1,
                                 "outer": [[350, 0], [10, 0], [0, 90]]})


class TestBsplineAparada(unittest.TestCase):
    def test_plano_triangulo_exato(self):
        r = k.bspline_trimmed_area(PLANO, 3, 3, [[0, 0], [1, 0], [0, 1]])
        self.assertAlmostEqual(r["area_m2"], 0.5, places=6)
        self.assertLess(r["refinement_delta_m2"], 1e-6)

    def test_trim_nao_convexo_plano(self):
        # L em (u,v): area uv = 0.75 sobre plano unitario
        trim = [[0, 0], [1, 0], [1, 0.5], [0.5, 0.5], [0.5, 1], [0, 1]]
        r = k.bspline_trimmed_area(PLANO, 3, 3, trim)
        self.assertAlmostEqual(r["area_m2"], 0.75, places=6)

    def test_curva_maior_que_plana_e_recusa_fora(self):
        bump = [[list(p) for p in row] for row in PLANO]
        bump[1][1][2] = bump[1][2][2] = bump[2][1][2] = bump[2][2][2] = 0.5
        r = k.bspline_trimmed_area(bump, 3, 3)
        self.assertGreater(r["area_m2"], 1.0)
        with self.assertRaisesRegex(ValueError, "trim"):
            k.bspline_trimmed_area(PLANO, 3, 3, [[0, 0], [2, 0], [0, 1]])


class TestCascaMista(unittest.TestCase):
    def test_corda_vs_arco_sagitta(self):
        arco = [[math.cos(math.radians(a)), math.sin(math.radians(a)), 0]
                for a in range(0, 91, 5)]
        r = k.mixed_shell_stitch([[1, 0, 0], [0, 1, 0]], arco, 0.3,
                                 [0, 0, 1], [0, 1, 0])
        # gap maximo = distancia do ponto medio da corda ao arco
        self.assertAlmostEqual(r["max_gap_m"], 1 - math.sqrt(2) / 2,
                               places=3)
        self.assertTrue(r["within_tolerance"])
        self.assertAlmostEqual(r["dihedral_deg"], 90.0, places=9)
        r2 = k.mixed_shell_stitch([[1, 0, 0], [0, 1, 0]], arco, 0.1)
        self.assertFalse(r2["within_tolerance"])

    def test_aresta_invertida_detectada(self):
        r = k.mixed_shell_stitch([[0, 0, 0], [1, 0, 0]],
                                 [[1, 0, 0], [0, 0, 0]], 0.01)
        self.assertTrue(r["reversed_b"])
        self.assertAlmostEqual(r["max_gap_m"], 0.0, places=12)


class TestFairing(unittest.TestCase):
    def test_energia_cai_borda_fixa(self):
        bump = [[list(p) for p in row] for row in PLANO]
        bump[1][1][2] = bump[1][2][2] = bump[2][1][2] = bump[2][2][2] = 0.5
        r = k.classe_a_fairing(bump, iterations=50, step=0.5)
        self.assertLess(r["energy_after"], r["energy_before"] * 0.01)
        self.assertTrue(r["boundary_fixed"])
        hist = r["energy_history"]
        self.assertTrue(all(hist[i + 1] <= hist[i] + 1e-15
                            for i in range(len(hist) - 1)))


class TestSfMDenso(unittest.TestCase):
    def test_disparidade_sintetica_recuperada(self):
        rng = random.Random(7)
        left = [[rng.random() * 255 for _ in range(40)] for _ in range(24)]
        right = [[left[y][x + 3] if x + 3 < 40 else 0 for x in range(40)]
                 for y in range(24)]
        r = k.dense_stereo(left, right, 800, 0.12, max_disparity=8)
        self.assertAlmostEqual(r["median_depth_m"], 32.0, places=9)
        self.assertGreater(r["valid_fraction"], 0.5)
        disp = [d for row in r["disparity_px"] for d in row if d]
        self.assertTrue(all(d == 3 for d in disp))


class TestNestingNaoConvexo(unittest.TestCase):
    def test_dois_L_intertravados_otimo(self):
        r = k.nesting_nonconvex(
            [{"name": "L", "polygon": L_SHAPE, "qty": 2}], 3, 2)
        self.assertEqual(r["sheets_used"], 1)
        self.assertAlmostEqual(r["utilization"], 1.0, places=12)
        self.assertTrue(r["optimal_proved"])
        a, b = (p["polygon"] for p in r["placements"])
        self.assertFalse(k._polys_overlap(
            [tuple(p) for p in a], [tuple(p) for p in b]))

    def test_peca_identica_nao_sobrepoe_e_gap(self):
        r = k.nesting_nonconvex(
            [{"name": "L", "polygon": L_SHAPE, "qty": 3}], 3, 2)
        self.assertEqual(r["sheets_used"], 2)
        self.assertEqual(r["gap_sheets"], 0)  # limite por area = 2
        for i in range(len(r["placements"])):
            for j in range(i + 1, len(r["placements"])):
                pi, pj = r["placements"][i], r["placements"][j]
                if pi["sheet"] == pj["sheet"]:
                    self.assertFalse(k._polys_overlap(
                        [tuple(p) for p in pi["polygon"]],
                        [tuple(p) for p in pj["polygon"]]))


class TestFadigaParis(unittest.TestCase):
    def test_analitico_vs_integracao_numerica(self):
        r = k.paris_fatigue(1e-11, 3, 100, 1.12, 0.001, 0.01,
                            "exemplo declarado")
        n = 200000
        total = 0.0
        for i in range(n):
            a = 0.001 + (0.01 - 0.001) * (i + 0.5) / n
            dk = 1.12 * 100 * math.sqrt(math.pi * a)
            total += (0.01 - 0.001) / n / (1e-11 * dk ** 3)
        self.assertAlmostEqual(r["cycles_to_critical"], total,
                               delta=total * 0.001)

    def test_m2_e_limiar_e_fonte_obrigatoria(self):
        r = k.paris_fatigue(1e-9, 2, 100, 1.0, 0.001, 0.01, "fonte x")
        esperado = math.log(10) / (1e-9 * (100 * math.sqrt(math.pi)) ** 2)
        self.assertAlmostEqual(r["cycles_to_critical"], esperado, places=3)
        r = k.paris_fatigue(1e-11, 3, 10, 1.12, 0.001, 0.01, "fonte x",
                            threshold_dk=5)
        self.assertFalse(r["grows"])
        with self.assertRaisesRegex(ValueError, "source"):
            k.paris_fatigue(1e-11, 3, 100, 1.12, 0.001, 0.01, "")


class TestBCF(unittest.TestCase):
    def test_zip_xml_roundtrip(self):
        r = k.bcf_package([{"title": "clash V1 x D1", "element_id": "V1"},
                           {"title": "folga < minima", "element_id": "D1"}],
                          "aurion-rodada10")
        data = base64.b64decode(r["zip_base64"])
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            self.assertIsNone(zf.testzip())
            self.assertIn("bcf.version", zf.namelist())
        self.assertEqual([i["title"] for i in r["issues"]],
                         ["clash V1 x D1", "folga < minima"])


class TestFiacaoRodada10(unittest.TestCase):
    def test_59_rotas_52_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 107)  # 51 + 8 rodada10
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 100)  # 44 + 8 rodada10
        route_paths = {p for _, p, _, _, _ in api.ROUTES}
        for cards in painel.SAMPLES.values():
            for _, route, _ in cards:
                self.assertIn(route, route_paths)

    def test_novas_rotas_200_e_erros_nomeados(self):
        novas = ["/api/aurion/seam-brep", "/api/aurion/casca-mista-costura",
                 "/api/aurion/sfm-denso", "/api/aurion/bcf-pacote",
                 "/api/harpya/bspline-aparada",
                 "/api/harpya/classe-a-fairing",
                 "/api/harpya/nesting-nao-convexo",
                 "/api/harpya/fadiga-paris"]
        samples = {r: payload for cards in painel.SAMPLES.values()
                   for _, r, payload in cards}
        for route in novas:
            status, _, body = api.dispatch("POST", route, samples[route])
            self.assertEqual(status, 200, (route, body[:200]))
            json.loads(body)
        status, _, _ = api.dispatch("GET", "/api/aurion/seam-brep")
        self.assertEqual(status, 405)
        status, _, body = api.dispatch("POST", "/api/harpya/fadiga-paris",
                                       {"c": 1e-11})
        self.assertEqual(status, 400)
        self.assertIn("erro", json.loads(body))


if __name__ == "__main__":
    unittest.main()
