#!/usr/bin/env python3
"""Testes do diff entre meses + prévia de virada SINAPI.

Fixture sintética rotulada (preço fictício, nunca sai na resposta) +
integração com o ZIP oficial real 11/2026 (auto-diff zero em MG,
recusa cross-UF). Prévia é dry-run: fila não muda.
"""
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurion_sinapi_api as api
import aurion_sinapi_diff as diffmod
import aurion_sinapi_uf as ufmod
from test_sinapi_api import zip_variante
from test_sinapi_uf import zip_fixture

HOJE = date(2026, 12, 27)
ZIP_OFICIAL = (Path(__file__).resolve().parents[2] /
               "kernel-federado-25dez-noite" / "sinapi" /
               "SINAPI-2026-11-formato-xlsx.zip")


def _reg(codigo, tipo, desc, un, sem, com, origem="C", pct="0"):
    return {"codigo": codigo, "tipo": tipo, "descricao": desc,
            "unidade": un,
            "precos": {"sem_desoneracao": sem, "com_desoneracao": com},
            "pct_as": {"sem_desoneracao": pct, "com_desoneracao": pct},
            "origem_preco": origem}


def _ingerida(mes, sha, registros, uf="MG", fonte="CAIXA SINAPI"):
    return {"manifesto": {"uf": uf, "mes": mes, "sha256": sha,
                          "fonte": fonte,
                          "layout_fingerprint": "fp1",
                          "localidade_coleta": "BELO HORIZONTE",
                          "encargos_sociais": {}},
            "registros": registros}


class TestDiffUnitario(unittest.TestCase):
    def setUp(self):
        self.antiga = _ingerida("2026-11", "a" * 64, {
            "composicao:8001": _reg("8001", "C", "ALVENARIA TESTE",
                                    "M2", "50.00", "45.00"),
            "insumo:9001": _reg("9001", "I", "BLOCO TESTE", "UN",
                                "2.50", None, origem="CR"),
            "insumo:9002": _reg("9002", "I", "CIMENTO TESTE", "KG",
                                "1.00", "1.00"),
            "insumo:9003": _reg("9003", "I", "AREIA TESTE", "M3",
                                None, None),
        })
        self.nova = _ingerida("2026-12", "b" * 64, {
            # subiu 10% sem, caiu 10% com, descrição mudou
            "composicao:8001": _reg("8001", "C", "ALVENARIA TESTE V2",
                                    "M2", "55.00", "40.50"),
            # perdeu preço sem (ausência, nunca -100%), ganhou com
            "insumo:9001": _reg("9001", "I", "BLOCO TESTE", "UN",
                                None, "2.75", origem="C"),
            # estável; 9003 saiu; 9004 entrou
            "insumo:9002": _reg("9002", "I", "CIMENTO TESTE", "KG",
                                "1.00", "1.00"),
            "insumo:9004": _reg("9004", "I", "CAL TESTE", "KG",
                                "0.80", "0.80"),
        })

    def test_transicoes_e_movimento_sem_preco(self):
        d = diffmod.diff_bases(self.antiga, self.nova)
        self.assertEqual(d["tipo_virada"], "mes_novo")
        self.assertEqual(d["codigos"]["entraram"]["total"], 1)
        self.assertEqual(d["codigos"]["sairam"]["total"], 1)
        self.assertEqual(d["codigos"]["comuns"], 3)
        self.assertEqual(d["descricao_mudou"]["total"], 1)
        self.assertEqual(d["origem_preco_mudou"]["total"], 1)
        sem = d["preco_por_regime"]["sem_desoneracao"]
        self.assertEqual(sem["perdeu_preco"]["total"], 1)
        self.assertEqual(sem["ganhou_preco"]["total"], 0)
        mov = sem["movimento"]
        self.assertEqual((mov["comparados"], mov["subiram"],
                          mov["estaveis"]), (2, 1, 1))
        self.assertEqual(mov["maiores_altas"][0]["variacao_pct"],
                         "10.00")
        com = d["preco_por_regime"]["com_desoneracao"]
        self.assertEqual(com["ganhou_preco"]["total"], 1)
        self.assertEqual(com["movimento"]["maiores_baixas"][0]
                         ["variacao_pct"], "-10.00")
        texto = json.dumps(d)
        for preco in ("50.00", "55.00", "2.50", "2.75"):
            self.assertNotIn(preco, texto)
        self.assertNotIn('"precos"', texto)

    def test_mesmo_arquivo_diff_zero_e_retificacao(self):
        d = diffmod.diff_bases(self.antiga, self.antiga)
        self.assertEqual(d["tipo_virada"], "mesmo_arquivo")
        self.assertEqual(d["codigos"]["entraram"]["total"], 0)
        self.assertEqual(d["preco_por_regime"]["sem_desoneracao"]
                         ["movimento"]["mediana_pct"], "0.00")
        ret = _ingerida("2026-11", "c" * 64, self.nova["registros"])
        d2 = diffmod.diff_bases(self.antiga, ret)
        self.assertEqual(d2["tipo_virada"], "retificacao_mesmo_mes")

    def test_recusas_uf_mes_fonte(self):
        with self.assertRaises(diffmod.RecusaDiff):
            diffmod.diff_bases(self.antiga,
                               _ingerida("2026-12", "b" * 64, {},
                                         uf="SP"))
        with self.assertRaises(diffmod.RecusaDiff):
            diffmod.diff_bases(self.nova, self.antiga)  # mês regride
        with self.assertRaises(diffmod.RecusaDiff):
            diffmod.diff_bases(self.antiga,
                               _ingerida("2026-12", "b" * 64, {},
                                         fonte="planilha qualquer"))

    def test_csv_sem_preco_com_secoes(self):
        csv_txt = diffmod.relatorio_virada_csv(
            diffmod.diff_bases(self.antiga, self.nova))
        self.assertIn("codigo_entraram", csv_txt)
        self.assertIn("perdeu_preco", csv_txt)
        self.assertIn("mediana_pct=", csv_txt)
        self.assertNotIn("55.00", csv_txt)


