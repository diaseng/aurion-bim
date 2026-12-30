"""Rodada 7 (30/12/2026): casca fechada planar IFC4 costurada com
validação Euler/manifold/gênero, retalho cilíndrico/esférico aparado
IFC4 com área exata, booleana exata prisma não convexo × convexo via
ear clipping, fiação 40 rotas/33 botões."""
import json, math, unittest
from reversa import api, kernel_rodada7 as k, painel

CUBE_V = [[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]]
CUBE_F = [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
L_POLY = [[0,0],[2,0],[2,1],[1,1],[1,2],[0,2]]

def l_shell():
    verts = [[x, y, 0] for x, y in L_POLY] + [[x, y, 1] for x, y in L_POLY]
    faces = [list(reversed(range(6))), list(range(6, 12))]
    for i in range(6):
        j = (i + 1) % 6
        faces.append([i, j, j + 6, i + 6])
    return verts, faces

def ring_shell():
    outer = [[0,0],[3,0],[3,3],[0,3]]; inner = [[1,1],[2,1],[2,2],[1,2]]
    verts = ([[x, y, 0] for x, y in outer] + [[x, y, 1] for x, y in outer]
             + [[x, y, 0] for x, y in inner]
             + [[x, y, 1] for x, y in inner])
    faces = []
    for i in range(4):
        j = (i + 1) % 4
        faces += [[4+i, 4+j, 12+j, 12+i], [j, i, 8+i, 8+j],
                  [i, j, 4+j, 4+i], [8+j, 8+i, 12+i, 12+j]]
    return verts, faces

class CascaFechada(unittest.TestCase):
    def test_cubo_euler_volume(self):
        r = k.validate_closed_shell(CUBE_V, CUBE_F)
        self.assertEqual((r["vertex_count"], r["edge_count"],
                          r["face_count"]), (8, 12, 6))
        self.assertEqual(r["euler_characteristic"], 2)
        self.assertEqual(r["genus"], 0)
        self.assertAlmostEqual(r["volume_m3"], 1.0, places=12)
        self.assertAlmostEqual(r["surface_area_m2"], 6.0, places=12)
        for coord in r["centroid_m"]:
            self.assertAlmostEqual(coord, 0.5, places=12)

    def test_cubo_ifc_roundtrip_costura(self):
        text, _rep = k.write_ifc_closed_shell("cubo", CUBE_V, CUBE_F)
        self.assertIn("IFCADVANCEDBREP", text)
        self.assertIn("IFCCLOSEDSHELL", text)
        back = k.read_ifc_closed_shell(text)
        self.assertEqual((back["vertex_count"], back["edge_count"],
                          back["face_count"]), (8, 12, 6))
        self.assertEqual(back["euler_characteristic"], 2)
        self.assertTrue(back["seam_edge_uses_opposite"])
        self.assertEqual(back["dangling_refs"], [])
        self.assertAlmostEqual(back["volume_m3"], 1.0, places=9)

    def test_prisma_L_nao_convexo(self):
        verts, faces = l_shell()
        r = k.validate_closed_shell(verts, faces)
        self.assertEqual((r["vertex_count"], r["edge_count"],
                          r["face_count"]), (12, 18, 8))
        self.assertAlmostEqual(r["volume_m3"], 3.0, places=12)
        self.assertAlmostEqual(r["centroid_m"][0], 5 / 6, places=12)
        text, _ = k.write_ifc_closed_shell("L", verts, faces)
        self.assertAlmostEqual(k.read_ifc_closed_shell(text)["volume_m3"],
                               3.0, places=9)

    def test_anel_genero_1(self):
        verts, faces = ring_shell()
        r = k.validate_closed_shell(verts, faces)
        self.assertEqual(r["euler_characteristic"], 0)  # 16-32+16
        self.assertEqual(r["genus"], 1)
        self.assertAlmostEqual(r["volume_m3"], 8.0, places=12)  # (9-1)*1
        text, _ = k.write_ifc_closed_shell("anel", verts, faces)
        back = k.read_ifc_closed_shell(text)
        self.assertEqual(back["genus"], 1)
        self.assertAlmostEqual(back["volume_m3"], 8.0, places=9)

    def test_recusas_nomeadas(self):
        aberta = CUBE_F[:-1]  # sem uma face
        virada = [list(reversed(CUBE_F[0]))] + CUBE_F[1:]
        invertida = [list(reversed(f)) for f in CUBE_F]
        nao_planar_v = [list(v) for v in CUBE_V]; nao_planar_v[6] = [1, 1, 1.2]
        duplicado_v = CUBE_V + [[0, 0, 0]]
        dois_cubos_v = CUBE_V + [[x + 3, y, z] for x, y, z in CUBE_V]
        dois_cubos_f = CUBE_F + [[i + 8 for i in f] for f in CUBE_F]
        casos = [(CUBE_V, aberta), (CUBE_V, virada), (CUBE_V, invertida),
                 (nao_planar_v, CUBE_F), (duplicado_v, CUBE_F),
                 (dois_cubos_v, dois_cubos_f)]
        for verts, faces in casos:
            with self.assertRaises(ValueError):
                k.validate_closed_shell(verts, faces)

class SuperficieAparada(unittest.TestCase):
    def test_cilindro_quarto_area_exata(self):
        patch = {"type": "cylinder", "radius": 0.5, "theta0_deg": 0,
                 "theta1_deg": 90, "z0": 0, "z1": 2}
        text, rep = k.write_ifc_curved_patch("cil", patch)
        self.assertIn("IFCCYLINDRICALSURFACE", text)
        self.assertAlmostEqual(rep["area_m2"], math.pi / 2, places=12)
        back = k.read_ifc_curved_patch(text)
        self.assertTrue(back["loop_closed"])
        self.assertLess(back["max_endpoint_deviation_m"], 1e-9)
        self.assertAlmostEqual(back["area_m2"], math.pi / 2, places=7)
        self.assertEqual(back["dangling_refs"], [])

    def test_esfera_faixa_area_exata(self):
        # R=2, Δθ=90°, φ -30..30: 4·(π/2)·(sin30-sin(-30)) = 2π
        patch = {"type": "sphere", "radius": 2, "theta0_deg": -30,
                 "theta1_deg": 60, "lat0_deg": -30, "lat1_deg": 30}
        text, rep = k.write_ifc_curved_patch("esf", patch)
        self.assertIn("IFCSPHERICALSURFACE", text)
        self.assertAlmostEqual(rep["area_m2"], 2 * math.pi, places=12)
        back = k.read_ifc_curved_patch(text)
        self.assertAlmostEqual(back["area_m2"], 2 * math.pi, places=7)
        self.assertAlmostEqual(back["lat_deg"][0], -30.0, places=6)
        self.assertAlmostEqual(back["lat_deg"][1], 30.0, places=6)

    def test_cilindro_eixo_girado(self):
        patch = {"type": "cylinder", "radius": 1, "origin": [1, 2, 3],
                 "axis": [0, 1, 0], "ref_direction": [1, 0, 0],
                 "theta0_deg": 10, "theta1_deg": 200, "z0": -1, "z1": 0.5}
        text, rep = k.write_ifc_curved_patch("gir", patch)
        esperado = math.radians(190) * 1.5
        self.assertAlmostEqual(rep["area_m2"], esperado, places=12)
        back = k.read_ifc_curved_patch(text)
        self.assertAlmostEqual(back["area_m2"], esperado, places=7)
        self.assertLess(back["max_endpoint_deviation_m"], 1e-9)

    def test_recusas_nomeadas(self):
        ruins = [
            {"type": "cylinder", "radius": 1, "theta0_deg": 0,
             "theta1_deg": 360, "z0": 0, "z1": 1},      # seam
            {"type": "sphere", "radius": 1, "theta0_deg": 0,
             "theta1_deg": 90, "lat0_deg": 0, "lat1_deg": 90},  # polo
            {"type": "cylinder", "radius": 1, "theta0_deg": 90,
             "theta1_deg": 0, "z0": 0, "z1": 1},
            {"type": "cone", "radius": 1, "theta0_deg": 0,
             "theta1_deg": 90, "z0": 0, "z1": 1},
            {"type": "cylinder", "radius": -1, "theta0_deg": 0,
             "theta1_deg": 90, "z0": 0, "z1": 1},
        ]
        for patch in ruins:
            with self.assertRaises(ValueError):
                k.write_ifc_curved_patch("t", patch)

class BooleanaNaoConvexa(unittest.TestCase):
    def test_L_vezes_caixa_exato(self):
        # caixa x,y em [0.5,1.5], z em [0,2]: interseção = quadrado 1x1
        # menos entalhe 0.5x0.5 = 0,75; prisma 3, caixa 2
        r = k.prism_convex_boolean(
            L_POLY, 0, 1, {"type": "box", "center": [1, 1, 1],
                           "half": [0.5, 0.5, 1]})
        self.assertTrue(r["exact"])
        self.assertEqual(r["triangle_count"], 4)
        self.assertAlmostEqual(r["prism"]["volume_m3"], 3.0, places=12)
        self.assertAlmostEqual(r["intersection"]["volume_m3"], 0.75,
                               places=12)
        self.assertAlmostEqual(r["union"]["volume_m3"], 4.25, places=12)
        self.assertAlmostEqual(r["prism_minus_other"]["volume_m3"], 2.25,
                               places=12)
        self.assertAlmostEqual(r["other_minus_prism"]["volume_m3"], 1.25,
                               places=12)
        self.assertAlmostEqual(
            sum(r["piece_intersection_volumes_m3"]), 0.75, places=12)

    def test_contido_e_disjunto(self):
        contido = k.prism_convex_boolean(
            L_POLY, 0, 1, {"type": "box", "center": [1, 1, 0.5],
                           "half": [5, 5, 5]})
        self.assertAlmostEqual(contido["intersection"]["volume_m3"], 3.0,
                               places=12)
        self.assertAlmostEqual(contido["prism_minus_other"]["volume_m3"],
                               0.0, places=12)
        disjunto = k.prism_convex_boolean(
            L_POLY, 0, 1, {"type": "box", "center": [10, 10, 0],
                           "half": [1, 1, 1]})
        self.assertEqual(disjunto["intersection"]["volume_m3"], 0.0)
        self.assertIsNone(disjunto["intersection"]["centroid_m"])
        self.assertAlmostEqual(disjunto["union"]["volume_m3"], 11.0,
                               places=12)

    def test_obb_girada_contendo(self):
        s = math.sqrt(2) / 2
        r = k.prism_convex_boolean(
            L_POLY, 0, 1,
            {"type": "obb", "center": [1, 1, 0.5], "half": [3, 3, 1],
             "axes": [[s, s, 0], [-s, s, 0], [0, 0, 1]]})
        self.assertAlmostEqual(r["intersection"]["volume_m3"], 3.0,
                               places=9)

    def test_triangulacao_seta(self):
        arrow = [[0,0],[3,0],[3,1],[4,1],[2,3],[0,1]]
        tris = k.triangulate_polygon(arrow)
        self.assertEqual(len(tris), 4)
        r = k.prism_convex_boolean(
            arrow, 0, 2, {"type": "box", "center": [2, 1, 1],
                           "half": [10, 10, 10]})
        self.assertAlmostEqual(r["intersection"]["volume_m3"], 14.0,
                               places=9)  # base 7 x altura 2

    def test_recusas_nomeadas(self):
        caixa = {"type": "box", "center": [0, 0, 0], "half": [1, 1, 1]}
        with self.assertRaises(ValueError):  # CW
            k.prism_convex_boolean(list(reversed(L_POLY)), 0, 1, caixa)
        with self.assertRaises(ValueError):  # auto-intersectante (laço)
            k.prism_convex_boolean([[0,0],[2,2],[2,0],[0,2]], 0, 1, caixa)
        with self.assertRaises(ValueError):  # z invertido
            k.prism_convex_boolean(L_POLY, 1, 0, caixa)
        with self.assertRaises(ValueError):  # outro não convexo recusado
            verts, faces = l_shell()
            k.prism_convex_boolean(
                L_POLY, 0, 1, {"type": "polyhedron", "vertices": verts,
                               "faces": faces})

class Fiacao(unittest.TestCase):
    def test_rotas_e_botoes(self):
        self.assertEqual(len(api.ROUTES), 51)  # 36 + 4 rodada7 + 4 rodada8
        total = sum(len(c) for c in painel.SAMPLES.values())
        self.assertEqual(total, 44)  # 29 + 4 rodada7 + 4 rodada8
        post = {p for m, p, *_ in api.ROUTES if m == "POST"}
        for cards in painel.SAMPLES.values():
            for _title, route, _payload in cards:
                self.assertIn(route, post)

    def test_exemplos_rodada7_executam(self):
        wanted = {"/api/aurion/casca-fechada-ifc",
                  "/api/aurion/booleana-nao-convexa",
                  "/api/harpya/superficie-aparada-ifc",
                  "/api/harpya/casca-fechada-validar"}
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
            "POST", "/api/harpya/superficie-aparada-ifc",
            {"project_name": "t",
             "patch": {"type": "cylinder", "radius": 1, "theta0_deg": 0,
                       "theta1_deg": 360, "z0": 0, "z1": 1}})
        self.assertEqual(status, 400); self.assertIn("seam", body)
        status, _ct, _b = api.dispatch(
            "GET", "/api/aurion/booleana-nao-convexa")
        self.assertEqual(status, 405)
        status, _ct, _b = api.dispatch("POST", "/api/aurion/inexistente", {})
        self.assertEqual(status, 404)

if __name__ == "__main__":
    unittest.main()
