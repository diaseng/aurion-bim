#!/usr/bin/env python3
"""Rodada 34: sistemas hidraulico/eletrico + pranchas HID-02/ELE-02/EST-02."""
import json
import math
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import calculo
import pranchas_sistemas
import sistemas
from comum import guid

BASE = pathlib.Path(__file__).parent.parent


class TestSistemas(unittest.TestCase):
    def setUp(self):
        self.m = sistemas.modelo_caso_sistemas()
        self.mem = sistemas.memoria(self.m)
        self.r = self.mem["resultados"]

    def test_ramal_a_mao(self):
        # Q=0,25 L/s, v=1,0: A=2,5e-4; D=raiz(4A/pi)=17,84 mm
        self.assertAlmostEqual(self.r["diametro_ramal_requerido_mm"],
                               math.sqrt(4 * 0.00025 / math.pi) * 1000,
                               places=2)
        q, d = 0.00025, math.sqrt(4 * 0.00025 / math.pi)
        hf = 10.67 * 5.10 * q ** 1.852 / (140 ** 1.852 * d ** 4.87)
        self.assertAlmostEqual(self.r["perda_carga_ramal_mca"], hf, places=3)
        # gravidade 2,80-1,10=1,70; residual 1,70-hf
        self.assertEqual(self.r["carga_gravidade_mca"], 1.7)
        self.assertAlmostEqual(self.r["pressao_residual_mca"], 1.7 - hf,
                               places=3)

    def test_esgoto_e_reservatorio_a_mao(self):
        self.assertEqual(self.r["vazao_esgoto_l_s"], 0.2)  # 0,8*0,25
        de = (0.0002 * 0.013 / ((math.pi / 4) * (1 / 4) ** (2 / 3)
                                * math.sqrt(0.02))) ** (3 / 8) * 1000
        self.assertAlmostEqual(self.r["diametro_esgoto_requerido_mm"], de,
                               places=2)
        self.assertEqual(self.r["volume_reservatorio_requerido_l"],
                         1200.0)  # 4*150*2

    def test_eletrico_a_mao(self):
        i = 2000 / (127 * 0.95)
        self.assertAlmostEqual(self.r["corrente_tomada_a"], i, places=3)
        self.assertEqual(self.r["comprimento_circuito_m"], 5.05)  # 2,25+2,80
        self.assertAlmostEqual(self.r["secao_por_queda_mm2"],
                               2 * 0.0175 * 5.05 * i / (0.03 * 127), places=3)
        self.assertAlmostEqual(self.r["secao_por_densidade_mm2"], i / 6,
                               places=3)
        self.assertEqual(self.r["secao_requerida_mm2"],
                         self.r["secao_por_densidade_mm2"])
        self.assertAlmostEqual(self.r["queda_tensao_v"],
                               2 * 0.0175 * 5.05 * i / (i / 6), places=3)
        self.assertEqual(self.r["energia_mensal_kwh"], 120.0)

    def test_comercial_e_protecao_ausencia_sem_veredito(self):
        for k in ("diametro_comercial_ramal", "diametro_comercial_esgoto",
                  "volume_comercial_reservatorio", "secao_comercial",
                  "protecao_quadro"):
            self.assertEqual(self.r[k], "ausencia_declarada")
        for comp in self.mem["comparacoes_rt"].values():
            self.assertEqual(comp["estado"], "ausencia_declarada")
        self.assertIn("ART/RRT", self.mem["veredito"])

    def test_com_limite_rt_compara_nomeando_fonte(self):
        mem = sistemas.memoria(self.m, {"pressao_residual_min_mca": 1.0,
                                        "velocidade_max_m_s": 3.0,
                                        "queda_max_frac": 0.04})
        for comp in mem["comparacoes_rt"].values():
            self.assertEqual(comp["estado"], "dentro_do_limite_rt")
            self.assertIn("RT", comp["fonte"])
        mem2 = sistemas.memoria(self.m, {"pressao_residual_min_mca": 2.0})
        self.assertEqual(mem2["comparacoes_rt"]["pressao_residual"]
                         ["estado"], "fora_do_limite_rt")

    def test_guids_e_estrutural_rodada33_intactos(self):
        for nome, g in self.mem["guids"].items():
            self.assertEqual(g, guid(nome))
        r33 = calculo.memoria(self.m)["resultados"]
        self.assertEqual(r33["momento_viga_knm"], 18.144)
        self.assertEqual(r33["nd_pilar_kn"], 24.08)

    def test_editar_premissa_propaga_mesmos_guids(self):
        antes = dict(self.mem["guids"])
        mem = sistemas.editar_premissa(self.m, carga_tomada_w=1000.0)
        self.assertAlmostEqual(mem["resultados"]["corrente_tomada_a"],
                               1000 / (127 * 0.95), places=3)
        self.assertEqual(mem["guids"], antes)
        mem = sistemas.editar_premissa(self.m, vazao_pia_l_s=0.5)
        self.assertAlmostEqual(
            mem["resultados"]["diametro_ramal_requerido_mm"],
            math.sqrt(4 * 0.0005 / math.pi) * 1000, places=2)

    def test_recusa_sem_clamp_sem_alterar(self):
        with self.assertRaises(ValueError):  # residual negativo
            sistemas.editar_premissa(self.m, cota_ponto_agua_m=2.79)
        self.assertEqual(self.m.sistemas_premissas["cota_ponto_agua_m"], 1.10)
        with self.assertRaises(ValueError):  # secao acima do teto declarado
            sistemas.editar_premissa(self.m, carga_tomada_w=100000.0)
        self.assertEqual(self.m.sistemas_premissas["carga_tomada_w"], 2000.0)
        with self.assertRaises(ValueError):
            sistemas.editar_premissa(self.m, fator_potencia=1.2)
        with self.assertRaises(ValueError):
            sistemas.editar_premissa(self.m, vazao_pia_l_s=0)
        with self.assertRaises(ValueError):
            sistemas.editar_premissa(self.m, premissa_inventada=1)

    def test_mover_nivel_propaga_gravidade_e_circuito(self):
        r = sistemas.mover_nivel_sistemas(self.m, "cobertura", 3.0)
        self.assertEqual(r["sistemas"]["carga_gravidade_mca"], 1.9)
        self.assertAlmostEqual(r["sistemas"]["pressao_residual_mca"],
                               1.9 - self.r["perda_carga_ramal_mca"], places=3)
        self.assertEqual(r["sistemas"]["comprimento_circuito_m"], 5.25)

    def test_normas_ausencias_orcamento_matriz(self):
        texto = " ".join(self.mem["normas_citadas"])
        for n in ("5626", "8160", "5410", "6492"):
            self.assertIn(n, texto)
        self.assertIn("nao sao tabela de norma", self.mem["premissas_fonte"])
        orc = sistemas.vista_orcamento_sistemas(self.m)
        self.assertEqual(orc["total"], "ausencia_declarada")
        for i in orc["itens"]:
            self.assertEqual(i["preco"]["estado"], "ausencia_declarada")
        matriz = sistemas.matriz_par_a_par_sistemas(self.m)
        self.assertEqual(len(matriz["pares"]), 6)
        self.assertTrue(all(p["guids_no_modelo"] for p in matriz["pares"]))


