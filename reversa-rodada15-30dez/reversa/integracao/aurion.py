"""Encaixe Aurion: viewer + CDE + clash + interop sobre elementos do modelo."""
from .. import cde as cde_mod, clash, interop, kernel, viewer


def coordenar_modelo(project_id, elements, secret, base_url="https://viewer.local",
                     min_clearance=0.05, now=None):
    """elements: [{id,type,discipline,bbox,footprint?,z?,props?}]
    Fluxo: clash (bbox e footprint se houver) -> issues no CDE -> gate de
    publicação -> manifesto/link só-leitura -> IFC c/ propriedades + DXF."""
    report = clash.clash_report(elements, min_clearance=min_clearance)
    fp = [e for e in elements if e.get("footprint") and e.get("z")]
    fp_report = clash.clash_footprints(fp, min_clearance) if len(fp) > 1 else None
    store = cde_mod.CDE()
    doc = store.add_document(cde_mod.Document(f"{project_id}-modelo", "Modelo federado"))
    for n, c in enumerate(report["clashes"], 1):
        store.add_issue(cde_mod.Issue(f"CLASH-{n}", f"{c['a']} x {c['b']}",
                                      owner="coordenacao", due="2027-01-15",
                                      doc_id=doc.doc_id))
    gate = cde_mod.publish_gate(store, doc.doc_id)
    manifest = viewer.viewer_manifest(project_id, elements)
    link = viewer.make_viewer_link(base_url, project_id, secret, now=now)
    ifc = interop.write_ifc_with_properties(project_id, elements)
    dxf_lines = [(e["bbox"][0], e["bbox"][1], e["bbox"][3], e["bbox"][4],
                  e.get("discipline") or "0") for e in elements]
    solid_els = [e for e in elements if e.get("mesh") or e.get("solid")]
    clash_solido = (kernel.clash_solids(solid_els, min_clearance=min_clearance)
                    if len(solid_els) > 1 else None)
    ifc_brep = None
    if solid_els:
        brep_text = kernel.write_ifc_brep(project_id, solid_els)
        ifc_brep = {"leitura": kernel.read_ifc_brep(brep_text),
                    "validacao": interop.validate_step(brep_text)}
    return {"clash": report, "clash_solido": clash_solido,
            "ifc_brep": ifc_brep, "clash_footprint": fp_report,
            "clash_groups": clash.group_clashes(report),
            "publish_gate": gate, "manifest": manifest, "viewer_link": link,
            "ifc_valid": interop.validate_step(ifc),
            "ifc_properties": interop.read_ifc_properties(ifc),
            "dxf_roundtrip": interop.dxf_roundtrip(dxf_lines),
            "dwg": interop.dwg_status(),
            "note": "adaptador+kernel fiados e provados; merge no código nativo do produto = posterior"}
