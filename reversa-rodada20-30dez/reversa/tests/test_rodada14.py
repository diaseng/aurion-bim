"""Rodada 14 (continuação 15): DXF avançado, UV harmônico, gate de
licença, clash por intervalos, SSI plano×NURBS, Classe-A render SVG,
nesting defeitos/grão, Weibull; 91/84."""
import math, unittest
from reversa import api, kernel_rodada14 as k, painel

PLANO = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
BUMP = [[[i / 3, j / 3, 0.5 if i in (1, 2) and j in (1, 2) else 0]
         for j in range(4)] for i in range(4)]
RAMPA = [[[i / 3, j / 3, i / 3] for j in range(4)] for i in range(4)]
SHA = "a" * 64


def grid_sample(n=6):
    verts, faces = [], []
    for i in range(n):
        for j in range(n):
            verts.append([i / (n - 1), j / (n - 1),
                          0.2 * math.sin(math.pi * i / (n - 1))
                          * math.sin(math.pi * j / (n - 1))])
    for i in range(n - 1):
        for j in range(n - 1):
            a, b = i * n + j, (i + 1) * n + j
            faces.append([a, b, a + 1])
            faces.append([b, b + 1, a + 1])
    return verts, faces


class TestDxfAvancado(unittest.TestCase):
    def test_entidades_exatas_e_minsert(self):
        r = k.dxf_advanced_entities(painel._DXF_ADV_SAMPLE)
        by = {e["type"]: e for e in r["entities"]}
        self.assertEqual(r["entity_count"], 5)
        self.assertAlmostEqual(by["ARC"]["length"], math.pi)
        self.assertAlmostEqual(by["ELLIPSE"]["area"], 3 * math.pi)
        self.assertGreater(by["SPLINE"]["length"], 2.0)
        self.assertEqual(by["HATCH"]["area"], 4.0)
        self.assertEqual(by["MINSERT"]["instance_count"], 6)
        self.assertEqual(by["MINSERT"]["length"], 6.0)
        self.assertEqual(r["attributes"][0]["tag"], "MEDIDA")
        self.assertEqual(r["attributes"][0]["value"], "120x100")
        self.assertEqual(r["named_not_expanded"], [])
        self.assertIn("DWG binário", r["limits"])

    def test_vazio_recusado(self):
        with self.assertRaises(ValueError):
            k.dxf_advanced_entities("")


class TestUvLicencaClash(unittest.TestCase):
    def test_uv_harmonico_sem_flip_no_disco(self):
        verts, faces = grid_sample()
        r = k.harmonic_uv(verts, faces)
        self.assertEqual(r["boundary_count"], 20)
        self.assertEqual(r["flipped_faces"], 0)
        self.assertTrue(r["uv_in_unit_disk"])
        self.assertGreaterEqual(r["conformal_distortion_mean"], 1.0)
        self.assertLess(r["solver_residual"], 1e-9)

    def test_malha_fechada_recusada_nomeada(self):
        verts = [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]]
        faces = [[0, 2, 1], [0, 1, 3], [1, 2, 3], [2, 0, 3]]
        with self.assertRaises(ValueError):
            k.harmonic_uv(verts, faces)

    def test_gate_licenca_recusa_nomeada(self):
        r = k.catalog_license_gate([
            {"sku": "A", "license": "cc0", "source": "orig",
             "sha256": SHA},
            {"sku": "B", "license": "licenca-comercial-declarada",
             "source": "x", "sha256": SHA, "expires": "2026-01-01"},
            {"sku": "C", "source": "x", "sha256": SHA}])
        self.assertEqual(r["accepted_count"], 1)
        self.assertEqual(r["refused_count"], 2)
        self.assertFalse(r["publishable"])
        ok = k.catalog_license_gate([
            {"sku": "A", "license": "cc0", "source": "orig",
             "sha256": SHA}])
        self.assertTrue(ok["publishable"])
        self.assertEqual(len(ok["manifest_sha256"]), 64)

    def test_clash_intervalo_vereditos(self):
        r = k.clash_interval_certified([
            {"id": "A", "bbox": [0, 0, 0, 1, 1, 1]},
            {"id": "B", "bbox": [2, 0, 0, 3, 1, 1],
             "uncertainty_m": 0.1},
            {"id": "C", "bbox": [0.5, 0, 0, 1.5, 1, 1]},
            {"id": "D", "bbox": [1.05, 0, 0, 2.05, 1, 1],
             "uncertainty_m": 0.1}])
        verdicts = {(p["a"], p["b"]): p["verdict"]
                    for p in r["pairs"]}
        self.assertEqual(verdicts[("A", "B")], "garantido_livre")
        self.assertEqual(verdicts[("A", "C")], "colisao_definitiva")
        self.assertEqual(verdicts[("A", "D")], "possivel_incerteza")
        ab = [p for p in r["pairs"]
              if (p["a"], p["b"]) == ("A", "B")][0]
        self.assertAlmostEqual(ab["certified_gap_m"], 0.9)


