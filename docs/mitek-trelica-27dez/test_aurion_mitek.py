import unittest

from aurion_mitek_trelica import (PREMISSA_ENSAIO, RecusaNomeada,
                                  folha_montagem, gerar_trelica,
                                  lista_corte, lista_corte_csv)


def fink():
    return gerar_trelica("fink", 8.0, 2.0, 8, premissa_chapa=PREMISSA_ENSAIO)


class TestMitekTrelica(unittest.TestCase):
    def test_geometria_fink_reconcilia(self):
        t = fink()
        r = t.resumo(densidade_kg_m3=600, perda=0.10, repeticoes=9)
        self.assertEqual(r["vao_m"], 8.0)
        self.assertGreater(r["barras"], 20)
        self.assertEqual(r["selo_rt"], "")
        self.assertEqual(r["prefeitura"], "NAO APROVADO")
        self.assertAlmostEqual(r["volume_com_perda_m3"],
                               r["volume_m3"] * 1.10, places=5)

    def test_tipos_geram(self):
        for tipo in ("fink", "how", "pratt", "paralela"):
            t = gerar_trelica(tipo, 6.0, 1.5, 6,
                              premissa_chapa=PREMISSA_ENSAIO)
            self.assertGreater(len(t.barras), 10, tipo)
            self.assertGreater(len(t.chapas), 5, tipo)

    def test_sem_premissa_chapa_recusa(self):
        with self.assertRaises(RecusaNomeada) as c:
            gerar_trelica("fink", 8.0, 2.0, 8)
        self.assertIn("CHAPA_CONECTORA_SEM_PREMISSA_RT", str(c.exception))

    def test_premissa_sem_fonte_recusa(self):
        p = dict(PREMISSA_ENSAIO); p.pop("fonte")
        with self.assertRaises(RecusaNomeada):
            gerar_trelica("fink", 8.0, 2.0, 8, premissa_chapa=p)

    def test_chapa_area_abaixo_minimo_recusa(self):
        p = dict(PREMISSA_ENSAIO, area_minima_no_m2=1.0)
        with self.assertRaises(RecusaNomeada) as c:
            gerar_trelica("fink", 8.0, 2.0, 8, premissa_chapa=p)
        self.assertIn("CHAPA_AREA_ABAIXO_DO_MINIMO_RT", str(c.exception))

    def test_paineis_impar_recusa(self):
        with self.assertRaises(RecusaNomeada):
            gerar_trelica("fink", 8.0, 2.0, 7,
                          premissa_chapa=PREMISSA_ENSAIO)

    def test_lista_corte_reconcilia_repeticoes(self):
        t = fink()
        linhas = lista_corte(t, repeticoes=9)
        self.assertEqual(sum(g["quantidade"] for g in linhas),
                         len(t.barras) * 9)
        self.assertIn("papel", lista_corte_csv(t, 9).splitlines()[0])

    def test_folha_montagem_ausencia_contraventamento(self):
        f = folha_montagem(fink(), espacamento_m=0.6)
        self.assertEqual(f["contraventamento"],
                         "AUSENCIA_DECLARADA_SEM_PREMISSA_RT")
        self.assertTrue(f["pontos_gabarito"])
        self.assertTrue(f["nos_com_chapa"])
        self.assertEqual(f["selo_rt"], "")

    def test_folha_com_premissa_contraventamento(self):
        f = folha_montagem(fink(), premissa_contraventamento={
            "descricao": "ensaio declarado", "fonte": "RT ensaio",
            "data": "2026-12-27"})
        self.assertEqual(f["contraventamento"]["descricao"],
                         "ensaio declarado")

    def test_guid_deterministico(self):
        self.assertEqual(fink().guid, fink().guid)

    def test_apoios_e_cumeeira(self):
        t = fink()
        tipos = [no.tipo for no in t.nos]
        self.assertEqual(tipos.count("apoio"), 2)
        self.assertEqual(tipos.count("cumeeira"), 1)
        cum = [no for no in t.nos if no.tipo == "cumeeira"][0]
        self.assertEqual((cum.x, cum.y), (4.0, 2.0))


if __name__ == "__main__":
    unittest.main()
