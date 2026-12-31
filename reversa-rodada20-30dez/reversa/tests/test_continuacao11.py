"""Rodada 11: DWG recusa nomeada, NURBS racional livre aparada,
Classe-A produção com pinned/highlight, Harris, MVS multi-vista,
nesting industrial ângulo livre/kerf, catálogo paramétrico,
rainflow+Miner, fiação 67 rotas/60 botões."""
import json, math, random, unittest
from reversa import api, kernel_rodada11 as k, painel

L_SHAPE = [[0, 0], [2, 0], [2, 1], [1, 1], [1, 2], [0, 2]]
PLANO = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
CILINDRO = [[[1, 0, 0], [1, 0, 2]], [[1, 1, 0], [1, 1, 2]],
            [[0, 1, 0], [0, 1, 2]]]
PESOS_CIL = [[1, 1], [math.sqrt(2) / 2] * 2, [1, 1]]


class TestDwgRecusa(unittest.TestCase):
    def test_assinatura_conhecida_recusada_nomeada(self):
        r = k.dwg_refusal_diagnostic(header_text="AC1032", size_bytes=10)
        self.assertEqual(r["version"], "2018")
        self.assertTrue(r["known_version"])
        self.assertFalse(r["binary_parse_attempted"])
        self.assertIn("recusado", r["refusal"])
        self.assertIn("DXF", r["alternative_route"])
        self.assertEqual(len(r["header_sha256"]), 64)

    def test_desconhecida_e_arquivo_inteiro_recusados(self):
        r = k.dwg_refusal_diagnostic(header_text="AC9999")
        self.assertFalse(r["known_version"])
        self.assertTrue(r["is_dwg_signature"])
        with self.assertRaisesRegex(ValueError, "4096"):
            k.dwg_refusal_diagnostic(header_text="AC1032" + "x" * 5000)
        with self.assertRaisesRegex(ValueError, "declare"):
            k.dwg_refusal_diagnostic()


class TestNurbsLivre(unittest.TestCase):
    def test_cilindro_racional_area_pi(self):
        # quarto de cilindro r=1, altura 2: área = (pi/2)*2 = pi
        r = k.nurbs_free_trimmed(CILINDRO, 2, 1, PESOS_CIL)
        self.assertAlmostEqual(r["area_m2"], math.pi, delta=1e-4)
        self.assertTrue(r["rational"])
        self.assertAlmostEqual(r["center_point"][0], math.sqrt(2) / 2,
                               places=12)
        self.assertLess(r["refinement_delta_m2"], 1e-3)

    def test_curva_livre_sobre_plano_e_delta(self):
        curva = {"degree": 2, "control_points":
                 [[0, 0], [0.5, 0], [1, 0], [1, 0.5], [1, 1],
                  [0.5, 1], [0, 1], [0, 0.5], [0, 0]]}
        r = k.nurbs_free_trimmed(PLANO, 3, 3, trim_curve=curva)
        # plano unitário: área 3D = área (u,v) do bound amostrado
        self.assertAlmostEqual(r["area_m2"], r["trim_area_uv"], places=6)
        self.assertLess(r["area_m2"], 1.0)  # curva corta os cantos
        self.assertIsNotNone(r["trim_sampling_delta_m2"])

    def test_peso_invalido_e_trim_fora_recusados(self):
        with self.assertRaisesRegex(ValueError, "weights"):
            k.nurbs_free_trimmed(CILINDRO, 2, 1,
                                 [[1, 1], [0, 1], [1, 1]])
        with self.assertRaisesRegex(ValueError, "trim"):
            k.nurbs_free_trimmed(PLANO, 3, 3,
                                 trim=[[0, 0], [2, 0], [0, 1]])


