import copy, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import aurion_dap_lavras as dap


class TestDapLavras(unittest.TestCase):
    def setUp(self):
        self.m = dap.golden_case()
        self.itens = {i["id"]: i for i in dap.checklist(self.m)}

    def test_golden_nao_pronto_e_bloqueantes_nomeados(self):
        v = dap.veredito(self.m)
        self.assertFalse(v["pronto_para_protocolo"])
        self.assertIn("NÃO PROTOCOLAR AINDA", v["veredito"])
        for id_ in ("DAP-01", "DAP-02", "DAP-03", "DAP-04", "DAP-05",
                    "PAS-04", "PAS-06", "PAS-09", "PAS-13", "FORM-03", "ZONE-02"):
            self.assertIn(id_, v["bloqueantes"], id_)
        self.assertEqual(v["total_itens"], 23)
        self.assertEqual(sum(v["contagem"].values()), 23)

    def test_presentes_so_o_que_o_modelo_prova(self):
        for id_ in ("PAS-08", "PAS-11", "FORM-01", "FORM-02", "ZONE-01"):
            self.assertEqual(self.itens[id_]["estado"], "presente" if id_ != "PAS-11"
                             else "nao_aplicavel", id_)
        self.assertEqual(self.itens["DAP-02"]["estado"], "parcial")  # selo genérico
        self.assertIn("não localizado", self.itens["DAP-02"]["evidência"])

    def test_evidencia_declarada_destrava_so_o_item(self):
        itens = {i["id"]: i for i in dap.checklist(self.m, {"matricula_365d": True})}
        self.assertEqual(itens["DAP-01"]["estado"], "presente")
        self.assertIn("declarado", itens["DAP-01"]["evidência"])
        self.assertEqual(itens["DAP-04"]["estado"], "ausente")  # RT segue 0/21

    def test_tudo_declarado_mas_parciais_do_modelo_seguem_bloqueando(self):
        ev = {k: True for k in ("matricula_365d", "selo_oficial_dwg", "copia_dwg",
                                "termo_responsabilidade", "assinatura_proprietario",
                                "assinatura_rt", "certidao_zoneamento")}
        v = dap.veredito(self.m, ev)
        self.assertFalse(v["pronto_para_protocolo"])  # PAS-04/05/06/09 etc. não somem
        self.assertIn("PAS-09", v["bloqueantes"])

    def test_recusa_multifamiliar_e_hotelaria_no_10x20(self):
        for uso in ("multifamiliar", "misto", "economico_local", "hotelaria"):
            m = copy.deepcopy(self.m); m["uso"] = uso
            self.assertTrue(any("abaixo do mínimo" in r for r in dap.recusas(m)), uso)
            itens = {i["id"]: i for i in dap.checklist(m)}
            self.assertEqual(itens["ZONE-01"]["estado"], "ausente", uso)

    def test_recusas_formato_escala_rt_prefeitura(self):
        m = copy.deepcopy(self.m); m["formato_fisico"] = "A3"
        self.assertTrue(any("A3 é ensaio" in r for r in dap.recusas(m)))
        m = copy.deepcopy(self.m); m["escala"] = "1:50"
        self.assertTrue(any("escala" in r for r in dap.recusas(m)))
        m = copy.deepcopy(self.m); m["rt"]["nome"] = "Fulano"
        self.assertTrue(any("RT preenchido" in r for r in dap.recusas(m)))
        m = copy.deepcopy(self.m); m["prefeitura"]["dap"] = "123"
        self.assertTrue(any("prefeitura preenchido" in r for r in dap.recusas(m)))

    def test_quadro_nao_fecha_e_permeavel_impossivel(self):
        m = copy.deepcopy(self.m); m["ambientes"][0]["area_m2"] += 1
        self.assertTrue(any("não fecha" in r for r in dap.recusas(m)))
        m = copy.deepcopy(self.m); m["area_permeavel_m2"] = 150.0
        self.assertTrue(any("permeável maior" in r for r in dap.recusas(m)))

    def test_corte_exigido_com_2_pavimentos(self):
        m = copy.deepcopy(self.m); m["edificação"]["pavimentos"] = 2
        m["ambientes"] = [{"nome": "Total", "area_m2": 192.0}]
        itens = {i["id"]: i for i in dap.checklist(m)}
        self.assertEqual(itens["PAS-11"]["estado"], "ausente")
        itens = {i["id"]: i for i in dap.checklist(m, {"corte_esquematico": True})}
        self.assertEqual(itens["PAS-11"]["estado"], "presente")

    def test_quadro_parametros_sem_conforme_sem_certidao(self):
        q = dap.quadro_parametros(self.m)
        texto = " ".join(f"{x['parametro']} {x['calculado']} {x['exigido']}" for x in q)
        self.assertIn("48.0%", texto); self.assertIn("0.48", texto)
        self.assertIn("aguarda certidão", texto)
        self.assertNotIn("conforme", texto.lower().replace("não ha 'conforme'", ""))

    def test_memorial_declara_ausencias_e_nao_inventa(self):
        mem = dap.memorial_descritivo(self.m)
        for trecho in ("NÃO APROVADO", "RT vazio 0/21", "0/147",
                       "NÃO DECLARADO no modelo", "vazio/declarado",
                       "Total: 96.00 m²", "NÃO PROTOCOLAR AINDA",
                       "selo atual é genérico declarado"):
            self.assertIn(trecho, mem, trecho)
        self.assertNotIn("aprovado pela prefeitura", mem.lower())

    def test_hash_estavel_e_sensivel(self):
        self.assertEqual(dap.hash_modelo(self.m), dap.hash_modelo(dap.golden_case()))
        m = copy.deepcopy(self.m); m["area_permeavel_m2"] = 61.0
        self.assertNotEqual(dap.hash_modelo(self.m), dap.hash_modelo(m))

    def test_areas_golden(self):
        a = dap.áreas(self.m)
        self.assertEqual((a["terreno_m2"], a["projecao_m2"], a["construida_m2"]),
                         (200.0, 96.0, 96.0))
        self.assertEqual(a["permeavel_pct"], 31.0)


if __name__ == "__main__":
    unittest.main()
