"""Rodada 22 (continuação 23): healing executado em malha/SSI
cilindro×plano/retalho máximo nesting/G2 Classe-A/DWG inventário
quarentena/SINAPI quarentena/idempotência MCP/LOO surrogate;
155 rotas/148 botões."""
import math
import unittest
from reversa import api, kernel_rodada22 as k, painel


class TestHealingSsi(unittest.TestCase):
    def test_healing_executado_cubo(self):
        v = [[x, y, z] for z in (0, 1) for y in (0, 1)
             for x in (0, 1)] + [[1.00001, 0, 0]]
        f = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3],
             [0, 4, 6, 2], [1, 3, 7, 5]]
        f = [f[0][::-1]] + f[1:] + [[0, 1, 1]]
        r = k.brep_healing_execute_mesh(v, f)
        self.assertTrue(r["closed_manifold_named"])
        self.assertAlmostEqual(r["signed_volume_m3"], 1.0, places=9)
        self.assertEqual(r["euler_characteristic_named"], 2)
        self.assertEqual(r["vertices_after_weld_named"], 8)
        self.assertEqual(r["degenerate_dropped_named"], 1)
        self.assertTrue(r["healing_executed_on_declared_mesh_named"])
        self.assertFalse(r["analytic_brep_production_named"])

    def test_healing_aberto_sem_volume(self):
        r = k.brep_healing_execute_mesh(
            [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0]],
            [[0, 1, 2], [0, 2, 3]])
        self.assertFalse(r["closed_manifold_named"])
        self.assertIsNone(r["signed_volume_m3"])
        self.assertEqual(len(r["boundary_edges_named"]), 4)
        with self.assertRaises(ValueError):
            k.brep_healing_execute_mesh([[0, 0, 0]], [[0, 1, 2]])

    def test_ssi_cilindro_plano_elipse(self):
        r = k.ssi_cylinder_plane_refine(
            [[1.1, 0, 0.5]], [0, 0, 0], [0, 0, 1], 1.0,
            [0, 0.6, 0.8], 0.0)
        self.assertEqual(r["intersection_kind_named"], "elipse")
        self.assertAlmostEqual(r["semi_major_m"], 1.25)
        self.assertLess(r["max_residual_m_named"], 1e-9)
        p = r["refined_points"][0]
        self.assertAlmostEqual(math.hypot(p[0], p[1]), 1.0, places=9)
        self.assertAlmostEqual(0.6 * p[1] + 0.8 * p[2], 0.0, places=9)
        self.assertFalse(r["nurbs_ssi_production_named"])
        with self.assertRaises(ValueError):  # plano longe do cilindro
            k.ssi_cylinder_plane_refine(
                [[0, 2, 0]], [0, 0, 0], [0, 0, 1], 1.0, [0, 1, 0], 2.0)


class TestNestingClasseA(unittest.TestCase):
    def test_retalho_maximo(self):
        r = k.nesting_remnant_maximal_rectangles(
            [{"name": "A", "x": 0, "y": 0, "w": 1, "d": 1}], 2, 1)
        self.assertEqual(r["largest_remnant_named"]["area_m2"], 1.0)
        self.assertEqual(r["largest_remnant_named"]["x"], 1.0)
        self.assertEqual(r["free_area_m2"], 1.0)
        self.assertFalse(r["gcode_generated_named"])
        with self.assertRaises(ValueError):  # sobrepostos
            k.nesting_remnant_maximal_rectangles(
                [{"x": 0, "y": 0, "w": 1, "d": 1},
                 {"x": 0.5, "y": 0, "w": 1, "d": 1}], 2, 1)

    def test_g2_reta_e_salto_curvatura(self):
        r = k.class_a_g2_join_audit(
            [[0, 0], [1, 0], [2, 0], [3, 0]],
            [[3, 0], [4, 0], [5, 0], [6, 0]])
        self.assertTrue(r["g0_named"] and r["g1_named"]
                        and r["g2_named"])
        s = k.class_a_g2_join_audit(
            [[0, 0], [0.3, 0.4], [0.7, 0.4], [1, 0]],
            [[1, 0], [1.3, -0.4], [1.7, -0.4], [2, 0]])
        self.assertTrue(s["g1_named"])
        self.assertFalse(s["g2_named"])  # curvatura troca de sinal
        self.assertGreater(s["kappa_jump_1_m"], 1.0)
        self.assertFalse(s["gpu_executed_named"])


