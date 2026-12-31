"""Rodada 18 (continuação 19): conceitos públicos da pesquisa IA
31/12/2026 clean-room — surrogate, validação config, agente allowlist,
layout generativo, cronograma risco, quantitativo, manutenção
preditiva, avanço obra; 123 rotas/116 botões."""
import unittest
from reversa import api, kernel_rodada18 as k, painel

SAMPLES = [{"x": [0, 0], "y": 1}, {"x": [1, 0], "y": 2},
           {"x": [0, 1], "y": 3}, {"x": [1, 1], "y": 4},
           {"x": [0.5, 0.5], "y": 2.5}]


class TestSurrogateValidacao(unittest.TestCase):
    def test_surrogate_confiança_extrapolacao_solver(self):
        r = k.surrogate_triage(SAMPLES, [[0.5, 0.5], [3, 3]],
                               solver_values=[2.6, 9.0], top_k=1)
        by_idx = {c["index"]: c for c in r["candidates_ranked"]}
        self.assertAlmostEqual(by_idx[0]["predicted_y"], 2.5)
        self.assertTrue(by_idx[1]["outside_training_envelope_named"])
        self.assertTrue(by_idx[1]["needs_solver_check_named"])
        self.assertLess(by_idx[1]["confidence_0_1"],
                        by_idx[0]["confidence_0_1"])
        self.assertAlmostEqual(by_idx[0]["residual_abs"], 0.1)
        self.assertIn("conferir no solver", r["limits"])

    def test_surrogate_recusas_nomeadas(self):
        with self.assertRaises(ValueError):
            k.surrogate_triage(SAMPLES[:2], [[0, 0]])
        with self.assertRaises(ValueError):
            k.surrogate_triage(SAMPLES, [[0, 0, 0]])

    def test_validacao_config_achados(self):
        r = k.config_validation({"materials": [{"name": "x"}],
                                 "ai_output_used_as_verdict": True})
        codes = {f["code_named"] for f in r["findings"]}
        self.assertTrue({"unidades_nao_declaradas", "material_sem_fonte",
                         "ia_como_veredito",
                         "sem_condicoes_contorno"} <= codes)
        self.assertFalse(r["ready_for_solver_named"])

    def test_validacao_config_pronta(self):
        r = k.config_validation({
            "units": "SI",
            "mesh": {"element_size_m": 0.01,
                     "refinement_study": "3 malhas"},
            "solver": {"tolerance": 1e-6,
                       "convergence_criterion": "residuo"},
            "boundary_conditions": [{"type": "fixed"},
                                    {"type": "load"}],
            "materials": [{"name": "al", "source": "declarado"}]})
        self.assertTrue(r["ready_for_solver_named"])
        self.assertEqual(r["error_count"], 0)


class TestAgenteLayout(unittest.TestCase):
    def test_allowlist_recusa_e_aprovacao(self):
        r = k.agent_allowlist_plan(
            [{"tool": "buscar", "action": "read", "args": {"q": "x"}},
             {"tool": "apagar", "action": "delete", "args": {}},
             {"tool": "publicar", "action": "publish", "args": {}}],
            [{"tool": "buscar", "required_args": ["q"]},
             {"tool": "publicar"}])
        self.assertFalse(r["executed"])
        self.assertEqual(len(r["refused_named"]), 1)
        self.assertEqual(r["approval_required_count"], 1)
        self.assertEqual(len(r["plan_tip_hash"]), 64)

    def test_layout_restricoes_sem_violacao(self):
        r = k.generative_layout(10, 20, 4, 5, setback_m=1,
                                keepouts=[[0, 15, 10, 20]])
        self.assertEqual(r["site_area_m2"], 200.0)
        self.assertGreaterEqual(r["best_unit_count"], 4)
        for o in r["options_ranked"]:
            self.assertEqual(o["keepout_violations_named"], 0)
        self.assertIn("zoneamento", r["limits"])


class TestCronogramaQuantitativo(unittest.TestCase):
    TASKS = [{"id": "a", "optimistic_days": 8, "most_likely_days": 10,
              "pessimistic_days": 16},
             {"id": "b", "optimistic_days": 18, "most_likely_days": 22,
              "pessimistic_days": 34, "depends_on": ["a"]},
             {"id": "c", "days": 5, "depends_on": ["a"]}]

    def test_cpm_montecarlo(self):
        r = k.schedule_risk(self.TASKS, trials=500, seed=30)
        self.assertEqual(r["deterministic_days"], 32.0)
        self.assertEqual(r["critical_path_named"], ["a", "b"])
        self.assertLessEqual(r["p50_days"], r["p80_days"])
        self.assertGreater(r["criticality_index"]["b"], 0.9)
        r2 = k.schedule_risk(self.TASKS, trials=500, seed=30)
        self.assertEqual(r["p80_days"], r2["p80_days"])  # determinístico

    def test_ciclo_recusado(self):
        with self.assertRaises(ValueError):
            k.schedule_risk([{"id": "a", "days": 1,
                              "depends_on": ["b"]},
                             {"id": "b", "days": 1,
                              "depends_on": ["a"]}])

    def test_quantitativo_preco_so_com_fonte(self):
        els = [{"id": "V1", "type": "viga",
                "bbox": [0, 0, 2.5, 2, 1, 3]},
               {"id": "L1", "type": "laje",
                "footprint": [[0, 0], [4, 0], [4, 5], [0, 5]],
                "z": [3, 3.15]}]
        r = k.quantity_takeoff(els, 0.05, {"viga": 900})
        self.assertAlmostEqual(r["by_type"]["laje"]["volume_m3"], 3.0)
        self.assertIn("price_refused_named", r)
        r2 = k.quantity_takeoff(els, 0.0, {"viga": 900, "laje": 800},
                                price_source="SINAPI MG 12/2026 declarado")
        self.assertAlmostEqual(r2["total_brl"], 900 + 2400)


class TestManutencaoAvanco(unittest.TestCase):
    def test_anomalia_tendencia_limiar(self):
        r = k.predictive_maintenance(
            [10, 10.1, 9.9, 10, 10.2, 9.8, 10, 10.1, 9.9, 10,
             11, 12, 13, 14], threshold=20, window=10)
        self.assertGreaterEqual(r["anomaly_count"], 4)
        self.assertGreater(r["trend_per_step"], 0)
        self.assertGreater(r["steps_to_threshold_estimate"], 0)
        self.assertIn("não certifica", r["limits"])

    def test_avanco_spi_cpi(self):
        r = k.progress_vs_plan(50, 40, 400000, 175000, 180, 90)
        self.assertEqual(r["variance_pp"], -10.0)
        self.assertTrue(r["behind_plan_named"])
        self.assertAlmostEqual(r["spi"], 0.8)
        self.assertAlmostEqual(r["cpi"], 160000 / 175000)
        self.assertAlmostEqual(r["forecast_total_days_by_spi"], 225.0)


class TestRotasBotoes(unittest.TestCase):
    def test_totais_155_148(self):
        self.assertEqual(len(api.ROUTES), 155)
        self.assertEqual(sum(len(v) for v in painel.SAMPLES.values()),
                         148)

    def test_todos_botoes_200(self):
        for cards in painel.SAMPLES.values():
            for _title, route, payload in cards:
                status, _body = api.call_wsgi("POST", route, payload)
                self.assertEqual(status, 200, route)


if __name__ == "__main__":
    unittest.main()
