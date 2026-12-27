#!/usr/bin/env python3
"""Extras Caixa (analítico/famílias/%MO/manutenções) — fixture sintética
rotulada + integração ZIP oficial real. Nenhuma saída leva preço."""
import io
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
import aurion_sinapi_extras as ex
from test_sinapi_uf import _xlsx, zip_fixture

ZIP_OFICIAL = (Path(__file__).resolve().parents[2] /
               "kernel-federado-25dez-noite" / "sinapi" /
               "SINAPI-2026-11-formato-xlsx.zip")


def _titulo(relatorio):
    return [["SINAPI - Sistema Nacional"], [relatorio],
            ["Mês de Referência:", "11/2026"],
            ["Data de emissão:", "11/12/2026"]]


def zip_extras_fixture(*, mes_familias="11/2026", com_extras=True):
    """ZIP sintético: Referência da fixture + aba Analítico + extras."""
    base = zip_fixture()
    with zipfile.ZipFile(io.BytesIO(base)) as z:
        ref = z.read("SINAPI_Referência_2026_11.xlsx")
    # reconstrói a Referência com as 4 abas de preço + Analítico
    from test_sinapi_uf import _composicoes, _insumos
    analitico = _titulo("RELATÓRIO ANALÍTICO DE COMPOSIÇÕES") + [
        ["Grupo", "Código da\nComposição", "Tipo Item",
         "Código do\nItem", "Descrição", "Unidade", "Coeficiente",
         "Situação"],
        ["Teste", "8001", "", "",
         "ALVENARIA BLOCO CERAMICO TESTE AF_06/2014", "M2", "",
         "COM CUSTO"],
        ["Teste", "8001", "INSUMO", "9001", "BLOCO CERAMICO TESTE",
         "UN", "25", "COM PREÇO"],
        ["Teste", "8001", "COMPOSICAO", "8002", "ARGAMASSA TESTE",
         "M3", "0.02", "COM CUSTO"],
        ["Teste", "8002", "", "", "ARGAMASSA TESTE", "M3", "",
         "COM CUSTO"],
        ["Teste", "8002", "INSUMO", "9002", "CIMENTO TESTE", "KG",
         "300", "COM PREÇO"],
    ]
    ref = _xlsx([("ISD", _insumos("sem")), ("ICD", _insumos("com")),
                 ("CSD", _composicoes("sem")),
                 ("CCD", _composicoes("com")),
                 ("Analítico", analitico),
                 ("Analítico com Custo", _titulo("ANALÍTICO COM CUSTO"))])
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("SINAPI_Referência_2026_11.xlsx", ref)
        if com_extras:
            fam = [["SINAPI"], ["RELATÓRIO DE FAMÍLIAS E COEFICIENTES"],
                   ["Mês de Referência:", mes_familias],
                   ["Data de emissão:", "11/12/2026"], ["", "", "", "", "Coeficientes:"],
                   ["Código da\nFamília", "Código do\nInsumo",
                    "Descrição do Insumo", "Unidade", "Categoria",
                    "AC", "MG", "SP"],
                   ["77", "9001", "BLOCO CERAMICO TESTE", "UN",
                    "MATERIAL", "", "0.98", "1.00"]]
            z.writestr("SINAPI_familias_e_coeficientes_2026_11.xlsx",
                       _xlsx([("Coeficientes", fam)]))
            mo_sem = _titulo("RELATÓRIO DE PORCENTAGEM DE MÃO DE OBRA") + [
                ["Grupo", "Código da\nComposição", "Descrição",
                 "Unidade", "AC", "MG", "SP"],
                ["Teste", "8001", "ALVENARIA TESTE", "M2", "",
                 "0.31", "0.29"]]
            mo_com = _titulo("RELATÓRIO DE PORCENTAGEM DE MÃO DE OBRA") + [
                ["Grupo", "Código da\nComposição", "Descrição",
                 "Unidade", "AC", "MG", "SP"],
                ["Teste", "8001", "ALVENARIA TESTE", "M2", "",
                 "0.28", "0.26"]]
            z.writestr("SINAPI_mao_de_obra_2026_11.xlsx",
                       _xlsx([("SEM Desoneração", mo_sem),
                              ("COM Desoneração", mo_com)]))
            man = _titulo("RELATÓRIO DE MANUTENÇÕES") + [
                ["Referência", "Tipo", "Código", "Descrição",
                 "Manutenção"],
                ["90001", "INSUMO", "9001", "BLOCO TESTE",
                 "ALTERAÇÃO DE DESCRIÇÃO"]]
            z.writestr("SINAPI_Manutenções_2026_11.xlsx",
                       _xlsx([("Manutenções", man)]))
    return buf.getvalue()


