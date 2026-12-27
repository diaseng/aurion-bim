import unittest
from aurion_cde_oa import CDE, Usuario, Recusa, prova_ensaio

def conta():
    c = CDE("Escritório Ensaio (fictício)")
    c.adicionar_usuario(Usuario("admin", "admin_escritorio"))
    c.adicionar_usuario(Usuario("proj", "projetista", ("arquitetura",)), por="admin")
    c.adicionar_usuario(Usuario("rt", "rt"), por="admin")
    c.adicionar_usuario(Usuario("cli", "cliente_leitura"), por="admin")
    return c

class TestCDE(unittest.TestCase):
    def test_prova_ensaio(self):
        r = prova_ensaio()
        self.assertTrue(r["trilha_integra"])
        self.assertEqual(r["documentos"]["modelo-kitnets-12x25"]["estado"], "publicado")
        self.assertEqual(r["documentos"]["modelo-kitnets-12x25"]["versoes"], 2)
        self.assertEqual(r["topico_bcf"]["comentarios"], 2)
        self.assertEqual(r["consentimentos_ativos"], 1)

    def test_primeiro_usuario_admin(self):
        c = CDE("x")
        with self.assertRaises(Recusa) as e:
            c.adicionar_usuario(Usuario("proj", "projetista"))
        self.assertEqual(e.exception.codigo, "PRIMEIRO_USUARIO_ADMIN")

    def test_dado_real_bloqueado(self):
        c = CDE("x")
        with self.assertRaises(Recusa) as e:
            c.adicionar_usuario(Usuario("real", "admin_escritorio", ficticio=False))
        self.assertEqual(e.exception.codigo, "DADO_REAL_BLOQUEADO")

    def test_cliente_nao_versiona(self):
        c = conta()
        with self.assertRaises(Recusa) as e:
            c.versionar("cli", "doc", "arquitetura", "conteudo")
        self.assertEqual(e.exception.codigo, "SEM_PERMISSAO")

    def test_fora_da_disciplina(self):
        c = conta()
        with self.assertRaises(Recusa) as e:
            c.versionar("proj", "doc", "eletrica", "conteudo")
        self.assertEqual(e.exception.codigo, "FORA_DA_DISCIPLINA")

    def test_versao_encadeada_sem_sobrescrever(self):
        c = conta()
        v1 = c.versionar("proj", "doc", "arquitetura", "v1")
        v2 = c.versionar("proj", "doc", "arquitetura", "v2")
        self.assertEqual(v2.anterior_hash, v1.conteudo_hash)
        self.assertEqual(len(c.documentos["doc"].versoes), 2)
        with self.assertRaises(Recusa) as e:
            c.versionar("proj", "doc", "arquitetura", "v2")
        self.assertEqual(e.exception.codigo, "VERSAO_SEM_MUDANCA")

    def test_transicao_invalida_e_publicar(self):
        c = conta()
        c.versionar("proj", "doc", "arquitetura", "v1")
        with self.assertRaises(Recusa) as e:
            c.transicionar("proj", "doc", "publicado")
        self.assertEqual(e.exception.codigo, "TRANSICAO_INVALIDA")
        c.transicionar("proj", "doc", "compartilhado")
        with self.assertRaises(Recusa) as e:
            c.transicionar("proj", "doc", "publicado")
        self.assertEqual(e.exception.codigo, "PUBLICAR_EXIGE_ADMIN_OU_RT")
        c.transicionar("rt", "doc", "publicado")
        with self.assertRaises(Recusa) as e:
            c.versionar("proj", "doc", "arquitetura", "v2")
        self.assertEqual(e.exception.codigo, "DOCUMENTO_FECHADO")

    def test_bcf_exige_elemento(self):
        c = conta()
        c.versionar("proj", "doc", "arquitetura", "v1")
        with self.assertRaises(Recusa) as e:
            c.comentar_bcf("rt", "doc", "", "titulo", "texto")
        self.assertEqual(e.exception.codigo, "BCF_SEM_ELEMENTO")

    def test_compartilhar_exige_consentimento(self):
        c = conta()
        c.versionar("proj", "doc", "arquitetura", "v1")
        with self.assertRaises(Recusa) as e:
            c.compartilhar("admin", "doc", "cli")
        self.assertEqual(e.exception.codigo, "COMPARTILHAR_SEM_CONSENTIMENTO")
        with self.assertRaises(Recusa) as e:
            c.consentir_compartilhamento("admin", "doc", "cli", "")
        self.assertEqual(e.exception.codigo, "CONSENTIMENTO_SEM_FINALIDADE")
        c.consentir_compartilhamento("admin", "doc", "cli", "anteprojeto")
        envio = c.compartilhar("admin", "doc", "cli")
        self.assertEqual(envio["finalidade"], "anteprojeto")
        c.revogar_consentimento("admin", "doc", "cli")
        with self.assertRaises(Recusa):
            c.compartilhar("admin", "doc", "cli")

    def test_consentimento_versao_antiga(self):
        c = conta()
        c.versionar("proj", "doc", "arquitetura", "v1")
        c.consentir_compartilhamento("admin", "doc", "cli", "anteprojeto")
        c.versionar("proj", "doc", "arquitetura", "v2")
        with self.assertRaises(Recusa) as e:
            c.compartilhar("admin", "doc", "cli")
        self.assertEqual(e.exception.codigo, "CONSENTIMENTO_VERSAO_ANTIGA")

    def test_trilha_adulterada_detectada(self):
        c = conta()
        c.versionar("proj", "doc", "arquitetura", "v1")
        self.assertTrue(c.verificar_trilha())
        c.trilha[0]["detalhe"]["papel"] = "rt"
        self.assertFalse(c.verificar_trilha())

    def test_selo_rt_vazio(self):
        r = prova_ensaio()
        self.assertEqual(r["selo"]["rt"], "")
        self.assertIn("RT 0/21", r["selo"]["estado"])

if __name__ == "__main__":
    unittest.main()
