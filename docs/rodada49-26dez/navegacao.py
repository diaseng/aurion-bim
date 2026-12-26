#!/usr/bin/env python3
"""Agrupamento da barra de disciplinas (rodada 48), sobre o mesmo
federado um GUID das rodadas 20-47 (lote-base Lavras 10x20).

Fatia seguinte ao IFC4/viewer da rodada 47, na fila declarada no
relatorio R47: a barra de abas rolava na horizontal com 31 abas
de 9,5 px. Agora sao 32 abas (entra Navegacao) em 6 grupos de
disciplina — Projeto, Estrutura, Instalacoes, Acabamentos,
Calculo RT e Orcamento — com um grupo visivel por vez (maior
grupo: 11 abas), rotulo legivel, busca por nome sem acento,
teclado (setas/Home/End) e aria-selected na viewport. O mapa
grupo->abas e validado: aba duplicada, desconhecida, faltante
ou grupo vazio sao recusados sem clamp e sem alterar o estado
anterior. Selecionar aba ativa o grupo dela; selecionar grupo
mantem a aba se ela pertence ao grupo, senao ativa a primeira
do grupo (propagacao nomeada, nunca aba orfa). Contraste da
paleta grafite/aco e calculado pela formula de luminancia
relativa com premissas declaradas; o limite aplicavel e campo
do RT/acessibilidade — ausencia declarada, nenhum limiar
normativo presumido nem conformidade afirmada pelo software.
Indice R48: 33 folhas (31 da R47 + INT-01/INT-02), executivo
bloqueado sem RT + ART/RRT assinando cada folha, selo RT vazio.
Software e ferramenta; veredito e do RT. Cleber e projetista,
nunca engenheiro ou arquiteto.
"""
from __future__ import annotations

import copy
import hashlib
import unicodedata

from comum import SELO, guid
import calculo_completo as cx
import ifc_viewer as iv
import sinapi_mensal as sm

AUS = cx.AUS
TRI_LEVE, TRI_RENDER = 220, 16000
NORMAS = [
    "ABNT NBR 6492 (representacao de projetos de arquitetura): "
    "citada por numero e assunto, tabela nao copiada",
    "ABNT NBR ISO 9241-11 (ergonomia da interacao humano-"
    "sistema, usabilidade): citada por numero e assunto; "
    "criterio de aceite e campo do RT/usuario",
    "W3C WCAG (diretrizes de acessibilidade para conteudo "
    "web): citada por assunto; limiar aplicavel e campo do "
    "RT/acessibilidade, nao presumido",
]
AUSENCIAS = [
    "limiar de contraste/legibilidade aplicavel declarado "
    "pelo RT/acessibilidade (razao calculada, conformidade "
    "nao afirmada pelo software)",
    "teste de usabilidade com usuario real registrado "
    "(dono/cliente); navegacao conferida so em teste proprio",
    "abertura do IFC em visualizador de terceiro "
    "(rodada 47: viewer proprio, terceiro ausencia declarada)",
    "arquivo mensal SINAPI real, vinculo item-codigo e BDI "
    "(orcamentista/RT, rodada 46: 0/5 precificados)",
    "campos do RT do consolidado R45 (0/21 declarados)",
    "assinatura do RT e ART/RRT em cada folha (sem isso o "
    "pacote segue anteprojeto, nao executivo)",
]
# (id, rotulo na tela) — rotulos iguais aos da viewport
ABAS = [
    ("arquitetura", "Arquitetura"), ("estrutura", "Estrutura"),
    ("instalacoes", "Instalações"), ("terreno", "Terreno"),
    ("orcamento", "Orçamento"), ("apolo", "Solar"),
    ("naiade", "Piscina"), ("flora", "Flora"),
    ("acabamentos", "Acabamentos"), ("piso-teto", "Piso e teto"),
    ("esquadrias", "Esquadrias"), ("cobertura", "Cobertura"),
    ("fundacao", "Fundação"), ("laje", "Laje"),
    ("escada", "Escada"), ("rampa", "Rampa"),
    ("pranchas", "Pranchas"), ("vento-torre", "Vento e torre"),
    ("contraventamento-sala", "Contravent."),
    ("carga-vertical", "Carga vert."),
    ("resistencia-secoes", "Seções RT"),
    ("armadura-rt", "Armadura"),
    ("fundacao-solo-rt", "Fund. solo"),
    ("pranchas-executivas", "Executivas"),
    ("calculo-rt", "Cálculo RT"),
    ("calculo-disciplinas", "Disciplinas RT"),
    ("combinacoes-rt", "Combinações RT"),
    ("calculo-completo-rt", "Cálculo completo"),
    ("orcamento-mensal", "Orç. mensal"),
    ("modelo-aberto", "Modelo aberto"), ("mep", "MEP"),
    ("navegacao", "Navegação"),
]
# (id, rotulo, [abas na ordem da tela])
GRUPOS = [
    ("projeto", "Projeto",
     ["arquitetura", "terreno", "pranchas",
      "pranchas-executivas", "modelo-aberto", "navegacao"]),
    ("estrutura", "Estrutura",
     ["estrutura", "fundacao", "laje", "escada", "rampa",
      "vento-torre", "contraventamento-sala", "carga-vertical",
      "resistencia-secoes", "armadura-rt", "fundacao-solo-rt"]),
    ("instalacoes", "Instalações",
     ["instalacoes", "mep", "apolo", "naiade"]),
    ("acabamentos", "Acabamentos",
     ["acabamentos", "piso-teto", "esquadrias", "cobertura",
      "flora"]),
    ("calculo-rt", "Cálculo RT",
     ["calculo-rt", "calculo-disciplinas", "combinacoes-rt",
      "calculo-completo-rt"]),
    ("orcamento", "Orçamento",
     ["orcamento", "orcamento-mensal"]),
]
FOLHAS_R48 = iv.FOLHAS_R47 + [
    ("INT-01", "Interface",
     "INT-01-agrupamento-disciplinas.svg",
     "limiar de legibilidade e assinatura RT/ART-RRT"),
    ("INT-02", "Interface",
     "INT-02-mapa-navegacao-contraste.svg",
     "teste com usuario real e assinatura RT/ART-RRT"),
]
# pares (nome, texto, fundo) da identidade grafite/aco vigente
PARES_CONTRASTE = [
    ("texto principal", "#23282e", "#ffffff"),
    ("texto secundario", "#46525f", "#f7f8f9"),
    ("acento estrutura", "#1f5fa6", "#ffffff"),
    ("Minerva ambar", "#b45309", "#ffffff"),
]


