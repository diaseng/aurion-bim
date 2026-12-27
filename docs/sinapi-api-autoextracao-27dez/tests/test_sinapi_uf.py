#!/usr/bin/env python3
"""Testes SINAPI por UF + metodologia + gatilhos. Fixture sintética
rotulada (3 UFs) + integração ZIP oficial real nas 27 UFs."""
import io
import sys
import unittest
import zipfile
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import aurion_sinapi_uf as ufmod


def _cel(ref, valor):
    if valor == "" or valor is None:
        return f'<c r="{ref}"/>'
    try:
        float(valor)
        return f'<c r="{ref}"><v>{valor}</v></c>'
    except (TypeError, ValueError):
        return (f'<c r="{ref}" t="inlineStr"><is><t>{escape(str(valor))}'
                f'</t></is></c>')


def _col(j):
    return chr(65 + j) if j < 26 else "A" + chr(65 + j - 26)


def _aba(linhas):
    rows = []
    for i, linha in enumerate(linhas, start=1):
        celulas = "".join(_cel(f"{_col(j)}{i}", v)
                          for j, v in enumerate(linha))
        rows.append(f'<row r="{i}">{celulas}</row>')
    return ('<?xml version="1.0"?><worksheet xmlns="http://schemas.'
            'openxmlformats.org/spreadsheetml/2006/main"><sheetData>'
            + "".join(rows) + "</sheetData></worksheet>")


def _xlsx(abas):
    sheets = "".join(
        f'<sheet name="{escape(nome)}" sheetId="{i + 1}" '
        f'xmlns:r="http://schemas.openxmlformats.org/officeDocument/'
        f'2006/relationships" r:id="rId{i + 1}"/>'
        for i, (nome, _l) in enumerate(abas))
    rels = "".join(
        f'<Relationship Id="rId{i + 1}" Type="x" '
        f'Target="worksheets/sheet{i + 1}.xml"/>'
        for i in range(len(abas)))
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("xl/workbook.xml",
                   '<?xml version="1.0"?><workbook xmlns="http://schemas.'
                   'openxmlformats.org/spreadsheetml/2006/main"><sheets>'
                   + sheets + "</sheets></workbook>")
        z.writestr("xl/_rels/workbook.xml.rels",
                   '<?xml version="1.0"?><Relationships xmlns="http://'
                   'schemas.openxmlformats.org/package/2006/relationships">'
                   + rels + "</Relationships>")
        for i, (_nome, linhas) in enumerate(abas):
            z.writestr(f"xl/worksheets/sheet{i + 1}.xml", _aba(linhas))
    return buf.getvalue()


def _insumos(regime):
    titulo = "(SEM DESONERAÇÃO)" if regime == "sem" else "(COM DESONERAÇÃO)"
    return [
        ["SINAPI - Sistema Nacional"],
        ["RELATÓRIO DE PREÇOS DE INSUMOS"],
        ["Mês de Referência:", "11/2026", "", "", "Encargos sociais:"],
        ["Data de emissão:", "11/12/2026", "", "", titulo,
         "AC", "MG", "SP"],
        ["", "", "", "", "Localidade", "RIO BRANCO",
         "BELO HORIZONTE", "SAO PAULO"],
        ["Origem de preço:", "C = COLETADO", "", "", "Horista",
         "1.1261", "1.1623", "1.1501"],
        ["", "", "", "", "Mensalista", "0.6903", "0.7130", "0.7118"],
        ["Classificação", "Código do\nInsumo", "Descrição do Insumo",
         "Unidade", "Origem de\nPreço", "AC", "MG", "SP"],
        ["MATERIAL", "9001", "BLOCO CERAMICO TESTE", "UN", "CR",
         "", "2.50", "2.40"],  # AC sem coleta = ausência
        ["MATERIAL", "9002", "CIMENTO TESTE", "KG", "C",
         "1.10", "1.00", "0.95"],
    ]


