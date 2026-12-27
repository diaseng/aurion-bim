"""Testes conferíveis à mão — Frente B. Rodar: python3 -m unittest -v"""
import json
import unittest

import aurion_lacunas_b as B


class TestHidraulica(unittest.TestCase):
    def test_hazen_williams_valor_conferivel(self):
        # L=100 m, Q=10 L/s, D=100 mm, C=130 → hf ≈ 1,90 m (conta manual no LACUNAS-B.md)
        hf = B.hazen_williams_hf(100, 0.010, 0.100, 130)
        self.assertAlmostEqual(hf, 1.90, delta=0.02)

    def test_hazen_williams_sem_c_recusa(self):
        with self.assertRaises(B.Recusa) as ctx:
            B.hazen_williams_hf(100, 0.010, 0.100, None)
        self.assertEqual(ctx.exception.codigo, "PREMISSA_AUSENTE")

    def test_sem_clamp_negativo(self):
        with self.assertRaises(B.Recusa):
            B.hazen_williams_hf(-100, 0.010, 0.100, 130)


class TestMEP(unittest.TestCase):
    def _hidrantes(self, **extra):
        premissas = {"vazao_projeto_m3s": 0.005, "tempo_reserva_min": 30,
                     "pressao_inicial_mca": 40, "desnivel_m": 6.65, **extra}
        return B.mep_rede_hidrantes(
            [{"rotulo": "H1 térreo", "pavimento": "térreo"}],
            [{"de": "reserva", "para": "H1", "comprimento_m": 20,
              "diametro_interno_m": 0.065, "vazao_m3s": 0.005, "coeficiente_c": 120}],
            premissas)

    def test_reserva_q_vezes_t(self):
        r = self._hidrantes()          # 0,005 m³/s × 30 min × 60 = 9,0 m³
        self.assertAlmostEqual(r["reserva_incendio_m3"], 9.0)
        self.assertAlmostEqual(r["reserva_incendio_l"], 9000.0)
        self.assertEqual(r["dispensa"], "NAO_PRESUMIDA")
        self.assertIsNone(r["selo"]["rt_nome"])   # selo RT vazio

    def test_dispensa_alegada_sem_fonte_recusa(self):
        with self.assertRaises(B.Recusa) as ctx:
            self._hidrantes(dispensa_alegada=True)
        self.assertEqual(ctx.exception.codigo, "DISPENSA_SEM_FONTE")

    def test_sprinklers(self):
        r = B.mep_sprinklers([{"rotulo": f"b{i}"} for i in range(8)],
                             {"densidade_mm_min": 5, "area_cobertura_m2_por_bico": 12,
                              "bicos_simultaneos": 4, "tempo_reserva_min": 30})
        self.assertAlmostEqual(r["vazao_por_bico_l_min"], 60.0)      # 5×12
        self.assertAlmostEqual(r["vazao_total_m3s"], 0.004)          # 240 L/min
        self.assertAlmostEqual(r["reserva_m3"], 7.2)                 # Q×t

    def test_sprinklers_simultaneos_fora_recusa_sem_clamp(self):
        with self.assertRaises(B.Recusa):
            B.mep_sprinklers([{"rotulo": "b1"}],
                             {"densidade_mm_min": 5, "area_cobertura_m2_por_bico": 12,
                              "bicos_simultaneos": 9, "tempo_reserva_min": 30})

    def test_rota_fuga_7m_veredito_bloqueado(self):
        prova = B.prova_kitnets_12x25()["rota_fuga_porta_escada"]
        self.assertAlmostEqual(prova["distancia_percurso_m"], 7.0)   # 3+4 porta→escada
        self.assertEqual(prova["veredito"], "BLOQUEADO_LIMITE_SEM_PREMISSA_FONTE")

    def test_rota_fuga_limite_sem_fonte_recusa(self):
        with self.assertRaises(B.Recusa) as ctx:
            B.mep_rota_fuga(["a", "b"], [{"de": "a", "para": "b", "distancia_m": 7}],
                            "a", ["b"], {"limite_percurso_m": 30})
        self.assertEqual(ctx.exception.codigo, "PREMISSA_SEM_FONTE")

    def test_gas_sem_premissa_recusa(self):
        with self.assertRaises(B.Recusa) as ctx:
            B.mep_gas_rede([{"rotulo": "fogão", "potencia_kw": 10}], [], {})
        self.assertEqual(ctx.exception.codigo, "PREMISSA_AUSENTE")

    def test_gas_com_premissa(self):
        r = B.mep_gas_rede([{"rotulo": "fogão", "potencia_kw": 10}],
                           [{"de": "central", "para": "fogão", "comprimento_m": 10,
                             "vazao_m3_h": 1.0, "diametro_interno_mm": 20}],
                           {"pci_mj_m3": 36, "coeficiente_perda_k": 1.0e7,
                            "perda_admissivel_pa": 100})
        self.assertAlmostEqual(r["pontos"][0]["vazao_m3_h"], 1.0)    # 3,6×10/36
        self.assertAlmostEqual(r["perda_pressao_total_pa"], 31.25)   # 1e7×10×1/20^5
        self.assertEqual(r["veredito"], "DENTRO_DA_PREMISSA")

    def test_hvac_carga_e_selecao_sem_fabricante(self):
        r = B.mep_hvac_carga(
            {"rotulo": "kitnet", "superficies": [{"u_w_m2k": 2, "area_m2": 10, "delta_t_k": 8}],
             "ocupantes": 2, "iluminacao_w": 100},
            {"q_pessoa_w": 130, "fator_iluminacao": 1.0,
             "capacidades_nominais_w": [900, 2600, 3500]})
        self.assertAlmostEqual(r["q_transmissao_w"], 160.0)
        self.assertAlmostEqual(r["carga_total_w"], 520.0)            # 160+260+100
        self.assertAlmostEqual(r["carga_btu_h"], 520 * 3.412142, places=3)
        self.assertEqual(r["selecao_conceitual"]["capacidade_nominal_w"], 900)
        self.assertIsNone(r["selecao_conceitual"]["fabricante"])
        self.assertTrue(r["parcelas_ausentes"])                      # solar/equip. nomeados

    def test_hvac_sem_capacidade_recusa_sem_clamp(self):
        with self.assertRaises(B.Recusa) as ctx:
            B.mep_hvac_carga(
                {"rotulo": "x", "superficies": [{"u_w_m2k": 2, "area_m2": 100, "delta_t_k": 10}],
                 "ocupantes": 0, "iluminacao_w": 0},
                {"q_pessoa_w": 130, "fator_iluminacao": 1.0, "capacidades_nominais_w": [900]})
        self.assertEqual(ctx.exception.codigo, "SEM_CAPACIDADE_CONCEITUAL")


