"""Testes da continuação 30/12: aprofundamento + integração por produto."""
import unittest
from reversa import benchmarks, cde, clash, config_plm, fabricacao, forma, interop, sistemas, viewer
from reversa.integracao import aurion, harpya, verilastro

CUBE_V = [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]
CUBE_F = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

class TestAprofundamento(unittest.TestCase):
    def test_footprint_clash_e_distancia(self):
        els = [
            {"id":"V1","discipline":"EST","footprint":[(0,0),(2,0),(2,1),(0,1)],"z":(2.5,3.0)},
            {"id":"D1","discipline":"HID","footprint":[(1,0.2),(3,0.2),(3,0.6),(1,0.6)],"z":(2.6,2.9)},
            {"id":"D2","discipline":"HID","footprint":[(5,0),(6,0),(6,1),(5,1)],"z":(2.6,2.9)},
        ]
        r = clash.clash_footprints(els, min_clearance=4.0)
        self.assertEqual(len(r["clashes"]), 1)
        self.assertEqual(clash.group_clashes(r)["EST x HID"]["count"], 1)
        self.assertAlmostEqual(clash.polygon_distance(els[0]["footprint"], els[2]["footprint"]), 3.0)

    def test_ifc_propriedades_e_dwg_lacuna(self):
        txt = interop.write_ifc_with_properties("Casa", [{"id":"P1","type":"parede","props":{"material":"bloco"}}])
        self.assertTrue(interop.validate_step(txt)["ok"])
        self.assertEqual(interop.read_ifc_properties(txt)["material"], "bloco")
        self.assertFalse(interop.dwg_status()["implemented"])

    def test_viewer_revogacao_e_subset(self):
        link = viewer.make_viewer_link("https://v.local", "proj", "segredo", now=1000)
        reg = viewer.LinkRegistry()
        self.assertTrue(reg.verify("proj", link["expires_at"], link["url"].split("sig=")[1], "segredo", now=1001)["ok"])
        reg.revoke("proj", link["expires_at"])
        self.assertEqual(reg.verify("proj", link["expires_at"], "x", "segredo", now=1001)["reason"], "revogado")

    def test_cde_gate_transmittal_overdue(self):
        store = cde.CDE(); d = store.add_document(cde.Document("D1", "Planta"))
        store.add_issue(cde.Issue("I1", "revisar", "ana", "2026-12-01", doc_id="D1"))
        self.assertFalse(cde.publish_gate(store, "D1")["can_publish"])
        self.assertEqual(len(cde.overdue_issues(store, "2026-12-30")), 1)
        store.issues["I1"].close("ana")
        d.transition("compartilhado", "ana"); d.transition("publicado", "rt-nomeado")
        t = cde.transmittal(store, ["D1"], "cliente", "ana")
        self.assertEqual(len(t["manifest_sha256"]), 64)

    def test_forma_stats_e_nesting2d(self):
        v, f = forma.subdivide(CUBE_V, CUBE_F, 1)
        self.assertEqual(len(f), 24)
        self.assertGreater(forma.mesh_stats(v, f)["area_m2"], 0)
        n = fabricacao.nesting_2d([("a",1,1),("b",1,1),("c",2,1)], 2, 2)
        self.assertEqual(n["sheets"], 1); self.assertAlmostEqual(n["utilization"], 1.0)

    def test_laminate_abd_simetrico(self):
        plies = [{"angle_deg":a,"thickness_mm":0.25,"density_kg_m3":1600,"area_m2":1}
                 for a in (0,90,90,0)]
        r = sistemas.laminate_abd(plies, 120e9, 10e9, 5e9, 0.3)
        self.assertAlmostEqual(r["A_N_per_m"][0][0], r["A_N_per_m"][1][1], delta=1.0)

    def test_benchmarks_novos(self):
        self.assertGreater(benchmarks.column_buckling(200e9, 1e-6, 3)["p_cr_n"], 0)
        self.assertGreater(benchmarks.shaft_torsion(100, 1, 80e9, 1e-6)["angle_rad"], 0)

    def test_plm_serial_e_where_used_recursivo(self):
        cm = config_plm.ConfigManager()
        for p in ("HB","ASA","LONGRINA","PARAFUSO"):
            cm.add_part(p, p, mass_kg=1)
        cm.add_bom_line("HB","ASA",2); cm.add_bom_line("ASA","LONGRINA",1)
        cm.add_bom_line("HB","PARAFUSO",10, serial_from=5)
        self.assertNotIn("PARAFUSO", cm.explode("HB", serial=3))
        self.assertEqual(cm.explode("HB", serial=7)["PARAFUSO"], 10)
        self.assertEqual(cm.where_used_recursive("LONGRINA"), ["ASA","HB"])

