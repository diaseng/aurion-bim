"""Testes só do código novo clean-room. Rodar da pasta reversa-i18n-30dez:
python3 -m unittest discover -s reversa/tests -v"""
import math, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from reversa import (ambiente, benchmarks, captura, cde, clash, config_plm,
                     contexto, fabricacao, forma, interop, receitas, sistemas,
                     viewer)


class TestViewer(unittest.TestCase):
    def test_link_ok_e_expirado(self):
        link = viewer.make_viewer_link("https://exemplo.invalid", "proj1",
                                       "segredo", ttl_seconds=60, now=1000)
        sig = link["url"].split("sig=")[1]
        self.assertTrue(viewer.verify_viewer_link("proj1", 1060, sig, "segredo", now=1030)["ok"])
        self.assertFalse(viewer.verify_viewer_link("proj1", 1060, sig, "segredo", now=2000)["ok"])
        self.assertFalse(viewer.verify_viewer_link("proj1", 1060, sig, "outro", now=1030)["ok"])

    def test_scope_e_configurador(self):
        with self.assertRaises(ValueError):
            viewer.make_viewer_link("https://x", "p", "s", scope="write")
        cfg = viewer.configurate({"telha": "ceramica"}, {"telha": "metalica"},
                                 {"telha": ["ceramica", "metalica"]})
        self.assertEqual(cfg["telha"], "metalica")
        with self.assertRaises(ValueError):
            viewer.configurate({}, {"telha": "vidro"}, {"telha": ["ceramica"]})

    def test_manifest_webhook(self):
        m = viewer.viewer_manifest("p", [{"id": "a", "bbox": (0, 0, 0, 1, 1, 1)}])
        self.assertEqual(m["count"], 1)
        ev = viewer.webhook_event("publicado", "p", {"rev": 2}, "s")
        self.assertEqual(len(ev["signature"]), 64)


class TestCDE(unittest.TestCase):
    def test_fluxo_e_issue(self):
        doc = cde.Document("d1", "Prancha")
        with self.assertRaises(ValueError):
            doc.transition("publicado", "ana")  # pula compartilhado
        doc.transition("compartilhado", "ana").transition("publicado", "ana")
        self.assertEqual(doc.state, "publicado")
        doc.new_revision("ana")
        self.assertEqual((doc.revision, doc.state), (2, "wip"))
        store = cde.CDE(); store.add_document(doc)
        store.add_issue(cde.Issue("i1", "Revisar cota", "ana", "2027-01-10", "d1"))
        self.assertEqual(len(store.open_issues("ana")), 1)
        store.issues["i1"].close("ana")
        self.assertEqual(store.open_issues(), [])
        with self.assertRaises(ValueError):
            store.add_issue(cde.Issue("i2", "x", "ana", "2027-01-10", "inexistente"))

    def test_board(self):
        board = cde.production_board([{"id": "t1", "state": "revisao"}])
        self.assertEqual(board["revisao"], ["t1"])


class TestClash(unittest.TestCase):
    def test_clash_folga_4d(self):
        els = [{"id": "viga", "discipline": "estrutura", "bbox": (0, 0, 0, 2, 1, 1)},
               {"id": "duto", "discipline": "mep", "bbox": (1, 0, 0, 3, 1, 1)},
               {"id": "longe", "discipline": "arq", "bbox": (5, 0, 0, 6, 1, 1)}]
        rep = clash.clash_report(els, min_clearance=0.5)
        self.assertEqual(len(rep["clashes"]), 1)
        self.assertEqual(rep["clashes"][0]["volume_m3"], 1.0)
        self.assertEqual(clash.motion_envelope((0, 0, 0, 1, 1, 1), dx=2)[3], 3)
        sched = clash.schedule_4d([{"id": "a", "duration_days": 3},
                                   {"id": "b", "duration_days": 2, "depends_on": ["a"]}])
        self.assertEqual(sched["project_end_day"], 5)
        with self.assertRaises(ValueError):
            clash.schedule_4d([{"id": "a", "duration_days": 1, "depends_on": ["a"]}])


