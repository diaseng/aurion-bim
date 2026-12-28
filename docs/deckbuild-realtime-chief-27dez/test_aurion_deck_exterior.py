import unittest
from aurion_deck_exterior import *
P={"fonte":"ensaio declarado","data":"2026-12-27","espacamento_barrote":0.4,
"vao_max_barrote":2.0,"vao_max_viga":3.0,"espacamento_poste_max":2.0,
"carga_total_kpa":3.0,"capacidade_solo_kpa":100,"largura_tabua":0.14,
"folga_tabua":0.005,"altura_contraventamento":1.2}
class T(unittest.TestCase):
 def test_deck(self):
  d=deck_structure(6,4,1.5,P,picture_frame=True)
  self.assertEqual(d["area_m2"],24);self.assertEqual(d["vaos_barrote"],2)
  self.assertEqual(d["barrotes"],16);self.assertEqual(d["linhas_viga"],3)
  self.assertEqual(d["postes"],12);self.assertTrue(d["contraventamento"])
  self.assertAlmostEqual(sum(s["carga_kn"] for s in d["sapatas"]),72,places=3)
 def test_ledger_less_posts(self):
  a=deck_structure(6,4,0.8,P);b=deck_structure(6,4,0.8,P,modo="ledger")
  self.assertLess(b["postes"],a["postes"]);self.assertFalse(b["contraventamento"])
 def test_premise_refusal(self):
  with self.assertRaises(ValueError): deck_structure(6,4,1,{})
 def test_solver(self):
  r=deck_candidate_search(6,4,1.0,P,[
   {"nome":"a","espacamento_barrote":0.4,"vao_max_barrote":2.0,"custo_m_linear_declarado":10,"fonte":"e","data":"2026-12-27"},
   {"nome":"b","espacamento_barrote":0.6,"vao_max_barrote":2.0,"custo_m_linear_declarado":10,"fonte":"e","data":"2026-12-27"}])
  self.assertEqual(r["escolhido"]["candidato"],"b")
 def test_stair(self):
  e=stair_deck(1.5,1.2,{"fonte":"e","data":"2026-12-27","espelho_max":0.19,"piso":0.28,"espacamento_longarina_max":0.6})
  self.assertEqual(e["espelhos"],8);self.assertEqual(e["longarinas"],3)
  self.assertTrue(e["corrimao_obrigatorio_premissa"])
 def test_railing_gate(self):
  r=railing_run(10,{"fonte":"e","data":"2026-12-27","espacamento_poste_max":2,"vao_max_balaustre":0.12,"altura":1.1},portao_m=1.0)
  self.assertGreater(r["balaustres"],50)
  with self.assertRaises(ValueError): railing_run(1,{"fonte":"e","data":"d","espacamento_poste_max":2,"vao_max_balaustre":.1,"altura":1},portao_m=1)
 def test_cut_stock(self):
  c=cut_list_stock([{"qtd":4,"comp_m":2.9},{"qtd":2,"comp_m":1.4}],3.0)
  self.assertEqual(c["barras_estoque"],5)
  with self.assertRaises(ValueError): cut_list_stock([{"qtd":1,"comp_m":4}],3)
 def test_rock_border_toggle(self):
  prem={"fonte":"e","data":"2026-12-27","espacamento":0.5,"mistura":{"pequena":.5,"media":.3,"grande":.2},"diametros":{"pequena":.3,"media":.5,"grande":.8},"densidade_kg_m3":2600}
  r=rock_border([{"comp_m":10,"ligada":True},{"comp_m":6,"ligada":False}],prem)
  self.assertEqual(r["pedras"],20);self.assertEqual(r["comprimento_ligado_m"],10)
  self.assertGreater(r["peso_kg"],0)
  r2=rock_border([{"comp_m":10,"ligada":True}],prem)
  self.assertEqual(r["por_tamanho"],r2["por_tamanho"])  # seed reproduzivel
 def test_waterfall(self):
  w=waterfall_stream([0.4,0.35,0.25],1.2,{"fonte":"e","data":"2026-12-27","lamina_m":0.03,"coef_vertedouro":1.84,"perda_carga_m":0.6},
                     riacho=[{"comp_m":5,"desnivel_m":0.3},{"comp_m":4,"desnivel_m":0.2}])
  self.assertEqual(w["queda_total_m"],1.0);self.assertGreater(w["vazao_l_s"],0)
  self.assertEqual(w["altura_manometrica_m"],1.6)
  self.assertEqual(w["riacho"]["sentido"],"cascata_para_lago")
 def test_waterfall_no_friction_absence(self):
  w=waterfall_stream([0.5],1,{"fonte":"e","data":"d","lamina_m":0.02,"coef_vertedouro":1.8})
  self.assertIsNone(w["altura_manometrica_m"]);self.assertIn("ausencia_declarada",w)
 def test_chief_room_manual_preserved(self):
  r=chief_deck_room({"fonte":"e","data":"2026-12-27","largura":6,"profundidade":4,"altura":1.0,"premissa":P},
                    manual=[{"tipo":"banco_manual"}])
  self.assertEqual(len(r["manuais_preservados"]),1)
 def test_plank_patterns(self):
  prem={"fonte":"e","data":"d","largura_tabua":0.14,"perda_pct":10,"perimetro_inlay_m":8}
  a=plank_pattern(6,4,prem,"reto");b=plank_pattern(6,4,prem,"espinha_peixe")
  self.assertGreater(b["linear_tabua_m"],a["linear_tabua_m"])
  self.assertEqual(plank_pattern(6,4,prem,"inlay")["inlay_m"],8)
 def test_stair_opening(self):
  r=stair_to_terrain(1.5,1.2,{"fonte":"e","data":"d","espelho_max":.19,"piso":.28,"espacamento_longarina_max":.6},10)
  self.assertEqual(r["guarda_corpo_restante_m"],8.8)
 def test_lattice_tiered(self):
  self.assertEqual(lattice_under_deck(20,1.2,{"fonte":"e","data":"d","area_modulo_m2":2.4})["modulos"],10)
  self.assertTrue(tiered_alignment([{"offset_m":0.1},{"offset_m":0.1}])["alinhados"])
  self.assertFalse(tiered_alignment([{"offset_m":0.1},{"offset_m":0.2}])["alinhados"])
 def test_45_boards(self):
  a=deck_structure(6,4,0.8,P);b=deck_structure(6,4,0.8,P,direcao_tabua_deg=45)
  self.assertGreater(b["total_linear_m"],a["total_linear_m"])
if __name__=="__main__": unittest.main()