class TestFlora(unittest.TestCase):
    def test_permeavel_34pct_hipotese_bloqueado_sem_certidao(self):
        r = B.prova_kitnets_12x25()["permeavel_hipotese"]
        self.assertAlmostEqual(r["permeavel_pct"], 34.0)             # 102/300
        self.assertEqual(r["veredito"], "BLOQUEADO_CERTIDAO_AUSENTE")

    def test_permeavel_com_certidao(self):
        r = B.flora_permeavel(300, [{"rotulo": "jardim", "area_m2": 102, "fator_permeavel": 1.0},
                                    {"rotulo": "prédio", "area_m2": 198, "fator_permeavel": 0.0}],
                              {"permeavel_exigido_pct": 20, "fonte": "certidão declarada (prova)"})
        self.assertEqual(r["veredito"], "ATENDE_CERTIDAO_DECLARADA")

    def test_permeavel_area_excede_lote_recusa(self):
        with self.assertRaises(B.Recusa):
            B.flora_permeavel(300, [{"rotulo": "x", "area_m2": 400, "fator_permeavel": 1.0}])

    def test_irrigacao_netuno(self):
        r = B.flora_irrigacao(
            [{"rotulo": "jardim fundo", "especie": "grama (premissa)", "area_m2": 100,
              "lamina_liquida_mm_dia": 2.0}],
            {"eficiencia": 0.8, "janela_h_dia": 2, "autonomia_dias": 3,
             "trecho": {"comprimento_m": 25, "diametro_interno_m": 0.032, "coeficiente_c": 150},
             "pressao_emissor_mca": 10, "desnivel_m": 1.0, "pressao_disponivel_mca": 20})
        self.assertAlmostEqual(r["demanda_total_l_dia"], 250.0)      # 100×2/0,8
        self.assertAlmostEqual(r["reservatorio_netuno_l"], 750.0)    # 250×3 dias
        self.assertEqual(r["ligacao"], "NETUNO-IRRIGACAO-01")

    def test_catalogo_ausencia_nomeada(self):
        r = B.flora_catalogo([{"nome": "espécie sem fonte"},
                              {"nome": "espécie citada", "fonte": "fonte declarada",
                               "data_fonte": "2026-12-25", "sombra_copa_m2": 12,
                               "manutencao": "poda anual (dado)"}])
        self.assertEqual(r["especies"][0]["estado_fonte"], "AUSENCIA_NOMEADA_FONTE_OU_DATA")
        self.assertEqual(r["pendencias"], ["FLORA-ESP-01"])


