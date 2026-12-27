import copy, unittest
from aurion_sema_madeira import exemplo, processar, saida_csv

class TestSema(unittest.TestCase):
    def setUp(self):
        self.est, self.prem = exemplo()
        self.r = processar(self.est, self.prem)

    def test_totais_reconciliam(self):
        t = self.r["totais"]
        self.assertEqual(t["pecas"], 17)
        self.assertEqual(t["encaixes"], 15)
        vol = sum(l["volume_m3"] for l in self.r["pecas"])
        self.assertAlmostEqual(vol, t["volume_m3"], places=5)
        self.assertAlmostEqual(t["massa_kg"], t["volume_m3"] * 600, places=3)
        self.assertAlmostEqual(t["volume_com_perda_m3"],
                               t["volume_m3"] * 1.10, places=5)

    def test_lista_corte_agrupa(self):
        qtd = sum(g["qtd"] for g in self.r["lista_corte"])
        self.assertEqual(qtd, 17)
        tercas = [g for g in self.r["lista_corte"]
                  if g["secao"] == "0.080x0.150"]
        self.assertEqual(tercas[0]["qtd"], 7)

    def test_operacoes_por_encaixe(self):
        ops = self.r["operacoes_resumo"]
        self.assertEqual(ops["espiga"], 4)       # lado A (pilar) de E1-E4
        self.assertEqual(ops["furo_retangular"], 4)  # lado B (viga)
        self.assertEqual(ops["entalhe"], 7 + 8)  # terças + meia-madeira 2 lados
        self.assertEqual(ops["corte_angulado"], 4)

    def test_premissa_sem_fonte_recusa(self):
        prem = copy.deepcopy(self.prem); del prem["densidade"]["fonte"]
        with self.assertRaisesRegex(ValueError, "PREMISSA_SEM_FONTE_DATA"):
            processar(self.est, prem)

    def test_encaixe_profundo_recusa_sem_clamp(self):
        est = copy.deepcopy(self.est)
        est["encaixes"][0]["profundidade_m"] = 0.20
        with self.assertRaisesRegex(ValueError, "ENCAIXE_PROFUNDO_DEMAIS_RT"):
            processar(est, self.prem)

    def test_peca_invalida_recusa(self):
        est = copy.deepcopy(self.est); est["pecas"][0]["tipo"] = "laje"
        with self.assertRaisesRegex(ValueError, "PECA_TIPO_DESCONHECIDO"):
            processar(est, self.prem)

    def test_encaixe_peca_inexistente(self):
        est = copy.deepcopy(self.est); est["encaixes"][0]["peca_b"] = "XXX"
        with self.assertRaisesRegex(ValueError, "ENCAIXE_PECA_INEXISTENTE"):
            processar(est, self.prem)

    def test_guid_deterministico_e_rt_vazio(self):
        r2 = processar(self.est, self.prem)
        self.assertEqual([l["guid"] for l in self.r["pecas"]],
                         [l["guid"] for l in r2["pecas"]])
        self.assertIsNone(self.r["rt"])
        self.assertEqual(self.r["prefeitura"], "NÃO APROVADO")

    def test_csv(self):
        linhas = saida_csv(self.r).strip().splitlines()
        self.assertEqual(len(linhas), 18)  # cabeçalho + 17 peças

if __name__ == "__main__":
    unittest.main()
