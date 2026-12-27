#!/usr/bin/env python3
"""Aurion BIM — SINAPI por UF, metodologia CAIXA/IBGE e atualização mensal.

Fecha três lacunas atrás da interface congelada:

1. **Por estado (UF)**: o ingestor anterior lia só a coluna MG.
   `ingerir_zip_ufs` lê o ZIP mensal oficial em UMA passagem e extrai
   as UFs pedidas (até as 27), cada uma no formato compatível com
   `aurion_sinapi_elementos` (manifesto + registros nos dois regimes),
   mais os campos de metodologia que a planilha já traz e eram
   descartados: **localidade** (capital de coleta da UF), **encargos
   sociais horista/mensalista** por UF/regime, **origem do preço** do
   insumo (C = coletado, CR = coeficiente de representatividade) e
   **%AS** da composição (parcela do custo obtida com preços de São
   Paulo por falta de coleta na UF). Preço em branco na UF continua
   ausência na fonte, nunca zero nem preço de outra UF emprestado.
2. **Metodologia CAIXA/IBGE** codificada em `METODOLOGIA` (com grau de
   fonte) e em gates: orçamento só na UF da obra; vínculo confirmado
   numa UF não precifica outra sem revalidação do RT (preço, ausência
   e %AS mudam por UF); %AS alto e origem CR são sinalizados ao RT,
   não escondidos; BDI fora do SINAPI.
3. **Gatilhos de atualização mensal + plano da API de autoextração**:
   `estado_atualizacao` decide, a partir de mês/hash/fingerprint, se
   há gatilho (mês novo esperado, base defasada, retificação, layout
   mudou, código sumiu) e `PLANO_API_AUTOEXTRACAO` especifica a API
   local (endpoints, pipeline, idempotência, fail-closed). Nada aqui
   baixa arquivo, instala cron ou publica: download é do dono pelo
   navegador oficial (robots bloqueou direto em 25/12 e não se
   contorna), agendamento só com aprovação dele.

Sem rede, stdlib apenas, base não redistribuída (saídas levam
contagens/manifesto; preço só no orçamento de item confirmado).
"""
from __future__ import annotations

import io
import re
import zipfile
from collections import Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

import aurion_orcamento_pipeline as pipe
import aurion_sinapi_elementos as el
import sinapi_connector as conn

SELO = el.SELO
REGIMES = el.REGIMES

# 27 UFs: nome, região e localidade de coleta como consta na planilha
# de Referência (conferida na ingestão; divergência vira aviso).
UFS_INFO = {
    "AC": ("Acre", "Norte", "RIO BRANCO"),
    "AL": ("Alagoas", "Nordeste", "MACEIO"),
    "AM": ("Amazonas", "Norte", "MANAUS"),
    "AP": ("Amapá", "Norte", "MACAPA"),
    "BA": ("Bahia", "Nordeste", "SALVADOR"),
    "CE": ("Ceará", "Nordeste", "FORTALEZA"),
    "DF": ("Distrito Federal", "Centro-Oeste", "BRASILIA"),
    "ES": ("Espírito Santo", "Sudeste", "VITORIA"),
    "GO": ("Goiás", "Centro-Oeste", "GOIANIA"),
    "MA": ("Maranhão", "Nordeste", "SAO LUIS"),
    "MG": ("Minas Gerais", "Sudeste", "BELO HORIZONTE"),
    "MS": ("Mato Grosso do Sul", "Centro-Oeste", "CAMPO GRANDE"),
    "MT": ("Mato Grosso", "Centro-Oeste", "CUIABA"),
    "PA": ("Pará", "Norte", "BELEM"),
    "PB": ("Paraíba", "Nordeste", "JOAO PESSOA"),
    "PE": ("Pernambuco", "Nordeste", "RECIFE"),
    "PI": ("Piauí", "Nordeste", "TERESINA"),
    "PR": ("Paraná", "Sul", "CURITIBA"),
    "RJ": ("Rio de Janeiro", "Sudeste", "RIO DE JANEIRO"),
    "RN": ("Rio Grande do Norte", "Nordeste", "NATAL"),
    "RO": ("Rondônia", "Norte", "PORTO VELHO"),
    "RR": ("Roraima", "Norte", "BOA VISTA"),
    "RS": ("Rio Grande do Sul", "Sul", "PORTO ALEGRE"),
    "SC": ("Santa Catarina", "Sul", "FLORIANOPOLIS"),
    "SE": ("Sergipe", "Nordeste", "ARACAJU"),
    "SP": ("São Paulo", "Sudeste", "SAO PAULO"),
    "TO": ("Tocantins", "Norte", "PALMAS"),
}