class TestNaiade(unittest.TestCase):
    PREMISSAS = {"profundidade_media_m": 1.2, "tempo_renovacao_h": 6,
                 "velocidade_filtracao_m_h": 30, "altura_manometrica_m": 8,
                 "eficiencia_bomba": 0.6, "perimetro_borda_m": 22, "largura_deck_m": 1.0}

    def test_lago_31_86_volume_renovacao(self):
        r = B.naiade_dimensionamento(31.86, self.PREMISSAS)
        self.assertAlmostEqual(r["volume_m3"], 38.232)               # 31,86×1,2
        self.assertAlmostEqual(r["vazao_filtro_bomba_m3_h"], 6.372)  # 38,232/6
        self.assertAlmostEqual(r["area_filtrante_m2"], 0.2124)       # 6,372/30
        self.assertAlmostEqual(r["bordas_deck"]["area_deck_m2"], 22.0)
        self.assertIn("AUSENCIA_DECLARADA", r["norma_piscina_edicao"])
        self.assertEqual(r["veredito"], "SEM_VEREDITO_RT")
        self.assertTrue(r["seguranca_checklist_sem_veredito"])

    def test_sem_premissa_renovacao_recusa(self):
        p = dict(self.PREMISSAS)
        del p["tempo_renovacao_h"]
        with self.assertRaises(B.Recusa):
            B.naiade_dimensionamento(31.86, p)

    def test_eficiencia_acima_de_1_recusa_sem_clamp(self):
        with self.assertRaises(B.Recusa):
            B.naiade_dimensionamento(31.86, {**self.PREMISSAS, "eficiencia_bomba": 1.5})


class TestDeterminismo(unittest.TestCase):
    def test_prova_deterministica_e_serializavel(self):
        a = json.dumps(B.prova_kitnets_12x25(), sort_keys=True, ensure_ascii=False)
        b = json.dumps(B.prova_kitnets_12x25(), sort_keys=True, ensure_ascii=False)
        self.assertEqual(a, b)

    def test_ids_estaveis(self):
        r = B.flora_catalogo([{"nome": "a"}, {"nome": "b"}])
        self.assertEqual([e["id"] for e in r["especies"]], ["FLORA-ESP-01", "FLORA-ESP-02"])


if __name__ == "__main__":
    unittest.main()
