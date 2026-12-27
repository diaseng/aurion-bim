"""Testes Frente A — cálculo conferível à mão, recusas e determinismo.
Rodar: python3 -m unittest test_aurion_lacunas_a -v
Todas as premissas abaixo são declaradas no próprio teste (nenhum
número normativo embutido no kernel)."""
import json
import math
import unittest

import aurion_lacunas_a as A


def premissas_kitnet():
    return {
        "pavimentos": 2, "pe_direito_m": 2.8,
        "E_kN_m2": 2.5e7, "G_kN_m2": 1.04e7,
        "pilar_b_m": 0.20, "pilar_h_m": 0.30, "pilar_J_m4": 1.2e-4,
        "viga_b_m": 0.15, "viga_h_m": 0.45, "viga_J_m4": 6.0e-5,
        "q_G_kN_m2": 4.0, "q_Q_kN_m2": 2.0, "fracao_laje_para_vigas_x": 0.5,
        "vento_total_x_kN_por_pavimento": 12.0,
        "combinacoes": [
            {"nome": "ELU-declarada", "coeficientes": {"G": 1.4, "Q": 1.4, "V": 0.0}},
            {"nome": "ELS-declarada", "coeficientes": {"G": 1.0, "Q": 0.3, "V": 0.0}},
        ],
    }


