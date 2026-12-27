import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import aurion_dxf_lavras as D


class TestDxfLavras(unittest.TestCase):
    def setUp(self):
        self.m = D.golden_case()
        self.dxf, self.rec = D.gerar_dxf(self.m)

    def test_golden_gera_e_rele(self):
        self.assertEqual(self.rec, [])
        info = D.analisar_dxf(self.dxf)
        self.assertEqual(info["versao"], "AC1009")
        self.assertEqual(info["insunits"], 6)  # metros
        self.assertGreaterEqual(info["n_entidades"], 25)
        self.assertEqual(set(info["camadas"]),
                         {c for c, _ in D.CAMADAS})

    def test_geometria_golden_no_dxf(self):
        info = D.analisar_dxf(self.dxf)
        polys = {e["camada"]: e["pontos"] for e in info["entidades"]
                 if e["tipo"] == "POLYLINE" and e["camada"] in
                 ("LOTE", "EDIFICACAO", "VAGA", "CONFLITO")}
        self.assertEqual(polys["LOTE"],
                         [(0, 0), (10, 0), (10, 20), (0, 20)])
        self.assertEqual(polys["EDIFICACAO"],
                         [(1, 3), (9, 3), (9, 15), (1, 15)])
        self.assertEqual(polys["VAGA"],
                         [(0.5, 0), (3.0, 0), (3.0, 5.0), (0.5, 5.0)])
        # conflito 2,00 x 2,00 = 4,00 m² desenhado, não escondido
        self.assertEqual(polys["CONFLITO"],
                         [(1, 3), (3.0, 3), (3.0, 5.0), (1, 5.0)])
        self.assertEqual(D.conflitos(self.m)[0]["area_m2"], 4.0)

    def test_textos_obrigatorios_e_sem_preco(self):
        info = D.analisar_dxf(self.dxf)
        junto = " ".join(info["textos"])
        for trecho in ("NAO APROVADO", "SELO GENERICO DECLARADO",
                       "RT assinados: 0/21", "SINAPI confirmado 0/147",
                       "V-01", "REBAIXAMENTO 3.00", "CONFLITO"):
            self.assertIn(trecho, junto)
        self.assertNotIn("R$", self.dxf)
        self.assertNotIn("aprovado pela prefeitura", junto.lower()
                         .replace("nao aprovado", ""))
        self.dxf.encode("ascii")  # R12 ASCII puro (acentos escapados)

    def test_recusa_uso_fora_da_lei_no_10x20(self):
        for uso in ("multifamiliar", "misto", "economico_local", "hotelaria"):
            m = copy.deepcopy(self.m); m["uso"] = uso
            dxf, rec = D.gerar_dxf(m)
            self.assertIsNone(dxf)
            self.assertTrue(any("Anexo III" in r for r in rec), (uso, rec))

    def test_recusa_vaga_fora_de_90_e_sem_numero(self):
        m = copy.deepcopy(self.m); m["vagas"][0]["angulo_graus"] = 45
        self.assertIsNone(D.gerar_dxf(m)[0])
        m = copy.deepcopy(self.m); m["vagas"][0]["numero"] = ""
        self.assertIsNone(D.gerar_dxf(m)[0])

    def test_recusa_rt_prefeitura_preco_status_escala(self):
        casos = []
        m = copy.deepcopy(self.m); m["rt"]["nome"] = "Alguém"; casos.append(m)
        m = copy.deepcopy(self.m); m["prefeitura"]["dap"] = "123"; casos.append(m)
        m = copy.deepcopy(self.m); m["vagas"][0]["preco_sinapi"] = 1; casos.append(m)
        m = copy.deepcopy(self.m)
        m["prefeitura"]["status"] = "aprovado"; casos.append(m)
        m = copy.deepcopy(self.m); m["escala_digital"] = "1:50"; casos.append(m)
        for m in casos:
            self.assertIsNone(D.gerar_dxf(m)[0], m)

    def test_vaga_que_cabe_sem_conflito(self):
        m = copy.deepcopy(self.m)
        m["vagas"][0].update({"comprimento_m": 3.0})  # cabe no recuo-premissa
        dxf, rec = D.gerar_dxf(m)
        self.assertEqual(rec, [])
        self.assertEqual(D.conflitos(m), [])
        self.assertNotIn("CONFLITO:", dxf)

    def test_parser_rejeita_dxf_quebrado(self):
        with self.assertRaises(ValueError):
            D.analisar_dxf("0\nSECTION\n2\nHEADER\n")  # sem EOF
        with self.assertRaises(ValueError):
            D.analisar_dxf("0\nEOF\n7\n")  # ímpar

    def test_hash_estavel_e_sensivel(self):
        self.assertEqual(D.hash_modelo(self.m), D.hash_modelo(D.golden_case()))
        m = copy.deepcopy(self.m); m["revisao"] = "R01"
        self.assertNotEqual(D.hash_modelo(self.m), D.hash_modelo(m))
        self.assertEqual(D.gerar_dxf(self.m)[0], self.dxf)  # determinístico

    def test_veredito_declara_dwg_pendente(self):
        v = D.veredito(self.m)
        self.assertIn("DWG", v["veredito"])
        self.assertIn("pendentes", v["veredito"])
        self.assertEqual(v["sinapi_confirmado"], "0/147")
        self.assertEqual(v["rt_assinados"], "0/21")
        self.assertNotIn("R$", D.quadro_markdown(self.m))


if __name__ == "__main__":
    unittest.main()
