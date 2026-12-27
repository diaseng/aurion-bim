import copy, unittest
from aurion_archiframe_residencial import exemplo, processar, saida_csv

class TestArchiFrame(unittest.TestCase):
    def setUp(self):
        self.proj, self.prem = exemplo()
        self.r = processar(self.proj, self.prem)

    def test_totais_reconciliam(self):
        t = self.r["totais"]
        self.assertEqual(t["pecas"], 116)
        self.assertEqual(t["paineis"], 4)
        self.assertEqual(sum(t["por_tipo"].values()), 116)
        vol = sum(p["volume_m3"] for p in self.r["pecas"])
        self.assertAlmostEqual(vol, t["volume_m3"], places=6)
        self.assertAlmostEqual(t["massa_kg"], t["volume_m3"] * 500, places=3)
        self.assertAlmostEqual(t["volume_com_perda_m3"],
                               t["volume_m3"] * 1.08, places=6)

    def test_aberturas_geram_verga_apoio_reforco(self):
        tipos = self.r["totais"]["por_tipo"]
        self.assertEqual(tipos["verga"], 3)          # J1, D1, J2
        self.assertEqual(tipos["contraverga"], 2)    # só janelas
        self.assertEqual(tipos["montante_apoio"], 6) # 2 por abertura
        self.assertEqual(tipos["montante_reforco"], 6)

    def test_piso_e_telhado(self):
        tipos = self.r["totais"]["por_tipo"]
        self.assertEqual(tipos["barrote_piso"], 11)  # 6 m / 0,60 + 1
        self.assertEqual(tipos["caibro"], 30)        # 15 posições x 2 águas
        self.assertEqual(tipos["cumeeira"], 1)
        caibro = [p for p in self.r["pecas"] if p["tipo"] == "caibro"][0]
        self.assertAlmostEqual(caibro["comprimento_m"], 3.464102, places=5)

    def test_lista_corte_agrupa_e_csv(self):
        self.assertEqual(sum(l["qtd"] for l in self.r["lista_corte"]), 116)
        self.assertIn("secao,comprimento_m,tipo,qtd", saida_csv(self.r))

    def test_premissa_sem_fonte_recusa(self):
        prem = copy.deepcopy(self.prem); del prem["espacamento"]["fonte"]
        with self.assertRaisesRegex(ValueError, "PREMISSA_SEM_FONTE_DATA"):
            processar(self.proj, prem)

    def test_abertura_fora_da_parede_recusa(self):
        proj = copy.deepcopy(self.proj)
        proj["paredes"][0]["aberturas"][0]["inicio_m"] = 7.5
        with self.assertRaisesRegex(ValueError, "ABERTURA_FORA_DA_PAREDE"):
            processar(proj, self.prem)

    def test_sistema_desconhecido_recusa(self):
        proj = copy.deepcopy(self.proj)
        proj["paredes"][0]["sistema"] = "alvenaria"
        with self.assertRaisesRegex(ValueError, "PAREDE_SISTEMA_DESCONHECIDO"):
            processar(proj, self.prem)

    def test_guid_deterministico_e_rt_vazio(self):
        r2 = processar(self.proj, self.prem)
        self.assertEqual([p["guid"] for p in self.r["pecas"]],
                         [p["guid"] for p in r2["pecas"]])
        self.assertIsNone(self.r["rt"])
        self.assertEqual(self.r["prefeitura"], "NÃO APROVADO")

    def test_paineis_area_e_pecas(self):
        self.assertEqual(sum(p["pecas"] for p in self.r["paineis"]),
                         116 - 11 - 30 - 1)
        self.assertAlmostEqual(sum(p["area_m2"] for p in self.r["paineis"]),
                               2 * 8 * 2.8 + 2 * 6 * 2.8, places=6)

if __name__ == "__main__":
    unittest.main()
