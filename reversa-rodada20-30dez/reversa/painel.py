"""Painéis mínimos por produto (continuação 2, 30/12/2026).

Regra: nenhum botão falso — cada botão tem data-rota apontando para uma
rota real de reversa.api e dispara fetch POST com o JSON editável do
cartão. Os payloads de exemplo são os mesmos exercitados nos testes E2E.
"""
import html, json

_CUBE_V = [[0,0,0],[1,0,0],[1,1,0],[0,1,0],[0,0,1],[1,0,1],[1,1,1],[0,1,1]]
_CUBE_F = [[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]
_ELEMENTS = [
    {"id": "V1", "type": "viga", "discipline": "EST",
     "bbox": [0, 0, 2.5, 2, 1, 3], "footprint": [[0,0],[2,0],[2,1],[0,1]],
     "z": [2.5, 3], "props": {"material": "concreto"}},
    {"id": "D1", "type": "duto", "discipline": "HID",
     "bbox": [1, 0.2, 2.6, 3, 0.6, 2.9],
     "footprint": [[1,0.2],[3,0.2],[3,0.6],[1,0.6]], "z": [2.6, 2.9],
     "props": {}},
]
_PLIES = [{"angle_deg": a, "thickness_mm": 0.25, "density_kg_m3": 1600,
           "area_m2": 0.5} for a in (0, 90, 90, 0)]
_MATERIAL = {"e1_pa": 120e9, "e2_pa": 10e9, "g12_pa": 5e9, "nu12": 0.3}


def _sfm_sample():
    pts3d = [[x, y, z] for x in (-0.8, 0.0, 0.8)
             for y in (-0.5, 0.5) for z in (4.0, 6.0)]
    def proj(X, tx):
        return [round(800 * (X[0] + tx) / X[2] + 320, 3),
                round(800 * X[1] / X[2] + 240, 3)]
    return {"points1": [proj(X, 0) for X in pts3d],
            "points2": [proj(X, -0.5) for X in pts3d],
            "camera1": {"focal_px": 800, "cx": 320, "cy": 240},
            "camera2": {"focal_px": 800, "cx": 320, "cy": 240,
                        "translation": [-0.5, 0, 0]},
            "tape_reference": {"i": 0, "j": 1, "real_m": 2.0}}


def _bundle_sample():
    pts = [[x, y, z] for x in (-0.8, 0.0, 0.8)
           for y in (-0.5, 0.5) for z in (4.0, 6.0)]
    def proj(X, tx):
        return [round(800 * (X[0] - tx) / X[2] + 320, 3),
                round(800 * X[1] / X[2] + 240, 3)]
    obs = [[proj(X, tx) for tx in (0.0, 0.6, 1.2)] for X in pts]
    return {"points1": [row[0] for row in obs],
            "points2": [row[1] for row in obs],
            "threshold_px": 1.0,
            "cameras": [
                {"focal_px": 800, "cx": 320, "cy": 240,
                 "translation": [0, 0, 0]},
                {"focal_px": 800, "cx": 320, "cy": 240,
                 "translation": [-0.62, 0.01, 0]},
                {"focal_px": 800, "cx": 320, "cy": 240,
                 "translation": [-1.18, -0.01, 0]}],
            "observations": obs,
            "points3d": [[X[0] + 0.02, X[1] - 0.02, X[2] + 0.03]
                         for X in pts],
            "tape_reference": {"i": 0, "j": 1, "real_m": 2.0}}

_DXF_SAMPLE = "\n".join(
    ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1032",
     "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES",
     "0", "LINE", "10", "0", "20", "0", "11", "3", "21", "4",
     "0", "LWPOLYLINE", "70", "1", "10", "0", "20", "0",
     "10", "2", "20", "0", "10", "2", "20", "1", "10", "0", "20", "1",
     "0", "ENDSEC", "0", "EOF"])
_DXF_BLOCK_SAMPLE = "\n".join(
    ["0", "SECTION", "2", "BLOCKS",
     "0", "BLOCK", "8", "0", "2", "PORTA", "70", "0", "10", "0", "20", "0",
     "0", "LINE", "8", "0", "10", "0", "20", "0", "11", "1", "21", "0",
     "0", "CIRCLE", "8", "0", "10", "0.5", "20", "0", "40", "0.5",
     "0", "ENDBLK", "8", "0", "0", "ENDSEC",
     "0", "SECTION", "2", "ENTITIES",
     "0", "INSERT", "8", "0", "2", "PORTA", "10", "2", "20", "3",
     "41", "2", "42", "2", "50", "90",
     "0", "ENDSEC", "0", "EOF"])
def _calib_sample():
    pts = [[x, y, z] for x in (-1, 0, 1) for y in (-0.5, 0.5)
           for z in (4, 6)]
    return {"points3d": pts,
            "points2d": [[800 * X[0] / X[2] + 320,
                          800 * X[1] / X[2] + 240] for X in pts],
            "distorted": [[420, 240]], "focal": [800, 800],
            "principal": [320, 240], "k1": -0.1}
_PLANO_A = [[[i / 3, j / 3, 0] for j in range(4)] for i in range(4)]
_PLANO_B = [[[1 + i / 3, j / 3, 0] for j in range(4)] for i in range(4)]

def _dense_sample():
    import random as _random
    rng = _random.Random(7)
    left = [[round(rng.random() * 255) for _ in range(40)]
            for _ in range(24)]
    right = [[left[y][x + 3] if x + 3 < 40 else 0 for x in range(40)]
             for y in range(24)]
    return {"left": left, "right": right, "focal_px": 800,
            "baseline_m": 0.12, "max_disparity": 8, "window": 5}

_BUMP = [[[i / 3, j / 3, 0.5 if i in (1, 2) and j in (1, 2) else 0]
          for j in range(4)] for i in range(4)]

def _feature_sample():
    import random as _random
    rng = _random.Random(11)
    a = [[round(rng.random() * 255) for _ in range(48)] for _ in range(36)]
    b = [[a[y - 2][x - 3] if y >= 2 and x >= 3 else 0
          for x in range(48)] for y in range(36)]
    return {"image_a": a, "image_b": b}

def _mvs_sample():
    import random as _random
    rng = _random.Random(5)
    ref = [[round(rng.random() * 255) for _ in range(40)]
           for _ in range(28)]
    def shift(img, dx):
        return [[img[y][x - dx] if 0 <= x - dx < 40 else 0
                 for x in range(40)] for y in range(28)]
    cam = lambda cx: {"focal_px": 50, "cx": 20, "cy": 14,
                      "center": [cx, 0, 0]}
    return {"images": [ref, shift(ref, 2), shift(ref, -2)],
            "cameras": [cam(0), cam(-0.2), cam(0.2)],
            "depths": [3, 4, 5, 6, 7]}


_DXF_ADV_SAMPLE = "\n".join(
    ["0", "SECTION", "2", "BLOCKS",
     "0", "BLOCK", "8", "0", "2", "JANELA", "70", "0", "10", "0",
     "20", "0", "0", "LINE", "10", "0", "20", "0", "11", "1", "21", "0",
     "0", "ENDBLK", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES",
     "0", "ARC", "10", "0", "20", "0", "40", "2", "50", "0", "51", "90",
     "0", "ELLIPSE", "10", "5", "20", "0", "11", "3", "21", "0",
     "40", "0.3333333333333333", "41", "0", "42", "6.283185307179586",
     "0", "SPLINE", "70", "2", "71", "6", "72", "3",
     "40", "0", "40", "0", "40", "0", "40", "1", "40", "1", "40", "1",
     "10", "0", "20", "5", "10", "1", "20", "6", "10", "2", "20", "5",
     "0", "HATCH", "10", "0", "20", "10", "10", "2", "20", "10",
     "10", "2", "20", "12", "10", "0", "20", "12",
     "0", "INSERT", "2", "JANELA", "10", "10", "20", "10", "70", "3",
     "71", "2", "44", "2", "45", "3",
     "0", "ATTRIB", "10", "10", "20", "9", "1", "120x100",
     "2", "MEDIDA", "0", "SEQEND", "0", "ENDSEC", "0", "EOF"])

