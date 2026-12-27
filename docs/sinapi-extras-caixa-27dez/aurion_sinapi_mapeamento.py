#!/usr/bin/env python3
"""Aurion R75 — Saturno: ficha de mapeamento biblioteca↔SINAPI dos 147.

Até a R73 a cobertura era 0/147 com de-para e a única ajuda era
`sugerir_candidatos` por palavra-chave solta (sinapi_ingestao_r69):
sem critério de unidade, sem exclusão, sem ambiguidade, sem ciclo de
vida do de-para quando a base mensal muda. Quando o dono fornecer a
base oficial, confirmar 147 itens na mão, um a um, sem critério prévio
é onde nasce preço errado com cara de certo.

Esta fatia prepara a confirmação ANTES da base chegar, sem inventar
preço nem código SINAPI (nenhum código real consta aqui):

1. Cada um dos 147 elementos ganha ficha de mapeamento: categoria
   (composição direta / insumo / receita a montar / condicional ao RT /
   não precificável), termos-núcleo obrigatórios na descrição oficial,
   termos de apoio, exclusões que rejeitam candidato, unidade esperada
   e prioridade de confirmação.
2. Contra uma base (quando existir), candidato só pontua com unidade
   compatível e núcleo presente; exclusão rejeita nomeando o termo;
   dois candidatos fortes empatados = AMBÍGUO, vai para a fila humana
   — o motor nunca escolhe sozinho nem precifica sugestão.
3. De-para confirmado é registro com quem/quando/mês da base/hash.
   Na base do mês seguinte ele é revalidado: código sumiu, unidade
   mudou ou núcleo saiu da descrição = SUSPENSO e preço bloqueado até
   reconfirmação. Variação de preço sozinha não suspende (é o diff
   mensal esperado) mas é reportada.
4. Orçamento só precifica de-para confirmado E vigente. Todo o resto
   é ausência declarada — nunca zero, nunca estimativa.

Base real segue 0 importada (0/11), cobertura confirmada 0/147.
Fixture de teste é sintética e rotulada TESTE. Software é ferramenta;
quem confirma de-para e assina é o profissional habilitado (RT fora
do denominador, selo vazio 0/21).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import unicodedata
from datetime import date

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SELO = "Anteprojeto — RT ausente 0/21 — executivo bloqueado"

CAT_DIRETA = "composicao_direta"
CAT_INSUMO = "insumo"
CAT_RECEITA = "receita_a_montar"
CAT_CONDICIONAL = "condicional_rt"
CAT_NAO = "nao_precificavel"

# ---------------------------------------------------------------- utils
def _norm(s):
    s = "".join(c for c in unicodedata.normalize("NFKD", s or "")
                if not unicodedata.combining(c)).lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", s)).strip()


def _tokens(s):
    return set(_norm(s).split())


def norm_unidade(u):
    """Normaliza grafias de unidade; não converte grandeza."""
    u = _norm(u).replace(" ", "")
    mapa = {"m2": "m2", "m": "m", "un": "un", "und": "un", "unid": "un",
            "kg": "kg", "m3": "m3", "l": "l", "cj": "cj", "vb": "vb",
            "par": "par", "h": "h", "mes": "mes"}
    return mapa.get(u, u or None)


# Unidades aceitas por unidade do elemento. Conversão de grandeza
# (ex.: pilar un -> m3 de concreto) NÃO é equivalência: vira receita.
UNIDADES_ACEITAS = {
    "un": {"un", "cj"},
    "m": {"m"},
    "m2": {"m2"},
    "kg": {"kg"},
    "m3": {"m3"},
}


class RecusaMapeamento(ValueError):
    """Recusa nomeada, sem clamp e sem escolha silenciosa."""


# ------------------------------------------------- fichas dos 147 itens
# Regra: (categoria, nucleo, apoio, exclusoes, prioridade)
# nucleo = TODOS os termos precisam constar na descrição oficial.
# Termos são vocabulário de busca declarado, não descrição SINAPI real.
_REGRAS = [
    # --- Jupiter / elétrica
    (r"ponto de luz", CAT_RECEITA, ["ponto", "luz"], ["teto", "parede", "interruptor", "eletroduto", "condutor"],
     ["luminaria", "lampada"], 2),
    (r"circuito iluminacao|circuito tomadas|circuito chuveiro", CAT_RECEITA, ["circuito"],
     ["condutor", "eletroduto", "disjuntor"], [], 2),
    (r"luminaria", CAT_INSUMO, ["luminaria"], ["led", "linear", "sobrepor", "embutir"],
     ["poste", "publica"], 2),
    (r"interruptor", CAT_INSUMO, ["interruptor"], ["simples", "paralelo", "caixa", "placa"],
     ["disjuntor"], 2),
    (r"tomada", CAT_INSUMO, ["tomada"], ["caixa", "placa", "2p", "terra"],
     ["industrial"], 2),
    (r"quadro de distribuicao|qd unidade", CAT_RECEITA, ["quadro", "distribuicao"],
     ["disjuntor", "barramento", "caixa"], ["medicao"], 1),
    (r"quadro geral", CAT_CONDICIONAL, ["quadro", "medicao"], ["padrao", "concessionaria"],
     [], 4),
    (r"eletroduto", CAT_DIRETA, ["eletroduto"], ["pvc", "rigido", "flexivel", "embutido"],
     ["caixa"], 1),
    (r"caixa de passagem", CAT_INSUMO, ["caixa", "passagem"], ["octogonal", "pvc", "embutir"],
     ["inspecao", "gordura"], 2),
    (r"spda|descida spda", CAT_CONDICIONAL, ["spda"], ["descida", "captacao", "aterramento"],
     [], 4),
    (r"aterramento", CAT_CONDICIONAL, ["aterramento"], ["haste", "cobre", "caixa", "inspecao"],
     [], 4),
    (r"ponto chuveiro eletrico|circuito chuveiro", CAT_RECEITA, ["circuito", "chuveiro"],
     ["condutor", "disjuntor", "eletroduto"], ["aquecedor"], 2),
    (r"condutores", CAT_DIRETA, ["cabo"], ["cobre", "isolado", "flexivel"],
     ["eletroduto"], 1),
    (r"disjuntor", CAT_INSUMO, ["disjuntor"], ["termomagnetico", "din", "monopolar", "bipolar"],
     ["dr", "diferencial"], 2),
    (r"dispositivo dr", CAT_INSUMO, ["interruptor", "diferencial"], ["residual", "dr"],
     ["disjuntor"], 2),
    (r"dps", CAT_CONDICIONAL, ["dps"], ["protetor", "surto", "classe"], [], 4),
    (r"padrao de entrada|poste", CAT_CONDICIONAL, ["padrao", "entrada"],
     ["poste", "medicao", "concessionaria"], [], 4),
    (r"barramento", CAT_INSUMO, ["barramento"], ["quadro", "cobre", "neutro", "terra"],
     [], 3),
    (r"inversor|painel fv", CAT_CONDICIONAL, ["fotovoltaico"], ["inversor", "modulo", "painel"],
     [], 4),
    (r"campainha|interfone", CAT_INSUMO, ["campainha"], ["interfone", "ponto"], [], 3),
    (r"ponto de rede", CAT_RECEITA, ["ponto", "rede"], ["cabo", "categoria", "tomada"],
     ["eletrica"], 3),
    # --- Netuno / hidráulica
    (r"reservatorio|cisterna", CAT_RECEITA, ["reservatorio"], ["fibra", "polietileno", "caixa", "agua"],
     ["bomba"], 1),
    (r"registro", CAT_INSUMO, ["registro"], ["gaveta", "esfera", "pressao", "metal"],
     ["caixa"], 2),
    (r"torneira", CAT_INSUMO, ["torneira"], ["parede", "bancada", "metal", "jardim"],
     ["boia"], 2),
    (r"chuveiro ponto agua fria", CAT_INSUMO, ["chuveiro"], ["eletrico", "ducha"], ["circuito"], 3),
    (r"bacia", CAT_DIRETA, ["bacia", "sanitaria"], ["caixa", "acoplada", "assento", "louca"],
     ["caixa de descarga"], 2),
    (r"lavatorio", CAT_DIRETA, ["lavatorio"], ["louca", "coluna", "sifao", "torneira"],
     ["bancada"], 2),
    (r"pia de cozinha", CAT_DIRETA, ["pia", "cozinha"], ["aco", "inox", "cuba", "bancada"],
     ["tanque"], 2),
    (r"tanque de lavar", CAT_DIRETA, ["tanque"], ["louca", "marmore", "sintetico"],
     ["reservatorio", "combustivel"], 2),
    (r"ralo", CAT_INSUMO, ["ralo"], ["sifonado", "pvc", "grelha"], [], 2),
    (r"caixa de inspecao", CAT_DIRETA, ["caixa", "inspecao"], ["esgoto", "alvenaria", "pvc"],
     ["gordura", "passagem"], 2),
    (r"caixa de gordura", CAT_DIRETA, ["caixa", "gordura"], ["pvc", "alvenaria", "sifonada"],
     ["inspecao"], 2),
    (r"tubo agua fria|ramal agua fria", CAT_DIRETA, ["tubo"], ["pvc", "soldavel", "agua", "fria"],
     ["esgoto", "pluvial", "cobre"], 1),
    (r"tubo esgoto|prumada esgoto", CAT_DIRETA, ["tubo", "esgoto"], ["pvc", "serie", "reforcada"],
     ["pluvial", "agua fria"], 1),
    (r"tubo pluvial|descida pluvial", CAT_DIRETA, ["tubo"], ["pvc", "pluvial", "descida"],
     ["esgoto"], 1),
    (r"prumada coluna|coluna de ventilacao", CAT_RECEITA, ["coluna"],
     ["tubo", "pvc", "ventilacao"], [], 2),
    (r"hidrometro", CAT_CONDICIONAL, ["hidrometro"], ["cavalete", "entrada", "concessionaria"],
     [], 4),
    (r"aquecedor solar|boiler", CAT_CONDICIONAL, ["aquecedor", "solar"],
     ["boiler", "coletor", "reservatorio"], [], 4),
    (r"aquecedor agua quente", CAT_CONDICIONAL, ["aquecedor"], ["passagem", "gas", "eletrico"],
     ["solar"], 4),
    (r"bomba", CAT_INSUMO, ["bomba"], ["recalque", "centrifuga", "motor"],
     ["concreto"], 2),
    (r"fossa|filtro", CAT_CONDICIONAL, ["fossa"], ["septica", "filtro", "anaerobio", "sumidouro"],
     [], 4),
    (r"valvula de retencao", CAT_INSUMO, ["valvula", "retencao"], ["metal", "pvc"], [], 3),
    (r"maquina de lavar", CAT_RECEITA, ["ponto"], ["agua", "esgoto", "torneira", "sifao"],
     [], 3),
    (r"calha", CAT_DIRETA, ["calha"], ["galvanizada", "pvc", "aluminio", "telhado"],
     ["rufo"], 2),
    (r"extravasor", CAT_RECEITA, ["extravasor"], ["tubo", "reservatorio", "ladrao"], [], 3),
    # --- Vulcano / estrutural
    (r"pilar metalico|trelica", CAT_CONDICIONAL, ["estrutura", "metalica"],
     ["perfil", "trelica", "aco"], [], 4),
    (r"parede vedacao", CAT_DIRETA, ["alvenaria"], ["bloco", "ceramico", "vedacao", "argamassa"],
     ["estrutural", "concreto"], 1),
    (r"pilar", CAT_RECEITA, ["pilar"], ["concreto", "forma", "armacao", "aco"],
     ["metalico"], 1),
    (r"viga|cinta de amarracao|verga", CAT_RECEITA, ["viga"], ["concreto", "forma", "armacao"],
     ["metalica", "madeira"], 1),
    (r"laje macica|laje painel", CAT_RECEITA, ["laje"], ["concreto", "macica", "forma", "armacao"],
     ["trelicada", "pre"], 1),
    (r"malha da laje|barra|estribo", CAT_DIRETA, ["armacao"], ["aco", "ca", "kg", "tela"],
     ["forma"], 1),
    (r"sapata|bloco de fundacao", CAT_CONDICIONAL, ["sapata"], ["concreto", "escavacao", "forma"],
     ["estaca"], 4),
    (r"estaca", CAT_CONDICIONAL, ["estaca"], ["escavada", "pre", "moldada", "helice"],
     ["sapata"], 4),
    (r"escada estrutural|escada lance", CAT_RECEITA, ["escada"], ["concreto", "forma", "armacao"],
     ["metalica", "madeira", "caracol"], 2),
    (r"muro de arrimo", CAT_CONDICIONAL, ["muro", "arrimo"], ["concreto", "bloco", "drenagem"],
     ["fechamento"], 4),
    (r"telhado|pano de cobertura", CAT_DIRETA, ["telhamento"], ["telha", "ceramica", "fibrocimento", "metalica", "madeiramento"],
     ["laje"], 1),
    (r"junta de dilatacao", CAT_DIRETA, ["junta", "dilatacao"], ["selante", "isopor", "mastique"],
     [], 3),
    # --- Vesta / arquitetura
    (r"portao pedestre", CAT_DIRETA, ["portao"], ["metalico", "gradil", "pedestre", "ferro"],
     ["basculante", "veiculos"], 2),
    (r"porta", CAT_DIRETA, ["porta"], ["madeira", "giro", "batente", "ferragem", "fechadura"],
     ["vidro", "aluminio", "corta fogo"], 1),
    (r"janela", CAT_DIRETA, ["janela"], ["aluminio", "correr", "maxim", "vidro"],
     ["madeira"], 1),
    (r"rampa", CAT_RECEITA, ["rampa"], ["concreto", "piso", "corrimao"], [], 3),
    (r"guarda corpo", CAT_DIRETA, ["guarda", "corpo"], ["metalico", "vidro", "corrimao", "aco"],
     [], 2),
    (r"bancada de cozinha", CAT_DIRETA, ["bancada"], ["granito", "marmore", "pia", "cozinha"],
     ["madeira"], 2),
    # --- MEP / incêndio (cena; projeto = RT)
    (r"extintor", CAT_INSUMO, ["extintor"], ["po", "quimico", "co2", "agua"], [], 3),
    (r"sinalizacao saida", CAT_INSUMO, ["sinalizacao"], ["saida", "emergencia", "placa"], [], 3),
    (r"hidrante", CAT_CONDICIONAL, ["hidrante"], ["caixa", "mangueira", "abrigo"], [], 4),
    # --- Flora / Naiade / Stadium / muros
    (r"arvore|palmeira", CAT_DIRETA, ["plantio"], ["arvore", "muda", "cova", "adubo"],
     ["poda", "remocao"], 3),
    (r"arbusto|forracao|gramado", CAT_DIRETA, ["plantio"], ["grama", "forracao", "arbusto", "muda"],
     ["poda"], 3),
    (r"piso permeavel", CAT_DIRETA, ["piso"], ["permeavel", "intertravado", "bloco", "concreto"],
     ["ceramico", "porcelanato"], 2),
    (r"canteiro irrigado", CAT_RECEITA, ["irrigacao"], ["gotejamento", "canteiro", "tubo"],
     [], 3),
    (r"deck", CAT_DIRETA, ["deck"], ["madeira", "piso", "estrutura"], ["piscina"], 3),
    (r"pergolado", CAT_RECEITA, ["pergolado"], ["madeira", "estrutura"], [], 3),
    (r"lago|margem plantada|piscina natural", CAT_CONDICIONAL, ["lago"],
     ["manta", "impermeabilizacao", "escavacao"], ["piscina de fibra"], 4),
    (r"quadra poliesportiva", CAT_RECEITA, ["quadra"], ["piso", "poliesportiva", "pintura"],
     [], 3),
    (r"alambrado", CAT_DIRETA, ["alambrado"], ["tela", "galvanizada", "poste", "fechamento"],
     [], 3),
    (r"muro fechamento", CAT_DIRETA, ["muro"], ["alvenaria", "bloco", "chapisco", "reboco"],
     ["arrimo"], 2),
]

# Não precificáveis por natureza: diagrama, conceito, proxy de cena,
# metadado do modelo. Mapear isso a preço seria inventar custo.
_NAO_PRECIFICAVEL = {
    "vul-eixo-malha": "eixo de desenho, não serviço",
    "vul-carga-distribuida": "diagrama de carga, não serviço",
    "vul-apoio": "vínculo de modelo estrutural, não serviço",
}
_NAO_POR_MODULO = {"saturno", "minerva", "mercurio", "hermes", "normas",
                   "topos", "catalogo"}
_NAO_POR_NOME = [
    (r"rota de fuga", "traçado de rota; custo está nos itens que a compõem"),
    (r"area tecnica cobertura", "área de cena, sem serviço definido"),
    (r"unidade habitacional tipo", "unidade inteira não é item de base: orça-se pelos serviços"),
    (r"lote 12|curva de nivel", "polígono/levantamento, não serviço de obra"),
    (r"item de quantidade|curva abc|proposta com premissa|elemento federado|"
     r"nota de compatibilizacao|rascunho de mensagem|citacao de norma|"
     r"ausencia declarada", "metadado do modelo, não serviço"),
    (r"sofa|poltrona|mesa|cama|guarda roupa|geladeira|fogao|painel tv|"
     r"vaso com planta|banco de jardim", "mobiliário proxy de cena; fora do orçamento de obra"),
]


def carregar_elementos(caminho=None):
    caminho = caminho or os.path.join(BASE_DIR, "elementos-147.json")
    with open(caminho, encoding="utf-8") as fh:
        dados = json.load(fh)
    els = dados["elementos"]
    if len(els) != 147 or len({e["id"] for e in els}) != 147:
        raise RecusaMapeamento(f"snapshot inesperado: {len(els)} elementos")
    return els


def ficha(elemento):
    """Ficha de mapeamento de um elemento. Nunca contém código/preço."""
    nome_n = _norm(elemento["nome"])
    base = {"id": elemento["id"], "nome": elemento["nome"],
            "modulo": elemento["modulo"],
            "unidade_elemento": norm_unidade(elemento.get("unidade")),
            "depara_confirmado": None, "preco": None,
            "status_preco": "ausência declarada — base real 0/11, "
                            "cobertura confirmada 0/147"}
    if elemento["modulo"] in _NAO_POR_MODULO:
        if elemento["modulo"] == "catalogo":
            motivo = ("proxy de cena sem unidade: precifica-se pela "
                      "família correspondente, nunca pelo proxy")
        else:
            motivo = "metadado do modelo, não serviço de obra"
        return {**base, "categoria": CAT_NAO, "motivo": motivo,
                "prioridade": None, "termos_nucleo": [], "termos_apoio": [],
                "exclusoes": [], "unidades_aceitas": []}
    for padrao, motivo in _NAO_POR_NOME:
        if re.search(padrao, nome_n):
            return {**base, "categoria": CAT_NAO, "motivo": motivo,
                    "prioridade": None, "termos_nucleo": [],
                    "termos_apoio": [], "exclusoes": [],
                    "unidades_aceitas": []}
    if elemento["id"] in _NAO_PRECIFICAVEL and _NAO_PRECIFICAVEL[elemento["id"]]:
        return {**base, "categoria": CAT_NAO,
                "motivo": _NAO_PRECIFICAVEL[elemento["id"]],
                "prioridade": None, "termos_nucleo": [], "termos_apoio": [],
                "exclusoes": [], "unidades_aceitas": []}
    for padrao, cat, nucleo, apoio, exclusoes, prio in _REGRAS:
        if re.search(padrao, nome_n):
            un = base["unidade_elemento"]
            aceitas = sorted(UNIDADES_ACEITAS.get(un, {un} if un else set()))
            nota = ""
            if cat == CAT_RECEITA:
                nota = ("receita: coeficientes (forma/armação/concreto ou "
                        "condutor/eletroduto/dispositivo) são do RT; "
                        "candidato único só vale se a composição oficial "
                        "cobrir o conjunto declarado")
            elif cat == CAT_CONDICIONAL:
                nota = ("só mapeia depois do projeto/decisão do RT "
                        "(sondagem, concessionária, classe, dimensionamento)")
            return {**base, "categoria": cat, "motivo": nota,
                    "prioridade": prio, "termos_nucleo": nucleo,
                    "termos_apoio": apoio, "exclusoes": exclusoes,
                    "unidades_aceitas": aceitas}
    raise RecusaMapeamento(
        f"sem regra de mapeamento para {elemento['id']} ({elemento['nome']}) "
        "— declarar categoria antes de seguir, nunca adivinhar")


def fichas_todas(elementos=None):
    return [ficha(e) for e in (elementos or carregar_elementos())]


def resumo_cobertura(fichas, confirmados=None):
    confirmados = confirmados or {}
    por_cat = {}
    for f in fichas:
        por_cat[f["categoria"]] = por_cat.get(f["categoria"], 0) + 1
    mapeaveis = len(fichas) - por_cat.get(CAT_NAO, 0)
    vigentes = sum(1 for d in confirmados.values()
                   if d.get("estado") == "vigente")
    return {
        "total_elementos": len(fichas),
        "por_categoria": por_cat,
        "mapeaveis": mapeaveis,
        "nao_precificaveis": por_cat.get(CAT_NAO, 0),
        "com_ficha": len(fichas),
        "depara_confirmado_vigente": vigentes,
        "cobertura_confirmada": f"{vigentes}/{len(fichas)}",
        "cobertura_sobre_mapeaveis": f"{vigentes}/{mapeaveis}",
        "estado_real": "SINAPI real 0/11 — nenhuma base oficial importada; "
                       "preço é ausência declarada, nunca zero nem estimativa",
        "selo": SELO,
    }


def fila_confirmacao(fichas):
    """Ordem de trabalho quando a base chegar: prioridade, depois módulo."""
    fila = [f for f in fichas if f["categoria"] != CAT_NAO]
    return sorted(fila, key=lambda f: (f["prioridade"], f["modulo"], f["id"]))


# ------------------------------------------- candidatos contra uma base
LIMIAR_FORTE = 0.75   # fração do escore máximo p/ candidato forte
MARGEM_AMBIGUIDADE = 0.10


def avaliar_candidatos(f, base):
    """Pontua itens da base contra a ficha. Sugestão nunca precifica.

    base: {codigo: {descricao, unidade, preco}} — preco é ignorado aqui
    de propósito: candidato se julga por descrição+unidade, não por valor.
    """
    if f["categoria"] == CAT_NAO:
        return {"id": f["id"], "veredito": "nao_precificavel",
                "motivo": f["motivo"], "candidatos": [], "rejeitados": []}
    nucleo, apoio, excl = f["termos_nucleo"], f["termos_apoio"], f["exclusoes"]
    maximo = 2 * len(nucleo) + len(apoio)
    candidatos, rejeitados = [], []
    for cod, item in sorted(base.items()):
        desc_n, toks = _norm(item.get("descricao")), _tokens(item.get("descricao"))
        un = norm_unidade(item.get("unidade"))
        hits_excl = [t for t in excl if _norm(t) in desc_n]
        if hits_excl:
            rejeitados.append({"codigo": cod, "motivo":
                               f"exclusão presente: {', '.join(hits_excl)}"})
            continue
        if f["unidades_aceitas"] and un not in f["unidades_aceitas"]:
            rejeitados.append({"codigo": cod, "motivo":
                               f"unidade {un!r} incompatível com "
                               f"{f['unidades_aceitas']} do elemento"})
            continue
        falta = [t for t in nucleo if _norm(t) not in desc_n]
        if falta:
            rejeitados.append({"codigo": cod, "motivo":
                               f"núcleo ausente: {', '.join(falta)}"})
            continue
        pontos = 2 * len(nucleo) + sum(1 for t in apoio if _norm(t) in desc_n)
        candidatos.append({"codigo": cod, "descricao": item.get("descricao"),
                           "unidade": un, "pontos": pontos,
                           "escore": round(pontos / maximo, 4) if maximo else 0,
                           "apoio_presente": [t for t in apoio
                                              if _norm(t) in desc_n],
                           "status": "sugestão — exige confirmação do "
                                     "profissional/RT; não precifica"})
    candidatos.sort(key=lambda c: (-c["escore"], c["codigo"]))
    fortes = [c for c in candidatos if c["escore"] >= LIMIAR_FORTE]
    if not candidatos:
        veredito = "sem_candidato"
    elif len(fortes) >= 2 and (fortes[0]["escore"] - fortes[1]["escore"]
                               <= MARGEM_AMBIGUIDADE):
        veredito = "ambiguo_fila_humana"
    elif fortes:
        veredito = "candidato_forte_a_confirmar"
    else:
        veredito = "candidato_fraco_a_confirmar"
    return {"id": f["id"], "veredito": veredito, "candidatos": candidatos,
            "rejeitados": rejeitados}


# --------------------------------------------- registro de de-para
def confirmar_depara(f, codigo, base, *, mes_base, confirmado_por,
                     data_confirmacao, justificativa=""):
    """Confirma de-para. Recusa sem clamp: código fora da base, unidade
    incompatível, exclusão, núcleo ausente, ambiguidade não resolvida
    sem justificativa, ou confirmador/data ausentes."""
    if f["categoria"] == CAT_NAO:
        raise RecusaMapeamento(f"{f['id']} é não precificável ({f['motivo']})")
    if not re.match(r"^\d{4}-(0[1-9]|1[0-2])$", mes_base or ""):
        raise RecusaMapeamento(f"mês da base inválido: {mes_base!r}")
    if not (confirmado_por or "").strip():
        raise RecusaMapeamento("de-para sem quem confirmou é recusado")
    try:
        d = date.fromisoformat(data_confirmacao)
    except (TypeError, ValueError):
        raise RecusaMapeamento(f"data de confirmação inválida: "
                               f"{data_confirmacao!r}")
    if d > date.today():
        raise RecusaMapeamento("data de confirmação futura recusada")
    item = base.get(codigo)
    if item is None:
        raise RecusaMapeamento(f"código {codigo!r} não consta na base "
                               f"{mes_base} — recusado")
    av = avaliar_candidatos(f, base)
    if codigo not in [c["codigo"] for c in av["candidatos"]]:
        rej = next((r for r in av["rejeitados"] if r["codigo"] == codigo), None)
        raise RecusaMapeamento(
            f"código {codigo!r} rejeitado pela ficha: "
            f"{rej['motivo'] if rej else 'não pontuou'}")
    if av["veredito"] == "ambiguo_fila_humana" and not justificativa.strip():
        raise RecusaMapeamento(
            "candidatos fortes empatados: confirmar exige justificativa "
            "registrada do profissional (o motor não desempata)")
    registro = {
        "elemento_id": f["id"], "codigo": codigo, "mes_base": mes_base,
        "descricao_na_confirmacao": item.get("descricao"),
        "unidade_na_confirmacao": norm_unidade(item.get("unidade")),
        "confirmado_por": confirmado_por.strip(),
        "data_confirmacao": data_confirmacao,
        "justificativa": justificativa.strip(),
        "estado": "vigente", "selo": SELO,
    }
    registro["hash"] = hashlib.sha256(json.dumps(
        {k: registro[k] for k in sorted(registro)},
        ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return registro


def revalidar_depara(registro, f, base_nova, *, mes_novo):
    """Revalida de-para confirmado contra a base do mês seguinte.

    Suspende (preço bloqueado) se código sumiu, unidade mudou ou núcleo
    saiu da descrição. Só variação de preço mantém vigente e é reportada.
    """
    if registro.get("estado") != "vigente":
        return {**registro, "revalidacao": "já suspenso — aguarda reconfirmação"}
    item = base_nova.get(registro["codigo"])
    if item is None:
        return {**registro, "estado": "suspenso",
                "revalidacao": f"código ausente na base {mes_novo} — "
                               "preço bloqueado até reconfirmação"}
    un = norm_unidade(item.get("unidade"))
    if un != registro["unidade_na_confirmacao"]:
        return {**registro, "estado": "suspenso",
                "revalidacao": f"unidade mudou {registro['unidade_na_confirmacao']}"
                               f"→{un} em {mes_novo} — preço bloqueado"}
    desc_n = _norm(item.get("descricao"))
    falta = [t for t in f["termos_nucleo"] if _norm(t) not in desc_n]
    hits = [t for t in f["exclusoes"] if _norm(t) in desc_n]
    if falta or hits:
        return {**registro, "estado": "suspenso",
                "revalidacao": f"descrição mudou em {mes_novo} "
                               f"(núcleo ausente: {falta}; exclusão: {hits}) "
                               "— preço bloqueado até reconfirmação"}
    return {**registro, "mes_base": mes_novo,
            "revalidacao": f"vigente em {mes_novo}"}


def precificar(itens, deparas, base):
    """itens: [{elemento_id, quantidade}]. Só de-para vigente precifica.

    Sem de-para, suspenso ou código fora da base = ausência listada,
    fora do total. Preço vem da base fornecida, nunca da ficha.
    """
    linhas, ausencias = [], []
    for it in itens:
        dep = deparas.get(it["elemento_id"])
        if not dep or dep.get("estado") != "vigente":
            ausencias.append({"elemento_id": it["elemento_id"],
                              "motivo": "sem de-para confirmado vigente"})
            continue
        item = base.get(dep["codigo"])
        if item is None or not item.get("preco"):
            ausencias.append({"elemento_id": it["elemento_id"],
                              "motivo": f"código {dep['codigo']} sem preço "
                                        "na base fornecida"})
            continue
        q = it["quantidade"]
        if not isinstance(q, (int, float)) or isinstance(q, bool) or q <= 0:
            raise RecusaMapeamento(f"quantidade inválida: {q!r}")
        linhas.append({"elemento_id": it["elemento_id"],
                       "codigo": dep["codigo"], "quantidade": q,
                       "unidade": norm_unidade(item.get("unidade")),
                       "preco_unitario": item["preco"],
                       "total": round(q * item["preco"], 2)})
    return {"linhas": linhas,
            "subtotal_precificado": round(sum(l["total"] for l in linhas), 2),
            "ausencias_sem_preco": ausencias,
            "cobertura": f"{len(linhas)}/{len(itens)} itens precificados",
            "aviso": "total só dos itens com de-para confirmado vigente e "
                     "preço na base fornecida; ausência nunca entra como zero",
            "selo": SELO}


# Fixture SINTÉTICA de teste — códigos/preços inventados p/ provar o
# motor. Não é SINAPI, não usar em proposta nem orçamento real.
FIXTURE_TESTE_BASE = {
    "TESTE-ALV-01": {"descricao": "Alvenaria de bloco ceramico de vedacao "
                                  "com argamassa", "unidade": "m2",
                     "preco": 10.00},
    "TESTE-ALV-02": {"descricao": "Alvenaria estrutural de bloco de "
                                  "concreto", "unidade": "m2", "preco": 20.00},
    "TESTE-ALV-03": {"descricao": "Alvenaria de bloco ceramico vedacao "
                                  "argamassa", "unidade": "m3", "preco": 30.00},
    "TESTE-POR-01": {"descricao": "Porta de madeira de giro com batente "
                                  "ferragem e fechadura", "unidade": "un",
                     "preco": 40.00},
    "TESTE-POR-02": {"descricao": "Porta de vidro temperado de giro",
                     "unidade": "un", "preco": 50.00},
    "TESTE-TUB-01": {"descricao": "Tubo pvc soldavel agua fria",
                     "unidade": "m", "preco": 5.00},
    "TESTE-TUB-02": {"descricao": "Tubo pvc soldavel agua fria",
                     "unidade": "m", "preco": 6.00},
}