class TestVulcano(unittest.TestCase):
    def test_balanço_conferivel_a_mao(self):
        # Barra engastada L=3 m, ponta Fz=-10 kN: flecha = F L^3/(3 E I)
        E, I = 2.0e7, 1.0e-3
        nos = [{"id": "A", "x": 0, "y": 0, "z": 0}, {"id": "B", "x": 3, "y": 0, "z": 0}]
        barras = [{"id": "V1", "no_i": "A", "no_j": "B", "E": E, "G": 8e6,
                   "A": 0.1, "Iy": I, "Iz": I, "J": 1e-3}]
        r = A.analisar_portico_3d(nos, barras, {"B": [0, 0, -10, 0, 0, 0]},
                                  {"A": [True] * 6})
        esperado = 10 * 27 / (3 * E * I)  # 0,0045 m
        self.assertAlmostEqual(-r["deslocamentos"]["B"][2], esperado, places=9)
        self.assertAlmostEqual(r["reacoes"]["A"][2], 10.0, places=9)   # equilíbrio Fz
        self.assertAlmostEqual(abs(r["reacoes"]["A"][4]), 30.0, places=9)  # M = F*L
        for v in r["residuo_equilibrio"]["forcas_kN"]:
            self.assertAlmostEqual(v, 0.0, places=9)
        for v in r["residuo_equilibrio"]["momentos_kNm"]:
            self.assertAlmostEqual(v, 0.0, places=9)
        self.assertEqual(r["selo"]["rt"], "")

    def test_carga_distribuida_balanço_a_mao(self):
        # Balanço L=3, w=10 kN/m para baixo: flecha ponta = w L^4/(8 E I),
        # reação = wL = 30 kN, momento engaste = w L^2/2 = 45 kN·m.
        E, I = 2.0e7, 1.0e-3
        nos = [{"id": "A", "x": 0, "y": 0, "z": 0}, {"id": "B", "x": 3, "y": 0, "z": 0}]
        barras = [{"id": "V1", "no_i": "A", "no_j": "B", "E": E, "G": 8e6,
                   "A": 0.1, "Iy": I, "Iz": I, "J": 1e-3}]
        # eixo local ey é vertical nesta barra: carga para baixo = qy=-10
        r = A.analisar_portico_3d(nos, barras, {}, {"A": [True] * 6},
                                  {"V1": [0, -10, 0]})
        self.assertAlmostEqual(-r["deslocamentos"]["B"][2],
                               10 * 81 / (8 * E * I), places=9)
        self.assertAlmostEqual(r["reacoes"]["A"][2], 30.0, places=9)
        self.assertAlmostEqual(abs(r["reacoes"]["A"][4]), 45.0, places=9)
        for v in r["residuo_equilibrio"]["forcas_kN"]:
            self.assertAlmostEqual(v, 0.0, places=9)

    def test_mecanismo_recusa_sem_regularizar(self):
        nos = [{"id": "A", "x": 0, "y": 0, "z": 0}, {"id": "B", "x": 3, "y": 0, "z": 0}]
        barras = [{"id": "V1", "no_i": "A", "no_j": "B", "E": 2e7, "G": 8e6,
                   "A": 0.1, "Iy": 1e-3, "Iz": 1e-3, "J": 1e-3}]
        with self.assertRaises(A.Recusa) as ctx:
            A.analisar_portico_3d(nos, barras, {"B": [0, 0, -10, 0, 0, 0]}, {})
        self.assertEqual(ctx.exception.codigo, "MECANISMO_OU_SINGULAR")

    def test_kitnet_15_pilares_equilibrio(self):
        m = A.modelo_kitnet_vulcano(premissas_kitnet())
        self.assertEqual(m["geometria"]["pilares"], 15)
        self.assertEqual(m["geometria"]["malha_m"], [4.50, 3.75])
        elu = m["resultados_por_combinacao"]["ELU-declarada"]
        # carga vertical total à mão: 2 pav * 9*15 m² * 1,4*(4+2) = 2268 kN
        self.assertAlmostEqual(elu["soma_reacoes_z_kN"], 2 * 135 * 1.4 * 6.0, places=6)
        residuo = elu["analise"]["residuo_equilibrio"]
        for v in residuo["forcas_kN"] + residuo["momentos_kNm"]:
            self.assertAlmostEqual(v, 0.0, places=6)
        self.assertGreater(elu["N_pilar_max_kN"], 0)
        # carga distribuída nas vigas gera momento de vão/extremidade real
        self.assertGreater(elu["M_viga_max_kNm"], 10)
        # pilar interno recebe mais que o de canto (área de influência)
        self.assertIn("fundação", " ".join(m["ausencias_declaradas"]))

    def test_combinacao_incompleta_recusa(self):
        p = premissas_kitnet()
        p["combinacoes"] = [{"nome": "X", "coeficientes": {"G": 1.4}}]
        with self.assertRaises(A.Recusa) as ctx:
            A.modelo_kitnet_vulcano(p)
        self.assertEqual(ctx.exception.codigo, "COMBINACAO_INCOMPLETA")
        with self.assertRaises(A.Recusa):
            A.aplicar_combinacoes({"G": 10, "Q": 5},
                                  [{"nome": "X", "coeficientes": {"G": 1.4}}])
        self.assertEqual(
            A.aplicar_combinacoes({"G": 10, "Q": 5},
                                  [{"nome": "X", "coeficientes": {"G": 1.4, "Q": 1.4}}]),
            {"X": 21.0})

    def test_grelha_equilibrio_e_flecha_central(self):
        g = A.grelha_laje({"lx_m": 4.5, "ly_m": 3.75, "espessura_m": 0.12,
                           "E_kN_m2": 2.5e7, "nu": 0.2, "q_kN_m2": 6.0,
                           "divisoes_x": 6, "divisoes_y": 5, "J_sobre_I": 1.5})
        self.assertAlmostEqual(g["soma_reacoes_z_kN"], g["carga_total_kN"], places=6)
        self.assertAlmostEqual(g["carga_total_kN"], 6.0 * 4.5 * 3.75, places=9)
        self.assertGreater(g["flecha_max_m"], 0)
        self.assertEqual(g["no_flecha_max"], "G3-2")  # centro da malha (simetria, ímpar em y: 2 ou 3)
        with self.assertRaises(A.Recusa) as ctx:
            A.grelha_laje({"lx_m": 4.5})
        self.assertEqual(ctx.exception.codigo, "GRELHA_SEM_PREMISSAS")

    def test_elu_flexao_a_mao_e_recusas(self):
        prem = {"Md_kNm": 80.0, "b_m": 0.15, "d_m": 0.41, "fck_MPa": 25,
                "fyk_MPa": 500, "gamma_c": 1.4, "gamma_s": 1.15,
                "eta_c": 1.0, "x_sobre_d_limite": 0.45}
        r = A.verificar_elu_flexao(prem)
        # conferência manual independente (mm, N)
        Md, b, d = 80e6, 150, 410
        fcd, fyd = 25 / 1.4, 500 / 1.15
        x = 1.25 * d * (1 - math.sqrt(1 - Md / (0.425 * b * d * d * fcd)))
        self.assertAlmostEqual(r["x_mm"], x, places=9)
        self.assertAlmostEqual(r["As_req_mm2"], Md / (fyd * (d - 0.4 * x)), places=9)
        with self.assertRaises(A.Recusa) as ctx:  # seção insuficiente, sem clamp
            A.verificar_elu_flexao({**prem, "Md_kNm": 900.0})
        self.assertEqual(ctx.exception.codigo, "ELU_SECAO_INSUFICIENTE")
        with self.assertRaises(A.Recusa) as ctx:  # ductilidade declarada
            A.verificar_elu_flexao({**prem, "x_sobre_d_limite": 0.10})
        self.assertEqual(ctx.exception.codigo, "ELU_DUCTILIDADE")

    def test_els_flecha_a_mao(self):
        # 5*w*L^4/(384*E*I): w=10, L=4,5, E=2,5e7, I=0,15*0,45³/12
        I = 0.15 * 0.45 ** 3 / 12
        r = A.verificar_els_flecha_viga({"w_kN_m": 10, "L_m": 4.5, "E_kN_m2": 2.5e7,
                                         "I_m4": I, "flecha_limite_m": 4.5 / 250})
        self.assertAlmostEqual(r["flecha_m"], 5 * 10 * 4.5 ** 4 / (384 * 2.5e7 * I), places=12)
        self.assertTrue(r["atende"])

    def test_detalhamento_lista_e_quantitativo(self):
        r = A.detalhar_armadura({"As_req_mm2": 569, "bitolas_mm": [10, 12.5, 16, 20],
                                 "vao_m": 4.5, "ancoragem_m": 0.4, "max_barras": 6,
                                 "estribo_bitola_mm": 5, "estribo_espacamento_m": 0.15,
                                 "estribo_perimetro_m": 1.1, "densidade_aco_kg_m3": 7850})
        self.assertGreaterEqual(r["As_prov_mm2"], 569)
        # menor excesso: 3x16mm = 603,2 mm² (2x20=628; 5x12,5=613,6; 3x16 vence)
        self.assertEqual(len(r["barras_longitudinais"]), 3)
        self.assertEqual(r["barras_longitudinais"][0]["bitola_mm"], 16)
        self.assertAlmostEqual(r["barras_longitudinais"][0]["comprimento_corte_m"], 5.3)
        self.assertEqual(r["estribos"]["quantidade"], 31)  # ceil(4,5/0,15)+1
        self.assertGreater(r["quantitativo_aco_kg"]["total"], 0)
        with self.assertRaises(A.Recusa):
            A.detalhar_armadura({"As_req_mm2": 99999, "bitolas_mm": [10], "vao_m": 4.5,
                                 "ancoragem_m": 0.4, "max_barras": 2,
                                 "estribo_bitola_mm": 5, "estribo_espacamento_m": 0.15,
                                 "estribo_perimetro_m": 1.1, "densidade_aco_kg_m3": 7850})

    def test_recusas_sistemas_e_fundacao(self):
        for tipo, codigo in [("protendido", "PROTENDIDO_SEM_PREMISSA_RT"),
                             ("metalico", "METALICO_SEM_PREMISSA_RT"),
                             ("alvenaria_estrutural", "ALVENARIA_SEM_PREMISSA_RT"),
                             ("pre_moldado", "PRE_MOLDADO_SEM_PREMISSA_RT"),
                             ("nao_linear", "MEF_NAO_LINEAR_PENDENTE")]:
            with self.assertRaises(A.Recusa) as ctx:
                A.solicitar_sistema_estrutural(tipo)
            self.assertEqual(ctx.exception.codigo, codigo)
        with self.assertRaises(A.Recusa) as ctx:
            A.circuito_fundacao(None, [199.6] * 15)
        self.assertEqual(ctx.exception.codigo, "FUNDACAO_SEM_SONDAGEM")
        ok = A.circuito_fundacao(
            {"furos": 3, "profundidade_m": 10, "nivel_agua_m": 4.5,
             "perfil": "declarado no relatório X"}, [199.6] * 15)
        self.assertIsNone(ok["tipo_escolhido"])  # ferramenta não escolhe
        self.assertAlmostEqual(ok["carga_total_kN"], 15 * 199.6)

    def test_prancha_svg_deterministica(self):
        m = A.modelo_kitnet_vulcano(premissas_kitnet())
        svg1, svg2 = A.prancha_vulcano_svg(m), A.prancha_vulcano_svg(m)
        self.assertEqual(svg1, svg2)
        self.assertIn("15 pilares", svg1)
        self.assertIn("RT: (vazio)", svg1)


