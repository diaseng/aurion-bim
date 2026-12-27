import math, unittest
from aurion_framecad_fabrica import planta_para_paineis, bobina_e_maquina

F = {"fonte": "ensaio_declarado", "data": "2026-12-27"}
P = {"espacamento_montante": {**F, "valor_m": 0.40},
     "painel_max_m": {**F, "valor_m": 3.0},
     "perfil": {**F, "nome": "Ue90x40x0.95",
                "largura_desenvolvida_m": 0.20, "espessura_m": 0.00095},
     "densidade_aco": {**F, "valor_kg_m3": 7850},
     "furo_servico_cada_m": {**F, "valor_m": 1.2},
     "parafusos_por_no": {**F, "valor": 2},
     "bobina": {**F, "largura_m": 0.25, "massa_kg": 1000},
     "perda_pct": {**F, "valor": 3},
     "kerf_m": {**F, "valor_m": 0.002}}
PLANTA = {"paredes": [
    {"id": "P1", "comprimento_m": 8.0, "altura_m": 2.8,
     "aberturas": [{"x_m": 1.0, "largura_m": 1.2, "altura_m": 1.2,
                    "peitoril_m": 1.0},
                   {"x_m": 5.0, "largura_m": 0.9, "altura_m": 2.1,
                    "peitoril_m": 0.0}]},
    {"id": "P2", "comprimento_m": 6.0, "altura_m": 2.8, "aberturas": []}]}

class TestFramecad(unittest.TestCase):
    def setUp(self):
        self.r = planta_para_paineis(PLANTA, P)
        self.m = bobina_e_maquina(self.r, P)
    def test_paineis_split(self):
        # 8/3 -> 3 paineis; 6/3 -> 2 paineis
        self.assertEqual(self.r["n_paineis"], 5)
    def test_montantes(self):
        mont = [p for p in self.r["pecas_detalhe"] if p["tipo"] == "montante"]
        self.assertGreater(len(mont), 0)
        self.assertTrue(all(p["comprimento_m"] == 2.8 for p in mont))
    def test_guias(self):
        guias = [p for p in self.r["pecas_detalhe"]
                 if p["tipo"].startswith("guia")]
        self.assertEqual(len(guias), 2 * self.r["n_paineis"])
    def test_aberturas(self):
        tipos = [p["tipo"] for p in self.r["pecas_detalhe"]]
        self.assertEqual(tipos.count("verga"), 2)
        self.assertEqual(tipos.count("peitoril"), 1)  # porta sem peitoril
        self.assertEqual(tipos.count("ombreira"), 4)
    def test_abertura_fora_recusa(self):
        planta = {"paredes": [{"id": "X", "comprimento_m": 3, "altura_m": 2.8,
                 "aberturas": [{"x_m": 2.5, "largura_m": 1, "altura_m": 1,
                                "peitoril_m": 1}]}]}
        with self.assertRaises(ValueError):
            planta_para_paineis(planta, P)
    def test_lista_reconcilia(self):
        self.assertEqual(sum(i["quantidade"] for i in self.r["lista_corte"]),
                         self.r["pecas"])
        lin = sum(i["quantidade"] * i["comprimento_m"]
                  for i in self.r["lista_corte"])
        self.assertAlmostEqual(lin, self.r["linear_m"], places=3)
    def test_kg_por_m(self):
        self.assertAlmostEqual(self.m["kg_por_m"], 0.20 * 0.00095 * 7850,
                               places=4)
    def test_consumo_bobina(self):
        esperado = self.r["linear_m"] * 1.03 + 0.002 * self.r["pecas"]
        self.assertAlmostEqual(self.m["consumo_bobina_m"], esperado, places=3)
        self.assertGreaterEqual(self.m["bobinas"], 1)
    def test_bobina_estreita_recusa(self):
        p = dict(P); p["bobina"] = {**F, "largura_m": 0.15, "massa_kg": 1000}
        with self.assertRaises(ValueError):
            bobina_e_maquina(self.r, p)
    def test_operacoes_por_peca(self):
        cortes = [o for o in self.m["operacoes"]
                  if o["operacao"] == "cortar_no_comprimento"]
        self.assertEqual(len(cortes), self.r["pecas"])
        self.assertGreater(self.m["furos_servico"], 0)
        self.assertIn("operacao", self.m["csv"])
        self.assertEqual(self.m["pos_processador_fabricante"],
                         "ausencia_declarada")
    def test_premissa_sem_fonte_recusa(self):
        p = dict(P); p["perfil"] = {"nome": "x",
                 "largura_desenvolvida_m": 0.2, "espessura_m": 0.001}
        with self.assertRaises(ValueError):
            planta_para_paineis(PLANTA, p)
    def test_hash_rt_preco(self):
        self.assertEqual(len(self.r["hash"]), 64)
        self.assertEqual(self.r["rt"], "")
        self.assertIn("sinapi_por_estado", self.r["preco"])
        self.assertGreater(self.r["parafusos"], 0)

if __name__ == "__main__":
    unittest.main(verbosity=2)
