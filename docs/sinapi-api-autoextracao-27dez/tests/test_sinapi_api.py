#!/usr/bin/env python3
"""Testes da API local de autoextração SINAPI.

Fixture sintética rotulada (3 UFs, preço fictício) + integração com o
ZIP oficial real 11/2026 em disco (27 UFs, contagens conferidas, sem
tabela de preços em resposta alguma)."""
import io
import json
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
import zipfile
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import aurion_sinapi_api as api
from test_sinapi_uf import _composicoes, _insumos, _xlsx, zip_fixture

HOJE = date(2026, 12, 27)
ZIP_OFICIAL = (Path(__file__).resolve().parents[2] /
               "kernel-federado-25dez-noite" / "sinapi" /
               "SINAPI-2026-11-formato-xlsx.zip")


def zip_variante(*, preco_mg="50.00", com_composicao=True,
                 cabecalho_insumo="Classificação"):
    ins_sem, ins_com = _insumos("sem"), _insumos("com")
    ins_sem[7][0] = ins_com[7][0] = cabecalho_insumo
    comp_sem, comp_com = _composicoes("sem"), _composicoes("com")
    for comp in (comp_sem, comp_com):
        comp[8][6] = preco_mg
        if not com_composicao:
            comp[8] = ["Teste", "8002", "OUTRO SERVICO TESTE", "M2",
                       "10.00", "0", "10.00", "0", "10.00", "0"]
    abas = [("ISD", ins_sem), ("ICD", ins_com),
            ("CSD", comp_sem), ("CCD", comp_com)]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("SINAPI_Referência_2026_11.xlsx", _xlsx(abas))
    return buf.getvalue()


class ServicoBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.svc = api.ServicoSinapi(Path(self.tmp.name) / "dados",
                                     hoje=lambda: HOJE)

    def tearDown(self):
        self.svc.fechar()
        self.tmp.cleanup()

    def ingerir_fixture(self, **kw):
        return self.svc.ingerir(
            "SINAPI-2026-11-formato-xlsx.zip", zip_fixture(),
            ufs=["MG", "SP"], **kw)


