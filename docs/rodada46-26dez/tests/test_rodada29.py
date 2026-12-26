#!/usr/bin/env python3
"""Rodada 29: fundacao/estrutura posicionada no federado um GUID."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import cobertura as cb
import esquadrias as es
import familias
import federado
import fundacao as fd
import piso_teto as pt
from comum import guid

AUS = "ausencia_declarada"


class TestFundacao(unittest.TestCase):
    def setUp(self):
        self.m = fd.modelo_caso_fundacao()
        self.v = fd.vista_fundacao(self.m)
        self.por = {i["nome"]: i for i in self.v["itens"]}

    def test_catalogo_124_com_8_estrutura(self):
        cat = familias.catalogo()
        self.assertEqual(cat["total"], 148)
        self.assertEqual(cat["novas_rodada29"], 8)
        nomes = {f["nome"] for f in cat["familias"]}
        self.assertTrue(fd.ESCOPO <= nomes)
        for f in cat["familias"]:
            if f["nome"] in fd.ESCOPO:
                self.assertEqual(set(f["dados_todos_modulos"]),
                                 set(familias.CAMPOS_TODOS_MODULOS))

    def test_contas_a_mao_fundacao(self):
        # ambiente 3,60x2,40: perimetro do baldrame 12,00 m
        self.assertEqual(self.v["ambiente_m"], [3.60, 2.40])
        self.assertEqual(self.v["perimetro_baldrame_m"], 12.00)
        # 4 sapatas lado 0,80: base unitaria 0,64, total 2,56 m2
        sap = self.por["sapata-cozinha"]["parametros"]
        self.assertEqual(sap["unidades"], 4)
        self.assertEqual(sap["area_base_unitaria_m2"], 0.64)
        self.assertEqual(self.v["area_base_total_m2"], 2.56)
        # volume geometrico bruto: 4x0,64x0,40=1,024 m3
        self.assertEqual(sap["volume_geometrico_bruto_m3"], 1.024)
        # escavacao geometrica bruta: 4x0,64x1,00=2,56 m3
        self.assertEqual(sap["escavacao_geometrica_bruta_m3"], 2.56)
        # fundo 1,00 abaixo do terreo 0,00
        self.assertEqual(self.v["cota_fundo_sapata_m"], -1.00)
        self.assertFalse(sap["sobrepoe_no_menor_lado"])
        # baldrame 12,00x0,20x0,40=0,960 m3 geometrico bruto
        bal = self.por["baldrame-cozinha"]["parametros"]
        self.assertEqual(bal["volume_geometrico_bruto_m3"], 0.96)
        # pilares 4x0,20x0,20x2,80=0,448; altura derivada dos niveis
        pil = self.por["pilar-estrutura-cozinha"]["parametros"]
        self.assertEqual(self.v["altura_pilar_m"], 2.80)
        self.assertEqual(pil["volume_geometrico_bruto_m3"], 0.448)
        self.assertEqual((pil["vao_maior_m"], pil["vao_menor_m"]),
                         (3.60, 2.40))
        # vigas 2x3,60=7,20 m, cota cobertura 2,80
        vig = self.por["viga-estrutura-cozinha"]["parametros"]
        self.assertEqual(vig["comprimento_total_m"], 7.20)
        self.assertEqual(self.v["vao_viga_m"], 3.60)
        self.assertEqual(self.v["cota_viga_m"], 2.80)
        self.assertTrue(self.v["cabe_no_lote_base"])

    def test_um_guid_hospedado_rodadas_anteriores_intactas(self):
        for i in self.v["itens"]:
            self.assertEqual(i["guid"], guid(i["nome"]))
            self.assertEqual(i["hospedeiro_guid"],
                             self.v["parede_guid"])
            self.assertIn(i["guid"], self.m.instancias)
        self.assertEqual(self.por["sapata-cozinha"]["nivel"], "terreo")
        self.assertEqual(self.por["viga-estrutura-cozinha"]["nivel"],
                         "cobertura")
        # envelope anterior intacto no mesmo modelo
        self.assertEqual(es.vista_esquadrias(self.m)
                         ["area_parede_liquida_m2"], 6.39)
        self.assertEqual(cb.vista_cobertura(self.m)
                         ["area_inclinada_m2"], 16.329)
        vp = pt.vista_piso_teto(self.m)
        por = {i["nome"]: i["parametros"] for i in vp["itens"]}
        self.assertEqual(por["forro-cozinha"]["pe_direito_livre_m"],
                         2.65)

    def test_mover_cobertura_propaga_tudo(self):
        antes = {n: guid(n) for n in fd.NOMES}
        r = fd.mover_nivel_fundacao(self.m, "cobertura", 3.00)
        # parede liquida 7,11 (r27); cumeeira 3,51 (r28)
        self.assertEqual(r["esquadrias"]["area_parede_liquida_m2"],
                         7.11)
        self.assertEqual(r["cobertura"]["cota_cumeeira_m"], 3.51)
        # pilar acompanha a parede, viga sobe, fundo nao muda
        self.assertEqual(r["fundacao"]["altura_pilar_m"], 3.00)
        self.assertEqual(r["fundacao"]["cota_viga_m"], 3.00)
        self.assertEqual(r["fundacao"]["cota_fundo_sapata_m"], -1.00)
        pil = self.m.instancias[guid("pilar-estrutura-cozinha")]
        # 4x0,20x0,20x3,00=0,480 m3 geometrico bruto
        self.assertEqual(pil["parametros"]
                         ["volume_geometrico_bruto_m3"], 0.48)
        for n, g in antes.items():
            self.assertIn(g, self.m.instancias)

    def test_mover_terreo_propaga_fundo_e_pilar(self):
        r = fd.mover_nivel_fundacao(self.m, "terreo", 0.20)
        # fundo 0,20-1,00=-0,80; parede/pilar 2,80-0,20=2,60
        self.assertEqual(r["fundacao"]["cota_fundo_sapata_m"], -0.80)
        self.assertEqual(r["fundacao"]["altura_pilar_m"], 2.60)
        self.assertEqual(r["fundacao"]["cota_viga_m"], 2.80)

    def test_editar_sapata_propaga(self):
        v = fd.editar_fundacao(self.m, sapata_lado_m=1.00)
        # base 4x1,00=4,00 m2; escavacao 4x1,00x1,00=4,00 m3
        self.assertEqual(v["area_base_total_m2"], 4.00)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        self.assertEqual(por["sapata-cozinha"]
                         ["escavacao_geometrica_bruta_m3"], 4.00)
        self.assertEqual(por["sapata-cozinha"]
                         ["volume_geometrico_bruto_m3"], 1.60)

    def test_editar_profundidade_propaga_cota(self):
        v = fd.editar_fundacao(self.m, profundidade_m=1.50)
        self.assertEqual(v["cota_fundo_sapata_m"], -1.50)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        # escavacao 4x0,64x1,50=3,84 m3 geometrico bruto
        self.assertEqual(por["sapata-cozinha"]
                         ["escavacao_geometrica_bruta_m3"], 3.84)

    def test_editar_ambiente_reflete_baldrame_e_vao(self):
        pt.editar_ambiente(self.m, largura_m=4.20)
        v = fd.vista_fundacao(self.m)
        # perimetro 2x(4,20+2,40)=13,20; vao da viga 4,20
        self.assertEqual(v["perimetro_baldrame_m"], 13.20)
        self.assertEqual(v["vao_viga_m"], 4.20)
        # e o telhado acompanha o mesmo ambiente (r28)
        self.assertEqual(cb.vista_cobertura(self.m)["projecao_m"],
                         [5.20, 3.40])

    def test_recusa_sem_clamp_sem_alterar_modelo(self):
        with self.assertRaises(ValueError):
            fd.editar_fundacao(self.m, sapata_lado_m=0)
        with self.assertRaises(ValueError):
            fd.editar_fundacao(self.m, profundidade_m=0)
        with self.assertRaises(ValueError):
            # lado 1,40 > metade do menor lado (2,40/2=1,20)
            fd.editar_fundacao(self.m, sapata_lado_m=1.40)
        v = fd.vista_fundacao(self.m)
        self.assertEqual(v["area_base_total_m2"], 2.56)
        self.assertEqual(v["cota_fundo_sapata_m"], -1.00)

    def test_quantitativo_sem_preco(self):
        q = fd.vista_orcamento_fundacao(self.m)
        itens = {i["item"]: i for i in q["quantitativo"]}
        self.assertEqual(itens["sapata-isolada"]["quantidade"], 4)
        self.assertEqual(itens["viga-baldrame"]["quantidade"], 12.00)
        self.assertEqual(itens["pilar-concreto"]["quantidade"], 4)
        self.assertEqual(itens["viga-concreto"]["quantidade"], 7.20)
        self.assertEqual(itens["escavacao-geometrica"]["quantidade"],
                         2.56)
        for i in q["quantitativo"]:
            self.assertEqual(i["preco"]["estado"], AUS)
            self.assertIsNone(i["preco"]["preco"])
        self.assertEqual(q["total_parcial"], AUS)
        self.assertEqual(q["total_geral"], AUS)
        self.assertEqual(q["bdi"], AUS)

    def test_ausencias_e_norma_sem_tabela(self):
        for campo in ("sondagem_solo", "tensao_admissivel",
                      "carga_estrutura", "dimensionamento_armadura",
                      "fck_concreto_aco", "cobrimento",
                      "profundidade_definitiva_lencol",
                      "talude_escoramento_escavacao",
                      "impermeabilizacao_baldrame", "recalque",
                      "posicao_recuos_certidao"):
            self.assertEqual(self.v[campo], AUS, campo)
        normas = " ".join(self.v["normas_citadas"])
        for n in ("6122", "6118", "6120", "8681", "15575"):
            self.assertIn(n, normas)
        self.assertIn("ART/RRT", self.v["selo"])

    def test_escopo_adicionar(self):
        inst = fd.adicionar_fundacao(self.m, "radier", "radier-casa")
        self.assertEqual(inst["nivel"], "terreo")
        self.assertEqual(inst["hospedeiro_guid"],
                         self.v["parede_guid"])
        with self.assertRaises(ValueError):
            fd.adicionar_fundacao(self.m, "porta-abrir", "x")

    def test_proxy_x_render_separados(self):
        # leve: sapata 48 + baldrame 60 + pilar 36 + viga 44 = 188
        # render 6000+8000+5000+6500=25500
        self.assertEqual(self.v["triangulos_modelo_leve"], 188)
        self.assertEqual(self.v["triangulos_render"], 25500)

    def test_matriz_e_regua_lavras(self):
        matriz = fd.matriz_par_a_par_fundacao(self.m)
        self.assertEqual(len(matriz), 6)
        self.assertTrue(all(p["guid_no_modelo"] for p in matriz))
        r = federado.lavras_regua("multifamiliar", 10, 20)
        self.assertFalse(r["detalhes"]["cabe_na_regua"])
        r = federado.lavras_regua("multifamiliar", 12, 25)
        self.assertTrue(r["detalhes"]["cabe_na_regua"])
        self.assertEqual(r["estado"], AUS)

    def test_viewport_aba_fundacao(self):
        html = (pathlib.Path(__file__).resolve().parent.parent
                / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="fundacao"', html)
        self.assertIn("Fundação — estrutura", html)
        self.assertIn("2,56 m²", html)
        self.assertIn("-1,00 m", html)
        for bastidor in ("Cartografia", "Instagram", "GUID"):
            self.assertNotIn(bastidor, html)


if __name__ == "__main__":
    unittest.main()
