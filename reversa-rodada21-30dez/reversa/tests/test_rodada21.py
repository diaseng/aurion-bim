"""Rodada 21 (continuação 22): healing B-rep/SSI esfera×plano/
verificador nesting/pente Classe-A/DWG assinatura/compatibilidade
catálogo/transação MCP dry-run/conformal; 147 rotas/140 botões."""
import math
import unittest
from reversa import api, kernel_rodada21 as k, painel


class TestHealingSsi(unittest.TestCase):
    def test_healing_plano_ordenado(self):
        r = k.brep_healing_plan(
            [[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0],
             [1.00001, 0, 0]],
            [[0, 1, 2], [0, 2, 3], [0, 1, 1]])
        self.assertEqual(r["weld_clusters_named"], [[1, 4]])
        self.assertEqual(r["degenerate_faces_named"], [2])
        self.assertTrue(r["boundary_edges_named"])
        self.assertFalse(r["closed_manifold_named"])
        self.assertFalse(r["healing_executed_named"])
        steps = [s["step"] for s in r["healing_plan_ordered"]]
        self.assertEqual(steps[0], "soldar_vertices")
        with self.assertRaises(ValueError):
            k.brep_healing_plan([[0, 0, 0]], [[0, 1, 2]])

    def test_healing_cubo_fechado(self):
        v = [[x, y, z] for z in (0, 1) for y in (0, 1) for x in (0, 1)]
        f = [[0, 2, 3, 1], [4, 5, 7, 6], [0, 1, 5, 4], [2, 6, 7, 3],
             [0, 4, 6, 2], [1, 3, 7, 5]]
        r = k.brep_healing_plan(v, f)
        self.assertTrue(r["closed_manifold_named"])
        self.assertEqual(r["euler_characteristic_after_weld_named"], 2)
        self.assertEqual(r["healing_plan_ordered"], [])

    def test_ssi_esfera_plano_residuo(self):
        r = k.ssi_sphere_plane_refine(
            [[1.1, 0.1, 0.05], [0.1, 1.1, -0.05]], [0, 0, 0], 1.0,
            [0, 0, 2], 0.0)
        self.assertLess(r["max_residual_m_named"], 1e-9)
        self.assertAlmostEqual(r["intersection_circle_radius_m"], 1.0)
        for p in r["refined_points"]:
            self.assertAlmostEqual(math.sqrt(sum(c * c for c in p)),
                                   1.0, places=9)
            self.assertAlmostEqual(p[2], 0.0, places=9)
        self.assertFalse(r["nurbs_ssi_production_named"])
        with self.assertRaises(ValueError):
            k.ssi_sphere_plane_refine([[0, 0, 2]], [0, 0, 0], 1.0,
                                      [0, 0, 1], 2.0)


class TestNestingClasseA(unittest.TestCase):
    def test_verificador_valido_e_alegacao(self):
        r = k.nesting_certificate_verify(
            [{"name": "A", "x": 0, "y": 0, "w": 1, "d": 1},
             {"name": "B", "x": 1.01, "y": 0, "w": 0.99, "d": 0.5}],
            2, 1, kerf_m=0.01, claimed_utilization=0.5)
        self.assertTrue(r["valid_named"])
        self.assertAlmostEqual(r["utilization"], (1 + 0.495) / 2)
        self.assertFalse(r["claim_matches_named"])
        self.assertFalse(r["optimality_proven_named"])

    def test_verificador_sobreposicao_e_fora(self):
        r = k.nesting_certificate_verify(
            [{"name": "A", "x": 0, "y": 0, "w": 1, "d": 1},
             {"name": "B", "x": 0.5, "y": 0, "w": 1, "d": 1},
             {"name": "C", "x": 1.9, "y": 0, "w": 0.5, "d": 0.5}],
            2, 1)
        self.assertFalse(r["valid_named"])
        self.assertEqual(r["outside_named"], ["C"])
        self.assertEqual(len(r["overlap_or_kerf_violation_named"]), 1)

    def test_pente_curvatura(self):
        r = k.class_a_curvature_comb(
            [[0, 0], [0.3, 0.4], [0.7, 0.4], [1, 0]], samples=9)
        self.assertEqual(len(r["comb"]), 9)
        self.assertLess(r["kappa_min_1_m"], 0)  # arco côncavo p/ baixo
        self.assertEqual(r["inflection_sign_changes_named"], 0)
        self.assertFalse(r["gpu_executed_named"])
        reta = k.class_a_curvature_comb(
            [[0, 0], [1, 0], [2, 0], [3, 0]], samples=5)
        self.assertAlmostEqual(reta["kappa_max_1_m"], 0.0, places=12)