METODOLOGIA = {
    "sistema": "SINAPI — Sistema Nacional de Pesquisa de Custos e "
               "Índices da Construção Civil",
    "parceria": {
        "caixa": "define e mantém os aspectos de engenharia: insumos, "
                 "composições de serviços, aferição de coeficientes "
                 "(sufixo AF_MM/AAAA na descrição), cadernos técnicos "
                 "e publicação dos relatórios mensais",
        "ibge": "coleta, apuração e cálculo: pesquisa mensal de preços "
                "de materiais/equipamentos e salários de mão de obra "
                "nas 27 UFs; preço publicado é mediano",
        "grau": "oficial (página CAIXA + metadados IBGE, lidos em "
                "25/12/2026; PESQUISA-SINAPI.md)",
    },
    "base_legal": "Decreto 7.983/2013 — referência de custos em obras "
                  "com recursos da União (alteração de 2026 localizada "
                  "no Planalto; conferir texto vigente antes de citar "
                  "em parecer)",
    "periodicidade": "mensal; relatórios 2025+ em ZIP XLSX com todas "
                     "as UFs + ZIP PDF; até 2024, por UF",
    "por_uf": {
        "localidade": "preço/custo da UF refere-se à localidade de "
                      "coleta declarada na planilha (capital); obra "
                      "em outra cidade da UF usa a referência da UF "
                      "com essa ressalva registrada",
        "preco_em_branco": "sem coleta na UF naquele mês — ausência "
                           "oficial, nunca preencher com outra UF",
        "encargos_sociais": "horista e mensalista por UF e regime, "
                            "declarados no topo de cada aba",
        "regimes": "sem desoneração (INSS patronal na folha) × com "
                   "desoneração; misturar regimes é erro de orçamento; "
                   "regime da obra é decisão do profissional",
    },
    "origem_preco_insumo": {
        "C": "coletado — preço pesquisado diretamente pelo IBGE na UF",
        "CR": "coeficiente de representatividade — derivado do insumo "
              "representante da família homogênea (coleta extensiva "
              "periódica gera os coeficientes)",
        "leitura": "a coleta direta concentra-se nos representativos; "
                   "CR não é preço inventado, é imputação metodológica "
                   "declarada — o RT vê a origem antes de confirmar",
    },
    "pct_as_composicao": "%AS = porcentagem Atribuído São Paulo: "
                         "parcela do custo da composição obtida com "
                         "preços de insumos de SP por falta de coleta "
                         "na UF. %AS alto = custo menos local; "
                         "sinalizar ao RT, nunca esconder",
    "composicao": "custo unitário = Σ coeficiente aferido × preço do "
                  "insumo na UF/regime; coeficiente muda por aferição "
                  "(AF_), preço muda todo mês",
    "bdi": "fora do SINAPI — declarado pelo profissional no orçamento",
    "api_oficial": "não localizada na página oficial (25/12/2026): a "
                   "oferta é ZIP mensal + consulta web. A API do "
                   "Aurion é local, sobre o arquivo oficial ingerido, "
                   "sem sugerir endosso da CAIXA",
    "redistribuicao": "licença de redistribuição da base não "
                      "localizada — não presumir direito de embutir/"
                      "revender a tabela; uso como referência com "
                      "atribuição CAIXA/IBGE, mês, UF e regime",
    "janela_publicacao": "relato secundário de publicação entre os "
                         "dias 9–13 do mês seguinte ao de referência; "
                         "não é compromisso oficial — gatilhos usam "
                         "tentativas espaçadas e idempotentes",
}


class RecusaUF(ValueError):
    """Recusa nomeada, sem clamp e sem escolha silenciosa."""


