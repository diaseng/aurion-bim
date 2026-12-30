"""Rodada 6 (30/12/2026): volume exato de interseção convexa por
clipping poliédrico (OBB girada inclusa), distância exata entre
convexos, volume esfera×caixa/OBB parcial por Simpson declarado, face
planar aparada IFC4 validada, fiação 36 rotas/29 botões."""
import json, math, unittest
from reversa import api, kernel_rodada6 as k, painel

S = math.sqrt(2) / 2
CUBE = {"type": "box", "center": [0, 0, 0], "half": [1, 1, 1]}
CUBE45 = {"type": "obb", "center": [0, 0, 0], "half": [1, 1, 1],
          "axes": [[S, S, 0], [-S, S, 0], [0, 0, 1]]}

class VolumeConvexoExato(unittest.TestCase):
    def test_caixas_alinhadas_confere_rodada5(self):
        r = k.convex_intersection(
            CUBE, {"type": "box", "center": [1.5, 0, 0], "half": [1, 1, 1]})
        self.assertTrue(r["exact"]); self.assertFalse(r["empty"])
        self.assertAlmostEqual(r["volume_m3"], 2.0, places=12)  # 0,5×2×2
        self.assertAlmostEqual(r["centroid_m"][0], 0.75, places=12)

    def test_cubo_girado_45_volume_analitico(self):
        # prisma octogonal: área 8√2−8, altura 2 => 16√2−16
        r = k.convex_intersection(CUBE, CUBE45)
        self.assertAlmostEqual(r["volume_m3"], 16 * math.sqrt(2) - 16,
                               places=12)
        for coord in r["centroid_m"]:
            self.assertAlmostEqual(coord, 0.0, places=12)
        self.assertEqual(r["face_count"], 10)
        self.assertEqual(r["vertex_count"], 16)

    def test_contido_e_disjunto_e_toque(self):
        small = {"type": "obb", "center": [0, 0, 0],
                 "half": [0.5, 0.25, 0.25],
                 "axes": [[S, S, 0], [-S, S, 0], [0, 0, 1]]}
        big = {"type": "box", "center": [0, 0, 0], "half": [2, 2, 2]}
        self.assertAlmostEqual(
            k.convex_intersection(small, big)["volume_m3"], 0.25, places=12)
        far = {"type": "box", "center": [5, 0, 0], "half": [1, 1, 1]}
        r = k.convex_intersection(CUBE, far)
        self.assertTrue(r["empty"]); self.assertEqual(r["volume_m3"], 0.0)
        touch = {"type": "box", "center": [2, 0, 0], "half": [1, 1, 1]}
        self.assertEqual(k.convex_intersection(CUBE, touch)["volume_m3"], 0.0)

    def test_poliedro_generico_tetraedro(self):
        tet = {"type": "polyhedron",
               "vertices": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]],
               "faces": [[0, 2, 1], [0, 1, 3], [0, 3, 2], [1, 2, 3]]}
        big = {"type": "box", "center": [0, 0, 0], "half": [5, 5, 5]}
        self.assertAlmostEqual(
            k.convex_intersection(tet, big)["volume_m3"], 1 / 6, places=12)
        # metade do tetraedro cortada pelo plano x<=0,5 via caixa fina:
        # volume = 1/6 − tetraedro semelhante de escala 0,5 (1/48)
        half_box = {"type": "box", "center": [-4.5, 0, 0],
                    "half": [5, 5, 5]}
        self.assertAlmostEqual(
            k.convex_intersection(tet, half_box)["volume_m3"],
            1 / 6 - 1 / 48, places=12)

    def test_recusas(self):
        with self.assertRaises(ValueError):  # face invertida/aberta
            k.convex_intersection(
                {"type": "polyhedron",
                 "vertices": [[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]],
                 "faces": [[0, 1, 2], [0, 1, 3], [0, 3, 2], [1, 2, 3]]},
                CUBE)
        with self.assertRaises(ValueError):  # eixo não unitário
            k.convex_intersection(
                {"type": "obb", "center": [0, 0, 0], "half": [1, 1, 1],
                 "axes": [[2, 0, 0], [0, 1, 0], [0, 0, 1]]}, CUBE)
        with self.assertRaises(ValueError):  # type desconhecido
            k.convex_intersection({"type": "dwg"}, CUBE)

