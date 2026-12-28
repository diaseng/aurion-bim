import copy, sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.append(str(Path(__file__).resolve().parents[3] / "ligacao-tela-api-27dez"))
import aurion_modelo as M, aurion_catalogo as CAT, comandos as C

class TestCatalogo(unittest.TestCase):
    def setUp(self):
        M.reset(); CAT.reset_catalogo()
    def test_309_todos_executam(self):
        self.assertEqual(len(C.REGISTRO), 309)
        for c in C.REGISTRO:
            st, corpo = C.executar(c["id"], dict(c["entrada_ensaio"] or {}))
            self.assertIn(st, (200, 409, 422), c["id"])
            if st == 200: self.assertTrue(corpo.get("resultado_nao_vazio"), c["id"])
    def test_68_familias_17_modulos_metadados_lod(self):
        a = CAT.auditar()
        self.assertEqual((a["familias"], a["modulos"]), (68, 17))
        self.assertTrue(all(v == 4 for v in a["por_modulo"].values()))
        self.assertEqual(a["quebradas"], [])
        self.assertEqual(a["rt"]["decisao"], "")
        for f in CAT.buscar({"limite": 200})["resultados"]:
            self.assertTrue(f["fonte"] and f["licenca"] and f["data"])
            self.assertLess(f["proxy_tri"], f["render_tri"])
    def test_busca_sem_acento_filtro_favorito_recente(self):
        r = CAT.buscar({"consulta": "eletrica tomada"})["resultados"]
        self.assertTrue(any("Tomada" in x["nome"] for x in r))
        r = CAT.buscar({"modulo": "Flora", "peso_max_kb": 7})["resultados"]
        self.assertTrue(r and all(x["modulo"] == "Flora" and x["proxy_kb"] <= 7 for x in r))
        CAT.favorito({"id": "flora.arvore-copa-media", "acao": "adicionar"})
        CAT.inserir({"id": "flora.arvore-copa-media"})
        rec = CAT.recentes()
        self.assertEqual(rec["favoritos"][0]["id"], "flora.arvore-copa-media")
        self.assertEqual(rec["recentes"][0]["id"], "flora.arvore-copa-media")
        with self.assertRaises(ValueError): CAT.buscar({"ordem": "magia"})
    def test_quebrada_recusada_sem_clamp(self):
        f = copy.deepcopy(CAT.detalhe({"id": "vesta.porta-de-giro-madeira"})["familia"])
        f["parametros"]["largura_m"]["padrao"] = 99.0; f.pop("hash")
        v = CAT.validar_externa({"familia": f})
        self.assertFalse(v["valida"]); self.assertTrue(any("sem clamp" in e for e in v["erros"]))
        with self.assertRaises(ValueError):
            CAT.inserir({"id": "vesta.porta-de-giro-madeira", "parametros": {"largura_m": 99}})
        f2 = copy.deepcopy(f); f2["parametros"]["largura_m"]["padrao"] = .8
        f2["metadados"]["licenca"] = ""; f2["sinapi"]["preco"] = 10
        erros = CAT.validar_familia(f2)["erros"]
        self.assertTrue(any("licenca" in e for e in erros))
        self.assertTrue(any("preço embutido" in e for e in erros))
    def test_versao_hash_conflito(self):
        antes = CAT.detalhe({"id": "vesta.janela-de-correr-aluminio"})["familia"]
        r = CAT.nova_versao({"id": antes["id"], "base_hash": antes["hash"][:16],
                             "parametros": {"largura_m": 1.6}})
        self.assertEqual(r["versao"], 2); self.assertNotEqual(r["hash"], r["hash_anterior"])
        with self.assertRaises(PermissionError):
            CAT.nova_versao({"id": antes["id"], "base_hash": antes["hash"][:16],
                             "parametros": {"largura_m": 1.7}})
    def test_sinapi_uf_ausencia_e_confirmado(self):
        r = CAT.preco_sinapi({"id": "vesta.porta-de-giro-madeira", "uf": "MG"})
        self.assertIsNone(r["preco"]); self.assertEqual(r["estado"], "ausencia_nomeada")
        with self.assertRaises(ValueError): CAT.preco_sinapi({"uf": "SP"})
        linha = {"codigo": "ENSAIO", "preco": 100.0, "uf": "SP", "regime": "sem_desoneracao",
                 "data_base": "2026-11", "fonte": "ensaio", "confirmado_rt": True}
        with self.assertRaises(ValueError): CAT.preco_sinapi({"uf": "MG", "linhas": [linha]})
        linha["uf"] = "MG"; linha["confirmado_rt"] = False
        self.assertIsNone(CAT.preco_sinapi({"uf": "MG", "linhas": [linha]})["preco"])
        linha["confirmado_rt"] = True
        self.assertEqual(CAT.preco_sinapi({"uf": "MG", "linhas": [linha]})["preco"], 100.0)
    def test_fabricante_e_quarentena_csv_ifc_promover(self):
        with self.assertRaises(ValueError):
            CAT.registrar_fabricante({"nome": "X", "licenca": "fabricante-autorizado",
                                      "fonte": "f", "data": "2026-12-28"})
        CAT.registrar_fabricante({"nome": "Fab Ensaio", "autorizacao": "doc ensaio",
            "licenca": "fabricante-autorizado", "fonte": "registro ensaio", "data": "2026-12-28"})
        r = CAT.importar_csv({"texto": "nome;modulo;categoria\nBanco importado;Flora;Paisagismo\nRuim;Narnia;X",
                              "fonte": "", "licenca": "", "data": ""})
        self.assertEqual(len(r["itens"]), 1); self.assertEqual(len(r["recusados"]), 1)
        with self.assertRaises(ValueError): CAT.promover_quarentena({"indice": 0})
        p = CAT.promover_quarentena({"indice": 0, "fonte": "ensaio", "licenca": "CC0-1.0", "data": "2026-12-28"})
        self.assertEqual(p["rt_decisao"], "")
        r2 = CAT.importar_ifc({"texto": "ISO-10303-21;\n#1=IFCDOOR('g',$,'Porta IFC',$,$,$,$,$);",
                               "fonte": "ensaio", "licenca": "CC0-1.0", "data": "2026-12-28"})
        self.assertEqual(r2["itens"][0]["entidade_ifc"], "IFCDOOR")
        with self.assertRaises(ValueError): CAT.importar_ifc({"texto": "nada"})
    def test_exportar_csv_ifc(self):
        csv_ = CAT.exportar({"formato": "csv"})
        self.assertIn("vesta.porta-de-giro-madeira", csv_["texto"])
        ifc = CAT.exportar({"formato": "ifc"})
        self.assertIn("ISO-10303-21", ifc["texto"]); self.assertIn("IFCBUILDINGELEMENTPROXY", ifc["texto"])
        with self.assertRaises(ValueError): CAT.exportar({"formato": "dwg"})

if __name__ == "__main__":
    unittest.main()