def validar_ufs(ufs) -> list[str]:
    if not ufs:
        raise RecusaUF("nenhuma UF pedida — declarar ao menos uma")
    saida = []
    for uf in ufs:
        try:
            u = conn.validar_uf(str(uf))
        except conn.SinapiError as e:
            raise RecusaUF(str(e))
        if u not in saida:
            saida.append(u)
    return saida


def _decimal_ou_none(v):
    try:
        d = Decimal(str(v).strip())
    except (InvalidOperation, AttributeError):
        return None
    return str(d) if d.is_finite() else None


# ------------------------------------------------ ingestão multi-UF
def ingerir_zip_ufs(nome: str, data: bytes, *, ufs,
                    fonte: str = conn.FONTE_PADRAO,
                    hoje: date | None = None) -> dict:
    """Uma passagem pelo ZIP oficial extraindo as UFs pedidas.

    Retorna {manifesto_geral, por_uf: {uf: ingerida compatível com
    aurion_sinapi_elementos + origem_preco/pct_as por registro}}.
    Mesmas recusas do ingestor de uma UF: fonte CAIXA/SINAPI, layout,
    mês, traversal, tetos, aba conhecida contradizendo o título."""
    ufs = validar_ufs(ufs)
    hoje = hoje or date.today()
    if not data or len(data) > el.MAX_BYTES:
        raise RecusaUF("arquivo vazio ou acima do teto de 120 MiB")
    fonte_n = conn._norm(fonte)
    if not ("caixa" in fonte_n and "sinapi" in fonte_n):
        raise RecusaUF(f"fonte oficial exige declarar CAIXA/SINAPI; "
                       f"recebido {fonte!r}")
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        raise RecusaUF("ZIP inválido")
    infos = [i for i in zf.infolist() if not i.is_dir()]
    if len(infos) > el.MAX_ENTRADAS or \
            sum(i.file_size for i in infos) > el.MAX_EXPANDIDO:
        raise RecusaUF("ZIP excede limites de segurança")
    for info in infos:
        if ".." in Path(info.filename).parts or \
                Path(info.filename).is_absolute():
            raise RecusaUF(f"entrada ZIP insegura recusada: "
                           f"{info.filename!r}")
    referencias = [i for i in infos
                   if i.filename.lower().endswith(".xlsx")
                   and "referencia" in conn._norm(Path(i.filename).stem)]
    if len(referencias) != 1:
        raise RecusaUF(f"esperada 1 planilha de Referência, achei "
                       f"{len(referencias)} — layout recusado")
    ref = referencias[0]
    try:
        xlsx = zipfile.ZipFile(io.BytesIO(zf.read(ref)))
    except zipfile.BadZipFile:
        raise RecusaUF("planilha de Referência inválida")
    infos_x = [i for i in xlsx.infolist() if not i.is_dir()]
    if len(infos_x) > el.MAX_ENTRADAS or \
            sum(i.file_size for i in infos_x) > el.MAX_EXPANDIDO:
        raise RecusaUF("XLSX excede limites de segurança")
    compartilhadas = el._compartilhadas(xlsx)

    # estado por UF
    registros = {uf: {} for uf in ufs}
    bloqueadas = {uf: set() for uf in ufs}
    quarentena = {uf: Counter() for uf in ufs}
    localidades, encargos, avisos = {}, {}, []
    abas_lidas, abas_ignoradas, meses = [], [], set()
    fingerprint_partes = []

    for nome_aba, caminho in el._abas_do_workbook(xlsx):
        if caminho not in xlsx.namelist():
            raise RecusaUF(f"aba {nome_aba!r} aponta para {caminho!r} "
                           "ausente — layout recusado")
        linhas = el._linhas_xlsx_stream(xlsx, caminho, compartilhadas)
        buffer = []
        for linha in linhas:
            buffer.append(linha)
            if len(buffer) >= 30:
                break
        tipo, regime_ou_motivo, _t = el._classificar_aba(buffer)
        if tipo is None:
            abas_ignoradas.append({"aba": nome_aba,
                                   "motivo": regime_ou_motivo})
            continue
        desonerado = regime_ou_motivo
        conhecida = el._ABAS_CONHECIDAS.get(nome_aba.strip().upper())
        if conhecida and conhecida != (tipo, desonerado):
            raise RecusaUF(f"aba {nome_aba!r} conhecida como {conhecida} "
                           f"mas o título diz {(tipo, desonerado)} — "
                           "layout mudou: parar")
        mes_aba = el._mes_do_titulo(buffer)
        if not mes_aba:
            raise RecusaUF(f"aba {nome_aba!r} sem mês no título")
        meses.add(mes_aba)
        regime = "com_desoneracao" if desonerado else "sem_desoneracao"
        # colunas por UF + cabeçalho (mesmo mapa p/ todas)
        col_uf, mapa_col, cab_idx = {}, None, None
        for uf in ufs:
            cab_idx, mapa_col, col_uf[uf] = el._mapa_colunas(buffer, uf)
        fingerprint_partes.append(
            f"{nome_aba}|{tipo}|{desonerado}|" +
            ",".join(conn._norm(c) for c in buffer[cab_idx]
                     if str(c).strip()))
        cabecalho = [conn._norm(c) for c in buffer[cab_idx]]
        col_origem = next((j for j, c in enumerate(cabecalho)
                           if c.startswith("origem")), None)
        # localidade + encargos do topo da aba, na coluna de cada UF
        for linha_topo in buffer[:cab_idx]:
            rotulo = conn._norm(linha_topo[4]) if len(linha_topo) > 4 \
                else ""
            rotulo3 = conn._norm(linha_topo[3]) if len(linha_topo) > 3 \
                else ""
            for uf in ufs:
                j = col_uf[uf]
                valor = str(linha_topo[j]).strip() \
                    if j < len(linha_topo) else ""
                if rotulo == "localidade" or rotulo3 == "localidade":
                    if valor:
                        localidades.setdefault(uf, valor)
                elif rotulo in ("horista", "mensalista") or \
                        rotulo3 in ("horista", "mensalista"):
                    chave = rotulo if rotulo in ("horista", "mensalista") \
                        else rotulo3
                    encargos.setdefault(uf, {}).setdefault(regime, {})[
                        chave] = _decimal_ou_none(valor)
        lidos_aba = 0

        def processar(linha):
            nonlocal lidos_aba
            def cel(campo):
                i = mapa_col.get(campo)
                return str(linha[i]).strip() \
                    if i is not None and i < len(linha) else ""
            codigo = cel("codigo")
            if re.fullmatch(r"\d+\.0", codigo):
                codigo = codigo[:-2]
            descricao, unidade = cel("descricao"), cel("unidade").upper()
            if not any((codigo, descricao, unidade)):
                return
            if not codigo or not descricao or not unidade:
                for uf in ufs:
                    quarentena[uf]["linha incompleta"] += 1
                return
            if not re.fullmatch(r"[A-Za-z0-9._\-]{1,32}", codigo):
                for uf in ufs:
                    quarentena[uf]["código fora do padrão"] += 1
                return
            ch = el.chave(tipo, codigo)
            origem = None
            if col_origem is not None and col_origem < len(linha):
                origem = str(linha[col_origem]).strip().upper() or None
            for uf in ufs:
                if ch in bloqueadas[uf]:
                    quarentena[uf]["código já em quarentena"] += 1
                    continue
                j = col_uf[uf]
                preco_bruto = linha[j] if j < len(linha) else None
                preco = pipe.parse_preco(preco_bruto)
                preco = str(preco.quantize(pipe.CENT)) if preco else None
                pct_as = None
                if tipo == "C" and j + 1 < len(cabecalho) and \
                        cabecalho[j + 1].replace(" ", "") == "%as" and \
                        j + 1 < len(linha):
                    pct_as = _decimal_ou_none(linha[j + 1])
                atual = registros[uf].get(ch)
                if atual is None:
                    registros[uf][ch] = {
                        "codigo": codigo, "tipo": tipo,
                        "descricao": descricao, "unidade": unidade,
                        "precos": {r: None for r in REGIMES},
                        "pct_as": {r: None for r in REGIMES},
                        "origem_preco": origem}
                    registros[uf][ch]["precos"][regime] = preco
                    registros[uf][ch]["pct_as"][regime] = pct_as
                    continue
                if atual["descricao"] != descricao or \
                        atual["unidade"] != unidade:
                    registros[uf].pop(ch)
                    bloqueadas[uf].add(ch)
                    quarentena[uf]["descrição/unidade divergente"] += 1
                    continue
                if atual["precos"][regime] is not None and \
                        preco is not None and \
                        atual["precos"][regime] != preco:
                    registros[uf].pop(ch)
                    bloqueadas[uf].add(ch)
                    quarentena[uf]["duplicado divergente no regime"] += 1
                    continue
                if atual["precos"][regime] is None:
                    atual["precos"][regime] = preco
                if atual["pct_as"][regime] is None:
                    atual["pct_as"][regime] = pct_as
                if atual.get("origem_preco") is None:
                    atual["origem_preco"] = origem
            lidos_aba += 1

        for linha in buffer[cab_idx + 1:]:
            processar(linha)
        for linha in linhas:
            processar(linha)
        abas_lidas.append({"aba": nome_aba, "tipo": el._TIPO_NOME[tipo],
                           "desonerado": desonerado,
                           "registros_lidos": lidos_aba})

    if len(meses) != 1:
        raise RecusaUF(f"meses divergentes entre abas: {sorted(meses)}")
    mes = meses.pop()
    conn.validar_mes(mes)
    if mes > hoje.strftime("%Y-%m"):
        raise RecusaUF(f"mês de referência futuro recusado: {mes}")
    m_nome = re.search(r"(20\d{2})[-_](0[1-9]|1[0-2])", nome or "")
    if m_nome and f"{m_nome.group(1)}-{m_nome.group(2)}" != mes:
        raise RecusaUF("mês do nome do arquivo diverge do título das abas")
    if {a["desonerado"] for a in abas_lidas} != {True, False} or \
            {a["tipo"] for a in abas_lidas} != {"insumo", "composicao"}:
        raise RecusaUF(f"abas de preço incompletas; lidas: {abas_lidas}")
    for uf in ufs:
        esperada = UFS_INFO[uf][2]
        if localidades.get(uf) and \
                conn._norm(localidades[uf]) != conn._norm(esperada):
            avisos.append(f"localidade {uf}: planilha diz "
                          f"{localidades[uf]!r}, esperado {esperada!r} "
                          "— conferir metodologia/layout")

    sha = el._sha(data)
    fingerprint = el._sha("\n".join(sorted(fingerprint_partes))
                          .encode())[:16]
    por_uf = {}
    for uf in ufs:
        if not registros[uf]:
            raise RecusaUF(f"nenhum registro válido para {uf}")
        contagens = {}
        for tipo in ("C", "I"):
            do_tipo = [r for r in registros[uf].values()
                       if r["tipo"] == tipo]
            contagens[el._TIPO_NOME[tipo]] = {
                "registros": len(do_tipo),
                **{f"com_preco_{r}": sum(1 for x in do_tipo
                                         if x["precos"][r] is not None)
                   for r in REGIMES},
                **{f"sem_preco_{r}": sum(1 for x in do_tipo
                                         if x["precos"][r] is None)
                   for r in REGIMES}}
        manifesto = {
            "arquivo": nome, "sha256": sha, "bytes": len(data),
            "fonte": fonte, "atribuicao": conn.ATRIBUICAO,
            "uf": uf, "uf_nome": UFS_INFO[uf][0],
            "regiao": UFS_INFO[uf][1],
            "localidade_coleta": localidades.get(uf),
            "encargos_sociais": encargos.get(uf, {}),
            "mes": mes, "regimes": list(REGIMES),
            "planilha_referencia": ref.filename,
            "abas_lidas": abas_lidas, "abas_ignoradas": abas_ignoradas,
            "layout_fingerprint": fingerprint,
            "registros": len(registros[uf]), "contagens": contagens,
            "quarentena_total": sum(quarentena[uf].values()),
            "quarentena_por_motivo": dict(quarentena[uf]),
            "ingerido_em": hoje.isoformat(),
            "aviso": "base oficial do dono, não redistribuída; preço em "
                     "branco/zerado na UF é ausência na fonte; regime "
                     "da obra é decisão do RT",
            "selo": SELO}
        por_uf[uf] = {"manifesto": manifesto,
                      "registros": registros[uf],
                      "quarentena_amostras": []}
    return {"manifesto_geral": {
                "arquivo": nome, "sha256": sha, "mes": mes,
                "ufs": ufs, "layout_fingerprint": fingerprint,
                "localidades": localidades, "encargos_sociais": encargos,
                "avisos": avisos, "fonte": fonte,
                "atribuicao": conn.ATRIBUICAO, "selo": SELO},
            "por_uf": por_uf}


