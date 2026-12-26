#!/usr/bin/env python3
"""Rodada 25: acabamentos de parede no federado um GUID."""
import pathlib
import sys
import unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import acabamentos as ac
import familias
from comum import guid

AUS = "ausencia_declarada"


class TestAcabamentos(unittest.TestCase):
    def setUp(self):
        self.m = ac.modelo_caso_acabamentos()
        self.v = ac.vista_acabamentos(self.m)
        self.por = {i["nome"]: i for i in self.v["itens"]}

    def test_catalogo_92_com_8_acabamentos(self):
        cat = familias.catalogo()
        self.assertEqual(cat["total"], 140)  # +8 piso/teto r26 +8 esquadrias r27 +8 cobertura r28
        self.assertEqual(cat["novas_rodada25"], 8)
        nomes = {f["nome"] for f in cat["familias"]
                 if f["categoria"] == "acabamento"}
        self.assertEqual(len(nomes), 16)  # 8 parede r25 + 8 piso/teto r26
        for f in cat["familias"]:
            if f["categoria"] == "acabamento":
                self.assertEqual(set(f["dados_todos_modulos"]),
                                 set(familias.CAMPOS_TODOS_MODULOS))
                self.assertLess(f["triangulos_modelo_leve"],
                                f["triangulos_render"])

    def test_ceramica_conta_a_mao(self):
        # parede 3,6 m x faixa 1,5 m = 5,40 m2; peca 0,18 m2 -> 30
        p = self.por["ceramica-cozinha"]["parametros"]
        self.assertEqual(p["area_m2"], 5.4)
        self.assertEqual(p["pecas_sem_perda"], 30)
        self.assertEqual(self.v["perda_recorte_pct"], AUS)

    def test_nicho_ripado_rodape_pintura_a_mao(self):
        n = self.por["nicho-cozinha"]["parametros"]
        self.assertEqual((n["area_abertura_m2"], n["volume_m3"]),
                         (0.24, 0.024))
        r = self.por["ripado-cozinha"]["parametros"]
        # 1,20 x 2,80 = 3,36 m2; passo 0,08 -> 15 ripas
        self.assertEqual((r["area_m2"], r["ripas"]), (3.36, 15))
        rod = self.por["rodape-cozinha"]["parametros"]
        self.assertEqual((rod["comprimento_bruto_m"], rod["area_m2"]),
                         (3.6, 0.36))
        # pintura: parede 10,08 - ceramica 5,40 - ripado 3,36 = 1,32
        self.assertEqual(
            self.por["pintura-cozinha"]["parametros"]["area_m2"], 1.32)
        self.assertEqual(self.v["vaos_descontados_rodape"], AUS)
        self.assertEqual(self.v["especie_madeira_ripado"], AUS)

    def test_um_guid_hospedado_na_parede(self):
        parede_guid = guid("parede-cozinha")
        for i in self.v["itens"]:
            self.assertEqual(i["hospedeiro_guid"], parede_guid)
            self.assertIn(i["guid"], self.m.instancias)
        self.assertEqual(self.v["parede_guid"], parede_guid)

    def test_mover_nivel_propaga_ripado_e_pintura(self):
        antes = {n: guid(n) for n in ac.NOMES}
        r = ac.mover_nivel_acabamentos(self.m, "cobertura", 3.0)
        # ripado 1,20x3,00=3,60; pintura 10,80-5,40-3,60=1,80
        self.assertEqual(r["acabamentos"]["area_ripado_m2"], 3.6)
        self.assertEqual(r["acabamentos"]["area_pintura_m2"], 1.8)
        self.assertTrue(r["acabamentos"]["faixa_cabe_na_parede"])
        v = ac.vista_acabamentos(self.m)
        self.assertEqual([i["guid"] for i in v["itens"]],
                         [antes[n] for n in ac.NOMES])
        # faixa e rodape declarados nao mudam sozinhos
        por = {i["nome"]: i for i in v["itens"]}
        self.assertEqual(por["ceramica-cozinha"]
                         ["parametros"]["area_m2"], 5.4)
        self.assertEqual(por["rodape-cozinha"]
                         ["parametros"]["comprimento_bruto_m"], 3.6)

    def test_editar_faixa_recalcula_e_recusa_sem_clamp(self):
        v = ac.editar_faixa_ceramica(self.m, 1.2)
        por = {i["nome"]: i for i in v["itens"]}
        # 3,6x1,2=4,32 m2 -> 24 pecas; pintura 10,08-4,32-3,36=2,40
        self.assertEqual(por["ceramica-cozinha"]
                         ["parametros"]["pecas_sem_perda"], 24)
        self.assertEqual(por["pintura-cozinha"]
                         ["parametros"]["area_m2"], 2.4)
        with self.assertRaises(ValueError):
            ac.editar_faixa_ceramica(self.m, 3.0)  # parede 2,80
        with self.assertRaises(ValueError):
            ac.editar_faixa_ceramica(self.m, 0)

    def test_quantitativo_sem_preco_inventado(self):
        o = ac.vista_orcamento_acabamentos(self.m)
        self.assertEqual(len(o["quantitativo"]), 5)
        for item in o["quantitativo"]:
            self.assertEqual(item["preco"]["estado"], AUS)
            self.assertIsNone(item["preco"]["preco"])
        self.assertEqual(o["total_parcial"], AUS)
        self.assertEqual(o["total_geral"], AUS)
        self.assertEqual(o["bdi"], AUS)

    def test_adicionar_escopo_e_recusa_fora(self):
        inst = ac.adicionar_acabamento(
            self.m, "boiserie-parede", "boiserie-sala")
        self.assertEqual(inst["hospedeiro_guid"],
                         guid("parede-cozinha"))
        with self.assertRaises(ValueError):
            ac.adicionar_acabamento(self.m, "sofa", "sofa-x")

    def test_proxy_menor_que_render_separados(self):
        self.assertLess(self.v["triangulos_modelo_leve"],
                        self.v["triangulos_render"])
        # 120+90+180+60+40=490 leves; render somado a parte
        self.assertEqual(self.v["triangulos_modelo_leve"], 490)
        self.assertEqual(self.v["triangulos_render"],
                         24000 + 9000 + 30000 + 6000 + 4000)

    def test_matriz_e_ausencias(self):
        matriz = ac.matriz_par_a_par_acabamentos(self.m)
        self.assertEqual(len(matriz), 5)
        self.assertTrue(all(p["guid_no_modelo"] for p in matriz))
        for campo in ("material_marca", "argamassa_impermeabilizacao",
                      "compatibilidade_nicho_instalacoes_estrutura"):
            self.assertEqual(self.v[campo], AUS)

    def test_viewport_aba_acabamentos_sem_bastidor(self):
        import gerar_viewport as gv
        html = gv.HTML
        self.assertIn('data-aba="acabamentos"', html)
        self.assertIn("Acabamentos — parede", html)
        self.assertIn("cerâmica, nicho, ripado e rodapé", html)
        for proibido in ("Cartografia", "Instagram", "SINAPI"):
            self.assertNotIn(proibido, html)


if __name__ == "__main__":
    unittest.main(verbosity=2)
