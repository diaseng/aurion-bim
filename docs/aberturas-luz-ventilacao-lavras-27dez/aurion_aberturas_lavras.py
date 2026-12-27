#!/usr/bin/env python3
"""Aberturas / luz-ventilação por ambiente — Aurion BIM, atrás da tela congelada.

Fecha o item PAS-09 do checklist DAP Lavras (27/12): o modelo golden não
declarava aberturas e luz/ventilação não eram avaliadas.

FONTES E AUSÊNCIA DECLARADA (consultadas 27/12/2026):
- LC 425/2021, Código de Obras de Lavras (SAPL/Câmara,
  https://sapl.lavras.mg.leg.br/media/sapl/public/normajuridica/2021/7762/lei_complementar_425_2021_codigo_de_obras.pdf):
  o PAS exige a indicação das aberturas nas peças gráficas. Na busca textual
  do PDF oficial feita nesta rodada ("ventilação", "iluminação",
  "permanência prolongada") NÃO foi localizada razão numérica
  abertura/piso por ambiente. Portanto este módulo NÃO inventa norma:
  sem critério declarado pelo RT, o veredito é "sem critério — não avaliar".
- Critério de ENSAIO do golden case (premissa declarada, não é lei):
  permanência prolongada 1/6 do piso, transitória 1/8 — proporções relatadas
  como prática de dimensionamento em portfólio acadêmico Unilavras 2023
  (dspace.unilavras.edu.br), fonte secundária. O RT pode declarar outro
  critério com fonte própria; o software só faz a aritmética e nomeia a
  premissa ao lado de cada número.
- LC 156/2008 Anexo III (LC 377/2018), regra pétrea: 200 m²/10 m só
  residencial popular/unifamiliar; multifamiliar/misto/econômico local
  300 m²/12 m; hotelaria 1.000 m²/20 m. Lote-base 10x20.

Honestidade por desenho:
- "Atende" significa apenas: área efetiva declarada >= piso x razão da
  premissa declarada. Nunca "conforme a norma" nem aprovação.
- Área efetiva = largura x altura x coeficiente de abertura DECLARADO
  (fração que abre). Sem coeficiente declarado, usa a área bruta e marca
  "coeficiente não declarado — área bruta é teto, não efetiva".
- Abertura voltada a ambiente interno não conta p/ permanência prolongada
  na premissa de ensaio (luz/ventilação diretas); conta zero e é nomeada.
- Banheiro/área de serviço sem abertura externa: só sai de bloqueante se
  ventilação mecânica for DECLARADA pelo responsável (não verificada).
- RT vazio 0/21, caixa prefeitura vazia NÃO APROVADO, SINAPI 0/147 sem
  preço no pacote. Software é ferramenta; veredito é do RT habilitado.
"""
import hashlib, json

MINIMOS = {
    "residencial_unifamiliar": (200, 10), "residencial_popular": (200, 10),
    "multifamiliar": (300, 12), "misto": (300, 12),
    "economico_local": (300, 12), "hotelaria": (1000, 20),
}
CLASSES = {"permanencia_prolongada", "permanencia_transitoria", "servico",
           "circulacao", "estrutura"}
# Premissa de ensaio (fonte secundária declarada acima) — nunca lei.
CRITERIO_ENSAIO = {
    "fonte": "premissa de ensaio declarada (portfólio Unilavras 2023, fonte "
             "secundária; LC 425/2021 não traz razão numérica localizada)",
    "razoes": {"permanencia_prolongada": 1/6, "permanencia_transitoria": 1/8,
               "servico": 1/8},
}