class TestInterop(unittest.TestCase):
    def test_dxf_ifc_roundtrip(self):
        lines = [(0, 0, 10, 0, "PAREDE"), (10, 0, 10, 20, "PAREDE")]
        self.assertTrue(interop.dxf_roundtrip(lines)["ok"])
        els = [{"id": "parede-1", "type": "parede"}, {"id": "porta-1", "type": "porta"}]
        self.assertTrue(interop.ifc_roundtrip("casa", els)["ok"])

    def test_geojson_gltf_csv(self):
        feats = interop.parse_geojson('{"features":[{"geometry":{"type":"Point",'
                                      '"coordinates":[1,2]},"properties":{"nome":"x"}}]}')
        self.assertEqual(feats[0]["properties"]["nome"], "x")
        self.assertEqual(interop.gltf_manifest("cena", [{"name": "n1"}])["nodes"][0]["name"], "n1")
        self.assertIn("p1,1,2", interop.layout_points_csv([{"id": "p1", "x": 1, "y": 2}]))


class TestContexto(unittest.TestCase):
    def test_propostas_via_agua_visada_vagas(self):
        cmp_ = contexto.compare_proposals([
            {"name": "A", "area_m2": 72, "cost_brl": 216000, "solar_hours": 6},
            {"name": "B", "area_m2": 80, "cost_brl": 200000, "solar_hours": 4}])
        self.assertEqual(cmp_["best_cost_per_m2"], "B")
        self.assertEqual(cmp_["best_solar"], "A")
        self.assertEqual(contexto.road_profile([(0, 10), (100, 12)])["segments"][0]["grade_pct"], 2.0)
        self.assertAlmostEqual(contexto.runoff_peak(1, 360, 1.0)["peak_m3_s"], 1.0)
        self.assertFalse(contexto.line_of_sight((0, 1.7), (100, 1.7), [(50, 3)])["visible"])
        self.assertTrue(contexto.line_of_sight((0, 1.7), (100, 1.7), [(50, 1)])["visible"])
        self.assertEqual(contexto.parking_layout(10, 20)["stalls"], 4)
        self.assertGreater(contexto.swept_path_radius(2.7, 30)["turn_radius_m"], 4)
        layer = contexto.ingest_layer("osm", [], "OSM/ODbL", "2026-12-30", "estimado")
        self.assertIn("não é levantamento", layer["label"])
        with self.assertRaises(ValueError):
            contexto.ingest_layer("x", [], "", "2026-12-30", "estimado")
        self.assertEqual(contexto.storyboard([{"name": "frente"}])[0]["order"], 1)
        self.assertEqual(contexto.earthwork_volume(200, 0.5, 0.25)["balance_m3"], 50.0)


class TestAmbiente(unittest.TestCase):
    def test_sol_sombra_vento_carbono(self):
        pos = ambiente.solar_position(-21.23, 355, 12)  # Lavras aprox., verão
        self.assertGreater(pos["altitude_deg"], 60)
        self.assertAlmostEqual(ambiente.shadow_length(3, 45)["shadow_m"], 3.0, places=3)
        self.assertIsNone(ambiente.shadow_length(3, -5)["shadow_m"])
        # inverno austral (dia 172): sol ao norte em Lavras -> fachada norte recebe
        self.assertGreater(ambiente.facade_sun_hours(-21.23, 172, 0)["sun_hours"], 0)
        self.assertAlmostEqual(ambiente.wind_pressure(10)["q_pa"], 61.25)
        est = ambiente.carbon_estimate([{"material": "concreto", "qty": 2,
                                         "factor_kgco2e_per_unit": 100,
                                         "source": "fator declarado teste"}])
        self.assertEqual(est["total_kgco2e"], 200)
        with self.assertRaises(ValueError):
            ambiente.carbon_estimate([{"material": "x", "qty": 1,
                                       "factor_kgco2e_per_unit": 1}])


