#!/usr/bin/env python3
"""Aurion BIM — decisão do RT sobre a ingestão SINAPI nos elementos.

A sprint sinapi-elementos-27dez ingeriu a base oficial MG nos 147
elementos (103/111 mapeáveis com candidato, cobertura confirmada
0/147) e exportou `fila-rt.csv` com colunas `decisao_rt` /
`justificativa_rt` em branco — mas nada importava a decisão de volta.
Exportar sem importar é beco: o RT preencheria a planilha e o produto
continuaria em 0/147. Este módulo fecha o circuito, atrás da interface
congelada, sem tocar UI:

1. `exportar_fila_decisao_csv` — fila v2 P1->P4, sem preço, com as
   colunas de decisão completas e vocabulário fechado no cabeçalho:
   decisao_rt ∈ {confirmar, recusar, ausencia, receita},
   chave_escolhida (tipo:codigo), confirmado_por, regime ∈
   {sem_desoneracao, com_desoneracao}, override ∈ {sim, nao},
   justificativa_rt, data_decisao (AAAA-MM-DD). Linha em branco =
   ainda não decidido, nunca confirmação implícita do top-1.
2. `importar_decisoes_csv` — dry-run por padrão (aplicar=False):
   valida TODAS as linhas preenchidas contra a base ingerida (laudo
   de `validar_vinculo`: unidade/exclusão gates duros, núcleo/tipo só
   com override justificado, preço no regime declarado, ambíguo/
   receita/condicional exigem justificativa) e devolve laudo por
   linha. Com aplicar=True é atômico: qualquer erro -> nada é
   gravado. Idempotente: reimportar a mesma decisão já vigente
   reporta `ja_aplicada` e não duplica auditoria. Decisão divergente
   sobre elemento já confirmado recusa (troca de vínculo é ato novo,
   não sobrescrita silenciosa de planilha). `recusar`/`ausencia`
   gravam recusa auditada com quem+motivo; `receita` registra a
   decisão de montar receita própria (coeficientes do RT) sem
   precificar nada — ausência continua declarada até a receita
   existir. Nenhuma decisão é inventada aqui: quem confirma é o
   profissional nomeado na linha; selo RT segue vazio 0/21 até ele
   assinar as disciplinas.
3. `filtrar_por_especificacao` — os 77 ambíguos empatam porque a
   ficha não declara diâmetro/dimensão/material. O RT declara os
   tokens da especificação do projeto (ex.: "25mm") e o motor estreita
   os candidatos que contêm TODOS os tokens, sem preço no critério e
   sem auto-confirmar: sobrar 1 não confirma, sobrar 0 é ausência
   nomeada da especificação na base.
4. `quantidades_do_modelo` + `orcar_projeto` — elementos do projeto
   (guid + elemento_id + quantidade/unidade, formato do backend de
   conta/projeto) viram itens validados contra as fichas e orçamento
   Decimal+BDI+ABC no regime declarado. Instância sem quantidade só
   conta 1 se a ficha é `un` (contar instância é fato do modelo);
   m/m2/m3/kg sem quantidade é ausência nomeada, nunca estimativa.
   Guid duplicado e elemento desconhecido recusam (erro de modelo).
5. `progresso_fila` — cobertura por prioridade/categoria p/ o RT
   trabalhar P1->P4 e o dono ver quanto falta, sem inflar: confirmado
   é só confirmado vigente; candidato não conta.

Regras duras: interface congelada; preço nunca decide vínculo nem
entra em filtro/exportação; base oficial não redistribuída; Asaas
desligado; sem rede; stdlib apenas. Módulos vendorizados byte a byte
da sinapi-elementos-27dez (elementos/pipeline/mapeamento/conector).
"""
from __future__ import annotations

import csv
import io
import json
from collections import Counter
from datetime import date

import aurion_orcamento_pipeline as pipe
import aurion_sinapi_elementos as el
import aurion_sinapi_mapeamento as mapa

SELO = el.SELO
DECISOES = ("confirmar", "recusar", "ausencia", "receita")
REGIMES = el.REGIMES
MAX_LINHAS = 5000
MAX_BYTES_CSV = 2 * 1024 * 1024


class RecusaDecisao(ValueError):
    """Recusa nomeada, sem clamp e sem escolha silenciosa."""


# ------------------------------------------------------------ fila v2
COLUNAS_DECISAO = ["decisao_rt", "chave_escolhida", "confirmado_por",
                   "regime", "override", "justificativa_rt",
                   "data_decisao"]


