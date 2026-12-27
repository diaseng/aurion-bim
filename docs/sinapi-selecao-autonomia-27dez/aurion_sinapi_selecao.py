#!/usr/bin/env python3
"""Aurion BIM — seleção SINAPI por autonomia do dono (27/12/2026, noite11b).

O dono deu total autonomia para Muse ESCOLHER os candidatos SINAPI
(19:21). Escolher não é confirmar: rótulo em tudo é
"seleção Muse por autonomia do dono 27/12/2026; selo RT vazio 0/21;
veredito profissional do RT". Estado: selecionado por Muse X/147,
confirmado RT 0/147. Software é ferramenta; veredito é do RT.

Base: ZIP oficial CAIXA/SINAPI 11/2026 já ingerido em disco
(kernel-federado-25dez-noite/sinapi/), UF MG, hash conferido — base
trocada recusa e pede reauditoria, nunca seleciona sobre base nova
sem leitura. Preço só da base oficial ingerida, com
código/descrição/unidade/UF/mês/regime/fonte. Preço NUNCA entra no
escore de escolha (nem menor, nem maior).

Critério registrado (determinístico, reproduzível):
- Regime declarado: SEM desoneração (não desonerado). Justificativa:
  golden é residencial unifamiliar em Lavras e não há declaração do
  dono/RT de enquadramento em desoneração (CPRB) da obra; não se
  presume benefício fiscal. RT pode trocar o regime — a seleção
  registra o regime em cada linha para a troca ser auditável.
- Gates duros: categoria composição direta/insumo (receita/condicional
  só na allowlist de kit/composição que cobre o conjunto, com premissa
  escrita por ficha); tipo compatível com a categoria; unidade exata
  do elemento; escore do vínculo >= 0,70; preço MG presente no regime
  declarado; escore final >= 0,70. Fora do gate = não selecionado,
  com motivo nomeado (ausência é resultado, não defeito escondido).
- Escore final = escore do vínculo (núcleo/apoio/tipo/unidade, motor
  sinapi-elementos) + 0,03 por token significativo do nome da ficha
  presente na descrição + 0,02 se composição aferida (AF_) +
  especificação mais completa (nº de tokens da descrição, teto 30,
  x0,001) + bônus de premissa declarada (residencial unifamiliar
  padrão médio, menor dimensão usual quando a ficha não declara,
  circuitos terminais, embutir) - penalidades de contradição/falso
  amigo (rede aérea/enterrada, PCD sem ficha PCD, reassentamento,
  conjunto combinado interruptor+tomada, solar/externa, etc.).
- Dimensão declarada na ficha é gate: parede 14 cm só espessura
  14 cm e bloco 14x19x39 (fixture F1: inteiro nominal 400x200 com
  junta de 10 mm = bloco 390x190, espessura 140) com premissa de
  material cerâmico furado na vertical (vedação residencial; concreto
  vazado/aparente são alternativas nomeadas p/ o RT trocar); porta
  0,90 m só 90x210; barra φ16 só aço CA-50 de 16 mm.
- Desempate determinístico, nesta ordem: maior escore final; AF mais
  recente; especificação mais completa (mais tokens); código menor.
- Canaleta de verga/contraverga (vul-verga, 4,40 m): os únicos
  candidatos da base são insumos de viga de madeira, incompatíveis
  com canaleta de alvenaria — NÃO selecionado, ausência de composição
  nomeada, receita/coeficiente é do RT. Orçamento de ensaio fecha só
  a parede; canaleta entra sem preço e o total é parcial nomeado.
- BDI ausente declarado (sem percentual inventado). Terreno golden
  10x20 dentro da lei: LC 156/2008 Anexo III (LC 377/2018) —
  200 m²/10 m só residencial popular/unifamiliar; multifamiliar/
  misto/econômico local 300 m²/12 m e hotelaria 1.000 m²/20 m
  recusam. Selo Lavras genérico, caixa da prefeitura NÃO APROVADO.
"""
from __future__ import annotations

import hashlib
import json
import re
import unicodedata
from decimal import Decimal, ROUND_HALF_UP

