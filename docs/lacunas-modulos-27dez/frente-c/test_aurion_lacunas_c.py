#!/usr/bin/env python3
"""Testes conferíveis Frente C. Rodar: python3 -m unittest test_aurion_lacunas_c -v"""
import copy, math, unittest
from aurion_lacunas_c import (RecusaError, janela_strings, dimensionar_apolo, validar_lote,
                              avaliar_topos, ingerir_certidao, declividade_e_curvas,
                              dimensionar_stadium)

MOD = {"pmax_wp": 550, "voc_v": 49.6, "vmp_v": 41.6, "isc_a": 13.9, "imp_a": 13.2,
       "beta_voc_pct_c": -0.27, "beta_vmp_pct_c": -0.34, "area_m2": 2.58}
INV = {"p_ac_kw": 20, "vdc_max_v": 1000, "mppt_min_v": 200, "mppt_max_v": 850,
       "v_partida_v": 250, "n_mppt": 2, "i_mppt_max_a": 30, "isc_mppt_max_a": 40,
       "eficiencia": 0.98, "v_ac_v": 380}
BASE = {"modulo": MOD, "inversor": INV, "t_min_c": 5, "t_celula_max_c": 70,
        "n_serie": 14, "strings_por_mppt": [2, 2], "cabo_dc_m": 25, "cabo_ac_m": 20,
        "queda_dc_max_pct": 1.5, "queda_ac_max_pct": 2, "demanda_jupiter_kw": 46.1}

class TestApolo(unittest.TestCase):
    def test_janela_string_conferivel(self):
        # À mão: Voc_frio=49,6*[1-0,0027*(5-25)]=49,6*1,054=52,2784 → floor(1000/52,2784)=19
        # Vmp_frio=41,6*[1-0,0034*(-20)]=44,4288 → floor(850/44,4288)=19
        # Vmp_quente=41,6*[1-0,0034*45]=35,2352 → ceil(200/35,2352)=6
        # Voc_quente=49,6*[1-0,0027*45]=43,5736 → ceil(250/43,5736)=6
        j = janela_strings(MOD, INV, 5, 70)
        self.assertAlmostEqual(j["voc_frio_v"], 52.2784, places=4)
        self.assertAlmostEqual(j["vmp_quente_v"], 35.2352, places=4)
        self.assertEqual((j["n_min"], j["n_max"]), (6, 19))

    def test_dimensionamento_completo_e_jupiter(self):
        r = dimensionar_apolo(copy.deepcopy(BASE))
        self.assertEqual(r["n_modulos"], 56)                    # 4 strings × 14
        self.assertAlmostEqual(r["p_dc_kwp"], 30.8)             # 56 × 550 Wp
        self.assertAlmostEqual(r["v_string_voc_frio_v"], 14 * 52.2784, places=2)
        self.assertAlmostEqual(r["ligacao_jupiter"]["cobertura_potencia_ac_pct"],
                               round(100 * 20 / 46.1, 2))
        self.assertLessEqual(r["cabos"]["dc"]["queda_pct"], 1.5)
        self.assertLessEqual(r["cabos"]["ac"]["queda_pct"], 2)
        self.assertIn("<svg", r["diagrama_unifilar_svg"])
        self.assertEqual(r["selo"]["rt"], "")                   # selo RT vazio
        self.assertIsNone(r["geracao"])                         # sem fonte = ausência
        self.assertIn("não dimensionada", r["ausencia_geracao"])

    def test_geracao_so_com_fonte_ou_hipotese_nomeada(self):
        p = copy.deepcopy(BASE)
        p["irradiacao"] = {"valor_kwh_m2_dia": 5.0, "fonte": "microrregião Lavras (tabela pública)",
                           "data": "consulta 27/12/2026"}
        p["pr"] = 0.8
        r = dimensionar_apolo(p)
        self.assertAlmostEqual(r["geracao"]["energia_kwh_dia"], 30.8 * 5.0 * 0.8, places=3)
        p2 = copy.deepcopy(BASE); p2["hipotese_geracao"] = {"valor_kwh_m2_dia": 5.0, "nome": "H1 teste"}
        p2["pr"] = 0.8
        self.assertIn("HIPÓTESE NOMEADA", dimensionar_apolo(p2)["geracao"]["base"])
        p3 = copy.deepcopy(BASE); p3["irradiacao"] = {"valor_kwh_m2_dia": 5.0}  # sem fonte/data
        with self.assertRaises(RecusaError):
            dimensionar_apolo(p3)

    def test_recusas_sem_clamp(self):
        for mut in ({"n_serie": 20}, {"n_serie": 5}, {"strings_por_mppt": [3, 2]},
                    {"demanda_jupiter_kw": 0}, {"cabo_dc_m": -1}):
            p = copy.deepcopy(BASE); p.update(mut)
            with self.assertRaises(RecusaError, msg=str(mut)):
                dimensionar_apolo(p)

    def test_fusivel_tres_strings_paralelo(self):
        p = copy.deepcopy(BASE)
        p["inversor"] = {**INV, "i_mppt_max_a": 45, "isc_mppt_max_a": 50}
        p["strings_por_mppt"] = [3, 1]
        r = dimensionar_apolo(p)
        self.assertEqual(r["protecoes"]["fusivel_string_a"], 25)  # ≥1,5×13,9=20,85 → 25 A

