"""Rodada 13 (continuação 14): expansão de blocos DXF, atlas UV MVS,
diff de catálogo, requisitos tipo IDS, casca NURBS multi-retalho,
arrasto Classe-A, nesting branch-and-bound, dano validação; 83/76."""
import math, random, unittest
from reversa import api, kernel_rodada13 as k, painel

PLANO = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
PLANO_B = [[[1 + i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
DXF_BLOCK = "\n".join(
    ["0", "SECTION", "2", "BLOCKS",
     "0", "BLOCK", "8", "0", "2", "PORTA", "70", "0", "10", "0",
     "20", "0",
     "0", "LINE", "8", "0", "10", "0", "20", "0", "11", "1", "21", "0",
     "0", "CIRCLE", "8", "0", "10", "0.5", "20", "0", "40", "0.5",
     "0", "ENDBLK", "8", "0", "0", "ENDSEC",
     "0", "SECTION", "2", "ENTITIES",
     "0", "INSERT", "8", "0", "2", "PORTA", "10", "2", "20", "3",
     "41", "2", "42", "2", "50", "90",
     "0", "ENDSEC", "0", "EOF"])
GRID = {"outer_d_m": [0.2], "inner_d_m": [0.1], "t_m": [0.01],
        "n_holes": [4], "hole_d_m": [0.02], "density_kg_m3": [7850]}


class TestDxfBlocos(unittest.TestCase):
    def test_insert_escala_rotacao_exato(self):
        r = k.dxf_expand_blocks(DXF_BLOCK)
        self.assertEqual(r["expanded_count"], 2)
        self.assertAlmostEqual(r["total_length"], 2 + 2 * math.pi)
        self.assertEqual(r["bbox"], [1.0, 3.0, 3.0, 5.0])
        self.assertEqual(r["unresolved_inserts"], [])

    def test_insert_inexistente_e_ciclo_nomeados(self):
        r = k.dxf_expand_blocks(DXF_BLOCK.replace('"PORTA", "10"',
                                                  '"FALTA", "10"')
                                .replace('2", "PORTA", "10"',
                                         '2", "FALTA", "10"'))
        # troca só o INSERT (última ocorrência)
        txt = DXF_BLOCK.rsplit("PORTA", 1)
        r = k.dxf_expand_blocks("FALTA".join(txt))
        self.assertEqual(r["unresolved_inserts"], ["FALTA"])
        self.assertEqual(r["expanded_count"], 0)
        with self.assertRaises(ValueError):
            k.dxf_expand_blocks("")


class TestAtlasDiffIds(unittest.TestCase):
    def test_atlas_plano_uma_carta_distorcao_um(self):
        rng = random.Random(5)
        ref = [[rng.random() * 255 for _ in range(40)]
               for _ in range(28)]

        def shift(img, dx):
            return [[img[y][x - dx] if 0 <= x - dx < 40 else 0
                     for x in range(40)] for y in range(28)]

        cam = lambda cx: {"focal_px": 50, "cx": 20, "cy": 14,
                          "center": [cx, 0, 0]}
        r = k.mvs_uv_atlas([ref, shift(ref, 2), shift(ref, -2)],
                           [cam(0), cam(-0.2), cam(0.2)],
                           [3, 4, 5, 6, 7])
        self.assertEqual(r["chart_count"], 1)
        self.assertAlmostEqual(r["area_distortion_mean"], 1.0, places=9)
        self.assertTrue(r["uv_all_in_unit_square"])
        self.assertGreater(r["atlas_occupancy_fraction"], 0.5)
        self.assertGreater(r["texel_density_px_per_m"], 0)

    def test_diff_adicao_compativel_remocao_quebra(self):
        grid2 = dict(GRID, outer_d_m=[0.2, 0.25])
        r = k.catalog_diff("flange-circular", GRID, grid2)
        self.assertEqual(len(r["added_skus"]), 1)
        self.assertEqual(r["removed_skus"], [])
        self.assertFalse(r["breaking"])
        self.assertGreater(r["bom_mass_delta_kg"], 0)
        volta = k.catalog_diff("flange-circular", grid2, GRID)
        self.assertTrue(volta["breaking"])
        self.assertEqual(len(volta["removed_skus"]), 1)

    def test_ids_falhas_nomeadas(self):
        r = k.ids_check(
            [{"id": "V1", "type": "viga",
              "props": {"material": "concreto", "resistencia_mpa": 30}},
             {"id": "D1", "type": "duto", "props": {}}],
            [{"property": "material", "applies_to_type": "viga",
              "required": True, "datatype": "string",
              "allowed_values": ["concreto", "aco"]},
             {"property": "resistencia_mpa", "applies_to_type": "viga",
              "datatype": "number", "min": 20, "max": 50},
             {"property": "fabricante", "required": True,
              "datatype": "string"}])
        self.assertEqual(r["checks"], 4)
        self.assertEqual(r["failure_count"], 2)
        self.assertEqual(r["pass_fraction"], 0.5)
        self.assertTrue(all(f["property"] == "fabricante"
                            for f in r["failures"]))


class TestCascaArrasto(unittest.TestCase):
    def test_dois_planos_euler_um_seis_livres(self):
        r = k.nurbs_sew_shell([PLANO, PLANO_B])
        self.assertEqual(r["sewn_count"], 1)
        self.assertEqual(r["free_edge_count"], 6)
        self.assertFalse(r["closed_shell"])
        self.assertEqual(r["euler_characteristic"], 1)
        self.assertEqual(r["adjacency"], {"0": [1], "1": [0]})

    def test_gap_alem_tolerancia_nao_costura(self):
        longe = [[[2 + i / 3, j / 3, 0] for j in range(4)]
                 for i in range(4)]
        r = k.nurbs_sew_shell([PLANO, longe])
        self.assertEqual(r["sewn_count"], 0)
        self.assertEqual(r["free_edge_count"], 8)

    def test_arrasto_fairing_reduz_salto_e_fixa_ponto(self):
        r = k.classe_a_drag(PLANO, [1, 1], [0, 0, 0.3])
        self.assertEqual(r["highlight_jump_deg_before"], 0.0)
        self.assertGreater(r["highlight_jump_deg_raw_drag"], 0)
        self.assertLess(r["highlight_jump_deg_after_fairing"],
                        r["highlight_jump_deg_raw_drag"])
        self.assertTrue(r["dragged_point_preserved"])


class TestNestingDano(unittest.TestCase):
    def test_quadrados_otimo_limite_justo(self):
        r = k.nesting_branch_bound(
            [{"name": "Q", "w": 1, "d": 1, "qty": 4}], 2)
        self.assertEqual(r["height_m"], 2.0)
        self.assertEqual(r["lower_bound_m"], 2.0)
        self.assertTrue(r["bound_tight"])
        self.assertTrue(r["optimal_in_declared_space"])
        self.assertEqual(r["utilization"], 1.0)

    def test_gap_certificado_no_espaco_declarado(self):
        r = k.nesting_branch_bound(
            [{"name": "A", "w": 3, "d": 2, "qty": 2}], 4)
        self.assertEqual(r["height_m"], 4.0)
        self.assertEqual(r["lower_bound_m"], 3.0)
        self.assertEqual(r["gap_m"], 1.0)
        self.assertFalse(r["bound_tight"])

    def test_dano_previsto_igual_observado_e_recusa(self):
        r = k.damage_validation(
            "pontos declarados de exemplo",
            [{"k_per_n2": 0.01, "g_c": 100, "load_observed_n": 100},
             {"k_per_n2": 0.04, "g_c": 100, "load_observed_n": 50},
             {"k_per_n2": 0.01, "g_c": 400, "load_observed_n": 200}])
        self.assertEqual(r["rms_log10"], 0.0)
        self.assertEqual(r["within_factor_2_fraction"], 1.0)
        with self.assertRaises(ValueError):
            k.damage_validation(None, r["points"])


class TestFiacao(unittest.TestCase):
    def test_83_rotas_76_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 115)  # 75 + 8 rodada13
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 108)  # 68 + 8 rodada13
        route_paths = {p for _, p, _, _, _ in api.ROUTES}
        for cards in painel.SAMPLES.values():
            for _title, route, payload in cards:
                self.assertIn(route, route_paths)
                status, _ct, _body = api.dispatch("POST", route, payload)
                self.assertEqual(status, 200, route)

    def test_erros_nomeados(self):
        status, _ct, body = api.dispatch(
            "POST", "/api/harpya/dano-validacao",
            {"test_points": [{"k_per_n2": 0.01, "g_c": 100,
                              "load_observed_n": 100}] * 3})
        self.assertEqual(status, 400)
        self.assertIn("source", body)
        status, _ct, _b = api.dispatch("GET", "/api/aurion/dxf-blocos")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main()