import aurion_sinapi_elementos as el
import aurion_sinapi_mapeamento as mapa

ROTULO = ("seleção Muse por autonomia do dono 27/12/2026; "
          "selo RT vazio 0/21; veredito profissional do RT")
UF, MES_BASE = "MG", "2026-11"
REGIME = "sem_desoneracao"
REGIME_ROTULO = "sem desoneração (não desonerado)"
REGIME_JUSTIFICATIVA = (
    "golden residencial unifamiliar em Lavras sem declaração do dono/RT "
    "de enquadramento em desoneração (CPRB); não se presume benefício "
    "fiscal — RT pode trocar o regime, registrado em cada linha")
FONTE = "SINAPI — CAIXA/IBGE (relatório mensal oficial 11/2026)"
SHA_ZIP_ESPERADO = ("a0cc876c6a202f5fa7d8ab9e0ab4aaaa0b3efe54fc74242ce"
                    "0389eacaf4969c5")
ESCORE_MIN = 0.70
CENT = Decimal("0.01")

# Receita/condicional: só seleciona onde a composição/kit oficial cobre
# o conjunto da ficha. Premissa escrita por ficha; tokens obrigatórios
# na descrição. Fora da lista, receita pede coeficientes do RT e
# condicional pede projeto/decisão do RT — não selecionar é o acerto.
ALLOWLIST_RECEITA_CONDICIONAL = {
    "jup-quadro-distribuicao": (
        ["quadro", "distribuicao", "barramento"],
        "quadro de distribuição com barramento cobre o QD (premissa: "
        "menor usual residencial); disjuntores são fichas próprias"),
    "fam64-b829bc082f": (
        ["quadro", "distribuicao", "barramento"],
        "quadro de distribuição com barramento cobre o QD da unidade "
        "(premissa: menor usual residencial); disjuntores são fichas "
        "próprias"),
    "net-reservatorio": (
        ["caixa", "reservatorio", "1000 litros"],
        "premissa declarada: reservatório superior de 1.000 L com tampa "
        "(insumo); RT dimensiona volume/material"),
    "net-hidrometro": (
        ["kit", "cavalete", "medicao"],
        "kit cavalete de medição cobre a entrada de água; padrão da "
        "concessionária é do RT"),
    "net-aquecedor-solar": (
        ["aquecedor", "solar", "kit"],
        "kit aquecedor solar compacto cobre o conjunto; dimensionamento "
        "é do RT"),
    "arq-rampa": (
        ["rampa", "acessibilidade", "concreto"],
        "composição de rampa de acessibilidade em concreto cobre o "
        "lance; geometria/corrimento são do RT"),
    "fam64-008fc9d9e6": (
        ["pergolado", "madeira"],
        "composição de instalação de pergolado de madeira cobre a cena; "
        "seção/espécie são do RT"),
    "jup-dps": (
        ["dps"],
        "composição de dispositivo DPS fornecimento+instalação; "
        "classe/risco são do RT"),
    "jup-quadro-geral": (
        ["quadro", "medicao", "1 medidor"],
        "premissa declarada: medição geral para 1 medidor (unifamiliar); "
        "padrão da concessionária é do RT"),
    "fam64-7e61ffbdbc": (
        ["abrigo", "hidrante"],
        "abrigo de hidrante com registro cobre o ponto da cena; projeto "
        "de incêndio é do RT"),
}

