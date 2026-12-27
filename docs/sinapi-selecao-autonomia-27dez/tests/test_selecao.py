import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aurion_sinapi_selecao as sel


def cand(chave, codigo, descricao, unidade="m2", escore=1.0, tipo="composicao"):
    return {"chave": chave, "codigo": codigo, "tipo": tipo,
            "descricao": descricao, "unidade": unidade, "escore": escore,
            "tipo_compativel": True, "unidade_exata": True}


def reg(preco):
    return {"precos": {"sem_desoneracao": preco, "com_desoneracao": preco}}


PAREDE = {"id": "fam64-961927d835", "nome": "Parede vedação 14 cm (tipo)",
          "categoria": "composicao_direta", "unidade_elemento": "m2"}
CANDS_PAREDE = [
    cand("composicao:101159", "101159",
         "ALVENARIA DE VEDAÇÃO DE BLOCOS CERÂMICOS MACIÇOS DE 5X10X20CM "
         "(ESPESSURA 10CM) E ARGAMASSA COM PREPARO EM BETONEIRA. AF_05/2020"),
    cand("composicao:103324", "103324",
         "ALVENARIA DE VEDAÇÃO DE BLOCOS CERÂMICOS FURADOS NA VERTICAL DE "
         "14X19X39 CM (ESPESSURA 14 CM) E ARGAMASSA DE ASSENTAMENTO COM "
         "PREPARO EM BETONEIRA. AF_08/2026"),
    cand("composicao:103318", "103318",
         "ALVENARIA DE VEDAÇÃO DE BLOCOS VAZADOS DE CONCRETO DE 14X19X39 "
         "CM (ESPESSURA 14 CM) E ARGAMASSA COM PREPARO EM BETONEIRA. "
         "AF_08/2026"),
]
REGS_PAREDE = {"composicao:101159": reg("80.00"),
               "composicao:103324": reg("96.54"),
               "composicao:103318": reg("112.97")}


class TestSelecao(unittest.TestCase):
    def avaliar(self, ficha, cands):
        return {"total_candidatos": len(cands), "candidatos": cands}

    def test_parede_14cm_escolhe_103324_nao_topo_10cm(self):
        linha = sel.selecionar_ficha(PAREDE, self.avaliar(PAREDE, CANDS_PAREDE),
                                     REGS_PAREDE)
        self.assertEqual(linha["estado"], "selecionado_por_claude")
        self.assertEqual(linha["codigo"], "103324")
        self.assertEqual(linha["preco_unitario_rs"], "96.54")
        self.assertEqual((linha["uf"], linha["mes_base"], linha["regime"]),
                         ("MG", "2026-11", "sem_desoneracao"))
        self.assertFalse(linha["confirmado_rt"])
        self.assertIn("selo RT vazio 0/21", linha["rotulo"])

    def test_preco_nao_entra_no_escore(self):
        regs = {k: reg("999.99") for k in REGS_PAREDE}
        regs["composicao:103318"] = reg("1.00")
        linha = sel.selecionar_ficha(PAREDE, self.avaliar(PAREDE, CANDS_PAREDE),
                                     regs)
        self.assertEqual(linha["codigo"], "103324")

    def test_canaleta_sem_composicao_nao_seleciona(self):
        ficha = {"id": "vul-verga", "nome": "Verga / contraverga (vão)",
                 "categoria": "receita_a_montar", "unidade_elemento": "m"}
        cands = [cand("insumo:20211", "20211",
                      "VIGA APARELHADA 6 X 16 CM EM MACARANDUBA",
                      unidade="m", escore=0.6, tipo="insumo")]
        linha = sel.selecionar_ficha(ficha, self.avaliar(ficha, cands),
                                     {"insumo:20211": reg("58.86")})
        self.assertEqual(linha["estado"], "nao_selecionado")
        self.assertIn("coeficientes são do RT", linha["motivo"])

    def test_orcamento_ensaio_total_parcial_bdi_ausente(self):
        linhas = [sel.selecionar_ficha(PAREDE,
                                       self.avaliar(PAREDE, CANDS_PAREDE),
                                       REGS_PAREDE),
                  {"elemento_id": "vul-verga", "estado": "nao_selecionado",
                   "motivo": "receita do RT"}]
        orc = sel.orcamento_ensaio(linhas, [
            {"elemento_id": "fam64-961927d835", "quantidade": "98.24",
             "unidade": "m2"},
            {"elemento_id": "vul-verga", "quantidade": "4.40",
             "unidade": "m"}])
        self.assertEqual(orc["total_parcial_rs"], "9484.09")
        self.assertIsNone(orc["bdi"])
        self.assertIn("BDI ausente", orc["bdi_ausente_declarado"])
        self.assertEqual(orc["itens"][1]["estado"],
                         "sem_preco_ausencia_nomeada")
        self.assertIsNone(orc["itens"][1]["preco_unitario_rs"])

    def test_sem_preco_no_regime_nao_seleciona(self):
        regs = dict(REGS_PAREDE)
        regs["composicao:103324"] = {"precos": {"sem_desoneracao": None,
                                                "com_desoneracao": "94.33"}}
        linha = sel.selecionar_ficha(PAREDE, self.avaliar(PAREDE, CANDS_PAREDE),
                                     regs)
        self.assertEqual(linha["estado"], "nao_selecionado")

    def test_contradicao_simples_nao_pega_paralelo(self):
        ficha = {"id": "jup-interruptor-simples", "nome": "Interruptor simples",
                 "categoria": "insumo", "unidade_elemento": "un"}
        cands = [cand("insumo:38069", "38069",
                      "INTERRUPTOR SIMPLES + INTERRUPTOR PARALELO 10A "
                      "CONJUNTO PARA EMBUTIR", unidade="un", escore=0.925,
                      tipo="insumo"),
                 cand("insumo:38062", "38062",
                      "INTERRUPTOR SIMPLES 10A CONJUNTO PARA EMBUTIR",
                      unidade="un", escore=0.85, tipo="insumo")]
        regs = {"insumo:38069": reg("16.21"), "insumo:38062": reg("7.31")}
        linha = sel.selecionar_ficha(ficha, self.avaliar(ficha, cands), regs)
        self.assertEqual(linha["codigo"], "38062")

    def test_terreno_fora_da_lei_recusa_citando_lc156(self):
        sel.validar_terreno_golden()
        with self.assertRaises(sel.RecusaSelecao) as ctx:
            sel.validar_terreno_golden(uso="multifamiliar")
        self.assertIn("LC 156/2008 Anexo III", str(ctx.exception))
        with self.assertRaises(sel.RecusaSelecao):
            sel.validar_terreno_golden(uso="hotelaria")

    def test_resumo_selecionado_nao_e_confirmado(self):
        linhas = [{"estado": "selecionado_por_claude"},
                  {"estado": "nao_selecionado"},
                  {"estado": "nao_precificavel"}]
        r = sel.resumo(linhas)
        self.assertEqual(r["selecionado_por_claude"], "1/147")
        self.assertEqual(r["confirmado_rt"], "0/147")
        self.assertEqual(r["rt"], "0/21")


if __name__ == "__main__":
    unittest.main()
