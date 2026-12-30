"""Interoperabilidade provada em subconjunto aberto: DXF (texto), IFC em
STEP (entidades mínimas), GeoJSON, manifesto glTF e CSV de pontos.
DWG binário proprietário NÃO é implementado — lacuna nomeada no relatório;
a rota honesta é DXF aberto + relatório de perdas."""
import csv, io, json


def write_dxf(lines):
    """lines: [(x1,y1,x2,y2,layer)]. DXF ASCII mínimo (SECTION ENTITIES)."""
    out = ["0", "SECTION", "2", "ENTITIES"]
    for x1, y1, x2, y2, layer in lines:
        out += ["0", "LINE", "8", layer, "10", str(x1), "20", str(y1),
                "30", "0.0", "11", str(x2), "21", str(y2), "31", "0.0"]
    out += ["0", "ENDSEC", "0", "EOF"]
    return "\n".join(out) + "\n"


def read_dxf(text):
    toks = [t.strip() for t in text.splitlines()]
    lines, cur = [], None
    i = 0
    while i < len(toks) - 1:
        code, val = toks[i], toks[i + 1]
        if code == "0" and val == "LINE":
            cur = {"layer": "0"}
            lines.append(cur)
        elif cur is not None and code in ("8", "10", "20", "11", "21"):
            cur[{"8": "layer", "10": "x1", "20": "y1", "11": "x2", "21": "y2"}[code]] = \
                val if code == "8" else float(val)
        i += 2
    return lines


def dxf_roundtrip(lines):
    back = read_dxf(write_dxf(lines))
    losses = []
    if len(back) != len(lines):
        losses.append(f"contagem {len(lines)} -> {len(back)}")
    for orig, got in zip(lines, back):
        if abs(orig[0] - got.get("x1", 1e9)) > 1e-9:
            losses.append(f"coordenada divergente em {orig}")
    return {"ok": not losses, "losses": losses, "count": len(back),
            "note": "subconjunto LINE; arcos/texto/hachura fora deste protótipo"}


def write_ifc_step(project_name, elements):
    """IFC STEP mínimo: projeto + elementos com nome/tipo. Não é IFC completo."""
    rows = ["ISO-10303-21;", "HEADER;",
            "FILE_DESCRIPTION(('ViewDefinition [ReferenceView]'),'2;1');",
            f"FILE_NAME('{project_name}.ifc','2026-12-30',('Aurion'),(''),'','','');",
            "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;",
            f"#1=IFCPROJECT('0aurion00000000000001',$,'{project_name}',$,$,$,$,$,$);"]
    for n, e in enumerate(elements, start=2):
        rows.append(f"#{n}=IFCBUILDINGELEMENTPROXY('0aurion{n:014d}',$,'{e['id']}',"
                    f"'{e.get('type','generico')}',$,$,$,$,$);")
    rows += ["ENDSEC;", "END-ISO-10303-21;"]
    return "\n".join(rows) + "\n"


def read_ifc_step(text):
    if "IFC4" not in text:
        raise ValueError("schema IFC4 não declarado")
    elements = []
    for line in text.splitlines():
        if "IFCBUILDINGELEMENTPROXY" in line:
            parts = line.split("'")
            elements.append({"id": parts[3], "type": parts[5]})
    return elements


def ifc_roundtrip(project_name, elements):
    back = read_ifc_step(write_ifc_step(project_name, elements))
    return {"ok": [e["id"] for e in back] == [e["id"] for e in elements],
            "count": len(back),
            "losses": ["geometria/material/propriedades fora do subconjunto mínimo"]}


def parse_geojson(text):
    data = json.loads(text)
    feats = data.get("features", [])
    out = []
    for f in feats:
        geom = f.get("geometry") or {}
        out.append({"type": geom.get("type"), "coordinates": geom.get("coordinates"),
                    "properties": f.get("properties", {})})
    return out


def gltf_manifest(scene_name, nodes):
    """ME-1: manifesto de cena (nós/malhas) p/ pipeline Godot/Blender."""
    return {"asset": {"version": "2.0", "generator": "casa-clean-room"},
            "scene": scene_name,
            "nodes": [{"name": n["name"], "mesh": n.get("mesh"),
                       "translation": list(n.get("translation", (0, 0, 0)))}
                      for n in nodes]}


def layout_points_csv(points):
    """PL-1: pontos de locação p/ trena/estação (CSV)."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["id", "x_m", "y_m", "z_m", "descricao"])
    for p in points:
        w.writerow([p["id"], p["x"], p["y"], p.get("z", 0), p.get("desc", "")])
    return buf.getvalue()


# --- aprofundamento: propriedades IFC, validação STEP, lacuna DWG ---
def dwg_status():
    """DWG binário proprietário: NÃO implementado (lacuna declarada).
    Rota honesta: DXF ASCII aberto + relatório de perdas; ler DWG exigiria
    especificação/licença — não perseguir por raspagem de formato."""
    return {"implemented": False, "format": "DWG binário proprietário",
            "alternative": "DXF ASCII (write_dxf/read_dxf) + dxf_roundtrip",
            "losses_declared": True}

def write_ifc_with_properties(project_name, elements):
    """IFC STEP + IfcPropertySet/IfcPropertySingleValue por elemento."""
    base = write_ifc_step(project_name, elements).splitlines()
    rows = base[:-2]  # sem ENDSEC/END-ISO
    n = 2 + len(elements)
    for e in elements:
        for key, val in sorted(e.get("props", {}).items()):
            rows.append(f"#{n}=IFCPROPERTYSINGLEVALUE('{key}',$,IFCLABEL('{val}'),$);")
            n += 1
        if e.get("props"):
            rows.append(f"#{n}=IFCPROPERTYSET('0aurion{n:014d}',$,'Pset_{e['id']}',$,"
                        f"({','.join('#'+str(n-1-i) for i in range(len(e['props'])))}));")
            n += 1
    rows += ["ENDSEC;", "END-ISO-10303-21;"]
    return "\n".join(rows) + "\n"

def read_ifc_properties(text):
    props = {}
    for line in text.splitlines():
        if "IFCPROPERTYSINGLEVALUE" in line:
            parts = line.split("'")
            props[parts[1]] = parts[3]
    return props

def validate_step(text):
    checks = {"header": "ISO-10303-21;" in text, "schema_ifc4": "IFC4" in text,
              "data_section": "DATA;" in text, "closed": text.rstrip().endswith("END-ISO-10303-21;")}
    return {"ok": all(checks.values()), "checks": checks,
            "note": "validação estrutural mínima; schema completo = lacuna"}
