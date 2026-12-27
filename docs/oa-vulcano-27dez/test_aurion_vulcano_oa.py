import copy,json,unittest
from aurion_vulcano_oa import *
class T(unittest.TestCase):
 def setUp(self): self.p=premissas_ensaio_kitnets(); self.r=fluxo_oa(self.p,aberturas=[{"nome":"porta","x_m":4.5,"y_m":3.75}])
 def test_contagens(self): self.assertEqual((self.r["modelo_resumo"]["pilares"],self.r["modelo_resumo"]["vigas"],self.r["modelo_resumo"]["lajes"]),(30,44,16))
 def test_area(self): self.assertEqual(self.r["modelo_resumo"]["area_pavimento_m2"],135.0)
 def test_carga_reconcilia(self): self.assertEqual(self.r["analise"]["carga_total_base_kN"],2268.0)
 def test_pilar_max(self): self.assertEqual(self.r["analise"]["pilar_max_kN"],283.5)
 def test_quant_soma(self):
  q=self.r["quantitativo"]; self.assertAlmostEqual(q["concreto_m3"],q["concreto_pilar_m3"]+q["concreto_viga_m3"]+q["concreto_laje_m3"],places=3)
 def test_barras_atendem(self):
  for b in self.r["quantitativo"]["barras"]: self.assertGreaterEqual(b["as_prov_mm2"]+0.01,b["as_req_mm2"])
 def test_clash(self): self.assertTrue(self.r["clash"])
 def test_sinapi_sem_preco(self): self.assertTrue(all(f["preco"] is None for f in self.r["sinapi"]))
 def test_fundacao_recusa(self): self.assertEqual(self.r["fundacao"]["recusa"],"FUNDACAO_SEM_SONDAGEM")
 def test_lote_ok(self): self.assertEqual(self.r["lote"]["lote_m2"],300)
 def test_lote_recusa(self):
  with self.assertRaises(Recusa) as c: validar_lote(10,20,"multifamiliar")
  self.assertEqual(c.exception.codigo,"LOTE_ABAIXO_MINIMO_LAVRAS")
 def test_sem_fonte(self):
  p=copy.deepcopy(self.p); del p["fonte"]
  with self.assertRaises(Recusa): lancar_estrutura(p)
 def test_determinismo(self):
  a=fluxo_oa(self.p); b=fluxo_oa(self.p); a.pop("_modelo"); b.pop("_modelo")
  self.assertEqual(json.dumps(a,sort_keys=True),json.dumps(b,sort_keys=True))
 def test_svg_selo(self): self.assertIn("RT 0/21",prancha_svg(self.r["_modelo"],self.r["quantitativo"]))
 def test_selo(self): self.assertEqual(self.r["selo"]["rt"],"")
if __name__=="__main__": unittest.main()
