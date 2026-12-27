#!/usr/bin/env python3
"""Prancha com selo/carimbo p/ protocolo em Lavras (MG) — atrás da tela congelada.

Fonte oficial (27/12/2026): LC 425/2021 (Código de Obras de Lavras), Cap. III:
- DAP: peças gráficas identificadas conforme modelo de selo da Administração
  Municipal; identificação/assinatura de proprietário e RT pelo projeto.
- PAS: implantação/locação cotada, pavimentos/níveis, áreas permeáveis,
  faixas non aedificandi, vias/guia, vagas, acessos, planta de situação,
  corte esquemático (2+ pav.), memória de cálculo de áreas.
- Escala digital 1:1 ou 1:100; físico A1/A0 (ABNT), modelo de selos p/
  download no site da Administração + cópia DWG anexada ao processo.
O modelo oficial do selo (DWG) NÃO foi localizado na busca pública desta
rodada — ausência declarada. O selo aqui é genérico (ABNT/prática + campos
citados em portfólios Unilavras 2021/2022: RT+CREA, área de projeção,
proprietário, lote/quadra/bairro, quadro de áreas), NUNCA apresentado como
modelo oficial. Espaço da prefeitura fica vazio: "aguardando protocolo/
aprovação — NÃO APROVADO". RT vazio 0/21: software é ferramenta; veredito é
do profissional habilitado e da autoridade competente.
"""
import hashlib, json

FORMATOS_MM = {"A3": (420, 297), "A1": (841, 594), "A0": (1189, 841)}
# LC 156/2008 Anexo III (LC 377/2018), regra pétrea do dono:
MINIMOS = {  # uso: (área mín m², frente mín m)
    "residencial_unifamiliar": (200, 10),
    "residencial_popular": (200, 10),
    "multifamiliar": (300, 12), "misto": (300, 12),
    "economico_local": (300, 12), "hotelaria": (1000, 20),
}

def golden_case():
    """Golden case Lavras 10×20 — premissas declaradas, sem cliente/endereço."""
    return {
        "titulo": "Residência unifamiliar — golden case de teste (sem cliente)",
        "uso": "residencial_unifamiliar", "municipio": "Lavras/MG",
        "lote": {"frente_m": 10.0, "fundo_m": 20.0},
        "edificacao": {"largura_m": 8.0, "profundidade_m": 12.0,
                       "pavimentos": 1, "pe_direito_m": 2.80,
                       "recuo_frontal_m": 3.0},  # premissa, não certidão
        "ambientes": [  # áreas úteis de premissa do modelo de teste
            {"nome": "Sala/estar", "area_m2": 18.0},
            {"nome": "Cozinha", "area_m2": 10.5},
            {"nome": "Quarto 1", "area_m2": 12.0},
            {"nome": "Quarto 2", "area_m2": 10.0},
            {"nome": "Banheiro", "area_m2": 4.5},
            {"nome": "Circulação", "area_m2": 6.0},
            {"nome": "Área de serviço", "area_m2": 5.0},
            {"nome": "Paredes/estrutura", "area_m2": 30.0},
        ],
        "area_permeavel_m2": 62.0,  # premissa declarada
        # Identificação: vazia/declarada — nunca inventar
        "proprietario": "", "endereco": "", "lote_quadra_bairro": "",
        "inscricao_cadastral": "",
        "rt": {"nome": "", "registro_crea_cau": "", "art_rrt": "",
               "assinatura": "", "assinados": "0/21"},
        "prefeitura": {"protocolo": "", "dap": "", "aprovacao": "",
                       "status": "aguardando protocolo/aprovação — NÃO APROVADO"},
        "projetista": "Cleber Dias (projetista — não é o RT)",
        "data": "27/12/2026", "revisao": "R00", "escala": "1:100",
    }

