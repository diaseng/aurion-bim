"""Rodada 20 (continuação 21): tolerância B-rep/saúde modelo/ICP/
isófotas/corte nesting/substituição catálogo/aprendizado ativo/replay
MCP; 139 rotas/132 botões."""
import math
import unittest
from reversa import api, kernel_rodada20 as k, painel


class TestBrepSaude(unittest.TestCase):
    def test_tolerancia_classifica(self):
        r = k.brep_tolerance_stack_audit([
            {"id": "E1", "length_m": 1.0, "gap_m": 0.0005},
            {"id": "E2", "length_m": 0.8, "gap_m": 0.004},
            {"id": "E3", "length_m": 0.0002, "gap_m": 0.0}], 0.001)
        self.assertEqual([e["id"] for e in r["sewable_named"]], ["E1"])
        self.assertEqual(r["excess_gap_named"][0]["excess_m"], 0.003)
        self.assertEqual(r["degenerate_named"], ["E3"])
        self.assertFalse(r["within_tolerance_named"])
        self.assertFalse(r["sewing_executed_named"])
        with self.assertRaises(ValueError):
            k.brep_tolerance_stack_audit(
                [{"id": "E1", "length_m": 1, "gap_m": 0},
                 {"id": "E1", "length_m": 1, "gap_m": 0}])

    def test_saude_modelo_nada_inventado(self):
        r = k.model_health_scorecard([
            {"id": "P1", "type": "parede", "material": "bloco",
             "level": "terreo", "classification": "declarada"},
            {"id": "P2", "type": "parede"}])
        self.assertEqual(r["complete_count"], 1)
        self.assertEqual(r["completeness_ratio"], 0.625)
        self.assertEqual(r["missing_by_field_named"]["material"], 1)
        self.assertFalse(r["values_invented_named"])


class TestIcpIsofotas(unittest.TestCase):
    def test_icp_translacao_exata(self):
        r = k.pointcloud_registration_icp(
            [[0, 0], [1, 0], [0, 1], [1, 1]],
            [[0.1, 0.2], [1.1, 0.2], [0.1, 1.2], [1.1, 1.2]])
        self.assertAlmostEqual(r["rotation_deg"], 0.0, places=6)
        self.assertAlmostEqual(r["translation"][0], 0.1, places=9)
        self.assertAlmostEqual(r["translation"][1], 0.2, places=9)
        self.assertLess(r["rms_m"], 1e-9)
        self.assertFalse(r["real_scan_named"])

    def test_icp_rotacao_local_8(self):
        # ICP local: alinhamento inicial próximo (limite nomeado)
        src = [[0, 0], [4, 0], [0, 3], [4, 3], [1.5, 1],
               [3, 2.2], [0.7, 2.6]]
        t = math.radians(8)
        c, s = math.cos(t), math.sin(t)
        tgt = [[c * x - s * y + 0.4, s * x + c * y - 0.3]
               for x, y in src]
        r = k.pointcloud_registration_icp(src, tgt, iterations=50)
        self.assertAlmostEqual(r["rotation_deg"], 8.0, places=4)
        self.assertLess(r["rms_m"], 1e-6)
        self.assertIn("mínimo local", r["local_convergence_named"])

    def test_isofotas_plano_faixa_unica(self):
        net = [[[i / 3, j / 3, 0.0] for j in range(4)]
               for i in range(4)]
        r = k.class_a_isophote_bands(net, samples=5)
        self.assertEqual(r["max_band_jump_named"], 0)
        self.assertFalse(r["gpu_executed_named"])
        bump = [[[i / 3, j / 3,
                  0.3 if i in (1, 2) and j in (1, 2) else 0]
                 for j in range(4)] for i in range(4)]
        r2 = k.class_a_isophote_bands(bump, samples=9)
        self.assertGreaterEqual(r2["max_band_jump_named"], 0)
        self.assertEqual(len(r2["bands"]), 9)


class TestCorteCatalogo(unittest.TestCase):
    def test_corte_linha_comum_e_tempo(self):
        r = k.nesting_cut_sequence_estimate([
            {"name": "A", "x": 0, "y": 0, "w": 1, "d": 1},
            {"name": "B", "x": 1, "y": 0, "w": 1, "d": 1}],
            cut_speed_m_min=3, pierce_seconds=2)
        self.assertEqual(r["gross_perimeter_m"], 8.0)
        self.assertEqual(r["common_line_saved_m"], 1.0)
        self.assertEqual(r["cut_length_m"], 7.0)
        self.assertAlmostEqual(r["time_estimate_min"],
                               7 / 3 + 4 / 60, places=6)
        self.assertFalse(r["gcode_generated_named"])

    def test_corte_sem_taxa_recusa_tempo(self):
        r = k.nesting_cut_sequence_estimate(
            [{"name": "A", "x": 0, "y": 0, "w": 1, "d": 1}])
        self.assertIsNone(r["time_estimate_min"])
        self.assertIn("não estimado", r["time_refused_named"])

    def test_substituicao_aceita_e_recusa_uf(self):
        orig = {"name": "porta", "dims_m": {"w": 0.8, "h": 2.1},
                "sinapi_price_brl": 850, "uf": "MG",
                "regime": "desonerado", "data_base": "2026-11"}
        sub = {"name": "porta-alt", "dims_m": {"w": 0.802, "h": 2.1},
               "license": "declarada", "source": "cliente",
               "sinapi_price_brl": 820, "uf": "MG",
               "regime": "desonerado", "data_base": "2026-11"}
        r = k.catalog_substitution_gate(orig, sub)
        self.assertTrue(r["accepted_named"])
        self.assertEqual(r["price_delta_brl"], -30.0)
        sub2 = dict(sub, uf="SP")
        r2 = k.catalog_substitution_gate(orig, sub2)
        self.assertFalse(r2["accepted_named"])
        self.assertIn("sinapi_uf_divergente_sem_media",
                      r2["reasons_named"])
        self.assertFalse(r2["cross_state_average_named"])


class TestAtivoReplay(unittest.TestCase):
    def test_aprendizado_ativo_maximin(self):
        r = k.surrogate_active_learning_plan(
            [{"x": [0, 0]}, {"x": [1, 0]}, {"x": [0, 1]}],
            [[0.5, 0.5], [2, 2], [-1, 2]], budget=2)
        idx = [p["candidate_index"] for p in r["next_solver_points"]]
        self.assertNotIn(0, idx)
        self.assertEqual(len(idx), 2)
        self.assertFalse(r["solver_replaced_named"])
        with self.assertRaises(ValueError):
            k.surrogate_active_learning_plan(
                [{"x": [0, 0]}], [[1, 1]], budget=2)

    def test_replay_mcp_recusas(self):
        r = k.mcp_session_replay_audit(
            [{"name": "buscar", "action": "read"},
             {"name": "publicar", "action": "publish"}],
            [{"tool": "buscar"}, {"tool": "publicar"},
             {"tool": "publicar", "approval_named": "dono"},
             {"tool": "apagar"}])
        self.assertEqual(len(r["accepted_named"]), 2)
        self.assertEqual(len(r["refused_named"]), 2)
        self.assertFalse(r["executed_named"])
        self.assertEqual(len(r["manifest_hash"]), 64)


class TestRotasBotoes(unittest.TestCase):
    def test_totais_e_exercicio(self):
        self.assertEqual(len(api.ROUTES), 139)
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 132)
        for items in painel.SAMPLES.values():
            for _title, route, payload in items:
                status, _body = api.call_wsgi("POST", route, payload)
                self.assertEqual(status, 200, route)


if __name__ == "__main__":
    unittest.main()