def _composicoes(regime):
    titulo = "(SEM DESONERAÇÃO)" if regime == "sem" else "(COM DESONERAÇÃO)"
    return [
        ["SINAPI - Sistema Nacional"],
        ["RELATÓRIO DE CUSTOS DE COMPOSIÇÕES"],
        ["Mês de Referência:", "11/2026", "", "Encargos sociais:"],
        ["Data de emissão:", "11/12/2026", "", titulo,
         "AC", "", "MG", "", "SP", ""],
        ["", "", "", "Localidade", "RIO BRANCO", "",
         "BELO HORIZONTE", "", "SAO PAULO", ""],
        ["Observação:", "%AS", "", "Horista",
         "1.1261", "", "1.1623", "", "1.1501", ""],
        ["", "", "", "Mensalista",
         "0.6903", "", "0.7130", "", "0.7118", ""],
        ["Grupo", "Código da\nComposição", "Descrição", "Unidade",
         "Custo (R$)", "%AS", "Custo (R$)", "%AS", "Custo (R$)", "%AS"],
        ["Teste", "8001", "ALVENARIA BLOCO CERAMICO TESTE", "M2",
         "60.00", "0.25", "50.00", "0", "48.00", "0"],
    ]


def zip_fixture():
    abas = [("ISD", _insumos("sem")), ("ICD", _insumos("com")),
            ("CSD", _composicoes("sem")), ("CCD", _composicoes("com"))]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("SINAPI_Referência_2026_11.xlsx", _xlsx(abas))
    return buf.getvalue()


class TestMultiUF(unittest.TestCase):
    def setUp(self):
        self.res = ufmod.ingerir_zip_ufs(
            "SINAPI-2026-11-formato-xlsx.zip", zip_fixture(),
            ufs=["AC", "MG", "SP"])

    def test_tres_ufs_localidade_encargos_origem_pct_as(self):
        mg = self.res["por_uf"]["MG"]
        self.assertEqual(mg["manifesto"]["localidade_coleta"],
                         "BELO HORIZONTE")
        self.assertEqual(
            mg["manifesto"]["encargos_sociais"]["sem_desoneracao"]
            ["horista"], "1.1623")
        bloco = mg["registros"]["insumo:9001"]
        self.assertEqual(bloco["origem_preco"], "CR")
        self.assertEqual(bloco["precos"]["sem_desoneracao"], "2.50")
        ac = self.res["por_uf"]["AC"]["registros"]["insumo:9001"]
        self.assertIsNone(ac["precos"]["sem_desoneracao"])  # ausência
        comp_ac = self.res["por_uf"]["AC"]["registros"]["composicao:8001"]
        self.assertEqual(comp_ac["pct_as"]["sem_desoneracao"], "0.25")
        comp_sp = self.res["por_uf"]["SP"]["registros"]["composicao:8001"]
        self.assertEqual(comp_sp["pct_as"]["sem_desoneracao"], "0")

    def test_cobertura_por_uf_sem_preco(self):
        cob = ufmod.cobertura_por_uf(self.res)
        self.assertEqual(cob["AC"]["origem_preco_insumos"],
                         {"CR": 1, "C": 1})
        self.assertEqual(
            cob["AC"]["composicoes_pct_as_positivo"]["sem_desoneracao"], 1)
        self.assertEqual(
            cob["MG"]["composicoes_pct_as_positivo"]["sem_desoneracao"], 0)
        self.assertNotIn("2.50", str(cob))

    def test_gate_uf_da_obra(self):
        mg = self.res["por_uf"]["MG"]
        self.assertEqual(ufmod.gate_uf_da_obra("mg", mg)["uf_obra"], "MG")
        with self.assertRaises(ufmod.RecusaUF):
            ufmod.gate_uf_da_obra("SP", mg)
        with self.assertRaises(ufmod.RecusaUF):
            ufmod.validar_ufs(["XX"])
        with self.assertRaises(ufmod.RecusaUF):
            ufmod.validar_ufs([])

    def test_metodologia_e_plano_api(self):
        m = ufmod.METODOLOGIA
        self.assertIn("CR", m["origem_preco_insumo"])
        self.assertIn("%AS", m["pct_as_composicao"])
        plano = ufmod.PLANO_API_AUTOEXTRACAO
        rotas = {e["rota"] for e in plano["endpoints_locais"]}
        self.assertIn("/v1/sinapi/ingestoes", rotas)
        self.assertIn("NÃO instalado", plano["contratos"]["agendamento"])


