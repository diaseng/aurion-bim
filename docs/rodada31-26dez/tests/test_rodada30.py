#!/usr/bin/env python3
"""Rodada 30: laje/forro estrutural posicionada no federado um GUID."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import cobertura as cb
import esquadrias as es
import familias
import federado
import fundacao as fd
import laje as lj
import piso_teto as pt
from comum import guid

AUS = "ausencia_declarada"


class TestLaje(unittest.TestCase):
    def setUp(self):
        self.m = lj.modelo_caso_laje()
        self.v = lj.vista_laje(self.m)
        self.por = {i["nome"]: i for i in self.v["itens"]}

    def test_catalogo_132_com_8_laje(self):
        cat = familias.catalogo()
        self.assertEqual(cat["total"], 140)
        self.assertEqual(cat["novas_rodada30"], 8)
        nomes = {f["nome"] for f in cat["familias"]}
        self.assertTrue(lj.ESCOPO <= nomes)
        for f in cat["familias"]:
            if f["nome"] in lj.ESCOPO:
                self.assertEqual(set(f["dados_todos_modulos"]),
                                 set(familias.CAMPOS_TODOS_MODULOS))

    def test_contas_a_mao_laje(self):
        # ambiente 3,60x2,40: area 8,64 m2, perimetro apoio 12,00 m
        self.assertEqual(self.v["ambiente_m"], [3.60, 2.40])
        self.assertEqual(self.v["area_laje_m2"], 8.64)
        la = self.por["laje-cozinha"]["parametros"]
        self.assertEqual(la["perimetro_apoio_m"], 12.00)
        self.assertEqual((la["vao_maior_m"], la["vao_menor_m"]),
                         (3.60, 2.40))
        # volume geometrico bruto 8,64x0,12=1,037 m3
        self.assertEqual(la["volume_geometrico_bruto_m3"], 1.037)
        # topo no nivel cobertura 2,80; fundo 2,80-0,12=2,68
        self.assertEqual(self.v["cota_topo_laje_m"], 2.80)
        self.assertEqual(self.v["cota_fundo_laje_m"], 2.68)
        # face do forro 2,80-0,15=2,65; folga 2,68-2,65=0,03
        self.assertEqual(la["cota_face_forro_m"], 2.65)
        self.assertEqual(self.v["folga_laje_forro_m"], 0.03)
        self.assertFalse(la["conflita_com_forro"])
        self.assertTrue(self.v["cabe_no_lote_base"])

    def test_contas_a_mao_vigotas_e_escoramento(self):
        # vigotas: 3,60/0,40=9 faixas de 2,40 m = 21,60 m
        vig = self.por["vigotas-cozinha"]["parametros"]
        self.assertEqual(self.v["vigotas_unidades"], 9)
        self.assertEqual(vig["comprimento_unitario_m"], 2.40)
        self.assertEqual(self.v["vigotas_comprimento_total_m"],
                         21.60)
        self.assertEqual(vig["espacamento_derivado_m"], 0.40)
        # escoras malha 1,20: (3+1)x(2+1)=12, altura dos niveis
        esc = self.por["escoramento-cozinha"]["parametros"]
        self.assertEqual(self.v["escoras_unidades"], 12)
        self.assertEqual(esc["altura_derivada_m"], 2.80)

    def test_um_guid_hospedado_rodadas_anteriores_intactas(self):
        for i in self.v["itens"]:
            self.assertEqual(i["guid"], guid(i["nome"]))
            self.assertEqual(i["hospedeiro_guid"],
                             self.v["parede_guid"])
            self.assertIn(i["guid"], self.m.instancias)
        self.assertEqual(self.por["laje-cozinha"]["nivel"],
                         "cobertura")
        self.assertEqual(self.por["escoramento-cozinha"]["nivel"],
                         "terreo")
        # envelope anterior intacto no mesmo modelo
        self.assertEqual(fd.vista_fundacao(self.m)
                         ["area_base_total_m2"], 2.56)
        self.assertEqual(es.vista_esquadrias(self.m)
                         ["area_parede_liquida_m2"], 6.39)
        self.assertEqual(cb.vista_cobertura(self.m)
                         ["area_inclinada_m2"], 16.329)
        vp = pt.vista_piso_teto(self.m)
        por = {i["nome"]: i["parametros"] for i in vp["itens"]}
        self.assertEqual(por["forro-cozinha"]["pe_direito_livre_m"],
                         2.65)

    def test_mover_cobertura_propaga_tudo(self):
        antes = {n: guid(n) for n in lj.NOMES}
        r = lj.mover_nivel_laje(self.m, "cobertura", 3.00)
        # parede liquida 7,11 (r27); cumeeira 3,51 (r28)
        self.assertEqual(r["esquadrias"]["area_parede_liquida_m2"],
                         7.11)
        self.assertEqual(r["cobertura"]["cota_cumeeira_m"], 3.51)
        # pilar/viga sobem (r29); laje acompanha o nivel
        self.assertEqual(r["fundacao"]["altura_pilar_m"], 3.00)
        self.assertEqual(r["laje"]["cota_topo_laje_m"], 3.00)
        self.assertEqual(r["laje"]["cota_fundo_laje_m"], 2.88)
        # folga para o forro nao muda: os dois sobem juntos
        self.assertEqual(r["laje"]["folga_laje_forro_m"], 0.03)
        esc = self.m.instancias[guid("escoramento-cozinha")]
        self.assertEqual(esc["parametros"]["altura_derivada_m"],
                         3.00)
        for n, g in antes.items():
            self.assertIn(g, self.m.instancias)

    def test_mover_terreo_laje_intacta(self):
        r = lj.mover_nivel_laje(self.m, "terreo", 0.20)
        # fundo da sapata -0,80 (r29); topo da laje segue cobertura
        self.assertEqual(r["fundacao"]["cota_fundo_sapata_m"], -0.80)
        self.assertEqual(r["laje"]["cota_topo_laje_m"], 2.80)
        self.assertEqual(r["laje"]["cota_fundo_laje_m"], 2.68)
        self.assertEqual(r["laje"]["folga_laje_forro_m"], 0.03)

    def test_editar_espessura_propaga(self):
        v = lj.editar_laje(self.m, espessura_m=0.10)
        # fundo 2,80-0,10=2,70; folga 2,70-2,65=0,05
        self.assertEqual(v["cota_fundo_laje_m"], 2.70)
        self.assertEqual(v["folga_laje_forro_m"], 0.05)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        # volume geometrico bruto 8,64x0,10=0,864 m3
        self.assertEqual(por["laje-cozinha"]
                         ["volume_geometrico_bruto_m3"], 0.864)

    def test_editar_espacamento_propaga_vigotas(self):
        v = lj.editar_laje(self.m, espacamento_m=0.45)
        # 3,60/0,45=8 vigotas de 2,40 m = 19,20 m
        self.assertEqual(v["vigotas_unidades"], 8)
        self.assertEqual(v["vigotas_comprimento_total_m"], 19.20)
        # 0,50: ceil(7,2)=8 faixas, derivado 3,60/8=0,45 declarado
        v = lj.editar_laje(self.m, espacamento_m=0.50)
        self.assertEqual(v["vigotas_unidades"], 8)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        self.assertEqual(por["vigotas-cozinha"]
                         ["espacamento_derivado_m"], 0.45)

    def test_editar_ambiente_reflete_area_e_vigotas(self):
        pt.editar_ambiente(self.m, largura_m=4.20)
        v = lj.vista_laje(self.m)
        # area 4,20x2,40=10,08; perimetro 2x(4,20+2,40)=13,20
        self.assertEqual(v["area_laje_m2"], 10.08)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        self.assertEqual(por["laje-cozinha"]["perimetro_apoio_m"],
                         13.20)
        # vigotas ceil(4,20/0,40)=11 de 2,40 = 26,40 m
        self.assertEqual(v["vigotas_unidades"], 11)
        self.assertEqual(v["vigotas_comprimento_total_m"], 26.40)
        # escoras (ceil(4,20/1,20)+1)x3 = 5x3 = 15
        self.assertEqual(v["escoras_unidades"], 15)
        # baldrame acompanha o mesmo ambiente (r29)
        self.assertEqual(fd.vista_fundacao(self.m)
                         ["perimetro_baldrame_m"], 13.20)

    def test_recusa_sem_clamp_sem_alterar_modelo(self):
        with self.assertRaises(ValueError):
            lj.editar_laje(self.m, espessura_m=0)
        with self.assertRaises(ValueError):
            lj.editar_laje(self.m, espacamento_m=0)
        with self.assertRaises(ValueError):
            # 0,16 > rebaixo do forro 0,15: conflito, sem clamp
            lj.editar_laje(self.m, espessura_m=0.16)
        with self.assertRaises(ValueError):
            # espacamento maior que o maior lado (3,60)
            lj.editar_laje(self.m, espacamento_m=4.00)
        v = lj.vista_laje(self.m)
        self.assertEqual(v["cota_fundo_laje_m"], 2.68)
        self.assertEqual(v["vigotas_unidades"], 9)

    def test_quantitativo_sem_preco(self):
        q = lj.vista_orcamento_laje(self.m)
        itens = {i["item"]: i for i in q["quantitativo"]}
        self.assertEqual(itens["laje-trelicada"]["quantidade"], 8.64)
        self.assertEqual(itens["vigota-pre-fabricada"]
                         ["quantidade"], 9)
        self.assertEqual(itens["escoramento-laje"]["quantidade"], 12)
        self.assertEqual(itens["volume-geometrico-laje"]
                         ["quantidade"], 1.037)
        for i in q["quantitativo"]:
            self.assertEqual(i["preco"]["estado"], AUS)
            self.assertIsNone(i["preco"]["preco"])
        self.assertEqual(q["total_parcial"], AUS)
        self.assertEqual(q["total_geral"], AUS)
        self.assertEqual(q["bdi"], AUS)

    def test_ausencias_e_norma_sem_tabela(self):
        for campo in ("carga_uso", "dimensionamento_armadura",
                      "fck_concreto_aco", "flecha_contraflecha",
                      "apoio_engaste", "capa_enchimento_material",
                      "escoramento_seguranca_desforma",
                      "impermeabilizacao",
                      "posicao_recuos_certidao"):
            self.assertEqual(self.v[campo], AUS, campo)
        normas = " ".join(self.v["normas_citadas"])
        for n in ("6118", "14859", "15696", "6120", "8681",
                  "15575"):
            self.assertIn(n, normas)
        self.assertIn("ART/RRT", self.v["selo"])

    def test_escopo_adicionar(self):
        inst = lj.adicionar_laje(self.m, "laje-alveolar",
                                 "laje-alveolar-casa")
        self.assertEqual(inst["nivel"], "cobertura")
        self.assertEqual(inst["hospedeiro_guid"],
                         self.v["parede_guid"])
        with self.assertRaises(ValueError):
            lj.adicionar_laje(self.m, "porta-abrir", "x")

    def test_proxy_x_render_separados(self):
        # leve: trelicada 90 + vigota 36 + escoramento 80 = 206
        # render 14000+4500+10000=28500
        self.assertEqual(self.v["triangulos_modelo_leve"], 206)
        self.assertEqual(self.v["triangulos_render"], 28500)

    def test_matriz_e_regua_lavras(self):
        matriz = lj.matriz_par_a_par_laje(self.m)
        self.assertEqual(len(matriz), 6)
        self.assertTrue(all(p["guid_no_modelo"] for p in matriz))
        r = federado.lavras_regua("multifamiliar", 10, 20)
        self.assertFalse(r["detalhes"]["cabe_na_regua"])
        r = federado.lavras_regua("multifamiliar", 12, 25)
        self.assertTrue(r["detalhes"]["cabe_na_regua"])
        self.assertEqual(r["estado"], AUS)

    def test_viewport_aba_laje(self):
        html = (pathlib.Path(__file__).resolve().parent.parent
                / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="laje"', html)
        self.assertIn("Laje — estrutura", html)
        self.assertIn("8,64 m²", html)
        self.assertIn("2,68 m", html)
        for bastidor in ("Cartografia", "Instagram", "GUID"):
            self.assertNotIn(bastidor, html)


if __name__ == "__main__":
    unittest.main()
