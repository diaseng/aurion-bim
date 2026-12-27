import copy, os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from aurion_prancha_lavras import (golden_case, areas, validar, selo_campos,
                                   ESPACO_PREFEITURA, hash_modelo, FORMATOS_MM)

class TestPranchaLavras(unittest.TestCase):
    def setUp(self): self.m = golden_case()

    def test_golden_valido_e_areas_fecham(self):
        self.assertEqual(validar(self.m), [])
        a = areas(self.m)
        self.assertEqual((a["terreno_m2"], a["projecao_m2"], a["construida_m2"]),
                         (200.0, 96.0, 96.0))
        self.assertEqual(a["soma_ambientes_m2"], a["construida_m2"])

    def test_selo_campos_completos_e_vazios_declarados(self):
        campos = dict(selo_campos(self.m, 1, 2))
        for k in ("Título", "Uso", "Proprietário", "Endereço", "Lote/quadra/bairro",
                  "Inscrição cadastral", "Área terreno", "Responsável técnico",
                  "Escala", "Data / Revisão / Folha", "Hash do modelo (SHA-256)"):
            self.assertIn(k, campos)
        self.assertIn("vazio/declarado", campos["Proprietário"])
        self.assertIn("vazio/declarado", campos["Inscrição cadastral"])
        self.assertIn("RT vazio 0/21", campos["Responsável técnico"])
        self.assertIn("01/02", campos["Data / Revisão / Folha"])
        self.assertIn("1:100", campos["Escala"])

    def test_prefeitura_vazio_nao_aprovado(self):
        txt = " ".join(ESPACO_PREFEITURA)
        self.assertIn("NÃO APROVADO", txt)
        self.assertIn("não localizado", txt)  # ausência do modelo oficial declarada
        self.assertEqual(self.m["prefeitura"]["protocolo"], "")

    def test_recusa_rt_e_aprovacao_preenchidos(self):
        m = copy.deepcopy(self.m); m["rt"]["nome"] = "Fulano"
        self.assertTrue(any("RT preenchido" in e for e in validar(m)))
        m = copy.deepcopy(self.m); m["prefeitura"]["dap"] = "123/2026"
        self.assertTrue(any("prefeitura" in e for e in validar(m)))

    def test_recusa_multifamiliar_no_10x20(self):
        m = copy.deepcopy(self.m); m["uso"] = "multifamiliar"
        self.assertTrue(any("300" in e for e in validar(m)))
        m = copy.deepcopy(self.m); m["uso"] = "hotelaria"
        self.assertTrue(validar(m))

    def test_recusa_quadro_que_nao_fecha_e_permeavel_impossivel(self):
        m = copy.deepcopy(self.m); m["ambientes"][0]["area_m2"] += 5
        self.assertTrue(any("não fecha" in e for e in validar(m)))
        m = copy.deepcopy(self.m); m["area_permeavel_m2"] = 150
        self.assertTrue(any("permeável" in e for e in validar(m)))

    def test_hash_estavel_e_sensivel(self):
        self.assertEqual(hash_modelo(self.m), hash_modelo(golden_case()))
        m = copy.deepcopy(self.m); m["revisao"] = "R01"
        self.assertNotEqual(hash_modelo(self.m), hash_modelo(m))

    def test_formatos_lc425(self):  # físico A1/A0; A3 só ensaio
        self.assertEqual(FORMATOS_MM["A1"], (841, 594))
        self.assertEqual(FORMATOS_MM["A3"], (420, 297))

if __name__ == "__main__":
    unittest.main()
