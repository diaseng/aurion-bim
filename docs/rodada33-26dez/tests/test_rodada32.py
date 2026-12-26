#!/usr/bin/env python3
"""Rodada 32: rampa de acesso/acessibilidade no federado um GUID."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import escada as esc
import familias
import federado
import rampa as ram
from comum import guid

AUS = "ausencia_declarada"


class TestRampa(unittest.TestCase):
    def setUp(self):
        self.m = ram.modelo_caso_rampa()
        self.v = ram.vista_rampa(self.m)
        self.por = {i["nome"]: i for i in self.v["itens"]}

    def test_catalogo_148_com_8_rampa(self):
        cat = familias.catalogo()
        self.assertEqual(cat["total"], 148)
        self.assertEqual(cat["novas_rodada32"], 8)
        nomes = {f["nome"] for f in cat["familias"]}
        self.assertTrue(ram.ESCOPO <= nomes)
        for f in cat["familias"]:
            if f["nome"] in ram.ESCOPO:
                self.assertEqual(set(f["dados_todos_modulos"]),
                                 set(familias.CAMPOS_TODOS_MODULOS))

    def test_contas_a_mao_rampa(self):
        # partida -0,60, chegada terreo 0,00: desnivel 0,60 m
        self.assertEqual(self.v["desnivel_m"], 0.60)
        # projecao dos lances 0,60/0,08 = 7,50 m
        self.assertEqual(self.v["projecao_lances_m"], 7.50)
        # lances teto(0,60/0,30)=2; patamar intermediario 1x1,20
        self.assertEqual(self.v["lances"], 2)
        self.assertEqual(self.v["patamares_intermediarios"], 1)
        # desenvolvimento 7,50+1,20=8,70 m; area 8,70x1,20=10,44
        self.assertEqual(self.v["desenvolvimento_horizontal_m"], 8.70)
        self.assertEqual(self.v["area_projecao_m2"], 10.44)
        self.assertTrue(self.v["cabe_no_lote_base"])

    def test_contas_a_mao_corrimao_guarda_tatil(self):
        # inclinado raiz(7,50^2+0,60^2)=7,524; 2 lados com patamar:
        # 2x(7,524+1,20)=17,448 m
        for nome in ("corrimao-rampa-casa",
                     "guarda-corpo-rampa-casa"):
            par = self.por[nome]["parametros"]
            self.assertEqual(par["comprimento_total_derivado_m"],
                             17.448)
            self.assertEqual(par["lados_declarados"], 2)
        self.assertEqual(self.por["patamar-rampa-casa"]
                         ["parametros"]["unidades"], 1)
        self.assertEqual(self.por["piso-tatil-rampa-casa"]
                         ["parametros"]["comprimento_derivado_m"],
                         8.70)

    def test_um_guid_hospedado_rodada31_intacta(self):
        for i in self.v["itens"]:
            self.assertEqual(i["guid"], guid(i["nome"]))
            self.assertEqual(i["hospedeiro_guid"],
                             self.v["parede_guid"])
            self.assertIn(i["guid"], self.m.instancias)
            self.assertEqual(i["nivel"], "terreo")
        ve = esc.vista_escada(self.m)
        self.assertEqual(ve["degraus"], 15)
        self.assertEqual(ve["projecao_horizontal_m"], 4.20)

    def test_mover_terreo_propaga_rampa(self):
        antes = {n: guid(n) for n in ram.NOMES}
        r = ram.mover_nivel_rampa(self.m, "terreo", 0.20)
        # desnivel 0,80: projecao 10,00; 3 lances; 2 patamares;
        # desenvolvimento 10,00+2,40=12,40; area 12,40x1,20=14,88
        self.assertEqual(r["rampa"]["desnivel_m"], 0.80)
        self.assertEqual(r["rampa"]["lances"], 3)
        self.assertEqual(r["rampa"]["patamares_intermediarios"], 2)
        self.assertEqual(r["rampa"]["desenvolvimento_horizontal_m"],
                         12.40)
        self.assertEqual(r["rampa"]["area_projecao_m2"], 14.88)
        for n, g in antes.items():
            self.assertIn(g, self.m.instancias)

    def test_mover_cobertura_nao_altera_desnivel_rampa(self):
        r = ram.mover_nivel_rampa(self.m, "cobertura", 3.00)
        self.assertEqual(r["escada"]["desnivel_m"], 3.00)
        self.assertEqual(r["rampa"]["desnivel_m"], 0.60)
        self.assertEqual(r["rampa"]["desenvolvimento_horizontal_m"],
                         8.70)
        self.assertEqual(ram.vista_rampa(self.m)["altura_parede_m"],
                         3.00)

    def test_editar_inclinacao_propaga(self):
        v = ram.editar_rampa(self.m, inclinacao=0.10)
        # projecao 0,60/0,10=6,00; desenvolv. 7,20; area 8,64
        self.assertEqual(v["projecao_lances_m"], 6.00)
        self.assertEqual(v["desenvolvimento_horizontal_m"], 7.20)
        self.assertEqual(v["area_projecao_m2"], 8.64)

    def test_editar_subida_lance_e_largura(self):
        v = ram.editar_rampa(self.m, subida_alvo_lance_m=0.20)
        # 3 lances, 2 patamares: 7,50+2,40=9,90; area 11,88
        self.assertEqual(v["lances"], 3)
        self.assertEqual(v["desenvolvimento_horizontal_m"], 9.90)
        self.assertEqual(v["area_projecao_m2"], 11.88)
        v = ram.editar_rampa(self.m, largura_m=1.50)
        self.assertEqual(v["area_projecao_m2"], 14.85)

    def test_recusa_sem_clamp_sem_alterar_modelo(self):
        with self.assertRaises(ValueError):
            ram.editar_rampa(self.m, inclinacao=0)
        with self.assertRaises(ValueError):
            ram.editar_rampa(self.m, largura_m=0)
        with self.assertRaises(ValueError):
            ram.editar_rampa(self.m, comprimento_patamar_m=0)
        with self.assertRaises(ValueError):
            ram.editar_rampa(self.m, inclinacao=0.02)  # 30 m > fundo
        with self.assertRaises(ValueError):
            ram.editar_rampa(self.m, largura_m=10.50)  # > frente
        with self.assertRaises(ValueError):
            ram.editar_rampa(self.m, cota_partida_m=0.00)
        with self.assertRaises(ValueError):
            ram.editar_rampa(self.m, inclinacao=1.20)
        v = ram.vista_rampa(self.m)
        self.assertEqual(v["desenvolvimento_horizontal_m"], 8.70)
        self.assertEqual(v["area_projecao_m2"], 10.44)

    def test_quantitativo_sem_preco(self):
        q = ram.vista_orcamento_rampa(self.m)
        itens = {i["item"]: i for i in q["quantitativo"]}
        self.assertEqual(len(itens), 5)
        self.assertEqual(itens["rampa-acesso-reta"]["quantidade"],
                         10.44)
        self.assertEqual(itens["patamar-rampa"]["quantidade"], 1)
        self.assertEqual(itens["corrimao-rampa"]["quantidade"],
                         17.448)
        self.assertEqual(itens["piso-tatil-direcional"]
                         ["quantidade"], 8.70)
        for i in itens.values():
            self.assertEqual(i["preco"]["estado"], AUS)
            self.assertIsNone(i["preco"]["preco"])
        self.assertEqual(q["total_parcial"], AUS)
        self.assertEqual(q["total_geral"], AUS)
        self.assertEqual(q["bdi"], AUS)

    def test_ausencias_e_norma_citada_sem_tabela(self):
        for campo in ("conformidade_inclinacao_largura_patamar",
                      "corrimao_guarda_altura_resistencia",
                      "piso_tatil_posicao_padrao",
                      "carga_dimensionamento_estrutura",
                      "material_rampa", "rota_acessivel_completa",
                      "posicao_recuos_certidao"):
            self.assertEqual(self.v[campo], AUS)
        normas = " ".join(self.v["normas_citadas"])
        for n in ("NBR 9050", "NBR 16537", "NBR 15575",
                  "NBR 6120", "NBR 6118"):
            self.assertIn(n, normas)

    def test_escopo_adicionar(self):
        inst = ram.adicionar_rampa(self.m, "rampa-acesso-l",
                                   "rampa-l-casa")
        self.assertEqual(inst["guid"], guid("rampa-l-casa"))
        with self.assertRaises(ValueError):
            ram.adicionar_rampa(self.m, "porta-abrir", "x")

    def test_proxy_render_separados(self):
        # leve 220+60+90+110+30=510; render 33000
        self.assertEqual(self.v["triangulos_modelo_leve"], 510)
        self.assertEqual(self.v["triangulos_render"], 33000)

    def test_matriz_e_regua_lavras(self):
        matriz = ram.matriz_par_a_par_rampa(self.m)
        self.assertEqual(len(matriz), 6)
        self.assertTrue(all(p["guid_no_modelo"] for p in matriz))
        r = federado.lavras_regua("multifamiliar", 10, 20)
        self.assertFalse(r["detalhes"]["cabe_na_regua"])
        r = federado.lavras_regua("multifamiliar", 12, 25)
        self.assertTrue(r["detalhes"]["cabe_na_regua"])
        self.assertEqual(r["estado"], AUS)

    def test_viewport_aba_rampa(self):
        html = (pathlib.Path(__file__).resolve().parent.parent
                / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="rampa"', html)
        self.assertIn("Rampa de acesso — acessibilidade", html)
        self.assertIn("8,70 m", html)
        self.assertIn("10,44 m²", html)
        for bastidor in ("Cartografia", "Instagram", "GUID"):
            self.assertNotIn(bastidor, html)

    def test_identidade_produto_vigente_na_tela(self):
        html = (pathlib.Path(__file__).resolve().parent.parent
                / "index.html").read_text(encoding="utf-8")
        self.assertIn("Minerva", html)
        self.assertIn("#b45309", html)
        self.assertIn("ART ou RRT", html)
        self.assertIn("OpenStreetMap", html)


if __name__ == "__main__":
    unittest.main()
