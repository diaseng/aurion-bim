"""Rodada 5 (30/12/2026): clash exato OBB/SAT + volume exato, SDF
tubo/extrusão/revolução, curvatura NURBS analítica, limite Catmull-Clark,
nesting exato com prova, diff de federação/regressão, IFC superfícies
analíticas, fiação 32 rotas/25 botões."""
import json, math, unittest
from reversa import api, kernel_rodada5 as k, painel

CUBE_V = [[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]]
CUBE_F = [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]

class ClashExato(unittest.TestCase):
    def test_obb_alinhado_penetracao_e_mtv(self):
        r = k.obb_clash({"center": [0,0,0], "half": [1,1,1]},
                        {"center": [1.5,0,0], "half": [1,1,1]})
        self.assertTrue(r["clash"])
        self.assertAlmostEqual(r["penetration_depth_m"], 0.5)
        self.assertEqual(r["mtv_m"], [0.5, 0.0, 0.0])
    def test_obb_separado_folga(self):
        r = k.obb_clash({"center": [0,0,0], "half": [1,1,1]},
                        {"center": [3,0,0], "half": [1,1,1]})
        self.assertFalse(r["clash"]); self.assertAlmostEqual(r["axis_gap_m"], 1.0)
    def test_obb_girado_45_graus(self):
        s = math.sqrt(2)/2
        # barra girada 45° sobre barra alinhada: separação mínima é a
        # espessura (z), profundidade exata 0,4
        r = k.obb_clash({"center": [0,0,0], "half": [1,0.2,0.2]},
                        {"center": [0,0,0], "half": [1,0.2,0.2],
                         "axes": [[s,s,0],[-s,s,0],[0,0,1]]})
        self.assertTrue(r["clash"])
        self.assertAlmostEqual(r["penetration_depth_m"], 0.4)
        # afastando em z além da espessura separa
        r2 = k.obb_clash({"center": [0,0,0], "half": [1,0.2,0.2]},
                         {"center": [0,0,0.5], "half": [1,0.2,0.2],
                          "axes": [[s,s,0],[-s,s,0],[0,0,1]]})
        self.assertFalse(r2["clash"])
        self.assertAlmostEqual(r2["axis_gap_m"], 0.1)
    def test_obb_eixos_invalidos_recusados(self):
        with self.assertRaises(ValueError):
            k.obb_clash({"center": [0,0,0], "half": [1,1,1],
                         "axes": [[2,0,0],[0,1,0],[0,0,1]]},
                        {"center": [0,0,0], "half": [1,1,1]})
    def test_volume_exato_caixa_e_esfera(self):
        v = k.exact_overlap_volume(
            {"type": "box", "center": [0,0,0], "half": [1,1,1]},
            {"type": "box", "center": [1.5,0,0], "half": [1,1,1]})
        self.assertAlmostEqual(v["volume_m3"], 2.0)  # 0,5×2×2
        v = k.exact_overlap_volume(
            {"type": "sphere", "center": [0,0,0], "radius": 1},
            {"type": "sphere", "center": [1,0,0], "radius": 1})
        self.assertAlmostEqual(v["volume_m3"], 5*math.pi/12, places=12)
    def test_esfera_caixa_parcial_nao_finge_exato(self):
        v = k.exact_overlap_volume(
            {"type": "sphere", "center": [1,0,0], "radius": 0.5},
            {"type": "box", "center": [0,0,0], "half": [1,1,1]})
        self.assertIsNone(v["volume_m3"]); self.assertFalse(v["exact"])
        c = k.sphere_box_clearance({"center": [2,0,0], "radius": 0.5},
                                   {"center": [0,0,0], "half": [1,1,1]})
        self.assertAlmostEqual(c["clearance_m"], 0.5)

