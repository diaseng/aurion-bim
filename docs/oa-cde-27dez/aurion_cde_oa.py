"""Aurion CDE OA colaboração: conta/papéis -> versões/hash -> BCF -> trilha.

Engenharia reversa limpa do OA nº 9 Colaboração em CDE do Projeto
Construa Brasil (AltoQi Visus Collab x Trimble Connect nas fontes);
sem copiar tela/texto/dataset/biblioteca. Fluxo próprio:
conta do escritório (usuários fictícios de ensaio, dado real bloqueado)
-> papéis/permissões por disciplina -> documento/modelo versionado com
hash SHA-256 encadeado (versão nova nunca sobrescreve) -> estados
WIP/compartilhado/publicado/arquivado com transição só por papel
autorizado -> comentários estilo BCF ligados a GUID -> compartilhamento
só com consentimento registrado e revogável -> trilha de auditoria
append-only com hash encadeado verificável.

Regras da casa: software é ferramenta, veredito do RT, selo RT vazio
0/21, assinatura/ART ato do RT; permissão ausente = recusa nomeada
fail-closed, sem clamp; compartilhamento sem consentimento = recusa;
determinístico, somente stdlib, nenhuma UI tocada (interface congelada).
"""
from __future__ import annotations
import hashlib, json, uuid
from dataclasses import dataclass, field

SELO = {"ferramenta": "Aurion BIM — CDE OA colaboração",
        "estado": "anteprojeto — RT 0/21", "rt": "",
        "veredito": "profissional habilitado (RT)",
        "aviso": "Ambiente comum de dados rastreável. Veredito e responsabilidade técnica são do RT."}
PAPEIS = ("admin_escritorio", "projetista", "rt", "cliente_leitura", "convidado")
PERMISSOES = {
    "admin_escritorio": {"gerir_usuarios", "versionar", "comentar", "compartilhar", "transicionar", "ler"},
    "projetista": {"versionar", "comentar", "transicionar", "ler"},
    "rt": {"comentar", "transicionar", "ler", "concordar"},
    "cliente_leitura": {"ler", "comentar"},
    "convidado": {"ler"},
}
ESTADOS = ("wip", "compartilhado", "publicado", "arquivado")
TRANSICOES = {"wip": {"compartilhado", "arquivado"},
              "compartilhado": {"publicado", "wip", "arquivado"},
              "publicado": {"arquivado"},
              "arquivado": set()}

class Recusa(Exception):
    def __init__(self, codigo, motivo, destrave):
        super().__init__(f"{codigo}: {motivo} | destrave: {destrave}")
        self.codigo, self.motivo, self.destrave = codigo, motivo, destrave

def _hash(*p):
    return hashlib.sha256("|".join(map(str, p)).encode()).hexdigest()

def _guid(*p):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "aurion-cde-oa:" + "|".join(map(str, p))))

@dataclass
class Usuario:
    nome: str; papel: str; disciplinas: tuple = ()
    ficticio: bool = True
    @property
    def guid(self): return _guid("usuario", self.nome, self.papel)
    def validar(self):
        if self.papel not in PAPEIS:
            raise Recusa("PAPEL_DESCONHECIDO", self.papel, "usar papel do registro")
        if not self.ficticio:
            raise Recusa("DADO_REAL_BLOQUEADO", self.nome,
                         "ensaio só com usuário fictício até decisão separada do dono")

@dataclass
class Versao:
    numero: int; autor: str; conteudo_hash: str; anterior_hash: str; nota: str = ""
    conteudo_puro_hash: str = ""

@dataclass
class Documento:
    nome: str; disciplina: str
    estado: str = "wip"
    versoes: list = field(default_factory=list)
    @property
    def guid(self): return _guid("documento", self.disciplina, self.nome)
    @property
    def hash_atual(self): return self.versoes[-1].conteudo_hash if self.versoes else ""

@dataclass
class TopicoBCF:
    titulo: str; documento_guid: str; elemento_guid: str; autor: str
    status: str = "aberto"; comentarios: list = field(default_factory=list)
    @property
    def guid(self): return _guid("bcf", self.documento_guid, self.elemento_guid, self.titulo)