class TestDwgCatalogo(unittest.TestCase):
    def test_dwg_assinatura_recusa(self):
        r = k.dwg_signature_diagnosis("414331303332", 123456)
        self.assertEqual(r["signature_named"], "AC1032")
        self.assertEqual(r["version_named"], "2018")
        self.assertTrue(r["known_dwg_named"])
        self.assertFalse(r["binary_parse_executed_named"])
        self.assertIn("recusado", r["refusal_named"])
        r2 = k.dwg_signature_diagnosis("4143")
        self.assertTrue(r2["truncated_header_named"])
        self.assertIsNone(r2["version_named"])
        with self.assertRaises(ValueError):
            k.dwg_signature_diagnosis("zz")

    def test_compatibilidade_versao(self):
        ok = k.catalog_version_compatibility_gate(
            {"name": "porta", "version": "1.2.0"},
            {"name": "porta", "version": "1.3.0",
             "license": "declarada", "source": "cliente"})
        self.assertTrue(ok["compatible_named"])
        self.assertEqual(ok["upgrade_kind_named"], "minor")
        bad = k.catalog_version_compatibility_gate(
            {"name": "porta", "version": "1.2.0"},
            {"name": "porta", "version": "2.0.0"})
        self.assertFalse(bad["compatible_named"])
        self.assertIn("major_quebra_compatibilidade",
                      bad["reasons_named"])
        self.assertIn("licenca_ausente", bad["reasons_named"])
        self.assertFalse(bad["downloaded_or_installed_named"])


class TestMcpConformal(unittest.TestCase):
    def test_transacao_dryrun_rollback(self):
        r = k.mcp_transaction_plan(
            [{"id": "s2", "tool": "publicar", "action": "publish",
              "depends_on": ["s1"], "approval_named": "dono"},
             {"id": "s1", "tool": "buscar", "action": "read"},
             {"id": "s3", "tool": "apagar", "action": "delete"},
             {"id": "s4", "tool": "publicar", "action": "publish"}],
            [{"tool": "buscar"}, {"tool": "publicar"}])
        self.assertEqual(r["order"], ["s1", "s2"])
        self.assertEqual(r["rollback_order_named"], ["s2"])
        self.assertEqual(len(r["refused_named"]), 2)
        self.assertFalse(r["executed_named"])
        self.assertEqual(len(r["plan_hash"]), 64)
        with self.assertRaises(ValueError):
            k.mcp_transaction_plan(
                [{"id": "a", "tool": "buscar", "depends_on": ["b"]},
                 {"id": "b", "tool": "buscar", "depends_on": ["a"]}],
                ["buscar"])

    def test_conformal_intervalo_e_recusa(self):
        res = [0.1, -0.2, 0.05, 0.3, -0.1, 0.15, -0.05, 0.2, 0.0, 0.12]
        r = k.surrogate_conformal_interval(res, 10, alpha=0.2)
        # posto ceil(11*0.8)=9 -> 9o |resíduo| ordenado = 0.2
        self.assertEqual(r["conformal_rank_named"], 9)
        self.assertAlmostEqual(r["half_width"], 0.2)
        self.assertEqual(r["interval_named"], [9.8, 10.2])
        self.assertFalse(r["solver_replaced_named"])
        r2 = k.surrogate_conformal_interval([0.1, 0.2], 10, alpha=0.05)
        self.assertIsNone(r2["interval_named"])
        self.assertIn("insuficientes", r2["refusal_named"])


class TestRotasBotoes(unittest.TestCase):
    def test_totais_e_exercicio(self):
        self.assertEqual(len(api.ROUTES), 147)
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 140)
        for items in painel.SAMPLES.values():
            for _title, route, payload in items:
                status, _body = api.call_wsgi("POST", route, payload)
                self.assertEqual(status, 200, route)


if __name__ == "__main__":
    unittest.main()