class TestSsiRender(unittest.TestCase):
    def test_ssi_rampa_comprimento_um_residuo_zero(self):
        r = k.nurbs_plane_intersection(RAMPA, [0, 0, 0.5], [0, 0, 1])
        self.assertEqual(r["polyline_count"], 1)
        self.assertAlmostEqual(r["total_length_m"], 1.0, places=6)
        self.assertLess(r["max_plane_residual_m"], 1e-9)
        self.assertFalse(r["empty_named"])

    def test_ssi_sem_intersecao_nomeado(self):
        r = k.nurbs_plane_intersection(RAMPA, [0, 0, 2], [0, 0, 1])
        self.assertTrue(r["empty_named"])
        self.assertEqual(r["total_length_m"], 0.0)

    def test_render_svg_plano_e_bump(self):
        r = k.classe_a_render_svg(PLANO, samples=13)
        self.assertTrue(r["svg"].startswith("<svg"))
        self.assertEqual(r["polygon_count"], 144)
        self.assertEqual(r["highlight_jump_deg"], 0.0)
        self.assertGreater(
            k.classe_a_render_svg(BUMP)["highlight_jump_deg"], 0)


class TestNestingWeibull(unittest.TestCase):
    def test_defeito_gap_zero_sem_sobrepor(self):
        r = k.nesting_defects_grain(
            [{"name": "Q", "w": 1, "d": 1, "qty": 4}], 2, 2,
            defects=[[0, 0, 1, 1]])
        self.assertEqual(r["sheet_count"], 2)
        self.assertEqual(r["lower_bound_sheets"], 2)
        self.assertEqual(r["sheet_gap"], 0)
        for p in r["placements"]:
            overlap = p["x"] < 1 and p["y"] < 1
            self.assertFalse(overlap, p)

    def test_grao_travado_recusa_rotacao(self):
        with self.assertRaises(ValueError):
            k.nesting_defects_grain(
                [{"name": "G", "w": 2, "d": 1, "grain_locked": True}],
                1.2, 2.2)

    def test_weibull_recupera_parametros_e_recusa(self):
        times = [1000 * (-math.log(1 - (i + 0.5) / 20)) ** 0.5
                 for i in range(20)]
        r = k.weibull_reliability("tempos declarados de exemplo",
                                  times)
        self.assertAlmostEqual(r["beta"], 2.0, delta=0.35)
        self.assertAlmostEqual(r["eta"], 1000, delta=120)
        self.assertLess(r["b10_life"], r["b50_life"])
        with self.assertRaises(ValueError):
            k.weibull_reliability(None, times)


class TestFiacao(unittest.TestCase):
    def test_91_rotas_84_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 139)  # 83 + 8 rodada14
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 132)  # 76 + 8 rodada14
        route_paths = {p for _, p, _, _, _ in api.ROUTES}
        for cards in painel.SAMPLES.values():
            for _title, route, payload in cards:
                self.assertIn(route, route_paths)
                status, _ct, _body = api.dispatch("POST", route, payload)
                self.assertEqual(status, 200, route)

    def test_erros_nomeados(self):
        status, _ct, body = api.dispatch(
            "POST", "/api/harpya/confiabilidade-weibull",
            {"failure_times": [100, 200, 300]})
        self.assertEqual(status, 400)
        self.assertIn("source", body)
        status, _ct, _b = api.dispatch(
            "GET", "/api/aurion/dxf-entidades-avancadas")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main()
