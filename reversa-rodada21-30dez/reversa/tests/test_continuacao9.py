"""Rodada 9: B-rep aparado geral, Classe-A, DXF/DWG assinatura,
calibração SfM, nesting poligonal, delaminação B-K, clash BVH/CDE,
fiação 51 rotas/44 botões."""
import json, math, unittest
from reversa import api, kernel_rodada9 as k9, painel

DXF = "\n".join(
    ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1032",
     "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES",
     "0", "LINE", "10", "0", "20", "0", "11", "3", "21", "4",
     "0", "CIRCLE", "10", "0", "20", "0", "40", "1",
     "0", "LWPOLYLINE", "70", "1", "10", "0", "20", "0",
     "10", "2", "20", "0", "10", "2", "20", "1", "10", "0", "20", "1",
     "0", "TEXT", "10", "0", "20", "0", "1", "casa-lavras",
     "0", "ENDSEC", "0", "EOF"])

class TestBrepAparadoGeral(unittest.TestCase):
    def test_triangulo_cilindro_com_furo_exato_roundtrip(self):
        spec = {"type": "cylinder", "radius": 1,
                "outer": [[0, 0], [90, 0], [0, 2]],
                "holes": [[[10, 0.2], [10, 0.6], [30, 0.2]]]}
        esperado = math.pi / 2 - 0.5 * math.radians(20) * 0.4
        text, rep = k9.write_ifc_trimmed_face("t", spec)
        self.assertAlmostEqual(rep["area_m2"], esperado, places=12)
        back = k9.read_ifc_trimmed_face(text)
        self.assertAlmostEqual(back["area_m2"], esperado, places=9)
        self.assertEqual(back["dangling_refs"], [])
        self.assertLess(back["max_endpoint_deviation_m"], 1e-9)
        self.assertIn("IFCPCURVE(", text)

    def test_esfera_bound_pentagonal_vs_integracao_numerica(self):
        outer = [[0, -20], [60, -30], [90, 0], [60, 30], [0, 20]]
        rep = k9.trimmed_face_area(
            {"type": "sphere", "radius": 2, "outer": outer})
        # integração numérica independente (grade fina, ponto no polígono)
        n, inside = 900, 0.0
        for i in range(n):
            th = 90 * (i + 0.5) / n
            for j in range(n // 2):
                phi = -30 + 60 * (j + 0.5) / (n // 2)
                if k9._point_in(outer, (th, phi)):
                    inside += 4 * math.cos(math.radians(phi)) \
                        * math.radians(90 / n) * math.radians(60 / (n // 2))
        self.assertAlmostEqual(rep["area_m2"], inside, delta=0.01)

    def test_recusas_nomeadas(self):
        base = {"type": "cylinder", "radius": 1,
                "outer": [[0, 0], [90, 0], [0, 2]]}
        with self.assertRaisesRegex(ValueError, "auto-intersectante"):
            k9.trimmed_face_area(dict(base, outer=[[0, 0], [90, 2],
                                                   [90, 0], [0, 2]]))
        with self.assertRaisesRegex(ValueError, "seam"):
            k9.trimmed_face_area(dict(base, outer=[[0, 0], [360, 0],
                                                   [0, 2]]))
        with self.assertRaisesRegex(ValueError, "dentro"):
            k9.trimmed_face_area(dict(
                base, holes=[[[80, 1.5], [80, 1.9], [89, 1.5]]]))
        with self.assertRaisesRegex(ValueError, "polo"):
            k9.trimmed_face_area({"type": "sphere", "radius": 1,
                                  "outer": [[0, 0], [90, 0], [45, 90]]})

class TestClasseA(unittest.TestCase):
    PLANO_A = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
    PLANO_B = [[[1 + i / 3, j / 3, 0] for j in range(4)]
               for i in range(4)]

    def test_planos_g2_exato_fairness_zero(self):
        r = k9.classe_a_analysis(self.PLANO_A, self.PLANO_B)
        self.assertAlmostEqual(r["area_m2"], 1.0, places=9)
        self.assertAlmostEqual(r["fairness_energy"], 0.0, places=12)
        self.assertTrue(r["continuity"]["g2_ok"])

    def test_quebra_g1_e_g2_detectadas(self):
        inclinado = [[[1 + i / 3, j / 3, i / 3] for j in range(4)]
                     for i in range(4)]
        r = k9.classe_a_analysis(self.PLANO_A, inclinado)
        self.assertFalse(r["continuity"]["g1_ok"])
        self.assertGreater(r["continuity"]["g1_normal_angle_deg"], 40)
        bump = [[list(p) for p in row] for row in self.PLANO_A]
        bump[1][1][2] = bump[1][2][2] = bump[2][1][2] = \
            bump[2][2][2] = 0.3
        r2 = k9.classe_a_analysis(bump)
        self.assertGreater(r2["fairness_energy"], 0)
        self.assertGreater(r2["max_abs_k"], 0.5)

class TestDxfDwg(unittest.TestCase):
    def test_dxf_comprimentos_area_texto(self):
        r = k9.dxf_read(DXF)
        self.assertEqual(r["acadver"], "AC1032")
        self.assertAlmostEqual(r["total_length"],
                               5 + 2 * math.pi + 6, places=9)
        self.assertAlmostEqual(r["closed_polyline_area"], 2.0)
        self.assertEqual(r["texts"], ["casa-lavras"])

    def test_dwg_so_assinatura_recusa_binario(self):
        r = k9.dwg_signature("AC1032")
        self.assertEqual(r["version"], "2018")
        self.assertFalse(r["binary_parse"])
        with self.assertRaisesRegex(ValueError, "SECTION"):
            k9.dxf_read("AC1032 binario qualquer")

class TestSfmCalibracao(unittest.TestCase):
    PTS = [[x, y, z] for x in (-1, 0, 1) for y in (-0.5, 0.5)
           for z in (4, 6)]

    def test_recupera_k_centro_rotacao(self):
        c, s = math.cos(math.radians(10)), math.sin(math.radians(10))
        R = [[c, 0, -s], [0, 1, 0], [s, 0, c]]; C = [0.5, 0.2, 0]
        def proj(X):
            d = [X[i] - C[i] for i in range(3)]
            cam = [sum(R[i][j] * d[j] for j in range(3))
                   for i in range(3)]
            return [900 * cam[0] / cam[2] + 300,
                    850 * cam[1] / cam[2] + 200]
        r = k9.camera_calibration_dlt(self.PTS,
                                      [proj(X) for X in self.PTS])
        self.assertAlmostEqual(r["focal_px"][0], 900, delta=1e-3)
        self.assertAlmostEqual(r["principal_point"][0], 300, delta=1e-3)
        self.assertAlmostEqual(r["center"][0], 0.5, delta=1e-6)
        self.assertLess(r["rms_px"], 1e-5)

    def test_distorcao_inversa_recupera_original(self):
        # distorce (Brown direto) e confere que o inverso volta
        x, y, k1 = 0.125, 0.0, -0.1
        xd = x * (1 + k1 * x * x)
        r = k9.undistort_points([[800 * xd + 320, 240]], [800, 800],
                                [320, 240], k1=k1)
        self.assertAlmostEqual(r["undistorted"][0][0], 420.0, places=6)

class TestNestingPoligonal(unittest.TestCase):
    def test_triangulos_otimo_provado(self):
        r = k9.nesting_poligonal(
            [{"name": "T", "polygon": [[0, 0], [1, 0], [0, 1]],
              "qty": 8, "allowed_angles_deg": [0, 90, 180, 270]}], 2, 2)
        self.assertEqual(r["sheets"], 1)
        self.assertTrue(r["optimal_proved"])
        self.assertAlmostEqual(r["utilization"], 1.0)

    def test_escala_hexagonos_gap_certificado(self):
        hexp = [[math.cos(math.radians(60 * i)) * 0.1,
                 math.sin(math.radians(60 * i)) * 0.1] for i in range(6)]
        r = k9.nesting_poligonal(
            [{"name": "H", "polygon": hexp, "qty": 60,
              "allowed_angles_deg": [0, 30]}], 1.0, 0.6, spacing=0.002)
        self.assertGreaterEqual(r["gap_sheets"], 0)
        self.assertEqual(r["parts"], 60)
        self.assertGreater(r["utilization"], 0.5)

    def test_recusa_nao_convexo(self):
        with self.assertRaisesRegex(ValueError, "convexo"):
            k9.nesting_poligonal(
                [{"name": "L",
                  "polygon": [[0, 0], [2, 0], [2, 1], [1, 1], [1, 2],
                              [0, 2]]}], 3, 3)

class TestDelaminacao(unittest.TestCase):
    def test_limites_puros_e_misto(self):
        puro1 = k9.delamination_bk(g_i=50, g_ii=0, g_ic=200, g_iic=800,
                                   eta=1.5, source="declarado")
        self.assertAlmostEqual(puro1["g_c_bk"], 200.0)
        self.assertAlmostEqual(puro1["critical_load_factor"], 2.0)
        puro2 = k9.delamination_bk(g_i=0, g_ii=50, g_ic=200, g_iic=800,
                                   eta=1.5, source="declarado")
        self.assertAlmostEqual(puro2["g_c_bk"], 800.0)
        misto = k9.delamination_bk(g_i=100, g_ii=100, g_ic=200,
                                   g_iic=800, eta=1.5, source="declarado")
        self.assertAlmostEqual(misto["g_c_bk"],
                               200 + 600 * 0.5 ** 1.5, places=9)

    def test_complacencia_e_fonte_obrigatoria(self):
        r = k9.delamination_bk(g_ic=200, g_iic=800, eta=1.5,
                               source="declarado", load_n=100,
                               width_m=0.025,
                               compliance_poly=[0, 0, 1e-6],
                               crack_m=0.03)
        # G = P^2/(2b) * 2*1e-6*a = 10000/0.05*6e-8 = 0.012
        self.assertAlmostEqual(r["g_total"], 0.012, places=12)
        with self.assertRaisesRegex(ValueError, "source"):
            k9.delamination_bk(g_i=1, g_ii=1, g_ic=2, g_iic=8, eta=1)

class TestClashBvhCde(unittest.TestCase):
    def test_bvh_igual_forca_bruta_escala(self):
        els = []
        for i in range(300):
            x, y = (i % 20) * 1.5, (i // 20) * 1.5
            els.append({"id": f"E{i}", "bbox": [x, y, 0, x + 1, y + 1, 1]})
        els.append({"id": "X", "bbox": [0.5, 0.5, 0, 1.6, 1.6, 1]})
        els.append({"id": "Y", "bbox": [3.02, 0, 0, 4, 1, 1]})
        r = k9.clash_bvh_cde(els, 0.05, ["WIP", "SHARED", "PUBLISHED"])
        brute = set()
        for i in range(len(els)):
            for j in range(i + 1, len(els)):
                a, b = els[i]["bbox"], els[j]["bbox"]
                if k9._aabb_overlap_vol(a, b) > 0 or \
                        k9._aabb_gap(a, b) < 0.05:
                    brute.add(tuple(sorted([els[i]["id"],
                                            els[j]["id"]])))
        got = {(c["a"], c["b"]) if c["a"] < c["b"] else (c["b"], c["a"])
               for c in r["clashes"]}
        self.assertEqual(got, brute)
        self.assertLess(r["candidate_pairs"], r["brute_force_pairs"] // 5)
        self.assertTrue(r["cde"]["publish_gate_blocked_by_clash"])
        self.assertFalse(r["cde"]["valid"])

    def test_cde_transicao_invalida_e_gate_livre(self):
        els = [{"id": "A", "bbox": [0, 0, 0, 1, 1, 1]},
               {"id": "B", "bbox": [3, 0, 0, 4, 1, 1]}]
        r = k9.clash_bvh_cde(els, 0.0, ["WIP", "PUBLISHED"])
        self.assertEqual(r["cde"]["invalid_transitions"],
                         ["WIP->PUBLISHED"])
        r2 = k9.clash_bvh_cde(els, 0.0,
                              ["WIP", "SHARED", "PUBLISHED", "ARCHIVED"])
        self.assertTrue(r2["cde"]["valid"])
        self.assertEqual(r2["clash_count"], 0)

class TestFiacao9(unittest.TestCase):
    def test_51_rotas_44_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 147)  # 51 rodada9 + 8 rodada10
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 140)  # 44 rodada9 + 8 rodada10
        post_paths = {p for m, p, _, _, _ in api.ROUTES if m == "POST"}
        for cards in painel.SAMPLES.values():
            for _title, route, payload in cards:
                self.assertIn(route, post_paths)
                status, _body = api.call_wsgi("POST", route, payload)
                self.assertEqual(status, 200, route)

    def test_erros_nomeados(self):
        status, body = api.call_wsgi(
            "POST", "/api/harpya/delaminacao",
            {"g_i": 1, "g_ii": 1, "g_ic": 2, "g_iic": 8, "eta": 1})
        self.assertEqual(status, 400)
        self.assertIn("source", body)
        status, _ = api.call_wsgi("GET", "/api/aurion/dxf-leitura")
        self.assertEqual(status, 405)

if __name__ == "__main__":
    unittest.main()
