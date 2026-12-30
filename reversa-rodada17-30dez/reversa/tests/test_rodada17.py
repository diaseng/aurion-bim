"""Rodada 17 (continuação 18): DWG lote, Pareto catálogo, clash
contínuo, booleana caixas exata, offset focal, G2/pente, nesting
faixa exato, filete rolling-ball; 115/108."""
import math, unittest
from reversa import api, kernel_rodada17 as k, painel

PLANO = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
PLANO_B = [[[1 + i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
BUMP = [[[i / 3, j / 3, 0.5 if i in (1, 2) and j in (1, 2) else 0]
         for j in range(4)] for i in range(4)]
ENTRIES = [
    {"sku": "A", "license": "mit", "cost_brl": 60, "value": 10,
     "conflicts": ["B"]},
    {"sku": "B", "license": "cc-by", "cost_brl": 50, "value": 9},
    {"sku": "C", "license": "cc0", "cost_brl": 50, "value": 9,
     "depends_on": ["B"]}]


class TestDwgPareto(unittest.TestCase):
    def test_lote_versoes_duplicado_recusado(self):
        r = k.dwg_batch_migration_audit([
            {"name": "a.dwg", "header_text": "AC1032",
             "file_size_bytes": 10},
            {"name": "b.dwg", "header_text": "AC1032",
             "file_size_bytes": 10},
            {"name": "c.dxf", "header_text": "DXF"}])
        self.assertEqual(r["by_version_public"], {"2018": 2})
        self.assertEqual(r["duplicate_count_named"], 1)
        self.assertEqual(len(r["refused_named"]), 1)
        self.assertAlmostEqual(
            r["migration_readiness_known_fraction"], 2 / 3)
        self.assertIn("Autodesk à frente", r["limits"])

    def test_pareto_fronteira_monotonica(self):
        r = k.catalog_pareto_frontier(ENTRIES, [0, 50, 100, 110])
        self.assertEqual([p["total_value"] for p in r["frontier"]],
                         [0.0, 9.0, 18.0])
        self.assertEqual(r["frontier"][-1]["selected_skus"],
                         ["B", "C"])
        self.assertTrue(r["value_monotonic_non_decreasing"])
        self.assertTrue(
            r["certificate"]["optimal_in_declared_space"])


class TestClashBooleana(unittest.TestCase):
    def test_varredura_intervalo_exato_e_folga(self):
        r = k.clash_sweep_continuous([-2, 0, 0, -1, 1, 1], [1, 0, 0],
                                     [0, 0, 0, 1, 1, 1], 4, 0.5)
        self.assertEqual(r["overlap_interval_s"], [1.0, 3.0])
        self.assertEqual(r["overlap_duration_s"], 2.0)
        self.assertEqual(r["clearance_breach_interval_s"], [0.5, 3.5])
        self.assertEqual(r["min_distance_m"], 0.0)

    def test_varredura_sem_colisao_nomeada(self):
        r = k.clash_sweep_continuous([-2, 2, 0, -1, 3, 1], [1, 0, 0],
                                     [0, 0, 0, 1, 1, 1], 4)
        self.assertFalse(r["collides_named"])
        self.assertIsNone(r["overlap_interval_s"])
        self.assertAlmostEqual(r["min_distance_m"], 1.0, places=6)

    def test_booleana_uniao_intersecao_diferenca_exatas(self):
        a, b = [[0, 0, 0, 1, 1, 1]], [[0.5, 0, 0, 1.5, 1, 1]]
        uniao = k.brep_boolean_boxes_exact(a, b, "union")
        self.assertEqual(uniao["volume_m3"], 1.5)
        self.assertEqual(uniao["exposed_area_m2"], 8.0)
        self.assertEqual(uniao["component_count_named"], 1)
        self.assertEqual(k.brep_boolean_boxes_exact(
            a, b, "intersection")["volume_m3"], 0.5)
        self.assertEqual(k.brep_boolean_boxes_exact(
            a, b, "difference")["volume_m3"], 0.5)

    def test_booleana_vazia_e_componentes_nomeados(self):
        r = k.brep_boolean_boxes_exact(
            [[0, 0, 0, 1, 1, 1], [3, 0, 0, 4, 1, 1]],
            [[0, 0, 0, 1, 1, 1]], "difference")
        self.assertEqual(r["volume_m3"], 1.0)
        self.assertEqual(r["component_count_named"], 1)
        vazia = k.brep_boolean_boxes_exact(
            [[0, 0, 0, 1, 1, 1]], [[5, 5, 5, 6, 6, 6]],
            "intersection")
        self.assertTrue(vazia["empty_named"])


class TestOffsetG2(unittest.TestCase):
    def test_offset_plano_seguro_sem_focal(self):
        r = k.nurbs_offset_certificate(PLANO, 0.1)
        self.assertTrue(r["offset_safe_named"])
        self.assertIsNone(r["focal_radius_min_sampled_m"])
        self.assertAlmostEqual(r["offset_points"][0][0][2], 0.1)

    def test_offset_bump_risco_nomeado(self):
        r = k.nurbs_offset_certificate(BUMP, 10)
        self.assertFalse(r["offset_safe_named"])
        self.assertTrue(r["self_intersection_risk_named"])
        self.assertGreater(r["max_abs_principal_curvature_sampled"], 0)

    def test_g2_coplanar_saltos_zero(self):
        r = k.classe_a_g2_comb_certificate(PLANO, PLANO_B)
        self.assertTrue(r["g0_named"] and r["g1_named"]
                        and r["g2_named"])
        self.assertEqual(len(r["curvature_comb"]), 9)

    def test_g2_quebra_nomeada(self):
        inclinado = [[[1 + i / 3, j / 3, i / 3] for j in range(4)]
                     for i in range(4)]
        r = k.classe_a_g2_comb_certificate(PLANO, inclinado)
        self.assertTrue(r["g0_named"])
        self.assertFalse(r["g1_named"])
        self.assertAlmostEqual(r["g1_tangent_angle_max_deg"], 45.0,
                               places=4)


class TestNestingFilete(unittest.TestCase):
    def test_faixa_exata_gap_zero(self):
        r = k.nesting_strip_exact(
            [{"name": "Q", "w": 1, "d": 1, "qty": 4}], 2)
        self.assertEqual(r["length_m"], 2.0)
        self.assertEqual(r["gap_m"], 0.0)
        self.assertTrue(r["optimal_certified"])
        self.assertEqual(r["utilization"], 1.0)

    def test_faixa_rotacao_e_recusa_nomeada(self):
        r = k.nesting_strip_exact(
            [{"name": "A", "w": 2, "d": 1},
             {"name": "Q", "w": 1, "d": 1, "qty": 2}], 2)
        self.assertEqual(r["length_m"], 2.0)
        with self.assertRaises(ValueError):
            k.nesting_strip_exact(
                [{"name": "X", "w": 3, "d": 2,
                  "rotatable": False}], 2)

    def test_filete_90_exato(self):
        r = k.fillet_rolling_ball_planes(90, 0.05, 2)
        self.assertAlmostEqual(
            r["tangent_distance_from_edge_m"], 0.05)
        self.assertAlmostEqual(r["arc_length_m"], 0.05 * math.pi / 2)
        self.assertAlmostEqual(
            r["section_area_m2"], 0.05 ** 2 * (1 - math.pi / 4))
        self.assertEqual(r["kind_named"], "convexo_arredondamento")

    def test_filete_concavo_e_recusas(self):
        r = k.fillet_rolling_ball_planes(270, 0.05, 1)
        self.assertEqual(r["kind_named"], "concavo_filete")
        with self.assertRaises(ValueError):
            k.fillet_rolling_ball_planes(180, 0.05)


class TestFiacao(unittest.TestCase):
    def test_115_rotas_108_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 115)  # 107 + 8 rodada17
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 108)  # 100 + 8 rodada17
        route_paths = {p for _, p, _, _, _ in api.ROUTES}
        for cards in painel.SAMPLES.values():
            for _title, route, payload in cards:
                self.assertIn(route, route_paths)
                status, _ct, _body = api.dispatch("POST", route,
                                                  payload)
                self.assertEqual(status, 200, route)

    def test_erros_nomeados(self):
        status, _ct, body = api.dispatch(
            "POST", "/api/harpya/filete-rolling-ball",
            {"dihedral_deg": 180, "radius_m": 0.05})
        self.assertEqual(status, 400)
        self.assertIn("dihedral_deg", body)
        status, _ct, _b = api.dispatch(
            "GET", "/api/aurion/clash-varredura-continua")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main()