def golden_case():
    """Golden 10x20 das pranchas/DAP + aberturas declaradas como premissa."""
    return {
        "titulo": "Residência unifamiliar — golden case de teste (sem cliente)",
        "uso": "residencial_unifamiliar", "municipio": "Lavras/MG",
        "lote": {"frente_m": 10.0, "fundo_m": 20.0},
        "edificacao": {"largura_m": 8.0, "profundidade_m": 12.0, "pavimentos": 1,
                       "pe_direito_m": 2.80, "recuo_frontal_m": 3.0},
        "ambientes": [
            {"nome": "Sala/estar", "area_m2": 18.0, "classe": "permanencia_prolongada"},
            {"nome": "Cozinha", "area_m2": 10.5, "classe": "permanencia_transitoria"},
            {"nome": "Quarto 1", "area_m2": 12.0, "classe": "permanencia_prolongada"},
            {"nome": "Quarto 2", "area_m2": 10.0, "classe": "permanencia_prolongada"},
            {"nome": "Banheiro", "area_m2": 4.5, "classe": "servico"},
            {"nome": "Circulação", "area_m2": 6.0, "classe": "circulacao"},
            {"nome": "Área de serviço", "area_m2": 5.0, "classe": "servico"},
            {"nome": "Paredes/estrutura", "area_m2": 30.0, "classe": "estrutura"},
        ],
        # Premissas de ensaio declaradas (não são projeto nem levantamento).
        "aberturas": [
            {"ambiente": "Sala/estar", "tipo": "janela de correr 2 folhas",
             "largura_m": 2.40, "altura_m": 1.50, "coeficiente_abertura": 0.50,
             "voltada_para": "exterior"},
            {"ambiente": "Sala/estar", "tipo": "porta de entrada envidraçada",
             "largura_m": 0.90, "altura_m": 2.10, "coeficiente_abertura": 0.85,
             "voltada_para": "exterior"},
            {"ambiente": "Cozinha", "tipo": "janela basculante",
             "largura_m": 1.50, "altura_m": 1.00, "coeficiente_abertura": 0.90,
             "voltada_para": "exterior"},
            {"ambiente": "Quarto 1", "tipo": "janela de correr 2 folhas",
             "largura_m": 1.80, "altura_m": 1.50, "coeficiente_abertura": 0.50,
             "voltada_para": "exterior"},
            {"ambiente": "Quarto 2", "tipo": "janela de correr 2 folhas",
             "largura_m": 1.50, "altura_m": 1.20, "coeficiente_abertura": 0.50,
             "voltada_para": "exterior"},
            {"ambiente": "Área de serviço", "tipo": "janela basculante",
             "largura_m": 1.00, "altura_m": 0.80, "coeficiente_abertura": 0.90,
             "voltada_para": "exterior"},
            # Banheiro: sem abertura externa e sem ventilação mecânica
            # declarada -> bloqueante nomeado de propósito no ensaio.
        ],
        "ventilacao_mecanica_declarada": [],  # ambientes declarados pelo RT
        "criterio": CRITERIO_ENSAIO,
        "rt": {"nome": "", "registro_crea_cau": "", "art_rrt": "",
               "assinatura": "", "assinados": "0/21"},
        "prefeitura": {"protocolo": "", "dap": "", "aprovacao": "",
                       "status": "aguardando protocolo/aprovação — NÃO APROVADO"},
        "projetista": "Cleber Dias (projetista — não é o RT)",
        "data": "27/12/2026", "revisao": "R00",
    }


def hash_modelo(m):
    canon = json.dumps(m, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode()).hexdigest()