class TestServico(ServicoBase):
    def test_ingestao_status_sem_tabela_de_precos(self):
        r = self.ingerir_fixture()
        self.assertEqual(r["resultado"], "ingerido")
        self.assertEqual(r["mes"], "2026-11")
        texto = json.dumps(r) + json.dumps(self.svc.status()) + \
            json.dumps(self.svc.ufs())
        self.assertNotIn('"precos"', texto)
        self.assertNotIn("50.00", texto)   # preço da fixture não vaza
        st = self.svc.status()
        self.assertEqual(st["cobertura_confirmada_por_uf"]["MG"],
                         "0/147")
        self.assertEqual(st["cobranca"], "off")

    def test_idempotente_e_expansao_de_ufs(self):
        self.ingerir_fixture()
        r = self.ingerir_fixture()
        self.assertEqual(r["resultado"], "no_op_idempotente")
        r2 = self.svc.ingerir("SINAPI-2026-11-formato-xlsx.zip",
                              zip_fixture(), ufs=["AC"])
        self.assertEqual(r2["resultado"], "ingerido")
        self.assertEqual(sorted(r2["ufs"]), ["AC", "MG", "SP"])
        self.assertEqual(len(self.svc.registro["versoes"]), 1)

    def test_layout_mudou_recusa_antes_de_gravar(self):
        self.ingerir_fixture()
        ativa = self.svc.registro["ativa"]
        with self.assertRaises(api.RecusaAPI) as ctx:
            self.svc.ingerir("SINAPI-2026-11-formato-xlsx.zip",
                             zip_variante(cabecalho_insumo="Classe"),
                             ufs=["MG"])
        self.assertEqual(ctx.exception.status, 409)
        self.assertIn("layout mudou", str(ctx.exception))
        self.assertEqual(self.svc.registro["ativa"], ativa)
        r = self.svc.ingerir("SINAPI-2026-11-formato-xlsx.zip",
                             zip_variante(cabecalho_insumo="Classe"),
                             ufs=["MG"], aceitar_layout_novo=True)
        self.assertEqual(r["resultado"], "ingerido")

    def test_fonte_nao_caixa_e_zip_invalido_recusam(self):
        with self.assertRaises(api.RecusaAPI):
            self.svc.ingerir("x.zip", b"nao e zip", ufs=["MG"])
        with self.assertRaises(api.RecusaAPI):
            self.svc.ingerir("SINAPI-2026-11.zip", zip_fixture(),
                             ufs=["MG"], fonte="planilha qualquer")

    def test_decisao_orcamento_e_retificacao_suspende(self):
        self.ingerir_fixture()
        csv_dec = (
            "elemento_id;decisao_rt;chave_escolhida;confirmado_por;"
            "regime;override;justificativa_rt;data_decisao\n"
            "fam64-961927d835;confirmar;composicao:8001;"
            "RT TESTE FICTICIO;sem_desoneracao;nao;"
            "especificacao de teste;2026-12-27\n")
        dry = self.svc.decisoes("MG", csv_dec, aplicar=False)
        self.assertEqual(dry["aplicadas"], 0)
        self.assertEqual(dry["cobertura_depois"]["cobertura"], "0/147")
        apl = self.svc.decisoes("MG", csv_dec, aplicar=True)
        self.assertEqual(apl["aplicadas"], 1)
        self.assertEqual(apl["cobertura_depois"]["cobertura"], "1/147")
        orc = self.svc.orcamento({
            "uf": "MG", "regime": "sem_desoneracao",
            "bdi": {"ac": "0.04", "l": "0.07", "tributos": "0.08"},
            "elementos": [{"guid": "g1",
                           "elemento_id": "fam64-961927d835",
                           "quantidade": 10},
                          {"guid": "g2",
                           "elemento_id": "arq-porta-giro-90"}]})
        self.assertEqual(orc["cobertura_itens"],
                         "1/2 itens precificados")
        self.assertEqual(orc["subtotal_precificado"], "500.00")
        self.assertEqual(len(orc["ausencias_sem_preco"]), 1)
        # Retificação: código confirmado some -> suspenso, sem preço.
        r = self.svc.ingerir("SINAPI-2026-11-formato-xlsx.zip",
                             zip_variante(com_composicao=False),
                             ufs=["MG", "SP"])
        self.assertTrue(r["retificacao"])
        susp = r["vinculo_147_por_uf"]["MG"]["revalidacao"]["suspensos"]
        self.assertEqual([s["elemento_id"] for s in susp],
                         ["fam64-961927d835"])
        orc2 = self.svc.orcamento({
            "uf": "MG", "regime": "sem_desoneracao",
            "bdi": {"ac": "0.04"},
            "elementos": [{"guid": "g1",
                           "elemento_id": "fam64-961927d835",
                           "quantidade": 10}]})
        self.assertEqual(orc2["cobertura_itens"],
                         "0/1 itens precificados")
        self.assertEqual(orc2["subtotal_precificado"], "0.00")

    def test_orcamento_exige_uf_regime_bdi_declarados(self):
        self.ingerir_fixture()
        base = {"elementos": [{"guid": "g",
                               "elemento_id": "arq-porta-giro-90"}]}
        for payload in (dict(base),
                        dict(base, uf="MG"),
                        dict(base, uf="MG", regime="sem_desoneracao"),
                        dict(base, uf="AC", regime="sem_desoneracao",
                             bdi={"ac": "0.04"})):
            with self.assertRaises(api.RecusaAPI):
                self.svc.orcamento(payload)

    def test_inbox_idempotente_e_recusa_nomeada(self):
        inbox = Path(self.tmp.name) / "dados" / "inbox"
        (inbox / "SINAPI-2026-11-formato-xlsx.zip").write_bytes(
            zip_fixture())
        (inbox / "lixo.zip").write_bytes(b"lixo")
        r = self.svc.processar_inbox(ufs=["MG"])
        por_arquivo = {p["arquivo"]: p for p in r["processados"]}
        self.assertEqual(
            por_arquivo["SINAPI-2026-11-formato-xlsx.zip"]["resultado"],
            "ingerido")
        self.assertEqual(por_arquivo["lixo.zip"]["resultado"],
                         "recusado")
        r2 = self.svc.processar_inbox(ufs=["MG"])
        self.assertEqual(
            {p["arquivo"]: p for p in r2["processados"]}
            ["SINAPI-2026-11-formato-xlsx.zip"]["resultado"],
            "no_op_idempotente")

    def test_restart_rele_versao_ativa_do_disco(self):
        self.ingerir_fixture()
        self.svc.fechar()
        svc2 = api.ServicoSinapi(Path(self.tmp.name) / "dados",
                                 hoje=lambda: HOJE)
        try:
            self.assertEqual(svc2.status()["mes_base"], "2026-11")
            fila = svc2.fila_csv("MG")
            self.assertEqual(len(fila.splitlines()) - 1, 111)
            self.assertNotIn("50.00", fila)
        finally:
            svc2.fechar()
            self.svc = api.ServicoSinapi(Path(self.tmp.name) / "dados",
                                         hoje=lambda: HOJE)

    def test_atualizacao_gatilhos_e_cron_nao_instalado(self):
        self.ingerir_fixture()
        at = self.svc.atualizacao()
        self.assertEqual(at["gatilhos"], [])
        self.assertEqual(
            [t["data"] for t in at["proximas_tentativas"]],
            ["2027-01-10", "2027-01-13", "2027-01-16"])
        self.assertIn("não instalado", at["cron"])