def _grid_uv_sample():
    import math as _math
    n, verts, faces = 6, [], []
    for i in range(n):
        for j in range(n):
            verts.append([round(i / (n - 1), 4), round(j / (n - 1), 4),
                          round(0.2 * _math.sin(_math.pi * i / (n - 1))
                                * _math.sin(_math.pi * j / (n - 1)), 4)])
    for i in range(n - 1):
        for j in range(n - 1):
            a, b = i * n + j, (i + 1) * n + j
            faces.append([a, b, a + 1])
            faces.append([b, b + 1, a + 1])
    return {"vertices": verts, "faces": faces}

def _weibull_sample():
    import math as _math
    return {"source": "tempos declarados de exemplo 30/12",
            "failure_times": [round(1000 * (-_math.log(
                1 - (i + 0.5) / 20)) ** 0.5, 2) for i in range(20)],
            "censored_times": [2000, 2000]}

_CUBE_TRIS = [[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],
              [1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]]

def _cube_shell_sample():
    faces = [[[0,0,0],[0,1,0],[1,1,0],[1,0,0]],
             [[0,0,1],[1,0,1],[1,1,1],[0,1,1]],
             [[0,0,0],[1,0,0],[1,0,1],[0,0,1]],
             [[0,1,0],[0,1,1],[1,1,1],[1,1,0]],
             [[0,0,0],[0,0,1],[0,1,1],[0,1,0]],
             [[1,0,0],[1,1,0],[1,1,1],[1,0,1]]]
    patches = []
    for a, b, _c, d in faces:
        patches.append([[[round(a[k] + (b[k]-a[k])*i/3
                                 + (d[k]-a[k])*j/3, 6)
                          for k in range(3)]
                         for j in range(4)] for i in range(4)])
    return {"patches": patches, "samples": 5}