class TestServicoDiff(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.svc = api.ServicoSinapi(Path(self.tmp.name) / "dados",
                                     hoje=lambda: HOJE)

    def tearDown(self):
        self.svc.fechar()
        self.tmp.cleanup()

    def _ingerir(self, data):
        return self.svc.ingerir("SINAPI-2026-11-formato-xlsx.zip",
                                data, ufs=["MG", "SP"])

    def test_diff_uma_versao_recusa_e_previa_declara_ausencia(self):
        self._ingerir(zip_fixture())
        with self.assertRaises(api.RecusaAPI) as ctx:
            self.svc.diff("MG")
        self.assertEqual(ctx.exception.status, 409)
        p = self.svc.virada_previa("MG")
        self.assertIsNone(p["diff"])
        self.assertIn("primeira versão", p["diff_ausencia"])
        self.assertTrue(p["dry_run"])

    def test_diff_retificacao_e_previa_dry_run_nao_mexe_na_fila(self):
        v1 = self._ingerir(zip_fixture())
        # retificação: composição 8001 some, entra 8002
        v2 = self._ingerir(zip_variante(com_composicao=False))
        d = self.svc.diff("MG")
        self.assertEqual(d["tipo_virada"], "retificacao_mesmo_mes")
        self.assertEqual(d["versoes"],
                         {"de": v1["chave"], "para": v2["chave"]})
        chaves_sairam = [i["chave"]
                         for i in d["codigos"]["sairam"]["itens"]]
        self.assertIn("composicao:8001", chaves_sairam)
        self.assertNotIn('"precos"', json.dumps(d))
        # confirma vínculo na v2 (8002) e prevê voltar à v1: suspenderia
        csv_dec = (
            "elemento_id;decisao_rt;chave_escolhida;confirmado_por;"
            "regime;override;justificativa_rt;data_decisao\n"
            "fam64-961927d835;confirmar;composicao:8002;"
            "RT TESTE FICTICIO;sem_desoneracao;sim;"
            "especificacao de teste;2026-12-27\n")
        r = self.svc.decisoes("MG", csv_dec, aplicar=True)
        self.assertEqual(r["aplicadas"], 1, r)
        antes = self.svc.fila("MG").db.execute(
            "SELECT estado FROM fila WHERE "
            "elemento_id='fam64-961927d835'").fetchone()[0]
        p = self.svc.virada_previa("MG", para=v1["chave"])
        susp = p["impacto_fila_rt"]["suspensos_previstos"]
        self.assertEqual([s["elemento_id"] for s in susp],
                         ["fam64-961927d835"])
        depois = self.svc.fila("MG").db.execute(
            "SELECT estado FROM fila WHERE "
            "elemento_id='fam64-961927d835'").fetchone()[0]
        self.assertEqual(antes, depois)  # dry-run não suspendeu
        self.assertEqual(depois, "confirmado_vigente")
        csv_txt = self.svc.diff_csv("MG")
        self.assertIn("virada", csv_txt)
        self.assertNotIn("50.00", csv_txt)

    def test_versao_desconhecida_e_uf_nao_ingerida_recusam(self):
        self._ingerir(zip_fixture())
        with self.assertRaises(api.RecusaAPI):
            self.svc.diff("MG", de="2026-10-inexistente")
        with self.assertRaises(api.RecusaAPI):
            self.svc.virada_previa("AC")  # não ingerida na versão

    def test_http_rotas_leitura_com_papeis(self):
        self._ingerir(zip_fixture())
        self._ingerir(zip_variante(preco_mg="55.00"))
        srv = api.criar_servidor(self.svc, porta=0,
                                 tokens={"vt": "viewer"})
        porta = srv.server_address[1]
        threading.Thread(target=srv.serve_forever,
                         daemon=True).start()
        try:
            def req(rota, token=None):
                r = urllib.request.Request(
                    f"http://127.0.0.1:{porta}{rota}",
                    headers={"Authorization": f"Bearer {token}"}
                    if token else {})
                try:
                    with urllib.request.urlopen(r, timeout=5) as resp:
                        return resp.status, resp.read().decode()
                except urllib.error.HTTPError as e:
                    return e.code, e.read().decode()
            self.assertEqual(req("/v1/sinapi/diff?uf=MG")[0], 401)
            st, corpo = req("/v1/sinapi/diff?uf=MG", "vt")
            self.assertEqual(st, 200)
            d = json.loads(corpo)
            self.assertEqual(d["tipo_virada"],
                             "retificacao_mesmo_mes")
            mov = d["preco_por_regime"]["sem_desoneracao"]["movimento"]
            self.assertEqual(mov["maiores_altas"][0]["chave"],
                             "composicao:8001")
            self.assertEqual(mov["maiores_altas"][0]["variacao_pct"],
                             "10.00")
            self.assertNotIn("55.00", corpo)
            st, corpo = req("/v1/sinapi/virada-previa?uf=MG", "vt")
            self.assertEqual(st, 200)
            self.assertTrue(json.loads(corpo)["dry_run"])
            st, corpo = req("/v1/sinapi/diff.csv?uf=MG", "vt")
            self.assertEqual(st, 200)
            self.assertIn("secao;chave", corpo)
        finally:
            srv.shutdown()


@unittest.skipUnless(ZIP_OFICIAL.exists(),
                     "ZIP oficial SINAPI não está em disco")
class TestRealOficial(unittest.TestCase):
    def test_auto_diff_zero_mg_e_recusa_cross_uf(self):
        res = ufmod.ingerir_zip_ufs(
            ZIP_OFICIAL.name, ZIP_OFICIAL.read_bytes(),
            ufs=["MG", "SP"], hoje=HOJE)
        mg, sp = res["por_uf"]["MG"], res["por_uf"]["SP"]
        d = diffmod.diff_bases(mg, mg)
        self.assertEqual(d["tipo_virada"], "mesmo_arquivo")
        self.assertEqual(d["de"]["registros"], 15795)
        self.assertEqual(d["codigos"]["entraram"]["total"], 0)
        self.assertEqual(d["codigos"]["sairam"]["total"], 0)
        self.assertEqual(d["descricao_mudou"]["total"], 0)
        for reg in ("sem_desoneracao", "com_desoneracao"):
            mov = d["preco_por_regime"][reg]["movimento"]
            self.assertEqual(mov["subiram"], 0)
            self.assertEqual(mov["cairam"], 0)
            self.assertEqual(mov["mediana_pct"], "0.00")
            self.assertGreater(mov["comparados"], 10000)
        with self.assertRaises(diffmod.RecusaDiff):
            diffmod.diff_bases(mg, sp)


if __name__ == "__main__":
    unittest.main()