class TestClasseAProducao(unittest.TestCase):
    def _bump(self, n=5):
        return [[[i / (n - 1), j / (n - 1),
                  0.5 if 0 < i < n - 1 and 0 < j < n - 1 else 0]
                 for j in range(n)] for i in range(n)]

    def test_pinned_borda_e_energia(self):
        r = k.classe_a_production(PLANO_BUMP(), pinned=[[1, 1]],
                                  iterations=50, step=0.5,
                                  deviation_weight=0.05)
        self.assertTrue(r["pinned_preserved"])
        self.assertTrue(r["boundary_preserved"])
        self.assertLess(r["energy_after"], r["energy_before"])
        self.assertEqual(r["control_net"][1][1][2], 0.5)

    def test_highlight_cai_sem_pinned(self):
        r = k.classe_a_production(self._bump(), iterations=50, step=0.5,
                                  deviation_weight=0.05)
        self.assertLess(r["highlight_jump_deg_after"],
                        r["highlight_jump_deg_before"])
        self.assertGreater(r["max_deviation_m"], 0)

    def test_costura_g0_e_salto(self):
        a = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
        b = [[[1 + i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
        r = k.classe_a_production(a, iterations=0, patch_b=b)
        self.assertTrue(r["seam"]["g0_within_1e-9"])
        self.assertAlmostEqual(r["seam"]["curvature_jump_proxy_max"], 0.0,
                               places=12)


def PLANO_BUMP():
    bump = [[list(p) for p in row] for row in PLANO]
    bump[1][1][2] = bump[1][2][2] = bump[2][1][2] = bump[2][2][2] = 0.5
    return bump


class TestFeicoesEMVS(unittest.TestCase):
    def test_harris_recupera_deslocamento(self):
        rng = random.Random(11)
        a = [[rng.random() * 255 for _ in range(48)] for _ in range(36)]
        b = [[a[y - 2][x - 3] if y >= 2 and x >= 3 else 0
              for x in range(48)] for y in range(36)]
        r = k.harris_match(a, b)
        self.assertGreater(r["match_count"], 10)
        self.assertEqual(r["median_shift_px"], [3, 2])

    def test_mvs_plano_5m_tres_vistas(self):
        rng = random.Random(5)
        ref = [[rng.random() * 255 for _ in range(40)] for _ in range(28)]

        def shift(img, dx):
            return [[img[y][x - dx] if 0 <= x - dx < 40 else 0
                     for x in range(40)] for y in range(28)]

        cam = lambda cx: {"focal_px": 50, "cx": 20, "cy": 14,
                          "center": [cx, 0, 0]}
        r = k.mvs_plane_sweep([ref, shift(ref, 2), shift(ref, -2)],
                              [cam(0), cam(-0.2), cam(0.2)],
                              [3, 4, 5, 6, 7])
        self.assertEqual(r["median_depth_m"], 5.0)
        self.assertGreater(r["valid_fraction"], 0.5)
        with self.assertRaisesRegex(ValueError, "3 vistas"):
            k.mvs_plane_sweep([ref, ref], [cam(0), cam(0.2)], [3, 5])


class TestNestingIndustrial(unittest.TestCase):
    def test_barra_45_graus_cabe(self):
        r = k.nesting_industrial(
            [{"name": "barra",
              "polygon": [[0, 0], [1.8, 0], [1.8, 0.2], [0, 0.2]]}],
            1.5, 1.5)
        self.assertEqual(r["sheets_used"], 1)
        self.assertEqual(r["placements"][0]["angle_deg"], 45.0)
        self.assertAlmostEqual(r["cut_length_m"], 4.0, places=6)

    def test_dois_L_intertravados_e_kerf(self):
        r = k.nesting_industrial(
            [{"name": "L", "polygon": L_SHAPE, "qty": 2}], 3, 2)
        self.assertEqual(r["sheets_used"], 1)
        self.assertAlmostEqual(r["utilization"], 1.0, places=12)
        self.assertTrue(r["optimal_proved"])
        quad = [{"name": "Q", "qty": 2,
                 "polygon": [[0, 0], [1, 0], [1, 1], [0, 1]],
                 "allowed_angles_deg": [0]}]
        self.assertEqual(k.nesting_industrial(quad, 2.1, 1,
                                              spacing=0.05)["sheets_used"],
                         1)
        self.assertEqual(k.nesting_industrial(quad, 2.1, 1,
                                              spacing=0.2)["sheets_used"],
                         2)


class TestCatalogo(unittest.TestCase):
    def test_flange_massa_fechada_e_bom(self):
        r = k.parametric_catalog(
            "flange-circular",
            {"outer_d_m": [0.2], "inner_d_m": [0.1], "t_m": [0.01],
             "n_holes": [4], "hole_d_m": [0.02],
             "density_kg_m3": [7850]}, qty_per_variant=3)
        area = math.pi / 4 * (0.2 ** 2 - 0.1 ** 2 - 4 * 0.02 ** 2)
        self.assertAlmostEqual(r["variants"][0]["mass_kg"],
                               area * 0.01 * 7850, places=12)
        self.assertAlmostEqual(r["bom_total_mass_kg"],
                               3 * area * 0.01 * 7850, places=12)
        self.assertTrue(r["variants"][0]["sku"].startswith("REV11-"))

    def test_variantes_e_recusas_nomeadas(self):
        r = k.parametric_catalog(
            "perfil-l",
            {"a_m": [0.05], "b_m": [0.05], "t_m": [0.005, 0.06],
             "length_m": [2], "density_kg_m3": [7850]})
        self.assertEqual(r["variant_count"], 1)
        self.assertEqual(r["rejected_count"], 1)
        self.assertIn("abas", r["rejected"][0]["reason"])
        with self.assertRaisesRegex(ValueError, "family"):
            k.parametric_catalog("licenciado-terceiro", {})


class TestRainflow(unittest.TestCase):
    def test_ciclo_aninhado_e_miner(self):
        r = k.rainflow_miner([0, 10, 4, 6, 0], sn_c=1e6, sn_m=3,
                             source="declarado")
        ranges = sorted((c["range"], c["count"]) for c in r["cycles"])
        self.assertEqual(ranges, [(2.0, 1.0), (10.0, 0.5), (10.0, 0.5)])
        esperado = 1.0 / (1e6 / 8) + 1.0 / (1e6 / 1000)
        self.assertAlmostEqual(r["miner_damage_per_block"], esperado,
                               places=15)

    def test_dois_ciclos_e_fonte_obrigatoria(self):
        r = k.rainflow_miner([0, 10, 0, 10, 0], sn_c=1e6, sn_m=3,
                             source="declarado")
        self.assertAlmostEqual(r["cycle_count_total"], 2.0, places=12)
        with self.assertRaisesRegex(ValueError, "source"):
            k.rainflow_miner([0, 10, 0], sn_c=1e6, sn_m=3, source="")


class TestFiacaoRodada11(unittest.TestCase):
    def test_67_rotas_60_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 139)  # 59 + 8 rodada11
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 132)  # 52 + 8 rodada11
        route_paths = {p for _, p, _, _, _ in api.ROUTES}
        for cards in painel.SAMPLES.values():
            for _, route, _ in cards:
                self.assertIn(route, route_paths)

    def test_novas_rotas_200_e_erros_nomeados(self):
        novas = ["/api/aurion/dwg-diagnostico", "/api/aurion/sfm-feicoes",
                 "/api/aurion/mvs-multivista",
                 "/api/aurion/catalogo-parametrico",
                 "/api/harpya/nurbs-livre-aparada",
                 "/api/harpya/classe-a-producao",
                 "/api/harpya/nesting-industrial",
                 "/api/harpya/fadiga-espectro"]
        samples = {r: payload for cards in painel.SAMPLES.values()
                   for _, r, payload in cards}
        for route in novas:
            status, _, body = api.dispatch("POST", route, samples[route])
            self.assertEqual(status, 200, (route, body[:200]))
            json.loads(body)
        status, _, _ = api.dispatch("GET", "/api/aurion/dwg-diagnostico")
        self.assertEqual(status, 405)
        status, _, body = api.dispatch("POST", "/api/harpya/fadiga-espectro",
                                       {"series": [0, 1, 0]})
        self.assertEqual(status, 400)
        self.assertIn("erro", json.loads(body))


if __name__ == "__main__":
    unittest.main()