SAMPLES = {
    "aurion": [
        ("Coordenar modelo (clash → CDE → gate → viewer → IFC/DXF)",
         "/api/aurion/coordenar",
         {"project_id": "casa-lavras", "elements": _ELEMENTS,
          "secret": "trocar-em-producao", "min_clearance": 0.05}),
        ("Clash por caixa envolvente", "/api/aurion/clash",
         {"elements": _ELEMENTS, "min_clearance": 0.05}),
        ("Clash sólido de malha (BVH, esfera × caixa)",
         "/api/aurion/clash-solido",
         {"resolution": 14, "min_clearance": 0.05,
          "elements": [
              {"id": "ESF", "discipline": "EST",
               "solid": {"type": "sphere", "center": [0, 0, 0], "radius": 0.6}},
              {"id": "CX", "discipline": "HID",
               "solid": {"type": "box", "center": [0.8, 0, 0],
                         "half": [0.5, 0.5, 0.5]}}]}),
        ("IFC faceted B-rep (casca fechada do sólido CSG)",
         "/api/aurion/ifc-brep",
         {"project_name": "casa-lavras", "resolution": 12,
          "elements": [{"id": "V1", "type": "viga",
                        "props": {"material": "concreto"},
                        "solid": {"op": "subtract",
                                  "a": {"type": "box", "half": [1, 0.3, 0.3]},
                                  "b": {"type": "cylinder", "radius": 0.12,
                                        "height": 2}}}]}),
        ("Penetração volumétrica estimada (esferas, 2 resoluções)",
         "/api/aurion/penetracao",
         {"coarse": 20, "fine": 40,
          "a": {"solid": {"type": "sphere", "center": [0, 0, 0],
                          "radius": 1}},
          "b": {"solid": {"type": "sphere", "center": [1, 0, 0],
                          "radius": 1}}}),
        ("SfM parcial (F + triangulação + escala por trena)",
         "/api/aurion/sfm-parcial", _sfm_sample()),

        ("Clash exato OBB (SAT + MTV, caixas sobrepostas 0,5 m)",
         "/api/aurion/clash-exato",
         {"a": {"type": "box", "center": [0, 0, 0], "half": [1, 1, 1]},
          "b": {"type": "box", "center": [1.5, 0, 0], "half": [1, 1, 1]}}),
        ("Diff de federação entre revisões + regressão de clash",
         "/api/aurion/federacao-diff",
         {"antes": [{"id": "V1", "bbox": [0, 0, 2.5, 2, 1, 3],
                     "props": {"material": "concreto"}},
                    {"id": "D1", "bbox": [1, 0.2, 2.6, 3, 0.6, 2.9],
                     "props": {}}],
          "depois": [{"id": "V1", "bbox": [0, 0, 2.5, 2, 1, 3],
                      "props": {"material": "concreto"}},
                     {"id": "D1", "bbox": [1, 1.2, 2.6, 3, 1.6, 2.9],
                      "props": {}},
                     {"id": "E1", "bbox": [0, 2, 0, 0.2, 2.2, 3],
                      "props": {}}],
          "clash_antes": [{"a": "V1", "b": "D1"}],
          "clash_depois": [{"a": "D1", "b": "E1"}]}),

        ("Volume exato cubo × cubo girado 45° (clipping convexo)",
         "/api/aurion/volume-convexo",
         {"a": {"type": "box", "center": [0, 0, 0], "half": [1, 1, 1]},
          "b": {"type": "obb", "center": [0, 0, 0], "half": [1, 1, 1],
                "axes": [[0.7071067811865476, 0.7071067811865476, 0], [-0.7071067811865476, 0.7071067811865476, 0], [0, 0, 1]]}}),
        ("Esfera × caixa parcial (meia esfera, Simpson declarado)",
         "/api/aurion/esfera-caixa",
         {"sphere": {"center": [1, 0, 0], "radius": 0.5},
          "box": {"center": [0, 0, 0], "half": [1, 1, 1]}}),
        ("Casca fechada IFC4 costurada (cubo: Euler χ=2, volume 1)",
         "/api/aurion/casca-fechada-ifc",
         {"project_name": "aurion-rodada7", "vertices": _CUBE_V,
          "faces": _CUBE_F}),
        ("Booleana não convexa exata (prisma em L × caixa)",
         "/api/aurion/booleana-nao-convexa",
         {"polygon": [[0,0],[2,0],[2,1],[1,1],[1,2],[0,2]],
          "z0": 0, "z1": 1,
          "other": {"type": "box", "center": [1, 1, 1],
                    "half": [0.5, 0.5, 1]}}),
        ("SfM: RANSAC + bundle adjustment (3 câmeras, escala por trena)",
         "/api/aurion/sfm-bundle", _bundle_sample()),
        ("B-rep aparado geral IFC4 (triângulo paramétrico + furo, área exata)",
         "/api/aurion/brep-aparado-geral",
         {"project_name": "aurion-rodada9",
          "spec": {"type": "cylinder", "radius": 1,
                   "outer": [[0, 0], [90, 0], [0, 2]],
                   "holes": [[[10, 0.2], [10, 0.6], [30, 0.2]]]}}),
        ("DXF ASCII (linha 3-4-5 + polilinha fechada) + assinatura DWG",
         "/api/aurion/dxf-leitura",
         {"dxf": _DXF_SAMPLE, "dwg_header": "AC1032"}),
        ("SfM calibração DLT (focal 800) + distorção Brown",
         "/api/aurion/sfm-calibracao", _calib_sample()),
        ("Clash federado BVH + gate CDE (publicação bloqueada c/ clash)",
         "/api/aurion/clash-bvh-cde",
         {"elements": _ELEMENTS, "min_clearance": 0.05,
          "cde_sequence": ["WIP", "SHARED", "PUBLISHED"]}),
        ("Seam B-rep (retângulo cruzando theta=0, área exata)",
         "/api/aurion/seam-brep",
         {"spec": {"type": "cylinder", "radius": 1,
                   "outer": [[350, 0], [10, 0], [10, 2], [350, 2]]}}),
        ("Casca mista: costura corda planar × arco cilíndrico",
         "/api/aurion/casca-mista-costura",
         {"edge_a": [[1, 0, 0], [0, 1, 0]],
          "edge_b": [[1, 0, 0], [0.7071067811865476, 0.7071067811865476, 0],
                     [0, 1, 0]],
          "tolerance_m": 0.3, "normal_a": [0, 0, 1],
          "normal_b": [0, 0, 1]}),
        ("SfM denso estéreo (disparidade 3 px, profundidade 32 m)",
         "/api/aurion/sfm-denso", _dense_sample()),
        ("Pacote BCF zip/XML (issue de clash, escrita + releitura)",
         "/api/aurion/bcf-pacote",
         {"project_name": "aurion-rodada10",
          "issues": [{"title": "clash V1 x D1", "element_id": "V1",
                      "status": "Open", "camera": [5, 5, 5],
                      "description": "interferencia declarada"}]}),
        ("DWG diagnóstico + recusa nomeada (assinatura AC1032, sem parse)",
         "/api/aurion/dwg-diagnostico",
         {"header_text": "AC1032", "size_bytes": 1048576}),
        ("Feições Harris + casamento (deslocamento 3,2 px)",
         "/api/aurion/sfm-feicoes", _feature_sample()),
        ("MVS multi-vista plane-sweep (plano a 5 m, 3 vistas)",
         "/api/aurion/mvs-multivista", _mvs_sample()),
        ("Catálogo paramétrico (flange circular, variantes + BOM)",
         "/api/aurion/catalogo-parametrico",
         {"family": "flange-circular", "qty_per_variant": 2,
          "parameter_grid": {"outer_d_m": [0.2, 0.25],
                             "inner_d_m": [0.1], "t_m": [0.01],
                             "n_holes": [4, 6], "hole_d_m": [0.02],
                             "density_kg_m3": [7850]}}),
        ("Auditoria DXF (camadas, unidade mm, prontidão de conversão)",
         "/api/aurion/dxf-auditoria",
         {"dxf": _DXF_SAMPLE.replace(
             "$ACADVER\n1\nAC1032",
             "$ACADVER\n1\nAC1032\n9\n$INSUNITS\n70\n4")}),
        ("MVS malha densa (plano 5 m, vistas/oclusão, cor por vértice)",
         "/api/aurion/mvs-malha-densa", _mvs_sample()),
        ("Catálogo intercâmbio (CSV + manifesto + reimportação)",
         "/api/aurion/catalogo-intercambio",
         {"family": "flange-circular", "qty_per_variant": 2,
          "parameter_grid": {"outer_d_m": [0.2, 0.25],
                             "inner_d_m": [0.1], "t_m": [0.01],
                             "n_holes": [4, 6], "hole_d_m": [0.02],
                             "density_kg_m3": [7850]}}),
        ("BCF validação profunda (GUID/câmera/status, sem certificação)",
         "/api/aurion/bcf-validacao",
         {"project_name": "aurion-rodada12",
          "issues": [{"title": "clash V1 x D1", "element_id": "V1",
                      "status": "Open", "camera": [5, 5, 5],
                      "description": "interferencia declarada"}]}),
        ("Expansão de blocos DXF (INSERT escala 2, rotação 90°)",
         "/api/aurion/dxf-blocos", {"dxf": _DXF_BLOCK_SAMPLE}),
        ("MVS atlas UV (plano 5 m, cartas + distorção medida)",
         "/api/aurion/mvs-atlas-uv", _mvs_sample()),
        ("Catálogo diff de versões (adição compatível nomeada)",
         "/api/aurion/catalogo-diff",
         {"family": "flange-circular",
          "grid_a": {"outer_d_m": [0.2], "inner_d_m": [0.1],
                     "t_m": [0.01], "n_holes": [4],
                     "hole_d_m": [0.02], "density_kg_m3": [7850]},
          "grid_b": {"outer_d_m": [0.2, 0.25], "inner_d_m": [0.1],
                     "t_m": [0.01], "n_holes": [4],
                     "hole_d_m": [0.02], "density_kg_m3": [7850]}}),
        ("Requisitos tipo IDS (falha nomeada por elemento/regra)",
         "/api/aurion/ids-requisitos",
         {"elements": [{"id": "V1", "type": "viga",
                        "props": {"material": "concreto",
                                  "resistencia_mpa": 30}},
                       {"id": "D1", "type": "duto", "props": {}}],
          "requirements": [
              {"property": "material", "applies_to_type": "viga",
               "required": True, "datatype": "string",
               "allowed_values": ["concreto", "aco"]},
              {"property": "resistencia_mpa",
               "applies_to_type": "viga", "datatype": "number",
               "min": 20, "max": 50},
              {"property": "fabricante", "required": True,
               "datatype": "string"}]}),
        ("DXF entidades avançadas (ARC/ELLIPSE/SPLINE/HATCH/MINSERT)",
         "/api/aurion/dxf-entidades-avancadas",
         {"dxf": _DXF_ADV_SAMPLE}),
        ("UV harmônico cotangente (grade com elevação, distorção)",
         "/api/aurion/mvs-uv-harmonico", _grid_uv_sample()),
        ("Catálogo gate de licença (expirada/sem licença recusadas)",
         "/api/aurion/catalogo-licenca-gate",
         {"as_of": "2026-12-30", "entries": [
             {"sku": "FLG-200", "license": "original-proprio",
              "source": "catálogo original da casa",
              "sha256": "a" * 64},
             {"sku": "FLG-250",
              "license": "licenca-comercial-declarada",
              "source": "fornecedor declarado", "sha256": "b" * 64,
              "expires": "2026-01-01"},
             {"sku": "FLG-300", "source": "origem declarada",
              "sha256": "c" * 64}]}),
        ("Clash intervalo certificado (livre/definitivo nomeados)",
         "/api/aurion/clash-intervalo-certificado",
         {"elements": [
             {"id": "A", "bbox": [0, 0, 0, 1, 1, 1]},
             {"id": "B", "bbox": [2, 0, 0, 3, 1, 1],
              "uncertainty_m": 0.1},
             {"id": "C", "bbox": [0.5, 0, 0, 1.5, 1, 1]}]}),
        ("DXF escritor + round-trip certificado (DWG recusado nomeado)",
         "/api/aurion/dxf-roundtrip",
         {"entities": [
             {"type": "LINE", "p1": [0, 0], "p2": [3, 4]},
             {"type": "CIRCLE", "center": [0, 0], "radius": 1},
             {"type": "ARC", "center": [0, 0], "radius": 2,
              "start_deg": 0, "end_deg": 90},
             {"type": "LWPOLYLINE",
              "points": [[0, 0], [2, 0], [2, 2], [0, 2]],
              "closed": True},
             {"type": "TEXT", "insertion": [0, 3],
              "value": "MEDIDA 120", "height": 0.25}]}),
        ("Catálogo dependências (revogado recusa dependente nomeado)",
         "/api/aurion/catalogo-dependencias",
         {"revoked_skus": ["E"], "entries": [
             {"sku": "A", "license": "licenca-comercial-declarada"},
             {"sku": "B", "license": "mit", "depends_on": ["A"]},
             {"sku": "C", "license": "cc-by", "depends_on": ["B"]},
             {"sku": "D", "license": "mit", "depends_on": ["E"]},
             {"sku": "E", "license": "cc0"}]}),
        ("Atlas UV multi-carta (cubo: 6 cartas, distorção 1)",
         "/api/aurion/mvs-atlas-multicarta",
         {"vertices": _CUBE_V, "faces": _CUBE_TRIS,
          "atlas_px": 1024, "padding_px": 4}),
        ("Clash exato triângulos (segmento de interseção 1 m)",
         "/api/aurion/clash-triangulos-exato",
         {"elements": [
             {"id": "A", "triangles": [[[0,0,0],[2,0,0],[0,2,0]]]},
             {"id": "B", "triangles":
              [[[0.5,0.5,-1],[0.5,0.5,1],[0.5,1.5,0]]]},
             {"id": "C", "triangles": [[[5,5,5],[6,5,5],[5,6,5]]]}]}),
        ("DWG diagnóstico + migração (AC1032 recusado nomeado)",
         "/api/aurion/dwg-migracao-diagnostico",
         {"header_text": "AC1032", "file_size_bytes": 4200000}),
        ("Catálogo ótimo sob orçamento (conflito/dependência)",
         "/api/aurion/catalogo-orcamento-otimo",
         {"budget_brl": 100, "entries": [
             {"sku": "A", "license": "mit", "cost_brl": 60,
              "value": 10, "conflicts": ["B"]},
             {"sku": "B", "license": "cc-by", "cost_brl": 50,
              "value": 9},
             {"sku": "C", "license": "cc0", "cost_brl": 50,
              "value": 9, "depends_on": ["B"]},
             {"sku": "D", "license": "proprietaria-x",
              "cost_brl": 1, "value": 99}]}),
        ("Clash folga certificada (livre/violação nomeados)",
         "/api/aurion/clash-folga-certificada",
         {"clearance_m": 0.5, "elements": [
             {"id": "A", "uncertainty_m": 0.05,
              "triangles": [[[0,0,0],[1,0,0],[0,1,0]]]},
             {"id": "B", "uncertainty_m": 0.05,
              "triangles": [[[0,0,1],[1,0,1],[0,1,1]]]},
             {"id": "C", "uncertainty_m": 0.01,
              "triangles": [[[0,0,0.05],[1,0,0.05],[0,1,0.05]]]}]}),
        ("Cura de casca B-rep (cubo duplicado/flipado: Euler 2)",
         "/api/aurion/brep-casca-cura",
         {"tolerance_m": 1e-6,
          "vertices": _CUBE_V + [[0,0,0],[1,1,1]],
          "faces": [[0,2,1],[0,2,3],[4,5,6],[4,6,7],[0,1,5],
                    [0,5,4],[1,2,9],[1,9,5],[2,3,7],[2,7,9],
                    [3,8,4],[3,4,7]]}),
        ("DWG lote auditoria (2 versões + recusado nomeado)",
         "/api/aurion/dwg-lote-auditoria",
         {"files": [
             {"name": "planta-a.dwg", "header_text": "AC1032",
              "file_size_bytes": 4200000},
             {"name": "planta-b.dwg", "header_text": "AC1015",
              "file_size_bytes": 900000},
             {"name": "notas.dxf", "header_text": "DXF"}]}),
        ("Catálogo Pareto custo×valor (orçamentos declarados)",
         "/api/aurion/catalogo-pareto-orcamento",
         {"budgets_brl": [0, 50, 100, 110], "entries": [
             {"sku": "A", "license": "mit", "cost_brl": 60,
              "value": 10, "conflicts": ["B"]},
             {"sku": "B", "license": "cc-by", "cost_brl": 50,
              "value": 9},
             {"sku": "C", "license": "cc0", "cost_brl": 50,
              "value": 9, "depends_on": ["B"]}]}),
        ("Clash varredura contínua (sobreposição t=1–3 s exata)",
         "/api/aurion/clash-varredura-continua",
         {"moving_box": [-2, 0, 0, -1, 1, 1],
          "velocity_m_s": [1, 0, 0],
          "static_box": [0, 0, 0, 1, 1, 1],
          "duration_s": 4, "clearance_m": 0.5}),
        ("Booleana caixas exata (união V=1,5 área=8)",
         "/api/aurion/brep-booleana-caixas-exata",
         {"operation": "union",
          "boxes_a": [[0, 0, 0, 1, 1, 1]],
          "boxes_b": [[0.5, 0, 0, 1.5, 1, 1]]}),
        ("IFC geométrico (extrusão + propriedades)",
         "/api/aurion/ifc-geometrico",
         {"project_name": "casa-lavras", "elements": _ELEMENTS}),
        ("Layout generativo restrições (lote 10×20, unidade 4×5)",
         "/api/aurion/layout-generativo",
         {"site_w_m": 10, "site_d_m": 20, "unit_w_m": 4,
          "unit_d_m": 5, "setback_m": 1,
          "keepouts": [[0, 15, 10, 20]]}),
        ("Cronograma risco CPM+Monte Carlo (P50/P80)",
         "/api/aurion/cronograma-risco",
         {"tasks": [
             {"id": "fundacao", "optimistic_days": 8,
              "most_likely_days": 10, "pessimistic_days": 16},
             {"id": "estrutura", "optimistic_days": 18,
              "most_likely_days": 22, "pessimistic_days": 34,
              "depends_on": ["fundacao"]},
             {"id": "acabamento", "optimistic_days": 12,
              "most_likely_days": 15, "pessimistic_days": 24,
              "depends_on": ["estrutura"]}],
          "trials": 2000, "seed": 30}),
        ("Quantitativo por tipo (preço sem fonte recusado)",
         "/api/aurion/quantitativo",
         {"elements": [
             {"id": "V1", "type": "viga", "bbox": [0, 0, 2.5, 2, 1, 3]},
             {"id": "P1", "type": "pilar",
              "bbox": [0, 0, 0, 0.3, 0.3, 2.5]}],
          "waste_factor": 0.05,
          "unit_prices": {"viga": 900}}),
        ("Avanço obra × plano (SPI/CPI declarado)",
         "/api/aurion/avanco-obra",
         {"planned_pct": 50, "observed_pct": 40,
          "budget_brl": 400000, "actual_cost_brl": 175000,
          "planned_days": 180, "elapsed_days": 90}),
        ("DWG cabeçalho + quarentena (recusa parse binário)",
         "/api/aurion/dwg-cabecalho-quarentena",
         {"header": "AC1032", "file_size_bytes": 204800,
          "filename": "planta.dwg"}),
        ("B-rep auditoria topológica (cubo fechado, Euler=2)",
         "/api/aurion/brep-auditoria-topologica",
         {"vertex_count": 8,
          "faces": [{"edges": [["a","d"],["d","c"],["c","b"],["b","a"]]},
                    {"edges": [["e","f"],["f","g"],["g","h"],["h","e"]]},
                    {"edges": [["a","b"],["b","f"],["f","e"],["e","a"]]},
                    {"edges": [["d","h"],["h","g"],["g","c"],["c","d"]]},
                    {"edges": [["a","e"],["e","h"],["h","d"],["d","a"]]},
                    {"edges": [["b","c"],["c","g"],["g","f"],["f","b"]]}]}),
        ("Catálogo licença + SINAPI UF/regime/data-base",
         "/api/aurion/catalogo-licenca-sinapi",
         {"items": [
             {"name": "porta", "license": "declarada",
              "source": "catálogo do cliente", "sinapi_price_brl": 850,
              "uf": "MG", "regime": "desonerado",
              "data_base": "2026-11"},
             {"name": "janela", "sinapi_price_brl": 1200}]}),
        ("Diff de revisões declaradas",
         "/api/aurion/diff-revisoes",
         {"revision_a": [{"id": "P1", "type": "parede", "h": 2.8},
                         {"id": "P2", "type": "parede", "h": 2.8}],
          "revision_b": [{"id": "P1", "type": "parede", "h": 3.0},
                         {"id": "P3", "type": "porta", "h": 2.1}]}),
        ("B-rep tolerância/costura declarada",
         "/api/aurion/brep-tolerancia-costura",
         {"tolerance_m": 0.001,
          "edges": [{"id": "E1", "length_m": 1.0, "gap_m": 0.0005},
                    {"id": "E2", "length_m": 0.8, "gap_m": 0.004},
                    {"id": "E3", "length_m": 0.0002, "gap_m": 0.0}]}),
        ("Saúde do modelo (completude, nada inventado)",
         "/api/aurion/saude-modelo",
         {"elements": [
             {"id": "P1", "type": "parede", "material": "bloco",
              "level": "terreo", "classification": "declarada"},
             {"id": "P2", "type": "parede"}]}),
        ("ICP nuvem declarada (rígido, sem levantamento)",
         "/api/aurion/icp-nuvem-declarada",
         {"source": [[0, 0], [1, 0], [0, 1], [1, 1]],
          "target": [[0.1, 0.2], [1.1, 0.2], [0.1, 1.2], [1.1, 1.2]]}),
        ("Substituição de catálogo (licença + SINAPI UF)",
         "/api/aurion/substituicao-catalogo",
         {"original": {"name": "porta", "dims_m": {"w": 0.8, "h": 2.1},
                       "sinapi_price_brl": 850, "uf": "MG",
                       "regime": "desonerado", "data_base": "2026-11"},
          "substitute": {"name": "porta-alt",
                         "dims_m": {"w": 0.802, "h": 2.1},
                         "license": "declarada",
                         "source": "catálogo do cliente",
                         "sinapi_price_brl": 820, "uf": "MG",
                         "regime": "desonerado",
                         "data_base": "2026-11"}}),
    ],
    "harpya": [
        ("Avaliar peça (forma, planificação, laminado, chicote, custo)",
         "/api/harpya/avaliar-peca",
         {"material_source": "cotação declarada 30/12",
          "part": {"id": "PAINEL-1", "vertices": _CUBE_V, "faces": _CUBE_F,
                   "legs_m": [0.2, 0.1], "bends": [[90, 0.005, 0.002, 0.4]],
                   "plies": _PLIES, "material": _MATERIAL,
                   "harness_segments": [{"from": "BAT", "to": "MOTOR",
                       "length_m": 2, "resistivity_ohm_m_mm2": 0.0175,
                       "area_mm2": 2.5, "current_a": 10}],
                   "beam": {"load_n": 1000, "length_m": 3, "e_pa": 200e9,
                            "i_m4": 1e-6},
                   "mass_kg": 2, "material_brl_kg": 50, "process_hours": 1,
                   "rate_brl_h": 80}}),
        ("Laminado ABD completo + falha (resistências declaradas)",
         "/api/harpya/laminado",
         {"plies": _PLIES, "material": _MATERIAL,
          "loads": {"Nx": 100000},
          "strengths": {"xt": 1500e6, "xc": 1200e6, "yt": 50e6,
                        "yc": 200e6, "s": 70e6}}),
        ("Nesting irregular (peça em L + quadrado no entalhe)",
         "/api/harpya/nesting-irregular",
         {"sheet_w": 2, "sheet_d": 2, "spacing": 0,
          "parts": [{"name": "L", "polygon": [[0,0],[2,0],[2,1],[1,1],[1,2],[0,2]]},
                    {"name": "Q", "polygon": [[0,0],[1,0],[1,1],[0,1]]}]}),
        ("SubD: convergência, curvatura e OBJ", "/api/harpya/subd",
         {"vertices": _CUBE_V, "faces": _CUBE_F, "levels": 2}),
        ("Kernel sólido SDF/CSG (caixa − furo cilíndrico + corte)",
         "/api/harpya/kernel-solido",
         {"resolution": 20, "section": {"axis": 2, "value": 0},
          "solid": {"op": "subtract",
                    "a": {"type": "box", "half": [1, 1, 0.5]},
                    "b": {"type": "cylinder", "radius": 0.4, "height": 2}}}),
        ("Superfície NURBS (rede 4×4 com elevação central)",
         "/api/harpya/nurbs",
         {"degree_u": 3, "degree_v": 3, "samples": 9,
          "control_net": [[[i/3, j/3, 0.3 if i in (1, 2) and j in (1, 2) else 0]
                           for j in range(4)] for i in range(4)]}),
        ("Nesting ângulo livre (barra diagonal 45°)",
         "/api/harpya/nesting-angulo",
         {"sheet_w": 1.5, "sheet_d": 1.5, "spacing": 0,
          "parts": [{"name": "barra",
                     "polygon": [[0, 0], [1.8, 0], [1.8, 0.2], [0, 0.2]]}]}),
        ("Nesting multi-start (fibra declarada + retalho)",
         "/api/harpya/nesting-multistart",
         {"sheet_w": 2, "sheet_d": 2, "spacing": 0.01, "shuffles": 8,
          "parts": [{"name": "L", "polygon": [[0,0],[2,0],[2,1],[1,1],[1,2],[0,2]],
                     "allowed_angles_deg": [0, 90, 180, 270]},
                    {"name": "Q", "polygon": [[0,0],[0.9,0],[0.9,0.9],[0,0.9]]},
                    {"name": "R", "polygon": [[0,0],[1.2,0],[1.2,0.4],[0,0.4]]}]}),
        ("Casca facetada: validar/reparar (face virada)",
         "/api/harpya/casca-facetada",
         {"vertices": _CUBE_V, "fill_holes": True,
          "faces": [[0,3,2,1],[7,6,5,4],[0,1,5,4],[1,2,6,5],
                    [2,3,7,6],[3,0,4,7]]}),

        ("Curvatura NURBS analítica (cilindro racional r=1) + limite SubD",
         "/api/harpya/nurbs-curvatura",
         {"degree_u": 2, "degree_v": 1, "u": 0.5, "v": 0.5,
          "control_net": [[[1, 0, 0], [1, 0, 1]], [[1, 1, 0], [1, 1, 1]],
                          [[0, 1, 0], [0, 1, 1]]],
          "weights": [[1, 1], [0.7071067811865476, 0.7071067811865476],
                      [1, 1]],
          "vertices": _CUBE_V, "faces": _CUBE_F}),
        ("Nesting exato pequeno (ótimo provado, 3 quadrados 1,5 em 2×2)",
         "/api/harpya/nesting-exato",
         {"sheet_w": 2, "sheet_d": 2, "spacing": 0,
          "parts": [{"name": "A", "w": 1.5, "d": 1.5},
                    {"name": "B", "w": 1.5, "d": 1.5},
                    {"name": "C", "w": 1.5, "d": 1.5}]}),
        ("IFC superfícies analíticas (cilindro + plano, sem aparo)",
         "/api/harpya/ifc-superficies",
         {"project_name": "harpya-rodada5",
          "faces": [{"type": "cylinder", "radius": 0.3,
                     "origin": [0, 0, 0], "axis": [0, 0, 1]},
                    {"type": "plane", "origin": [0, 0, 1],
                     "axis": [0, 0, 1]}]}),
        ("Tubo varrido SDF (polilinha r=0,2 + volume amostrado)",
         "/api/harpya/varredura",
         {"kind": "pipe", "points": [[0, 0, 0], [1, 0, 0], [1, 1, 0]],
          "radius": 0.2, "probes": [[0.5, 0, 0], [0.5, 0.5, 0]],
          "bounds": [-0.3, -0.3, -0.3, 1.3, 1.3, 0.3], "n": 32}),

        ("Distância exata entre caixas (diagonal, com testemunhas)",
         "/api/harpya/distancia-exata",
         {"a": {"type": "box", "center": [0, 0, 0], "half": [1, 1, 1]},
          "b": {"type": "box", "center": [4, 3, 0], "half": [1, 1, 1]}}),
        ("Face planar aparada IFC4 (retângulo 2×1 com furo circular)",
         "/api/harpya/face-aparada-ifc",
         {"project_name": "harpya-rodada6",
          "face": {"outer": {"type": "polygon",
                             "points": [[0, 0], [2, 0], [2, 1], [0, 1]]},
                   "holes": [{"type": "circle", "center": [1, 0.5],
                              "radius": 0.25}]}}),
        ("Superfície cilíndrica aparada IFC4 (retalho 90°, área exata)",
         "/api/harpya/superficie-aparada-ifc",
         {"project_name": "harpya-rodada7",
          "patch": {"type": "cylinder", "radius": 0.5,
                    "theta0_deg": 0, "theta1_deg": 90,
                    "z0": 0, "z1": 2}}),
        ("Validar casca fechada (cubo: costura/Euler/volume)",
         "/api/harpya/casca-fechada-validar",
         {"vertices": _CUBE_V, "faces": _CUBE_F}),
        ("Superfície cilíndrica com furo IFC4 (área exata líquido)",
         "/api/harpya/superficie-furo-ifc",
         {"project_name": "harpya-rodada8",
          "patch": {"type": "cylinder", "radius": 0.5,
                    "theta0_deg": 0, "theta1_deg": 90, "z0": 0, "z1": 2,
                    "holes": [{"theta0_deg": 30, "theta1_deg": 60,
                               "z0": 0.75, "z1": 1.25}]}}),
        ("Nesting em escala (70 peças, multi-chapa, gap certificado)",
         "/api/harpya/nesting-escala",
         {"sheet_w": 2.44, "sheet_d": 1.22, "spacing": 0.003,
          "parts": [{"name": "painel", "w": 0.6, "d": 0.4, "qty": 40},
                    {"name": "reforco", "w": 0.45, "d": 0.3, "qty": 30,
                     "rotatable": False}]}),
        ("Dano progressivo de laminado [0/90]s (FPF → colapso)",
         "/api/harpya/dano-laminado",
         {"plies": _PLIES, "material": _MATERIAL,
          "loads": {"Nx": 100000},
          "strengths": {"xt": 1500e6, "xc": 1200e6, "yt": 50e6,
                        "yc": 200e6, "s": 70e6},
          "degradation": {"fiber": 0.05, "matrix": 0.1, "shear": 0.1},
          "source": "valores declarados de exemplo 30/12"}),
        ("Classe-A análise (dois planos: G0/G1/G2 exatos, fairness 0)",
         "/api/harpya/classe-a",
         {"patch_a": _PLANO_A, "patch_b": _PLANO_B, "samples": 9}),
        ("Nesting poligonal convexo (8 triângulos, ótimo provado)",
         "/api/harpya/nesting-poligonal",
         {"sheet_w": 2, "sheet_d": 2, "spacing": 0,
          "parts": [{"name": "T", "polygon": [[0, 0], [1, 0], [0, 1]],
                     "qty": 8,
                     "allowed_angles_deg": [0, 90, 180, 270]}]}),
        ("Delaminação Benzeggagh-Kenane (misto 50%, declarado)",
         "/api/harpya/delaminacao",
         {"g_i": 100, "g_ii": 100, "g_ic": 200, "g_iic": 800,
          "eta": 1.5, "source": "valores declarados de exemplo 30/12"}),
        ("B-spline aparada (triângulo em u,v sobre plano, área 0,5)",
         "/api/harpya/bspline-aparada",
         {"control_net": _PLANO_A, "degree_u": 3, "degree_v": 3,
          "trim": [[0, 0], [1, 0], [0, 1]]}),
        ("Classe-A fairing iterativo (bump central, borda fixa)",
         "/api/harpya/classe-a-fairing",
         {"control_net": _BUMP, "iterations": 50, "step": 0.5}),
        ("Nesting não convexo (2 peças em L intertravadas, 100%)",
         "/api/harpya/nesting-nao-convexo",
         {"sheet_w": 3, "sheet_d": 2, "spacing": 0,
          "parts": [{"name": "L", "qty": 2,
                     "polygon": [[0,0],[2,0],[2,1],[1,1],[1,2],[0,2]]}]}),
        ("Fadiga Paris (amplitude constante declarada)",
         "/api/harpya/fadiga-paris",
         {"c": 1e-11, "m": 3, "delta_sigma_mpa": 100,
          "geometry_factor_y": 1.12, "a0_m": 0.001, "ac_m": 0.01,
          "source": "valores declarados de exemplo 30/12"}),
        ("NURBS racional aparada por curva livre (cilindro quarto)",
         "/api/harpya/nurbs-livre-aparada",
         {"degree_u": 2, "degree_v": 1,
          "control_net": [[[1, 0, 0], [1, 0, 2]], [[1, 1, 0], [1, 1, 2]],
                          [[0, 1, 0], [0, 1, 2]]],
          "weights": [[1, 1], [0.7071067811865476, 0.7071067811865476],
                      [1, 1]],
          "trim_curve": {"degree": 2,
                         "control_points": [[0, 0], [0.5, 0], [1, 0],
                                            [1, 0.5], [1, 1], [0.5, 1],
                                            [0, 1], [0, 0.5], [0, 0]]}}),
        ("Classe-A produção: fairing com ponto fixado + highlight",
         "/api/harpya/classe-a-producao",
         {"control_net": _BUMP, "pinned": [[1, 1]], "iterations": 50,
          "step": 0.5, "deviation_weight": 0.05}),
        ("Nesting industrial (barra a 45° + kerf, multi-restart)",
         "/api/harpya/nesting-industrial",
         {"sheet_w": 1.5, "sheet_d": 1.5, "spacing": 0.003,
          "parts": [{"name": "barra",
                     "polygon": [[0, 0], [1.8, 0], [1.8, 0.2],
                                 [0, 0.2]]}]}),
        ("Fadiga espectro rainflow + Miner (S-N declarada)",
         "/api/harpya/fadiga-espectro",
         {"series": [0, 10, 4, 6, 0, 10, 0], "sn_c": 1000000,
          "sn_m": 3, "source": "valores declarados de exemplo 30/12"}),
        ("Costura NURBS (dois planos: gap 0, G1 exato)",
         "/api/harpya/costura-nurbs",
         {"net_a": _PLANO_A, "net_b": _PLANO_B, "tolerance_m": 1e-6}),
        ("Classe-A highlight SVG (bump central, faixas + pente)",
         "/api/harpya/classe-a-highlight",
         {"control_net": _BUMP, "bands": 8}),
        ("Nesting common-line (2 quadrados: corte compartilhado 1 m)",
         "/api/harpya/nesting-common-line",
         {"sheet_w": 2, "sheet_d": 1,
          "parts": [{"name": "Q", "qty": 2,
                     "polygon": [[0, 0], [1, 0], [1, 1], [0, 1]],
                     "allowed_angles_deg": [0]}]}),
        ("Fadiga validação (previsto = observado declarado)",
         "/api/harpya/fadiga-validacao",
         {"sn_c": 1000000, "sn_m": 3,
          "source": "pontos declarados de exemplo 30/12",
          "test_points": [{"range": 10, "cycles_observed": 1000},
                          {"range": 5, "cycles_observed": 8000},
                          {"range": 20, "cycles_observed": 125}]}),
        ("Casca NURBS multi-retalho (2 planos: Euler 1, 6 livres)",
         "/api/harpya/casca-nurbs-costura",
         {"patches": [_PLANO_A, _PLANO_B], "tolerance_m": 1e-6}),
        ("Classe-A arrasto interativo (ponto fixado + fairing)",
         "/api/harpya/classe-a-arrasto",
         {"control_net": _PLANO_A, "point": [1, 1],
          "delta": [0, 0, 0.3], "iterations": 50, "step": 0.5}),
        ("Nesting branch-and-bound (4 quadrados, ótimo certificado)",
         "/api/harpya/nesting-branch-bound",
         {"strip_w": 2,
          "parts": [{"name": "Q", "w": 1, "d": 1, "qty": 4}]}),
        ("Dano validação (delaminação previsto = observado)",
         "/api/harpya/dano-validacao",
         {"source": "pontos declarados de exemplo 30/12",
          "test_points": [
              {"k_per_n2": 0.01, "g_c": 100, "load_observed_n": 100},
              {"k_per_n2": 0.04, "g_c": 100, "load_observed_n": 50},
              {"k_per_n2": 0.01, "g_c": 400,
               "load_observed_n": 200}]}),
        ("SSI plano×NURBS (plano z=0,5: curva comprimento 1)",
         "/api/harpya/nurbs-intersecao-plano",
         {"control_net": [[[i / 3, j / 3, i / 3] for j in range(4)]
                          for i in range(4)],
          "plane_point": [0, 0, 0.5], "plane_normal": [0, 0, 1]}),
        ("Classe-A renderizada SVG (bump, zebra por reflexão)",
         "/api/harpya/classe-a-render-svg",
         {"control_net": _BUMP, "samples": 13, "bands": 8}),
        ("Nesting defeitos/grão (defeito 1×1, gap de chapas 0)",
         "/api/harpya/nesting-defeitos-grao",
         {"sheet_w": 2, "sheet_d": 2, "defects": [[0, 0, 1, 1]],
          "kerf_m": 0.003,
          "parts": [{"name": "Q", "w": 0.99, "d": 0.99, "qty": 4},
                    {"name": "G", "w": 1.5, "d": 0.4,
                     "grain_locked": True}]}),
        ("Confiabilidade Weibull MLE (censura declarada)",
         "/api/harpya/confiabilidade-weibull", _weibull_sample()),
        ("SSI superfície×superfície (plano × rampa: curva 1 m)",
         "/api/harpya/nurbs-ssi-superficies",
         {"net_a": [[[i / 3, j / 3, 0.5] for j in range(4)]
                    for i in range(4)],
          "net_b": [[[i / 3, j / 3, i / 3] for j in range(4)]
                    for i in range(4)]}),
        ("Classe-A interativa HTML/JS (arrastar + zebra no cliente)",
         "/api/harpya/classe-a-interativa-html",
         {"control_net": _PLANO_A, "drag_point": [1, 1],
          "drag_delta": [0, 0, 0.3]}),
        ("Nesting retalhos (retalho 2×1 absorve 2 quadrados, 0 chapa)",
         "/api/harpya/nesting-retalhos",
         {"sheet_w": 2, "sheet_d": 2,
          "remnants": [{"id": "RET-1", "w": 2, "d": 1}],
          "parts": [{"name": "Q", "w": 1, "d": 1, "qty": 2}]}),
        ("Casca fechada volume/Euler (cubo NURBS: V=1, Euler 2)",
         "/api/harpya/casca-volume-convergencia", _cube_shell_sample()),
        ("SSI ramos certificado (plano × rampa: 1 ramo, 45°)",
         "/api/harpya/ssi-ramos-certificado",
         {"net_a": [[[i / 3, j / 3, 0.5] for j in range(4)]
                    for i in range(4)],
          "net_b": [[[i / 3, j / 3, i / 3] for j in range(4)]
                    for i in range(4)]}),
        ("Classe-A WebGL2 shader zebra (GPU não executada aqui)",
         "/api/harpya/classe-a-webgl-shader",
         {"control_net": _BUMP, "bands": 8}),
        ("Nesting escala certificado (8 quadrados: 2 chapas, gap 0)",
         "/api/harpya/nesting-escala-certificado",
         {"sheet_w": 2, "sheet_d": 2,
          "parts": [{"name": "Q", "w": 1, "d": 1, "qty": 8}]}),
        ("Face NURBS com furo (plano 1×1 − furo 0,5² = 0,75)",
         "/api/harpya/nurbs-face-furos",
         {"control_net": _PLANO_A, "grid": 100,
          "holes_uv": [[[0.25,0.25],[0.75,0.25],[0.75,0.75],
                        [0.25,0.75]]]}),
        ("Offset Bézier certificado focal (plano: seguro)",
         "/api/harpya/nurbs-offset-certificado",
         {"control_net": _PLANO_A, "offset_m": 0.1, "samples": 9}),
        ("Classe-A G2 + pente (planos coplanares: saltos 0)",
         "/api/harpya/classe-a-g2-pente",
         {"net_a": _PLANO_A,
          "net_b": [[[1 + i / 3, j / 3, 0] for j in range(4)]
                    for i in range(4)], "samples": 9}),
        ("Nesting faixa exato (4 quadrados faixa 2: comp. 2)",
         "/api/harpya/nesting-faixa-exato",
         {"strip_width_m": 2,
          "parts": [{"name": "Q", "w": 1, "d": 1, "qty": 4}]}),
        ("Filete rolling-ball planos 90° (tangência = raio)",
         "/api/harpya/filete-rolling-ball",
         {"dihedral_deg": 90, "radius_m": 0.05,
          "edge_length_m": 2}),
        ("Dossiê de configuração (BOM/serial)", "/api/harpya/dossie",
         {"parts": [["HB", "aeronave", "A", 0], ["ASA", "asa", "A", 10]],
          "bom": [["HB", "ASA", 2, None, None, None]], "assembly": "HB"}),
        ("Surrogate triagem (confiança + conferência solver)",
         "/api/harpya/surrogate-triagem",
         {"samples": [{"x": [0, 0], "y": 1}, {"x": [1, 0], "y": 2},
                      {"x": [0, 1], "y": 3}, {"x": [1, 1], "y": 4},
                      {"x": [0.5, 0.5], "y": 2.5}],
          "candidates": [[0.5, 0.5], [3, 3]], "top_k": 1}),
        ("Validação de configuração (achados nomeados)",
         "/api/harpya/validacao-configuracao",
         {"config": {"units": "SI",
                     "mesh": {"element_size_m": 0.01},
                     "solver": {"tolerance": 1e-6},
                     "boundary_conditions": [{"type": "fixed"},
                                             {"type": "load"}],
                     "materials": [{"name": "aluminio",
                                    "source": "declarado"}]}}),
        ("Manutenção preditiva (anomalia + limiar)",
         "/api/harpya/manutencao-preditiva",
         {"series": [10, 10.1, 9.9, 10, 10.2, 9.8, 10, 10.1, 9.9, 10,
                     11, 12, 13, 14],
          "threshold": 20, "window": 10}),
        ("Classe-A linhas de reflexão (CPU amostrado)",
         "/api/harpya/classe-a-linhas-reflexo",
         {"samples": 9, "stripes": 12,
          "control_net": [[[i/3, j/3, 0.3 if i in (1, 2) and j in (1, 2) else 0]
                           for j in range(4)] for i in range(4)]}),
        ("Nesting guilhotina + certificado de gap",
         "/api/harpya/nesting-guilhotina-certificado",
         {"sheet_w_m": 2, "sheet_d_m": 2, "kerf_m": 0,
          "parts": [{"name": "Q", "w": 1, "d": 1, "qty": 4},
                    {"name": "R", "w": 1, "d": 0.5, "qty": 2}]}),
        ("Surrogate GP incerteza posterior",
         "/api/harpya/surrogate-gp-incerteza",
         {"samples": [{"x": [0, 0], "y": 1}, {"x": [1, 0], "y": 2},
                      {"x": [0, 1], "y": 3}, {"x": [1, 1], "y": 4},
                      {"x": [0.5, 0.5], "y": 2.5}],
          "candidates": [[0.5, 0.5], [3, 3]], "length_scale": 1.0}),
        ("Classe-A faixas isófotas (CPU amostrado)",
         "/api/harpya/classe-a-isofotas",
         {"samples": 9, "band_deg": 10,
          "control_net": [[[i/3, j/3, 0.3 if i in (1, 2) and j in (1, 2) else 0]
                           for j in range(4)] for i in range(4)]}),
        ("Nesting sequência de corte (linha comum, sem G-code)",
         "/api/harpya/nesting-sequencia-corte",
         {"kerf_m": 0.001, "cut_speed_m_min": 3, "pierce_seconds": 2,
          "placements": [{"name": "A", "x": 0, "y": 0, "w": 1, "d": 1},
                         {"name": "B", "x": 1, "y": 0, "w": 1, "d": 1}]}),
        ("Aprendizado ativo: próximos pontos p/ solver",
         "/api/harpya/aprendizado-ativo-solver",
         {"samples": [{"x": [0, 0]}, {"x": [1, 0]}, {"x": [0, 1]}],
          "candidates": [[0.5, 0.5], [2, 2], [-1, 2]], "budget": 2}),
    ],
    "verilastro": [
        ("Fluxo documental (CDE + mudança com aprovador) — lançamento segurado",
         "/api/verilastro/fluxo-documental",
         {"documents": [["PET-1", "Petição"]],
          "changes": [["ECO-1", "PET-1", "2", "correção", "aprovador-nomeado"]]}),
        ("Integridade documental (hash encadeado) — lançamento segurado",
         "/api/verilastro/integridade",
         {"documents": [["PET-1", "Petição"]],
          "changes": [["ECO-1", "PET-1", "2", "correção", "aprovador-nomeado"],
                      ["ECO-2", "PET-1", "3", "revisão", "aprovador-nomeado"]]}),
        ("Agente allowlist dry-run — lançamento segurado",
         "/api/verilastro/agente-allowlist",
         {"steps": [{"tool": "buscar_documento", "action": "read",
                     "args": {"q": "contrato"}},
                    {"tool": "apagar_tudo", "action": "delete",
                     "args": {}}],
          "allowlist": [{"tool": "buscar_documento",
                         "required_args": ["q"]}]}),
        ("Manifesto MCP dry-run — lançamento segurado",
         "/api/verilastro/mcp-manifesto-dryrun",
         {"tools": [{"name": "buscar_documento", "action": "read",
                     "description": "busca declarada",
                     "args": [{"name": "q", "type": "string",
                               "required": True}]},
                    {"name": "publicar", "action": "publish",
                     "args": []},
                    {"name": "apagar_tudo", "action": "delete",
                     "args": []}],
          "allowlist": [{"tool": "buscar_documento"},
                        {"tool": "publicar"}]}),
        ("Replay MCP dry-run — lançamento segurado",
         "/api/verilastro/mcp-replay-auditoria",
         {"manifest": [{"name": "buscar_documento", "action": "read"},
                       {"name": "publicar", "action": "publish"}],
          "events": [{"tool": "buscar_documento"},
                     {"tool": "publicar"},
                     {"tool": "apagar_tudo"}]}),
    ],
}

