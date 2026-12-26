#!/usr/bin/env python3
"""Rodada 31: escada interna posicionada no federado um GUID."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import escada as esc
import familias
import federado
import laje as lj
from comum import guid

AUS = "ausencia_declarada"


class TestEscada(unittest.TestCase):
    def setUp(self):
        self.m = esc.modelo_caso_escada()
        self.v = esc.vista_escada(self.m)
        self.por = {i["nome"]: i for i in self.v["itens"]}

    def test_catalogo_140_com_8_escada(self):
        cat = familias.catalogo()
        self.assertEqual(cat["total"], 148)
        self.assertEqual(cat["novas_rodada31"], 8)
        nomes = {f["nome"] for f in cat["familias"]}
        self.assertTrue(esc.ESCOPO <= nomes)
        for f in cat["familias"]:
            if f["nome"] in esc.ESCOPO:
                self.assertEqual(set(f["dados_todos_modulos"]),
                                 set(familias.CAMPOS_TODOS_MODULOS))

    def test_contas_a_mao_escada(self):
        # desnivel 2,80; espelho alvo 0,175 -> 16 espelhos, 15 degraus
        self.assertEqual(self.v["desnivel_m"], 2.80)
        self.assertEqual(self.v["n_espelhos"], 16)
        self.assertEqual(self.v["degraus"], 15)
        self.assertEqual(self.v["espelho_derivado_m"], 0.175)
        # projecao 15x0,28=4,20 m; area 4,20x0,90=3,78 m2
        self.assertEqual(self.v["projecao_horizontal_m"], 4.20)
        self.assertEqual(self.v["area_projecao_m2"], 3.78)
        # 2e+p = 2x0,175+0,28 = 0,63 (aritmetica, nao conformidade)
        self.assertEqual(self.v["relacao_2e_mais_p_m"], 0.63)
        # atan(0,175/0,28) = 32,0 graus
        self.assertEqual(self.v["inclinacao_graus"], 32.0)
        self.assertTrue(self.v["cabe_no_lote_base"])

    def test_contas_a_mao_corrimao_guarda(self):
        # inclinado hipot(4,20; 2,80) = 5,048 m, 1 lado declarado
        for nome in ("corrimao-escada-casa",
                     "guarda-corpo-escada-casa"):
            par = self.por[nome]["parametros"]
            self.assertEqual(par["comprimento_derivado_m"], 5.048)
            self.assertEqual(par["lados_declarados"], 1)
        deg = self.por["degraus-escada"]["parametros"]
        self.assertEqual(deg["unidades"], 15)

    def test_um_guid_hospedado_rodadas_anteriores_intactas(self):
        for i in self.v["itens"]:
            self.assertEqual(i["guid"], guid(i["nome"]))
            self.assertEqual(i["hospedeiro_guid"],
                             self.v["parede_guid"])
            self.assertIn(i["guid"], self.m.instancias)
        self.assertEqual(self.por["escada-interna-casa"]["nivel"],
                         "terreo")
        self.assertEqual(
            self.por["guarda-corpo-escada-casa"]["nivel"],
            "cobertura")
        # laje da rodada 30 intacta no mesmo modelo
        vl = lj.vista_laje(self.m)
        self.assertEqual(vl["area_laje_m2"], 8.64)
        self.assertEqual(vl["cota_fundo_laje_m"], 2.68)
        self.assertEqual(vl["folga_laje_forro_m"], 0.03)

    def test_mover_cobertura_propaga_tudo(self):
        antes = {n: guid(n) for n in esc.NOMES}
        r = esc.mover_nivel_escada(self.m, "cobertura", 3.00)
        # laje sobe junto (r30); desnivel 3,00 -> 18 espelhos
        self.assertEqual(r["laje"]["cota_topo_laje_m"], 3.00)
        self.assertEqual(r["escada"]["desnivel_m"], 3.00)
        self.assertEqual(r["escada"]["n_espelhos"], 18)
        self.assertEqual(r["escada"]["degraus"], 17)
        # espelho derivado 3,00/18=0,1667; projecao 17x0,28=4,76
        self.assertEqual(r["escada"]["espelho_derivado_m"], 0.1667)
        self.assertEqual(r["escada"]["projecao_horizontal_m"], 4.76)
        self.assertEqual(r["escada"]["area_projecao_m2"], 4.284)
        for n, g in antes.items():
            self.assertIn(g, self.m.instancias)

    def test_mover_terreo_propaga_desnivel(self):
        r = esc.mover_nivel_escada(self.m, "terreo", 0.20)
        # desnivel 2,80-0,20=2,60 -> 15 espelhos, 14 degraus
        self.assertEqual(r["escada"]["desnivel_m"], 2.60)
        self.assertEqual(r["escada"]["n_espelhos"], 15)
        self.assertEqual(r["escada"]["degraus"], 14)
        # projecao 14x0,28=3,92; topo da laje segue cobertura
        self.assertEqual(r["escada"]["projecao_horizontal_m"], 3.92)
        self.assertEqual(r["laje"]["cota_topo_laje_m"], 2.80)

    def test_editar_pisada_propaga(self):
        v = esc.editar_escada(self.m, pisada_m=0.25)
        # projecao 15x0,25=3,75; area 3,75x0,90=3,375; 2e+p=0,60
        self.assertEqual(v["projecao_horizontal_m"], 3.75)
        self.assertEqual(v["area_projecao_m2"], 3.375)
        self.assertEqual(v["relacao_2e_mais_p_m"], 0.60)
        self.assertEqual(v["degraus"], 15)

    def test_editar_espelho_alvo_e_largura_propaga(self):
        v = esc.editar_escada(self.m, espelho_alvo_m=0.20)
        # 2,80/0,20=14 espelhos, 13 degraus, projecao 13x0,28=3,64
        self.assertEqual(v["n_espelhos"], 14)
        self.assertEqual(v["degraus"], 13)
        self.assertEqual(v["projecao_horizontal_m"], 3.64)
        v = esc.editar_escada(self.m, largura_m=1.00)
        # area 3,64x1,00=3,64 m2
        self.assertEqual(v["area_projecao_m2"], 3.64)

    def test_recusa_sem_clamp_sem_alterar_modelo(self):
        with self.assertRaises(ValueError):
            esc.editar_escada(self.m, pisada_m=0)
        with self.assertRaises(ValueError):
            esc.editar_escada(self.m, largura_m=0)
        with self.assertRaises(ValueError):
            esc.editar_escada(self.m, espelho_alvo_m=0)
        with self.assertRaises(ValueError):
            # projecao 15x1,50=22,50 > fundo do lote-base 20 m
            esc.editar_escada(self.m, pisada_m=1.50)
        with self.assertRaises(ValueError):
            # largura maior que a frente do lote-base (10 m)
            esc.editar_escada(self.m, largura_m=10.50)
        with self.assertRaises(ValueError):
            # espelho alvo maior que o desnivel nao forma lance
            esc.editar_escada(self.m, espelho_alvo_m=3.00)
        v = esc.vista_escada(self.m)
        self.assertEqual(v["degraus"], 15)
        self.assertEqual(v["projecao_horizontal_m"], 4.20)

    def test_quantitativo_sem_preco(self):
        q = esc.vista_orcamento_escada(self.m)
        itens = {i["item"]: i for i in q["quantitativo"]}
        self.assertEqual(itens["degrau-escada"]["quantidade"], 15)
        self.assertEqual(itens["escada-interna-reta"]
                         ["quantidade"], 3.78)
        self.assertEqual(itens["corrimao-escada"]["quantidade"],
                         5.048)
        self.assertEqual(itens["guarda-corpo-escada"]
                         ["quantidade"], 5.048)
        for i in q["quantitativo"]:
            self.assertEqual(i["preco"]["estado"], AUS)
            self.assertIsNone(i["preco"]["preco"])
        self.assertEqual(q["total_parcial"], AUS)
        self.assertEqual(q["total_geral"], AUS)
        self.assertEqual(q["bdi"], AUS)

    def test_ausencias_e_norma_sem_tabela(self):
        for campo in ("conformidade_espelho_pisada_largura",
                      "corrimao_guarda_altura_resistencia",
                      "carga_dimensionamento_estrutura",
                      "material_lance", "abertura_laje_pe_direito",
                      "rota_fuga_incendio", "acessibilidade",
                      "posicao_recuos_certidao"):
            self.assertEqual(self.v[campo], AUS, campo)
        normas = " ".join(self.v["normas_citadas"])
        for n in ("9050", "9077", "15575", "6120", "6118"):
            self.assertIn(n, normas)
        self.assertIn("ART/RRT", self.v["selo"])

    def test_escopo_adicionar(self):
        inst = esc.adicionar_escada(self.m, "escada-interna-l",
                                    "escada-l-casa")
        self.assertEqual(inst["nivel"], "terreo")
        self.assertEqual(inst["hospedeiro_guid"],
                         self.v["parede_guid"])
        with self.assertRaises(ValueError):
            esc.adicionar_escada(self.m, "porta-abrir", "x")

    def test_proxy_x_render_separados(self):
        # leve: reta 240 + degrau 36 + corrimao 90 + guarda 110
        # render 12000+3000+7000+8000=30000
        self.assertEqual(self.v["triangulos_modelo_leve"], 476)
        self.assertEqual(self.v["triangulos_render"], 30000)

    def test_matriz_e_regua_lavras(self):
        matriz = esc.matriz_par_a_par_escada(self.m)
        self.assertEqual(len(matriz), 6)
        self.assertTrue(all(p["guid_no_modelo"] for p in matriz))
        r = federado.lavras_regua("multifamiliar", 10, 20)
        self.assertFalse(r["detalhes"]["cabe_na_regua"])
        r = federado.lavras_regua("multifamiliar", 12, 25)
        self.assertTrue(r["detalhes"]["cabe_na_regua"])
        self.assertEqual(r["estado"], AUS)

    def test_viewport_aba_escada(self):
        html = (pathlib.Path(__file__).resolve().parent.parent
                / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="escada"', html)
        self.assertIn("Escada interna — circulação", html)
        self.assertIn("15 un", html)
        self.assertIn("4,20 m", html)
        self.assertIn("3,78 m²", html)
        for bastidor in ("Cartografia", "Instagram", "GUID"):
            self.assertNotIn(bastidor, html)

    def test_identidade_produto_vigente_na_tela(self):
        html = (pathlib.Path(__file__).resolve().parent.parent
                / "index.html").read_text(encoding="utf-8")
        self.assertIn("Minerva", html)
        self.assertIn("#b45309", html)  # ambar da Minerva
        self.assertIn("ART ou RRT", html)
        self.assertIn("OpenStreetMap", html)


if __name__ == "__main__":
    unittest.main()
