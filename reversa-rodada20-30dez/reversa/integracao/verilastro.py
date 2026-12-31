"""Encaixe Verilastro: CDE + PLM (controle de mudança documental).
Lançamento NÃO antecipado (destrava 31/12): adaptador segurado, sem campanha,
sem dado real, sem billing — só contrato provado por teste."""
import hashlib, json
from .. import cde as cde_mod, config_plm

LANCAMENTO_SEGURADO = True


def fluxo_documental(documents, changes):
    """documents: [(id,titulo)]; changes: [(eco_id,doc_id,nova_rev,motivo,aprovador)]
    Documento vira item controlado; mudança exige aprovador nomeado (ECO)."""
    store = cde_mod.CDE()
    cm = config_plm.ConfigManager()
    for did, title in documents:
        store.add_document(cde_mod.Document(did, title))
        cm.add_part(did, title, revision="1")
    records = []
    for eco_id, did, new_rev, reason, approver in changes:
        records.append(cm.eco(eco_id, did, new_rev, reason, approver))
        store.documents[did].new_revision(approver)
    return {"documents": {d: {"state": store.documents[d].state,
                              "revision": store.documents[d].revision,
                              "audit": store.audit_trail(d)} for d, _ in documents},
            "changes": records,
            "integridade": verificar_cadeia(cadeia_integridade(changes)),
            "lancamento_segurado": LANCAMENTO_SEGURADO,
            "note": "não antecipar 31/12; rotas/painel reversa provados, merge = posterior"}


def _chain_hash(previous, record):
    payload = previous + json.dumps(record, sort_keys=True,
                                     ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()

def cadeia_integridade(changes):
    """Hash encadeado das mudanças: adulterar um registro quebra os
    seguintes. Prova de integridade do adaptador — lançamento segue
    segurado (não antecipar 31/12), sem dado real/billing/campanha."""
    entries, previous = [], "GENESIS"
    for eco_id, did, new_rev, reason, approver in changes:
        record = {"eco_id": eco_id, "doc_id": did, "new_revision": new_rev,
                  "reason": reason, "approver": approver}
        digest = _chain_hash(previous, record)
        entries.append({**record, "previous": previous, "hash": digest})
        previous = digest
    return {"entries": entries, "head": previous,
            "lancamento_segurado": LANCAMENTO_SEGURADO}

def verificar_cadeia(chain):
    previous = "GENESIS"
    for entry in chain["entries"]:
        record = {k: entry[k] for k in
                  ("eco_id", "doc_id", "new_revision", "reason", "approver")}
        if entry["previous"] != previous or \
                entry["hash"] != _chain_hash(previous, record):
            return {"ok": False, "broken_at": entry["eco_id"]}
        previous = entry["hash"]
    return {"ok": previous == chain["head"], "head": previous,
            "entries": len(chain["entries"])}
