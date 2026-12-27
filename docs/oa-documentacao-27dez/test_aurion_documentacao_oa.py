import json, unittest
from pathlib import Path
import aurion_documentacao_oa as d

class TestDocumentacaoOA(unittest.TestCase):
    def setUp(self): self.c = d.prova_kitnets()
    def test_cobertura_reconcilia(self):
        cob = self.c.cobertura()
        self.assertEqual(cob["elementos"], 148)
        self.assertEqual(cob["elementos_documentados"], 148)
        self.assertEqual(cob["sem_prancha"], [])
        self.assertEqual(cob["pranchas"], 9)
    def test_mesmo_guid_entre_disciplinas(self):
        cmp01 = [p for p in self.c.pranchas if p.codigo == "CMP-01"][0]
        self.assertIn("ARQ-0001", cmp01.guids)
    def test_selo_generico_nao_aprovado_rt_vazio(self):
        svg = d.prancha_svg(self.c, self.c.pranchas[0])
        for t in ("SELO GENÉRICO DECLARADO", "NÃO APROVADO", "RT", "caixa vazia"):
            self.assertIn(t, svg)
    def test_recusa_rt_preenchido(self):
        self.c.pranchas[0].rt = "Alguém"
        with self.assertRaises(d.Recusa): self.c.validar()
    def test_recusa_prefeitura_preenchida(self):
        self.c.pranchas[0].prefeitura = "Aprovado"
        with self.assertRaises(d.Recusa): self.c.validar()
    def test_recusa_status_sem_nao_aprovado(self):
        self.c.pranchas[0].status = "APROVADO"
        with self.assertRaises(d.Recusa): self.c.validar()
    def test_recusa_guid_orfao_e_duplicado(self):
        self.c.pranchas[0].guids.append("XXX-9999")
        with self.assertRaises(d.Recusa): self.c.validar()
        c2 = d.prova_kitnets(); c2.elementos.append(c2.elementos[0])
        with self.assertRaises(d.Recusa): c2.validar()
    def test_recusa_kitnets_10x20(self):
        self.c.lote = "10x20"
        with self.assertRaises(d.Recusa): self.c.validar()
    def test_recusa_formato_escala_codigo(self):
        for campo, valor in (("formato", "A5"), ("escala", "1:33")):
            c = d.prova_kitnets(); setattr(c.pranchas[0], campo, valor)
            with self.assertRaises(d.Recusa): c.validar()
        c = d.prova_kitnets(); c.pranchas[0].codigo = "EST-99"
        with self.assertRaises(d.Recusa): c.validar()
    def test_pdf_dxf_lista(self):
        self.assertTrue(d.conjunto_pdf(self.c).startswith(b"%PDF-1.4"))
        dxf = d.conjunto_dxf(self.c)
        self.assertIn("AC1009", dxf); self.assertIn("SELO_GENERICO", dxf)
        lista = d.lista_pranchas(self.c)
        self.assertEqual(len(lista), 9)
        self.assertTrue(all(l["protocolo_formato_ok"] for l in lista))
        self.assertTrue(all(l["rt"] == "" and l["prefeitura"] == "" for l in lista))
    def test_hash_deterministico_e_sensivel(self):
        self.assertEqual(self.c.hash_modelo(), d.prova_kitnets().hash_modelo())
        c2 = d.prova_kitnets(); c2.pranchas[0].revisao = "R01"
        self.assertNotEqual(self.c.hash_modelo(), c2.hash_modelo())
    def test_pacote_manifesto(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            m = d.gerar_pacote(self.c, tmp)
            self.assertEqual(m["cobertura"]["sem_prancha"], [])
            self.assertIn("conjunto-pranchas.pdf", m["arquivos_sha256"])
            self.assertIn("não gerado", m["dwg"])
            lista = json.loads((Path(tmp) / "lista-pranchas.json").read_text())
            self.assertEqual(len(lista["pranchas"]), 9)

if __name__ == "__main__":
    unittest.main(verbosity=2)
