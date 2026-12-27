import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aurion_paginacao import RecusaPaginacao, modelo_golden, paginar
from aurion_paginacao_f4 import fechar_f4, quantitativo_derivado

SPEC_103324 = {"material": "cerâmicos", "tipo_bloco": "furados na vertical",
               "espessura_cm": 14, "preparo": "betoneira",
               "fonte": "especificação declarada de teste",
               "data": "2026-12-27",
               "justificativa": "parede de 14 cm do modelo; ensaio de seleção"}


class TestF4(unittest.TestCase):
    def test_quantitativo_derivado_a_mao(self):
        # À mão: inteiros 1.193×0,08=95,44 m2; meios 70×0,04=2,80 m2;
        # corrente=98,24 m2. Canaleta 11×0,40=4,40 m fora do m2.
        r = fechar_f4()
        parede, verga = r["itens"]
        self.assertEqual(parede["quantidade"], 98.24)
        self.assertEqual(parede["unidade"], "m2")
        self.assertEqual(verga["quantidade"], 4.4)
        self.assertEqual(verga["unidade"], "m")
        self.assertEqual(parede["por_parede_m2"],
                         {"P-FRONTAL": 16.64, "P-LATERAL-D": 30.64,
                          "P-FUNDOS": 20.32, "P-LATERAL-E": 30.64})
        self.assertEqual(round(sum(parede["por_parede_m2"].values()), 4), 98.24)
        self.assertEqual(r["total_blocos"], 1274)
        self.assertEqual(r["quantitativo_por_tipo"],
                         {"canaleta": 11, "inteiro": 1193, "meio": 70})
        self.assertEqual(r["hash_modelo_f1"],
                         "ae46ddf7b98662a36e16dd9868aa3619588161ecaba9c469faa9cbb3f65c1171")

    def test_candidato_nao_escolhido_sem_especificacao(self):
        r = fechar_f4()
        parede = r["itens"][0]
        self.assertIsNone(parede["candidato_selecionado"])
        self.assertEqual(parede["total_candidatos_base_mg"], 33)
        self.assertEqual(parede["candidatos_top5"][0]["codigo"], "101159")
        self.assertIn("10 cm", parede["acao_rt"])  # topo diverge da parede
        self.assertEqual(r["sinapi"]["cobertura_confirmada"], "0/147")
        self.assertFalse(r["sinapi"]["precifica"])
        self.assertIsNone(r["preco"])
        self.assertEqual(r["rt"], "")
        self.assertEqual(r["rt_cobertura"], "0/21")

    def test_selecao_com_especificacao_continua_candidato(self):
        r = fechar_f4(especificacao=dict(SPEC_103324))
        sel = r["itens"][0]["candidato_selecionado"]
        self.assertEqual(sel["codigo"], "103324")  # 14 cm furado vertical
        self.assertEqual(r["itens"][0]["estado"], "candidato")
        self.assertEqual(r["sinapi"]["cobertura_confirmada"], "0/147")
        self.assertIsNone(r["preco"])

    def test_especificacao_incompleta_ou_divergente_recusa(self):
        spec = dict(SPEC_103324); del spec["justificativa"]
        with self.assertRaises(RecusaPaginacao):
            fechar_f4(especificacao=spec)
        spec = dict(SPEC_103324, espessura_cm=10)
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f4(especificacao=spec)
        self.assertIn("14", str(cm.exception))
        spec = dict(SPEC_103324, material="concreto")  # casa com nenhum
        with self.assertRaises(RecusaPaginacao):
            fechar_f4(especificacao=spec)

    def test_canaleta_receita_e_dupla_contagem_recusada(self):
        r = fechar_f4()
        verga = r["itens"][1]
        self.assertEqual(verga["estado"], "receita_a_montar")
        self.assertIsNone(verga["candidato_selecionado"])
        self.assertIn("madeira", verga["acao_rt"])
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f4(incluir_canaleta_no_m2=True)
        self.assertIn("dupla contagem", str(cm.exception))

    def test_uf_mes_e_preco_recusam(self):
        with self.assertRaises(RecusaPaginacao):
            fechar_f4(uf="SP")
        with self.assertRaises(RecusaPaginacao):
            fechar_f4(mes_base="2026-12")
        with self.assertRaises(RecusaPaginacao):
            fechar_f4(especificacao=dict(SPEC_103324, preco=1))

    def test_terreno_fora_da_lei_recusa_citando(self):
        m = modelo_golden(); m["uso"] = "multifamiliar"
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f4(modelo=m)
        self.assertIn("LC 156/2008", str(cm.exception))
        self.assertIn("300", str(cm.exception))
        m = modelo_golden(); m["uso"] = "hotelaria"
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f4(modelo=m)
        self.assertIn("1.000", str(cm.exception))

    def test_quantitativo_divergente_recusa(self):
        pacote = paginar(modelo_golden())
        pacote = copy.deepcopy(pacote)
        pacote["elevacoes"][0]["fiadas"][0]["blocos"].pop()
        with self.assertRaises(RecusaPaginacao):
            quantitativo_derivado(pacote)

    def test_hash_estavel_e_sensivel(self):
        self.assertEqual(fechar_f4()["hash_f4"], fechar_f4()["hash_f4"])
        self.assertNotEqual(
            fechar_f4()["hash_f4"],
            fechar_f4(especificacao=dict(SPEC_103324))["hash_f4"])


if __name__ == "__main__":
    unittest.main()