def cobertura_por_uf(resultado: dict) -> dict:
    """Contagens por UF (sem preço): com/sem preço, origem C/CR,
    composições com %AS>0 — o retrato metodológico de cada estado."""
    saida = {}
    for uf, ing in resultado["por_uf"].items():
        regs = list(ing["registros"].values())
        insumos = [r for r in regs if r["tipo"] == "I"]
        compos = [r for r in regs if r["tipo"] == "C"]
        def _pct_as_pos(regime):
            return sum(1 for r in compos
                       if r.get("pct_as", {}).get(regime)
                       and Decimal(r["pct_as"][regime]) > 0)
        saida[uf] = {
            "nome": UFS_INFO[uf][0], "regiao": UFS_INFO[uf][1],
            "localidade_coleta": ing["manifesto"]["localidade_coleta"],
            "encargos_sociais": ing["manifesto"]["encargos_sociais"],
            "contagens": ing["manifesto"]["contagens"],
            "origem_preco_insumos": dict(Counter(
                r.get("origem_preco") or "não declarada"
                for r in insumos)),
            "composicoes_pct_as_positivo": {
                r: _pct_as_pos(r) for r in REGIMES},
            "quarentena_total": ing["manifesto"]["quarentena_total"],
        }
    return saida


def gate_uf_da_obra(uf_obra: str, ingerida: dict) -> dict:
    """Orçamento só com a base da UF da obra. UF divergente recusa —
    preço de MG não orça obra em SP, nem como estimativa silenciosa."""
    uf = validar_ufs([uf_obra])[0]
    uf_base = ingerida["manifesto"]["uf"]
    if uf != uf_base:
        raise RecusaUF(
            f"UF da obra {uf} ≠ UF da base ingerida {uf_base} — "
            "ingerir a UF da obra e revalidar vínculos com o RT")
    return {"uf_obra": uf, "uf_base": uf_base,
            "localidade_coleta": ingerida["manifesto"].get(
                "localidade_coleta"),
            "mes": ingerida["manifesto"]["mes"], "selo": SELO}


