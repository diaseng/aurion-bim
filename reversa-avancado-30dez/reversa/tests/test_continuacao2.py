"""Testes continuação 2 (30/12): fiação UI/API E2E + profundidade.

E2E = clicar de verdade no nível disponível: GET do painel, extrair
cada botão data-rota, POST do payload de exemplo pela rota (dispatch,
WSGI em processo e HTTP real em porta efêmera) e conferir o resultado.
Nenhum botão pode apontar para rota inexistente (sem botão falso).
"""
import http.client, json, re, threading, unittest
from wsgiref.simple_server import make_server, WSGIRequestHandler
from reversa import api, painel, profundidade

PLIES = [{"angle_deg": a, "thickness_mm": 0.25} for a in (0, 90, 90, 0)]
MAT = {"e1_pa": 120e9, "e2_pa": 10e9, "g12_pa": 5e9, "nu12": 0.3}
CUBE_V = [(0,0,0),(1,0,0),(1,1,0),(0,1,0),(0,0,1),(1,0,1),(1,1,1),(0,1,1)]
CUBE_F = [(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]

class TestProfundidade(unittest.TestCase):
    def test_abd_completo_simetrico_e_assimetrico(self):
        sym = profundidade.laminate_abd_full(PLIES, **MAT)
        self.assertLess(sym["coupling_B_relative"], 1e-9)  # B≈0 simétrico
        self.assertAlmostEqual(sym["A_N_per_m"][0][0],
                               sym["A_N_per_m"][1][1], delta=1.0)
        self.assertGreater(sym["D_N_m"][0][0], 0)
        self.assertGreater(sym["effective"]["Ex_pa"], 50e9)
        asym = profundidade.laminate_abd_full(PLIES[:2], **MAT)
        self.assertGreater(asym["coupling_B_relative"], 0.05)  # B real

    def test_falha_exige_resistencia_declarada(self):
        r = profundidade.laminate_failure(
            PLIES, loads={"Nx": 100000},
            strengths={"xt": 1500e6, "xc": 1200e6, "yt": 50e6,
                       "yc": 200e6, "s": 70e6}, **MAT)
        self.assertGreater(r["min_reserve_factor"], 1)
        self.assertEqual(len(r["plies"]), 4)
        with self.assertRaises(ValueError):
            profundidade.laminate_failure(PLIES, loads={"Nx": 1},
                                          strengths={"xt": 1}, **MAT)

    def test_ifc_geometrico_sem_ref_pendente(self):
        txt = profundidade.write_ifc_geometric("Casa", [
            {"id": "P1", "type": "parede", "bbox": [0, 0, 0, 4, 0.15, 2.8],
             "props": {"material": "bloco"}},
            {"id": "L1", "type": "laje",
             "footprint": [[0,0],[4,0],[4,3],[0,3]], "z": [2.8, 3.0]}])
        read = profundidade.read_ifc_geometric(txt)
        self.assertEqual(read["extruded_solids"], 2)
        self.assertEqual(read["rectangle_profiles"], 1)
        self.assertEqual(read["polygon_profiles"], 1)
        self.assertEqual(read["property_relations"], 1)
        self.assertEqual(read["dangling_refs"], [])
        self.assertEqual(read["rectangle_dims_m"], [(4.0, 0.15)])
        self.assertAlmostEqual(read["extrusion_depths_m"][1], 0.2, places=9)

    def test_nesting_irregular_entlhe_e_rotacao(self):
        r = profundidade.nesting_irregular([
            {"name": "L", "polygon": [[0,0],[2,0],[2,1],[1,1],[1,2],[0,2]]},
            {"name": "Q", "polygon": [[0,0],[1,0],[1,1],[0,1]]}], 2, 2)
        self.assertEqual(r["sheets"], 1)
        self.assertAlmostEqual(r["utilization"], 1.0)
        rot = profundidade.nesting_irregular(
            [{"name": "barra", "polygon": [[0,0],[3,0],[3,1],[0,1]]}], 1.5, 3.5)
        self.assertEqual(rot["placements"][0][0]["rotation_deg"], 90)
        with self.assertRaises(ValueError):
            profundidade.nesting_irregular(
                [{"name": "grande", "polygon": [[0,0],[9,0],[9,9],[0,9]]}], 2, 2)

    def test_subd_curvatura_convergencia_obj(self):
        curv = profundidade.curvature_report(CUBE_V, CUBE_F)
        self.assertAlmostEqual(curv["total_deficit_rad"], 4*3.141592653589793,
                               places=6)  # Gauss-Bonnet, malha fechada
        conv = profundidade.subd_convergence(CUBE_V, CUBE_F, 2)
        self.assertEqual([r["faces"] for r in conv["levels"]], [6, 24, 96])
        v, f = profundidade.read_obj(profundidade.write_obj(CUBE_V, CUBE_F))
        self.assertEqual((len(v), len(f)), (8, 6))

class TestFiacaoApi(unittest.TestCase):
    def test_todo_botao_tem_rota_real_e_executa(self):
        post_routes = {p for m, p, *_ in api.ROUTES if m == "POST"}
        total = 0
        for product, samples in painel.SAMPLES.items():
            status, ctype, html_text = api.dispatch("GET", f"/painel/{product}")
            self.assertEqual(status, 200)
            buttons = re.findall(r'data-rota="([^"]+)"', html_text)
            self.assertEqual(len(buttons), len(samples), product)
            for route in buttons:
                self.assertIn(route, post_routes)  # sem botão falso
            for _title, route, payload in samples:
                status, _ct, body = api.dispatch("POST", route, payload)
                self.assertEqual(status, 200, f"{route}: {body[:200]}")
                json.loads(body)
                total += 1
        self.assertEqual(total, 19)  # 9 (cont.2) + 6 (cont.3) + 4 (cont.4)

    def test_resultados_nomeados_por_produto(self):
        _s, _c, body = api.dispatch("POST", "/api/aurion/coordenar",
                                    painel.SAMPLES["aurion"][0][2])
        aurion = json.loads(body)
        self.assertEqual(len(aurion["clash"]["clashes"]), 1)
        self.assertFalse(aurion["dwg"]["implemented"])
        _s, _c, body = api.dispatch("POST", "/api/harpya/nesting-irregular",
                                    painel.SAMPLES["harpya"][2][2])
        self.assertEqual(json.loads(body)["sheets"], 1)
        _s, _c, body = api.dispatch("GET", "/api/verilastro/status")
        status = json.loads(body)
        self.assertTrue(status["lancamento_segurado"])
        self.assertFalse(status["billing"])

    def test_erros_400_404_405(self):
        self.assertEqual(api.dispatch("POST", "/api/aurion/clash", {})[0], 400)
        self.assertEqual(api.dispatch("GET", "/api/inexistente")[0], 404)
        self.assertEqual(api.dispatch("GET", "/api/aurion/clash")[0], 405)
        self.assertEqual(api.dispatch("POST", "/api/harpya/laminado",
                                      {"plies": PLIES, "material": MAT,
                                       "loads": {"Nx": 1}})[0], 400)

    def test_wsgi_e_http_real(self):
        status, body = api.call_wsgi("GET", "/api/health")
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])
        status, body = api.call_wsgi("POST", "/api/harpya/subd",
                                     painel.SAMPLES["harpya"][3][2])
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["obj_roundtrip_ok"])

        class Quiet(WSGIRequestHandler):
            def log_message(self, *args):
                pass
        server = make_server("127.0.0.1", 0, api.wsgi_app, handler_class=Quiet)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            port = server.server_address[1]
            conn = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
            conn.request("GET", "/painel/harpya")
            resp = conn.getresponse(); page = resp.read().decode()
            self.assertEqual(resp.status, 200)
            self.assertIn('data-rota="/api/harpya/laminado"', page)
            payload = json.dumps(painel.SAMPLES["harpya"][1][2])
            conn.request("POST", "/api/harpya/laminado", payload,
                         {"Content-Type": "application/json"})
            resp = conn.getresponse(); data = json.loads(resp.read())
            self.assertEqual(resp.status, 200)
            self.assertLess(data["abd_full"]["coupling_B_relative"], 1e-9)
            self.assertGreater(data["failure"]["min_reserve_factor"], 1)
            conn.close()
        finally:
            server.shutdown(); server.server_close()

if __name__ == "__main__":
    unittest.main()
