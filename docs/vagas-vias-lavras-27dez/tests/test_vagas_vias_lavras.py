import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import aurion_vagas_vias_lavras as V


class TestVagasVias(unittest.TestCase):
    def setUp(self):
        self.m = V.golden_case()

    def test_golden_isento_mas_geometria_reprova(self):
        self.assertEqual(V.recusas(self.m), [])
        v = V.veredito(self.m)
        self.assertEqual(v["exigidas"], 0)          # art. 39 §1º unifamiliar
        self.assertEqual(v["declaradas"], 1)
        self.assertEqual(v["computaveis"], 0)       # invade projeção
        self.assertIn("NÃO FECHAM", v["veredito"])
        self.assertTrue(any("invade a projeção" in b for b in v["bloqueantes"]))
        self.assertEqual(v["rt_assinados"], "0/21")
        self.assertIn("NÃO APROVADO", v["status_prefeitura"])

    def test_invasao_aritmetica(self):
        # vaga x0,5-3,0 y0-5; projeção x1-9 y3-15 -> sobrepõe 2,0 x 2,0 = 4,0 m²
        l = V.avaliar(self.m)["linhas"][0]
        self.assertTrue(any("4.00 m²" in p for p in l["problemas"]))

    def test_vaga_que_cabe_fecha(self):
        m = copy.deepcopy(self.m)
        m["edificacao"]["profundidade_m"] = 10.0     # projeção y3-13
        m["vagas"][0].update({"x_m": 7.50, "y_m": 15.0})  # fundo livre
        v = V.veredito(m)
        self.assertEqual(v["computaveis"], 1)
        self.assertIn("FECHAM CONTRA", v["veredito"])
        self.assertNotIn("aprovado pela prefeitura", v["veredito"].lower())

    def test_multifamiliar_um_por_unidade_e_lote_recusado(self):
        m = copy.deepcopy(self.m); m["uso"] = "multifamiliar"
        m["unidades_residenciais"] = 4
        self.assertTrue(any("abaixo do mínimo" in r for r in V.recusas(m)))
        m["lote"] = {"frente_m": 12.0, "fundo_m": 25.0}   # 300 m²/12 m
        self.assertEqual(V.vagas_exigidas(m)[0], 4)
        self.assertTrue(any("computáveis 0 < exigidas 4" in b
                            for b in V.veredito(m)["bloqueantes"]))

    def test_nao_residencial_por_via_e_sem_via_nao_avalia(self):
        m = copy.deepcopy(self.m); m["uso"] = "economico_local"
        m["lote"] = {"frente_m": 12.0, "fundo_m": 25.0}
        m["area_liquida_nao_residencial_m2"] = 240.0
        self.assertEqual(V.vagas_exigidas(m)[0], 3)       # via local 1/100
        m["via"]["classificacao"] = "coletora"
        self.assertEqual(V.vagas_exigidas(m)[0], 5)       # 1/50, ceil 4,8
        m["via"]["classificacao"] = None
        self.assertIsNone(V.vagas_exigidas(m)[0])
        self.assertTrue(any("não avaliar" in b for b in V.veredito(m)["bloqueantes"]))

    def test_misto_soma_e_especial_anexo_v(self):
        m = copy.deepcopy(self.m); m["uso"] = "misto"
        m["lote"] = {"frente_m": 12.0, "fundo_m": 25.0}
        m["unidades_residenciais"] = 2
        m["area_liquida_nao_residencial_m2"] = 130.0
        self.assertEqual(V.vagas_exigidas(m)[0], 2 + 2)   # local ceil(1,3)
        m["atividade_especial"] = "shopping_center"
        self.assertEqual(V.vagas_exigidas(m)[0], 2 + 6)   # ceil(130/25)
        m["atividade_especial"] = "hospital"
        self.assertTrue(any("Anexo V" in r for r in V.recusas(m)))

    def test_art40_dimensao_rebaixamento_rampa_esquina(self):
        m = copy.deepcopy(self.m)
        m["vagas"][0].update({"largura_m": 2.20, "x_m": 7.5, "y_m": 15.0})
        self.assertTrue(any("art. 40 VI" in b for b in V.veredito(m)["bloqueantes"]))
        m = copy.deepcopy(self.m); m["acessos"][0]["rebaixamento_m"] = 5.00
        self.assertTrue(any("teto 4.80" in b for b in V.veredito(m)["bloqueantes"]))
        m = copy.deepcopy(self.m); m["acessos"][0]["rampa_m"] = 0.80
        self.assertTrue(any("rampa" in b for b in V.veredito(m)["bloqueantes"]))
        m = copy.deepcopy(self.m); m["via"]["esquina"] = True
        self.assertTrue(any("esquina" in b for b in V.veredito(m)["bloqueantes"]))
        m["acessos"][0]["distancia_esquina_m"] = 5.0
        self.assertFalse(any("esquina" in b for b in V.veredito(m)["bloqueantes"]))

    def test_dois_acessos_e_angulo_sem_parametro(self):
        m = copy.deepcopy(self.m)
        m["acessos"].append({"rebaixamento_m": 1.00, "rampa_m": 0.50,
                             "perpendicular": True, "distancia_esquina_m": None,
                             "posicao_testada_m": 5.00})  # 3,25 m do 1º
        self.assertTrue(any("5,20" in b for b in V.veredito(m)["bloqueantes"]))
        m = copy.deepcopy(self.m); m["vagas"][0]["angulo_graus"] = 60
        self.assertTrue(any("sem parâmetro" in b for b in V.veredito(m)["bloqueantes"]))
        m["vagas"][0]["angulo_graus"] = 45; m["corredor_circulacao_m"] = 3.00
        self.assertTrue(any("corredor" in b for b in V.veredito(m)["bloqueantes"]))

    def test_vaga_bloqueada_art40_viii(self):
        m = copy.deepcopy(self.m); m["uso"] = "multifamiliar"
        m["lote"] = {"frente_m": 12.0, "fundo_m": 25.0}
        m["unidades_residenciais"] = 2
        m["vagas"] = [
            {"numero": "V-01", "largura_m": 2.5, "comprimento_m": 5.0,
             "angulo_graus": 90, "x_m": 0.0, "y_m": 20.0, "unidade": "101",
             "bloqueada_por": None},
            {"numero": "V-02", "largura_m": 2.5, "comprimento_m": 5.0,
             "angulo_graus": 90, "x_m": 3.0, "y_m": 20.0, "unidade": "102",
             "bloqueada_por": "V-01"}]
        self.assertEqual(V.avaliar(m)["computaveis"], 1)  # unidades distintas
        m["vagas"][1]["unidade"] = "101"
        self.assertEqual(V.avaliar(m)["computaveis"], 2)  # mesma unidade

    def test_sobreposicao_entre_vagas(self):
        m = copy.deepcopy(self.m)
        m["vagas"] = [dict(self.m["vagas"][0], x_m=0.0, y_m=15.0),
                      dict(self.m["vagas"][0], numero="V-02", x_m=1.0, y_m=15.0)]
        a = V.avaliar(m)
        self.assertEqual(a["computaveis"], 0)
        self.assertTrue(all(any("sobrepõe" in p for p in l["problemas"])
                            for l in a["linhas"]))

    def test_recusas_uso_rt_prefeitura_preco_numero(self):
        for uso in ("multifamiliar", "misto", "economico_local", "hotelaria"):
            m = copy.deepcopy(self.m); m["uso"] = uso
            self.assertTrue(any("abaixo do mínimo" in r for r in V.recusas(m)), uso)
        m = copy.deepcopy(self.m); m["rt"]["nome"] = "Alguém"
        self.assertTrue(any("RT preenchido" in r for r in V.recusas(m)))
        m = copy.deepcopy(self.m); m["prefeitura"]["dap"] = "123"
        self.assertTrue(any("prefeitura preenchido" in r for r in V.recusas(m)))
        m = copy.deepcopy(self.m); m["vagas"][0]["preco_sinapi"] = 100
        self.assertTrue(any("preço" in r for r in V.recusas(m)))
        m = copy.deepcopy(self.m)
        m["vagas"].append(dict(m["vagas"][0]))            # número duplicado
        self.assertTrue(any("duplicado" in r for r in V.recusas(m)))

    def test_faixa_acumulacao_e_hash_e_quadro_sem_preco(self):
        a = V.avaliar(self.m)
        self.assertEqual(a["area_estacionamento_declarada_m2"], 12.5)
        self.assertEqual(a["faixa_acumulacao_anexo_vi"],
                         {"comprimento_m": 5, "n_faixas": 1})
        self.assertFalse(a["pista_acumulacao_exigida_art39_p2"])
        self.assertEqual(V.hash_modelo(self.m), V.hash_modelo(V.golden_case()))
        m = copy.deepcopy(self.m); m["vagas"][0]["largura_m"] = 2.51
        self.assertNotEqual(V.hash_modelo(self.m), V.hash_modelo(m))
        q = V.quadro_markdown(self.m)
        self.assertIn("NÃO APROVADO", q); self.assertIn("0/147", q)
        self.assertIn("art. 39 §1º", q); self.assertNotIn("R$", q)


if __name__ == "__main__":
    unittest.main()
