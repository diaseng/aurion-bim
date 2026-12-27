#!/usr/bin/env python3
"""Pacote DAP Lavras (MG): checklist validador de peças + memorial do modelo.

Atras da interface congelada. Fontes declaradas (consultadas 27/12/2026 nas
rodadas anteriores, não reverificadas aqui):
- LC 425/2021, Código de Obras de Lavras, Cap. III (DAP/PAS): título/matrícula
  <=365 dias; peças gráficas conforme modelo de selo da Administração
  Municipal; identificação/assinatura de proprietário e RT; informações
  básicas da Prefeitura (parâmetros do Plano Diretor). PAS: implantação/
  locação cotada, pavimentos/níveis, áreas permeaveis com matériais, faixas
  non aedificandi/servidão, vias e rebaixamento de guia cotados, vagas
  numeradas, acessos, edificações independentes/usos, aberturas, planta de
  situação, corte esquemático (2+ pavimentos), memória de cálculo de áreas,
  Termo de Responsabilidade. Escala digital 1:1 ou 1:100; físico A1/A0
  (ABNT), modelo de selos p/ download + cópia digital DWG no processo.
- LC 156/2008 Anexo III (LC 377/2018), regra petrea do dono: 200 m²/10 m so
  residencial popular/unifamiliar; multifamiliar/misto/econômico local
  300 m²/12 m; hotelaria 1.000 m²/20 m. Lote-base 10x20.

Honestidade por desenho:
- O modelo oficial do selo (download/DWG) NÃO foi localizado na busca pública
  de 27/12/2026: selo genérico declarado, nunca modelo oficial.
- Caixa da prefeitura vazia, "NÃO APROVADO". RT vazio 0/21. SINAPI 0/147 não
  entra neste pacote (sem preço). Software é ferramenta; veredito é do
  profissional habilitado/RT e da autoridade competente.
- Evidência externa (matrícula, certidão, assinatura) so entra como
  declaração do responsável via `evidencias`; o software não a verifica nem
  a preenche. Ausencia nunca vira presente, zero ou "conforme".
- Indice urbanistico exigido (TO/CA/permeabilidade/recuos/vagas) so existe
  com certidão/informações básicas do lote concreto: sem ela, o quadro
  mostra o calculado do modelo e "exigido: aguarda certidão".
"""
import hashlib, json

MINIMOS = {  # uso: (área min m², frente min m) — LC 156/2008 Anexo III
    "residencial_unifamiliar": (200, 10),
    "residencial_popular": (200, 10),
    "multifamiliar": (300, 12), "misto": (300, 12),
    "economico_local": (300, 12), "hotelaria": (1000, 20),
}
ESCALAS_OK = {"1:100", "1:1"}
FORMATOS_FISICO_PROTOCOLO = {"A1", "A0"}  # A3 = ensaio, não protocolo físico
ESTADOS = {"presente", "parcial", "ausente", "nao_aplicavel"}


def golden_case():
    """Mesmo golden case 10x20 das pranchas (premissas declaradas, sem cliente)."""
    return {
        "título": "Residência unifamiliar — golden case de teste (sem cliente)",
        "uso": "residencial_unifamiliar", "município": "Lavras/MG",
        "lote": {"frente_m": 10.0, "fundo_m": 20.0},
        "edificação": {"largura_m": 8.0, "profundidade_m": 12.0,
                       "pavimentos": 1, "pe_direito_m": 2.80,
                       "recuo_frontal_m": 3.0},  # premissa, não certidão
        "ambientes": [
            {"nome": "Sala/estar", "area_m2": 18.0},
            {"nome": "Cozinha", "area_m2": 10.5},
            {"nome": "Quarto 1", "area_m2": 12.0},
            {"nome": "Quarto 2", "area_m2": 10.0},
            {"nome": "Banheiro", "area_m2": 4.5},
            {"nome": "Circulação", "area_m2": 6.0},
            {"nome": "Área de serviço", "area_m2": 5.0},
            {"nome": "Paredes/estrutura", "area_m2": 30.0},
        ],
        "area_permeavel_m2": 62.0,  # premissa; material não declarado
        "proprietário": "", "endereço": "", "lote_quadra_bairro": "",
        "inscricao_cadastral": "",
        "rt": {"nome": "", "registro_crea_cau": "", "art_rrt": "",
               "assinatura": "", "assinados": "0/21"},
        "prefeitura": {"protocolo": "", "dap": "", "aprovação": "",
                       "status": "aguardando protocolo/aprovação — NÃO APROVADO"},
        "projetista": "Cleber Dias (projetista — não é o RT)",
        "data": "27/12/2026", "revisão": "R00", "escala": "1:100",
        "formato_fisico": "A1",
        "matériais": {},  # vazio de proposito: memorial declara a ausência
    }


