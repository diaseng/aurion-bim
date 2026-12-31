"""Rodada 19 (continuação 20): gaps DWG/B-rep/Classe-A/nesting/
catálogo/MCP/surrogate GP/diff revisões; 131 rotas/124 botões."""
import unittest
from reversa import api, kernel_rodada19 as k, painel

CUBE = [{"edges": [["a","d"],["d","c"],["c","b"],["b","a"]]},
        {"edges": [["e","f"],["f","g"],["g","h"],["h","e"]]},
        {"edges": [["a","b"],["b","f"],["f","e"],["e","a"]]},
        {"edges": [["d","h"],["h","g"],["g","c"],["c","d"]]},
        {"edges": [["a","e"],["e","h"],["h","d"],["d","a"]]},
        {"edges": [["b","c"],["c","g"],["g","f"],["f","b"]]}]
SAMPLES = [{"x": [0, 0], "y": 1}, {"x": [1, 0], "y": 2},
           {"x": [0, 1], "y": 3}, {"x": [1, 1], "y": 4},
           {"x": [0.5, 0.5], "y": 2.5}]

class TestDwgBrep(unittest.TestCase):
    def test_dwg_recusa_nomeada(self):
        r = k.dwg_header_diagnostic("AC1032", 204800, "planta.dwg")
        self.assertEqual(r["version_named"], "2018")
        self.assertTrue(r["binary_parse_refused_named"])
        self.assertTrue(r["quarantine_recommended_named"])
        r2 = k.dwg_header_diagnostic("AC9999")
        self.assertFalse(r2["version_known_named"])
        with self.assertRaises(ValueError):
            k.dwg_header_diagnostic("AC1")

    def test_brep_cubo_fechado_euler(self):
        r = k.brep_shell_audit(CUBE, vertex_count=8)
        self.assertTrue(r["closed_manifold_topology_named"])
        self.assertTrue(r["orientation_consistent_named"])
        self.assertEqual(r["euler"]["v_minus_e_plus_f"], 2)
        self.assertIn("kernel", r["limits"])

    def test_brep_aberto_nomeado(self):
        r = k.brep_shell_audit(CUBE[:5], vertex_count=8)
        self.assertFalse(r["closed_manifold_topology_named"])
        self.assertEqual(len(r["boundary_edges_named"]), 4)

class TestClasseANesting(unittest.TestCase):
    def test_highlight_cpu_sem_gpu(self):
        net = [[[i/3, j/3, 0.3 if i in (1, 2) and j in (1, 2) else 0]
                for j in range(4)] for i in range(4)]
        r = k.class_a_highlight_lines(net, samples=9)
        self.assertEqual(len(r["grid"]), 9)
        self.assertFalse(r["gpu_executed_named"])
        self.assertGreaterEqual(r["max_stripe_jump_named"], 0)

    def test_nesting_gap_certificado(self):
        r = k.nesting_guillotine_certificate(
            [{"name": "Q", "w": 1, "d": 1, "qty": 4},
             {"name": "R", "w": 1, "d": 0.5, "qty": 2}], 2, 2)
        self.assertEqual(r["sheet_count"], 2)
        self.assertEqual(r["area_lower_bound_sheets"], 2)
        self.assertEqual(r["gap_sheets_named"], 0)
        self.assertEqual(r["unplaced_named"], [])

    def test_nesting_maior_que_chapa_nomeado(self):
        r = k.nesting_guillotine_certificate(
            [{"name": "X", "w": 3, "d": 1}], 2, 2,
            allow_rotation=False)
        self.assertEqual(r["unplaced_named"], ["X"])

class TestCatalogoMcp(unittest.TestCase):
    def test_licenca_sinapi_uf_regime_data_base(self):
        r = k.catalog_license_gate([
            {"name": "porta", "license": "declarada",
             "source": "cliente", "sinapi_price_brl": 850,
             "uf": "MG", "regime": "desonerado", "data_base": "2026-11"},
            {"name": "janela", "sinapi_price_brl": 1200}])
        self.assertEqual(r["accepted_count"], 1)
        self.assertEqual(r["quarantine_count"], 1)
        self.assertIn("preco_sinapi_sem_uf_regime_data_base",
                      r["quarantine_named"][0]["reasons_named"])

    def test_mcp_dryrun_aprovacao_recusa(self):
        r = k.mcp_tool_manifest(
            [{"name": "buscar", "action": "read",
              "args": [{"name": "q", "required": True}]},
             {"name": "publicar", "action": "publish", "args": []},
             {"name": "apagar", "action": "delete", "args": []}],
            [{"tool": "buscar"}, {"tool": "publicar"}])
        self.assertFalse(r["executed_named"])
        self.assertEqual(len(r["refused_named"]), 1)
        pub = [m for m in r["manifest"] if m["name"] == "publicar"][0]
        self.assertTrue(pub["approval_required_named"])
        self.assertEqual(len(r["manifest_hash"]), 64)

class TestGpDiff(unittest.TestCase):
    def test_gp_incerteza_extrapolacao(self):
        r = k.surrogate_gp_uncertainty(SAMPLES, [[0.5, 0.5], [3, 3]])
        near, far = r["candidates"]
        self.assertAlmostEqual(near["predicted_mean"], 2.5, places=3)
        self.assertGreater(far["posterior_std_named"],
                           near["posterior_std_named"])
        self.assertTrue(far["needs_solver_check_named"])

    def test_diff_revisoes(self):
        r = k.revision_diff_audit(
            [{"id": "P1", "h": 2.8}, {"id": "P2", "h": 2.8}],
            [{"id": "P1", "h": 3.0}, {"id": "P3", "h": 2.1}])
        self.assertEqual(r["added_named"], ["P3"])
        self.assertEqual(r["removed_named"], ["P2"])
        self.assertEqual(r["changed_named"][0]["changed_fields_named"],
                         ["h"])
        with self.assertRaises(ValueError):
            k.revision_diff_audit([{"id": "P1"}, {"id": "P1"}], [])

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
