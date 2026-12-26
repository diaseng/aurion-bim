#!/usr/bin/env python3
"""Rodada 33: calculo estrutural do projeto-tipo + pranchas EST/HID/ELE."""
import json
import math
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent))
import calculo
import pranchas
import rampa
from comum import guid

BASE = pathlib.Path(__file__).parent.parent


class TestCalculo(unittest.TestCase):
    def setUp(self):
        self.m = calculo.modelo_caso_calculo()
        self.mem = calculo.memoria(self.m)
        self.r = self.mem["resultados"]

    def test_acoes_a_mao(self):
        # g=3, q=2 declarados; gama 1,4; A=3,6*2,4=8,64
        self.assertEqual(self.r["pk_kn_m2"], 5.0)
        self.assertEqual(self.r["pd_kn_m2"], 7.0)
        self.assertEqual(self.r["carga_total_k_kn"], 43.2)
        self.assertEqual(self.r["carga_total_d_kn"], 60.48)

    def test_laje_a_mao(self):
        # faixa 1 m, vao 2,4: Md=7*2,4^2/8=5,04; As=5,04/(434,78*0,9*0,09)
        self.assertEqual(self.r["momento_laje_knm_m"], 5.04)
        esperado = 5.04 / ((500 / 1.15) * 1000 * 0.9 * 0.09) * 1e4
        self.assertAlmostEqual(self.r["as_laje_cm2_m"], esperado, places=3)

    def test_viga_a_mao(self):
        # trib 1,2 m; pp=0,2*0,4*25=2,0; wk=5*1,2+2=8; wd=7*1,2+1,4*2=11,2
        self.assertEqual(self.r["w_viga_k_kn_m"], 8.0)
        self.assertEqual(self.r["w_viga_d_kn_m"], 11.2)
        self.assertEqual(self.r["reacao_viga_kn"], 20.16)      # 11,2*3,6/2
        self.assertEqual(self.r["momento_viga_knm"], 18.144)   # 11,2*3,6^2/8

    def test_bloco_e_aco_viga_a_mao(self):
        fcd = 25 / 1.4 * 1000
        a1 = 0.85 * fcd * 0.2 * 0.8 * 0.36
        a2 = -0.85 * fcd * 0.2 * 0.8 ** 2 / 2
        x = (-a1 + math.sqrt(a1 ** 2 + 4 * a2 * 18.144)) / (2 * a2)
        self.assertAlmostEqual(self.r["x_viga_m"], x, places=4)
        self.assertAlmostEqual(self.r["xd_viga"], x / 0.36, places=4)
        as_esp = 18.144 / ((500 / 1.15) * 1000 * (0.36 - 0.4 * x)) * 1e4
        self.assertAlmostEqual(self.r["as_viga_cm2"], as_esp, places=3)
        asw_esp = 20.16 / (0.9 * 0.36 * (500 / 1.15) * 1000) * 1e4
        self.assertAlmostEqual(self.r["asw_viga_cm2_m"], asw_esp, places=3)

    def test_flecha_a_mao(self):
        inercia = 0.2 * 0.4 ** 3 / 12
        esp = 5 * 8.0 * 3.6 ** 4 / (384 * 25e6 * inercia) * 1000
        self.assertAlmostEqual(self.r["flecha_viga_mm"], esp, places=3)

    def test_pilar_e_sapata_a_mao(self):
        # pp pilar=0,2*0,2*2,8*25=2,8; Nd=20,16+1,4*2,8=24,08
        self.assertEqual(self.r["nd_pilar_kn"], 24.08)
        self.assertEqual(self.r["nk_pilar_kn"], 17.2)  # 14,4+2,8
        self.assertAlmostEqual(self.r["esbeltez_pilar"],
                               2.8 / (0.2 / math.sqrt(12)), places=2)
        # qk=(17,2+0,64*0,4*25)/0,64=(17,2+6,4)/0,64=36,875
        self.assertAlmostEqual(self.r["qk_sapata_kpa"], 36.87, places=2)

    def test_sem_limite_rt_sem_veredito(self):
        for comp in self.mem["comparacoes_rt"].values():
            self.assertEqual(comp["estado"], "ausencia_declarada")
            self.assertEqual(comp["limite"], "ausencia_declarada")
        self.assertEqual(self.r["sapata_requerida"], "ausencia_declarada")
        self.assertIn("ausencia_declarada", self.mem["veredito"])
        self.assertIn("ART/RRT", self.mem["veredito"])

    def test_com_limite_rt_compara_nomeando_fonte(self):
        mem = calculo.memoria(self.m, {"flecha_limite_mm": 10,
                                       "xd_limite": 0.45,
                                       "sigma_adm_solo_kpa": 100})
        for comp in mem["comparacoes_rt"].values():
            self.assertEqual(comp["estado"], "dentro_do_limite_rt")
            self.assertIn("RT", comp["fonte"])
        # sapata requerida: A=23,6/100=0,236; lado=raiz=0,486
        req = mem["resultados"]["sapata_requerida"]
        self.assertAlmostEqual(req["area_requerida_m2"], 0.236, places=3)
        self.assertAlmostEqual(req["lado_requerido_m"], 0.486, places=3)

    def test_limite_rt_abaixo_acusa(self):
        mem = calculo.memoria(self.m, {"sigma_adm_solo_kpa": 30})
        self.assertEqual(mem["comparacoes_rt"]["solo"]["estado"],
                         "acima_do_limite_rt")

    def test_guids_mesmo_modelo_rodada32_intacta(self):
        for nome, g in self.mem["guids"].items():
            self.assertEqual(g, guid(nome))
        v = rampa.vista_rampa(self.m)
        self.assertEqual(v["desenvolvimento_horizontal_m"], 8.70)
        self.assertEqual(v["area_projecao_m2"], 10.44)

    def test_editar_premissa_propaga_mesmos_guids(self):
        antes = dict(self.mem["guids"])
        mem = calculo.editar_premissa(self.m, q_kn_m2=3.0)
        self.assertEqual(mem["resultados"]["pd_kn_m2"], 8.4)
        self.assertEqual(mem["resultados"]["momento_viga_knm"], 20.866)
        self.assertEqual(mem["guids"], antes)

    def test_recusa_sem_clamp_sem_alterar(self):
        with self.assertRaises(ValueError):
            calculo.editar_premissa(self.m, g_kn_m2=200.0)  # secao nao fecha
        self.assertEqual(self.m.calculo_premissas["g_kn_m2"], 3.0)
        with self.assertRaises(ValueError):
            calculo.editar_premissa(self.m, q_kn_m2=0)
        with self.assertRaises(ValueError):
            calculo.editar_premissa(self.m, premissa_inventada=1)
        with self.assertRaises(ValueError):
            calculo.memoria(self.m, {"sigma_adm_solo_kpa": 5})  # sobrepoe

    def test_mover_nivel_propaga_pilar(self):
        r = calculo.mover_nivel_calculo(self.m, "cobertura", 3.0)
        # pp pilar=0,04*3,0*25=3,0; Nd=20,16+1,4*3,0=24,36
        self.assertEqual(r["calculo"]["nd_pilar_kn"], 24.36)
        self.assertAlmostEqual(r["calculo"]["esbeltez_pilar"],
                               3.0 / (0.2 / math.sqrt(12)), places=2)

    def test_normas_citadas_sem_tabela_e_ausencias(self):
        texto = " ".join(self.mem["normas_citadas"])
        for n in ("6118", "6120", "8681", "6122", "6123", "6492"):
            self.assertIn(n, texto)
        self.assertTrue(any("solo" in a
                            for a in self.mem["ausencias_declaradas"]))
        self.assertIn("nao sao tabela de norma",
                      self.mem["premissas_fonte"])

    def test_orcamento_sem_preco_sem_kg(self):
        orc = calculo.vista_orcamento_calculo(self.m)
        self.assertEqual(orc["total"], "ausencia_declarada")
        self.assertEqual(orc["bdi"], "ausencia_declarada")
        kg = [i for i in orc["itens"] if "kg" in i["item"]][0]
        self.assertEqual(kg["quantidade"], "ausencia_declarada")
        for i in orc["itens"]:
            self.assertEqual(i["preco"]["estado"], "ausencia_declarada")

    def test_matriz_par_a_par(self):
        matriz = calculo.matriz_par_a_par_calculo(self.m)
        self.assertEqual(len(matriz["pares"]), 6)
        self.assertTrue(all(p["guids_no_modelo"] for p in matriz["pares"]))