def recusas(m):
    """Erros duros (sem clamp). Vazia = modelo internamente coerente."""
    e = []
    if m.get("uso") not in MINIMOS:
        return [f"uso desconhecido: {m.get('uso')!r} (sem mínimo na tabela declarada)"]
    amin, fmin = MINIMOS[m["uso"]]
    lote = m["lote"]["frente_m"] * m["lote"]["fundo_m"]
    if lote < amin or m["lote"]["frente_m"] < fmin:
        e.append(f"lote {lote:.0f} m²/frente {m['lote']['frente_m']:.0f} m abaixo do "
                 f"mínimo {amin} m²/{fmin} m p/ {m['uso']} (LC 156/2008 Anexo III) "
                 "— remembrar ou trocar o uso")
    nomes = [a["nome"] for a in m["ambientes"]]
    if len(set(nomes)) != len(nomes):
        e.append("ambiente duplicado no modelo")
    for a in m["ambientes"]:
        if a.get("classe") not in CLASSES:
            e.append(f"ambiente {a['nome']!r}: classe {a.get('classe')!r} desconhecida")
        if not (a.get("area_m2") or 0) > 0:
            e.append(f"ambiente {a['nome']!r}: área de piso deve ser > 0")
    soma = round(sum(a["area_m2"] for a in m["ambientes"]), 2)
    constr = round(m["edificacao"]["largura_m"] * m["edificacao"]["profundidade_m"]
                   * m["edificacao"]["pavimentos"], 2)
    if abs(soma - constr) > 0.01:
        e.append(f"quadro de áreas não fecha: ambientes {soma} != construída {constr}")
    for ab in m.get("aberturas", []):
        rot = f"abertura {ab.get('tipo')!r} em {ab.get('ambiente')!r}"
        if ab.get("ambiente") not in nomes:
            e.append(f"{rot}: ambiente inexistente no modelo")
        if not (ab.get("largura_m") or 0) > 0 or not (ab.get("altura_m") or 0) > 0:
            e.append(f"{rot}: largura/altura devem ser > 0 (sem clamp)")
        if ab.get("altura_m", 0) > m["edificacao"]["pe_direito_m"]:
            e.append(f"{rot}: altura maior que o pé-direito declarado "
                     f"({m['edificacao']['pe_direito_m']:.2f} m)")
        c = ab.get("coeficiente_abertura")
        if c is not None and not (0 < c <= 1):
            e.append(f"{rot}: coeficiente de abertura {c} fora de (0, 1]")
        if ab.get("voltada_para") not in ("exterior", "interno"):
            e.append(f"{rot}: voltada_para deve ser 'exterior' ou 'interno' declarado")
        if any(k in ab for k in ("preco", "preco_sinapi", "custo")):
            e.append(f"{rot}: preço no pacote recusado (SINAPI confirmado 0/147; "
                     "candidato não precifica)")
    if any(m["rt"][k] for k in ("nome", "registro_crea_cau", "art_rrt", "assinatura")):
        e.append("RT preenchido no modelo: só o profissional habilitado assina (0/21)")
    if any(m["prefeitura"][k] for k in ("protocolo", "dap", "aprovacao")):
        e.append("campo da prefeitura preenchido sem ato real da autoridade")
    if "NÃO APROVADO" not in m["prefeitura"]["status"]:
        e.append("status deve declarar NÃO APROVADO até o DAP real")
    crit = m.get("criterio")
    if crit is not None:
        if not crit.get("fonte"):
            e.append("critério sem fonte declarada: razão sem fonte é norma inventada")
        for classe, razao in (crit.get("razoes") or {}).items():
            if classe not in CLASSES or not (0 < razao <= 1):
                e.append(f"critério inválido p/ {classe!r}: razão {razao}")
    return e


def avaliar(m):
    """Quadro por ambiente: piso x abertura efetiva declarada x premissa."""
    crit = m.get("criterio") or {}
    razoes = crit.get("razoes") or {}
    mec = set(m.get("ventilacao_mecanica_declarada") or [])
    linhas = []
    for amb in m["ambientes"]:
        classe, piso = amb["classe"], amb["area_m2"]
        abs_amb = [a for a in m.get("aberturas", []) if a["ambiente"] == amb["nome"]]
        bruta = efetiva = 0.0
        notas = []
        for ab in abs_amb:
            area = ab["largura_m"] * ab["altura_m"]
            if ab["voltada_para"] != "exterior":
                notas.append(f"{ab['tipo']}: voltada p/ interno — conta 0 na premissa "
                             "de luz/ventilação diretas")
                continue
            bruta += area
            c = ab.get("coeficiente_abertura")
            if c is None:
                efetiva += area
                notas.append(f"{ab['tipo']}: coeficiente não declarado — área bruta "
                             "usada como teto, não como efetiva comprovada")
            else:
                efetiva += area * c
        razao = razoes.get(classe)
        exigida = round(piso * razao, 4) if razao else None
        if classe in ("circulacao", "estrutura"):
            estado = "nao_aplicavel"
            notas.append("classe sem razão na premissa de ensaio — RT declara se exige")
        elif razao is None:
            estado = "sem_criterio"
            notas.append("sem critério declarado p/ a classe — não avaliar "
                         "(LC 425/2021 não traz razão numérica localizada)")
        elif efetiva + 1e-9 >= exigida:
            estado = "atende_premissa"
        elif amb["nome"] in mec:
            estado = "parcial_mecanica_declarada"
            notas.append("ventilação mecânica declarada pelo responsável "
                         "(não verificada pelo software); luz natural segue abaixo "
                         "da premissa")
        else:
            estado = "abaixo_premissa"
            if not abs_amb:
                notas.append("nenhuma abertura declarada p/ o ambiente")
        deficit = round(max(0.0, exigida - efetiva), 4) if exigida is not None else None
        linhas.append({
            "ambiente": amb["nome"], "classe": classe, "piso_m2": piso,
            "aberturas_declaradas": len(abs_amb),
            "area_bruta_exterior_m2": round(bruta, 4),
            "area_efetiva_declarada_m2": round(efetiva, 4),
            "razao_premissa": (round(razao, 4) if razao else None),
            "area_exigida_premissa_m2": exigida,
            "deficit_m2": deficit,
            "estado": estado, "notas": notas,
        })
    return linhas


