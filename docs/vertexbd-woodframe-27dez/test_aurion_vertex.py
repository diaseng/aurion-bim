import json, math, unittest
from aurion_vertex_woodframe import painel_piso, painel_telhado, export_cnc_generico

F = {"fonte": "ensaio_declarado", "data": "2026-12-27"}
PISO_P = {"espacamento": {**F, "valor_m": 0.40},
          "secao_viga": {**F, "nome": "45x240", "largura_m": 0.045, "altura_m": 0.24},
          "chapa": {**F, "largura_m": 1.22, "comprimento_m": 2.44},
          "densidade": {**F, "valor_kg_m3": 500},
          "bloqueio_cada": {**F, "valor_m": 2.0}}
TEL_P = {"espacamento": {**F, "valor_m": 0.60},
         "secao_caibro": {**F, "nome": "45x140", "largura_m": 0.045, "altura_m": 0.14},
         "chapa": {**F, "largura_m": 1.22, "comprimento_m": 2.44},
         "densidade": {**F, "valor_kg_m3": 500},
         "ripa_cada": {**F, "valor_m": 0.35}}

class TestVertex(unittest.TestCase):
    def setUp(self):
        self.piso = painel_piso({"largura_m": 6.0, "comprimento_m": 8.0}, PISO_P)
        self.tel = painel_telhado({"largura_m": 6.0, "comprimento_m": 8.0,
                                    "inclinacao_pct": 30, "beiral_m": 0.6}, TEL_P)
    def test_piso_vigas(self):
        vigas = [p for p in self.piso["pecas_detalhe"] if p["tipo"] == "viga_piso"]
        self.assertEqual(len(vigas), 21)  # 8/0,40+1
    def test_piso_area_chapas(self):
        self.assertEqual(self.piso["area_m2"], 48.0)
        self.assertEqual(self.piso["chapas"], math.ceil(48 / (1.22 * 2.44)))
    def test_piso_bordas_bloqueios(self):
        tipos = [p["tipo"] for p in self.piso["pecas_detalhe"]]
        self.assertEqual(tipos.count("viga_borda_esq"), 1)
        self.assertGreater(tipos.count("bloqueio"), 0)
    def test_abertura_contorno(self):
        r = painel_piso({"largura_m": 6, "comprimento_m": 8,
                         "aberturas": [{"x": 1, "y": 1, "largura": 1, "comprimento": 2}]}, PISO_P)
        self.assertEqual(r["pecas"], self.piso["pecas"] + 4)
    def test_abertura_fora_recusa(self):
        with self.assertRaises(ValueError):
            painel_piso({"largura_m": 6, "comprimento_m": 8,
                         "aberturas": [{"x": 5.5, "y": 1, "largura": 1, "comprimento": 2}]}, PISO_P)
    def test_telhado_caibro(self):
        esperado = math.hypot(3.6, 0.9 + 0.18)
        self.assertAlmostEqual(self.tel["comprimento_caibro_m"], esperado, places=3)
        self.assertEqual(self.tel["altura_cumeeira_m"], 0.9)
    def test_telhado_pecas(self):
        tipos = [p["tipo"] for p in self.tel["pecas_detalhe"]]
        self.assertEqual(tipos.count("cumeeira"), 1)
        self.assertEqual(tipos.count("caibro_esq"), tipos.count("caibro_dir"))
        self.assertGreater(tipos.count("ripa"), 0)
    def test_lista_corte_reconcilia(self):
        for r in (self.piso, self.tel):
            self.assertEqual(sum(i["quantidade"] for i in r["lista_corte"]), r["pecas"])
            lin = sum(i["quantidade"] * i["comprimento_m"] for i in r["lista_corte"])
            self.assertAlmostEqual(lin, r["linear_m"], places=3)
    def test_cnc_generico(self):
        cnc = export_cnc_generico([self.piso, self.tel])
        self.assertEqual(len(cnc["operacoes"]), self.piso["pecas"] + self.tel["pecas"])
        self.assertIn("operacao", cnc["csv"])
        self.assertEqual(cnc["pos_processador_fabrica"], "ausencia_declarada")
    def test_premissa_sem_fonte_recusa(self):
        p = dict(PISO_P); p["densidade"] = {"valor_kg_m3": 500}
        with self.assertRaises(ValueError):
            painel_piso({"largura_m": 6, "comprimento_m": 8}, p)
    def test_espacamento_fora_faixa(self):
        p = dict(PISO_P); p["espacamento"] = {**F, "valor_m": 2.0}
        with self.assertRaises(ValueError):
            painel_piso({"largura_m": 6, "comprimento_m": 8}, p)
    def test_hash_rt_preco(self):
        self.assertEqual(len(self.piso["hash"]), 64)
        self.assertEqual(self.piso["rt"], "")
        self.assertIn("sinapi_por_estado", self.piso["preco"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
