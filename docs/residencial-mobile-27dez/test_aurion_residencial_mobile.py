import copy
import unittest

import aurion_residencial_mobile as m


class ResidencialMobileTest(unittest.TestCase):
    def setUp(self):
        self.r = m.exemplo()

    def test_chief_todos_sistemas_e_manual(self):
        tipos = {x["tipo"] for x in self.r["chief"]["membros"]}
        self.assertTrue({"montante", "barrote", "barrote_forro", "caibro_a",
                         "barrote_deck", "reforco_manual"} <= tipos)
        self.assertEqual(self.r["chief"]["manuais_preservados"], 1)

    def test_chief_rebuild_escopo_preserva_fora_e_manual(self):
        projeto = {"elementos": [
            {"id": "P1", "tipo": "parede", "comprimento_m": 4,
             "altura_m": 2.8},
            {"id": "D1", "tipo": "deck", "comprimento_m": 4,
             "largura_m": 3}]}
        defaults = {"fonte": "ensaio", "data": "2026-12-27",
                    "espacamentos_m": {"parede": .6, "deck": .4},
                    "secoes": {"parede": "x", "deck": "x"},
                    "linhas_bloqueio": 0}
        inicial = m.chief_rebuild(projeto, defaults, overrides=[{
            "acao": "adicionar", "membro": {
                "id": "MANUAL", "elemento": "P1", "tipo": "reforco",
                "comprimento_m": 2.8, "secao": "x", "posicao_m": 2}}])
        projeto2 = copy.deepcopy(projeto)
        projeto2["elementos"][0]["comprimento_m"] = 5
        refeito = m.chief_rebuild(projeto2, defaults,
                                  existentes=inicial["membros"],
                                  escopo=["P1"])
        self.assertIn("MANUAL", {x["id"] for x in refeito["membros"]})
        deck_antes = [x for x in inicial["membros"] if x["elemento"] == "D1"]
        deck_depois = [x for x in refeito["membros"] if x["elemento"] == "D1"]
        self.assertEqual(deck_antes, deck_depois)

    def test_chief_diff_materiais(self):
        antes = self.r["chief"]["materiais"]
        membros = self.r["chief"]["membros"][:-1]
        diff = m.chief_diff(antes, m.chief_materiais(membros))
        self.assertEqual(sum(x["delta_qtd"] for x in diff["mudancas"]), -1)

    def test_chief_sem_fonte_recusa(self):
        with self.assertRaisesRegex(ValueError, "PREMISSA_SEM_FONTE_DATA"):
            m.chief_rebuild({"elementos": []}, {})

    def test_medeek_estimativa_fundacao_quarentena(self):
        est = {(x["modulo"], x["categoria"]): x["quantidade"]
               for x in self.r["medeek"]["estimativa"]}
        self.assertAlmostEqual(est[("fundacao", "concreto")], 9.96)
        self.assertAlmostEqual(est[("fundacao", "armadura_premissa_rt")], 697.2)
        self.assertEqual(est[("fundacao", "ancoragens_premissa_rt")], 21)
        self.assertEqual(len(self.r["medeek"]["quarentena"]), 1)
        self.assertIn("fundacao,concreto,m3,9.96", m.medeek_csv(self.r["medeek"]))

    def test_medeek_operacoes_membro(self):
        membro = {"id": "M1", "comprimento_m": 3.0}
        self.assertEqual(m.medeek_editar_membro(
            membro, {"tipo": "aparar", "corte_m": .5})[0]["comprimento_m"], 2.5)
        self.assertEqual(m.medeek_editar_membro(
            membro, {"tipo": "estender", "acrescimo_m": .5})[0]["comprimento_m"], 3.5)
        self.assertGreater(m.medeek_editar_membro(
            membro, {"tipo": "esquadria", "angulo_graus": 45})[0]["comprimento_face_m"], 3)
        partes = m.medeek_editar_membro(
            membro, {"tipo": "dividir", "pontos_m": [1, 2]})
        self.assertEqual(sum(p["comprimento_m"] for p in partes), 3)

    def test_medeek_divisao_invalida_recusa(self):
        with self.assertRaisesRegex(ValueError, "MEDEEK_DIVISAO_INVALIDA"):
            m.medeek_editar_membro({"id": "M", "comprimento_m": 3},
                                   {"tipo": "dividir", "pontos_m": [3]})

    def test_plan7_areas_camadas_3d(self):
        self.assertEqual(self.r["plan7"]["area_total_m2"], 72)
        self.assertEqual(self.r["plan7"]["paredes_2d"][0]["espessura_m"], .1225)
        self.assertEqual(len(self.r["plan7"]["caixas_3d"]), 5)
        self.assertAlmostEqual(
            self.r["plan7"]["telhado"]["area_inclinada_m2"], 55.425626, places=5)

    def test_plan7_calibracao_e_exportacoes(self):
        cal = m.plan7_calibrar_fundo((0, 0), (300, 400), 10)
        self.assertEqual(cal["metros_por_pixel"], .02)
        self.assertIn("PAREDE", m.plan7_dxf(self.r["plan7"]))
        self.assertEqual(m.plan7_stl(self.r["plan7"]).count("facet normal"), 24)
        self.assertEqual(len(self.r["plan7"]["quarentena"]), 1)

    def test_wood_parede_duas_aguas(self):
        montantes = [x for x in self.r["wood"]["membros"]
                     if x["tipo"] == "montante"]
        self.assertAlmostEqual(max(x["comprimento_m"] for x in montantes), 4.2)
        self.assertEqual(self.r["wood"]["totais"]["area_bruta_m2"], 28)
        self.assertEqual(self.r["wood"]["totais"]["area_liquida_m2"], 26.2)

    def test_wood_chapas_isolamento_termica(self):
        t = self.r["wood"]["totais"]
        self.assertGreater(t["chapas_layout"], 0)
        self.assertAlmostEqual(t["isolamento_volume_m3"], 2.358)
        self.assertGreater(self.r["wood"]["termica"]["u_w_m2k"], 0)
        self.assertEqual(len(self.r["wood"]["condensacao_glaser_premissa"]), 3)

    def test_wood_compra_estoque_reconcilia(self):
        compra = self.r["wood"]["compra_estoque"]
        self.assertAlmostEqual(
            sum(len(b["cortes_m"]) for b in compra["barras"]),
            self.r["wood"]["totais"]["pecas"])
        for barra in compra["barras"]:
            self.assertLessEqual(barra["usado_m"], barra["estoque_m"] + 1e-9)
            self.assertAlmostEqual(barra["sobra_m"],
                                   barra["estoque_m"] - barra["usado_m"], places=5)

    def test_wood_corte_maior_estoque_recusa(self):
        with self.assertRaisesRegex(ValueError, "WOOD_CORTE_MAIOR_QUE_ESTOQUE"):
            m.wood_compra([7], [6], .003)

    def test_wood_dxf_e_limites(self):
        self.assertIn("MONTANTE", m.wood_dxf(self.r["wood"]))
        self.assertIsNone(self.r["wood"]["pacote_offline"]["rt"])
        self.assertEqual(self.r["wood"]["pacote_offline"]["prefeitura"],
                         "NÃO APROVADO")


if __name__ == "__main__":
    unittest.main()