def áreas(m):
    lote = m["lote"]["frente_m"] * m["lote"]["fundo_m"]
    proj = m["edificação"]["largura_m"] * m["edificação"]["profundidade_m"]
    constr = proj * m["edificação"]["pavimentos"]
    soma = round(sum(a["area_m2"] for a in m["ambientes"]), 2)
    return {"terreno_m2": lote, "projecao_m2": proj, "construida_m2": constr,
            "soma_ambientes_m2": soma, "permeavel_m2": m["area_permeavel_m2"],
            "permeavel_pct": round(100 * m["area_permeavel_m2"] / lote, 2),
            "taxa_ocupacao_pct": round(100 * proj / lote, 2),
            "coef_aproveitamento": round(constr / lote, 3)}


def hash_modelo(m):
    canon = json.dumps(m, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(canon.encode()).hexdigest()


def recusas(m):
    """Erros duros do modelo (sem clamp). Vazia = modelo internamente coerente."""
    e, a = [], áreas(m)
    if m["uso"] not in MINIMOS:
        e.append(f"uso desconhecido: {m['uso']!r} (sem mínimo na tabela declarada)")
        return e
    amin, fmin = MINIMOS[m["uso"]]
    if a["terreno_m2"] < amin or m["lote"]["frente_m"] < fmin:
        e.append(f"lote {a['terreno_m2']:.0f} m²/frente {m['lote']['frente_m']:.0f} m "
                 f"abaixo do mínimo {amin} m²/{fmin} m p/ {m['uso']} "
                 f"(LC 156/2008 Anexo III) — remembrar ou trocar o uso")
    if a["projecao_m2"] > a["terreno_m2"]:
        e.append("projeção maior que o terreno")
    if abs(a["soma_ambientes_m2"] - a["construida_m2"]) > 0.01:
        e.append(f"quadro de áreas não fecha: ambientes {a['soma_ambientes_m2']} "
                 f"!= construída {a['construida_m2']}")
    if a["permeavel_m2"] > a["terreno_m2"] - a["projecao_m2"]:
        e.append("área permeável maior que a área livre do lote")
    if m["escala"] not in ESCALAS_OK:
        e.append(f"escala {m['escala']!r} fora do admitido (digital 1:1 ou 1:100, LC 425/2021)")
    if m["formato_fisico"] not in FORMATOS_FISICO_PROTOCOLO:
        e.append(f"formato físico {m['formato_fisico']!r} não é protocolo em Lavras "
                 f"(A1/A0, LC 425/2021; A3 é ensaio declarado)")
    if any(m["rt"][k] for k in ("nome", "registro_crea_cau", "art_rrt", "assinatura")):
        e.append("RT preenchido no modelo: so o profissional habilitado assina (0/21)")
    if any(m["prefeitura"][k] for k in ("protocolo", "dap", "aprovação")):
        e.append("campo da prefeitura preenchido sem ato real da autoridade")
    if "NÃO APROVADO" not in m["prefeitura"]["status"]:
        e.append("status deve declarar NÃO APROVADO até o DAP real")
    return e


def _item(id_, título, fonte, responsável, estado, evidência, ação):
    assert estado in ESTADOS, estado
    return {"id": id_, "título": título, "fonte": fonte,
            "responsável": responsável, "estado": estado,
            "bloqueante": estado in ("ausente", "parcial"),
            "evidência": evidência, "ação": ação}


def checklist(m, evidencias=None):
    """Peças exigidas DAP/PAS x estado real do pacote.

    `evidencias`: dict de declarações do responsável (dono/RT/proprietário),
    ex. {"matricula_365d": True, "certidao_zoneamento": True,
    "selo_oficial_dwg": True, "copia_dwg": True, "termo_responsabilidade": True,
    "assinatura_proprietario": True, "assinatura_rt": True,
    "informacoes_básicas_prefeitura": True}. Declarado != verificado pelo
    software; a evidência registra quem declarou.
    """
    ev = evidencias or {}
    decl = lambda k: bool(ev.get(k))
    a = áreas(m)
    pav = m["edificação"]["pavimentos"]
    itens = [
        _item("DAP-01", "Título/matrícula do imóvel (<=365 dias)",
              "LC 425/2021 Cap. III (DAP)", "proprietário",
              "presente" if decl("matricula_365d") else "ausente",
              "declarado pelo responsável" if decl("matricula_365d")
              else "nenhum documento no pacote (golden case sem cliente)",
              "proprietário junta matrícula atualizada"),
        _item("DAP-02", "Peças gráficas no modelo de selo da Administração Municipal",
              "LC 425/2021 Cap. III (DAP)", "dono/prefeitura",
              "presente" if decl("selo_oficial_dwg") else "parcial",
              "selo genérico declarado gerado (pranchas 27/12); modelo oficial "
              "(download/DWG) não localizado na busca pública de 27/12/2026"
              if not decl("selo_oficial_dwg") else "modelo oficial declarado pelo responsável",
              "baixar/conferir modelo oficial + decreto do DAP e trocar o selo"),
        _item("DAP-03", "Identificação e assinatura do proprietário",
              "LC 425/2021 Cap. III (DAP)", "proprietário",
              "presente" if decl("assinatura_proprietario") else "ausente",
              "campo do selo vazio/declarado" if not decl("assinatura_proprietario")
              else "declarado pelo responsável",
              "proprietário real identifica e assina"),
        _item("DAP-04", "Identificação e assinatura do RT pelo projeto",
              "LC 425/2021 Cap. III (DAP)", "RT habilitado (CAU/CREA)",
              "presente" if decl("assinatura_rt") else "ausente",
              "RT vazio 0/21; projetista Cleber Dias não é o RT"
              if not decl("assinatura_rt") else "declarado pelo responsável",
              "RT habilitado assina e emite ART/RRT"),
        _item("DAP-05", "Informações básicas da Prefeitura / certidão de zoneamento do lote",
              "LC 425/2021 Cap. III (DAP) + Plano Diretor", "prefeitura/dono",
              "presente" if decl("certidao_zoneamento") else "ausente",
              "sem certidão: recuos/índices/vagas reais desconhecidos"
              if not decl("certidao_zoneamento") else "declarado pelo responsável",
              "pedir informações básicas/certidão do lote concreto"),
        _item("PAS-01", "Implantação/locação cotada",
              "LC 425/2021 (PAS)", "software/projetista", "parcial",
              f"prancha ARQ-01: lote {m['lote']['frente_m']:.0f}x{m['lote']['fundo_m']:.0f} m, "
              f"projeção {a['projecao_m2']:.2f} m², recuo frontal premissa "
              f"{m['edificação']['recuo_frontal_m']:.2f} m (não é certidão)",
              "conferir cotas contra levantamento e certidão"),
        _item("PAS-02", "Pavimentos e níveis",
              "LC 425/2021 (PAS)", "software/projetista", "parcial",
              f"{pav} pavimento(s), pé-direito premissa {m['edificação']['pe_direito_m']:.2f} m; "
              "nível de referência do terreno não declarado no modelo",
              "declarar níveis a partir de levantamento"),
        _item("PAS-03", "Areas permeaveis com matériais",
              "LC 425/2021 (PAS)", "software/RT", "parcial",
              f"permeável premissa {a['permeavel_m2']:.2f} m² ({a['permeavel_pct']:.1f}% do lote); "
              "material não declarado",
              "RT declara material/sistema e confere índice exigido na certidão"),
        _item("PAS-04", "Faixas non aedificandi / servidão",
              "LC 425/2021 (PAS)", "prefeitura/RT", "ausente",
              "não informado no modelo — ausência não prova inexistencia",
              "confirmar na certidão/matrícula e desenhar se houver"),
        _item("PAS-05", "Vias e rebaixamento de guia cotados",
              "LC 425/2021 (PAS)", "software/RT", "ausente",
              "via real não declarada (golden case sem endereço)",
              "levantar via/guia do lote concreto e cotar"),
        _item("PAS-06", "Vagas numeradas",
              "LC 425/2021 (PAS)", "software/RT", "ausente",
              "nenhuma vaga declarada; quantidade exigida depende da certidão/uso",
              "dimensionar vagas pela certidão e numerar na implantação"),
        _item("PAS-07", "Acessos",
              "LC 425/2021 (PAS)", "software/projetista", "parcial",
              "recuo frontal e premissa; acesso de pedestres/veiculos não cotado",
              "cotar acessos no lote concreto"),
        _item("PAS-08", "Edificacoes independentes e usos",
              "LC 425/2021 (PAS)", "software/projetista", "presente",
              f"1 edificação, uso {m['uso'].replace('_', ' ')} declarado no modelo",
              "RT confirma enquadramento do uso na certidão"),
        _item("PAS-09", "Aberturas (vãos/esquadrias)",
              "LC 425/2021 (PAS)", "software/RT", "ausente",
              "modelo golden não declara aberturas — luz/ventilação não avaliadas",
              "declarar aberturas e conferir luz/ventilação"),
        _item("PAS-10", "Planta de situação",
              "LC 425/2021 (PAS)", "software/projetista", "parcial",
              "lote-base 10x20 desenhado; rua/vizinhos reais não declarados",
              "situar no lote concreto (OSM/levantamento, sem textura sem licença)"),
        _item("PAS-11", "Corte esquemático (2+ pavimentos)",
              "LC 425/2021 (PAS)", "software/projetista",
              "presente" if (pav >= 2 and decl("corte_esquematico")) else
              ("ausente" if pav >= 2 else "nao_aplicavel"),
              f"{pav} pavimento(s): exigência é p/ 2+" if pav < 2
              else "corte declarado" if decl("corte_esquematico") else "corte não gerado",
              "gerar corte se o projeto ganhar 2o pavimento"),
        _item("PAS-12", "Memória de cálculo de áreas (computáveis/não, projeção, úteis/comuns)",
              "LC 425/2021 (PAS)", "software", "parcial",
              f"quadro fecha: ambientes {a['soma_ambientes_m2']:.2f} = construída "
              f"{a['construida_m2']:.2f} m²; separação computável/não computável "
              "depende da certidão/Plano Diretor",
              "RT classifica computável/não com a certidão em mãos"),
        _item("PAS-13", "Termo de Responsabilidade (download no site)",
              "LC 425/2021 (PAS)", "RT habilitado",
              "presente" if decl("termo_responsabilidade") else "ausente",
              "não baixado/assinado; RT 0/21" if not decl("termo_responsabilidade")
              else "declarado pelo responsável",
              "RT baixa, preenche e assina"),
        _item("FORM-01", "Escala digital 1:1 ou 1:100",
              "LC 425/2021", "software",
              "presente" if m["escala"] in ESCALAS_OK else "ausente",
              f"escala declarada {m['escala']}", "manter 1:100 nas peças"),
        _item("FORM-02", "Formato físico A1/A0 (A3 é ensaio)",
              "LC 425/2021", "software",
              "presente" if m["formato_fisico"] in FORMATOS_FISICO_PROTOCOLO else "ausente",
              f"formato declarado {m['formato_fisico']} (prancha A1 gerada em 27/12)",
              "imprimir/protocolar em A1 ou A0"),
        _item("FORM-03", "Cópia digital DWG anexada ao processo",
              "LC 425/2021", "software/dono",
              "presente" if decl("copia_dwg") else "ausente",
              "DWG não gerado nesta rodada — não fingir exportação"
              if not decl("copia_dwg") else "declarado pelo responsável",
              "exportar DWG real das peças e conferir abertura"),
        _item("ZONE-01", "Lote mínimo do uso (área/frente)",
              "LC 156/2008 Anexo III (LC 377/2018)", "software",
              "presente" if not any("abaixo do mínimo" in r for r in recusas(m)) else "ausente",
              f"{a['terreno_m2']:.0f} m²/frente {m['lote']['frente_m']:.0f} m p/ "
              f"{m['uso'].replace('_', ' ')} (mínimo {MINIMOS[m['uso']][0]} m²/"
              f"{MINIMOS[m['uso']][1]} m); multifamiliar/misto/econômico local "
              "pediriam 300 m²/12 m, hotelaria 1.000 m²/20 m",
              "uso novo = reconferir mínimo antes de desenhar unidade"),
        _item("ZONE-02", "Indices (TO/CA/permeabilidade/recuos/vagas) x exigido",
              "Plano Diretor via certidão", "prefeitura/RT",
              "presente" if decl("certidao_zoneamento") else "parcial",
              f"calculado do modelo: TO {a['taxa_ocupacao_pct']:.1f}%, CA "
              f"{a['coef_aproveitamento']:.2f}, permeável {a['permeavel_pct']:.1f}% — "
              "exigido aguarda certidão; sem ela não ha 'conforme'",
              "comparar calculado x certidão e ajustar o projeto, não a lei"),
    ]
    return itens


def veredito(m, evidencias=None):
    """Fail-closed: qualquer bloqueante ou recusa => não protocolar ainda."""
    itens = checklist(m, evidencias)
    rec = recusas(m)
    bloqueantes = [i for i in itens if i["bloqueante"]]
    pronto = not rec and not bloqueantes
    contagem = {e: sum(1 for i in itens if i["estado"] == e) for e in sorted(ESTADOS)}
    return {
        "pronto_para_protocolo": pronto,
        "veredito": ("PRONTO PARA PROTOCOLO (conferir ato do RT/prefeitura)"
                     if pronto else "NÃO PROTOCOLAR AINDA — pacote de ensaio"),
        "status_prefeitura": m["prefeitura"]["status"],
        "rt_assinados": m["rt"]["assinados"],
        "contagem": contagem, "total_itens": len(itens),
        "bloqueantes": [i["id"] for i in bloqueantes],
        "recusas_modelo": rec,
        "hash_modelo_sha256": hash_modelo(m),
        "nota": "Software é ferramenta; veredito é do RT habilitado e da "
                "autoridade competente. Evidência declarada não é verificada "
                "pelo software.",
    }


def quadro_parametros(m):
    """Calculado do modelo x exigido (exigido so com certidão — nunca inventar)."""
    a = áreas(m)
    amin, fmin = MINIMOS[m["uso"]]
    return [
        {"parametro": "Área do lote", "calculado": f"{a['terreno_m2']:.2f} m²",
         "exigido": f"mínimo {amin} m² p/ o uso (LC 156/2008 Anexo III)",
         "fonte": "modelo golden 10x20 (premissa)"},
        {"parametro": "Frente/testada", "calculado": f"{m['lote']['frente_m']:.2f} m",
         "exigido": f"mínimo {fmin} m p/ o uso (LC 156/2008 Anexo III)",
         "fonte": "modelo golden (premissa)"},
        {"parametro": "Taxa de ocupacao (projeção/lote)",
         "calculado": f"{a['taxa_ocupacao_pct']:.1f}% ({a['projecao_m2']:.2f} m²)",
         "exigido": "aguarda certidão/informações básicas", "fonte": "modelo (premissa)"},
        {"parametro": "Coeficiente de aproveitamento (construída/lote)",
         "calculado": f"{a['coef_aproveitamento']:.2f} ({a['construida_m2']:.2f} m²)",
         "exigido": "aguarda certidão/informações básicas", "fonte": "modelo (premissa)"},
        {"parametro": "Área permeável",
         "calculado": f"{a['permeavel_m2']:.2f} m² ({a['permeavel_pct']:.1f}%)",
         "exigido": "aguarda certidão; material não declarado", "fonte": "premissa declarada"},
        {"parametro": "Recuo frontal",
         "calculado": f"{m['edificação']['recuo_frontal_m']:.2f} m",
         "exigido": "aguarda certidão", "fonte": "premissa, não certidão"},
        {"parametro": "Pavimentos / pé-direito",
         "calculado": f"{m['edificação']['pavimentos']} / {m['edificação']['pe_direito_m']:.2f} m",
         "exigido": "gabarito aguarda certidão", "fonte": "modelo (premissa)"},
        {"parametro": "Vagas", "calculado": "não declaradas",
         "exigido": "aguarda certidão/uso", "fonte": "ausência declarada"},
    ]


SISTEMAS_MEMORIAL = ["estrutura", "vedação", "cobertura", "esquadrias/aberturas",
                     "instalações hidráulicas", "instalações elétricas",
                     "acabamentos", "área permeável (material/sistema)",
                     "acessibilidade", "prevenção/incêndio"]


def memorial_descritivo(m, evidencias=None):
    """Memorial gerado do modelo; o que o modelo não tem sai como ausência."""
    a, v = áreas(m), veredito(m, evidencias)
    vazio = lambda s: s if s else "____________ (vazio/declarado)"
    linhas = [
        "# Memorial descritivo — gerado do modelo (ensaio, NÃO APROVADO)",
        "",
        f"**{m['título']}** · {m['município']} · {m['data']} · revisão {m['revisão']} · "
        f"escala {m['escala']} · formato físico {m['formato_fisico']}",
        f"Hash do modelo (SHA-256): `{v['hash_modelo_sha256']}`",
        f"Status: {m['prefeitura']['status']} · RT assinados: {m['rt']['assinados']}",
        "",
        "## 1. Identificação (vazia até existir cliente/lote real)",
        f"- Proprietário: {vazio(m['proprietário'])}",
        f"- Endereço: {vazio(m['endereço'])}",
        f"- Lote/quadra/bairro: {vazio(m['lote_quadra_bairro'])}",
        f"- Inscrição cadastral: {vazio(m['inscricao_cadastral'])}",
        f"- Projetista: {m['projetista']}",
        "- Responsável técnico: ____________ CREA/CAU: ____________ "
        "ART/RRT: ____________ (RT vazio 0/21)",
        "",
        "## 2. Lote e uso (premissa golden case, não é levantamento)",
        f"- Lote-base {m['lote']['frente_m']:.2f} x {m['lote']['fundo_m']:.2f} m = "
        f"{a['terreno_m2']:.2f} m²; uso {m['uso'].replace('_', ' ')} "
        f"(mínimo {MINIMOS[m['uso']][0]} m²/{MINIMOS[m['uso']][1]} m, LC 156/2008 Anexo III).",
        "- Certidão de zoneamento/informações básicas: AUSENTE — recuos, índices, "
        "vagas e gabarito reais ainda não conferidos.",
        "",
        "## 3. Edificação (premissas do modelo)",
        f"- {m['edificação']['largura_m']:.2f} x {m['edificação']['profundidade_m']:.2f} m, "
        f"{m['edificação']['pavimentos']} pavimento(s), pé-direito "
        f"{m['edificação']['pe_direito_m']:.2f} m, recuo frontal premissa "
        f"{m['edificação']['recuo_frontal_m']:.2f} m.",
        f"- Projeção {a['projecao_m2']:.2f} m² · construída {a['construida_m2']:.2f} m² · "
        f"TO {a['taxa_ocupacao_pct']:.1f}% · CA {a['coef_aproveitamento']:.2f} · "
        f"permeável premissa {a['permeavel_m2']:.2f} m² ({a['permeavel_pct']:.1f}%).",
        "",
        "## 4. Ambientes (áreas de premissa; soma fecha com a construída)",
    ]
    linhas += [f"- {amb['nome']}: {amb['area_m2']:.2f} m²" for amb in m["ambientes"]]
    linhas += [f"- **Total: {a['soma_ambientes_m2']:.2f} m²**", "",
               "## 5. Sistemas e matériais — ausências declaradas"]
    for s in SISTEMAS_MEMORIAL:
        declarado = m.get("matériais", {}).get(s)
        linhas.append(f"- {s}: {declarado if declarado else 'NÃO DECLARADO no modelo — RT/projetista define e assina'}")
    linhas += [
        "",
        "## 6. O que falta p/ protocolar (checklist DAP/PAS)",
        f"- Veredito do validador: **{v['veredito']}** "
        f"(presente {v['contagem']['presente']}, parcial {v['contagem']['parcial']}, "
        f"ausente {v['contagem']['ausente']}, não aplicável "
        f"{v['contagem']['nao_aplicavel']} de {v['total_itens']} itens; bloqueantes: "
        f"{', '.join(v['bloqueantes']) or 'nenhum'}).",
        "- Modelo oficial do selo (download/DWG, LC 425/2021) não localizado na "
        "busca pública de 27/12/2026: selo atual é genérico declarado.",
        "- Sem preço neste pacote: SINAPI confirmado segue 0/147 e candidato "
        "não precifica (frente separada).",
        "",
        "Software é ferramenta; veredito é do profissional habilitado/RT e da "
        "autoridade competente. Nada aqui e aprovação da prefeitura.",
    ]
    return "\n".join(linhas) + "\n"