def revalidar_vinculos_outra_uf(fila, ingerida_nova: dict, *,
                                regime: str) -> dict:
    """Relatório (não grava): vínculos confirmados vigentes sobrevivem
    na nova UF? Código ausente/sem preço/%AS alto exige decisão do RT
    antes de precificar na nova UF."""
    if regime not in REGIMES:
        raise RecusaUF(f"regime inválido: {regime!r}")
    uf = ingerida_nova["manifesto"]["uf"]
    itens = []
    for eid, dep in sorted(fila.deparas_vigentes().items()):
        reg = ingerida_nova["registros"].get(dep["codigo"])
        if reg is None:
            itens.append({"elemento_id": eid, "codigo": dep["codigo"],
                          "estado": "codigo_ausente_na_uf"})
            continue
        if reg["precos"][regime] is None:
            itens.append({"elemento_id": eid, "codigo": dep["codigo"],
                          "estado": "sem_preco_na_uf_regime"})
            continue
        pct = reg.get("pct_as", {}).get(regime)
        itens.append({"elemento_id": eid, "codigo": dep["codigo"],
                      "estado": "precificavel_com_revalidacao_rt",
                      "pct_as": pct,
                      "origem_preco": reg.get("origem_preco")})
    return {"uf_nova": uf, "regime": regime, "itens": itens,
            "aviso": "troca de UF exige revalidação registrada do RT; "
                     "este relatório não confirma nem precifica",
            "selo": SELO}