class DistanciaExata(unittest.TestCase):
    def test_diagonal_e_testemunhas(self):
        r = k.convex_distance(
            CUBE, {"type": "box", "center": [4, 3, 0], "half": [1, 1, 1]})
        self.assertAlmostEqual(r["distance_m"], math.sqrt(5), places=12)
        pa, pb = r["witness_a_m"], r["witness_b_m"]
        self.assertAlmostEqual(
            math.dist(pa, pb), r["distance_m"], places=12)

    def test_girado_e_sobreposto(self):
        # cubo girado 45° afastado em z: folga exata 0,5 (face×face)
        moved = dict(CUBE45, center=[0, 0, 2.5])
        r = k.convex_distance(CUBE, moved)
        self.assertAlmostEqual(r["distance_m"], 0.5, places=12)
        r = k.convex_distance(CUBE, CUBE45)
        self.assertEqual(r["distance_m"], 0.0); self.assertTrue(r["overlapping"])
        self.assertAlmostEqual(r["overlap_volume_m3"],
                               16 * math.sqrt(2) - 16, places=12)

class EsferaCaixa(unittest.TestCase):
    def test_meia_quarta_oitava_esfera(self):
        cases = [({"center": [1, 0, 0], "half": [1, 2, 2]}, 2 * math.pi / 3),
                 ({"center": [1, 1, 0], "half": [1, 1, 2]}, math.pi / 3),
                 ({"center": [1, 1, 1], "half": [1, 1, 1]}, math.pi / 6)]
        for box, expected in cases:
            r = k.sphere_box_volume({"center": [0, 0, 0], "radius": 1}, box)
            self.assertFalse(r["exact"])  # numérico declarado
            self.assertAlmostEqual(r["volume_m3"], expected, places=10)
            self.assertLess(r["error_estimate_m3"], 1e-9)

    def test_girada_mesmo_volume(self):
        box = {"center": [S, S, 0], "half": [1, 2, 2],
               "axes": [[S, S, 0], [-S, S, 0], [0, 0, 1]]}
        r = k.sphere_box_volume({"center": [0, 0, 0], "radius": 1}, box)
        self.assertAlmostEqual(r["volume_m3"], 2 * math.pi / 3, places=10)
        c = k.sphere_obb_clearance({"center": [3 * S, 3 * S, 0],
                                    "radius": 0.5},
                                   {"center": [0, 0, 0], "half": [1, 1, 1],
                                    "axes": [[S, S, 0], [-S, S, 0],
                                             [0, 0, 1]]})
        self.assertAlmostEqual(c["clearance_m"], 1.5, places=12)

    def test_casos_exatos_triviais(self):
        r = k.sphere_box_volume({"center": [5, 0, 0], "radius": 1}, CUBE
                                | {"center": [0, 0, 0]})
        self.assertTrue(r["exact"]); self.assertEqual(r["volume_m3"], 0.0)
        r = k.sphere_box_volume({"center": [0, 0, 0], "radius": 0.5},
                                {"center": [0, 0, 0], "half": [1, 1, 1]})
        self.assertTrue(r["exact"])
        self.assertAlmostEqual(r["volume_m3"], 4 / 3 * math.pi * 0.125)
        r = k.sphere_box_volume({"center": [0, 0, 0], "radius": 5},
                                {"center": [0, 0, 0], "half": [1, 1, 1]})
        self.assertTrue(r["exact"]); self.assertAlmostEqual(r["volume_m3"], 8.0)

    def test_parcial_generico_limitado(self):
        # esfera r=0,5 centrada na face x=1: exatamente meia esfera
        r = k.sphere_box_volume({"center": [1, 0, 0], "radius": 0.5},
                                {"center": [0, 0, 0], "half": [1, 1, 1]})
        self.assertAlmostEqual(r["volume_m3"], math.pi / 12, places=10)
        # deslocada p/ dentro: entre meia esfera e esfera inteira
        r2 = k.sphere_box_volume({"center": [0.8, 0.3, 0], "radius": 0.5},
                                 {"center": [0, 0, 0], "half": [1, 1, 1]})
        self.assertTrue(math.pi / 12 < r2["volume_m3"]
                        < 4 / 3 * math.pi * 0.125)
        with self.assertRaises(ValueError):
            k.sphere_box_volume({"center": [0, 0, 0], "radius": -1},
                                {"center": [0, 0, 0], "half": [1, 1, 1]})