class CDE:
    """Conta/PDM de ensaio: tudo fictício, trilha append-only encadeada."""
    def __init__(self, escritorio):
        self.escritorio = escritorio
        self.usuarios = {}
        self.documentos = {}
        self.topicos = {}
        self.consentimentos = {}  # (documento_guid, destinatario) -> dict
        self.trilha = []
        self._ultimo_hash = "GENESIS"

    def _registrar(self, evento, ator, detalhe):
        h = _hash(self._ultimo_hash, evento, ator, json.dumps(detalhe, sort_keys=True))
        self.trilha.append({"seq": len(self.trilha) + 1, "evento": evento,
                            "ator": ator, "detalhe": detalhe,
                            "anterior": self._ultimo_hash, "hash": h})
        self._ultimo_hash = h
        return h

    def verificar_trilha(self):
        anterior = "GENESIS"
        for e in self.trilha:
            if e["anterior"] != anterior:
                return False
            if e["hash"] != _hash(anterior, e["evento"], e["ator"],
                                  json.dumps(e["detalhe"], sort_keys=True)):
                return False
            anterior = e["hash"]
        return True

    def _usuario(self, nome):
        if nome not in self.usuarios:
            raise Recusa("USUARIO_DESCONHECIDO", nome, "cadastrar usuário fictício na conta")
        return self.usuarios[nome]

    def _exigir(self, usuario, permissao, disciplina=None):
        if permissao not in PERMISSOES[usuario.papel]:
            raise Recusa("SEM_PERMISSAO", f"{usuario.nome} ({usuario.papel}) sem {permissao}",
                         "admin do escritório concede papel compatível")
        if disciplina and usuario.disciplinas and disciplina not in usuario.disciplinas \
                and usuario.papel not in ("admin_escritorio", "rt"):
            raise Recusa("FORA_DA_DISCIPLINA", f"{usuario.nome} fora de {disciplina}",
                         "admin amplia disciplinas do usuário")

    def adicionar_usuario(self, usuario, por=None):
        usuario.validar()
        if self.usuarios:
            ator = self._usuario(por)
            self._exigir(ator, "gerir_usuarios")
        elif usuario.papel != "admin_escritorio":
            raise Recusa("PRIMEIRO_USUARIO_ADMIN", usuario.nome,
                         "primeiro usuário da conta é admin_escritorio")
        self.usuarios[usuario.nome] = usuario
        self._registrar("usuario_adicionado", por or usuario.nome,
                        {"usuario": usuario.nome, "papel": usuario.papel})
        return usuario

    def versionar(self, nome_usuario, nome_doc, disciplina, conteudo, nota=""):
        u = self._usuario(nome_usuario)
        self._exigir(u, "versionar", disciplina)
        doc = self.documentos.get(nome_doc)
        if doc is None:
            doc = Documento(nome_doc, disciplina)
            self.documentos[nome_doc] = doc
        if doc.disciplina != disciplina:
            raise Recusa("DISCIPLINA_DIVERGENTE", nome_doc, "documento mantém disciplina de origem")
        if doc.estado in ("publicado", "arquivado"):
            raise Recusa("DOCUMENTO_FECHADO", f"{nome_doc} em {doc.estado}",
                         "nova revisão nasce de documento em wip/compartilhado")
        anterior = doc.hash_atual or "GENESIS"
        puro = _hash(conteudo)
        if doc.versoes and puro == doc.versoes[-1].conteudo_puro_hash:
            raise Recusa("VERSAO_SEM_MUDANCA", nome_doc, "conteúdo idêntico à versão atual")
        h = _hash(anterior, nome_doc, conteudo)
        v = Versao(len(doc.versoes) + 1, nome_usuario, h, anterior, nota, puro)
        doc.versoes.append(v)
        self._registrar("versao_criada", nome_usuario,
                        {"documento": nome_doc, "versao": v.numero, "hash": h})
        return v

    def transicionar(self, nome_usuario, nome_doc, novo_estado):
        u = self._usuario(nome_usuario)
        self._exigir(u, "transicionar")
        doc = self.documentos.get(nome_doc)
        if doc is None:
            raise Recusa("DOCUMENTO_DESCONHECIDO", nome_doc, "versionar antes de transicionar")
        if novo_estado not in TRANSICOES[doc.estado]:
            raise Recusa("TRANSICAO_INVALIDA", f"{doc.estado} -> {novo_estado}",
                         "seguir wip -> compartilhado -> publicado -> arquivado")
        if novo_estado == "publicado" and u.papel not in ("admin_escritorio", "rt"):
            raise Recusa("PUBLICAR_EXIGE_ADMIN_OU_RT", nome_usuario,
                         "publicação é ato de admin do escritório ou RT")
        anterior = doc.estado
        doc.estado = novo_estado
        self._registrar("transicao", nome_usuario,
                        {"documento": nome_doc, "de": anterior, "para": novo_estado,
                         "hash": doc.hash_atual})
        return doc

    def comentar_bcf(self, nome_usuario, nome_doc, elemento_guid, titulo, texto):
        u = self._usuario(nome_usuario)
        self._exigir(u, "comentar")
        doc = self.documentos.get(nome_doc)
        if doc is None:
            raise Recusa("DOCUMENTO_DESCONHECIDO", nome_doc, "versionar antes de comentar")
        if not elemento_guid:
            raise Recusa("BCF_SEM_ELEMENTO", titulo, "tópico BCF liga a GUID de elemento")
        topico = None
        for t in self.topicos.values():
            if t.titulo == titulo and t.documento_guid == doc.guid:
                topico = t
        if topico is None:
            topico = TopicoBCF(titulo, doc.guid, elemento_guid, nome_usuario)
            self.topicos[topico.guid] = topico
        topico.comentarios.append({"autor": nome_usuario, "texto": texto,
                                   "versao_documento": len(doc.versoes)})
        self._registrar("comentario_bcf", nome_usuario,
                        {"topico": topico.guid, "documento": nome_doc})
        return topico

    def fechar_topico(self, nome_usuario, topico_guid):
        u = self._usuario(nome_usuario)
        self._exigir(u, "comentar")
        t = self.topicos.get(topico_guid)
        if t is None:
            raise Recusa("TOPICO_DESCONHECIDO", topico_guid, "usar GUID de tópico existente")
        t.status = "fechado"
        self._registrar("topico_fechado", nome_usuario, {"topico": topico_guid})
        return t

    def consentir_compartilhamento(self, nome_usuario, nome_doc, destinatario, finalidade):
        u = self._usuario(nome_usuario)
        self._exigir(u, "compartilhar")
        doc = self.documentos.get(nome_doc)
        if doc is None:
            raise Recusa("DOCUMENTO_DESCONHECIDO", nome_doc, "versionar antes de compartilhar")
        if not finalidade:
            raise Recusa("CONSENTIMENTO_SEM_FINALIDADE", destinatario,
                         "declarar finalidade do compartilhamento (LGPD)")
        chave = (doc.guid, destinatario)
        self.consentimentos[chave] = {"documento": nome_doc, "destinatario": destinatario,
                                      "finalidade": finalidade, "por": nome_usuario,
                                      "revogado": False, "hash_versao": doc.hash_atual}
        self._registrar("consentimento", nome_usuario,
                        {"documento": nome_doc, "destinatario": destinatario})
        return self.consentimentos[chave]

    def revogar_consentimento(self, nome_usuario, nome_doc, destinatario):
        u = self._usuario(nome_usuario)
        self._exigir(u, "compartilhar")
        doc = self.documentos.get(nome_doc)
        chave = (doc.guid, destinatario) if doc else None
        if chave not in self.consentimentos:
            raise Recusa("CONSENTIMENTO_INEXISTENTE", destinatario, "nada a revogar")
        self.consentimentos[chave]["revogado"] = True
        self._registrar("consentimento_revogado", nome_usuario,
                        {"documento": nome_doc, "destinatario": destinatario})
        return self.consentimentos[chave]

    def compartilhar(self, nome_usuario, nome_doc, destinatario):
        u = self._usuario(nome_usuario)
        self._exigir(u, "compartilhar")
        doc = self.documentos.get(nome_doc)
        if doc is None:
            raise Recusa("DOCUMENTO_DESCONHECIDO", nome_doc, "versionar antes de compartilhar")
        c = self.consentimentos.get((doc.guid, destinatario))
        if c is None or c["revogado"]:
            raise Recusa("COMPARTILHAR_SEM_CONSENTIMENTO", destinatario,
                         "registrar consentimento com finalidade antes de compartilhar")
        if c["hash_versao"] != doc.hash_atual:
            raise Recusa("CONSENTIMENTO_VERSAO_ANTIGA", nome_doc,
                         "consentimento novo para a versão atual")
        self._registrar("compartilhado", nome_usuario,
                        {"documento": nome_doc, "destinatario": destinatario,
                         "hash": doc.hash_atual})
        return {"documento": nome_doc, "destinatario": destinatario,
                "hash": doc.hash_atual, "finalidade": c["finalidade"]}

    def resumo(self):
        return {"selo": SELO, "escritorio": self.escritorio,
                "usuarios": {n: u.papel for n, u in self.usuarios.items()},
                "documentos": {n: {"disciplina": d.disciplina, "estado": d.estado,
                                   "versoes": len(d.versoes), "hash": d.hash_atual}
                               for n, d in self.documentos.items()},
                "topicos_bcf": len(self.topicos),
                "consentimentos_ativos": sum(1 for c in self.consentimentos.values()
                                             if not c["revogado"]),
                "trilha_eventos": len(self.trilha),
                "trilha_integra": self.verificar_trilha()}

