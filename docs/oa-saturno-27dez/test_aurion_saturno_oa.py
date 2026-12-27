import unittest
from aurion_saturno_oa import ItemQuantitativo, orcar, curva_abc, prova_kitnets

def item(**kw):
    base = dict(guid="g1", modulo="Vesta", item="Parede", quantidade="10",
                unidade="m2", codigo_sinapi="103324", descricao_sinapi="ALV",
                preco_unitario_rs="96.54", uf_preco="MG",
                regime_preco="sem_desoneracao", data_base="2026-11",
                fonte_preco="SINAPI MG")
    base.update(kw); return ItemQuantitativo(**base)

class TestSaturno(unittest.TestCase):
    def test_prova_reconcilia_lancado(self):
        o = prova_kitnets(); self.assertEqual(str(o.total()), "9484.09")
    def test_uf_divergente_quarentena(self):
        o = prova_kitnets(); self.assertEqual(len(o.quarentena), 1)
        self.assertIn("UF_DIVERGENTE", o.quarentena[0]["motivo"])
    def test_sem_uf_recusa(self):
        o = orcar([item(uf_preco="")], "MG", "sem_desoneracao", "2026-11")
        self.assertEqual(len(o.quarentena), 1)
    def test_regime_divergente(self):
        o = orcar([item(regime_preco="com_desoneracao")], "MG", "sem_desoneracao", "2026-11")
        self.assertIn("REGIME_DIVERGENTE", o.quarentena[0]["motivo"])
    def test_data_base_divergente(self):
        o = orcar([item(data_base="2026-10")], "MG", "sem_desoneracao", "2026-11")
        self.assertIn("DATA_BASE_DIVERGENTE", o.quarentena[0]["motivo"])
    def test_uf_projeto_invalida(self):
        with self.assertRaises(ValueError): orcar([], "XX", "sem_desoneracao", "2026-11")
    def test_regime_obrigatorio(self):
        with self.assertRaises(ValueError): orcar([], "MG", "", "2026-11")
    def test_sem_preco_fora_total(self):
        o = orcar([item(preco_unitario_rs="")], "MG", "sem_desoneracao", "2026-11")
        self.assertEqual(o.resumo()["itens_sem_preco"], 1)
        self.assertEqual(str(o.total()), "0.00")
    def test_preco_nao_positivo_sem_clamp(self):
        o = orcar([item(preco_unitario_rs="0")], "MG", "sem_desoneracao", "2026-11")
        self.assertEqual(len(o.quarentena), 1)
    def test_bdi_so_declarado(self):
        o = orcar([item()], "MG", "sem_desoneracao", "2026-11", "25")
        self.assertEqual(str(o.total()), "1206.75")
    def test_linha_carrega_uf(self):
        o = prova_kitnets()
        self.assertTrue(all(l["uf"] == "MG" for l in o.linhas))
    def test_abc(self):
        abc = curva_abc(prova_kitnets())
        self.assertEqual(abc[0]["classe_abc"], "A")
        self.assertEqual(abc[-1]["acumulado_pct"], "100.00")

if __name__ == "__main__": unittest.main()
