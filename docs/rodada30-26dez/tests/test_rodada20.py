#!/usr/bin/env python3
"""Testes da rodada 20: casos a mao, faltas de proposito acusadas,
ausencia declarada sem campo do RT/fabricante/fonte, federado de
um GUID com parede ancorada em niveis."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import cozinha
import familias
import topos
from caso import KML_FICTICIO, caso
from comum import SELO
from federado import ModeloFederado, lavras_regua

R = caso()["resultados"]


class T(unittest.TestCase):
    def test_kml_tipos_dados_e_invalido(self):
        k = topos.kml_importar(KML_FICTICIO)
        self.assertEqual(k["valor"], 2)
        tipos = [f["tipo"] for f in k["detalhes"]["feicoes"]]
        self.assertEqual(tipos, ["Polygon", "LineString"])
        self.assertTrue(k["detalhes"]["feicoes"][0]["anel_fechado"])
        self.assertEqual(k["detalhes"]["feicoes"][0]["dados"]["uso"],
                         "unifamiliar ficticio")
        with self.assertRaises(ValueError):
            topos.kml_importar("<kml><Placemark>")
        aberto = KML_FICTICIO.replace(
            "-45.000000,-21.250000,0\n</coordinates>", "</coordinates>")
        ka = topos.kml_importar(aberto)
        self.assertFalse(ka["detalhes"]["feicoes"][0]["anel_fechado"])
        self.assertTrue(ka["detalhes"]["avisos"])
        # area do anel na projecao declarada: perto dos 200 m2 do
        # programa, diferenca nomeada, area legal e do RT
        self.assertAlmostEqual(R["area_lote"]["valor"], 199.279, places=2)

    def test_curvas_secao_declive_a_mao(self):
        self.assertEqual(R["curvas"]["valor"], 3)
        self.assertEqual(R["curvas"]["detalhes"]["niveis_m"], [1.0, 2.0, 3.0])
        self.assertEqual(R["curvas_sem_rt"]["estado"], "ausencia_declarada")
        # secao: sqrt(5^2+10^2)=11,18 e 10; declividades 0,161 e 0,25
        self.assertEqual(R["secao_acesso"]["valor"], 21.18)
        self.assertEqual(R["secao_acesso"]["detalhes"]
                         ["trecho_mais_ingreme"]["declividade"], 0.25)
        # declividade 4/20 = 20% = 11,31 graus
        self.assertEqual(R["declividade_lote"]["detalhes"]["porcentagem"], 20.0)
        self.assertEqual(R["declividade_lote"]["detalhes"]["graus"], 11.31)

    def test_talude_estrada_escada_plato_a_mao(self):
        # bancadas: teto(4/1,5)=3; projecao 4x1,5 + 2 bermas x0,6 = 7,2
        self.assertEqual(R["talude_bancadas"]["valor"], 3)
        self.assertEqual(R["talude_bancadas"]["detalhes"]
                         ["projecao_horizontal_m"], 7.2)
        # talude estreito 4/4=1,0 H:V abaixo do minimo ficticio 1,5
        self.assertEqual(R["talude_estreito_falta"]["estado"],
                         "abaixo_do_minimo_rt")
        # estrada: (18+10)x3=84 m2; trecho 2 a 25% acima dos 15%
        self.assertEqual(R["estrada"]["valor"], 84.0)
        self.assertEqual(R["estrada"]["detalhes"]["trechos_acima_do_limite"],
                         [1])
        # escada: teto(4/0,17)=24 degraus, 2 lances, 1 patamar,
        # 24x0,28+1,2=7,92 m; 2e+p=0,6133
        e = R["escada_declive"]
        self.assertEqual((e["valor"], e["detalhes"]["lances"],
                          e["detalhes"]["patamares"]), (24, 2, 1))
        self.assertEqual(e["detalhes"]["comprimento_horizontal_m"], 7.92)
        self.assertEqual(e["detalhes"]["conforto_2e_mais_p_m"], 0.6133)
        # plato: grade 4/2/0 celula 5 plato 2: corte 50, aterro 50
        self.assertEqual(R["plato"]["valor"], 50.0)
        self.assertEqual(R["plato"]["detalhes"]["aterro_m3"], 50.0)
        self.assertEqual(R["plato"]["detalhes"]["saldo_m3"], 0.0)

    def test_drenagem_muro_fotogrametria_ausencias(self):
        self.assertEqual(R["valeta_sem_fonte"]["estado"],
                         "ausencia_declarada")
        # Q = 0,8 x 100 x 200 / 3600 = 4,444 L/s
        self.assertEqual(R["valeta_caso"]["valor"], 4.444)
        # muro 10x1,5=15 m2; volume 15x0,2=3 m3; preco ausente
        self.assertEqual(R["muro_arrimo"]["detalhes"]["volume_m3"], 3.0)
        self.assertIn("ausencia", R["muro_arrimo"]["detalhes"]["preco"])
        self.assertEqual(R["muro_sem_espessura"]["estado"],
                         "ausencia_declarada")
        self.assertEqual(R["fotogrametria_sem_captura"]["estado"],
                         "ausencia_declarada")
        self.assertIn("earth.google.com",
                      R["link_google_earth"]["valor"])
        svg = topos.vista_aerea_svg([(0, 0), (10, 0), (10, 20), (0, 20)])
        self.assertIn("OpenStreetMap contributors (ODbL)", svg)
        self.assertIn("sem imagem embutida", svg)

    def test_lavras_regua(self):
        # 10x20 unifamiliar cabe na regua, certidao ausente declarada
        self.assertTrue(R["lavras_unifamiliar"]["detalhes"]["cabe_na_regua"])
        self.assertEqual(R["lavras_unifamiliar"]["estado"],
                         "ausencia_declarada")
        # multifamiliar no 10x20 nao cabe: pede 300 m2/12 m
        m = R["lavras_multifamiliar_no_10x20"]
        self.assertEqual(m["estado"], "abaixo_do_minimo_rt")
        self.assertEqual(m["detalhes"]["minimo_area_m2"], 300)
        ok = lavras_regua("multifamiliar", 12, 25,
                          certidao_rt="ficticia do caso")
        self.assertEqual(ok["estado"], "dentro_do_limite_rt")

    def test_cozinha_layout_faixa_triangulo(self):
        lay = R["cozinha_layout_l"]
        self.assertEqual(lay["detalhes"]["paredes"][0]["sobra_mm"], 200)
        self.assertEqual(lay["detalhes"]["paredes"][1]["sobra_mm"], -200)
        self.assertEqual(lay["detalhes"]["paredes_que_nao_cabem"], [2])
        self.assertEqual(R["cozinha_fora_da_faixa"]["estado"],
                         "fora_da_faixa_declarada")
        # lados 1,8 + 2,012 + 3,245 = 7,057 m
        self.assertEqual(R["triangulo"]["detalhes"]["lados_m"],
                         [1.8, 2.012, 3.245])
        self.assertEqual(R["triangulo"]["valor"], 7.057)
        u = cozinha.layout_paredes(
            [(3000, [("balcao_pia", 1200)]), (2400, [("balcao_canto_l", 900)]),
             (3000, [("balcao_portas", 800)])], layout="U")
        self.assertEqual(u["estado"], "dentro_do_limite_rt")

    def test_cozinha_acabamento_ferragem_eletro(self):
        a = R["acabamento_madeira_sem_fonte"]
        self.assertIsNone(a["especie"])
        self.assertIn("fonte da especie de madeira", a["ausencia_declarada"])
        self.assertEqual(a["preco"]["estado"], "ausencia_declarada")
        com_fonte = cozinha.acabamento_ficha(
            "madeira_macica", especie="especie do caso",
            especie_fonte="fonte ficticia do caso", preco=100,
            preco_fonte="fonte ficticia", preco_data="2026-12-25")
        self.assertEqual(com_fonte["ausencia_declarada"], [])
        self.assertEqual(com_fonte["preco"]["preco"], 100)
        # ferragens a mao: dobradicas 4+4+4=12, corredicas 3,
        # puxadores 4+3+4+2=13, total 28
        f = R["ferragens"]["detalhes"]
        self.assertEqual((f["dobradicas"], f["pares_corredica"],
                          f["puxadores"]), (12, 3, 13))
        self.assertEqual(R["ferragens"]["valor"], 28)
        self.assertEqual(R["eletro_sem_fabricante"]["estado"],
                         "ausencia_declarada")
        # nicho: 700 + 2x25 = 750 mm, sobra 50
        self.assertEqual(R["eletro_caso"]["valor"], 750)
        self.assertEqual(R["eletro_caso"]["detalhes"]["sobra_mm"], 50)

    def test_plano_corte_e_fita(self):
        pc = R["plano_corte_modelo"]
        self.assertEqual(pc["valor"], 2)
        grupo = pc["detalhes"]["por_material"]["caixaria 18mm"]
        self.assertEqual(grupo["pecas"], 24)
        self.assertGreater(grupo["aproveitamento_pct"], 80)
        self.assertEqual(pc["detalhes"]["pecas_fora_da_chapa"], [])
        # peca maior que a chapa sai nomeada, nunca some
        fora = cozinha.plano_corte(
            [{"nome": "painel-gigante", "quantidade": 1, "largura_mm": 3000,
              "altura_mm": 2000, "material": "caixaria", "espessura_mm": 18}])
        self.assertEqual(len(fora["detalhes"]["pecas_fora_da_chapa"]), 1)
        # materiais separados nao dividem chapa
        dois = cozinha.plano_corte([
            {"nome": "a", "quantidade": 1, "largura_mm": 600,
             "altura_mm": 720, "material": "caixaria", "espessura_mm": 18},
            {"nome": "b", "quantidade": 1, "largura_mm": 600,
             "altura_mm": 720, "material": "frente", "espessura_mm": 18}])
        self.assertEqual(dois["valor"], 2)
        self.assertGreater(R["fita_borda"]["valor"], 0)

    def test_federado_um_guid_parede_niveis(self):
        antes, depois = R["parede_antes"], R["parede_depois_nivel"]
        self.assertEqual(antes["guid"], depois["guid"])
        # 3,6 x 2,8 = 10,08; nivel sobe para 3,0: 3,6x3,0=10,8
        self.assertEqual(antes["area_m2"], 10.08)
        self.assertEqual(depois["altura_m"], 3.0)
        self.assertEqual(depois["area_m2"], 10.8)
        # editar largura mantem GUID e muda a chapa
        self.assertEqual(R["modulo_antes"]["guid"],
                         R["modulo_depois"]["guid"])
        self.assertLess(R["modulo_depois"]["area_chapa_m2"],
                        R["modulo_antes"]["area_chapa_m2"])
        m = ModeloFederado("outro caso ficticio")
        m.definir_nivel("terreo", 0)
        with self.assertRaises(ValueError):
            m.parede_ancorada("p", 3, "terreo", "cobertura")

    def test_biblioteca_ampliada_e_cena(self):
        cat = familias.catalogo()
        self.assertEqual(cat["total"], 132)  # 84 ate r24 + 8 parede r25 + 8 piso/teto r26 + 8 esquadrias r27 + 8 cobertura r28
        self.assertEqual(cat["novas_rodada20"], 28)
        for fam in cat["familias"]:
            self.assertEqual(set(fam["dados_todos_modulos"]),
                             set(familias.CAMPOS_TODOS_MODULOS))
            self.assertEqual(fam["preco"]["estado"], "ausencia_declarada")
            self.assertLess(fam["triangulos_modelo_leve"],
                            fam["triangulos_render"])
        # cena do caso: 1900 triangulos leves contra 152000 no render
        self.assertEqual(R["cena"]["valor"], 1900)
        self.assertEqual(R["cena"]["detalhes"]["triangulos_render"], 152000)
        self.assertEqual(R["cena"]["detalhes"]["reducao_pct"], 98.75)
        inst = familias.instanciar("muro-arrimo", "muro-teste")
        self.assertIn("vulcano_peso_kg", inst["campos_ausentes"])
        self.assertNotIn("saturno_quantidade", inst["campos_ausentes"])
        self.assertEqual(R["terceiro_sem_licenca"]["estado"],
                         "ausencia_declarada")

    def test_todas_funcoes_com_selo_e_norma(self):
        funcoes = (topos.FUNCOES_TOPOS + cozinha.FUNCOES_COZINHA
                   + familias.FUNCOES_FAMILIAS)
        self.assertEqual(len(funcoes), 14 + 9 + 2)
        for chave, valor in R.items():
            if isinstance(valor, dict) and "funcao" in valor:
                self.assertEqual(valor["selo"], SELO, chave)
                self.assertTrue(valor["norma"], chave)
                self.assertTrue(valor["premissas"], chave)


if __name__ == "__main__":
    unittest.main(verbosity=2)