class TestDwgSinapi(unittest.TestCase):
    def test_dwg_inventario_quarentena(self):
        r = k.dwg_inventory_risk_gate([
            {"name": "a.dwg", "header_hex": "414331303332",
             "source": "cliente", "size_bytes": 10, "sha256": "aa"},
            {"name": "b.dwg", "header_hex": "4143"},
            {"name": "c.dwg", "header_hex": "414331303332",
             "source": "cliente", "sha256": "aa"}])
        self.assertEqual(r["ready_for_conversion_named"], ["a.dwg"])
        self.assertEqual(r["quarantine_named"], ["b.dwg", "c.dwg"])
        self.assertEqual(r["files_named"][0]["version_named"], "2018")
        self.assertFalse(r["binary_parse_executed_named"])

    def test_sinapi_sem_media_entre_estados(self):
        ref = {"uf": "MG", "regime": "desonerado",
               "data_base": "2026-11"}
        r = k.catalog_sinapi_quarantine_compare([
            {"name": "p1", "price_brl": 100, "source": "declarado",
             **ref},
            {"name": "p2", "price_brl": 110, "source": "declarado",
             **ref},
            {"name": "p3", "price_brl": 90, "uf": "SP",
             "regime": "desonerado", "data_base": "2026-11",
             "source": "declarado"}], ref)
        self.assertEqual([e["name"] for e in r["comparable_named"]],
                         ["p1", "p2"])
        self.assertEqual([e["name"] for e in r["quarantine_named"]],
                         ["p3"])
        self.assertEqual(r["median_comparable_brl"], 105.0)
        self.assertFalse(r["cross_state_average_named"])
        with self.assertRaises(ValueError):
            k.catalog_sinapi_quarantine_compare([], {"uf": "MG"})


class TestMcpLoo(unittest.TestCase):
    def test_idempotencia_replay_e_conflito(self):
        r = k.mcp_idempotency_audit([
            {"id": "s1", "tool": "buscar", "action": "read"},
            {"id": "s2", "tool": "publicar", "action": "publish",
             "idempotency_key": "k1", "args": {"a": 1}},
            {"id": "s3", "tool": "publicar", "action": "publish",
             "idempotency_key": "k1", "args": {"a": 1}},
            {"id": "s4", "tool": "publicar", "action": "publish",
             "idempotency_key": "k1", "args": {"a": 2}},
            {"id": "s5", "tool": "apagar", "action": "delete"}])
        self.assertEqual(len(r["accepted_named"]), 3)
        self.assertTrue(r["accepted_named"][2]["deduplicated_named"])
        self.assertEqual(len(r["refused_named"]), 2)
        self.assertFalse(r["safe_to_replay_named"])
        self.assertFalse(r["executed_named"])
        self.assertEqual(len(r["plan_hash"]), 64)

    def test_loo_contra_baseline(self):
        r = k.surrogate_loo_validation([
            {"x": [0, 0], "y": 1}, {"x": [1, 0], "y": 2},
            {"x": [0, 1], "y": 3}, {"x": [1, 1], "y": 4},
            {"x": [0.5, 0.5], "y": 2.5}])
        self.assertEqual(len(r["residuals_named"]), 5)
        self.assertAlmostEqual(r["residuals_named"][4], 0.0, places=9)
        self.assertLess(r["loo_named"]["rmse"],
                        r["baseline_mean_loo_named"]["rmse"])
        self.assertGreater(r["skill_vs_baseline_named"], 0)
        self.assertFalse(r["solver_replaced_named"])
        with self.assertRaises(ValueError):
            k.surrogate_loo_validation([{"x": [0], "y": 1}])


class TestRotasBotoes(unittest.TestCase):
    def test_totais_e_exercicio(self):
        self.assertEqual(len(api.ROUTES), 155)
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 148)
        for items in painel.SAMPLES.values():
            for _title, route, payload in items:
                status, _body = api.call_wsgi("POST", route, payload)
                self.assertEqual(status, 200, route)


if __name__ == "__main__":
    unittest.main()