class SdfVarredura(unittest.TestCase):
    def test_pipe_sdf_e_volume_capsula(self):
        self.assertAlmostEqual(k.pipe_sdf([[0,0,0],[2,0,0]], 0.5, (1,0.5,0)), 0.0)
        r = k.sample_volume(lambda p: k.pipe_sdf([[0,0,0],[2,0,0]], 0.5, p),
                            [-0.6,-0.6,-0.6,2.6,0.6,0.6], 48)
        capsule = math.pi*0.25*2 + 4/3*math.pi*0.125
        self.assertAlmostEqual(r["volume_m3_estimate"], capsule, delta=0.05)
    def test_extrusao_e_revolucao(self):
        sq = [[0,0],[1,0],[1,1],[0,1]]
        self.assertAlmostEqual(k.extruded_polygon_sdf(sq, 0, 2, (0.5,0.5,1)), -0.5)
        self.assertGreater(k.extruded_polygon_sdf(sq, 0, 2, (0.5,0.5,3)), 0)
        # cilindro r=1 h=2 por revolução de retângulo (r,z)
        prof = [[0,0],[1,0],[1,2],[0,2]]
        self.assertAlmostEqual(k.revolved_profile_sdf(prof, (0.5,0,1)), -0.5)
        self.assertAlmostEqual(k.revolved_profile_sdf(prof, (1.5,0,1)), 0.5)
        with self.assertRaises(ValueError):
            k.revolved_profile_sdf([[-1,0],[1,0],[1,1]], (0,0,0))

class CurvaturaLimite(unittest.TestCase):
    def test_plano_curvatura_zero(self):
        net = [[[i/3, j/3, 0] for j in range(4)] for i in range(4)]
        r = k.nurbs_curvature(net)
        self.assertAlmostEqual(r["gaussian_curvature"], 0.0, places=12)
        self.assertAlmostEqual(r["mean_curvature"], 0.0, places=12)
    def test_cilindro_racional_k0_h_meio(self):
        w = math.sqrt(2)/2
        net = [[[1,0,0],[1,0,1]], [[1,1,0],[1,1,1]], [[0,1,0],[0,1,1]]]
        r = k.nurbs_curvature(net, 0.5, 0.5, 2, 1, [[1,1],[w,w],[1,1]])
        self.assertAlmostEqual(r["point"][0], w, places=9)
        self.assertAlmostEqual(r["gaussian_curvature"], 0.0, places=9)
        self.assertAlmostEqual(abs(r["mean_curvature"]), 0.5, places=9)
        self.assertAlmostEqual(min(r["principal_curvatures"]), -1.0, places=9)
    def test_sela_z_xy_k_analitico(self):
        net = [[[i/2, j/2, (i/2)*(j/2)] for j in range(3)] for i in range(3)]
        r = k.nurbs_curvature(net, 0.5, 0.5, 2, 2)
        # z=xy em (0,5;0,5): K = -1/(1+x²+y²)² = -4/9
        self.assertAlmostEqual(r["gaussian_curvature"], -4/9, places=9)
    def test_limite_cubo(self):
        r = k.catmull_clark_limit(CUBE_V, CUBE_F)
        self.assertEqual(r["extraordinary_vertices"], 8)
        self.assertAlmostEqual(r["limit_points"][6][0], 0.75)
        self.assertAlmostEqual(r["limit_points"][0][2], 0.25)
        with self.assertRaises(ValueError):
            k.catmull_clark_limit(CUBE_V, [[0,1,2]])

class NestingExato(unittest.TestCase):
    def test_otimo_acima_do_limite_de_area(self):
        r = k.nesting_exato_retangulos(
            [{"name": n, "w": 1.5, "d": 1.5} for n in "ABC"], 2, 2)
        self.assertEqual(r["area_lower_bound"], 2)
        self.assertEqual(r["sheets"], 3)  # provado: 2 chapas impossíveis
        self.assertTrue(r["proven_optimal"])
    def test_quatro_quadrados_uma_chapa_sem_sobreposicao(self):
        r = k.nesting_exato_retangulos(
            [{"name": n, "w": 1, "d": 1} for n in "ABCD"], 2, 2)
        self.assertEqual(r["sheets"], 1)
        placed = r["placements_per_sheet"][0]
        for i, a in enumerate(placed):
            for b in placed[i+1:]:
                self.assertTrue(a["x"]+a["w"] <= b["x"] or b["x"]+b["w"] <= a["x"]
                                or a["y"]+a["d"] <= b["y"] or b["y"]+b["d"] <= a["y"])
    def test_recusas(self):
        with self.assertRaises(ValueError):
            k.nesting_exato_retangulos(
                [{"name": str(i), "w": 0.5, "d": 0.5} for i in range(10)], 2, 2)
        r = k.nesting_exato_retangulos([{"name": "X", "w": 3, "d": 1}], 2, 2)
        self.assertFalse(r["feasible"])

