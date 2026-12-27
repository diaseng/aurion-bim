import copy, unittest
from aurion_strucsoft_besmart import (ARQ_ENSAIO, IFC_ENSAIO, PREMISSAS_ENSAIO,
                                     importar_ifc, painelizar, saida_generica_csv)

class TestStrucsoftBeSmart(unittest.TestCase):
    def setUp(self):
        self.r = painelizar(copy.deepcopy(ARQ_ENSAIO), copy.deepcopy(PREMISSAS_ENSAIO))

    def test_paineis_respeitam_maximo(self):
        self.assertTrue(all(p["comprimento_m"] <= 3.0 + 1e-9 for p in self.r["paineis"]))
        self.assertEqual(self.r["resumo"]["n_paineis"], 5)  # 8m->3, 5m->2

    def test_linear_reconcilia_pecas(self):
        soma = round(sum(p["comprimento_m"] for p in self.r["pecas"]), 4)
        self.assertEqual(soma, self.r["resumo"]["linear_m"])
        self.assertEqual(self.r["resumo"]["n_pecas"], len(self.r["pecas"]))

    def test_massa_e_chapas(self):
        self.assertAlmostEqual(self.r["resumo"]["massa_kg"],
                               round(self.r["resumo"]["linear_m"] * 1.85, 3))
        self.assertGreater(self.r["resumo"]["chapas"], 0)

    def test_abertura_gera_verga_peitoril_ombreiras(self):
        tipos = [p["tipo"] for p in self.r["pecas"]]
        self.assertEqual(tipos.count("verga"), 2)
        self.assertEqual(tipos.count("peitoril"), 1)
        self.assertEqual(tipos.count("ombreira_esq"), 2)

    def test_montante_interrompido_vira_curto(self):
        tipos = [p["tipo"] for p in self.r["pecas"]]
        self.assertIn("montante_curto_sobre_verga", tipos)

    def test_guid_estavel_e_unico(self):
        r2 = painelizar(copy.deepcopy(ARQ_ENSAIO), copy.deepcopy(PREMISSAS_ENSAIO))
        self.assertEqual(self.r["resumo"]["hash"], r2["resumo"]["hash"])
        guids = [p["guid"] for p in self.r["pecas"]]
        self.assertEqual(len(guids), len(set(guids)))

    def test_premissa_sem_fonte_recusa(self):
        prem = copy.deepcopy(PREMISSAS_ENSAIO); del prem["perfil"]["fonte"]
        with self.assertRaises(ValueError):
            painelizar(copy.deepcopy(ARQ_ENSAIO), prem)

    def test_abertura_fora_parede_recusa(self):
        arq = {"paredes": [{"id": "P1", "comprimento_m": 3.0, "altura_m": 2.8,
                            "aberturas": [{"x_m": 2.5, "largura_m": 1.0,
                                           "altura_m": 1.0, "peitoril_m": 0.0}]}]}
        with self.assertRaises(ValueError):
            painelizar(arq, copy.deepcopy(PREMISSAS_ENSAIO))

    def test_ifc_subconjunto_e_quarentena(self):
        arq = importar_ifc(IFC_ENSAIO)
        self.assertEqual(len(arq["paredes"]), 1)
        self.assertEqual(len(arq["paredes"][0]["aberturas"]), 1)
        self.assertEqual(len(arq["quarentena"]), 1)
        self.assertIn("SEM_DIMENSAO", arq["quarentena"][0]["motivo"])

    def test_ifc_sem_parede_recusa(self):
        with self.assertRaises(ValueError):
            importar_ifc("ISO-10303-21; END-ISO-10303-21;")

    def test_saida_csv_generica(self):
        csv_txt = saida_generica_csv(self.r)
        linhas = csv_txt.strip().splitlines()
        self.assertEqual(len(linhas), self.r["resumo"]["n_pecas"] + 1)
        self.assertTrue(linhas[0].startswith("painel,parede,tipo"))

    def test_rt_vazio_e_preco_fora(self):
        self.assertEqual(self.r["resumo"]["rt"], "")
        self.assertEqual(self.r["resumo"]["prefeitura"], "NÃO APROVADO")
        self.assertIn("sinapi_por_estado", self.r["resumo"]["preco"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