def exportar_fila_decisao_csv(avaliacoes, fichas) -> str:
    """Fila v2: mesma fila sem preço da sprint anterior + colunas de
    decisão completas. Vocabulário fechado vai em `acao_rt` p/ o RT
    não precisar adivinhar o formato que o importador aceita."""
    por_id = {f["id"]: f for f in fichas}
    linhas = [a for a in avaliacoes if a["veredito"] != "nao_precificavel"]
    linhas.sort(key=lambda a: (a["prioridade"], a["id"]))
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["prioridade", "elemento_id", "elemento", "categoria",
                "unidade", "veredito", "confianca_top",
                "total_candidatos", "top1_chave", "top1_descricao",
                "top1_unidade", "top1_tem_preco_mg",
                "eixos_de_escolha", "acao_rt"] + COLUNAS_DECISAO)
    for a in linhas:
        top1 = a["candidatos"][0] if a["candidatos"] else {}
        w.writerow([
            f"P{a['prioridade']}", a["id"], por_id[a["id"]]["nome"],
            a["categoria"], a["unidade_elemento"], a["veredito"],
            a["confianca_top"] or "", a["total_candidatos"],
            top1.get("chave", ""), top1.get("descricao", ""),
            top1.get("unidade", ""),
            ("sim" if any(top1.get("tem_preco_mg", {}).values())
             else "não") if top1 else "",
            ", ".join(a["eixos_de_escolha"]),
            a["acao_rt"] + " | decisao_rt: confirmar|recusar|ausencia|"
            "receita; chave_escolhida: tipo:codigo; regime: "
            "sem_desoneracao|com_desoneracao; override: sim|nao; "
            "data_decisao: AAAA-MM-DD"] + [""] * len(COLUNAS_DECISAO))
    return buf.getvalue()


# ------------------------------------------------- especificação (eixos)
def filtrar_por_especificacao(ficha, indice: el.IndiceBase, tokens, *,
                              top: int = 10) -> dict:
    """Estreita candidatos pelos tokens de especificação declarados
    pelo RT/projeto. Preço fora do critério; resultado nunca confirma
    sozinho — é insumo p/ a decisão registrada na fila."""
    if ficha["categoria"] == mapa.CAT_NAO:
        raise RecusaDecisao(
            f"{ficha['id']} é não precificável ({ficha['motivo']})")
    toks = [mapa._norm(t) for t in (tokens or []) if str(t).strip()]
    if not toks:
        raise RecusaDecisao(
            "especificação vazia recusada — declarar ao menos um token "
            "(diâmetro, dimensão, material) do projeto")
    av = indice.avaliar(ficha, top=10 ** 9)
    filtrados = [c for c in av["candidatos"]
                 if all(t in indice.desc_n[c["chave"]] for t in toks)]
    return {
        "elemento_id": ficha["id"], "tokens": toks,
        "total_candidatos": av["total_candidatos"],
        "apos_especificacao": len(filtrados),
        "candidatos": filtrados[:top],
        "veredito": ("sem_candidato_para_especificacao" if not filtrados
                     else "unico_apos_especificacao" if len(filtrados) == 1
                     else "ainda_ambiguo"),
        "aviso": "filtro por especificação não confirma vínculo nem usa "
                 "preço; confirmação é decisão registrada do RT",
        "selo": SELO,
    }


# ------------------------------------------------------- importar decisão
def _ler_csv(texto: str):
    if not isinstance(texto, str) or not texto.strip():
        raise RecusaDecisao("CSV de decisões vazio recusado")
    if len(texto.encode("utf-8")) > MAX_BYTES_CSV:
        raise RecusaDecisao("CSV de decisões acima do teto recusado")
    # Excel BR pode gravar BOM; delimitador da fila é ';'
    texto = texto.lstrip("\ufeff")
    primeira = texto.splitlines()[0]
    delim = ";" if ";" in primeira else ","
    leitor = csv.DictReader(io.StringIO(texto), delimiter=delim)
    campos = [c.strip() for c in (leitor.fieldnames or [])]
    for obrig in ("elemento_id", "decisao_rt"):
        if obrig not in campos:
            raise RecusaDecisao(
                f"CSV sem coluna obrigatória {obrig!r} — usar a fila v2 "
                "exportada (cabeçalho não se inventa)")
    linhas = []
    for i, bruta in enumerate(leitor, start=2):
        if i - 1 > MAX_LINHAS:
            raise RecusaDecisao("CSV acima do teto de linhas recusado")
        linha = {(k or "").strip(): (v or "").strip()
                 for k, v in bruta.items() if k}
        linha["_linha_csv"] = i
        linhas.append(linha)
    return linhas


