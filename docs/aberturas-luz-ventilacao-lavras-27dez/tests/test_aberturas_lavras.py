import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import aurion_aberturas_lavras as A


def linha(m, nome):
    return next(l for l in A.avaliar(m) if l["ambiente"] == nome)


class TestAberturas(unittest.TestCase):
    def setUp(self):
        self.m = A.golden_case()

    def test_golden_sem_recusas_e_banheiro_bloqueante(self):
        self.assertEqual(A.recusas(self.m), [])
        v = A.veredito(self.m)
        self.assertEqual(v["bloqueantes"], ["Quarto 1", "Quarto 2", "Banheiro"])
        self.assertIn("NÃO FECHAM", v["veredito"])
        self.assertEqual(v["rt_assinados"], "0/21")
        self.assertIn("NÃO APROVADO", v["status_prefeitura"])

    def test_aritmetica_por_ambiente(self):
        sala = linha(self.m, "Sala/estar")  # 2,4x1,5x0,5 + 0,9x2,1x0,85
        self.assertAlmostEqual(sala["area_efetiva_declarada_m2"], 1.8 + 1.6065, places=4)
        self.assertAlmostEqual(sala["area_exigida_premissa_m2"], 18 / 6, places=4)
        self.assertEqual(sala["estado"], "atende_premissa")
        q2 = linha(self.m, "Quarto 2")  # 1,5x1,2x0,5=0,90 < 10/6
        self.assertEqual(q2["estado"], "abaixo_premissa")
        self.assertAlmostEqual(q2["deficit_m2"], 10 / 6 - 0.90, places=4)

    def test_sem_criterio_nao_avalia(self):
        m = copy.deepcopy(self.m); m["criterio"] = None
        self.assertEqual(linha(m, "Sala/estar")["estado"], "sem_criterio")
        self.assertIn("Sala/estar", A.veredito(m)["bloqueantes"])

    def test_criterio_sem_fonte_recusado(self):
        m = copy.deepcopy(self.m); m["criterio"] = {"razoes": {"servico": 0.125}}
        self.assertTrue(any("sem fonte" in r for r in A.recusas(m)))

    def test_abertura_interna_conta_zero(self):
        m = copy.deepcopy(self.m)
        for ab in m["aberturas"]:
            if ab["ambiente"] == "Quarto 1":
                ab["voltada_para"] = "interno"
        q1 = linha(m, "Quarto 1")
        self.assertEqual(q1["area_efetiva_declarada_m2"], 0.0)
        self.assertEqual(q1["estado"], "abaixo_premissa")

    def test_mecanica_declarada_vira_parcial_nao_aprovado(self):
        m = copy.deepcopy(self.m)
        m["ventilacao_mecanica_declarada"] = ["Banheiro"]
        self.assertEqual(linha(m, "Banheiro")["estado"], "parcial_mecanica_declarada")
        self.assertIn("NÃO FECHAM", A.veredito(m)["veredito"])

    def test_coeficiente_ausente_marca_teto(self):
        m = copy.deepcopy(self.m)
        del m["aberturas"][2]["coeficiente_abertura"]  # cozinha
        coz = linha(m, "Cozinha")
        self.assertTrue(any("teto" in n for n in coz["notas"]))

    def test_recusas_uso_rt_prefeitura_preco(self):
        for uso in ("multifamiliar", "misto", "economico_local", "hotelaria"):
            m = copy.deepcopy(self.m); m["uso"] = uso
            self.assertTrue(any("abaixo do mínimo" in r for r in A.recusas(m)), uso)
        m = copy.deepcopy(self.m); m["rt"]["nome"] = "Alguém"
        self.assertTrue(any("RT preenchido" in r for r in A.recusas(m)))
        m = copy.deepcopy(self.m); m["prefeitura"]["dap"] = "123"
        self.assertTrue(any("prefeitura preenchido" in r for r in A.recusas(m)))
        m = copy.deepcopy(self.m); m["aberturas"][0]["preco_sinapi"] = 100
        self.assertTrue(any("preço" in r for r in A.recusas(m)))

    def test_recusas_dimensao_e_ambiente(self):
        m = copy.deepcopy(self.m); m["aberturas"][0]["altura_m"] = 3.10
        self.assertTrue(any("pé-direito" in r for r in A.recusas(m)))
        m = copy.deepcopy(self.m); m["aberturas"][0]["coeficiente_abertura"] = 1.5
        self.assertTrue(any("coeficiente" in r for r in A.recusas(m)))
        m = copy.deepcopy(self.m); m["aberturas"][0]["ambiente"] = "Garagem"
        self.assertTrue(any("inexistente" in r for r in A.recusas(m)))

    def test_tudo_atendendo_fecha_contra_premissa(self):
        m = copy.deepcopy(self.m)
        m["aberturas"].append({"ambiente": "Banheiro", "tipo": "janela basculante",
                               "largura_m": 0.80, "altura_m": 0.80,
                               "coeficiente_abertura": 0.90, "voltada_para": "exterior"})
        for ab in m["aberturas"]:
            if ab["ambiente"] in ("Quarto 1", "Quarto 2"):
                ab["largura_m"] = 2.80
        v = A.veredito(m)
        self.assertEqual(v["bloqueantes"], [])
        self.assertIn("PREMISSA DECLARADA", v["veredito"])
        self.assertNotIn("aprovado pela prefeitura", v["veredito"].lower())

    def test_hash_estavel_e_sensivel_e_quadro_sem_preco(self):
        self.assertEqual(A.hash_modelo(self.m), A.hash_modelo(A.golden_case()))
        m = copy.deepcopy(self.m); m["aberturas"][0]["largura_m"] = 2.41
        self.assertNotEqual(A.hash_modelo(self.m), A.hash_modelo(m))
        q = A.quadro_markdown(self.m)
        self.assertIn("NÃO APROVADO", q); self.assertIn("0/147", q)
        self.assertNotIn("R$", q)


if __name__ == "__main__":
    unittest.main()
