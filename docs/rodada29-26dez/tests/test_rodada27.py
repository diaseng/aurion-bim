#!/usr/bin/env python3
"""Rodada 27: esquadrias (porta/janela) no federado um GUID."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import acabamentos as ac
import esquadrias as es
import familias
import federado
import piso_teto as pt
from comum import guid

AUS = "ausencia_declarada"


class TestEsquadrias(unittest.TestCase):
    def setUp(self):
        self.m = es.modelo_caso_esquadrias()
        self.v = es.vista_esquadrias(self.m)
        self.por = {i["nome"]: i for i in self.v["itens"]}

    def test_catalogo_108_com_8_esquadrias(self):
        cat = familias.catalogo()
        self.assertEqual(cat["total"], 124)
        self.assertEqual(cat["novas_rodada27"], 8)
        nomes = {f["nome"] for f in cat["familias"]}
        self.assertTrue(es.ESCOPO <= nomes)
        for f in cat["familias"]:
            if f["nome"] in es.ESCOPO:
                self.assertEqual(set(f["dados_todos_modulos"]),
                                 set(familias.CAMPOS_TODOS_MODULOS))

    def test_contas_a_mao_vaos(self):
        # porta 0,90x2,10=1,89; janela 1,50x1,20=1,80; vaos 3,69
        self.assertEqual(
            self.por["porta-cozinha"]["parametros"]["area_vao_m2"],
            1.89)
        jan = self.por["janela-cozinha"]["parametros"]
        self.assertEqual(jan["area_vao_m2"], 1.80)
        self.assertEqual(jan["topo_m"], 2.30)  # peitoril 1,10+1,20
        # parede 3,60x2,80=10,08; liquida 10,08-3,69=6,39
        self.assertEqual(self.v["area_parede_m2"], 10.08)
        self.assertEqual(self.v["area_vaos_m2"], 3.69)
        self.assertEqual(self.v["area_parede_liquida_m2"], 6.39)
        # margem sobre a janela 2,80-2,30=0,50
        self.assertEqual(self.v["margem_sobre_janela_m"], 0.50)
        # janela/piso 1,80/8,64=20,83% (limite e campo do RT)
        self.assertEqual(self.v["janela_sobre_piso_pct"], 20.83)
        # rodape liquido derivado 3,60-0,90=2,70
        self.assertEqual(self.v["rodape_liquido_derivado_m"], 2.70)
        self.assertTrue(self.v["cabe_na_parede"])

    def test_um_guid_hospedado_rodadas_anteriores_intactas(self):
        for i in self.v["itens"]:
            self.assertEqual(i["guid"], guid(i["nome"]))
            self.assertEqual(i["hospedeiro_guid"],
                             self.v["parede_guid"])
            self.assertIn(i["guid"], self.m.instancias)
            self.assertEqual(i["nivel"], "terreo")
        self.assertEqual(ac.vista_acabamentos(self.m)["parede_guid"],
                         self.v["parede_guid"])
        self.assertEqual(pt.vista_piso_teto(self.m)["parede_guid"],
                         self.v["parede_guid"])

    def test_mover_nivel_propaga_liquida_e_margem(self):
        antes = {n: guid(n) for n in es.NOMES}
        r = es.mover_nivel_esquadrias(self.m, "cobertura", 3.00)
        # parede 10,80; liquida 10,80-3,69=7,11; margem 0,70
        self.assertEqual(r["esquadrias"]["area_parede_liquida_m2"],
                         7.11)
        self.assertEqual(r["esquadrias"]["margem_sobre_janela_m"],
                         0.70)
        # piso/teto e acabamentos propagam junto (pe-direito 2,85)
        self.assertEqual(r["piso_teto"]["pe_direito_livre_m"], 2.85)
        for n, g in antes.items():
            self.assertIn(g, self.m.instancias)

    def test_editar_janela_propaga_tela_peitoril_razao(self):
        v = es.editar_janela(self.m, largura_m=1.20)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        # janela 1,20x1,20=1,44; vaos 1,89+1,44=3,33; liquida 6,75
        self.assertEqual(por["janela-cozinha"]["area_vao_m2"], 1.44)
        self.assertEqual(por["tela-cozinha"]["area_m2"], 1.44)
        self.assertEqual(por["peitoril-cozinha"]["comprimento_m"],
                         1.20)
        self.assertEqual(v["area_parede_liquida_m2"], 6.75)
        # razao 1,44/8,64=16,67%
        self.assertEqual(v["janela_sobre_piso_pct"], 16.67)

    def test_editar_porta_propaga_soleira_e_rodape(self):
        v = es.editar_porta(self.m, largura_m=0.80)
        # porta 0,80x2,10=1,68; soleira 0,80x0,15=0,12; rodape 2,80
        self.assertEqual(v["area_vaos_m2"], 3.48)
        sol = self.m.instancias[guid("soleira-cozinha")]["parametros"]
        self.assertEqual((sol["vao_m"], sol["area_m2"]), (0.80, 0.12))
        self.assertEqual(v["rodape_liquido_derivado_m"], 2.80)

    def test_vao_fora_da_parede_recusado_sem_clamp(self):
        with self.assertRaises(ValueError):  # fim 1,80+2,00>3,60
            es.editar_janela(self.m, largura_m=2.00)
        with self.assertRaises(ValueError):  # topo 1,10+1,80>2,80
            es.editar_janela(self.m, altura_m=1.80)
        with self.assertRaises(ValueError):  # sobrepoe a porta
            es.editar_janela(self.m, inicio_m=1.00)
        with self.assertRaises(ValueError):
            es.editar_porta(self.m, largura_m=0)
        # nada mudou apos as recusas
        self.assertEqual(es.vista_esquadrias(self.m)["area_vaos_m2"],
                         3.69)

    def test_quantitativo_sem_preco(self):
        q = es.vista_orcamento_esquadrias(self.m)
        self.assertEqual(len(q["quantitativo"]), 4)
        for item in q["quantitativo"]:
            self.assertEqual(item["preco"]["estado"], AUS)
        self.assertEqual(q["total_parcial"], AUS)
        self.assertEqual(q["total_geral"], AUS)
        self.assertEqual(q["bdi"], AUS)

    def test_ausencias_e_norma_citada_sem_tabela(self):
        for campo in ("material_perfil", "vidro_tipo_espessura",
                      "ferragens_fechadura", "vedacao_estanqueidade",
                      "desempenho_termico_acustico",
                      "verga_contraverga_estrutura",
                      "espessura_parede_folgas", "giro_folha_conflito",
                      "limite_luz_ventilacao",
                      "limite_acessibilidade_vao",
                      "sobreposicao_vaos_acabamentos"):
            self.assertEqual(self.v[campo], AUS)
        normas = " ".join(self.v["normas_citadas"])
        for n in ("NBR 10821", "NBR 7199", "NBR 15575", "NBR 9050"):
            self.assertIn(n, normas)
        self.assertIn("ART/RRT", self.v["selo"])

    def test_escopo_e_adicionar(self):
        inst = es.adicionar_esquadria(self.m, "batente-porta",
                                      "batente-teste")
        self.assertEqual(inst["hospedeiro_guid"],
                         self.v["parede_guid"])
        with self.assertRaises(ValueError):
            es.adicionar_esquadria(self.m, "telha-ceramica", "x")

    def test_proxy_render_separados(self):
        # leve 90+140+40+60=330; render 6000+10000+5000+7000=28000
        self.assertEqual(self.v["triangulos_modelo_leve"], 330)
        self.assertEqual(self.v["triangulos_render"], 28000)

    def test_matriz_par_a_par_e_lavras(self):
        matriz = es.matriz_par_a_par_esquadrias(self.m)
        self.assertEqual(len(matriz), 6)
        self.assertTrue(all(p["guid_no_modelo"] for p in matriz))
        # regua Lavras intacta: 10x20 nao serve multifamiliar;
        # 12x25 cabe na regua, certidao segue ausencia declarada
        r = federado.lavras_regua("multifamiliar", 10, 20)
        self.assertFalse(r["detalhes"]["cabe_na_regua"])
        r = federado.lavras_regua("multifamiliar", 12, 25)
        self.assertTrue(r["detalhes"]["cabe_na_regua"])
        self.assertEqual(r["estado"], AUS)

    def test_viewport_aba_esquadrias(self):
        html = (pathlib.Path(__file__).parent.parent
                / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="esquadrias"', html)
        self.assertIn("Esquadrias — parede", html)
        self.assertIn("1,89 m²", html)
        self.assertIn("6,39 m²", html)
        for bastidor in ("Cartografia", "Instagram"):
            self.assertNotIn(bastidor, html)


if __name__ == "__main__":
    unittest.main()