class TestCaptura(unittest.TestCase):
    def test_escala_desvio_conferencia(self):
        scale = captura.scale_from_reference(2.0, 10.0)["scale_m_per_unit"]
        self.assertEqual(captura.apply_scale([(1, 0, 0)], scale), [(5.0, 0.0, 0.0)])
        rep = captura.deviation_report([(0, 0, 0), (1, 0, 0)], [(0, 0, 0), (1.1, 0, 0)])
        self.assertAlmostEqual(rep["max_m"], 0.1, places=5)
        self.assertEqual(captura.cloud_stats([(0, 0, 0), (2, 3, 4)])["extent_m"], [2, 3, 4])
        chk = captura.check_measurements([("parede", 10.0, 10.02)], 0.05)
        self.assertTrue(chk["all_ok"])


class TestBenchmarks(unittest.TestCase):
    def test_viga_converge(self):
        conv = benchmarks.beam_convergence(10000, 6, 200e9, 8e-6)
        for row in conv["rows"]:
            self.assertLess(row["rel_error"], 1e-6)
        self.assertAlmostEqual(benchmarks.flat_plate_blasius(1e5)["cf"],
                               1.328 / math.sqrt(1e5))
        self.assertFalse(benchmarks.flat_plate_blasius(1e7)["valid"])
        self.assertEqual(len(benchmarks.simulation_ladder()), 4)


class TestConfigPLM(unittest.TestCase):
    def test_bom_variante_eco(self):
        cm = config_plm.ConfigManager()
        cm.add_part("HB", "aeronave", mass_kg=0)
        cm.add_part("asa", "asa", mass_kg=40)
        cm.add_part("motor-a", "motor A", mass_kg=80)
        cm.add_part("motor-b", "motor B", mass_kg=95)
        cm.add_bom_line("HB", "asa", 2)
        cm.add_bom_line("HB", "motor-a", 1, variants=["base"])
        cm.add_bom_line("HB", "motor-b", 1, variants=["forte"])
        self.assertEqual(cm.explode("HB", "base"), {"asa": 2, "motor-a": 1})
        self.assertEqual(cm.total_mass("HB", "forte"), 175)
        self.assertEqual(cm.where_used("asa"), ["HB"])
        cm.eco("ECO-1", "asa", "B", "reforço", "responsavel")
        self.assertEqual(cm.parts["asa"]["revision"], "B")
        with self.assertRaises(ValueError):
            cm.eco("ECO-2", "asa", "C", "x", "")


class TestForma(unittest.TestCase):
    CUBE_V = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0),
              (0, 0, 1), (1, 0, 1), (1, 1, 1), (0, 1, 1)]
    CUBE_F = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
              (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]

    def test_subd_e_continuidade(self):
        verts, faces = forma.catmull_clark_step(self.CUBE_V, self.CUBE_F)
        self.assertEqual(len(faces), 24)          # 6 faces x 4
        self.assertEqual(len(verts), 6 + 12 + 8)  # face+aresta+vértice
        rep = forma.continuity_report(self.CUBE_V, self.CUBE_F)
        self.assertEqual(rep["open_edges"], 0)
        self.assertAlmostEqual(rep["max_normal_angle_deg"], 90.0, places=3)
        smooth = forma.continuity_report(verts, faces)
        self.assertLess(smooth["max_normal_angle_deg"], 90.0)

    def test_folga_stackup_checker(self):
        self.assertTrue(forma.panel_gaps([("p1-p2", 1.0, 1.005)], 0.003)["all_ok"])
        stack = forma.tolerance_stackup([(10, 0.1), (5, 0.05)])
        self.assertEqual(stack["nominal"], 15)
        self.assertAlmostEqual(stack["worst_case_tol"], 0.15)
        chk = forma.design_checker({"massa_kg": 300},
                                   [{"name": "massa", "field": "massa_kg",
                                     "op": "<=", "value": 350}])
        self.assertEqual(chk["passed"], 1)


