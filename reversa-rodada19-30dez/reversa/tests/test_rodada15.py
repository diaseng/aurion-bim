"""Rodada 15 (continuação 16): DXF round-trip/DWG recusado, catálogo
dependências, atlas multi-carta, clash triângulos exato, SSI
superfície×superfície, Classe-A interativa HTML, nesting retalhos,
casca volume/Euler; 99/92."""
import math, unittest
from reversa import api, kernel_rodada15 as k, painel

PLANO = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
PLANO5 = [[[i / 3, j / 3, 0.5] for j in range(4)] for i in range(4)]
RAMPA = [[[i / 3, j / 3, i / 3] for j in range(4)] for i in range(4)]
CUBE_V = [[0,0,0],[1,0,0],[1,1,0],[0,1,0],
          [0,0,1],[1,0,1],[1,1,1],[0,1,1]]
CUBE_TRIS = [[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],
             [1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]


def cube_patches():
    faces = [[[0,0,0],[0,1,0],[1,1,0],[1,0,0]],
             [[0,0,1],[1,0,1],[1,1,1],[0,1,1]],
             [[0,0,0],[1,0,0],[1,0,1],[0,0,1]],
             [[0,1,0],[0,1,1],[1,1,1],[1,1,0]],
             [[0,0,0],[0,0,1],[0,1,1],[0,1,0]],
             [[1,0,0],[1,1,0],[1,1,1],[1,0,1]]]
    return [[[[a[m] + (b[m] - a[m]) * i / 3 + (d[m] - a[m]) * j / 3
               for m in range(3)] for j in range(4)]
             for i in range(4)] for a, b, _c, d in faces]


class TestDxfCatalogo(unittest.TestCase):
    def test_roundtrip_certificado(self):
        r = k.dxf_write_roundtrip([
            {"type": "LINE", "p1": [0, 0], "p2": [3, 4]},
            {"type": "CIRCLE", "center": [0, 0], "radius": 1},
            {"type": "ARC", "center": [0, 0], "radius": 2,
             "start_deg": 0, "end_deg": 90},
            {"type": "LWPOLYLINE",
             "points": [[0, 0], [2, 0], [2, 2], [0, 2]],
             "closed": True},
            {"type": "TEXT", "insertion": [0, 3],
             "value": "MEDIDA 120", "height": 0.25}])
        self.assertAlmostEqual(r["analytic_length"], 13 + 3 * math.pi)
        self.assertEqual(r["roundtrip_length_deviation"], 0.0)
        self.assertTrue(r["roundtrip_types_match"])
        self.assertIn("DWG binário", r["limits"])

    def test_dwg_binario_recusado_nomeado(self):
        with self.assertRaises(ValueError) as ctx:
            k.dxf_write_roundtrip(
                [{"type": "LINE", "p1": [0, 0], "p2": [1, 1]}],
                dwg_header="AC1032")
        self.assertIn("DWG binário recusado nomeado", str(ctx.exception))
        self.assertIn("Autodesk à frente", str(ctx.exception))

    def test_dependencias_licenca_efetiva_e_revogacao(self):
        r = k.catalog_dependency_gate([
            {"sku": "A", "license": "licenca-comercial-declarada"},
            {"sku": "B", "license": "mit", "depends_on": ["A"]},
            {"sku": "C", "license": "cc-by", "depends_on": ["B"]},
            {"sku": "D", "license": "mit", "depends_on": ["E"]},
            {"sku": "E", "license": "cc0"}], revoked_skus=["E"])
        self.assertEqual(r["install_order"], ["A", "B", "C"])
        eff = {a["sku"]: a["effective_license"] for a in r["accepted"]}
        self.assertEqual(eff["C"], "licenca-comercial-declarada")
        self.assertEqual(r["refused_count"], 2)

    def test_ciclo_recusado_nomeado(self):
        with self.assertRaises(ValueError):
            k.catalog_dependency_gate([
                {"sku": "A", "license": "mit", "depends_on": ["B"]},
                {"sku": "B", "license": "mit", "depends_on": ["A"]}])


class TestAtlasClash(unittest.TestCase):
    def test_atlas_cubo_seis_cartas_distorcao_um(self):
        r = k.uv_atlas_multichart(CUBE_V, CUBE_TRIS)
        self.assertEqual(r["chart_count"], 6)
        self.assertAlmostEqual(r["area_distortion_mean"], 1.0)
        self.assertTrue(r["uv_in_unit_square"])
        self.assertGreater(r["occupancy"], 0.6)
        self.assertLessEqual(r["occupancy"], 1.0)
        self.assertEqual(r["mip_levels"], 11)

    def test_clash_triangulos_segmento_exato(self):
        r = k.triangle_clash_exact([
            {"id": "A", "triangles": [[[0,0,0],[2,0,0],[0,2,0]]]},
            {"id": "B", "triangles":
             [[[0.5,0.5,-1],[0.5,0.5,1],[0.5,1.5,0]]]},
            {"id": "C", "triangles": [[[5,5,5],[6,5,5],[5,6,5]]]}])
        verdicts = {(p["a"], p["b"]): p for p in r["pairs"]}
        self.assertEqual(verdicts[("A", "B")]["verdict"],
                         "intersecao_exata")
        self.assertAlmostEqual(
            verdicts[("A", "B")]["total_intersection_length_m"], 1.0)
        self.assertEqual(verdicts[("A", "C")]["verdict"],
                         "sem_intersecao")


class TestSsiClasseA(unittest.TestCase):
    def test_ssi_superficies_curva_um_residuo_zero(self):
        r = k.nurbs_ssi_surface_surface(PLANO5, RAMPA)
        self.assertFalse(r["empty_named"])
        self.assertGreaterEqual(r["point_count"], 5)
        self.assertAlmostEqual(r["polyline_length_m"], 1.0, places=6)
        self.assertLess(r["max_residual_m"], 1e-9)

    def test_ssi_sem_intersecao_nomeado(self):
        alto = [[[i / 3, j / 3, 2] for j in range(4)]
                for i in range(4)]
        r = k.nurbs_ssi_surface_surface(alto, RAMPA)
        self.assertTrue(r["empty_named"])

    def test_classe_a_interativa_sem_referencia_externa(self):
        r = k.classe_a_interactive_html(PLANO)
        self.assertEqual(r["external_references"], 0)
        for hook in ("pointerdown", "pointermove", "canvas"):
            self.assertIn(hook, r["html"])
        proof = r["drag_proof"]
        self.assertTrue(proof["dragged_point_preserved"])
        self.assertEqual(proof["highlight_jump_deg_before"], 0.0)
        self.assertGreater(proof["highlight_jump_deg_raw_drag"],
                           proof["highlight_jump_deg_after_fairing"])


class TestNestingCasca(unittest.TestCase):
    def test_retalho_absorve_sem_chapa_nova(self):
        r = k.nesting_remnants(
            [{"name": "Q", "w": 1, "d": 1, "qty": 2}], 2, 2,
            remnants=[{"id": "RET-1", "w": 2, "d": 1}])
        self.assertEqual(r["new_sheet_count"], 0)
        self.assertEqual(r["remnant_bins_used"], 1)
        self.assertEqual(r["utilization_of_used_bins"], 1.0)

    def test_excedente_abre_chapa_e_gera_retalho(self):
        r = k.nesting_remnants(
            [{"name": "Q", "w": 1, "d": 1, "qty": 3}], 2, 2,
            remnants=[{"id": "RET-1", "w": 2, "d": 1}])
        self.assertEqual(r["new_sheet_count"], 1)
        self.assertGreaterEqual(r["remnant_generated_count"], 1)

    def test_casca_cubo_volume_euler_exatos(self):
        r = k.shell_volume_convergence(cube_patches(), samples=5)
        self.assertTrue(r["closed_named"])
        self.assertEqual(r["fine"]["euler"], 2)
        self.assertAlmostEqual(r["fine"]["volume_m3"], 1.0)
        self.assertAlmostEqual(r["fine"]["area_m2"], 6.0)
        self.assertEqual(r["volume_convergence_delta_m3"], 0.0)

    def test_casca_aberta_nomeada(self):
        r = k.shell_volume_convergence([PLANO], samples=5)
        self.assertFalse(r["closed_named"])
        self.assertGreater(r["fine"]["open_edge_count"], 0)


class TestFiacao(unittest.TestCase):
    def test_99_rotas_92_botoes_todos_reais(self):
        self.assertEqual(len(api.ROUTES), 131)  # 91 + 8 rodada15
        total = sum(len(v) for v in painel.SAMPLES.values())
        self.assertEqual(total, 124)  # 84 + 8 rodada15
        route_paths = {p for _, p, _, _, _ in api.ROUTES}
        for cards in painel.SAMPLES.values():
            for _title, route, payload in cards:
                self.assertIn(route, route_paths)
                status, _ct, _body = api.dispatch("POST", route, payload)
                self.assertEqual(status, 200, route)

    def test_erros_nomeados(self):
        status, _ct, body = api.dispatch(
            "POST", "/api/aurion/dxf-roundtrip",
            {"entities": [{"type": "LINE", "p1": [0, 0],
                           "p2": [1, 1]}],
             "dwg_header": "AC1032"})
        self.assertEqual(status, 400)
        self.assertIn("DWG binário recusado", body)
        status, _ct, _b = api.dispatch(
            "GET", "/api/harpya/nurbs-ssi-superficies")
        self.assertEqual(status, 405)


if __name__ == "__main__":
    unittest.main()