def _vocab(v: str) -> str:
    """Vocabulário fechado tolerante a acento/espaço do Excel:
    'sem desoneração' e 'sem_desoneracao' são o mesmo regime."""
    return mapa._norm(v).replace(" ", "_")


def _validar_linha(linha, fichas_por_id, ingerida, indice, fila):
    """-> (decisão normalizada, erro|None). Não grava nada."""
    eid = linha.get("elemento_id", "")
    decisao = _vocab(linha.get("decisao_rt", ""))
    base = {"linha_csv": linha["_linha_csv"], "elemento_id": eid,
            "decisao": decisao}
    ficha = fichas_por_id.get(eid)
    if ficha is None:
        return base, f"elemento desconhecido: {eid!r}"
    if ficha["categoria"] == mapa.CAT_NAO:
        return base, (f"{eid} é não precificável ({ficha['motivo']}) — "
                      "fora da fila de decisão")
    if decisao not in DECISOES:
        return base, (f"decisao_rt inválida {decisao!r} — vocabulário: "
                      + "|".join(DECISOES))
    quem = linha.get("confirmado_por", "").strip()
    just = linha.get("justificativa_rt", "").strip()
    if not quem:
        return base, "decisão sem confirmado_por recusada (quem decide)"
    data_txt = linha.get("data_decisao", "").strip() or \
        date.today().isoformat()
    try:
        d = date.fromisoformat(data_txt)
    except ValueError:
        return base, f"data_decisao inválida: {data_txt!r} (AAAA-MM-DD)"
    if d > date.today():
        return base, "data_decisao futura recusada"
    base.update({"confirmado_por": quem, "justificativa": just,
                 "data_decisao": data_txt, "ficha": ficha})

    na_fila = fila.db.execute(
        "SELECT estado FROM fila WHERE elemento_id=?", (eid,)).fetchone()
    if na_fila is None:
        return base, (f"{eid} fora da fila sincronizada — sincronizar "
                      "a base antes de importar decisões")
    vigente = fila.deparas_vigentes().get(eid)
    if decisao in ("recusar", "ausencia", "receita"):
        if not just:
            return base, (f"decisão {decisao} exige justificativa_rt "
                          "(motivo registrado)")
        if vigente:
            return base, (f"{eid} já tem vínculo confirmado vigente "
                          f"({vigente['codigo']}) — {decisao} sobre "
                          "confirmado recusa; troca é ato novo auditado")
        return base, None

    # confirmar
    chave = linha.get("chave_escolhida", "").strip()
    if not chave or ":" not in chave:
        return base, ("confirmar exige chave_escolhida tipo:codigo "
                      "(ex.: composicao:104658) — top-1 nunca é "
                      "confirmado por omissão")
    regime = _vocab(linha.get("regime", ""))
    if regime not in REGIMES:
        return base, ("confirmar exige regime declarado da obra: "
                      "sem_desoneracao|com_desoneracao")
    override_txt = _vocab(linha.get("override", "") or "nao")
    if override_txt not in ("sim", "nao"):
        return base, "override inválido — sim|nao"
    override = override_txt == "sim"
    if vigente:
        if vigente["codigo"] == chave and \
                vigente.get("regime_confirmado") == regime:
            base["ja_aplicada"] = True
            return base, None
        return base, (f"{eid} já confirmado vigente com "
                      f"{vigente['codigo']} — decisão divergente "
                      f"({chave}) recusada; troca é ato novo auditado, "
                      "não sobrescrita de planilha")
    try:
        laudo = el.validar_vinculo(ficha, chave, ingerida, indice)
    except el.RecusaElementos as e:
        return base, str(e)
    if not laudo["tem_preco_mg"][regime]:
        return base, (f"{chave} sem preço {laudo['uf']} no regime "
                      f"{regime} — ausência na fonte não confirma")
    precisa_override = bool(laudo["nucleo_ausente"]) or \
        not laudo["tipo_compativel"]
    if precisa_override and not override:
        return base, (f"vínculo {chave} fora do candidato esperado "
                      f"(núcleo ausente: {laudo['nucleo_ausente']}; tipo "
                      f"compatível: {laudo['tipo_compativel']}) — exige "
                      "override=sim com justificativa")
    if override and not just:
        return base, "override exige justificativa_rt registrada"
    if ficha["categoria"] in (mapa.CAT_RECEITA, mapa.CAT_CONDICIONAL) \
            and not just:
        return base, (f"{eid} é {ficha['categoria']}: confirmar exige "
                      "justificativa do profissional/RT")
    if indice is not None and not override and not just:
        av = indice.avaliar(ficha)
        if av["veredito"] == "ambiguo_fila_humana":
            return base, ("candidatos empatados: confirmar exige "
                          "justificativa_rt (especificação escolhida); "
                          "motor não desempata, nem pelo preço")
    base.update({"chave": chave, "regime": regime, "override": override,
                 "laudo": {k: laudo[k] for k in
                           ("descricao", "unidade", "nucleo_ausente",
                            "tipo_compativel", "tem_preco_mg")}})
    return base, None