# ------------------------------------------- gatilhos de atualização
def _mes_seguinte(mes: str) -> str:
    ano, m = int(mes[:4]), int(mes[5:7])
    return f"{ano + (m == 12):04d}-{m % 12 + 1:02d}"


def _diferenca_meses(de: str, ate: str) -> int:
    return (int(ate[:4]) - int(de[:4])) * 12 + int(ate[5:7]) - int(de[5:7])


def estado_atualizacao(*, mes_base: str, hoje: date,
                       sha_base: str | None = None,
                       sha_candidato: str | None = None,
                       fingerprint_base: str | None = None,
                       fingerprint_candidato: str | None = None,
                       codigos_confirmados=(),
                       codigos_nova_base=None) -> dict:
    """Gatilhos mensais determinísticos. Não baixa nada: diz o que
    disparou e o próximo ato do dono/RT."""
    conn.validar_mes(mes_base)
    mes_corrente = hoje.strftime("%Y-%m")
    atraso = _diferenca_meses(mes_base, mes_corrente)
    gatilhos = []
    # mês de referência esperado: o anterior ao corrente, a partir da
    # janela secundária de publicação (dias 9–13; tentativas 10/13/16)
    esperado = mes_corrente
    for _ in range(1):
        ano, m = int(esperado[:4]), int(esperado[5:7])
        esperado = f"{ano - (m == 1):04d}-{(m - 2) % 12 + 1:02d}"
    if mes_base < esperado and hoje.day >= 10:
        gatilhos.append({
            "gatilho": "mes_novo_esperado",
            "detalhe": f"base em {mes_base}; referência {esperado} já "
                       "deveria ter sido publicada (janela secundária "
                       "dias 9–13) — dono baixa o ZIP oficial pelo "
                       "navegador e ingere"})
    if atraso >= 2:
        gatilhos.append({
            "gatilho": "base_defasada",
            "detalhe": f"base {atraso} meses atrás do corrente — "
                       "orçamento deve declarar a defasagem ou "
                       "atualizar antes de proposta"})
    if sha_candidato and sha_base and sha_candidato != sha_base:
        gatilhos.append({
            "gatilho": "retificacao_ou_mes_novo",
            "detalhe": "hash do arquivo candidato difere do ingerido "
                       "— ingerir como nova versão ao lado da antiga "
                       "e revalidar de-paras; nunca sobrescrever"})
    if fingerprint_candidato and fingerprint_base and \
            fingerprint_candidato != fingerprint_base:
        gatilhos.append({
            "gatilho": "layout_mudou",
            "detalhe": "fingerprint de layout divergiu — PARAR, "
                       "relatório item a item, ajustar mapeamento + "
                       "teste, só então ingerir (fail-closed)"})
    if codigos_nova_base is not None:
        sumidos = [c for c in codigos_confirmados
                   if c not in codigos_nova_base]
        if sumidos:
            gatilhos.append({
                "gatilho": "codigo_confirmado_sumiu",
                "detalhe": f"{len(sumidos)} código(s) confirmado(s) "
                           "ausente(s) na nova base — suspender "
                           "de-para e bloquear preço até o RT decidir",
                "codigos": sumidos})
    return {"mes_base": mes_base, "mes_corrente": mes_corrente,
            "mes_esperado_publicado": esperado, "atraso_meses": atraso,
            "gatilhos": gatilhos,
            "proximas_tentativas": plano_tentativas(hoje),
            "selo": SELO}


