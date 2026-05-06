
from __future__ import annotations
import json, sys
from pathlib import Path
from ifcopenshell import file as ifc_file
import ifcopenshell.api

def run(spec_json: str, out_ifc: str, out_json: str):
    spec = json.loads(Path(spec_json).read_text(encoding="utf-8"))
    fam = spec.get("family") or spec.get("id")
    f = ifc_file(schema="IFC4")
    project = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcProject", name=fam)
    site = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcSite")
    building = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuilding")
    storey = ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcBuildingStorey", name=fam)
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=project, product=site)
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=site, product=building)
    ifcopenshell.api.run("aggregate.assign_object", f, relating_object=building, product=storey)
    elem = ifcopenshell.api.run("root.create_entity", f, ifc_class=spec.get("ifc", {{}}).get("entity", "IfcBuildingElementProxy"), name=fam)
    ifcopenshell.api.run("spatial.assign_container", f, relating_structure=storey, product=elem)
    Path(out_ifc).parent.mkdir(parents=True, exist_ok=True)
    f.write(out_ifc)
    Path(out_json).parent.mkdir(parents=True, exist_ok=True)
    Path(out_json).write_text(json.dumps({{"note": "IFCJSON placeholder"}}, indent=2), encoding="utf-8")

if __name__ == "__main__":
    args = sys.argv[1:]
    spec, ifc_path, json_path = args[1], args[3], args[5]
    run(spec, ifc_path, json_path)
