"""Rodada 16 (continuação 17): DWG diagnóstico/migração, catálogo
ótimo sob orçamento, clash folga certificada, cura B-rep, SSI ramos,
Classe-A WebGL2, nesting escala certificado, face NURBS com furos;
107/100."""
import math, unittest
from reversa import api, kernel_rodada16 as k, painel

PLANO = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
PLANO5 = [[[i / 3, j / 3, 0.5] for j in range(4)] for i in range(4)]
RAMPA = [[[i / 3, j / 3, i / 3] for j in range(4)] for i in range(4)]
BUMP = [[[i / 3, j / 3, 0.5 if i in (1, 2) and j in (1, 2) else 0]
         for j in range(4)] for i in range(4)]


class TestDwgCatalogo(unittest.TestCase):
    def test_dwg_diagnostico_recusa_e_migracao(self):
        r = k.dwg_migration_diagnosis(header_text="AC1032",
                                      file_size_bytes=4200000)
        self.assertEqual(r["version_public"], "2018")
        self.assertTrue(r["parse_refused_named"])
        self.assertEqual(len(r["migration_plan"]), 4)
        self.assertIn("Autodesk à frente", r["limits"])

    def test_dwg_desconhecido_e_nao_dwg_nomeados(self):
        r = k.dwg_migration_diagnosis(header_text="AC9999")
        self.assertFalse(r["version_known"])
        self.assertTrue(any("fora da tabela" in x
                            for x in r["risks_named"]))
        with self.assertRaises(ValueError):
            k.dwg_migration_diagnosis(header_text="DXF")

    def test_catalogo_otimo_exato_conflito_dependencia(self):
        r = k.catalog_budget_optimizer([
            {"sku": "A", "license": "mit", "cost_brl": 60,
             "value": 10, "conflicts": ["B"]},
            {"sku": "B", "license": "cc-by", "cost_brl": 50,
             "value": 9},
            {"sku": "C", "license": "cc0", "cost_brl": 50,
             "value": 9, "depends_on": ["B"]},
            {"sku": "D", "license": "proprietaria-x",
             "cost_brl": 1, "value": 99}], 100)
        self.assertEqual(r["selected_skus"], ["B", "C"])
        self.assertEqual(r["total_value"], 18.0)
        self.assertEqual(r["total_cost_brl"], 100.0)
        self.assertIn("D", r["refused_named"])
        self.assertTrue(r["certificate"]["optimal_in_declared_space"])


class TestClashBrep(unittest.TestCase):
    def test_folga_certificada_livre_e_violacao(self):
        r = k.clash_clearance_certificate([
            {"id": "A", "uncertainty_m": 0.05,
             "triangles": [[[0,0,0],[1,0,0],[0,1,0]]]},
            {"id": "B", "uncertainty_m": 0.05,
             "triangles": [[[0,0,1],[1,0,1],[0,1,1]]]},
            {"id": "C", "uncertainty_m": 0.01,
             "triangles": [[[0,0,0.05],[1,0,0.05],[0,1,0.05]]]}],
            clearance_m=0.5)
        verdicts = {(p["a"], p["b"]): p for p in r["pairs"]}
        self.assertEqual(verdicts[("A", "B")]["verdict"],
                         "livre_certificado")
        self.assertAlmostEqual(
            verdicts[("A", "B")]["exact_distance_m"], 1.0)
        self.assertEqual(verdicts[("A", "C")]["verdict"],
                         "violacao_definida")
        self.assertEqual(r["possible_named_count"], 0)

    def test_possivel_nomeado_sob_incerteza(self):
        r = k.clash_clearance_certificate([
            {"id": "A", "uncertainty_m": 0.3,
             "triangles": [[[0,0,0],[1,0,0],[0,1,0]]]},
            {"id": "B", "uncertainty_m": 0.3,
             "triangles": [[[0,0,0.6],[1,0,0.6],[0,1,0.6]]]}],
            clearance_m=0.5)
        self.assertEqual(r["pairs"][0]["verdict"], "possivel_nomeado")

    def test_cura_cubo_solda_flip_euler_volume(self):
        card = [c for c in painel.SAMPLES["aurion"]
                if "brep-casca" in c[1]][0]
        r = k.brep_shell_healing(card[2]["vertices"],
                                 card[2]["faces"])
        self.assertEqual(r["welded_count"], 2)
        self.assertEqual(r["orientation_flips"], 1)
        self.assertTrue(r["closed_manifold_named"])
        self.assertEqual(r["euler"], 2)
        self.assertEqual(r["genus"], 0)
        self.assertAlmostEqual(r["signed_volume_m3"], 1.0)