def importar_decisoes_csv(texto, fichas, ingerida, fila: el.FilaElementos,
                          indice: el.IndiceBase | None = None, *,
                          aplicar: bool = False) -> dict:
    """Dry-run por padrão. aplicar=True só grava se TODAS as linhas
    preenchidas validarem (atômico). Linha com decisao_rt em branco é
    'ainda não decidido' e é ignorada com contagem, nunca confirmada."""
    fichas_por_id = {f["id"]: f for f in fichas}
    linhas = _ler_csv(texto)
    preenchidas = [l for l in linhas if l.get("decisao_rt", "").strip()]
    em_branco = len(linhas) - len(preenchidas)
    vistos, decisoes, erros = Counter(), [], []
    for linha in preenchidas:
        vistos[linha.get("elemento_id", "")] += 1
    for linha in preenchidas:
        dec, erro = _validar_linha(linha, fichas_por_id, ingerida,
                                   indice, fila)
        if vistos[dec["elemento_id"]] > 1:
            erro = (f"elemento repetido no CSV ({dec['elemento_id']}) — "
                    "uma decisão por elemento por importação")
        if erro:
            erros.append({"linha_csv": dec["linha_csv"],
                          "elemento_id": dec["elemento_id"],
                          "decisao": dec["decisao"], "erro": erro})
        else:
            decisoes.append(dec)
    resultado = {
        "modo": "aplicar" if aplicar else "dry_run",
        "linhas_csv": len(linhas), "em_branco_ignoradas": em_branco,
        "decisoes_validas": len(decisoes), "erros": erros,
        "aplicadas": 0, "ja_aplicadas": 0,
        "cobertura_antes": fila.cobertura(fichas),
        "selo": SELO,
    }
    if erros:
        resultado["aviso"] = ("nada gravado: importação é atômica — "
                              "corrigir as linhas com erro e reimportar")
        resultado["cobertura_depois"] = resultado["cobertura_antes"]
        return resultado
    if not aplicar:
        resultado["laudo"] = [
            {k: v for k, v in d.items() if k != "ficha"}
            for d in decisoes]
        resultado["aviso"] = ("dry-run: nada gravado; aplicar=True grava "
                              "todas de uma vez")
        resultado["cobertura_depois"] = resultado["cobertura_antes"]
        return resultado
    for dec in decisoes:
        if dec.get("ja_aplicada"):
            resultado["ja_aplicadas"] += 1
            continue
        if dec["decisao"] == "confirmar":
            fila.confirmar_vinculo(
                dec["ficha"], dec["chave"], ingerida,
                desonerado=(dec["regime"] == "com_desoneracao"),
                confirmado_por=dec["confirmado_por"],
                justificativa=dec["justificativa"],
                override=dec["override"], indice=indice,
                data_confirmacao=dec["data_decisao"])
        elif dec["decisao"] == "receita":
            # Receita própria: decisão registrada e auditada, estado
            # próprio, preço continua ausência até coeficientes do RT.
            fila.db.execute(
                "UPDATE fila SET estado='receita_rt',confirmado_por=?,"
                "justificativa=? WHERE elemento_id=?",
                (dec["confirmado_por"], dec["justificativa"],
                 dec["elemento_id"]))
            fila._auditar("decisao_receita_rt", {
                "elemento_id": dec["elemento_id"],
                "por": dec["confirmado_por"],
                "motivo": dec["justificativa"]})
            fila.db.commit()
        else:  # recusar / ausencia
            fila.recusar(dec["elemento_id"],
                         recusado_por=dec["confirmado_por"],
                         motivo=f"[{dec['decisao']}] {dec['justificativa']}")
        resultado["aplicadas"] += 1
    resultado["cobertura_depois"] = fila.cobertura(fichas)
    resultado["auditoria_integra"] = fila.verificar_auditoria()
    return resultado