class TestTopos(unittest.TestCase):
    PROJ = {"uso": "multifamiliar", "frente_m": 12, "profundidade_m": 25, "projecao_m2": 150,
            "area_construida_m2": 450, "vagas": 8,
            "recuos_m": {"frontal": 3, "lateral": 1.5, "fundos": 3}}

    def test_recusa_multifamiliar_10x20_citando_lei(self):
        with self.assertRaises(RecusaError) as ctx:
            validar_lote("multifamiliar", 10, 20)
        self.assertIn("LC 156/2008", str(ctx.exception))
        self.assertIn("300", str(ctx.exception))
        self.assertTrue(validar_lote("unifamiliar", 10, 20)["conforme"])   # 10×20 só unifamiliar
        self.assertTrue(validar_lote("multifamiliar", 12, 25)["conforme"]) # kitnets 12×25 = 300 m²

    def test_to_ca_conferivel_e_bloqueio_sem_certidao(self):
        r = avaliar_topos(copy.deepcopy(self.PROJ))
        self.assertAlmostEqual(r["calculados"]["to"], 150 / 300)   # TO = 0,5
        self.assertAlmostEqual(r["calculados"]["ca"], 450 / 300)   # CA = 1,5
        self.assertEqual(r["status"], "BLOQUEADO_SEM_CERTIDAO")
        self.assertIsNone(r["veredito"])

    def test_com_certidao_fonte_hash_e_checagens(self):
        cert = {"fonte": "Certidão de zoneamento (exemplo de teste)", "data": "2026-12-27",
                "conteudo": {"area_lote_m2": 300, "frente_m": 12, "to_max": 0.6, "ca_max": 2.0,
                             "vagas_min": 8, "recuos_min_m": {"frontal": 3, "lateral": 1.5, "fundos": 3}}}
        r = avaliar_topos(copy.deepcopy(self.PROJ), cert)
        self.assertEqual(r["veredito"], "CONFORME_NOS_INDICES_CHECADOS")
        self.assertEqual(len(r["certidao"]["hash_sha256"]), 64)
        ruim = copy.deepcopy(cert); ruim["hash_sha256"] = "0" * 64
        with self.assertRaises(RecusaError):
            ingerir_certidao(ruim)
        diverge = copy.deepcopy(cert); diverge["conteudo"]["area_lote_m2"] = 200
        with self.assertRaises(RecusaError):
            avaliar_topos(copy.deepcopy(self.PROJ), diverge)

    def test_declividade_e_curvas_grade(self):
        # Plano z = 0,1x + 0,05y → declividade = sqrt(0,1²+0,05²)*100 ≈ 11,1803%
        pts = [{"x": x, "y": y, "z": 0.1 * x + 0.05 * y}
               for x in (0, 10, 20) for y in (0, 10, 20)]
        r = declividade_e_curvas(pts, niveis=[1.0])
        self.assertAlmostEqual(r["declividade_pct"], math.hypot(0.1, 0.05) * 100, places=3)
        self.assertAlmostEqual(r["residuo_max_m"], 0.0, places=6)
        self.assertTrue(r["curvas_de_nivel_segmentos"]["1.0"])
        with self.assertRaises(RecusaError):
            declividade_e_curvas(pts[:3])

class TestStadium(unittest.TestCase):
    def test_area_quadra_conferivel(self):
        fut = dimensionar_stadium("futsal", {"altura_alambrado_m": 4, "chuva_mm_h": 100,
                                             "coef_escoamento": 0.9, "largura_rota_acessivel_m": 1.5,
                                             "vagas_total": 40, "pct_vagas_pcd": 2})
        self.assertEqual(fut["area_jogo_m2"], 800.0)                    # 40×20
        self.assertEqual(fut["area_total_com_recuo_m2"], 43 * 23)       # escape 1,5 m
        self.assertAlmostEqual(fut["drenagem"]["vazao_l_s"], 0.9 * 100 * 989 / 3600, places=3)
        self.assertEqual(fut["acessibilidade"]["vagas_pcd"], 1)         # ceil(40×2%)
        self.assertEqual(dimensionar_stadium("basquete")["area_jogo_m2"], 420.0)   # 28×15 FIBA
        self.assertEqual(dimensionar_stadium("volei")["area_total_com_recuo_m2"], 24 * 15)  # +3 m
        self.assertAlmostEqual(dimensionar_stadium("tenis_duplas")["area_jogo_m2"],
                               round(23.77 * 10.97, 2))

    def test_modalidade_sem_fonte_ausencia_mantida(self):
        with self.assertRaises(RecusaError) as ctx:
            dimensionar_stadium("bocha")
        self.assertIn("ausência mantida", str(ctx.exception))

class TestDeterminismo(unittest.TestCase):
    def test_ids_estaveis_e_resultado_identico(self):
        a = dimensionar_apolo(copy.deepcopy(BASE)); b = dimensionar_apolo(copy.deepcopy(BASE))
        self.assertEqual(a, b)
        self.assertEqual(dimensionar_stadium("futsal")["id"], dimensionar_stadium("futsal")["id"])

if __name__ == "__main__":
    unittest.main(verbosity=2)