class TestGatilhos(unittest.TestCase):
    def test_mes_novo_e_defasada(self):
        r = ufmod.estado_atualizacao(mes_base="2026-11",
                                     hoje=date(2026, 12, 27))
        self.assertEqual(r["gatilhos"], [])  # dez ainda não venceu
        r = ufmod.estado_atualizacao(mes_base="2026-11",
                                     hoje=date(2027, 1, 13))
        nomes = {g["gatilho"] for g in r["gatilhos"]}
        self.assertIn("mes_novo_esperado", nomes)
        self.assertIn("base_defasada", nomes)
        self.assertEqual(r["mes_esperado_publicado"], "2026-12")

    def test_retificacao_layout_codigo_sumiu(self):
        r = ufmod.estado_atualizacao(
            mes_base="2026-11", hoje=date(2026, 12, 27),
            sha_base="a", sha_candidato="b",
            fingerprint_base="x", fingerprint_candidato="y",
            codigos_confirmados=["composicao:1", "composicao:2"],
            codigos_nova_base={"composicao:1"})
        nomes = {g["gatilho"] for g in r["gatilhos"]}
        self.assertEqual(nomes, {"retificacao_ou_mes_novo",
                                 "layout_mudou",
                                 "codigo_confirmado_sumiu"})

    def test_plano_tentativas(self):
        t = ufmod.plano_tentativas(date(2026, 12, 27))
        self.assertEqual(t[0]["data"], "2027-01-10")
        self.assertEqual(t[0]["mes_referencia_alvo"], "2026-12")


class TestIntegracaoReal27UFs(unittest.TestCase):
    ZIP = (Path(__file__).resolve().parents[2] /
           "kernel-federado-25dez-noite" / "sinapi" /
           "SINAPI-2026-11-formato-xlsx.zip")

    @unittest.skipUnless(ZIP.exists(), "ZIP oficial não está em disco")
    def test_27_ufs_uma_passagem(self):
        res = ufmod.ingerir_zip_ufs(self.ZIP.name,
                                    self.ZIP.read_bytes(),
                                    ufs=sorted(ufmod.UFS_INFO))
        self.assertEqual(len(res["por_uf"]), 27)
        mg = res["por_uf"]["MG"]["manifesto"]
        # confere com a ingestão MG anterior (sinapi-elementos-27dez)
        self.assertEqual(mg["registros"], 15795)
        self.assertEqual(mg["contagens"]["insumo"]
                         ["com_preco_sem_desoneracao"], 4532)
        self.assertEqual(mg["contagens"]["composicao"]
                         ["com_preco_sem_desoneracao"], 8549)
        self.assertEqual(mg["localidade_coleta"], "BELO HORIZONTE")
        self.assertEqual(res["manifesto_geral"]["avisos"], [])
        cob = ufmod.cobertura_por_uf(res)
        # SP é a referência do %AS: nenhuma composição atribuída a SP
        self.assertEqual(
            cob["SP"]["composicoes_pct_as_positivo"]["sem_desoneracao"], 0)
        # alguma UF tem %AS positivo e origem CR majoritária
        self.assertGreater(
            cob["AC"]["composicoes_pct_as_positivo"]["sem_desoneracao"], 0)
        self.assertGreater(cob["MG"]["origem_preco_insumos"].get("CR", 0),
                           cob["MG"]["origem_preco_insumos"].get("C", 0))


if __name__ == "__main__":
    unittest.main()