def modelo_caso_navegacao():
    """Federado da rodada 47 intacto + instancia navegacao."""
    m = iv.modelo_caso_ifc()
    inst = {"nome": "navegacao-disciplinas",
            "tipo": "navegacao-disciplinas",
            "guid": guid("navegacao-disciplinas"),
            "hospedeiro_guid": guid("ifc-exportacao-viewer"),
            "triangulos_modelo_leve": TRI_LEVE,
            "triangulos_render": TRI_RENDER, "selo": SELO}
    m.instancias[inst["guid"]] = inst
    return m


def validar_grupos(grupos=GRUPOS, abas=ABAS):
    """Mapa valido: cada aba em exatamente um grupo, nenhum
    grupo vazio, nenhuma aba desconhecida ou faltante.
    Recusa sem clamp (ValueError nomeando o defeito)."""
    conhecidas = [a for a, _r in abas]
    if len(set(conhecidas)) != len(conhecidas):
        raise ValueError("aba duplicada na lista de abas")
    vistas = []
    for gid, _rotulo, membros in grupos:
        if not membros:
            raise ValueError(f"grupo vazio: {gid}")
        for aba in membros:
            if aba not in conhecidas:
                raise ValueError(f"aba desconhecida: {aba}")
            if aba in vistas:
                raise ValueError(f"aba em dois grupos: {aba}")
            vistas.append(aba)
    faltantes = [a for a in conhecidas if a not in vistas]
    if faltantes:
        raise ValueError(f"abas sem grupo: {faltantes}")
    return {"grupos": len(grupos), "abas": len(conhecidas),
            "maior_grupo": max(len(m) for _g, _r, m in grupos),
            "selo": SELO}


def grupo_da_aba(aba, grupos=GRUPOS):
    for gid, _rotulo, membros in grupos:
        if aba in membros:
            return gid
    raise ValueError(f"aba desconhecida: {aba!r}")


def estado_inicial():
    return {"grupo": "projeto", "aba": "arquitetura"}


def selecionar_grupo(estado, grupo, grupos=GRUPOS):
    """Ativa o grupo; mantem a aba se ela pertence a ele,
    senao ativa a primeira aba do grupo. Grupo desconhecido
    recusa sem alterar o estado anterior."""
    mapa = {g: m for g, _r, m in grupos}
    if grupo not in mapa:
        raise ValueError(f"grupo desconhecido: {grupo!r}")
    novo = copy.deepcopy(estado)
    novo["grupo"] = grupo
    if novo["aba"] not in mapa[grupo]:
        novo["aba"] = mapa[grupo][0]
    return novo


def selecionar_aba(estado, aba, grupos=GRUPOS):
    """Ativa a aba e o grupo dela (propagacao). Aba
    desconhecida recusa sem alterar o estado anterior."""
    grupo = grupo_da_aba(aba, grupos)
    novo = copy.deepcopy(estado)
    novo.update({"grupo": grupo, "aba": aba})
    return novo


def _sem_acento(texto):
    return "".join(c for c in unicodedata.normalize(
        "NFKD", str(texto).lower())
        if not unicodedata.combining(c)).strip()