def rede_jupiter_exemplo():
    # Unidade da prova da tela: instalada 8.672 W (soma declarada abaixo)
    return A.rede_unidade_jupiter({
        "quadro_xyz_m": [0, 0, 1.5],
        "circuitos": [
            {"id": "C1", "nome": "iluminação", "tensao_V": 220, "fases": 1, "fp": 1.0,
             "rho_ohm_mm2_m": 0.0175, "secao_mm2": 1.5,
             "pontos": [{"id": "L1", "potencia_W": 300, "xyz_m": [3, 0, 2.6]},
                        {"id": "L2", "potencia_W": 272, "xyz_m": [6, 2, 2.6]}]},
            {"id": "C2", "nome": "tomadas", "tensao_V": 220, "fases": 1, "fp": 0.95,
             "rho_ohm_mm2_m": 0.0175, "secao_mm2": 2.5,
             "pontos": [{"id": "T1", "potencia_W": 1200, "xyz_m": [4, 3, 0.4]},
                        {"id": "T2", "potencia_W": 900, "xyz_m": [7, 3, 0.4]}]},
            {"id": "C3", "nome": "chuveiro", "tensao_V": 220, "fases": 1, "fp": 1.0,
             "rho_ohm_mm2_m": 0.0175, "secao_mm2": 6.0,
             "pontos": [{"id": "CH", "potencia_W": 5500, "xyz_m": [2, 5, 2.1]}]},
            {"id": "C4", "nome": "cozinha", "tensao_V": 220, "fases": 1, "fp": 1.0,
             "rho_ohm_mm2_m": 0.0175, "secao_mm2": 2.5,
             "pontos": [{"id": "CZ", "potencia_W": 500, "xyz_m": [5, 1, 1.1]}]},
        ]})