def prova_ensaio():
    """Prova fictícia declarada: escritório ensaio, kitnets 12x25."""
    cde = CDE("Escritório Ensaio (fictício)")
    cde.adicionar_usuario(Usuario("admin.ensaio", "admin_escritorio"))
    cde.adicionar_usuario(Usuario("projetista.ensaio", "projetista",
                                  ("arquitetura", "estrutura")), por="admin.ensaio")
    cde.adicionar_usuario(Usuario("rt.ensaio", "rt"), por="admin.ensaio")
    cde.adicionar_usuario(Usuario("cliente.ensaio", "cliente_leitura"), por="admin.ensaio")
    cde.versionar("projetista.ensaio", "modelo-kitnets-12x25", "arquitetura",
                  "modelo federado ensaio v1", "lançamento")
    cde.versionar("projetista.ensaio", "modelo-kitnets-12x25", "arquitetura",
                  "modelo federado ensaio v2 clash resolvido", "compatibilização")
    cde.versionar("projetista.ensaio", "prancha-arq-01", "arquitetura",
                  "prancha A1 ensaio selo RT vazio", "documentação")
    cde.transicionar("projetista.ensaio", "modelo-kitnets-12x25", "compartilhado")
    t = cde.comentar_bcf("rt.ensaio", "modelo-kitnets-12x25",
                         _guid("elemento", "pilar-P07"), "Pilar P07 x tubulação",
                         "Conferir furo aprovado antes de publicar.")
    cde.comentar_bcf("projetista.ensaio", "modelo-kitnets-12x25",
                     _guid("elemento", "pilar-P07"), "Pilar P07 x tubulação",
                     "Deslocamento sugerido aguardando aprovação, nada automático.")
    cde.transicionar("rt.ensaio", "modelo-kitnets-12x25", "publicado")
    cde.consentir_compartilhamento("admin.ensaio", "modelo-kitnets-12x25",
                                   "cliente.ensaio", "acompanhamento do anteprojeto")
    envio = cde.compartilhar("admin.ensaio", "modelo-kitnets-12x25", "cliente.ensaio")
    r = cde.resumo()
    r["envio"] = envio
    r["topico_bcf"] = {"guid": t.guid, "status": t.status,
                       "comentarios": len(t.comentarios)}
    return r

if __name__ == "__main__":
    print(json.dumps(prova_ensaio(), ensure_ascii=False, indent=2))
