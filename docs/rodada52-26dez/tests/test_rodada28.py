#!/usr/bin/env python3
"""Rodada 28: cobertura/telhado no federado um GUID."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import cobertura as cb
import esquadrias as es
import familias
import federado
import piso_teto as pt
from comum import guid

AUS = "ausencia_declarada"


class TestCobertura(unittest.TestCase):
    def setUp(self):
        self.m = cb.modelo_caso_cobertura()
        self.v = cb.vista_cobertura(self.m)
        self.por = {i["nome"]: i for i in self.v["itens"]}

    def test_catalogo_116_com_8_cobertura(self):
        cat = familias.catalogo()
        self.assertEqual(cat["total"], 148)
        self.assertEqual(cat["novas_rodada28"], 8)
        nomes = {f["nome"] for f in cat["familias"]}
        self.assertTrue(cb.ESCOPO <= nomes)
        for f in cat["familias"]:
            if f["nome"] in cb.ESCOPO:
                self.assertEqual(set(f["dados_todos_modulos"]),
                                 set(familias.CAMPOS_TODOS_MODULOS))

    def test_contas_a_mao_telhado(self):
        # ambiente 3,60x2,40 + beiral 0,50: projecao 4,60x3,40
        self.assertEqual(self.v["projecao_m"], [4.60, 3.40])
        self.assertEqual(self.v["area_projecao_m2"], 15.64)
        # corrida 1,70; inclinacao 30%: desnivel 0,51
        self.assertEqual(self.v["desnivel_m"], 0.51)
        # pano sqrt(1,70^2+0,51^2)=1,775; area 2x4,60x1,775=16,33
        self.assertEqual(self.v["pano_inclinado_m"], 1.775)
        self.assertEqual(self.v["area_inclinada_m2"], 16.329)
        self.assertEqual(self.v["angulo_graus"], 16.70)
        # cotas: base 2,80 (nivel cobertura), cumeeira 3,31
        self.assertEqual(self.v["cota_base_m"], 2.80)
        self.assertEqual(self.v["cota_cumeeira_m"], 3.31)
        self.assertTrue(self.v["cabe_no_lote_base"])
        # cumeeira 4,60; calha 2x4,60=9,20; rufo 4x1,775=7,10
        self.assertEqual(self.por["cumeeira-cozinha"]
                         ["parametros"]["comprimento_m"], 4.60)
        self.assertEqual(self.por["calha-cozinha"]
                         ["parametros"]["comprimento_m"], 9.20)
        self.assertEqual(self.por["rufo-cozinha"]
                         ["parametros"]["comprimento_m"], 7.099)
        cond = self.por["condutor-cozinha"]["parametros"]
        self.assertEqual(cond["unidades"], 2)
        self.assertEqual(cond["comprimento_unitario_m"], 2.80)

    def test_um_guid_hospedado_rodadas_anteriores_intactas(self):
        for i in self.v["itens"]:
            self.assertEqual(i["guid"], guid(i["nome"]))
            self.assertEqual(i["hospedeiro_guid"],
                             self.v["parede_guid"])
            self.assertEqual(i["nivel"], "cobertura")
            self.assertIn(i["guid"], self.m.instancias)
        # envelope anterior intacto no mesmo modelo
        ve = es.vista_esquadrias(self.m)
        self.assertEqual(ve["area_parede_liquida_m2"], 6.39)
        vp = pt.vista_piso_teto(self.m)
        por = {i["nome"]: i["parametros"] for i in vp["itens"]}
        self.assertEqual(por["forro-cozinha"]["pe_direito_livre_m"],
                         2.65)

    def test_mover_nivel_propaga_tudo(self):
        antes = {n: guid(n) for n in cb.NOMES}
        r = cb.mover_nivel_cobertura(self.m, "cobertura", 3.00)
        # parede 3,60x3,00; liquida 10,80-3,69=7,11 (rodada 27)
        self.assertEqual(r["esquadrias"]["area_parede_liquida_m2"],
                         7.11)
        # forro: pe-direito 3,00-0,15=2,85 (rodada 26)
        self.assertEqual(r["piso_teto"]["pe_direito_livre_m"], 2.85)
        # telhado sobe junto: base 3,00, cumeeira 3,51, condutor 3,00
        self.assertEqual(r["cobertura"]["cota_base_m"], 3.00)
        self.assertEqual(r["cobertura"]["cota_cumeeira_m"], 3.51)
        cond = self.m.instancias[guid("condutor-cozinha")]
        self.assertEqual(cond["parametros"]
                         ["comprimento_unitario_m"], 3.00)
        # area inclinada nao muda com a cota, GUIDs estaveis
        self.assertEqual(r["cobertura"]["area_inclinada_m2"], 16.329)
        for n, g in antes.items():
            self.assertIn(g, self.m.instancias)

    def test_editar_inclinacao_propaga(self):
        v = cb.editar_telhado(self.m, inclinacao_pct=40.0)
        # desnivel 0,40x1,70=0,68; pano sqrt(1,70^2+0,68^2)=1,831
        self.assertEqual(v["desnivel_m"], 0.68)
        self.assertEqual(v["pano_inclinado_m"], 1.831)
        # area 2x4,60x1,831=16,845; cumeeira 2,80+0,68=3,48
        self.assertEqual(v["area_inclinada_m2"], 16.845)
        self.assertEqual(v["cota_cumeeira_m"], 3.48)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        self.assertEqual(por["rufo-cozinha"]["comprimento_m"], 7.324)
        self.assertEqual(por["calha-cozinha"]["comprimento_m"], 9.20)

    def test_editar_beiral_propaga(self):
        v = cb.editar_telhado(self.m, beiral_m=0.60)
        # projecao 4,80x3,60=17,28; corrida 1,80; desnivel 0,54
        self.assertEqual(v["projecao_m"], [4.80, 3.60])
        self.assertEqual(v["area_projecao_m2"], 17.28)
        self.assertEqual(v["desnivel_m"], 0.54)
        # area inclinada 2x4,80x1,879=18,041
        self.assertEqual(v["area_inclinada_m2"], 18.041)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        self.assertEqual(por["cumeeira-cozinha"]["comprimento_m"],
                         4.80)
        self.assertEqual(por["calha-cozinha"]["comprimento_m"], 9.60)

    def test_editar_ambiente_reflete_na_projecao(self):
        pt.editar_ambiente(self.m, largura_m=4.20)
        v = cb.vista_cobertura(self.m)
        # ambiente 4,20 + beirais: projecao 5,20x3,40
        self.assertEqual(v["projecao_m"], [5.20, 3.40])
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        self.assertEqual(por["cumeeira-cozinha"]["comprimento_m"],
                         5.20)

    def test_recusa_sem_clamp_sem_alterar_modelo(self):
        with self.assertRaises(ValueError):
            cb.editar_telhado(self.m, inclinacao_pct=0)
        with self.assertRaises(ValueError):
            cb.editar_telhado(self.m, beiral_m=-0.10)
        with self.assertRaises(ValueError):
            cb.editar_telhado(self.m, beiral_m=4.00)  # projecao > lote
        v = cb.vista_cobertura(self.m)
        self.assertEqual(v["area_inclinada_m2"], 16.329)
        self.assertEqual(v["projecao_m"], [4.60, 3.40])

    def test_quantitativo_sem_preco_pecas_ausentes(self):
        q = cb.vista_orcamento_cobertura(self.m)
        itens = {i["item"]: i for i in q["quantitativo"]}
        self.assertEqual(itens["telha-ceramica"]["quantidade"],
                         16.329)
        self.assertIn("pecas ausentes",
                      itens["telha-ceramica"]["unidade"])
        self.assertEqual(itens["cumeeira"]["quantidade"], 4.60)
        self.assertEqual(itens["calha"]["quantidade"], 9.20)
        self.assertEqual(itens["condutor-pluvial"]["quantidade"], 2)
        self.assertEqual(itens["rufo"]["quantidade"], 7.099)
        for i in q["quantitativo"]:
            self.assertEqual(i["preco"]["estado"], AUS)
            self.assertIsNone(i["preco"]["preco"])
        self.assertEqual(q["total_parcial"], AUS)
        self.assertEqual(q["total_geral"], AUS)
        self.assertEqual(q["bdi"], AUS)

    def test_ausencias_e_norma_sem_tabela(self):
        for campo in ("material_tipo_definitivo_telha",
                      "rendimento_pecas_m2_fabricante",
                      "inclinacao_minima_fabricante_rt",
                      "estrutura_telhado_dimensionamento",
                      "carga_vento", "manta_impermeabilizacao",
                      "secao_vazao_calha", "diametro_condutor",
                      "material_rufo_fixacao",
                      "desempenho_termico_acustico",
                      "posicao_beiral_recuos_certidao"):
            self.assertEqual(self.v[campo], AUS, campo)
        tel = self.por["telhado-cozinha"]["parametros"]
        self.assertEqual(tel["pecas_telha"], AUS)
        normas = " ".join(self.v["normas_citadas"])
        for n in ("15575", "10844", "6123", "7190"):
            self.assertIn(n, normas)
        self.assertIn("ART/RRT", self.v["selo"])

    def test_escopo_adicionar(self):
        inst = cb.adicionar_cobertura(self.m, "claraboia",
                                      "claraboia-cozinha")
        self.assertEqual(inst["nivel"], "cobertura")
        self.assertEqual(inst["hospedeiro_guid"],
                         self.v["parede_guid"])
        with self.assertRaises(ValueError):
            cb.adicionar_cobertura(self.m, "porta-abrir", "x")

    def test_proxy_x_render_separados(self):
        # leve: telha 100 + cumeeira 50 + calha 40 + condutor 36
        # + rufo 40 = 266; render 40000+6000+3000+4500+4000=57500
        self.assertEqual(self.v["triangulos_modelo_leve"], 266)
        self.assertEqual(self.v["triangulos_render"], 57500)

    def test_matriz_e_regua_lavras(self):
        matriz = cb.matriz_par_a_par_cobertura(self.m)
        self.assertEqual(len(matriz), 6)
        self.assertTrue(all(p["guid_no_modelo"] for p in matriz))
        # 10x20 nao serve multifamiliar; 12x25 cabe na regua,
        # certidao segue ausencia declarada campo RT
        r = federado.lavras_regua("multifamiliar", 10, 20)
        self.assertFalse(r["detalhes"]["cabe_na_regua"])
        r = federado.lavras_regua("multifamiliar", 12, 25)
        self.assertTrue(r["detalhes"]["cabe_na_regua"])
        self.assertEqual(r["estado"], AUS)

    def test_viewport_aba_cobertura(self):
        html = (pathlib.Path(__file__).resolve().parent.parent
                / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="cobertura"', html)
        self.assertIn("Cobertura — telhado", html)
        self.assertIn("16,33 m²", html)
        self.assertIn("3,31 m", html)
        for bastidor in ("Cartografia", "Instagram", "GUID"):
            self.assertNotIn(bastidor, html)


if __name__ == "__main__":
    unittest.main()