# Penalidades de falso amigo/contexto (token na descrição, ausente da
# ficha): rede de distribuição, acessibilidade sem ficha PCD, serviço
# de remoção/reassentamento, escala industrial/especial, etc.
PENALIDADES_GERAIS = {
    "rede aerea": 0.25, "rede enterrada": 0.25,
    "distribuicao de energia": 0.20, "pcd": 0.20,
    "reassentamento": 0.25, "recomposicao": 0.25,
    "reaproveitamento": 0.20, "remocao": 0.25,
    "arrasamento": 0.25, "inaloterapia": 0.30, "mictorio": 0.30,
    "industrial": 0.15, "solar": 0.15, "externa": 0.10,
    "concessionaria": 0.10, "telefonia": 0.15, "especial": 0.10,
    "protecao para pilares": 0.25, "balanco de 2 lugares": 0.30,
    "guarda-corpo para alvenaria estrutural": 0.25, "variador": 0.25,
    "ventilador": 0.20, "espalhamento": 0.25, "complementar": 0.10,
    "individualizada": 0.08, "reforcado": 0.02,
}
# Contradição com o nome da ficha: token da ficha -> tokens proibidos.
CONTRADICOES = [
    ("simples", {"paralelo": 0.20, "tomada": 0.20, "2 modulos": 0.10,
                 "3 modulos": 0.15}),
    ("paralelo", {"simples": 0.20, "tomada": 0.20, "2 modulos": 0.10,
                  "3 modulos": 0.15}),
    ("tomada", {"interruptor": 0.20, "rj11": 0.25, "rj45": 0.25,
                "antena": 0.25, "espelho": 0.25, "placa cega": 0.25,
                "2 modulos": 0.08}),
    ("interruptor", {"tomada": 0.20}),
    ("linear", {"redondo": 0.25, "plafon": 0.25, "spot": 0.20,
                "refletor": 0.20, "arandela": 0.20, "emergencia": 0.20}),
    ("piso", {"sobrepor": 0.20, "parede": 0.15}),
    ("arbusto", {"grama": 0.20, "forracao": 0.15}),
    ("muro", {"dreno": 0.25, "contencao": 0.20}),
    ("estribo", {"secundaria": 0.25, "isolador": 0.20}),
    ("barra", {"secundaria": 0.25, "isolador": 0.20, "tela": 0.15,
               "cortina": 0.10, "muro ala": 0.10}),
    ("pequeno", {"maior que 2": 0.15, "palmeira": 0.10}),
    ("saida", {"alerta": 0.15, "triangular": 0.10, "portas": 0.10}),
    ("teto", {"parede": 0.08}),
]
# Bônus de premissa declarada (residencial unifamiliar padrão médio).
BONUS_PREMISSA = {
    "circuitos terminais": 0.08, "padrao medio": 0.03,
    "octogonal": 0.08, "fotoluminescente": 0.04,
}
_STOP = {"de", "do", "da", "dos", "das", "em", "com", "sem", "para",
         "por", "e", "ou", "a", "o", "as", "os", "no", "na", "nos",
         "nas", "ao", "aos", "um", "uma", "tipo", "trecho", "vao",
         "cena", "proxy", "conceitual", "posicao"}


class RecusaSelecao(ValueError):
    """Recusa nomeada, sem clamp e sem escolha silenciosa."""


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s).lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _tokens_nome(nome):
    return [t for t in re.findall(r"[a-z0-9]+", _norm(nome))
            if t not in _STOP and len(t) > 2]


def _af_recencia(desc_norm):
    m = re.search(r"af_(\d{2})/(\d{4})", desc_norm)
    return (int(m.group(2)) * 12 + int(m.group(1))) if m else 0


def _gate_dimensao(ficha, desc_norm):
    """Dimensão declarada na ficha é gate duro. -> (ok, premissa)."""
    nome = _norm(ficha["nome"])
    if "parede vedacao 14" in nome:
        ok = ("espessura 14 cm" in desc_norm and "14x19x39" in desc_norm
              and "ceramicos furados na vertical" in desc_norm)
        return ok, ("premissa declarada: bloco cerâmico furado na vertical "
                    "14x19x39 cm (fixture F1 nominal 400x200 c/ junta de "
                    "10 mm, espessura 140 mm), argamassa em betoneira; "
                    "concreto vazado/aparente 14x19x39 são alternativas "
                    "p/ o RT trocar")
    if "porta" in nome and "0,90" in ficha["nome"]:
        return "90x210" in desc_norm, "dimensão da ficha: folha 90x210 cm"
    if "tomada de piso" in nome:
        return "piso" in desc_norm, "contexto da ficha: tomada de piso"
    if "piso permeavel" in nome:
        return "permeavel" in desc_norm, "contexto da ficha: piso permeável"
    if "φ16" in ficha["nome"] or "phi16" in nome:
        return ("16 mm" in desc_norm and "ca-50" in desc_norm), \
            "dimensão da ficha: aço CA-50 de 16 mm (kg)"
    return True, ""


