"""Continuação 3 (30/12/2026): kernel SDF/CSG, clash de malha BVH,
B-spline/NURBS, IFC faceted B-rep, nesting ângulo livre, integridade
Verilastro e fiação E2E painel→rota→resultado das rotas novas."""
import json, math, re, unittest
from reversa import api, kernel
from reversa.integracao import aurion, harpya, verilastro

def cube(x0=0.0, s=1.0):
    vs = [[x0,0,0],[x0+s,0,0],[x0+s,s,0],[x0,s,0],
          [x0,0,s],[x0+s,0,s],[x0+s,s,s],[x0,s,s]]
    fs = [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
    return {"vertices": vs, "faces": fs}

class KernelSolidoTest(unittest.TestCase):
    def test_esfera_volume_area_euler(self):
        _, _, r = kernel.solid_to_mesh({"type": "sphere", "radius": 1}, 24)
        self.assertAlmostEqual(r["volume_m3"], 4/3*math.pi, delta=0.03)
        self.assertAlmostEqual(r["area_m2"], 4*math.pi, delta=0.05)
        self.assertEqual(r["euler_V_minus_E_plus_F"], 2)
        self.assertTrue(r["watertight"])
        self.assertAlmostEqual(r["centroid"][0], 0.0, delta=1e-6)

    def test_caixa_menos_furo_genero1_e_corte(self):
        solid = {"op": "subtract",
                 "a": {"type": "box", "half": [1, 1, 0.5]},
                 "b": {"type": "cylinder", "radius": 0.4, "height": 2}}
        v, f, r = kernel.solid_to_mesh(solid, 28)
        self.assertAlmostEqual(r["volume_m3"], 4 - math.pi*0.16, delta=0.01)
        self.assertEqual(r["euler_V_minus_E_plus_F"], 0)  # toro topológico
        sec = kernel.section_plane(v, f, axis=2, value=0.0)
        # perímetro externo 8 + circunferência do furo 2π·0,4
        self.assertAlmostEqual(sec["total_length_m"], 8 + 2*math.pi*0.4,
                               delta=0.05)
        self.assertTrue(sec["closed_loop_endpoints_ok"])

    def test_uniao_e_intersecao_csg(self):
        a = {"type": "sphere", "center": [-0.5, 0, 0], "radius": 1}
        b = {"type": "sphere", "center": [0.5, 0, 0], "radius": 1}
        _, _, uni = kernel.solid_to_mesh({"op": "union", "a": a, "b": b}, 22)
        _, _, inter = kernel.solid_to_mesh(
            {"op": "intersect", "a": a, "b": b}, 22)
        single = 4/3*math.pi
        self.assertGreater(uni["volume_m3"], single)
        self.assertLess(uni["volume_m3"], 2*single)
        self.assertGreater(inter["volume_m3"], 0)
        self.assertAlmostEqual(uni["volume_m3"] + inter["volume_m3"],
                               2*single, delta=0.08)  # inclusão-exclusão

    def test_recusas_declaradas(self):
        with self.assertRaises(ValueError):
            kernel.solid_to_mesh({"type": "halfspace", "normal": [0, 0, 1],
                                  "offset": 0}, 10)
        with self.assertRaises(ValueError):
            kernel.solid_to_mesh({"type": "sphere", "radius": 1}, 100)
        with self.assertRaises(ValueError):
            kernel.sdf({"type": "desconhecida"}, (0, 0, 0))

class ClashMalhaTest(unittest.TestCase):
    def test_sobreposicao_contencao_e_folga(self):
        over = kernel.clash_meshes(cube(0), cube(0.5))
        self.assertTrue(over["clash"])
        self.assertGreater(over["intersecting_triangle_pairs"], 0)
        small = {"vertices": [[x*0.2+0.4, y*0.2+0.4, z*0.2+0.4]
                              for x, y, z in cube(0)["vertices"]],
                 "faces": cube(0)["faces"]}
        inside = kernel.clash_meshes(cube(0), small)
        self.assertTrue(inside["clash"])
        self.assertEqual(inside["vertices_b_inside_a"], 8)
        gap = kernel.clash_meshes(cube(0), cube(1.5))
        self.assertFalse(gap["clash"])
        self.assertAlmostEqual(gap["clearance_m"], 0.5, delta=1e-9)

    def test_clash_solidos_csg(self):
        els = [{"id": "ESF", "discipline": "EST",
                "solid": {"type": "sphere", "radius": 0.6}},
               {"id": "CX", "discipline": "HID",
                "solid": {"type": "box", "center": [0.8, 0, 0],
                          "half": [0.5, 0.5, 0.5]}},
               {"id": "LONGE", "discipline": "ARQ",
                "solid": {"type": "box", "center": [3, 0, 0],
                          "half": [0.5, 0.5, 0.5]}}]
        r = kernel.clash_solids(els, resolution=14, min_clearance=0.05)
        self.assertEqual([(c["a"], c["b"]) for c in r["clashes"]],
                         [("ESF", "CX")])
        self.assertEqual(r["clearance_violations"], [])

class NurbsTest(unittest.TestCase):
    def test_plano_exato_e_elevacao(self):
        plane = [[[i/3, j/3, 0] for j in range(4)] for i in range(4)]
        r = kernel.nurbs_report(plane)
        self.assertAlmostEqual(r["area_m2"], 1.0, delta=1e-9)
        self.assertAlmostEqual(r["tessellation_max_deviation_m"], 0.0,
                               delta=1e-12)
        self.assertAlmostEqual(r["center_mean_curvature_per_m"], 0.0,
                               delta=1e-9)
        bump = [[[i/3, j/3, 0.3 if i in (1, 2) and j in (1, 2) else 0]
                 for j in range(4)] for i in range(4)]
        r2 = kernel.nurbs_report(bump)
        self.assertGreater(r2["area_m2"], 1.0)
        self.assertGreater(r2["center_point"][2], 0.1)
        self.assertLess(r2["center_point"][2], 0.3)  # aproxima, não interpola
        self.assertGreater(r2["tessellation_max_deviation_m"], 0)
        self.assertLess(r2["tessellation_max_deviation_m"], 0.02)

    def test_pesos_racionais_movem_superficie(self):
        net = [[[i/3, j/3, 0.3 if i in (1, 2) and j in (1, 2) else 0]
                for j in range(4)] for i in range(4)]
        heavy = [[5.0 if i in (1, 2) and j in (1, 2) else 1.0
                  for j in range(4)] for i in range(4)]
        z1 = kernel.nurbs_surface_point(net, 0.5, 0.5)[2]
        z2 = kernel.nurbs_surface_point(net, 0.5, 0.5, weights=heavy)[2]
        self.assertGreater(z2, z1)

class IfcBrepTest(unittest.TestCase):
    def test_brep_facetado_sem_ref_pendente(self):
        text = kernel.write_ifc_brep("casa", [
            {"id": "V1", "type": "viga", "mesh": cube(0),
             "props": {"material": "concreto"}},
            {"id": "D1", "type": "duto",
             "solid": {"type": "cylinder", "radius": 0.2, "height": 1}}],
            resolution=10)
        r = kernel.read_ifc_brep(text)
        self.assertEqual(r["faceted_breps"], 2)
        self.assertEqual(r["closed_shells"], 2)
        self.assertEqual(r["elements"], 2)
        self.assertGreater(r["faces"], 12)
        self.assertEqual(r["dangling_refs"], [])

class NestingAnguloTest(unittest.TestCase):
    def test_diagonal_so_com_angulo_livre(self):
        parts = [{"name": "barra",
                  "polygon": [[0,0],[1.8,0],[1.8,0.2],[0,0.2]]}]
        free = kernel.nesting_angulo_livre(parts, 1.5, 1.5)
        self.assertEqual(free["sheet_count"], 1)
        self.assertEqual(free["unplaced"], [])
        self.assertEqual(free["sheets"][0][0]["angle_deg"], 45)
        axis = kernel.nesting_angulo_livre(parts, 1.5, 1.5,
                                           angles_deg=[0, 90])
        self.assertEqual(axis["unplaced"], ["barra"])

    def test_varias_pecas_sem_sobreposicao(self):
        parts = [{"name": f"P{i}", "polygon": [[0,0],[0.9,0],[0.9,0.4],[0,0.4]]}
                 for i in range(4)]
        r = kernel.nesting_angulo_livre(parts, 2, 1, spacing=0.02)
        self.assertEqual(r["unplaced"], [])
        self.assertLessEqual(r["sheet_count"], 2)
        self.assertGreater(r["utilization"], 0)

class IntegracaoKernelTest(unittest.TestCase):
    def test_aurion_coordenar_com_solido(self):
        els = [{"id": "V1", "type": "viga", "discipline": "EST",
                "bbox": [0, 0, 0, 1, 1, 1],
                "solid": {"type": "box", "center": [0.5, 0.5, 0.5],
                          "half": [0.5, 0.5, 0.5]},
                "props": {"material": "concreto"}},
               {"id": "D1", "type": "duto", "discipline": "HID",
                "bbox": [0.5, 0, 0, 1.5, 1, 1],
                "solid": {"type": "box", "center": [1, 0.5, 0.5],
                          "half": [0.5, 0.5, 0.5]}, "props": {}}]
        r = aurion.coordenar_modelo("casa", els, "segredo-teste")
        self.assertEqual(len(r["clash_solido"]["clashes"]), 1)
        self.assertEqual(r["ifc_brep"]["leitura"]["faceted_breps"], 2)
        self.assertEqual(r["ifc_brep"]["leitura"]["dangling_refs"], [])

    def test_harpya_avaliar_com_kernel_e_nurbs(self):
        part = {"id": "P1",
                "vertices": cube(0)["vertices"], "faces": cube(0)["faces"],
                "legs_m": [0.2], "bends": [],
                "solid": {"type": "sphere", "radius": 0.5},
                "kernel_resolution": 16,
                "nurbs": {"control_net":
                          [[[i/3, j/3, 0] for j in range(4)]
                           for i in range(4)]},
                "mass_kg": 1, "material_brl_kg": 10,
                "process_hours": 1, "rate_brl_h": 50}
        r = harpya.avaliar_peca(part, "cotação declarada")
        self.assertAlmostEqual(r["kernel"]["volume_m3"],
                               4/3*math.pi*0.125, delta=0.01)
        self.assertAlmostEqual(r["nurbs"]["area_m2"], 1.0, delta=1e-9)

    def test_verilastro_cadeia_e_adulteracao(self):
        changes = [("ECO-1", "PET-1", "2", "correção", "aprovador"),
                   ("ECO-2", "PET-1", "3", "revisão", "aprovador")]
        chain = verilastro.cadeia_integridade(changes)
        self.assertTrue(verilastro.verificar_cadeia(chain)["ok"])
        chain["entries"][0]["reason"] = "adulterado"
        broken = verilastro.verificar_cadeia(chain)
        self.assertFalse(broken["ok"])
        self.assertEqual(broken["broken_at"], "ECO-1")
        fluxo = verilastro.fluxo_documental([("PET-1", "Petição")], changes)
        self.assertTrue(fluxo["integridade"]["ok"])
        self.assertTrue(fluxo["lancamento_segurado"])

class RotasNovasE2ETest(unittest.TestCase):
    def test_rotas_e_botoes_novos(self):
        status, _, body = api.dispatch("GET", "/api/routes")
        routes = {(r["method"], r["path"]) for r in json.loads(body)["routes"]}
        for path in ("/api/aurion/clash-solido", "/api/aurion/ifc-brep",
                     "/api/harpya/kernel-solido", "/api/harpya/nurbs",
                     "/api/harpya/nesting-angulo",
                     "/api/verilastro/integridade"):
            self.assertIn(("POST", path), routes)
        # cada botão de cada painel dispara a rota real com seu exemplo
        for product in ("aurion", "harpya", "verilastro"):
            status, _, html = api.dispatch("GET", f"/painel/{product}")
            self.assertEqual(status, 200)
            cards = re.findall(
                r'<textarea id="payload-(\d+)"[^>]*>(.*?)</textarea>\s*'
                r'<button data-rota="([^"]+)"', html, re.S)
            self.assertTrue(cards)
            for _, payload_html, route in cards:
                payload = json.loads(payload_html.replace("&quot;", '"')
                                     .replace("&amp;", "&"))
                status, _, body = api.dispatch("POST", route, payload)
                self.assertEqual(status, 200, f"{route}: {body[:200]}")

    def test_erros_nomeados_rotas_novas(self):
        status, _, body = api.dispatch("POST", "/api/harpya/nurbs", {})
        self.assertEqual(status, 400)
        self.assertIn("control_net", body)
        status, _, _ = api.dispatch("POST", "/api/harpya/kernel-solido",
                                    {"solid": {"type": "halfspace",
                                               "normal": [0, 0, 1],
                                               "offset": 0}})
        self.assertEqual(status, 400)

if __name__ == "__main__":
    unittest.main()
