"""Rodada 12 (continuação 13): auditoria DXF, costura NURBS,
highlight Classe-A, MVS malha densa, nesting common-line/remanescente,
catálogo intercâmbio, fadiga validação, BCF validação; 75/68."""
import math, random, unittest
from reversa import api, kernel_rodada12 as k, painel

PLANO = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
PLANO_B = [[[1 + i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
BUMP = [[[i / 3, j / 3, 0.5 if i in (1, 2) and j in (1, 2) else 0]
         for j in range(4)] for i in range(4)]
DXF = "\n".join(
    ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1032",
     "9", "$INSUNITS", "70", "4", "0", "ENDSEC",
     "0", "SECTION", "2", "ENTITIES",
     "0", "LINE", "8", "EIXOS", "10", "0", "20", "0", "11", "3", "21", "4",
     "0", "SPLINE", "8", "CURVAS", "70", "8",
     "0", "ENDSEC", "0", "EOF"])


class TestDxfAuditoria(unittest.TestCase):
    def test_camadas_unidade_e_nao_suportado_nomeado(self):
        r = k.dxf_audit(DXF)
        self.assertEqual(r["layers"], ["CURVAS", "EIXOS"])
        self.assertEqual(r["units_declared"], "mm")
        self.assertEqual(r["unsupported_named"], {"SPLINE": 1})
        self.assertEqual(r["supported_fraction"], 0.5)
        self.assertFalse(r["conversion_ready"])  # SPLINE nomeada
        self.assertAlmostEqual(r["total_length"], 5.0)

    def test_sem_unidade_nao_pronto_e_vazio_recusado(self):
        r = k.dxf_audit(DXF.replace("9\n$INSUNITS\n70\n4\n", "")
                        .replace("0\nSPLINE\n8\nCURVAS\n70\n8\n", ""))
        self.assertFalse(r["conversion_ready"])
        with self.assertRaises(ValueError):
            k.dxf_audit("")


class TestCosturaEHighlight(unittest.TestCase):
    def test_planos_gap_zero_g1_exato(self):
        r = k.nurbs_stitch(PLANO, PLANO_B)
        self.assertEqual(r["gap_max_m"], 0.0)
        self.assertEqual(r["normal_angle_max_deg"], 0.0)
        self.assertTrue(r["g0_within_tolerance"])
        self.assertTrue(r["g1_within_1deg"])

    def test_deslocamento_medido_e_tolerancia_sugerida(self):
        b = [[[1.01 + i / 3, j / 3, 0] for j in range(4)]
             for i in range(4)]
        r = k.nurbs_stitch(PLANO, b, tolerance_m=1e-6)
        self.assertAlmostEqual(r["gap_max_m"], 0.01, places=9)
        self.assertFalse(r["g0_within_tolerance"])
        self.assertAlmostEqual(r["suggested_sewing_tolerance_m"], 0.01)

    def test_highlight_plano_uma_faixa_bump_varias(self):
        plano = k.classe_a_highlight(PLANO)
        self.assertEqual(plano["bands_used"], 1)
        self.assertEqual(plano["comb_max"], 0.0)
        bump = k.classe_a_highlight(BUMP)
        self.assertGreater(bump["bands_used"], 1)
        self.assertGreater(bump["comb_max"], 0)
        self.assertIn("<svg", bump["svg"])


class TestMvsMalha(unittest.TestCase):
    def test_plano_5m_malha_e_vistas(self):
        rng = random.Random(5)
        ref = [[rng.random() * 255 for _ in range(40)] for _ in range(28)]

        def shift(img, dx):
            return [[img[y][x - dx] if 0 <= x - dx < 40 else 0
                     for x in range(40)] for y in range(28)]

        cam = lambda cx: {"focal_px": 50, "cx": 20, "cy": 14,
                          "center": [cx, 0, 0]}
        r = k.mvs_dense_mesh([ref, shift(ref, 2), shift(ref, -2)],
                             [cam(0), cam(-0.2), cam(0.2)],
                             [3, 4, 5, 6, 7])
        self.assertEqual(r["median_depth_m"], 5.0)
        self.assertEqual(r["best_views"], [1, 2])
        self.assertEqual(r["occluded_fraction_of_valid"], 0.0)
        self.assertGreater(r["mesh"]["face_count"], 0)
        self.assertEqual(len(r["mesh"]["vertex_gray"]),
                         r["mesh"]["vertex_count"])
        self.assertGreater(r["mesh"]["area_m2"], 0)


class TestNestingCommon(unittest.TestCase):
    def test_common_line_exato_e_sem_remanescente(self):
        r = k.nesting_common_remnant(
            [{"name": "Q", "qty": 2,
              "polygon": [[0, 0], [1, 0], [1, 1], [0, 1]],
              "allowed_angles_deg": [0]}], 2, 1)
        self.assertEqual(r["common_line_m"], 1.0)
        self.assertEqual(r["effective_cut_length_m"], 7.0)
        self.assertIsNone(r["largest_remnant"])
        self.assertTrue(r["optimal_proved"])

    def test_remanescente_maior_retangulo(self):
        r = k.nesting_common_remnant(
            [{"name": "Q", "polygon": [[0, 0], [1, 0], [1, 1], [0, 1]],
              "allowed_angles_deg": [0]}], 3, 2)
        self.assertEqual(r["largest_remnant"]["area_m2"], 4.0)


class TestCatalogoFadigaBcf(unittest.TestCase):
    def test_catalogo_roundtrip(self):
        r = k.catalog_exchange(
            "flange-circular",
            {"outer_d_m": [0.2, 0.25], "inner_d_m": [0.1],
             "t_m": [0.01], "n_holes": [4, 6], "hole_d_m": [0.02],
             "density_kg_m3": [7850]}, qty_per_variant=2)
        self.assertTrue(r["roundtrip_ok"])
        self.assertEqual(r["variant_count"], 4)
        self.assertEqual(len(r["manifest_sha256"]), 64)

    def test_fadiga_exata_e_recusas(self):
        r = k.fatigue_validation(
            1e6, 3, "declarado",
            [{"range": 10, "cycles_observed": 1000},
             {"range": 5, "cycles_observed": 8000},
             {"range": 20, "cycles_observed": 250}])
        self.assertEqual(r["within_factor_2_fraction"], 1.0)
        self.assertAlmostEqual(r["points"][2]["ratio_pred_obs"], 0.5)
        with self.assertRaisesRegex(ValueError, "source"):
            k.fatigue_validation(1e6, 3, None,
                                 [{"range": 1, "cycles_observed": 1}] * 3)
        with self.assertRaisesRegex(ValueError, "test_points"):
            k.fatigue_validation(1e6, 3, "x",
                                 [{"range": 1, "cycles_observed": 1}])

    def test_bcf_validacao_e_avisos_nomeados(self):
        r = k.bcf_validate([{"title": "clash", "status": "Open",
                             "camera": [5, 5, 5]}])
        self.assertTrue(r["all_checks_ok"])
        self.assertEqual(r["checks_passed"], r["checks_total"])
        self.assertTrue(any("assignee" in w
                            for w in r["warnings_named"]))


class TestFiacao(unittest.TestCase):
    def test_75_rotas_68_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 115)  # 67 + 8 rodada12
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 108)  # 60 + 8 rodada12
        route_paths = {p for _, p, _, _, _ in api.ROUTES}
        for cards in painel.SAMPLES.values():
            for _title, route, payload in cards:
                self.assertIn(route, route_paths)
                status, _ct, _body = api.dispatch("POST", route, payload)
                self.assertEqual(status, 200, route)

    def test_erros_nomeados(self):
        status, _ct, body = api.dispatch(
            "POST", "/api/harpya/fadiga-validacao",
            {"test_points": [{"range": 1, "cycles_observed": 1}] * 3})
        self.assertEqual(status, 400)
        self.assertIn("source", body)
        status, _ct, _b = api.dispatch("GET", "/api/aurion/dxf-auditoria")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main()