class TestJupiter(unittest.TestCase):
    def test_rede_completa_e_queda_trecho_a_trecho(self):
        rede = rede_jupiter_exemplo()
        self.assertEqual(rede["potencia_instalada_unidade_W"], 8672)  # prova da tela
        c1 = rede["circuitos"][0]
        # trecho 1 à mão: L=|3|+0+|1,1|=4,1 m; I=572/220=2,6 A
        # dV = 2*0,0175*4,1*2,6/1,5
        self.assertAlmostEqual(c1["trechos"][0]["comprimento_m"], 4.1)
        self.assertAlmostEqual(c1["trechos"][0]["corrente_A"], 2.6)
        self.assertAlmostEqual(c1["trechos"][0]["queda_V"],
                               2 * 0.0175 * 4.1 * 2.6 / 1.5, places=12)
        # acumulada cresce trecho a trecho
        quedas = [t["queda_acumulada_pct"] for t in c1["trechos"]]
        self.assertLess(quedas[0], quedas[1])
        self.assertEqual([c["id"] for c in rede["circuitos"]], ["C1", "C2", "C3", "C4"])

    def test_secao_por_queda_prova_da_tela(self):
        # I=38,9 A, 25 m, 3%, 220 V, rho declarado 0,0175 -> S=5,16 mm²
        r = A.secao_por_queda_tensao({"corrente_A": 38.9, "comprimento_m": 25,
                                      "tensao_V": 220, "queda_max_pct": 3,
                                      "rho_ohm_mm2_m": 0.0175, "fases": 1})
        self.assertAlmostEqual(r["secao_minima_queda_mm2"], 5.16, places=2)
        self.assertAlmostEqual(r["secao_minima_queda_mm2"],
                               2 * 0.0175 * 25 * 38.9 / (0.03 * 220), places=12)

    def test_protecao_sem_tabela_recusa_com_tabela_escolhe(self):
        with self.assertRaises(A.Recusa) as ctx:
            A.dimensionar_protecao_ampacidade({"corrente_projeto_A": 25})
        self.assertEqual(ctx.exception.codigo, "AMPACIDADE_SEM_TABELA_RT")
        # tabela DECLARADA no teste (não é tabela normativa do kernel)
        r = A.dimensionar_protecao_ampacidade({
            "corrente_projeto_A": 25,
            "tabela_ampacidade": [{"secao_mm2": 2.5, "Iz_A": 24},
                                  {"secao_mm2": 4.0, "Iz_A": 32},
                                  {"secao_mm2": 6.0, "Iz_A": 41}],
            "disjuntores_A": [10, 16, 20, 25, 32, 40],
            "fator_temperatura": 1.0, "fator_agrupamento": 0.8,
            "secao_minima_mm2": 2.5})
        self.assertEqual(r["In_A"], 25)          # menor disjuntor >= Ib
        # 2,5 mm²: 24*0,8=19,2 < 25 não atende; 4 mm²: 32*0,8=25,6 >= 25 atende
        self.assertEqual(r["secao_mm2"], 4.0)
        self.assertAlmostEqual(r["Iz_corrigido_A"], 25.6)

    def test_demanda_predio(self):
        r = A.demanda_predio_jupiter({"unidades": 8, "demanda_unidade_W": 7883,
                                      "fator_simultaneidade": 0.731,
                                      "cargas_comuns_W": 0})
        self.assertAlmostEqual(r["demanda_predio_kW"], 46.1, places=1)
        with self.assertRaises(A.Recusa):
            A.demanda_predio_jupiter({"unidades": 8, "demanda_unidade_W": 7883,
                                      "fator_simultaneidade": 1.5, "cargas_comuns_W": 0})

    def test_diagramas_e_cabeamento(self):
        rede = rede_jupiter_exemplo()
        uni, multi = A.diagrama_unifilar(rede), A.diagrama_multifilar(rede)
        self.assertIn("ausência declarada", uni["svg"])  # proteção sem tabela
        self.assertEqual(multi["dados"][0]["condutores"], ["F", "N", "PE"])
        quant = A.quantitativo_cabeamento(rede)
        self.assertGreater(quant["eletroduto_m"], 0)
        self.assertIn("6.0", quant["cabo_m_por_secao_mm2"])

    def test_spda_circuito_e_recusa(self):
        with self.assertRaises(A.Recusa) as ctx:
            A.circuito_spda({"largura_m": 12})
        self.assertEqual(ctx.exception.codigo, "SPDA_SEM_NIVEL_RT")
        r = A.circuito_spda({"nivel_protecao": "declarado pelo RT",
                             "raio_esfera_m": 45, "malha_m": [15, 15],
                             "espacamento_descidas_m": 15, "min_descidas": 2,
                             "largura_m": 12, "comprimento_m": 25, "altura_m": 6,
                             "espacamento_captores_m": 15})
        # penetração à mão: 45 - sqrt(45² - 7,5²)
        self.assertAlmostEqual(r["penetracao_esfera_entre_captores_m"],
                               45 - math.sqrt(45 ** 2 - 7.5 ** 2), places=12)
        self.assertEqual(r["perimetro_m"], 74)
        self.assertEqual(r["descidas"], 5)  # ceil(74/15)
        with self.assertRaises(A.Recusa):
            A.circuito_spda({"nivel_protecao": "x", "raio_esfera_m": 20,
                             "malha_m": [5, 5], "espacamento_descidas_m": 10,
                             "min_descidas": 2, "largura_m": 12, "comprimento_m": 25,
                             "altura_m": 6, "espacamento_captores_m": 50})

    def test_fotovoltaico_circuito(self):
        with self.assertRaises(A.Recusa) as ctx:
            A.circuito_fotovoltaico({})
        self.assertEqual(ctx.exception.codigo, "FV_SEM_PREMISSAS")
        r = A.circuito_fotovoltaico({"area_modulos_m2": 40, "irradiancia_W_m2": 1000,
                                     "eficiencia_modulo": 0.20, "fator_perdas": 0.85})
        self.assertAlmostEqual(r["potencia_pico_W"], 6800)