class TestHTTP(ServicoBase):
    def setUp(self):
        super().setUp()
        self.srv = api.criar_servidor(
            self.svc, porta=0,
            tokens={"tok-viewer": "viewer", "tok-editor": "editor"})
        self.porta = self.srv.server_address[1]
        self.thread = threading.Thread(target=self.srv.serve_forever,
                                       daemon=True)
        self.thread.start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def req(self, metodo, rota, *, token=None, corpo=None,
            tipo="application/json"):
        r = urllib.request.Request(
            f"http://127.0.0.1:{self.porta}{rota}", method=metodo,
            data=corpo)
        if token:
            r.add_header("Authorization", f"Bearer {token}")
        if corpo is not None:
            r.add_header("Content-Type", tipo)
        try:
            with urllib.request.urlopen(r, timeout=10) as resp:
                return resp.status, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode()

    def test_fluxo_http_com_papeis(self):
        self.assertEqual(self.req("GET", "/healthz")[0], 200)
        self.assertEqual(
            self.req("GET", "/v1/sinapi/status")[0], 401)
        self.assertEqual(self.req(
            "POST", "/v1/sinapi/ingestoes?ufs=MG,SP&"
            "nome=SINAPI-2026-11-formato-xlsx.zip",
            token="tok-viewer", corpo=zip_fixture(),
            tipo="application/zip")[0], 403)
        status, corpo = self.req(
            "POST", "/v1/sinapi/ingestoes?ufs=MG,SP&"
            "nome=SINAPI-2026-11-formato-xlsx.zip",
            token="tok-editor", corpo=zip_fixture(),
            tipo="application/zip")
        self.assertEqual(status, 201, corpo)
        self.assertNotIn("50.00", corpo)
        status, corpo = self.req(
            "POST", "/v1/sinapi/ingestoes?ufs=MG,SP&"
            "nome=SINAPI-2026-11-formato-xlsx.zip",
            token="tok-editor", corpo=zip_fixture(),
            tipo="application/zip")
        self.assertEqual(status, 200)  # no-op idempotente
        self.assertIn("no_op_idempotente", corpo)
        status, corpo = self.req("GET", "/v1/sinapi/status",
                                 token="tok-viewer")
        self.assertEqual(json.loads(corpo)["mes_base"], "2026-11")
        status, corpo = self.req("GET", "/v1/sinapi/fila-rt?uf=MG",
                                 token="tok-viewer")
        self.assertEqual(status, 200)
        self.assertEqual(len(corpo.splitlines()) - 1, 111)
        status, corpo = self.req(
            "POST", "/v1/sinapi/orcamentos", token="tok-editor",
            corpo=json.dumps({
                "uf": "MG", "regime": "sem_desoneracao",
                "bdi": {"ac": "0.04"},
                "elementos": [{"guid": "g",
                               "elemento_id": "arq-porta-giro-90"}]}
            ).encode())
        self.assertEqual(status, 200, corpo)
        self.assertIn("0/1 itens precificados", corpo)
        self.assertEqual(
            self.req("GET", "/v1/sinapi/inexistente",
                     token="tok-viewer")[0], 404)
        self.assertEqual(
            self.req("DELETE", "/v1/sinapi/status",
                     token="tok-editor")[0], 404)
        # Recusa de papel com corpo grande: 403 limpo, sem broken pipe.
        self.assertEqual(self.req(
            "POST", "/v1/sinapi/ingestoes?ufs=MG&nome=x.zip",
            token="tok-viewer", corpo=b"0" * (1024 * 1024),
            tipo="application/zip")[0], 403)

    def test_bind_fora_loopback_recusado(self):
        with self.assertRaises(api.RecusaAPI):
            api.criar_servidor(self.svc, host="0.0.0.0", porta=0)


@unittest.skipUnless(ZIP_OFICIAL.exists(),
                     "ZIP oficial SINAPI não está em disco")
class TestZipOficialReal(ServicoBase):
    def test_27_ufs_uma_passagem_sem_preco_na_resposta(self):
        r = self.svc.ingerir(ZIP_OFICIAL.name,
                             ZIP_OFICIAL.read_bytes(),
                             ufs=sorted(api.ufmod.UFS_INFO))
        self.assertEqual(r["mes"], "2026-11")
        self.assertEqual(len(r["cobertura_por_uf"]), 27)
        self.assertEqual(
            r["cobertura_por_uf"]["MG"]["contagens"]["insumo"]
            ["registros"] +
            r["cobertura_por_uf"]["MG"]["contagens"]["composicao"]
            ["registros"], 15795)
        self.assertEqual(
            r["vinculo_147_por_uf"]["MG"]["cobertura_confirmada"],
            "0/147")
        texto = json.dumps(r) + json.dumps(self.svc.status())
        self.assertNotIn('"precos"', texto)
        r2 = self.svc.ingerir(ZIP_OFICIAL.name,
                              ZIP_OFICIAL.read_bytes(), ufs=["MG"])
        self.assertEqual(r2["resultado"], "no_op_idempotente")


if __name__ == "__main__":
    unittest.main()
