import copy, math, unittest
from aurion_madeira_3d_eixos import (
    exemplo, processar, exportar_xml_generico, importar_xml_generico,
    saida_csv)

class TestMadeira3D(unittest.TestCase):
    def setUp(self):
        self.m, self.prem = exemplo()
        self.r = processar(self.m, self.prem)

    def test_totais_reconciliam(self):
        t = self.r["totais"]
        self.assertEqual((t["pecas"], t["nos"], t["encaixes"]), (13, 18, 20))
        self.assertAlmostEqual(sum(p["volume_m3"] for p in self.r["pecas"]),
                               t["volume_m3"], places=5)
        self.assertAlmostEqual(t["massa_kg"], t["volume_m3"] * 600, places=2)
        self.assertEqual(self.r["alertas_proximidade"], [])

    def test_eixo_e_referencial_ortonormal(self):
        dia = [p for p in self.r["pecas"] if p["id"] == "DIA1"][0]
        self.assertAlmostEqual(dia["comprimento_m"], math.sqrt(2), places=4)
        ref = dia["referencial_local"]
        for a in ref.values():
            self.assertAlmostEqual(math.sqrt(sum(x*x for x in a)), 1.0, places=5)
        x, y = ref["x_eixo"], ref["y_secao"]
        self.assertAlmostEqual(sum(x[i]*y[i] for i in range(3)), 0.0, places=5)
        self.assertEqual(len(dia["cantos_solido"]), 8)

    def test_encaixe_posicao_e_angulo(self):
        e5 = [e for e in self.r["encaixes"] if e["id"] == "E5"][0]
        self.assertEqual(e5["angulo_entre_eixos_graus"], 45.0)
        self.assertEqual(e5["posicoes"]["peca_b"]["posicao_ao_longo_m"], 2.0)

    def test_operacoes_reconciliam(self):
        ops = self.r["operacoes_resumo"]
        self.assertEqual(ops["espiga"], 4)
        self.assertEqual(ops["furo_retangular"], 4)
        self.assertEqual(ops["marcacao_identificacao"], 13)
        self.assertEqual(sum(ops.values()),
                         sum(len(p["operacoes"]) for p in self.r["pecas"]))

    def test_conjuntos_e_paineis(self):
        self.assertEqual(sum(c["qtd_pecas"] for c in self.r["conjuntos"]), 13)
        paineis = {p["nome"]: p["qtd_pecas"] for p in self.r["paineis"]}
        self.assertEqual(paineis, {"parede_frontal": 4, "parede_fundo": 4})

    def test_xml_proprio_roundtrip_nao_btl(self):
        xml = exportar_xml_generico(self.r)
        self.assertIn('compatibilidade="nao-btl-btlx"', xml)
        volta = importar_xml_generico(xml)
        self.assertEqual(volta["pecas"], 13)
        self.assertEqual(volta["operacoes"],
                         sum(len(p["operacoes"]) for p in self.r["pecas"]))
        with self.assertRaisesRegex(ValueError, "XML_ESQUEMA_DESCONHECIDO"):
            importar_xml_generico("<btlx/>")

    def test_premissa_sem_fonte_recusa(self):
        prem = copy.deepcopy(self.prem); del prem["densidade"]["data"]
        with self.assertRaisesRegex(ValueError, "PREMISSA_SEM_FONTE_DATA"):
            processar(self.m, prem)

    def test_referencia_paralela_recusa(self):
        m = copy.deepcopy(self.m)
        m["pecas"][0]["referencia_secao"] = [0, 0, 1]  # paralela ao pilar
        with self.assertRaisesRegex(ValueError, "REFERENCIA_PARALELA_AO_EIXO"):
            processar(m, self.prem)

    def test_encaixe_fora_do_eixo_recusa(self):
        m = copy.deepcopy(self.m)
        m["encaixes"][0]["ponto"] = [0.5, 0, 3]
        with self.assertRaisesRegex(ValueError, "ENCAIXE_FORA_DO_EIXO"):
            processar(m, self.prem)

    def test_encaixe_profundo_recusa_sem_clamp(self):
        m = copy.deepcopy(self.m)
        m["encaixes"][0]["profundidade_m"] = 0.20
        with self.assertRaisesRegex(ValueError, "ENCAIXE_PROFUNDO_DEMAIS_RT"):
            processar(m, self.prem)

    def test_proximidade_sem_encaixe_alerta(self):
        m = copy.deepcopy(self.m)
        m["encaixes"] = [e for e in m["encaixes"] if e["id"] != "E13"]
        r = processar(m, self.prem)
        pares = [tuple(a["pecas"]) for a in r["alertas_proximidade"]]
        self.assertIn(("PIL1", "FRE1"), pares)

    def test_guid_deterministico_rt_vazio_csv(self):
        r2 = processar(self.m, self.prem)
        self.assertEqual([p["guid"] for p in self.r["pecas"]],
                         [p["guid"] for p in r2["pecas"]])
        self.assertIsNone(self.r["rt"])
        self.assertEqual(self.r["prefeitura"], "NÃO APROVADO")
        self.assertEqual(len(saida_csv(self.r).strip().splitlines()), 14)

if __name__ == "__main__":
    unittest.main()
