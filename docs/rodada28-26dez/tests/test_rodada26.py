#!/usr/bin/env python3
"""Rodada 26: acabamentos de piso e teto/forro no federado um GUID."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import acabamentos as ac
import familias
import piso_teto as pt
from comum import guid

AUS = "ausencia_declarada"


class TestPisoTeto(unittest.TestCase):
    def setUp(self):
        self.m = pt.modelo_caso_piso_teto()
        self.v = pt.vista_piso_teto(self.m)
        self.por = {i["nome"]: i for i in self.v["itens"]}

    def test_catalogo_100_com_8_piso_teto(self):
        cat = familias.catalogo()
        self.assertEqual(cat["total"], 116)  # +8 esquadrias r27 +8 cobertura r28
        self.assertEqual(cat["novas_rodada26"], 8)
        nomes = {f["nome"] for f in cat["familias"]}
        self.assertTrue(pt.ESCOPO <= nomes)
        for f in cat["familias"]:
            if f["nome"] in pt.ESCOPO:
                self.assertEqual(set(f["dados_todos_modulos"]),
                                 set(familias.CAMPOS_TODOS_MODULOS))

    def test_contas_a_mao_ambiente(self):
        # cozinha 3,60 x 2,40 = 8,64 m2; peca 0,60x0,60 -> 24 pecas
        piso = self.por["piso-cozinha"]["parametros"]
        self.assertEqual(piso["area_m2"], 8.64)
        self.assertEqual(piso["pecas_sem_perda"], 24)
        # soleira 0,90 x 0,15 = 0,135 m2, 1 un
        sol = self.por["soleira-cozinha"]["parametros"]
        self.assertEqual((sol["area_m2"], sol["unidades"]), (0.135, 1))
        # forro 8,64 m2, placa 0,60x1,20 -> 12 placas; 2,80-0,15=2,65
        forro = self.por["forro-cozinha"]["parametros"]
        self.assertEqual(forro["placas_sem_perda"], 12)
        self.assertEqual(forro["pe_direito_livre_m"], 2.65)
        # sanca perimetro bruto 2x(3,60+2,40) = 12,00 m
        self.assertEqual(
            self.por["sanca-cozinha"]["parametros"]
            ["perimetro_bruto_m"], 12.0)

    def test_um_guid_hospedado_niveis(self):
        for i in self.v["itens"]:
            self.assertEqual(i["guid"], guid(i["nome"]))
            self.assertEqual(i["hospedeiro_guid"],
                             self.v["parede_guid"])
            self.assertIn(i["guid"], self.m.instancias)
        self.assertEqual(self.por["piso-cozinha"]["nivel"], "terreo")
        self.assertEqual(self.por["forro-cozinha"]["nivel"], "cobertura")
        # rodada 25 intacta no mesmo modelo
        va = ac.vista_acabamentos(self.m)
        self.assertEqual(va["parede_guid"], self.v["parede_guid"])

    def test_mover_nivel_propaga_pe_direito(self):
        antes = {n: guid(n) for n in pt.NOMES}
        r = pt.mover_nivel_piso_teto(self.m, "cobertura", 3.00)
        self.assertEqual(r["piso_teto"]["pe_direito_livre_m"], 2.85)
        self.assertEqual(r["piso_teto"]["area_ambiente_m2"], 8.64)
        # acabamentos de parede propagam junto (ripado 3,60 m2)
        self.assertEqual(r["acabamentos"]["area_ripado_m2"], 3.6)
        for n, g in antes.items():
            self.assertIn(g, self.m.instancias)

    def test_editar_ambiente_propaga_tudo(self):
        v = pt.editar_ambiente(self.m, largura_m=3.0)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        # 3,00x2,40=7,20 m2 -> 20 pecas, 10 placas, sanca 10,80 m
        self.assertEqual(por["piso-cozinha"]["pecas_sem_perda"], 20)
        self.assertEqual(por["forro-cozinha"]["placas_sem_perda"], 10)
        self.assertEqual(por["sanca-cozinha"]["perimetro_bruto_m"],
                         10.8)
        with self.assertRaises(ValueError):
            pt.editar_ambiente(self.m, largura_m=0)

    def test_rebaixo_recusado_sem_clamp(self):
        v = pt.editar_rebaixo_forro(self.m, 0.30)
        por = {i["nome"]: i["parametros"] for i in v["itens"]}
        self.assertEqual(por["forro-cozinha"]["pe_direito_livre_m"],
                         2.5)
        with self.assertRaises(ValueError):
            pt.editar_rebaixo_forro(self.m, 2.80)
        with self.assertRaises(ValueError):
            pt.editar_rebaixo_forro(self.m, -0.1)

    def test_quantitativo_sem_preco(self):
        q = pt.vista_orcamento_piso_teto(self.m)
        self.assertEqual(len(q["quantitativo"]), 4)
        for item in q["quantitativo"]:
            self.assertEqual(item["preco"]["estado"], AUS)
        self.assertEqual(q["total_parcial"], AUS)
        self.assertEqual(q["total_geral"], AUS)
        self.assertEqual(q["bdi"], AUS)

    def test_ausencias_e_norma_citada_sem_tabela(self):
        for campo in ("material_marca", "classe_pei_escorregamento",
                      "rejunte_argamassa", "perda_recorte_pct",
                      "estrutura_pendurais_forro",
                      "pe_direito_minimo_norma",
                      "compatibilidade_forro_luminaria_mep"):
            self.assertEqual(self.v[campo], AUS)
        normas = " ".join(self.v["normas_citadas"])
        self.assertIn("NBR 13818", normas)
        self.assertIn("NBR 15575", normas)
        self.assertIn("ART/RRT", self.v["selo"])

    def test_escopo_e_adicionar(self):
        inst = pt.adicionar_piso_teto(self.m, "piso-vinilico",
                                      "piso-vinilico-teste")
        self.assertEqual(inst["hospedeiro_guid"],
                         self.v["parede_guid"])
        with self.assertRaises(ValueError):
            pt.adicionar_piso_teto(self.m, "telha-ceramica", "x")

    def test_proxy_render_separados(self):
        # leve 110+40+90+80=320; render 22000+6000+14000+16000=58000
        self.assertEqual(self.v["triangulos_modelo_leve"], 320)
        self.assertEqual(self.v["triangulos_render"], 58000)

    def test_matriz_par_a_par(self):
        matriz = pt.matriz_par_a_par_piso_teto(self.m)
        self.assertEqual(len(matriz), 5)
        self.assertTrue(all(p["guid_no_modelo"] for p in matriz))

    def test_viewport_aba_piso_teto(self):
        html = (pathlib.Path(__file__).parent.parent
                / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="piso-teto"', html)
        self.assertIn("Piso e teto — cozinha", html)
        self.assertIn("8,64 m²", html)
        self.assertIn("2,65 m", html)
        for bastidor in ("Cartografia", "Instagram"):
            self.assertNotIn(bastidor, html)


if __name__ == "__main__":
    unittest.main()