class Federacao(unittest.TestCase):
    ANTES = [{"id": "V1", "bbox": [0,0,2.5,2,1,3], "props": {"m": "c"}},
             {"id": "D1", "bbox": [1,0.2,2.6,3,0.6,2.9], "props": {}},
             {"id": "X1", "bbox": [0,0,0,1,1,1], "props": {}}]
    DEPOIS = [{"id": "V1", "bbox": [0,0,2.5,2,1,3], "props": {"m": "c"}},
              {"id": "D1", "bbox": [1,1.2,2.6,3,1.6,2.9], "props": {"d": 200}},
              {"id": "E1", "bbox": [0,2,0,0.2,2.2,3], "props": {}}]
    def test_diff(self):
        r = k.federacao_diff(self.ANTES, self.DEPOIS)
        self.assertEqual(r["added"], ["E1"]); self.assertEqual(r["removed"], ["X1"])
        self.assertEqual([m["id"] for m in r["moved"]], ["D1"])
        self.assertAlmostEqual(r["max_displacement_m"], 1.0)
        self.assertEqual(r["unchanged"], ["V1"])
        self.assertEqual(r["props_changed"][0]["keys"], ["d"])
    def test_regressao(self):
        r = k.clash_regressao([{"a": "V1", "b": "D1"}],
                              [{"a": "D1", "b": "E1"}, {"a": "D1", "b": "V1"}])
        self.assertTrue(r["regression"])
        self.assertEqual(r["new_clashes"], [["D1", "E1"]])
        self.assertEqual(r["persistent_clashes"], [["D1", "V1"]])
        self.assertEqual(r["resolved_clashes"], [])

class IfcSuperficies(unittest.TestCase):
    def test_roundtrip_sem_refs_pendentes(self):
        text = k.write_ifc_superficies("t", [
            {"type": "cylinder", "radius": 0.3},
            {"type": "sphere", "radius": 1.2},
            {"type": "torus", "major_radius": 2, "minor_radius": 0.4},
            {"type": "plane"},
            {"type": "bspline",
             "control_net": [[[i/3, j/3, 0] for j in range(4)]
                             for i in range(4)]}])
        r = k.read_ifc_superficies(text)
        self.assertEqual(r["dangling_refs"], []); self.assertTrue(r["schema_ifc4"])
        self.assertEqual(sum(r["surface_counts"].values()), 5)
        cyl = [s for s in r["surfaces"] if s["type"] == "IFCCYLINDRICALSURFACE"][0]
        self.assertAlmostEqual(cyl["numbers"][0], 0.3)
    def test_recusas(self):
        with self.assertRaises(ValueError):
            k.write_ifc_superficies("t", [{"type": "dwg"}])
        with self.assertRaises(ValueError):
            k.write_ifc_superficies("t", [{"type": "plane", "axis": [1,0,0],
                                           "ref_direction": [1,0,0]}])

class Fiacao(unittest.TestCase):
    def test_rotas_e_botoes(self):
        self.assertEqual(len(api.ROUTES), 51)  # 32 + 4 rodada6 + 4 rodada7 + 4 rodada8
        total = sum(len(c) for c in painel.SAMPLES.values())
        self.assertEqual(total, 44)  # 25 + 4 rodada6 + 4 rodada7 + 4 rodada8
        post = {p for m, p, *_ in api.ROUTES if m == "POST"}
        for cards in painel.SAMPLES.values():
            for _title, route, _payload in cards:
                self.assertIn(route, post)
    def test_exemplos_rodada5_executam(self):
        wanted = {"/api/aurion/clash-exato", "/api/aurion/federacao-diff",
                  "/api/harpya/nurbs-curvatura", "/api/harpya/nesting-exato",
                  "/api/harpya/ifc-superficies", "/api/harpya/varredura"}
        seen = set()
        for cards in painel.SAMPLES.values():
            for _t, route, payload in cards:
                if route in wanted:
                    seen.add(route)
                    status, _ct, body = api.dispatch("POST", route, payload)
                    self.assertEqual(status, 200, body[:200])
                    json.loads(body)
        self.assertEqual(seen, wanted)
    def test_erros_nomeados(self):
        status, _ct, body = api.dispatch(
            "POST", "/api/harpya/varredura", {"kind": "helice"})
        self.assertEqual(status, 400); self.assertIn("kind", body)
        status, _ct, _b = api.dispatch("GET", "/api/aurion/clash-exato")
        self.assertEqual(status, 405)

if __name__ == "__main__":
    unittest.main()