# ------------------------------------------- quantidades do modelo
def quantidades_do_modelo(elementos_modelo, fichas_por_id) -> dict:
    """Elementos do projeto -> itens validados p/ orçar.

    elemento: {guid, elemento_id, quantidade?, unidade?}. Sem
    quantidade: conta 1 só se a ficha é `un`; nas outras grandezas é
    ausência nomeada (comprimento/área não se inventa)."""
    if not isinstance(elementos_modelo, list) or not elementos_modelo:
        raise RecusaDecisao("modelo sem elementos recusado")
    if len(elementos_modelo) > 5000:
        raise RecusaDecisao("modelo acima do teto de 5.000 elementos")
    guids, itens, ausencias = set(), [], []
    for e in elementos_modelo:
        if not isinstance(e, dict):
            raise RecusaDecisao(f"elemento do modelo inválido: {e!r}")
        guid = str(e.get("guid") or "").strip()
        if not guid:
            raise RecusaDecisao("elemento do modelo sem guid recusado")
        if guid in guids:
            raise RecusaDecisao(f"guid duplicado no modelo: {guid}")
        guids.add(guid)
        eid = e.get("elemento_id") or e.get("tipo")
        ficha = fichas_por_id.get(eid)
        if ficha is None:
            raise RecusaDecisao(
                f"elemento desconhecido no modelo: {eid!r} (guid "
                f"{guid}) — recusado, não vira ausência silenciosa")
        if e.get("quantidade") is None:
            if ficha["unidade_elemento"] == "un" and \
                    ficha["categoria"] != mapa.CAT_NAO:
                itens.append({"elemento_id": eid, "quantidade": 1,
                              "unidade": "un"})
            else:
                ausencias.append({
                    "elemento_id": eid, "guid": guid,
                    "motivo": "sem quantidade no modelo e unidade "
                              f"{ficha['unidade_elemento']} não se conta "
                              "por instância — ausência nomeada"})
            continue
        itens.append({"elemento_id": eid,
                      "quantidade": e["quantidade"],
                      "unidade": e.get("unidade")})
    validados = el.validar_itens(itens, fichas_por_id) if itens else \
        {"itens": [], "ausencias_nao_precificaveis": [], "avisos": []}
    return {"itens": validados["itens"],
            "ausencias": ausencias +
            validados["ausencias_nao_precificaveis"],
            "avisos": validados["avisos"],
            "elementos_modelo": len(elementos_modelo)}


def orcar_projeto(elementos_modelo, fichas, fila, ingerida, *,
                  desonerado: bool, bdi: dict,
                  uso: str = "demonstracao") -> dict:
    """Projeto -> orçamento no regime declarado pelo profissional.
    Só vínculo confirmado vigente precifica; resto é ausência."""
    fichas_por_id = {f["id"]: f for f in fichas}
    q = quantidades_do_modelo(elementos_modelo, fichas_por_id)
    base = el.materializar(ingerida, desonerado=desonerado)
    orc = pipe.orcar(q["itens"], fila, base, bdi=bdi, uso=uso)
    orc["ausencias_do_modelo"] = q["ausencias"]
    orc["avisos_quantidade"] = q["avisos"]
    orc["regime_declarado"] = ("com_desoneracao" if desonerado
                               else "sem_desoneracao")
    return orc


# ------------------------------------------------------------ progresso
def progresso_fila(fichas, fila) -> dict:
    """Cobertura por prioridade/categoria. Confirmado = vigente;
    candidato/recusado/receita não contam como cobertura."""
    estados = {r["elemento_id"]: r["estado"] for r in
               fila.db.execute("SELECT elemento_id,estado FROM fila")}
    def _grupo(chave):
        grupos = {}
        for f in fichas:
            if f["categoria"] == mapa.CAT_NAO:
                continue
            g = str(f.get(chave))
            grupos.setdefault(g, Counter())
            grupos[g]["mapeaveis"] += 1
            grupos[g][estados.get(f["id"], "sem_estado")] += 1
        return {g: dict(c) for g, c in sorted(grupos.items())}
    cobertura = fila.cobertura(fichas)
    return {"cobertura": cobertura,
            "por_prioridade": _grupo("prioridade"),
            "por_categoria": _grupo("categoria"),
            "leitura": "trabalhar P1->P4; cobertura só sobe com decisão "
                       "confirmar importada e vigente",
            "selo": SELO}