class FaceAparadaIfc(unittest.TestCase):
    FACE = {"outer": {"type": "polygon",
                      "points": [[0, 0], [2, 0], [2, 1], [0, 1]]},
            "holes": [{"type": "circle", "center": [1, 0.5],
                       "radius": 0.25}]}

    def test_roundtrip_area_e_fechamento(self):
        text = k.write_ifc_face_aparada("t", self.FACE)
        for token in ("IFCADVANCEDFACE", "IFCFACEOUTERBOUND", "IFCFACEBOUND",
                      "IFCEDGELOOP", "IFCORIENTEDEDGE", "IFCEDGECURVE",
                      "IFCTRIMMEDCURVE", "IFCCIRCLE", "IFCPLANE"):
            self.assertIn(token, text)
        r = k.read_ifc_face_aparada(text)
        self.assertTrue(r["schema_ifc4"]); self.assertEqual(r["dangling_refs"], [])
        self.assertTrue(r["all_loops_closed"])
        self.assertAlmostEqual(r["net_area_m2"], 2 - math.pi * 0.0625,
                               places=9)

    def test_circulo_externo_furo_poligonal_plano_girado(self):
        face = {"origin": [1, 2, 3], "axis": [0, 1, 0],
                "ref_direction": [1, 0, 0],
                "outer": {"type": "circle", "center": [0, 0], "radius": 1},
                "holes": [{"type": "polygon",
                           "points": [[0.2, 0.2], [0.2, -0.2],
                                      [-0.2, -0.2], [-0.2, 0.2]]}]}
        r = k.read_ifc_face_aparada(k.write_ifc_face_aparada("t", face))
        self.assertTrue(r["all_loops_closed"])
        self.assertAlmostEqual(r["net_area_m2"], math.pi - 0.16, places=9)

    def test_recusas(self):
        bad = [
            {"outer": {"type": "polygon",  # CW: externo deve ser CCW
                       "points": [[0, 0], [0, 1], [2, 1], [2, 0]]}},
            {"outer": {"type": "polygon",  # auto-intersectante
                       "points": [[0, 0], [2, 2], [2, 0], [0, 1]]}},
            {"outer": {"type": "polygon",
                       "points": [[0, 0], [2, 0], [2, 1], [0, 1]]},
             "holes": [{"type": "circle", "center": [3, 0.5],
                        "radius": 0.25}]},  # furo fora
            {"outer": {"type": "polygon",
                       "points": [[0, 0], [2, 0], [2, 1], [0, 1]]},
             "holes": [{"type": "circle", "center": [1, 0.5],
                        "radius": 0.6}]},  # furo cruza a borda
            {"axis": [1, 0, 0], "ref_direction": [1, 0, 0],
             "outer": {"type": "circle", "center": [0, 0], "radius": 1}},
        ]
        for face in bad:
            with self.assertRaises(ValueError):
                k.write_ifc_face_aparada("t", face)

class Fiacao(unittest.TestCase):
    def test_rotas_e_botoes(self):
        self.assertEqual(len(api.ROUTES), 44)  # 32 + 4 rodada6 + 4 rodada7 + 4 rodada8
        total = sum(len(c) for c in painel.SAMPLES.values())
        self.assertEqual(total, 37)  # 25 + 4 rodada6 + 4 rodada7 + 4 rodada8
        post = {p for m, p, *_ in api.ROUTES if m == "POST"}
        for cards in painel.SAMPLES.values():
            for _title, route, _payload in cards:
                self.assertIn(route, post)

    def test_exemplos_rodada6_executam(self):
        wanted = {"/api/aurion/volume-convexo", "/api/aurion/esfera-caixa",
                  "/api/harpya/distancia-exata",
                  "/api/harpya/face-aparada-ifc"}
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
            "POST", "/api/aurion/volume-convexo",
            {"a": {"type": "dwg"}, "b": CUBE})
        self.assertEqual(status, 400); self.assertIn("dwg", body)
        status, _ct, _b = api.dispatch("GET", "/api/harpya/face-aparada-ifc")
        self.assertEqual(status, 405)

if __name__ == "__main__":
    unittest.main()
