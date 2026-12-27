import copy
import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
from aurion_paginacao import RecusaPaginacao, modelo_golden
from aurion_paginacao_f5 import (CAMERA, hash_f5, montar_frames, png_bytes,
                                 render_frame, sequencia_blocos, validar_frames)


class TestF5(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pacote, cls.blocos = sequencia_blocos()
        cls.frames = montar_frames(cls.blocos)

    def test_contador_final_1274_reconciliado(self):
        self.assertEqual(len(self.blocos), 1274)
        self.assertEqual(self.pacote["quantitativo_por_tipo"],
                         {"canaleta": 11, "inteiro": 1193, "meio": 70})
        self.assertEqual(self.frames[-1]["blocos_visiveis"], 1274)
        self.assertEqual(self.frames[-1]["por_tipo"],
                         {"inteiro": 1193, "meio": 70, "canaleta": 11})
        self.assertTrue(validar_frames(self.frames, self.blocos))

    def test_ordem_deterministica_fiada_crescente(self):
        fiadas = [b["fiada"] for b in self.blocos]
        self.assertEqual(fiadas, sorted(fiadas))
        _, blocos2 = sequencia_blocos()
        self.assertEqual([b["bloco_id"] for b in self.blocos],
                         [b["bloco_id"] for b in blocos2])
        self.assertEqual(hash_f5(self.blocos, self.frames),
                         hash_f5(blocos2, montar_frames(blocos2)))

    def test_frames_monotonicos_passo_16(self):
        vis = [f["blocos_visiveis"] for f in self.frames]
        self.assertEqual(vis[0], 0)
        self.assertEqual(len(vis), 81)  # 0 + 79×16 + 1274
        self.assertTrue(all(b > a for a, b in zip(vis, vis[1:])))
        self.assertTrue(all(b - a <= 16 for a, b in zip(vis, vis[1:])))

    def test_camera_seed_fixos_sem_jitter(self):
        self.assertEqual(CAMERA["seed"], 20261227)
        self.assertEqual(CAMERA["jitter"], 0)
        self.assertIn("fixa", CAMERA["movimento"])

    def test_instancing_max_3_draw_calls(self):
        for f in self.frames:
            self.assertLessEqual(f["instancing"]["draw_calls"], 3)
            self.assertEqual(f["instancing"]["instancias"], f["blocos_visiveis"])
            self.assertEqual(sum(f["instancing"]["batches_por_tipo"].values()),
                             f["blocos_visiveis"])

    def test_manifesto_adulterado_recusa(self):
        frames = copy.deepcopy(self.frames)
        frames[10]["por_tipo"]["inteiro"] += 1
        with self.assertRaises(RecusaPaginacao):
            validar_frames(frames, self.blocos)

    def test_modelo_divergente_recusa_hash(self):
        modelo = modelo_golden()
        modelo["paredes"][1]["altura_mm"] = 2400
        with self.assertRaises(RecusaPaginacao):
            sequencia_blocos(modelo)

    def test_terreno_fora_da_lei_e_preco_recusam(self):
        modelo = modelo_golden()
        modelo["uso"] = "multifamiliar"
        with self.assertRaisesRegex(RecusaPaginacao, "LC 156/2008"):
            sequencia_blocos(modelo)
        modelo = modelo_golden()
        modelo["preco"] = 1
        with self.assertRaises(RecusaPaginacao):
            sequencia_blocos(modelo)

    def test_render_deterministico_mesmo_frame(self):
        a = png_bytes(render_frame(self.blocos, 640, 1274))
        b = png_bytes(render_frame(self.blocos, 640, 1274))
        self.assertEqual(hashlib.sha256(a).hexdigest(),
                         hashlib.sha256(b).hexdigest())
        c = png_bytes(render_frame(self.blocos, 656, 1274))
        self.assertNotEqual(hashlib.sha256(a).hexdigest(),
                            hashlib.sha256(c).hexdigest())


if __name__ == "__main__":
    unittest.main()