def veredito(m):
    """Fail-closed: recusa, abaixo da premissa ou sem critério = bloqueante."""
    rec, linhas = recusas(m), avaliar(m)
    bloqueantes = [l["ambiente"] for l in linhas
                   if l["estado"] in ("abaixo_premissa", "sem_criterio")]
    parciais = [l["ambiente"] for l in linhas
                if l["estado"] == "parcial_mecanica_declarada"]
    ok = not rec and not bloqueantes and not parciais
    return {
        "item_checklist": "PAS-09 aberturas (LC 425/2021) — luz/ventilação por ambiente",
        "veredito": ("ABERTURAS ATENDEM À PREMISSA DECLARADA (RT confere critério "
                     "e fonte; não é aprovação)" if ok else
                     "ABERTURAS NÃO FECHAM AINDA — ver bloqueantes/parciais"),
        "bloqueantes": bloqueantes, "parciais": parciais, "recusas_modelo": rec,
        "status_prefeitura": m["prefeitura"]["status"],
        "rt_assinados": m["rt"]["assinados"],
        "criterio_fonte": (m.get("criterio") or {}).get("fonte",
                          "AUSENTE — sem critério declarado, nada é avaliado"),
        "hash_modelo_sha256": hash_modelo(m),
        "nota": "Software é ferramenta; veredito é do RT habilitado e da autoridade "
                "competente. 'Atende' é só contra a premissa declarada ao lado.",
    }


def quadro_markdown(m):
    v, linhas = veredito(m), avaliar(m)
    rot = {"atende_premissa": "atende à premissa", "abaixo_premissa": "ABAIXO da premissa",
           "sem_criterio": "SEM CRITÉRIO", "nao_aplicavel": "não aplicável (premissa)",
           "parcial_mecanica_declarada": "parcial — mecânica declarada"}
    out = ["# Aberturas / luz-ventilação por ambiente — ensaio (NÃO APROVADO)", "",
           f"**{m['titulo']}** · {m['municipio']} · {m['data']} · revisão {m['revisao']}",
           f"Hash do modelo (SHA-256): `{v['hash_modelo_sha256']}`",
           f"Status: {m['prefeitura']['status']} · RT assinados: {m['rt']['assinados']}",
           f"Critério: {v['criterio_fonte']}",
           f"Veredito: **{v['veredito']}**", "",
           "| Ambiente | Classe | Piso (m²) | Abert. declaradas | Bruta exterior (m²) | "
           "Efetiva declarada (m²) | Razão premissa | Exigida premissa (m²) | Déficit (m²) | Estado |",
           "|---|---|---:|---:|---:|---:|---:|---:|---:|---|"]
    for l in linhas:
        f = lambda x: "—" if x is None else f"{x:.2f}".replace(".", ",")
        out.append(f"| {l['ambiente']} | {l['classe'].replace('_', ' ')} | {f(l['piso_m2'])} | "
                   f"{l['aberturas_declaradas']} | {f(l['area_bruta_exterior_m2'])} | "
                   f"{f(l['area_efetiva_declarada_m2'])} | "
                   f"{'—' if l['razao_premissa'] is None else format(l['razao_premissa'], '.3f')} | "
                   f"{f(l['area_exigida_premissa_m2'])} | {f(l['deficit_m2'])} | "
                   f"{rot[l['estado']]} |")
    out += ["", "## Notas e ausências declaradas"]
    for l in linhas:
        for n in l["notas"]:
            out.append(f"- {l['ambiente']}: {n}.")
    if v["recusas_modelo"]:
        out += ["", "## Recusas do modelo"] + [f"- {r}" for r in v["recusas_modelo"]]
    out += ["",
            "- LC 425/2021 (PAS) exige indicar as aberturas; razão numérica "
            "abertura/piso não foi localizada no texto oficial consultado em "
            "27/12/2026 — o critério acima é premissa declarada, não lei.",
            "- Sem preço neste pacote: SINAPI confirmado segue 0/147 e candidato "
            "não precifica.",
            "- Software é ferramenta; veredito é do profissional habilitado/RT e da "
            "autoridade competente. Nada aqui é aprovação da prefeitura."]
    return "\n".join(out) + "\n"
