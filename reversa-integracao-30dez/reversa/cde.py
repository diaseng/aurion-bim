"""FM-2 — ambiente comum de dados: versão, estado, aprovação, issues.
Conceito genérico de gestão documental (WIP -> compartilhado -> publicado
-> arquivado), reutilizável por Aurion e Verilastro. Também ME-4 (quadro
de produção: tarefa/versão/aprovação) sobre a mesma máquina de estados."""
from dataclasses import dataclass, field

TRANSITIONS = {
    "wip": {"compartilhado", "arquivado"},
    "compartilhado": {"publicado", "wip", "arquivado"},
    "publicado": {"arquivado"},
    "arquivado": set(),
}


@dataclass
class Document:
    doc_id: str
    title: str
    state: str = "wip"
    revision: int = 1
    history: list = field(default_factory=list)

    def transition(self, to, actor, note=""):
        if to not in TRANSITIONS[self.state]:
            raise ValueError(f"transição inválida {self.state} -> {to}")
        if to == "publicado" and not actor:
            raise ValueError("publicar exige aprovador nomeado")
        self.history.append({"from": self.state, "to": to, "actor": actor,
                             "note": note, "revision": self.revision})
        self.state = to
        return self

    def new_revision(self, actor):
        if self.state == "arquivado":
            raise ValueError("documento arquivado não recebe revisão")
        self.revision += 1
        self.state = "wip"
        self.history.append({"from": "revisao", "to": "wip", "actor": actor,
                             "note": "", "revision": self.revision})
        return self


@dataclass
class Issue:
    issue_id: str
    title: str
    owner: str
    due: str
    doc_id: str = ""
    status: str = "aberta"
    comments: list = field(default_factory=list)

    def comment(self, author, text):
        self.comments.append({"author": author, "text": text})
        return self

    def close(self, by):
        if self.status == "fechada":
            raise ValueError("issue já fechada")
        self.status = "fechada"
        self.comments.append({"author": by, "text": "fechada"})
        return self


class CDE:
    def __init__(self):
        self.documents = {}
        self.issues = {}

    def add_document(self, doc):
        if doc.doc_id in self.documents:
            raise ValueError("doc_id duplicado")
        self.documents[doc.doc_id] = doc
        return doc

    def add_issue(self, issue):
        if issue.doc_id and issue.doc_id not in self.documents:
            raise ValueError("issue aponta para documento inexistente")
        self.issues[issue.issue_id] = issue
        return issue

    def open_issues(self, owner=None):
        return [i for i in self.issues.values()
                if i.status == "aberta" and (owner is None or i.owner == owner)]

    def published(self):
        return [d for d in self.documents.values() if d.state == "publicado"]

    def audit_trail(self, doc_id):
        return list(self.documents[doc_id].history)


def production_board(tasks):
    """ME-4: agrupa tarefas por estado (a fazer/fazendo/revisão/aprovado)."""
    board = {"a_fazer": [], "fazendo": [], "revisao": [], "aprovado": []}
    for t in tasks:
        if t["state"] not in board:
            raise ValueError(f"estado desconhecido: {t['state']}")
        board[t["state"]].append(t["id"])
    return board


import hashlib as _hashlib, json as _json

def transmittal(cde, doc_ids, recipient, actor):
    """Pacote de remessa: só documentos publicados, com hash do manifesto."""
    docs = []
    for did in doc_ids:
        d = cde.documents[did]
        if d.state != "publicado":
            raise ValueError(f"remessa exige publicado: {did} está {d.state}")
        docs.append({"doc_id": did, "title": d.title, "revision": d.revision})
    manifest = _json.dumps({"recipient": recipient, "docs": docs}, sort_keys=True)
    return {"recipient": recipient, "issued_by": actor, "docs": docs,
            "manifest_sha256": _hashlib.sha256(manifest.encode()).hexdigest()}

def overdue_issues(cde, today):
    """today/due ISO 'YYYY-MM-DD' (comparação lexicográfica válida)."""
    return [i for i in cde.open_issues() if i.due < today]

def publish_gate(cde, doc_id):
    """Publicar bloqueado com issue aberta no documento (FM-2)."""
    blocking = [i.issue_id for i in cde.open_issues() if i.doc_id == doc_id]
    return {"doc_id": doc_id, "can_publish": not blocking, "blocking_issues": blocking}
