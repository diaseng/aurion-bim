import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import aurion_modelo as M, aurion_gestual as G, comandos as C

class TestGestual(unittest.TestCase):
    def setUp(self): M.reset()
    def test_selecao_janela_contida_e_cruzando(self):
        r = G.selecionar_avancado({"modo":"janela","x1_m":0,"y1_m":2,"x2_m":10,"y2_m":13})
        self.assertEqual(r["janela_tipo"],"contida"); self.assertIn("POR-01",r["ids"])
        r = G.selecionar_avancado({"modo":"janela","x1_m":4,"y1_m":2,"x2_m":2,"y2_m":4})
        self.assertEqual(r["janela_tipo"],"cruzando"); self.assertIn("LAJ-01",r["ids"])
        r = G.selecionar_avancado({"modo":"similar","id":"PIL-01"})
        self.assertEqual(r["quantidade"],4)
    def test_grips_e_arrastar_vertice_aresta_face(self):
        g = G.grips({"id":"BAN-01"})["grips"]
        self.assertTrue({"v0","a0","face"} <= {x["id"] for x in g})
        antes = M._por_id("BAN-01")["geometria"]["largura_m"]
        G.arrastar({"id":"BAN-01","grip":"v2","dx_m":0.5,"dy_m":0})
        self.assertGreater(M._por_id("BAN-01")["geometria"]["largura_m"],antes)
        G.arrastar({"id":"PAR-01","grip":"face","dx_m":0,"dy_m":0.2})
        self.assertAlmostEqual(M._por_id("POR-01")["geometria"]["y_m"],3.2,places=3)
    def test_deslizar_hospedado_recusa_fora_da_parede(self):
        r = G.arrastar({"id":"POR-01","grip":"deslizar","dx_m":0.5,"dy_m":0})
        self.assertAlmostEqual(r["avanco_m"],0.5)
        with self.assertRaises(ValueError):
            G.arrastar({"id":"POR-01","grip":"deslizar","dx_m":9,"dy_m":0})
    def test_sketch_solver_restricoes(self):
        G.sketch_criar({"pontos":[[1,13],[5,13.4],[5.3,16],[1,16]]})
        r = G.sketch_restricao({"sketch":"SK-01","tipo":"horizontal","a":0,"b":1})
        self.assertTrue(r["solver"]["convergiu"])
        r = G.sketch_restricao({"sketch":"SK-01","tipo":"distancia","a":0,"b":1,"valor_m":4.0})
        self.assertTrue(r["solver"]["convergiu"])
        self.assertLess(r["graus_liberdade"],8)
    def test_solidos_volume_real(self):
        r = G.solido_operacao({"operacao":"extrusao","perfil":[[1,13],[5,13],[5,16],[1,16]],"altura_m":3})
        self.assertAlmostEqual(r["solido"]["volume_m3"],36.0)
        r = G.solido_operacao({"operacao":"shell","perfil":[[1,13],[5,13],[5,16],[1,16]],"espessura_m":0.15,"altura_m":3})
        self.assertLess(r["solido"]["volume_m3"],36.0)
        r = G.solido_operacao({"operacao":"loft","perfil":[[1,13],[5,13],[5,16],[1,16]],
                               "perfil2":[[2,14],[4,14],[4,15],[2,15]],"altura_m":3})
        self.assertGreater(r["solido"]["volume_m3"],0)
        with self.assertRaises(ValueError):
            G.solido_operacao({"operacao":"loft","perfil":[[1,13],[5,13],[5,16],[1,16]],
                               "perfil2":[[2,14],[4,14],[4,15]],"altura_m":3})
    def test_booleana_exata_e_recusa_declarada(self):
        a,b = [[1,13],[4,13],[4,16],[1,16]],[[3,14],[6,14],[6,17],[3,17]]
        self.assertAlmostEqual(G.solido_booleana({"operacao":"uniao","perfil_a":a,"perfil_b":b})["solido"]["area_perfil_m2"],16.0)
        self.assertAlmostEqual(G.solido_booleana({"operacao":"subtracao","perfil_a":a,"perfil_b":b})["solido"]["area_perfil_m2"],7.0)
        with self.assertRaises(ValueError):
            G.solido_booleana({"operacao":"uniao","perfil_a":[[1,13],[5,13],[3,16]],"perfil_b":b})
    def test_pattern_mirror_telhado_escada(self):
        r = G.padrao_espelho({"operacao":"linear","id":"PIL-01","quantidade":2,"passo_x_m":3.9})
        self.assertEqual(r["quantidade_nova"],2)
        r = G.telhado({"acao":"criar"})
        p = r["elemento"]["parametros"]
        self.assertGreater(p["area_telha_m2"],p["area_projecao_m2"])
        r = G.escada({"acao":"criar","desnivel_m":3.0})
        p = r["elemento"]["parametros"]
        self.assertAlmostEqual(p["n_espelhos"]*p["espelho_m"],3.0,places=3)
        self.assertTrue(63 <= p["blondel_cm"] <= 65)
    def test_familia_editor_propaga_perfil(self):
        G.familia_editor({"acao":"criar","nome":"Banco T","perfil":[[0,0],[1.2,0],[1.2,0.45],[0,0.45]]})
        inst = G.familia_editor({"acao":"instanciar","nome":"Banco T","x_m":2,"y_m":14})["elemento"]
        G.familia_editor({"acao":"editar-perfil","nome":"Banco T","perfil":[[0,0],[1.5,0],[1.5,0.5],[0,0.5]]})
        self.assertAlmostEqual(M._por_id(inst["id"])["geometria"]["largura_m"],1.5)
    def test_nurbs_declarada_e_arrasto_controle(self):
        r = G.superficie_nurbs({"acao":"criar"})["superficie"]
        self.assertIn("tesselação",r["declaracao"])
        antes = r["area_aproximada_m2"]
        r2 = G.superficie_nurbs({"acao":"arrastar-controle","id":r["id"],"linha":1,"coluna":1,"z_m":3.5})["superficie"]
        self.assertNotAlmostEqual(r2["area_aproximada_m2"],antes)
    def test_dimensao_formula_medidas_inferencia(self):
        self.assertTrue(G.inferencia({"x_m":5.05,"y_m":3.02})["inferencias"])
        self.assertIn("largura_m",G.medidas_temporarias({"id":"POR-01"})["editaveis"])
        G.dimensao_parametrica({"id":"JAN-01","campo":"largura_m","valor_m":1.8})
        r = G.parametro_formula({"id":"JAN-01","parametro":"peitoril_m","formula":"largura_m * 0.5"})
        self.assertAlmostEqual(r["valor"],0.9)
        with self.assertRaises(ValueError):
            G.parametro_formula({"id":"JAN-01","parametro":"peitoril_m","formula":"__import__('os')"})
    def test_historico_undo_granular_3d(self):
        st,_ = C.executar("gest.telhado",{"acao":"criar"}); self.assertEqual(st,200)
        st,r = C.executar("gest.desfazer-granular",{"passos":1})
        self.assertEqual(st,200)
        self.assertEqual(r["resultado"]["desfeitos"][0]["desfeito"],"gest.telhado")
        st,_ = C.executar("gest.refazer-granular",{"passos":1}); self.assertEqual(st,200)
        v = G.vista_3d(); self.assertGreater(v["quantidade"],10)
        G.editar_3d({"acao":"selecionar","id":"PAR-01"})
        self.assertEqual(M.modelo()["selecao_atual"],["PAR-01"])
    def test_comandos_gestuais_registrados(self):
        ids = {c["id"] for c in C.REGISTRO}
        self.assertTrue({c[1] for c in C.GESTUAL} <= ids)
        self.assertEqual(C.resumo()["total_comandos"],280)
        self.assertEqual(C.resumo()["estados"],{"ligavel":280})
if __name__ == "__main__": unittest.main()