class TestIntegracao(unittest.TestCase):
    def test_aurion_ponta_a_ponta(self):
        els = [
            {"id":"V1","type":"viga","discipline":"EST","bbox":(0,0,2.5,2,1,3),
             "footprint":[(0,0),(2,0),(2,1),(0,1)],"z":(2.5,3),"props":{"material":"concreto"}},
            {"id":"D1","type":"duto","discipline":"HID","bbox":(1,0.2,2.6,3,0.6,2.9),
             "footprint":[(1,0.2),(3,0.2),(3,0.6),(1,0.6)],"z":(2.6,2.9),"props":{}},
        ]
        r = aurion.coordenar_modelo("casa-lavras", els, "segredo", now=1000)
        self.assertEqual(len(r["clash"]["clashes"]), 1)
        self.assertFalse(r["publish_gate"]["can_publish"])
        self.assertTrue(r["ifc_valid"]["ok"]); self.assertTrue(r["dxf_roundtrip"]["ok"])
        self.assertFalse(r["dwg"]["implemented"])

    def test_harpya_ponta_a_ponta(self):
        part = {"id":"PAINEL-1","vertices":CUBE_V,"faces":CUBE_F,
                "legs_m":[0.2,0.1],"bends":[(90,0.005,0.002,0.4)],
                "plies":[{"angle_deg":a,"thickness_mm":0.25,"density_kg_m3":1600,"area_m2":0.5} for a in (0,90,90,0)],
                "material":{"e1_pa":120e9,"e2_pa":10e9,"g12_pa":5e9,"nu12":0.3},
                "harness_segments":[{"from":"BAT","to":"MOTOR","length_m":2,"resistivity_ohm_m_mm2":0.0175,"area_mm2":2.5,"current_a":10}],
                "beam":{"load_n":1000,"length_m":3,"e_pa":200e9,"i_m4":1e-6},
                "mass_kg":2,"material_brl_kg":50,"process_hours":1,"rate_brl_h":80}
        r = harpya.avaliar_peca(part, material_source="cotação declarada 30/12")
        self.assertGreater(r["flat_pattern"]["flat_length_m"], 0.3)
        self.assertIsNotNone(r["laminate_abd"]); self.assertEqual(r["cost"]["total_brl"], 180.0)
        d = harpya.dossie_configuracao(
            [("HB","aeronave","A",0),("ASA","asa","A",10)],
            [("HB","ASA",2,None,None,None)], "HB")
        self.assertEqual(d["flat_bom"]["ASA"], 2)

    def test_verilastro_segurado(self):
        r = verilastro.fluxo_documental([("PET-1","Petição")],
                                        [("ECO-1","PET-1","2","correção","aprovador-nomeado")])
        self.assertTrue(r["lancamento_segurado"])
        self.assertEqual(r["documents"]["PET-1"]["revision"], 2)
        with self.assertRaises(ValueError):
            verilastro.fluxo_documental([("X","x")], [("E","X","2","m","")])

if __name__ == "__main__":
    unittest.main()
