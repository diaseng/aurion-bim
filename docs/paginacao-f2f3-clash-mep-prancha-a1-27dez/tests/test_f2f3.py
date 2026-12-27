import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aurion_paginacao import RecusaPaginacao, modelo_golden, paginar
from aurion_paginacao_f2f3 import (detectar_clashes, fechar_f2f3, folha_a1,
                                   mep_golden, plano_cena_leve)


def mep(**kw):
    base = {"id": "MEP-X", "tipo": "caixa_passagem", "parede_id": "P-FRONTAL",
            "x_mm": 2850, "z_mm": 1100, "largura_mm": 100, "altura_mm": 100,
            "profundidade_mm": 60, "fonte": "premissa declarada de teste",
            "data": "2026-12-27", "furo_declarado": True,
            "detalhe_declarado": "detalhe declarado de teste"}
    base.update(kw)
    return base


class TestF2F3(unittest.TestCase):
    def test_golden_clash_contagem_a_mao(self):
        # À mão: CX-ELET-01 fura 1 inteiro (fiada 5 frontal);
        # ELET-VERT-01 sobe fiadas 1..5 = 5; HID-HORIZ-01 tem 1.600 mm
        # sobre inteiros de 400 mm na fiada 2 dos fundos = 4;
        # PONTO-HID-01 fura 1 inteiro (fiada 2 lateral E).
        # Total 11 interseções; blocos furados únicos 10 (caixa e
        # eletroduto furam o mesmo inteiro da fiada 5, sem se sobrepor).
        r = fechar_f2f3()
        self.assertEqual(r["resumo_clash"]["interseccoes_mep_bloco"], 11)
        self.assertEqual(r["resumo_clash"]["blocos_furados_contados"], 10)
        self.assertEqual(r["resumo_clash"]["bloqueantes"], 0)
        por_mep = {}
        for c in r["clashes"]:
            por_mep[c["mep_id"]] = por_mep.get(c["mep_id"], 0) + 1
        self.assertEqual(por_mep, {"CX-ELET-01": 1, "ELET-VERT-01": 5,
                                   "HID-HORIZ-01": 4, "PONTO-HID-01": 1})

    def test_quantitativo_inalterado_e_reconciliado(self):
        r = fechar_f2f3()
        self.assertEqual(r["total_blocos"], 1274)
        self.assertEqual(r["quantitativo_por_tipo"],
                         {"canaleta": 11, "inteiro": 1193, "meio": 70})
        self.assertEqual(r["hash_modelo_f1"],
                         "ae46ddf7b98662a36e16dd9868aa3619588161ecaba9c469faa9cbb3f65c1171")
        self.assertEqual(r["sinapi"]["cobertura_confirmada"], "0/147")
        self.assertFalse(r["sinapi"]["precifica"])

    def test_furo_nao_declarado_bloqueia_nomeando_fiada(self):
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f2f3(meps=[mep(furo_declarado=False)])
        self.assertIn("P-FRONTAL", str(cm.exception))
        self.assertIn("fiada 5", str(cm.exception))

    def test_detalhe_nao_declarado_bloqueia(self):
        with self.assertRaises(RecusaPaginacao):
            fechar_f2f3(meps=[mep(detalhe_declarado="")])

    def test_clash_canaleta_verga_bloqueia(self):
        # Caixa sobre a canaleta da verga da janela (fiada 10, 4.200..5.800)
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f2f3(meps=[mep(x_mm=4600, z_mm=2050)])
        self.assertIn("canaleta", str(cm.exception))

    def test_clash_abertura_bloqueia(self):
        # Dentro do vão da janela (4.400..5.600 x 1.000..2.000)
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f2f3(meps=[mep(x_mm=4900, z_mm=1400)])
        self.assertIn("JANELA-01", str(cm.exception))

    def test_mep_sobre_mep_bloqueia(self):
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f2f3(meps=[mep(), mep(id="MEP-Y", x_mm=2900)])
        self.assertIn("MEP×MEP", str(cm.exception))

    def test_diametro_maior_que_espessura_recusa(self):
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f2f3(meps=[mep(profundidade_mm=150)])
        self.assertIn("140", str(cm.exception))

    def test_mep_sem_fonte_ou_fora_da_parede_ou_guid_divergente(self):
        with self.assertRaises(RecusaPaginacao):
            fechar_f2f3(meps=[mep(fonte="")])
        with self.assertRaises(RecusaPaginacao):
            fechar_f2f3(meps=[mep(x_mm=7950)])
        with self.assertRaises(RecusaPaginacao):
            fechar_f2f3(meps=[mep(parede_guid="00000000-0000-0000-0000-000000000000")])

    def test_folha_a1_selo_generico_caixa_vazia(self):
        f = folha_a1()
        self.assertEqual((f["formato"], f["largura_mm"], f["altura_mm"]),
                         ("A1", 841, 594))
        self.assertIn("GENÉRICO DECLARADO", f["selo"])
        self.assertIn("NÃO APROVADO", f["prefeitura"])
        self.assertEqual(f["rt"], "")
        r = fechar_f2f3()
        self.assertEqual(r["rt_cobertura"], "0/21")

    def test_folha_recusas(self):
        for mut in ({"formato": "A3", "largura_mm": 420, "altura_mm": 297},
                    {"escala_elevacoes": "1:50"},
                    {"selo": "modelo oficial da prefeitura"},
                    {"rt": "Fulano CREA 123"},
                    {"protocolo": "123/2026"},
                    {"prefeitura": "APROVADO"}):
            folha = folha_a1(); folha.update(mut)
            with self.assertRaises(RecusaPaginacao, msg=str(mut)):
                fechar_f2f3(folha=folha)

    def test_cena_leve_medida_no_dado(self):
        pacote = paginar(modelo_golden())
        cena = plano_cena_leve(pacote)
        self.assertEqual(cena["draw_calls_ingenuo"], 1274)
        self.assertEqual(cena["draw_calls_instanciado"], 3)
        self.assertEqual(cena["triangulos_proxy"], 1274 * 12)
        self.assertIn("NÃO MEDIDO", cena["fps"])
        # Culling só frontal: desenha 236, quantitativo segue 1.274
        recorte = plano_cena_leve(pacote, paredes_visiveis={"P-FRONTAL"})
        self.assertEqual(recorte["visiveis_no_recorte"], 236)
        self.assertEqual(recorte["total_blocos"], 1274)

    def test_terreno_e_preco_herdados_da_f1(self):
        modelo = modelo_golden(); modelo["uso"] = "multifamiliar"
        with self.assertRaises(RecusaPaginacao) as cm:
            fechar_f2f3(modelo=modelo)
        self.assertIn("LC 156/2008", str(cm.exception))
        modelo = modelo_golden(); modelo["preco"] = 100
        with self.assertRaises(RecusaPaginacao):
            fechar_f2f3(modelo=modelo)

    def test_hash_estavel_e_sensivel(self):
        a, b = fechar_f2f3(), fechar_f2f3()
        self.assertEqual(a["hash_f2f3"], b["hash_f2f3"])
        meps = copy.deepcopy(mep_golden())
        meps[0]["x_mm"] += 400  # caixa muda de bloco: hash muda
        self.assertNotEqual(fechar_f2f3(meps=meps)["hash_f2f3"],
                            a["hash_f2f3"])


if __name__ == "__main__":
    unittest.main()