_TITLES = {"aurion": "Aurion — coordenação reversa",
           "harpya": "Harpya — peça, laminado, nesting, SubD",
           "verilastro": "Verilastro — fluxo documental (segurado)"}
_NOTES = {
    "aurion": "DWG binário e B-rep analítico seguem lacuna; kernel é SDF/CSG amostrado + IFC facetado.",
    "harpya": "Ferramenta de cálculo; veredito/certificação é do fabricante/autoridade.",
    "verilastro": "Lançamento segurado até 31/12: sem campanha, dado real ou billing.",
}

def render_panel(product):
    if product not in SAMPLES:
        raise ValueError(f"produto desconhecido: {product}")
    cards = []
    for i, (title, route, payload) in enumerate(SAMPLES[product]):
        cards.append(f"""
<section class="card">
  <h2>{html.escape(title)}</h2>
  <p class="route">POST {html.escape(route)}</p>
  <textarea id="payload-{i}" rows="10" spellcheck="false">{html.escape(json.dumps(payload, ensure_ascii=False, indent=1))}</textarea>
  <button data-rota="{html.escape(route)}" data-alvo="{i}">Executar</button>
  <pre id="result-{i}" aria-live="polite"></pre>
</section>""")
    return f"""<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<title>{html.escape(_TITLES[product])}</title>
<style>
body{{font-family:system-ui,sans-serif;background:#23272e;color:#e8eaed;margin:2rem auto;max-width:56rem;padding:0 1rem}}
.card{{background:#2d323a;border:1px solid #454c57;border-radius:8px;padding:1rem;margin:1rem 0}}
textarea{{width:100%;box-sizing:border-box;background:#1b1f24;color:#e8eaed;border:1px solid #454c57;border-radius:4px;font-family:monospace}}
button{{background:#c8a24a;color:#1b1f24;border:0;border-radius:4px;padding:.5rem 1.2rem;font-weight:600;cursor:pointer;margin-top:.5rem}}
pre{{white-space:pre-wrap;word-break:break-word;background:#1b1f24;border-radius:4px;padding:.75rem;max-height:24rem;overflow:auto}}
.route{{color:#9aa3ad;font-family:monospace}} .note{{color:#c8a24a}}
</style></head><body>
<h1>{html.escape(_TITLES[product])}</h1>
<p class="note">{html.escape(_NOTES[product])}</p>
{''.join(cards)}
<script>
document.querySelectorAll('button[data-rota]').forEach(function (btn) {{
  btn.addEventListener('click', async function () {{
    var i = btn.dataset.alvo;
    var out = document.getElementById('result-' + i);
    out.textContent = 'executando…';
    try {{
      var payload = JSON.parse(document.getElementById('payload-' + i).value);
      var resp = await fetch(btn.dataset.rota, {{
        method: 'POST', headers: {{'Content-Type': 'application/json'}},
        body: JSON.stringify(payload)}});
      var data = await resp.json();
      out.textContent = 'HTTP ' + resp.status + '\\n' +
        JSON.stringify(data, null, 1).slice(0, 6000);
    }} catch (err) {{ out.textContent = 'erro: ' + err; }}
  }});
}});
</script></body></html>"""

def render_index():
    links = "".join(
        f'<li><a href="/painel/{p}">{html.escape(_TITLES[p])}</a></li>'
        for p in SAMPLES)
    return ("<!DOCTYPE html><html lang=\"pt-BR\"><head><meta charset=\"utf-8\">"
            "<title>Reversa — painéis</title></head><body>"
            "<h1>Reversa limpa — painéis por produto</h1>"
            f"<ul>{links}</ul>"
            "<p>API: <a href=\"/api/routes\">/api/routes</a> · "
            "<a href=\"/api/health\">/api/health</a></p></body></html>")
