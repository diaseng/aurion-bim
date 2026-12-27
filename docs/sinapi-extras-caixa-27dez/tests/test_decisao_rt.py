#!/usr/bin/env python3
"""Testes do circuito de decisão RT. Base sintética rotulada TESTE
(códigos/preços fictícios p/ provar o motor) + integração com o ZIP
oficial já em disco, quando presente. Nenhum preço de fixture é SINAPI
e nenhuma confirmação de teste é decisão de RT real."""
import csv
import io
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aurion_orcamento_pipeline as pipe
import aurion_sinapi_decisao_rt as dec
import aurion_sinapi_elementos as el
import aurion_sinapi_mapeamento as mapa

FICHAS = mapa.fichas_todas()
POR_ID = {f["id"]: f for f in FICHAS}
PAREDE = "fam64-961927d835"
PORTA = "arq-porta-giro-90"
TUBO = "net-tubo-agua-fria"
PONTO_LUZ = "jup-ponto-luz-teto"


def reg(codigo, tipo, descricao, unidade, sem="50.00", com="48.00"):
    return {"codigo": codigo, "tipo": tipo, "descricao": descricao,
            "unidade": unidade,
            "precos": {"sem_desoneracao": sem, "com_desoneracao": com}}


def base_teste():
    registros = {
        "composicao:8001": reg(
            "8001", "C",
            "ALVENARIA DE BLOCO CERAMICO DE VEDACAO COM ARGAMASSA TESTE",
            "M2"),
        "composicao:8002": reg(
            "8002", "C",
            "ALVENARIA DE BLOCO CERAMICO DE VEDACAO COM ARGAMASSA "
            "ESTRUTURAL TESTE", "M2"),  # exclusão presente
        "composicao:8003": reg(
            "8003", "C", "KIT PORTA DE MADEIRA COM BATENTE E FECHADURA "
            "TESTE", "UN", sem="900.00", com=None),  # sem preço com deson.
        "composicao:8010": reg(
            "8010", "C", "TUBO PVC SOLDAVEL AGUA FRIA 25MM TESTE", "M",
            sem="20.00", com="19.00"),
        "composicao:8011": reg(
            "8011", "C", "TUBO PVC SOLDAVEL AGUA FRIA 32MM TESTE", "M",
            sem="25.00", com="24.00"),
        "composicao:8012": reg(
            "8012", "C", "TUBO PVC SOLDAVEL AGUA FRIA 40MM TESTE", "M",
            sem="30.00", com="29.00"),
    }
    return {"registros": registros,
            "manifesto": {"arquivo": "TESTE-fixture.zip", "sha256": "0" * 64,
                          "bytes": 1, "fonte": "TESTE/FIXTURE",
                          "uf": "MG", "mes": "2026-11",
                          "layout_fingerprint": "teste",
                          "aviso": "fixture sintética, não é SINAPI"}}


def fila_sincronizada(tmp):
    ing = base_teste()
    indice = el.IndiceBase(ing["registros"])
    fila = el.FilaElementos(Path(tmp) / "fila.sqlite")
    fila.sincronizar_indexado(FICHAS, ing, indice)
    return ing, indice, fila


def csv_decisoes(linhas):
    """linhas: dicts parciais -> CSV fila v2 mínimo."""
    campos = ["elemento_id"] + dec.COLUNAS_DECISAO
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=campos, delimiter=";")
    w.writeheader()
    for l in linhas:
        w.writerow({c: l.get(c, "") for c in campos})
    return buf.getvalue()


def confirmar(eid, chave, **kw):
    d = {"elemento_id": eid, "decisao_rt": "confirmar",
         "chave_escolhida": chave, "confirmado_por": "RT TESTE FICTICIO",
         "regime": "sem_desoneracao", "override": "nao",
         "justificativa_rt": "especificação conferida no projeto TESTE",
         "data_decisao": "2026-12-27"}
    d.update(kw)
    return d