def buscar(termo, abas=ABAS, grupos=GRUPOS):
    """Busca por nome/id sem acento: devolve aba+grupo.
    Termo vazio ou sem correspondencia recusa sem clamp
    (nunca cai na primeira aba por presuncao)."""
    t = _sem_acento(termo)
    if not t:
        raise ValueError("termo de busca vazio")
    for aba, rotulo in abas:
        if t in _sem_acento(rotulo) or t in _sem_acento(aba):
            return {"aba": aba, "rotulo": rotulo,
                    "grupo": grupo_da_aba(aba, grupos)}
    raise ValueError(f"sem correspondencia para: {termo!r}")


def _luminancia(hexa):
    canais = [int(hexa[i:i + 2], 16) / 255
              for i in (1, 3, 5)]
    lin = [c / 12.92 if c <= 0.03928
           else ((c + 0.055) / 1.055) ** 2.4 for c in canais]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contraste(texto, fundo):
    """Razao de contraste calculada (luminancia relativa).
    Premissa declarada; limiar aplicavel e ausencia declarada
    (campo do RT/acessibilidade), sem veredito do software."""
    lt, lf = _luminancia(texto), _luminancia(fundo)
    claro, escuro = max(lt, lf), min(lt, lf)
    return {"texto": texto, "fundo": fundo,
            "razao": round((claro + 0.05) / (escuro + 0.05), 2),
            "limite_aplicavel": AUS,
            "estado": "calculado_sem_veredito", "selo": SELO}


def resumo():
    v = validar_grupos()
    return {
        "grupos": [{"id": g, "rotulo": r, "abas": list(m),
                    "total": len(m)} for g, r, m in GRUPOS],
        "total_grupos": v["grupos"], "total_abas": v["abas"],
        "maior_grupo": v["maior_grupo"],
        "abas_visiveis_antes": 31,
        "abas_visiveis_agora_max": v["maior_grupo"],
        "contrastes": [dict(nome=n, **contraste(t, f))
                       for n, t, f in PARES_CONTRASTE],
        "normas_citadas": NORMAS,
        "ausencias_declaradas": AUSENCIAS, "selo": SELO}


def indice_r48(modelo, conteudos=None):
    conteudos = conteudos or {}
    folhas = []
    for codigo, disciplina, arquivo, pendencia in FOLHAS_R48:
        svg = conteudos.get(arquivo)
        folhas.append({
            "folha": codigo, "disciplina": disciplina,
            "arquivo": f"pranchas/{arquivo}",
            "escala_declarada": "1:20",
            "revisao_pacote": "R48",
            "estado": "anteprojeto",
            "executivo": "bloqueado_sem_assinatura_rt_art_rrt",
            "pendencia_rt": pendencia,
            "sha256": (hashlib.sha256(
                svg.encode("utf-8")).hexdigest()
                if svg is not None else AUS)})
    return {"total_folhas": len(folhas), "folhas": folhas,
            "manifesto_modelo": modelo.manifesto(),
            "selo": SELO}


def matriz_par_a_par(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    pares = [
        ("nav-ifc", nomes["navegacao-disciplinas"],
         nomes["ifc-exportacao-viewer"]),
        ("nav-sinapi", nomes["navegacao-disciplinas"],
         nomes["orcamento-sinapi-mensal"]),
        ("nav-completo", nomes["navegacao-disciplinas"],
         nomes["calculo-completo-rt"]),
    ]
    parede = next(iter(modelo.paredes.values()))
    pares.append(("nav-parede", nomes["navegacao-disciplinas"],
                  parede["guid"]))
    guids_modelo = set(nomes.values()) | set(modelo.paredes)
    return [{"par": nome, "guid_a": a, "guid_b": b,
             "no_modelo": a in guids_modelo and b in guids_modelo}
            for nome, a, b in pares]


def memoria(modelo):
    nomes = {i["nome"]: i["guid"]
             for i in modelo.instancias.values()}
    return {
        "projeto_tipo": "casa unifamiliar ficticia, lote-base "
                        "10x20 m em Lavras, mesmo federado um GUID",
        "lavras": "frente de 10 m, lote-base 10x20; "
                  "multifamiliar/misto/economico local "
                  "300 m2/12 m (kitnet/loja so 12x25 ou dois "
                  "lotes); certidao e campo do RT",
        "guids": {
            "ifc-exportacao-viewer":
                nomes["ifc-exportacao-viewer"],
            "navegacao-disciplinas":
                nomes["navegacao-disciplinas"]},
        "navegacao": resumo(),
        "consolidado_r45": cx.consolidado_disciplinas(modelo),
        "orcamento_r46": sm.orcamento(modelo),
        "indice_r48": indice_r48(modelo),
        "normas_citadas": NORMAS,
        "triangulos_modelo_leve": TRI_LEVE,
        "triangulos_render": TRI_RENDER,
        "ausencias_declaradas": AUSENCIAS,
        "veredito": AUS + ": executivo so com RT habilitado + "
                    "ART/RRT assinando cada folha",
        "selo": SELO}