class TestSsiClasseA(unittest.TestCase):
    def test_ssi_um_ramo_transversal_45(self):
        r = k.nurbs_ssi_branch_certificate(PLANO5, RAMPA)
        self.assertEqual(r["branch_count"], 1)
        self.assertAlmostEqual(r["polyline_length_m"], 1.0, places=6)
        self.assertAlmostEqual(r["normal_angle_deg_min"], 45.0,
                               places=4)
        self.assertFalse(r["singular_named"])

    def test_ssi_vazio_nomeado(self):
        alto = [[[i / 3, j / 3, 2] for j in range(4)]
                for i in range(4)]
        r = k.nurbs_ssi_branch_certificate(alto, RAMPA)
        self.assertTrue(r["empty_named"])
        self.assertEqual(r["branch_count"], 0)

    def test_webgl_shader_sem_externo_gpu_nao_afirmada(self):
        r = k.classe_a_webgl_shader(BUMP, bands=8)
        self.assertEqual(r["external_references"], 0)
        self.assertIn("#version 300 es", r["fragment_shader"])
        self.assertIn("webgl2", r["html"])
        self.assertFalse(r["gpu_executed_here"])
        self.assertEqual(sum(r["cpu_reference_band_histogram"]),
                         r["vertex_count"])


class TestNestingFace(unittest.TestCase):
    def test_nesting_escala_gap_zero_certificado(self):
        r = k.nesting_scale_certificate(
            [{"name": "Q", "w": 1, "d": 1, "qty": 100}], 2, 2)
        self.assertEqual(r["sheet_count"], 25)
        self.assertEqual(r["lower_bound_sheets"], 25)
        self.assertEqual(r["gap_sheets"], 0)
        self.assertTrue(r["optimal_certified"])
        self.assertEqual(r["utilization"], 1.0)

    def test_nesting_grao_travado_e_peca_maior_recusada(self):
        r = k.nesting_scale_certificate(
            [{"name": "G", "w": 2, "d": 0.5, "qty": 4,
              "grain_locked": True}], 2, 2)
        self.assertEqual(r["sheet_count"], 1)
        with self.assertRaises(ValueError):
            k.nesting_scale_certificate(
                [{"name": "X", "w": 3, "d": 1}], 2, 2)

    def test_face_com_furo_area_075(self):
        r = k.nurbs_trimmed_face_holes(
            PLANO, [[[0.25, 0.25], [0.75, 0.25], [0.75, 0.75],
                     [0.25, 0.75]]], grid=100)
        self.assertAlmostEqual(r["area_m2"], 0.75, places=6)
        self.assertAlmostEqual(r["hole_area_uv_exact"], 0.25)
        self.assertLess(r["convergence_delta_m2"], 1e-9)

    def test_face_sem_furo_area_um(self):
        r = k.nurbs_trimmed_face_holes(PLANO, grid=40)
        self.assertAlmostEqual(r["area_m2"], 1.0, places=6)


class TestFiacao(unittest.TestCase):
    def test_107_rotas_100_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 139)  # 99 + 8 rodada16
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 132)  # 92 + 8 rodada16
        route_paths = {p for _, p, _, _, _ in api.ROUTES}
        for cards in painel.SAMPLES.values():
            for _title, route, payload in cards:
                self.assertIn(route, route_paths)
                status, _ct, _body = api.dispatch("POST", route,
                                                  payload)
                self.assertEqual(status, 200, route)

    def test_erros_nomeados(self):
        status, _ct, body = api.dispatch(
            "POST", "/api/aurion/dwg-migracao-diagnostico",
            {"header_text": "DXF"})
        self.assertEqual(status, 400)
        self.assertIn("não-DWG", body)
        status, _ct, _b = api.dispatch(
            "GET", "/api/harpya/classe-a-webgl-shader")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main()
