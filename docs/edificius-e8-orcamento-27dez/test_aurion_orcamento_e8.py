import copy, json, tempfile, unittest
from decimal import Decimal
from pathlib import Path
from aurion_orcamento_e8 import (ItemE8, curva_abc, exportar, itens_e1_e7,
                                 orcar_e8, prova, validar_bdi_perfil)

class TestE8(unittest.TestCase):
    def test_prova_total_parcial(self):
        r = prova().resumo()
        self.assertEqual(r["linhas"], 29)
        self.assertEqual(r["precificados"], 13)
        self.assertEqual(r["itens_sem_preco_fora_do_total"], 16)
        self.assertEqual(r["total_rs"], "201755.78")
        self.assertIn("não obra única", r["rotulo_total"])
        self.assertEqual(r["bdi"]["origem"], "ausente_declarado")

    def test_por_cenario_reconcilia(self):
        orc = prova(); cen = orc.por_cenario()
        soma = sum(Decimal(v["subtotal_rs"]) for v in cen.values())
        self.assertEqual(soma, orc.subtotal())
        self.assertEqual(cen["kitnets_12x25"]["subtotal_rs"], "19108.22")
        self.assertEqual(cen["lote_72x30"]["subtotal_rs"], "142587.84")

    def test_sinapi_por_estado_todas_linhas(self):
        for l in prova().linhas:
            self.assertEqual((l["uf"], l["regime"], l["data_base"]),
                             ("MG", "sem_desoneracao", "2026-11"))

    def test_uf_divergente_quarentena(self):
        itens = itens_e1_e7()
        itens[1].uf_preco = "SP"
        orc = orcar_e8(itens)
        self.assertEqual(len(orc.quarentena), 1)
        self.assertIn("UF_DIVERGENTE", orc.quarentena[0]["motivo"])

    def test_regime_e_data_divergentes(self):
        for campo, valor, motivo in (("regime_preco", "com_desoneracao", "REGIME_DIVERGENTE"),
                                     ("data_base", "2026-10", "DATA_BASE_DIVERGENTE")):
            itens = itens_e1_e7(); setattr(itens[1], campo, valor)
            orc = orcar_e8(itens)
            self.assertIn(motivo, orc.quarentena[0]["motivo"])

    def test_sem_preco_fora_do_total_com_motivo(self):
        orc = prova()
        sem = [l for l in orc.linhas if not l["subtotal_rs"]]
        self.assertTrue(all(l["ausencia"] for l in sem))
        self.assertTrue(all(l["estado"].startswith("sem_preco") for l in sem))

    def test_sobreposicao_e2_e6_nomeada(self):
        linhas = {l["guid"]: l for l in prova().linhas}
        self.assertIn("SOBREPOSICAO_E6", linhas["e2-piso-drenante"]["ausencia"])
        self.assertIn("SEM_PRECO_MG", linhas["e6-piso-drenante"]["ausencia"])

    def test_bdi_so_declarado(self):
        perfil = {"bdi_pct": "26.24", "declarante": "usuário ensaio",
                  "fonte": "declaração ensaio fictícia", "data": "2026-12-27"}
        orc = prova(perfil_bdi=perfil)
        self.assertEqual(orc.resumo()["bdi"]["origem"], "perfil_declarado")
        esperado = (Decimal("201755.78") * Decimal("1.2624")).quantize(Decimal("0.01"))
        self.assertEqual(orc.total(), esperado)

    def test_bdi_incompleto_recusa(self):
        with self.assertRaises(ValueError):
            validar_bdi_perfil({"bdi_pct": "20"})
        with self.assertRaises(ValueError):
            validar_bdi_perfil({"bdi_pct": "120", "declarante": "x",
                                "fonte": "y", "data": "2026-12-27"})

    def test_preco_nao_positivo_quarentena(self):
        itens = itens_e1_e7(); itens[1].preco_unitario_rs = "0"
        self.assertIn("PRECO_NAO_POSITIVO", orcar_e8(itens).quarentena[0]["motivo"])

    def test_abc_fecha_100(self):
        abc = curva_abc(prova())
        self.assertEqual(abc[-1]["acumulado_pct"], "100.00")
        self.assertEqual(abc[0]["guid"], "e3-alambrado")

    def test_export_auditoria_rt_vazia(self):
        with tempfile.TemporaryDirectory() as td:
            hashes = exportar(prova(), td)
            self.assertIn("auditoria-rt-e8.xlsx", hashes)
            dados = json.loads((Path(td) / "orcamento-e8.json").read_text())
            self.assertTrue(all(l["decisao_rt"] == "" and l["assinatura_rt"] == ""
                                for l in dados["linhas"]))
            self.assertEqual(dados["resumo"]["rt"], "")

    def test_uf_invalida_e_regime_obrigatorio(self):
        with self.assertRaises(ValueError): orcar_e8([], uf_projeto="XX")
        with self.assertRaises(ValueError): orcar_e8([], regime="")

if __name__ == "__main__":
    unittest.main()