def pontuar(ficha, cand, registro):
    """Escore final determinístico; preço nunca entra."""
    dn = _norm(cand["descricao"])
    nome_toks = set(_tokens_nome(ficha["nome"]))
    bonus_nome = 0.03 * sum(1 for t in nome_toks if t in dn)
    af = 0.02 if _af_recencia(dn) else 0.0
    espec = min(len(dn.split()), 30) * 0.001
    bonus = sum(v for k, v in BONUS_PREMISSA.items() if k in dn)
    # premissas por contexto da ficha
    if "eletroduto" in nome_toks and "teto" in nome_toks and "forro" in dn:
        bonus += 0.05
    if "eletroduto" in nome_toks and "piso" in nome_toks and "laje" in dn:
        bonus += 0.05
    if "condutores" in nome_toks and "2,5 mm" in dn:
        bonus += 0.05
    if "telhado" in nome_toks and "ceramica" in dn:
        bonus += 0.05
    if "telhado" in nome_toks and "ate 2 aguas" in dn:
        bonus += 0.03
    if "gordura" in nome_toks and "simples" in dn:
        bonus += 0.05
    if "pequeno" in nome_toks and "menor ou igual a 2" in dn:
        bonus += 0.05
    if "extintor" in nome_toks and "4 kg" in dn:
        bonus += 0.03
    if "registro" in nome_toks and "esfera" in dn and "dn 25" in dn:
        bonus += 0.05
    if "retencao" in nome_toks and "pe com crivos" in dn:
        bonus += 0.03
    if "barra" in nome_toks and "viga baldrame" in dn:
        bonus += 0.05
    if "hidrometro" in nome_toks and "entrada principal" in dn:
        bonus += 0.05
    if "retencao" in nome_toks and 'de 3/4"' in dn:
        bonus += 0.05
    if "guarda" in nome_toks and "1,10" in dn:
        bonus += 0.05
    if "rampa" in nome_toks and "calcada nova" in dn:
        bonus += 0.05
    if "dps" in nome_toks and "fornecimento e instalacao" in dn:
        bonus += 0.05
    if "eletroduto" in nome_toks and "flexivel corrugado" in dn:
        bonus += 0.04
    if "eletroduto" in nome_toks and "dn 20 mm" in dn:
        bonus += 0.03
    if "hidrometro" in nome_toks and "pvc 20 mm" in dn:
        bonus += 0.04
    if ficha["categoria"] == "insumo" and "embutir" in dn and \
            nome_toks & {"interruptor", "tomada"}:
        bonus += 0.03
    pen = sum(v for k, v in PENALIDADES_GERAIS.items()
              if k in dn and k not in _norm(ficha["nome"]))
    for tok, proibidos in CONTRADICOES:
        if tok in nome_toks:
            pen += sum(v for k, v in proibidos.items() if k in dn)
    if "aterramento" in dn and "aterramento" not in nome_toks:
        pen += 0.20
    if "emergencia" in dn and "emergencia" not in nome_toks and \
            "saida" not in nome_toks:
        pen += 0.15
    m = re.search(r"potencia[^0-9]*([0-9]+[.,][0-9]+|[0-9]+)\s*hp", dn)
    if m and float(m.group(1).replace(",", ".")) > 1.0:
        pen += 0.10
    if "trifasico" in dn:
        pen += 0.05
    score = round(cand["escore"] + bonus_nome + af + espec + bonus - pen, 4)
    return {"escore_final": score, "bonus_nome": round(bonus_nome, 4),
            "bonus_premissa": round(bonus, 4), "penalidades": round(pen, 4),
            "af_recencia": _af_recencia(dn),
            "tokens_descricao": len(dn.split())}


