"""Testes Netuno OA — fluxo ambiente->pontos->rede->quantitativo,
fail-closed, clash, SINAPI sem preço, Lavras e determinismo.
Rodar: python3 -m unittest test_aurion_netuno_oa -v
Premissas de ensaio declaradas no módulo (fonte/data), não normativas."""
import json
import math
import unittest

import aurion_netuno_oa as N


class TestFluxoKitnets(unittest.TestCase):
    def test_demo_reconcilia_numero_um_por_vez(self):
        d = N.demo_kitnets()
        q = d["quantitativo"]
        # 8 un x 3 ambientes; 5 aparelhos/un = 40
        self.assertEqual(len(d["ambientes"]), 24)
        self.assertEqual(q["aparelhos"], 40)
        # pontos/un: AF 5 + AQ 2 + esgoto 5 = 12 -> 96 (frente-a: 96 trechos)
        self.assertEqual(q["pontos_total"], 96)
        self.assertEqual(q["pontos_por_sistema"],
                         {"AF": 40, "AQ": 16, "esgoto": 40})
        # trechos: 96 sub-ramais (1/ponto) + 64 ramais (8/un) = 160
        self.assertEqual((q["trechos"], q["ramais"], q["subramais"]),
                         (160, 64, 96))
        self.assertTrue(q["reconciliado"])
        # tubo por DN soma o total; peças somam o total
        self.assertAlmostEqual(sum(q["tubos_m_por_sistema_dn"].values()),
                               q["tubos_m_total"], places=6)
        self.assertEqual(sum(q["pecas_unidades"].values()), q["pecas_total"])
        self.assertEqual(q["tubos_m_total"], 532.0)
        self.assertEqual(q["pecas_total"], 472)
        self.assertEqual(d["selo"]["rt"], "")
        self.assertIn("RT 0/21", d["selo"]["estado"])

    def test_kit_reutilizavel_mesmo_aparelho_toda_unidade(self):
        d = N.demo_kitnets(2)
        chuveiros = [a for a in d["aparelhos"] if a["aparelho"] == "chuveiro"]
        self.assertEqual(len(chuveiros), 2)
        self.assertTrue(all(a["sistemas"] == ["AF", "AQ", "esgoto"]
                            for a in chuveiros))
        self.assertTrue(all(p["trecho_id"] for p in d["pontos"]))

    def test_pressao_residual_e_vazao_a_mao(self):
        d = N.demo_kitnets(1)
        # ramal AF banho: pesos 0,4+0,3+0,3=1,0 -> Q=0,30*sqrt(1)=0,30 L/s
        ramal = next(t for t in d["trechos"] if t["id"] == "UN1-BAN-AF-ramal")
        self.assertAlmostEqual(ramal["soma_pesos"], 1.0)
        self.assertAlmostEqual(ramal["vazao_l_s"], 0.30)
        # hf à mão: L real Manhattan (0,0,3)->(1,1,2,6)=2,4 m + 2 peças x 1,2
        comp = 2.4 + 2 * 1.2
        hf = 10.643 * comp * 0.0003 ** 1.85 / (140 ** 1.85 * 0.02 ** 4.87)
        self.assertAlmostEqual(ramal["comprimento_m"], 2.4)
        self.assertAlmostEqual(ramal["hf_mca"], hf, places=12)
        self.assertAlmostEqual(ramal["pressao_residual_mca"],
                               8.0 + (3.0 - 2.6) - hf, places=12)
        self.assertEqual(ramal["dn_mm"], 20.0)  # menor candidato que atende
        # sub-ramal chuveiro AQ: peso 0,4 -> Q=0,30*sqrt(0,4)
        sub = next(t for t in d["trechos"]
                   if t["id"] == "UN1-BAN-chuveiro-AQ-subramal")
        self.assertAlmostEqual(sub["vazao_l_s"], 0.30 * math.sqrt(0.4))
        # pressão propaga: entrada do sub-ramal = residual do ramal AQ
        ramal_aq = next(t for t in d["trechos"]
                        if t["id"] == "UN1-BAN-AQ-ramal")
        self.assertAlmostEqual(sub["pressao_entrada_mca"],
                               ramal_aq["pressao_residual_mca"])

    def test_esgoto_uhc_dn_premissa_declarada(self):
        d = N.demo_kitnets(1)
        # ramal banho: UHC 2+1+4=7 -> tabela ensaio: DN75 (máx 12, decl 1%)
        ramal = next(t for t in d["trechos"]
                     if t["id"] == "UN1-BAN-esgoto-ramal")
        self.assertEqual(ramal["uhc_total"], 7)
        self.assertEqual(ramal["dn_mm"], 75.0)
        self.assertIn("confirmação RT pendente",
                      ramal["estado_dimensionamento"])
        # bacia sozinha: 4 UHC -> DN50; lavatório: 1 -> DN40
        bacia = next(t for t in d["trechos"]
                     if t["id"] == "UN1-BAN-bacia-esgoto-subramal")
        self.assertEqual(bacia["dn_mm"], 50.0)

    def test_pluvial_sem_idf_ausencia_declarada_nao_numero(self):
        d = N.demo_kitnets(1)
        self.assertEqual(d["pluvial"]["recusa"], "PLUVIAL_SEM_IDF_LOCAL")
        self.assertIn("ausência declarada", d["pluvial"]["estado"])

    def test_pluvial_com_idf_declarada_calcula(self):
        r = N.dimensionar_pluvial({
            "fonte": "IDF local declarada pelo RT (ensaio)", "data": "2026-12-27",
            "area_contribuicao_m2": 135.0,
            "idf": {"K": 1000, "a": 0.15, "b": 10, "c": 0.8,
                    "periodo_retorno_anos": 5, "duracao_min": 5,
                    "fonte": "equação local declarada pelo RT"},
            "tabela_capacidade_pluvial": [
                {"dn_mm": 75, "vazao_max_l_s": 2.0},
                {"dn_mm": 100, "vazao_max_l_s": 6.0}]})
        intensidade = 1000 * 5 ** 0.15 / 15 ** 0.8
        self.assertAlmostEqual(r["intensidade_mm_h"], intensidade, places=12)
        self.assertAlmostEqual(r["vazao_l_s"], intensidade * 135 / 3600)
        self.assertEqual(r["dn_mm"], 100.0)

    def test_isometrico_prancha_svg_deterministico_com_selo(self):
        d = N.demo_kitnets(2)
        svg = d["isometrico_prancha_svg"]
        self.assertIn("isométrico", svg)
        self.assertIn("RT: (vazio)", svg)
        self.assertIn("QUANTITATIVO RECONCILIADO", svg)
        self.assertEqual(svg, N.demo_kitnets(2)["isometrico_prancha_svg"])