class TestPranchas(unittest.TestCase):
    def setUp(self):
        self.m = calculo.modelo_caso_calculo()
        self.folhas = pranchas.pranchas(self.m)

    def test_tres_disciplinas_mesmo_guid_selo_rt(self):
        self.assertEqual(sorted(self.folhas),
                         ["ELE-01-eletrico.svg", "EST-01-estrutural.svg",
                          "HID-01-hidraulico.svg"])
        for svg in self.folhas.values():
            self.assertIn(guid("parede-cozinha"), svg)
            self.assertIn("Anteprojeto", svg)
            self.assertIn("ART/RRT", svg)
            self.assertIn("Assinatura do RT", svg)
            self.assertIn("1:20", svg)
            self.assertIn("3,60", svg)
            self.assertIn("ausencia declarada", svg)

    def test_estrutural_com_resultados_do_calculo(self):
        svg = self.folhas["EST-01-estrutural.svg"]
        for trecho in ("18.14", "1.19", "24.08", "36.9",
                       guid("viga-estrutura-cozinha"),
                       guid("sapata-cozinha"), "NBR 6118"):
            self.assertIn(trecho, svg)

    def test_hidraulico_eletrico_sem_dimensionar(self):
        hid = self.folhas["HID-01-hidraulico.svg"]
        ele = self.folhas["ELE-01-eletrico.svg"]
        self.assertIn(guid("ponto-agua-pia"), hid)
        self.assertIn("NBR 5626", hid)
        self.assertIn(guid("tomada-cozinha"), ele)
        self.assertIn("NBR 5410", ele)

    def test_memoria_md_json_conferivel(self):
        md = pranchas.memoria_markdown(self.m)
        self.assertIn("wd = pd*(menor/2)", md)
        self.assertIn("18.144", md)
        self.assertIn("Veredito: ausencia_declarada", md)
        dados = json.loads((BASE / "memoria-calculo.json")
                           .read_text(encoding="utf-8"))
        self.assertEqual(dados["resultados"]["momento_viga_knm"], 18.144)
        for nome in self.folhas:
            self.assertTrue((BASE / "pranchas" / nome).exists())

    def test_viewport_aba_pranchas_identidade(self):
        html = (BASE / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-aba="pranchas"', html)
        self.assertIn("overlay-pranchas", html)
        self.assertIn("Cálculo e pranchas — projeto-tipo", html)
        self.assertIn("Minerva", html)
        for bastidor in ("Cartografia", "Instagram"):
            self.assertNotIn(bastidor, html)


if __name__ == "__main__":
    unittest.main()