def selecionar_ficha(ficha, avaliacao, registros):
    """-> linha de seleção ou de não-seleção, sempre com motivo."""
    base = {"elemento_id": ficha["id"], "elemento": ficha["nome"],
            "categoria": ficha["categoria"],
            "unidade_elemento": ficha["unidade_elemento"],
            "total_candidatos_base": avaliacao.get("total_candidatos", 0),
            "rotulo": ROTULO, "confirmado_rt": False}
    if ficha["categoria"] == mapa.CAT_NAO:
        return {**base, "estado": "nao_precificavel",
                "motivo": ficha.get("motivo") or "não precificável por natureza"}
    allow = ALLOWLIST_RECEITA_CONDICIONAL.get(ficha["id"])
    if ficha["categoria"] in (mapa.CAT_RECEITA, mapa.CAT_CONDICIONAL) \
            and not allow:
        return {**base, "estado": "nao_selecionado",
                "motivo": ("receita a montar: coeficientes são do RT, "
                           "composição única não cobre o conjunto"
                           if ficha["categoria"] == mapa.CAT_RECEITA else
                           "condicional: projeto/decisão do RT primeiro "
                           "(sondagem, concessionária, classe, "
                           "dimensionamento)")}
    elegiveis = []
    for cand in avaliacao["candidatos"]:
        registro = registros[cand["chave"]]
        preco = registro["precos"][REGIME]
        if preco is None or cand["escore"] < ESCORE_MIN:
            continue
        if not cand["unidade_exata"]:
            continue
        # tipo compatível é gate, salvo allowlist (ex.: reservatório é
        # insumo real numa ficha de receita)
        if not cand["tipo_compativel"] and not allow:
            continue
        dn = _norm(cand["descricao"])
        if allow and not all(t in dn for t in allow[0]):
            continue
        ok_dim, premissa_dim = _gate_dimensao(ficha, dn)
        if not ok_dim:
            continue
        p = pontuar(ficha, cand, registro)
        if p["escore_final"] < ESCORE_MIN:
            continue
        elegiveis.append((cand, registro, preco, p, premissa_dim))
    if not elegiveis:
        return {**base, "estado": "nao_selecionado",
                "motivo": ("nenhum candidato real da base MG passa nos gates "
                           "(tipo/unidade/escore/preço no regime/"
                           "dimensão/contradição) — ausência nomeada, "
                           "receita ou código manual é do RT")}
    elegiveis.sort(key=lambda e: (-e[3]["escore_final"],
                                  -e[3]["af_recencia"],
                                  -e[3]["tokens_descricao"],
                                  int(e[0]["codigo"])))
    cand, registro, preco, p, premissa_dim = elegiveis[0]
    premissas = [x for x in (premissa_dim, allow[1] if allow else "") if x]
    return {**base, "estado": "selecionado_por_claude",
            "chave": cand["chave"], "codigo": cand["codigo"],
            "tipo": cand["tipo"], "descricao": cand["descricao"],
            "unidade": cand["unidade"], "uf": UF, "mes_base": MES_BASE,
            "regime": REGIME, "regime_rotulo": REGIME_ROTULO,
            "fonte": FONTE, "preco_unitario_rs": preco,
            "escore_vinculo": cand["escore"], **p,
            "elegiveis_apos_gates": len(elegiveis),
            "premissas": premissas,
            "justificativa": (
                "maior escore final determinístico entre os elegíveis "
                "(vínculo+nome+AF+especificação+premissa-penalidades; "
                "preço fora do escore; desempate AF recente > "
                "especificação > código menor)")}


def selecionar_todas(fichas, indice, registros):
    linhas = []
    for ficha in fichas:
        avaliacao = indice.avaliar(ficha, top=100000)
        linhas.append(selecionar_ficha(ficha, avaliacao, registros))
    return linhas