def areas(m):
    lote = m["lote"]["frente_m"] * m["lote"]["fundo_m"]
    proj = m["edificacao"]["largura_m"] * m["edificacao"]["profundidade_m"]
    constr = proj * m["edificacao"]["pavimentos"]
    soma_amb = round(sum(a["area_m2"] for a in m["ambientes"]), 2)
    return {"terreno_m2": lote, "projecao_m2": proj, "construida_m2": constr,
            "soma_ambientes_m2": soma_amb,
            "permeavel_m2": m["area_permeavel_m2"],
            "taxa_ocupacao_pct": round(100 * proj / lote, 2),
            "coef_aproveitamento": round(constr / lote, 3)}

def validar(m):
    """Recusas nomeadas, sem clamp. Retorna lista de erros (vazia = ok)."""
    e, a = [], areas(m)
    amin, fmin = MINIMOS[m["uso"]]
    if a["terreno_m2"] < amin or m["lote"]["frente_m"] < fmin:
        e.append(f"lote {a['terreno_m2']:.0f} m²/frente {m['lote']['frente_m']:.0f} m "
                 f"abaixo do mínimo {amin} m²/{fmin} m p/ {m['uso']} "
                 f"(LC 156/2008 Anexo III) — remembrar ou trocar o uso")
    if a["projecao_m2"] > a["terreno_m2"]:
        e.append("projeção maior que o terreno")
    if abs(a["soma_ambientes_m2"] - a["construida_m2"]) > 0.01:
        e.append(f"quadro de áreas não fecha: ambientes {a['soma_ambientes_m2']} "
                 f"≠ construída {a['construida_m2']}")
    if a["permeavel_m2"] > a["terreno_m2"] - a["projecao_m2"]:
        e.append("área permeável maior que a área livre do lote")
    # Honestidade: ninguém preenche RT/aprovação pelo software
    if any(m["rt"][k] for k in ("nome", "registro_crea_cau", "art_rrt", "assinatura")):
        e.append("RT preenchido: só o profissional habilitado assina (0/21)")
    if any(m["prefeitura"][k] for k in ("protocolo", "dap", "aprovacao")):
        e.append("campo da prefeitura preenchido sem ato real da autoridade")
    if "NÃO APROVADO" not in m["prefeitura"]["status"]:
        e.append("status deve declarar NÃO APROVADO até o DAP real")
    return e

def hash_modelo(m):
    canon = json.dumps(m, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode()).hexdigest()

def selo_campos(m, folha, total_folhas):
    """Campos do selo/carimbo (genérico declarado, não é o modelo oficial)."""
    a = areas(m)
    v = lambda s: s if s else "____________ (vazio/declarado)"
    return [
        ("Título", m["titulo"]), ("Uso", m["uso"].replace("_", " ")),
        ("Proprietário", v(m["proprietario"]) + " · assinatura: ____________"),
        ("Endereço", v(m["endereco"])),
        ("Lote/quadra/bairro", v(m["lote_quadra_bairro"])),
        ("Inscrição cadastral", v(m["inscricao_cadastral"])),
        ("Área terreno", f"{a['terreno_m2']:.2f} m² (10×20 — premissa golden case)"),
        ("Área projeção/construída",
         f"{a['projecao_m2']:.2f} / {a['construida_m2']:.2f} m² (premissa do modelo)"),
        ("Área permeável", f"{a['permeavel_m2']:.2f} m² (premissa declarada)"),
        ("Responsável técnico", "____________ CREA/CAU: ____________ "
         "ART/RRT: ____________ assinatura: ____________ (RT vazio 0/21)"),
        ("Projetista", m["projetista"]),
        ("Escala", m["escala"] + " · cotas em metros"),
        ("Data / Revisão / Folha", f"{m['data']} · {m['revisao']} · {folha:02d}/{total_folhas:02d}"),
        ("Hash do modelo (SHA-256)", hash_modelo(m)[:16] + "…"),
    ]

ESPACO_PREFEITURA = [
    "ESPAÇO PARA CARIMBO/APROVAÇÃO — PREFEITURA DE LAVRAS (MG)",
    "Protocolo nº: ____________   Data: ____________",
    "DAP nº: ____________   Alvará: ____________",
    "AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO",
    "Modelo oficial do selo (download/DWG, LC 425/2021) não localizado",
    "na busca pública de 27/12/2026 — conferir/baixar antes de protocolar.",
]