class TestFailClosed(unittest.TestCase):
    def test_sem_premissas_recusa_nomeada(self):
        amb = [N.Ambiente("UN1-BAN", "UN1", "banho", "banho")]
        pontos, _ = N.gerar_pontos(amb)
        trechos, nos = N.lancar_rede(amb, pontos)
        with self.assertRaises(N.Recusa) as ctx:
            N.dimensionar_rede(trechos, nos, {})
        self.assertEqual(ctx.exception.codigo, "NETUNO_OA_SEM_PREMISSAS")

    def test_premissa_sem_fonte_data_recusa(self):
        premissas = N.premissas_ensaio_kitnets()
        del premissas["fonte"]
        with self.assertRaises(N.Recusa) as ctx:
            N.executar_fluxo_oa(
                [N.Ambiente("UN1-BAN", "UN1", "banho", "banho")], premissas)
        self.assertEqual(ctx.exception.codigo, "PREMISSA_SEM_FONTE_DATA")

    def test_uhc_sem_tabela_recusa_sem_dn_inventado(self):
        premissas = N.premissas_ensaio_kitnets()
        premissas["tabela_capacidade_esgoto"] = []
        with self.assertRaises(N.Recusa) as ctx:
            N.executar_fluxo_oa(
                [N.Ambiente("UN1-BAN", "UN1", "banho", "banho")], premissas)
        self.assertEqual(ctx.exception.codigo, "ESGOTO_SEM_TABELA_UHC_RT")

    def test_peso_nao_declarado_recusa(self):
        premissas = N.premissas_ensaio_kitnets()
        del premissas["pesos_por_aparelho"]["chuveiro"]
        with self.assertRaises(N.Recusa) as ctx:
            N.executar_fluxo_oa(
                [N.Ambiente("UN1-BAN", "UN1", "banho", "banho")], premissas)
        self.assertEqual(ctx.exception.codigo, "PESO_SEM_PREMISSA_RT")

    def test_dn_sem_candidato_que_atenda_sem_clamp(self):
        premissas = N.premissas_ensaio_kitnets()
        premissas["velocidade_max_m_s"] = 0.01  # nenhum DN declarado atende
        with self.assertRaises(N.Recusa) as ctx:
            N.executar_fluxo_oa(
                [N.Ambiente("UN1-BAN", "UN1", "banho", "banho")], premissas)
        self.assertEqual(ctx.exception.codigo, "DN_SEM_CANDIDATO_QUE_ATENDA")

    def test_kit_desconhecido_recusa(self):
        with self.assertRaises(N.Recusa) as ctx:
            N.gerar_pontos([N.Ambiente("UN1-X", "UN1", "x", "garagem")])
        self.assertEqual(ctx.exception.codigo, "KIT_DESCONHECIDO")

    def test_quantitativo_adulterado_nao_reconcilia(self):
        amb = [N.Ambiente("UN1-BAN", "UN1", "banho", "banho")]
        pontos, aparelhos = N.gerar_pontos(amb)
        trechos, nos = N.lancar_rede(amb, pontos)
        dimensionados = N.dimensionar_rede(
            trechos, nos, N.premissas_ensaio_kitnets())
        with self.assertRaises(N.Recusa) as ctx:
            N.quantitativo_reconciliado(pontos, dimensionados[:-1], aparelhos)
        self.assertEqual(ctx.exception.codigo, "NAO_RECONCILIA")


