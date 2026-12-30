"""Encaixe Verilastro: CDE + PLM (controle de mudança documental).
Lançamento NÃO antecipado (destrava 31/12): adaptador segurado, sem campanha,
sem dado real, sem billing — só contrato provado por teste."""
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
            "changes": records, "lancamento_segurado": LANCAMENTO_SEGURADO,
            "note": "não antecipar 31/12; rotas/painel reversa provados, merge = posterior"}