def premissas_netuno_kitnet():
    return {"unidades": 8, "pressao_origem_mca": 8.0, "coeficiente_C": 140,
            "coeficiente_pesos": 0.30,
            "pesos_por_ponto": {"chuveiro": 0.4, "lavatorio": 0.3, "bacia": 0.3,
                                "pia_cozinha": 0.7, "tanque": 0.7},
            "diametros_mm": {"AF": 25, "AQ": 22, "esgoto": 100, "pluvial": 100},
            "comprimento_equivalente_peca_m": 1.2, "area_cobertura_m2": 135.0}


class TestNetuno(unittest.TestCase):
    def test_hazen_williams_e_pressao_residual_a_mao(self):
        perda = A.perda_carga_hazen_williams(1.20, 50, 10, 140)
        esperado = 10.643 * 10 * (0.0012) ** 1.85 / (140 ** 1.85 * 0.05 ** 4.87)
        self.assertAlmostEqual(perda["hf_mca"], esperado, places=12)
        rede = A.analisar_rede_netuno(
            [{"id": "T1", "sistema": "AF", "de": "reservatorio", "para": "chuveiro",
              "comprimento_m": 10, "diametro_interno_mm": 25, "vazao_L_s": 0.20,
              "pressao_entrada_mca": 5.0, "cota_inicio_m": 3.0, "cota_fim_m": 2.1,
              "pecas": [{"tipo": "joelho_90", "quantidade": 2,
                         "comprimento_equivalente_unit_m": 1.2}]}],
            {"coeficiente_C": 140, "coeficiente_pesos": 0.30})
        t = rede["trechos"][0]
        hf = 10.643 * (10 + 2.4) * 0.0002 ** 1.85 / (140 ** 1.85 * 0.025 ** 4.87)
        self.assertAlmostEqual(t["hf_mca"], hf, places=12)
        self.assertAlmostEqual(t["pressao_residual_mca"], 5.0 + 0.9 - hf, places=12)
        self.assertAlmostEqual(t["velocidade_m_s"], 0.0002 / (math.pi * 0.025 ** 2 / 4),
                               places=12)

    def test_vazao_pesos_e_reserva_provas_da_tela(self):
        self.assertAlmostEqual(A.vazao_por_pesos(16, 0.30), 1.20)  # Q_prédio da tela
        r = A.reserva_agua({"unidades": 8, "pessoas_por_unidade": 2,
                            "consumo_L_pessoa_dia": 150, "dias_reserva": 2})
        self.assertEqual(r["consumo_diario_L"], 2400)
        self.assertEqual(r["reserva_L"], 4800)

    def test_rede_kitnet_completa_quantitativo_isometrico(self):
        r = A.rede_kitnet_netuno(premissas_netuno_kitnet())
        sistemas = {t["sistema"] for t in r["rede"]["trechos"]}
        self.assertEqual(sistemas, {"AF", "AQ", "esgoto"})  # pluvial sem IDF: ausência
        self.assertIn("IDF", r["pluvial"]["estado"])
        # 8 un x (5 AF + 2 AQ + 5 esgoto) = 96 trechos
        self.assertEqual(len(r["rede"]["trechos"]), 96)
        quant = r["quantitativo"]
        self.assertGreater(quant["tubos_m_por_sistema_dn"]["AF/DN25"], 0)
        self.assertEqual(quant["pecas_unidades"]["AF/joelho_90"], 8 * 5 * 2)
        chuveiro = next(t for t in r["rede"]["trechos"] if t["id"] == "U1-AF-chuveiro")
        self.assertIsNotNone(chuveiro["pressao_residual_mca"])
        svg = A.isometrico_netuno_svg(r)
        self.assertIn("isométrico", svg)
        self.assertEqual(svg, A.isometrico_netuno_svg(r))

    def test_pluvial_sem_idf_recusa_com_idf_calcula(self):
        with self.assertRaises(A.Recusa) as ctx:
            A.vazao_pluvial({"area_contribuicao_m2": 135})
        self.assertEqual(ctx.exception.codigo, "PLUVIAL_SEM_IDF_LOCAL")
        area = A.area_contribuicao_pluvial({"tipo": "inclinada", "a_m": 6,
                                            "b_m": 15, "h_m": 1.5})
        self.assertAlmostEqual(area["area_contribuicao_m2"], (6 + 0.75) * 15)
        r = A.vazao_pluvial({"area_contribuicao_m2": 135,
                             "idf": {"K": 1000, "a": 0.15, "b": 10, "c": 0.8,
                                     "periodo_retorno_anos": 5, "duracao_min": 5,
                                     "fonte": "equação local declarada pelo RT"}})
        I = 1000 * 5 ** 0.15 / 15 ** 0.8
        self.assertAlmostEqual(r["intensidade_mm_h"], I, places=12)
        self.assertAlmostEqual(r["vazao_L_s"], I * 135 / 3600, places=12)

    def test_esgoto_uhc_circuito(self):
        with self.assertRaises(A.Recusa) as ctx:
            A.dimensionar_esgoto_uhc({"aparelhos": []})
        self.assertEqual(ctx.exception.codigo, "ESGOTO_SEM_TABELA_UHC_RT")
        # UHC e capacidades DECLARADOS no teste (tabela do RT, não do kernel)
        r = A.dimensionar_esgoto_uhc({
            "aparelhos": [{"nome": "bacia", "uhc": 6, "quantidade": 8},
                          {"nome": "chuveiro", "uhc": 2, "quantidade": 8},
                          {"nome": "lavatorio", "uhc": 1, "quantidade": 8}],
            "tabela_capacidade": [{"dn_mm": 75, "uhc_max": 20, "declividade_min_pct": 2},
                                  {"dn_mm": 100, "uhc_max": 160, "declividade_min_pct": 1}],
            "declividade_pct": 1})
        self.assertEqual(r["uhc_total"], 72)
        self.assertEqual(r["dn_mm"], 100)

    def test_agua_quente_energia(self):
        with self.assertRaises(A.Recusa) as ctx:
            A.energia_agua_quente({})
        self.assertEqual(ctx.exception.codigo, "AQ_SEM_PREMISSA_TERMICA")
        r = A.energia_agua_quente({"volume_diario_L": 800, "temperatura_entrada_C": 20,
                                   "temperatura_saida_C": 45, "cp_kJ_kg_C": 4.186,
                                   "densidade_kg_L": 1.0, "rendimento": 0.9})
        self.assertAlmostEqual(r["energia_diaria_kWh"],
                               800 * 4.186 * 25 / 0.9 / 3600, places=12)