def plano_tentativas(hoje: date) -> list[dict]:
    """Tentativas espaçadas dias 10/13/16 (idempotentes). Proposta —
    agendar só com aprovação do dono; nada é instalado aqui."""
    tentativas = []
    ano, mes = hoje.year, hoje.month
    for _ in range(2):
        for dia in (10, 13, 16):
            d = date(ano, mes, dia)
            if d >= hoje:
                alvo_ano, alvo_mes = (ano, mes - 1) if mes > 1 \
                    else (ano - 1, 12)
                tentativas.append({
                    "data": d.isoformat(),
                    "mes_referencia_alvo": f"{alvo_ano:04d}-{alvo_mes:02d}",
                    "ato": "dono baixa ZIP oficial no navegador → "
                           "conferir layout → ingerir UFs da obra → "
                           "revalidar fila RT"})
        ano, mes = (ano + 1, 1) if mes == 12 else (ano, mes + 1)
        if len(tentativas) >= 3:
            break
    return tentativas[:3]


# ------------------------------------------- plano API autoextração
PLANO_API_AUTOEXTRACAO = {
    "principio": "CAIXA não publica API oficial; a API é do Aurion, "
                 "local/privada, sobre o ZIP oficial ingerido. "
                 "Autoextração = pipeline determinístico idempotente, "
                 "nunca scraping da consulta web nem contorno de "
                 "robots/anti-bot",
    "pipeline": [
        "1. gatilho mensal (estado_atualizacao) ou upload do dono",
        "2. entrada: ZIP oficial baixado pelo dono no navegador "
        "(página CAIXA → Relatórios mensais) ou, só se o dono aprovar "
        "e conferir a URL, download direto https caixa.gov.br com "
        "robots respeitado, 1 requisição, UA identificável",
        "3. conferir: hash SHA-256 + fingerprint de layout vs baseline; "
        "divergiu = parar (exit 2), relatório de refação, sem ingerir",
        "4. ingerir: ingerir_zip_ufs nas UFs das obras ativas (cache "
        "versionado por mes+sha; retificação vira versão nova ao lado)",
        "5. vincular: IndiceBase avalia as 147 fichas por UF; fila RT "
        "sincroniza sem sobrescrever confirmado vigente",
        "6. revalidar: de-para cujo código sumiu/sem preço suspende e "
        "bloqueia preço; %AS/origem sinalizados",
        "7. publicar internamente: manifesto + cobertura por UF + "
        "progresso da fila; preço só via orçamento confirmado",
    ],
    "endpoints_locais": [
        {"metodo": "GET", "rota": "/v1/sinapi/status",
         "descricao": "mês/UFs ingeridas, hash, fingerprint, gatilhos"},
        {"metodo": "GET", "rota": "/v1/sinapi/ufs",
         "descricao": "27 UFs: localidade, encargos, cobertura "
                      "com/sem preço, origem C/CR, %AS (sem preço)"},
        {"metodo": "GET", "rota": "/v1/sinapi/metodologia",
         "descricao": "METODOLOGIA CAIXA/IBGE com grau de fonte"},
        {"metodo": "POST", "rota": "/v1/sinapi/ingestoes",
         "descricao": "upload do ZIP oficial pelo dono (auth, teto, "
                      "hash, idempotente por mes+sha+ufs)"},
        {"metodo": "GET", "rota": "/v1/sinapi/fila-rt?uf=MG",
         "descricao": "fila v2 importável da UF (sem preço)"},
        {"metodo": "POST", "rota": "/v1/sinapi/decisoes?uf=MG",
         "descricao": "importar decisões RT: dry-run padrão, "
                      "aplicar atômico e auditado"},
        {"metodo": "POST", "rota": "/v1/sinapi/orcamentos",
         "descricao": "modelo do projeto + UF/regime declarados → "
                      "orçamento Decimal+BDI+ABC, ausências nomeadas"},
        {"metodo": "GET", "rota": "/v1/sinapi/atualizacao",
         "descricao": "gatilhos mensais + próximas tentativas"},
    ],
    "contratos": {
        "auth": "mesma conta/workspace do backend; ingestão e decisão "
                "só owner/editor; viewer lê status/cobertura",
        "idempotencia": "mes+sha256+ufs: reingerir o mesmo arquivo é "
                        "no-op auditado; decisão repetida é ja_aplicada",
        "fail_closed": "layout mudou, mês futuro, UF divergente, "
                       "fonte não-CAIXA, preço zerado: recusa nomeada, "
                       "nada parcial gravado",
        "sem_redistribuicao": "respostas levam manifesto/contagens/"
                              "candidatos sem preço; tabela de preços "
                              "não sai pela API",
        "observabilidade": "log por etapa com hash/mês/UF/contagens, "
                           "sem preço nem dado de cliente; alerta ao "
                           "dono só em gatilho (layout/defasagem)",
        "agendamento": "cron dias 10/13/16 proposto, NÃO instalado; "
                       "ativar exige aprovação do dono (job novo)",
        "custo": "R$ 0 de licença; CPU local; sem serviço de terceiros",
    },
    "aceite": [
        "ingerir ZIP real nas 27 UFs em uma passagem com contagens "
        "conferidas contra a ingestão MG anterior",
        "reingerir mesmo ZIP = no-op; retificação = versão nova",
        "layout mutado em fixture = recusa antes de gravar",
        "fila/decisão/orçamento por UF com gate de UF da obra",
        "nenhuma resposta da API contém tabela de preços",
    ],
}