def orcamento_ensaio(linhas, quantitativo_f4):
    """Quantitativo F4 x preço da base; BDI ausente; total parcial."""
    por_id = {l["elemento_id"]: l for l in linhas}
    itens, total = [], Decimal("0")
    for item in quantitativo_f4:
        linha = por_id[item["elemento_id"]]
        qtd = Decimal(str(item["quantidade"]))
        if linha["estado"] == "selecionado_por_claude":
            preco = Decimal(linha["preco_unitario_rs"])
            subtotal = (qtd * preco).quantize(CENT, rounding=ROUND_HALF_UP)
            total += subtotal
            itens.append({**item, "codigo": linha["codigo"],
                          "descricao": linha["descricao"],
                          "preco_unitario_rs": str(preco),
                          "subtotal_rs": str(subtotal),
                          "estado": "precificado_no_ensaio"})
        else:
            itens.append({**item, "codigo": None, "descricao": None,
                          "preco_unitario_rs": None, "subtotal_rs": None,
                          "estado": "sem_preco_ausencia_nomeada",
                          "motivo": linha["motivo"]})
    return {
        "rotulo": ROTULO, "uf": UF, "mes_base": MES_BASE,
        "regime": REGIME, "regime_rotulo": REGIME_ROTULO,
        "regime_justificativa": REGIME_JUSTIFICATIVA, "fonte": FONTE,
        "bdi": None,
        "bdi_ausente_declarado": ("BDI ausente: nenhum percentual "
                                  "inventado; total é custo direto "
                                  "parcial de ensaio, sem BDI"),
        "itens": itens,
        "total_parcial_rs": str(total.quantize(CENT)),
        "total_parcial_nomeado": ("total parcial de ensaio = só itens "
                                  "precificados (parede); canaleta sem "
                                  "preço fora do total"),
        "criterio_medicao": ("não declarado: quantidade é área líquida "
                             "paginada derivada das fiadas (F4); critério "
                             "de medição da composição é do RT"),
        "selo": "selo RT vazio 0/21; selo Lavras genérico; caixa da "
                "prefeitura AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO",
    }


def validar_terreno_golden(uso="residencial_unifamiliar", frente_m=10,
                           fundo_m=20):
    area = frente_m * fundo_m
    if uso in {"multifamiliar", "misto", "economico_local"} and \
            (frente_m < 12 or area < 300):
        raise RecusaSelecao(
            f"uso {uso} recusado no lote {frente_m}x{fundo_m} m: "
            "LC 156/2008 Anexo III (LC 377/2018) pede 300 m²/12 m para "
            "multifamiliar/misto/econômico local; 200 m²/10 m é só "
            "residencial popular/unifamiliar")
    if uso == "hotelaria" and (frente_m < 20 or area < 1000):
        raise RecusaSelecao(
            "hotelaria recusada: LC 156/2008 Anexo III pede 1.000 m²/20 m")
    return {"uso": uso, "lote": f"{frente_m}x{fundo_m} m", "area_m2": area,
            "lei": "LC 156/2008 Anexo III (LC 377/2018)"}


def ingerir_base(zip_path):
    data = zip_path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    if sha != SHA_ZIP_ESPERADO:
        raise RecusaSelecao(
            f"base SINAPI divergente do hash auditado ({sha[:12]}…): "
            "reauditar antes de selecionar, nunca selecionar sobre "
            "base trocada sem leitura")
    ingerida = el.ingerir_zip_oficial(zip_path.name, data, uf=UF)
    man = ingerida["manifesto"]
    if man["uf"] != UF or man["mes"] != MES_BASE:
        raise RecusaSelecao(
            f"base UF/mês divergente: {man['uf']}/{man['mes']} "
            f"(esperado {UF}/{MES_BASE})")
    return ingerida


def resumo(linhas):
    sel = [l for l in linhas if l["estado"] == "selecionado_por_claude"]
    return {
        "total_elementos": len(linhas),
        "selecionado_por_claude": f"{len(sel)}/147",
        "confirmado_rt": "0/147",
        "rt": "0/21",
        "nao_selecionados": sum(1 for l in linhas
                                if l["estado"] == "nao_selecionado"),
        "nao_precificaveis": sum(1 for l in linhas
                                 if l["estado"] == "nao_precificavel"),
        "rotulo": ROTULO,
    }


def hash_selecao(linhas):
    canonico = json.dumps(
        [{k: l.get(k) for k in ("elemento_id", "estado", "chave",
                                "preco_unitario_rs")} for l in linhas],
        ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(canonico.encode()).hexdigest()
