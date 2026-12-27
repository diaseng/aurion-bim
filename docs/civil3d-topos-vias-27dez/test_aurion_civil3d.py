import unittest
from aurion_civil3d import *
PTS=[(0,0,100),(10,0,101),(10,10,102),(0,10,101),(5,5,99)]
PRE={"fonte":"ensaio declarado","data":"2026-12-27","altura_secao_m":0.5}
class T(unittest.TestCase):
 def test_tin(self):
  t=tin_with_breaklines(PTS); self.assertGreaterEqual(len(t["triangles"]),4)
 def test_breakline(self):
  t=tin_with_breaklines(PTS,[[(0,5,100.5),(10,5,101.5)]],2.0)
  self.assertGreater(t["breakline_points_inserted"],0)
 def test_volume_plane_flat(self):
  t=tin_with_breaklines([(0,0,101),(10,0,101),(10,10,101),(0,10,101)])
  v=volume_to_plane(t,100); self.assertAlmostEqual(v["corte_m3"],100,3); self.assertEqual(v["aterro_m3"],0)
 def test_stage_monotonic(self):
  t=tin_with_breaklines(PTS); rows=stage_storage(t,[99.5,100,101])
  self.assertLessEqual(rows[0]["volume_m3"],rows[1]["volume_m3"]); self.assertLessEqual(rows[1]["volume_m3"],rows[2]["volume_m3"])
 def test_grading_requires_premise(self):
  t=tin_with_breaklines(PTS)
  with self.assertRaises(ValueError): grading_pad(t,100.5,2,{})
 def test_grading_ok(self):
  t=tin_with_breaklines(PTS); g=grading_pad(t,100.5,2,PRE); self.assertEqual(g["rt"],"")
 def test_corridor(self):
  c=corridor([(0,0,100),(10,0,100.2),(20,0,100.4)],[7,7,7],PRE)
  self.assertEqual(c["comprimento_m"],20); self.assertAlmostEqual(c["volume_prismoidal_m3"],70,3)
 def test_corridor_requires_premise(self):
  with self.assertRaises(ValueError): corridor([(0,0,1),(1,0,1)],[7,7],{})
 def test_duplicate_refused(self):
  with self.assertRaises(ValueError): tin_with_breaklines([(0,0,1),(0,0,2),(1,1,1)])
 def test_hash_deterministic(self):
  self.assertEqual(tin_with_breaklines(PTS)["hash"],tin_with_breaklines(PTS)["hash"])
 def test_area(self):
  t=tin_with_breaklines([(0,0,100),(10,0,100),(10,10,100),(0,10,100)])
  self.assertAlmostEqual(volume_to_plane(t,100)["area_m2"],100,3)
 def test_densify(self):
  self.assertEqual(len(densify_breakline([(0,0,0),(10,0,1)],2.5)),5)
if __name__=="__main__": unittest.main()