class TestFabricacao(unittest.TestCase):
    def test_chapa_corte_custo_cam_aditivo(self):
        flat = fabricacao.flat_pattern([0.1, 0.1], [(90, 0.002, 0.001, 0.44)])
        self.assertGreater(flat["flat_length_m"], 0.2)
        self.assertIn("DOBRA", fabricacao.flat_pattern_dxf(0.05, flat["flat_length_m"], [0.1]))
        self.assertEqual(fabricacao.cut_list([("tubo", 2, 3, 4)])["total_mass_kg"], 24)
        self.assertEqual(fabricacao.part_cost(2, 50, 1, 100, "fonte teste")["total_brl"], 200)
        with self.assertRaises(ValueError):
            fabricacao.part_cost(1, 1, 1, 1, "")
        gcode = fabricacao.cam_pocket_gcode(50, 30, 10, 800)
        self.assertIn("M30", gcode)
        self.assertEqual(fabricacao.additive_estimate(100, 1.24, 50, 10)["mass_g"], 62.0)
        self.assertAlmostEqual(fabricacao.duct_flat(0.4, 0.3, 1.0)["flat_width_m"], 1.42)
        self.assertEqual(fabricacao.bolted_connection(4, 100, 250)["capacity_kn_indicative"], 100)
        self.assertEqual(fabricacao.nesting_1d([3, 3, 2, 2], 6)["bar_count"], 2)


class TestSistemas(unittest.TestCase):
    def test_laminado_chicote_caixa_layout(self):
        lam = sistemas.laminate([
            {"angle_deg": 0, "thickness_mm": 0.25, "density_kg_m3": 1600, "area_m2": 2},
            {"angle_deg": 90, "thickness_mm": 0.25, "density_kg_m3": 1600, "area_m2": 2},
            {"angle_deg": 90, "thickness_mm": 0.25, "density_kg_m3": 1600, "area_m2": 2},
            {"angle_deg": 0, "thickness_mm": 0.25, "density_kg_m3": 1600, "area_m2": 2}])
        self.assertTrue(lam["symmetric_stack"])
        self.assertAlmostEqual(lam["mass_kg"], 3.2)
        har = sistemas.harness([{"from": "bat", "to": "motor", "length_m": 2,
                                 "resistivity_ohm_m_mm2": 0.0175, "area_mm2": 2.5,
                                 "current_a": 10}])
        self.assertAlmostEqual(har["wires"][0]["voltage_drop_v"], 0.14, places=4)
        self.assertEqual(sistemas.pcb_enclosure(100, 80, 15)["outer_w_mm"], 108)
        self.assertTrue(sistemas.workshop_layout(10, 8, [("bancada", 2, 1)])["fits_by_area"])


class TestReceitas(unittest.TestCase):
    def test_receita_variantes_dossie_crowd(self):
        values = receitas.run_recipe(
            [{"id": "area", "op": "area_retangulo", "args": ["largura", "fundo"]},
             {"id": "custo", "op": "custo", "args": ["area", 3000]}],
            {"largura": 10, "fundo": 20})
        self.assertEqual(values["custo"], 600000)
        with self.assertRaises(ValueError):
            receitas.run_recipe([{"id": "a", "op": "soma", "args": ["b", 1]},
                                 {"id": "b", "op": "soma", "args": ["a", 1]}], {})
        var = receitas.generate_variants(
            {"frente_m": [10, 12], "pavimentos": [1, 2]},
            [("lote-base-10", lambda c: c["frente_m"] == 10)])
        self.assertEqual(len(var["kept"]), 2)
        self.assertEqual(len(var["rejected"]), 2)
        dos = receitas.living_dossier("ativo1", ["manual.pdf"],
                                      [{"item": "revisao", "due": "2027-02-01"}])
        self.assertEqual(dos["next_due"], "2027-02-01")
        moved = receitas.crowd_step([(0, 0), (0.3, 0)], (10, 0))
        self.assertEqual(len(moved), 2)
        self.assertIn("esboço 2D", receitas.maker_track()["track"][0])
        rules = receitas.project_rules([{"name": "frente", "expression": "frente_m == 10"}], "v1")
        self.assertEqual(rules["version"], "v1")


if __name__ == "__main__":
    unittest.main()