class TestImportarDecisoes(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ing, self.indice, self.fila = fila_sincronizada(self.tmp.name)

    def tearDown(self):
        self.fila.db.close()
        self.tmp.cleanup()

    def importar(self, linhas, aplicar=False):
        return dec.importar_decisoes_csv(
            csv_decisoes(linhas), FICHAS, self.ing, self.fila,
            self.indice, aplicar=aplicar)

    def test_dry_run_nao_grava_e_aplicar_grava(self):
        r = self.importar([confirmar(PAREDE, "composicao:8001")])
        self.assertEqual(r["erros"], [])
        self.assertEqual(r["aplicadas"], 0)
        self.assertEqual(self.fila.cobertura(FICHAS)["cobertura"], "0/147")
        r = self.importar([confirmar(PAREDE, "composicao:8001")],
                          aplicar=True)
        self.assertEqual(r["aplicadas"], 1)
        self.assertEqual(r["cobertura_depois"]["cobertura"], "1/147")
        self.assertTrue(r["auditoria_integra"])

    def test_atomico_erro_nada_grava(self):
        r = self.importar([confirmar(PAREDE, "composicao:8001"),
                           confirmar(PORTA, "composicao:9999")],
                          aplicar=True)
        self.assertEqual(len(r["erros"]), 1)
        self.assertEqual(r["aplicadas"], 0)
        self.assertEqual(self.fila.cobertura(FICHAS)["cobertura"], "0/147")

    def test_em_branco_nao_confirma_top1(self):
        r = self.importar([{"elemento_id": PAREDE}])
        self.assertEqual(r["em_branco_ignoradas"], 1)
        self.assertEqual(r["decisoes_validas"], 0)

    def test_gates_duros_exclusao_e_sem_preco_regime(self):
        r = self.importar([confirmar(PAREDE, "composicao:8002")])
        self.assertIn("exclusão", r["erros"][0]["erro"])
        r = self.importar([confirmar(PORTA, "composicao:8003",
                                     regime="com_desoneracao")])
        self.assertIn("sem preço", r["erros"][0]["erro"])

    def test_confirmar_exige_chave_regime_e_quem(self):
        for kw, trecho in [({"chave_escolhida": ""}, "chave_escolhida"),
                           ({"regime": ""}, "regime"),
                           ({"confirmado_por": ""}, "confirmado_por"),
                           ({"data_decisao": "2999-01-01"}, "futura")]:
            r = self.importar([confirmar(PAREDE, "composicao:8001", **kw)])
            self.assertIn(trecho, r["erros"][0]["erro"], kw)

    def test_ambiguo_sem_justificativa_recusa(self):
        # tubo: 3 variantes empatadas na fixture
        r = self.importar([confirmar(TUBO, "composicao:8010",
                                     justificativa_rt="")])
        self.assertIn("empatados", r["erros"][0]["erro"])

    def test_idempotente_e_divergente_recusa(self):
        self.importar([confirmar(PAREDE, "composicao:8001")], aplicar=True)
        r = self.importar([confirmar(PAREDE, "composicao:8001")],
                          aplicar=True)
        self.assertEqual(r["ja_aplicadas"], 1)
        self.assertEqual(r["aplicadas"], 0)
        r = self.importar([confirmar(PORTA, "composicao:8003")],
                          aplicar=True)
        self.assertEqual(r["aplicadas"], 1)
        r = self.importar([{"elemento_id": PORTA, "decisao_rt": "ausencia",
                            "confirmado_por": "RT TESTE",
                            "justificativa_rt": "mudei de ideia"}],
                          aplicar=True)
        self.assertIn("já tem vínculo", r["erros"][0]["erro"])

    def test_recusar_ausencia_receita_sem_precificar(self):
        r = self.importar([
            {"elemento_id": PORTA, "decisao_rt": "ausencia",
             "confirmado_por": "RT TESTE",
             "justificativa_rt": "porta sob encomenda, fora da base"},
            {"elemento_id": PONTO_LUZ, "decisao_rt": "receita",
             "confirmado_por": "RT TESTE",
             "justificativa_rt": "montar receita com coeficientes"}],
            aplicar=True)
        self.assertEqual(r["erros"], [])
        self.assertEqual(r["aplicadas"], 2)
        self.assertEqual(r["cobertura_depois"]["cobertura"], "0/147")
        estados = r["cobertura_depois"]["estados_fila"]
        self.assertEqual(estados.get("receita_rt"), 1)
        self.assertEqual(estados.get("recusado_rt"), 1)
        self.assertTrue(self.fila.verificar_auditoria())

    def test_repetido_e_desconhecido_e_vocabulario(self):
        r = self.importar([confirmar(PAREDE, "composicao:8001"),
                           confirmar(PAREDE, "composicao:8001")])
        self.assertTrue(all("repetido" in e["erro"] for e in r["erros"]))
        r = self.importar([confirmar("nao-existe", "composicao:8001")])
        self.assertIn("desconhecido", r["erros"][0]["erro"])
        r = self.importar([confirmar(PAREDE, "composicao:8001",
                                     decisao_rt="aprovar")])
        self.assertIn("vocabulário", r["erros"][0]["erro"])

    def test_csv_sem_cabecalho_recusa(self):
        with self.assertRaises(dec.RecusaDecisao):
            dec.importar_decisoes_csv("a;b\n1;2", FICHAS, self.ing,
                                      self.fila, self.indice)


class TestEspecificacaoEModelo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ing, self.indice, self.fila = fila_sincronizada(self.tmp.name)

    def tearDown(self):
        self.fila.db.close()
        self.tmp.cleanup()

    def test_filtro_especificacao_estreita_sem_confirmar(self):
        r = dec.filtrar_por_especificacao(POR_ID[TUBO], self.indice,
                                          ["25mm"])
        self.assertEqual(r["total_candidatos"], 3)
        self.assertEqual(r["apos_especificacao"], 1)
        self.assertEqual(r["veredito"], "unico_apos_especificacao")
        self.assertEqual(self.fila.cobertura(FICHAS)["cobertura"], "0/147")
        r = dec.filtrar_por_especificacao(POR_ID[TUBO], self.indice,
                                          ["110mm"])
        self.assertEqual(r["veredito"], "sem_candidato_para_especificacao")
        with self.assertRaises(dec.RecusaDecisao):
            dec.filtrar_por_especificacao(POR_ID[TUBO], self.indice, [])

    def test_quantidades_modelo_conta_un_e_ausencia_m(self):
        q = dec.quantidades_do_modelo([
            {"guid": "g1", "elemento_id": PORTA},
            {"guid": "g2", "elemento_id": PORTA},
            {"guid": "g3", "elemento_id": TUBO},  # m sem quantidade
            {"guid": "g4", "elemento_id": PAREDE, "quantidade": "46,71"},
        ], POR_ID)
        itens = {i["elemento_id"]: i for i in q["itens"]}
        self.assertEqual(itens[PORTA]["quantidade"], "2")
        self.assertEqual(itens[PAREDE]["quantidade"], "46.71")
        self.assertEqual(len(q["ausencias"]), 1)
        self.assertEqual(q["ausencias"][0]["elemento_id"], TUBO)

    def test_modelo_guid_duplicado_e_desconhecido_recusa(self):
        with self.assertRaises(dec.RecusaDecisao):
            dec.quantidades_do_modelo(
                [{"guid": "g1", "elemento_id": PORTA},
                 {"guid": "g1", "elemento_id": PORTA}], POR_ID)
        with self.assertRaises(dec.RecusaDecisao):
            dec.quantidades_do_modelo(
                [{"guid": "g1", "elemento_id": "xyz"}], POR_ID)

    def test_orcar_projeto_so_confirmado_precifica(self):
        dec.importar_decisoes_csv(
            csv_decisoes([confirmar(PAREDE, "composicao:8001")]),
            FICHAS, self.ing, self.fila, self.indice, aplicar=True)
        bdi = pipe.bdi_componentes(ac="0.04", df="0.01", r="0.01",
                                   sg="0.005", l="0.07", tributos="0.08")
        orc = dec.orcar_projeto(
            [{"guid": "g1", "elemento_id": PAREDE, "quantidade": 10},
             {"guid": "g2", "elemento_id": PORTA}],
            FICHAS, self.fila, self.ing, desonerado=False, bdi=bdi)
        self.assertEqual(orc["cobertura_itens"], "1/2 itens precificados")
        self.assertEqual(orc["subtotal_precificado"], "500.00")
        self.assertEqual(len(orc["ausencias_sem_preco"]), 1)
        self.assertEqual(orc["regime_declarado"], "sem_desoneracao")

    def test_progresso_por_prioridade(self):
        p = dec.progresso_fila(FICHAS, self.fila)
        self.assertEqual(p["cobertura"]["cobertura"], "0/147")
        self.assertEqual(p["por_prioridade"]["1"]["mapeaveis"], 33)
        self.assertIn("composicao_direta", p["por_categoria"])

    def test_exportar_fila_v2_sem_preco_com_colunas(self):
        avaliacoes = self.indice.avaliar_todas(FICHAS)
        texto = dec.exportar_fila_decisao_csv(avaliacoes, FICHAS)
        linhas = texto.splitlines()
        self.assertEqual(len(linhas), 112)  # 111 mapeáveis + cabeçalho
        self.assertIn("chave_escolhida", linhas[0])
        self.assertNotIn("50.00", texto)  # preço não entra na fila


class TestIntegracaoArquivoReal(unittest.TestCase):
    ZIP = (Path(__file__).resolve().parents[2] /
           "kernel-federado-25dez-noite" / "sinapi" /
           "SINAPI-2026-11-formato-xlsx.zip")

    @unittest.skipUnless(ZIP.exists(), "ZIP oficial não está em disco")
    def test_fila_real_v2_e_importacao_vazia_mantem_zero(self):
        ing = el.ingerir_zip_oficial(self.ZIP.name,
                                     self.ZIP.read_bytes(), uf="MG")
        indice = el.IndiceBase(ing["registros"])
        with tempfile.TemporaryDirectory() as tmp:
            fila = el.FilaElementos(Path(tmp) / "fila.sqlite")
            sinc = fila.sincronizar_indexado(FICHAS, ing, indice)
            texto = dec.exportar_fila_decisao_csv(sinc["avaliacoes"],
                                                  FICHAS)
            self.assertEqual(len(texto.splitlines()), 112)
            # importar a fila como exportada (tudo em branco): nada
            # confirma, cobertura real segue 0/147
            r = dec.importar_decisoes_csv(texto, FICHAS, ing, fila,
                                          indice, aplicar=True)
            self.assertEqual(r["aplicadas"], 0)
            self.assertEqual(r["em_branco_ignoradas"], 111)
            self.assertEqual(r["cobertura_depois"]["cobertura"], "0/147")
            # especificação real: tubo 25mm estreita os 691 candidatos
            f = dec.filtrar_por_especificacao(POR_ID[TUBO], indice,
                                              ["25mm"])
            self.assertGreater(f["total_candidatos"], 100)
            self.assertLess(f["apos_especificacao"],
                            f["total_candidatos"])
            fila.db.close()


if __name__ == "__main__":
    unittest.main()