class TestClashSinapiLavras(unittest.TestCase):
    def test_clash_nomeado_estrutura_e_eletrica(self):
        # pilar sobre o ramal AF do banho UN1; quadro elétrico idem AQ
        obstaculos = [
            {"id": "PILAR-01", "disciplina": "estrutura",
             "xyz_m": [0.5, 0.5, 2.8], "raio_m": 0.30},
            {"id": "QD-UN1", "disciplina": "eletrica",
             "xyz_m": [1.0, 1.0, 2.6], "raio_m": 0.20},
            {"id": "PILAR-LONGE", "disciplina": "estrutura",
             "xyz_m": [40.0, 40.0, 0.0], "raio_m": 0.30},
        ]
        d = N.demo_kitnets(1, obstaculos=obstaculos)
        clash = d["clash"]
        self.assertGreater(clash["total"], 0)
        self.assertGreater(clash["por_disciplina"]["estrutura"], 0)
        self.assertGreater(clash["por_disciplina"]["eletrica"], 0)
        self.assertTrue(all(c["obstaculo"] != "PILAR-LONGE"
                            for c in clash["clashes"]))
        self.assertTrue(all("não foi movido" in c["acao"]
                            for c in clash["clashes"]))

    def test_clash_disciplina_desconhecida_recusa(self):
        d = N.demo_kitnets(1)
        with self.assertRaises(N.Recusa):
            N.clash_trechos(d["nos"], d["trechos"],
                            [{"id": "X", "disciplina": "paisagismo",
                              "xyz_m": [0, 0, 0], "raio_m": 0.2}])

    def test_sinapi_candidato_sem_preco_inventado(self):
        d = N.demo_kitnets(1)
        sinapi = d["sinapi_candidatos"]
        self.assertEqual(sinapi["com_preco"], 0)
        self.assertTrue(all(f["preco_unitario_rs"] is None
                            for f in sinapi["fichas"]))
        self.assertTrue(all(f["criterio_selecao_muse"]
                            for f in sinapi["fichas"]))
        self.assertTrue(all("ausência nomeada" in f["estado"]
                            for f in sinapi["fichas"]))
        self.assertTrue(all("selo RT vazio 0/21" in f["rotulo"]
                            for f in sinapi["fichas"]))

    def test_sinapi_preco_fora_da_base_recusa_e_candidato_com_fonte_ok(self):
        q = N.demo_kitnets(1)["quantitativo"]
        item = next(iter(q["tubos_m_por_sistema_dn"]))
        chave = f"tubo {item}"
        with self.assertRaises(N.Recusa) as ctx:
            N.registrar_candidatos_sinapi(
                q, {chave: {"codigo": "1", "descricao": "x",
                            "fonte": "y", "data_base": "2026-11",
                            "preco_unitario_rs": 10.0}})
        self.assertEqual(ctx.exception.codigo, "SINAPI_PRECO_FORA_DO_MODULO")
        ok = N.registrar_candidatos_sinapi(
            q, {chave: {"codigo": "000000", "descricao": "declarado (ensaio)",
                        "fonte": "base oficial declarada", "data_base": "2026-11"}})
        ficha = next(f for f in ok["fichas"] if f["item"] == chave)
        self.assertIsNone(ficha["preco_unitario_rs"])
        self.assertEqual(ok["com_candidato_declarado"], 1)

    def test_lavras_12x25_multifamiliar_dentro_da_lei(self):
        r = N.validar_lote_lavras(12.0, 25.0, "multifamiliar")
        self.assertEqual(r["area_m2"], 300.0)
        self.assertIn("LC 156/2008", r["fonte"])
        # 10x20 multifamiliar recusa (mínimo 300 m²/12 m); unifamiliar passa
        with self.assertRaises(N.Recusa) as ctx:
            N.validar_lote_lavras(10.0, 20.0, "multifamiliar")
        self.assertEqual(ctx.exception.codigo, "LAVRAS_LOTE_ABAIXO_DO_MINIMO")
        self.assertEqual(
            N.validar_lote_lavras(10.0, 20.0,
                                  "residencial_popular_unifamiliar")["area_m2"],
            200.0)

    def test_determinismo_json_identico(self):
        a = json.dumps(N.demo_kitnets(2), sort_keys=True, ensure_ascii=False)
        b = json.dumps(N.demo_kitnets(2), sort_keys=True, ensure_ascii=False)
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