class TestExtras(unittest.TestCase):
    def setUp(self):
        self.extras = ex.ingerir_extras_zip(
            "fixture.zip", zip_extras_fixture())

    def test_manifesto_contagens_sem_preco(self):
        m = self.extras["manifesto"]
        self.assertEqual(m["mes"], "2026-11")
        self.assertEqual(m["contagens"]["composicoes_analitico"], 2)
        self.assertEqual(m["contagens"]["com_afericao_af"], 1)
        self.assertEqual(m["contagens"]["manutencoes"], 1)
        self.assertNotIn("preco", str(m).lower().replace(
            "sem preço", "").replace("não precificam", ""))

    def test_analitico_e_expansao(self):
        r = ex.composicao_analitica(self.extras, "8001", expandir=True)
        self.assertEqual(r["composicao"]["afericao"], "AF_06/2014")
        folhas = {f["codigo"]: f["coeficiente_por_unidade"]
                  for f in r["expansao_insumos"]}
        self.assertEqual(folhas, {"9001": "25", "9002": "6.00"})
        self.assertIn("ausencia",
                      ex.composicao_analitica(self.extras, "9999"))

    def test_familia_cr_por_uf_ausencia_nunca_zero(self):
        r = ex.familia_do_insumo(self.extras, "9001", "MG")
        self.assertEqual(r["coeficiente_cr_uf"], "0.98")
        ac = ex.familia_do_insumo(self.extras, "9001", "AC")
        self.assertIsNone(ac["coeficiente_cr_uf"])
        self.assertIn("nunca zero", ac["ausencia"])
        self.assertIn("ausencia",
                      ex.familia_do_insumo(self.extras, "9002", "MG"))

    def test_mao_de_obra_regime_e_ausencia(self):
        r = ex.mao_de_obra(self.extras, "8001", "MG", "sem_desoneracao")
        self.assertEqual(r["pct_mao_de_obra"], "0.31")
        self.assertIsNone(ex.mao_de_obra(
            self.extras, "8001", "AC", "com_desoneracao")
            ["pct_mao_de_obra"])
        with self.assertRaises(ex.RecusaExtras):
            ex.mao_de_obra(self.extras, "8001", "MG", "qualquer")

    def test_manutencoes(self):
        self.assertEqual(ex.manutencoes(self.extras)["total"], 1)
        self.assertEqual(len(ex.manutencoes(
            self.extras, "9001")["manutencoes"]), 1)
        self.assertIsNotNone(ex.manutencoes(
            self.extras, "8001")["ausencia"])

    def test_mes_divergente_recusa(self):
        with self.assertRaises(ex.RecusaExtras):
            ex.ingerir_extras_zip("f.zip", zip_extras_fixture(
                mes_familias="10/2026"))

    def test_extras_ausentes_declarados(self):
        extras = ex.ingerir_extras_zip(
            "f.zip", zip_extras_fixture(com_extras=False))
        self.assertEqual(len(extras["manifesto"]["ausencias"]), 3)
        self.assertEqual(extras["manifesto"]["contagens"]
                         ["composicoes_analitico"], 2)

    def test_ciclo_recusa(self):
        extras = ex.ingerir_extras_zip("f.zip", zip_extras_fixture())
        extras["analitico"]["8002"]["itens"].append({
            "tipo": "COMPOSICAO", "codigo": "8001", "descricao": "x",
            "unidade": "M2", "coeficiente": "1", "situacao": "COM CUSTO"})
        with self.assertRaises(ex.RecusaExtras):
            ex.composicao_analitica(extras, "8001", expandir=True)

    def test_api_http_papeis_sem_preco(self):
        with tempfile.TemporaryDirectory() as tmp:
            svc = api.ServicoSinapi(Path(tmp) / "dados",
                                    hoje=lambda: date(2026, 12, 27))
            svc.ingerir("SINAPI-2026-11-formato-xlsx.zip",
                        zip_extras_fixture(), ufs=["MG"])
            self.assertEqual(svc.extras_resumo()["manifesto"]["mes"],
                             "2026-11")
            srv = api.criar_servidor(
                svc, porta=0, tokens={"viewer-teste": "viewer"})
            porta = srv.server_address[1]
            threading.Thread(target=srv.serve_forever,
                             daemon=True).start()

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

            self.assertEqual(req("/v1/sinapi/extras")[0], 401)
            for rota in ("/v1/sinapi/extras",
                         "/v1/sinapi/composicao-analitica?codigo=8001"
                         "&expandir=1",
                         "/v1/sinapi/familia?insumo=9001&uf=MG",
                         "/v1/sinapi/mao-de-obra?codigo=8001&uf=MG"
                         "&regime=sem_desoneracao",
                         "/v1/sinapi/manutencoes?codigo=9001"):
                status, corpo = req(rota, "viewer-teste")
                self.assertEqual(status, 200, rota)
                self.assertNotIn("preco_unitario", corpo)
            srv.shutdown()
            svc.fechar()

    @unittest.skipUnless(ZIP_OFICIAL.exists(), "ZIP oficial ausente")
    def test_zip_oficial_real(self):
        extras = ex.ingerir_extras_zip(
            ZIP_OFICIAL.name, ZIP_OFICIAL.read_bytes())
        m = extras["manifesto"]
        self.assertEqual(m["mes"], "2026-11")
        self.assertEqual(m["ausencias"], [])
        self.assertGreater(m["contagens"]["composicoes_analitico"], 1000)
        self.assertGreater(m["contagens"]["insumos_familias"], 1000)
        self.assertGreater(m["contagens"]["manutencoes"], 0)


if __name__ == "__main__":
    unittest.main()