class TestPranchasSistemas(unittest.TestCase):
    def setUp(self):
        self.m = sistemas.modelo_caso_sistemas()
        self.folhas = pranchas_sistemas.pranchas_sistemas(self.m)

    def test_tres_folhas_mesmo_guid_selo_rt(self):
        self.assertEqual(sorted(self.folhas), [
            "ELE-02-eletrico-dimensionado.svg",
            "EST-02-corte-estrutural.svg",
            "HID-02-hidraulico-dimensionado.svg"])
        for svg in self.folhas.values():
            self.assertIn(guid("parede-cozinha"), svg)
            self.assertIn("Anteprojeto", svg)
            self.assertIn("ART/RRT", svg)
            self.assertIn("Assinatura do RT", svg)
            self.assertIn("1:20", svg)
            self.assertIn("Rev. R34", svg)
            self.assertIn("ausencia declarada", svg)

    def test_valores_dimensionados_na_folha(self):
        hid = self.folhas["HID-02-hidraulico-dimensionado.svg"]
        ele = self.folhas["ELE-02-eletrico-dimensionado.svg"]
        est = self.folhas["EST-02-corte-estrutural.svg"]
        for trecho in ("17.8", "1.30", "1200", guid("ponto-agua-pia"),
                       "NBR 5626"):
            self.assertIn(trecho, hid)
        for trecho in ("16.58", "2.76", guid("tomada-cozinha"), "NBR 5410"):
            self.assertIn(trecho, ele)
        for trecho in ("Corte AA", "18.14", "24.08", "cobertura 2,80",
                       guid("sapata-cozinha")):
            self.assertIn(trecho, est)

    def test_memoria_md_json_e_arquivos(self):
        md = pranchas_sistemas.memoria_markdown(self.m)
        self.assertIn("Hazen-Williams", md)
        self.assertIn("Veredito: ausencia_declarada", md)
        dados = json.loads((BASE / "memoria-sistemas.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(dados["resultados"]["secao_requerida_mm2"], 2.763)
        for nome in self.folhas:
            self.assertTrue((BASE / "pranchas" / nome).exists())

    def test_viewport_ficha_sistemas_identidade(self):
        html = (BASE / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="pranchas"', html)
        self.assertIn("HID-01/02", html)
        self.assertIn("17,8 mm", html)
        self.assertIn("16,58 A", html)
        self.assertIn("Minerva", html)
        for bastidor in ("Cartografia", "Instagram"):
            self.assertNotIn(bastidor, html)


if __name__ == "__main__":
    unittest.main()
