import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.append(str(Path(__file__).resolve().parents[3] / "ligacao-tela-api-27dez"))
import aurion_modelo as M, aurion_ux as U, comandos as C

class TestUx(unittest.TestCase):
    def setUp(self):
        M.reset(); U.reset_ux()
    def test_total_294_e_todos_executam(self):
        self.assertEqual(len(C.REGISTRO), 294)
        for c in C.REGISTRO:
            st, corpo = C.executar(c["id"], dict(c["entrada_ensaio"] or {}))
            self.assertIn(st, (200, 409, 422), c["id"])
            if st == 200: self.assertTrue(corpo.get("resultado_nao_vazio"), c["id"])
    def test_busca_sem_acento_e_atalho(self):
        r = U.busca({"consulta": "eletrica"}, C.REGISTRO)["resultados"]
        self.assertTrue(r)
        r = U.busca({"consulta": "TP"}, C.REGISTRO)["resultados"]
        self.assertEqual(r[0]["id"], "vista.tabela-portas")
        r = U.busca({"consulta": "tabela portas"}, C.REGISTRO)["resultados"]
        self.assertEqual(r[0]["id"], "vista.tabela-portas")
    def test_favoritos_recentes_paleta_vazia(self):
        U.favorito({"comando": "vista.tabela-portas", "acao": "adicionar"})
        U.registrar_recente({"comando": "ger.clash"})
        r = U.busca({"consulta": ""}, C.REGISTRO)["resultados"]
        self.assertEqual([x["id"] for x in r], ["vista.tabela-portas", "ger.clash"])
        self.assertTrue(r[0]["favorito"])
    def test_atalho_custom_conflito_nomeado(self):
        with self.assertRaises(PermissionError):
            U.atalho_custom({"acao": "definir", "comando": "ger.clash", "atalho": "TP"}, C.REGISTRO)
        r = U.atalho_custom({"acao": "definir", "comando": "ger.clash", "atalho": "QQ"}, C.REGISTRO)
        self.assertEqual(r["atalhos_custom"]["ger.clash"], "QQ")
    def test_warnings_acionaveis(self):
        r = U.warnings_acionaveis()
        for w in r["warnings"]:
            self.assertIn("comando", w); self.assertIn("acao", w)
            st, _ = C.executar(w["comando"], dict(w["entrada"]))
            self.assertEqual(st, 200, w)
    def test_selecao_inteligente(self):
        r = U.selecao_inteligente({"modo": "categoria", "categoria": "Parede"})
        self.assertGreater(r["quantidade"], 0)
        r2 = U.selecao_inteligente({"modo": "inverter", "ids": r["selecionados"]})
        self.assertFalse(set(r["selecionados"]) & set(r2["selecionados"]))
        with self.assertRaises(ValueError):
            U.selecao_inteligente({"modo": "magia"})
    def test_templates_zoneamento_e_aplicar(self):
        lista = U.templates({"acao": "listar"})["templates"]
        self.assertTrue(any("12×25" in t["nome"] for t in lista))
        r = U.templates({"acao": "aplicar", "template": "residencial-10x20"})
        self.assertTrue(r["folha"]); self.assertGreater(r["linhas_tabela"], 0)
        with self.assertRaises(ValueError):
            U.templates({"acao": "aplicar", "template": "x"})
    def test_onboarding_verificado(self):
        r = U.onboarding()
        self.assertEqual(len(r["passos"]), 8)
        self.assertTrue(any(p["verificado_no_modelo"] for p in r["passos"]))
    def test_autosave_recuperar(self):
        r = U.autosave({"acao": "salvar"}); self.assertEqual(r["autosave"], "salvo")
        M.desenhar_parede({"x1_m": 1, "y1_m": 18, "x2_m": 4, "y2_m": 18})
        rec = U.autosave({"acao": "recuperar"})
        self.assertEqual(rec["recuperado"], r["hash"])
    def test_layout_acessibilidade_performance_ajuda(self):
        self.assertFalse(U.layout({"acao": "salvar", "direita": False})["layout"]["direita"])
        a = U.acessibilidade({"acao": "definir", "fonte_px": 99})["acessibilidade"]
        self.assertEqual(a["fonte_px"], 20)
        self.assertEqual(U.performance({"modo": "leve"})["rotulos"], False)
        for m in U.MODULOS:
            self.assertEqual(U.ajuda_modulo({"modulo": m})["modulo"], m)
        self.assertEqual(len(U.MODULOS), 17)

if __name__ == "__main__":
    unittest.main()
