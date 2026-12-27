import unittest
from aurion_mercurio_oa import *

class T(unittest.TestCase):
    def test_demo_reconcilia(self):
        els, ach, rel, bcf = demo_kitnets()
        self.assertTrue(rel["reconciliado"]); self.assertEqual(rel["achados"], len(ach))
        self.assertEqual(len(bcf["topicos"]), len(ach))
    def test_hard_existe(self):
        _, ach, _, _ = demo_kitnets()
        self.assertGreater(sum(1 for x in ach if x["tipo"]=="hard"), 0)
    def test_soft_existe(self):
        _, ach, _, _ = demo_kitnets()
        self.assertGreater(sum(1 for x in ach if x["tipo"]=="soft_clearance"), 0)
    def test_duplicado(self):
        _, ach, _, _ = demo_kitnets()
        self.assertEqual(sum(1 for x in ach if x["tipo"]=="duplicado"), 1)
    def test_sem_fonte_recusa(self):
        a=Elemento("A","estrutura",(0,0,0),(1,1,1)); b=Elemento("B","eletrica",(0,0,0),(1,1,1))
        with self.assertRaises(Recusa): detectar([a,b],{("eletrica","estrutura"):{ "folga_m":0.05}})
    def test_aabb_invalido(self):
        with self.assertRaises(Recusa): Elemento("A","estrutura",(1,0,0),(1,1,1)).validar()
    def test_guid_estavel(self):
        e=Elemento("A","estrutura",(0,0,0),(1,1,1)); self.assertEqual(e.guid,e.guid)
    def test_mitigacao_nunca_automatica(self):
        _,ach,_,_=demo_kitnets()
        self.assertTrue(all(x["aprovacao_mitigacao"]=="pendente_usuario" for x in ach))
    def test_selo_rt_vazio(self):
        _,_,rel,_=demo_kitnets(); self.assertEqual(rel["selo"]["rt"],"")
    def test_par_fora_matriz_ignora(self):
        a=Elemento("A","estrutura",(0,0,0),(1,1,1)); b=Elemento("B","paisagismo",(0,0,0),(1,1,1))
        self.assertEqual(detectar([a,b],{}),[])
    def test_volume_hard(self):
        a=Elemento("A","estrutura",(0,0,0),(1,1,1)); b=Elemento("B","eletrica",(0.5,0,0),(1.5,1,1))
        m={("eletrica","estrutura"):{ "folga_m":0.05,"fonte":"ensaio","data":"2026-12-27"}}
        ach=detectar([a,b],m); self.assertAlmostEqual(ach[0]["volume"],0.5)
    def test_deterministico(self):
        self.assertEqual(demo_kitnets()[2],demo_kitnets()[2])

if __name__=="__main__": unittest.main()