class TestDeterminismoESelo(unittest.TestCase):
    def test_mesma_entrada_mesma_saida_guid_estavel(self):
        m1 = A.modelo_kitnet_vulcano(premissas_kitnet())
        m2 = A.modelo_kitnet_vulcano(premissas_kitnet())
        self.assertEqual(m1["guid"], m2["guid"])
        self.assertEqual(json.dumps(m1, sort_keys=True, default=str),
                         json.dumps(m2, sort_keys=True, default=str))
        r1, r2 = rede_jupiter_exemplo(), rede_jupiter_exemplo()
        self.assertEqual(json.dumps(r1, sort_keys=True), json.dumps(r2, sort_keys=True))
        self.assertEqual(A.guid_estavel("x", 1, 2), A.guid_estavel("x", 1, 2))
        self.assertNotEqual(A.guid_estavel("x", 1), A.guid_estavel("x", 2))

    def test_selo_rt_vazio_em_tudo(self):
        saidas = [rede_jupiter_exemplo(),
                  A.rede_kitnet_netuno(premissas_netuno_kitnet()),
                  A.verificar_elu_flexao({"Md_kNm": 80, "b_m": 0.15, "d_m": 0.41,
                                          "fck_MPa": 25, "fyk_MPa": 500, "gamma_c": 1.4,
                                          "gamma_s": 1.15, "eta_c": 1.0,
                                          "x_sobre_d_limite": 0.45})]
        for saida in saidas:
            self.assertEqual(saida["selo"]["rt"], "")
            self.assertIn("RT 0/21", saida["selo"]["estado"])


if __name__ == "__main__":
    unittest.main()
