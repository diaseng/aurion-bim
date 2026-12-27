"""Aurion Netuno OA hidrossanitário: ambiente -> pontos -> rede -> prancha.

Fluxo OA (padrão Jupiter OA, aurion_jupiter_oa.py da frente-a):
arquitetura (ambientes) -> pontos AF/AQ/esgoto por kit reutilizável de
aparelhos -> trechos/rede (ramal por ambiente + sub-ramal por ponto)
-> dimensionamento por premissa declarada, fail-closed
-> quantitativo reconciliado (peças + m de tubo por sistema/DN)
-> isométrico/prancha SVG -> clash nomeado com estrutura/elétrica
-> candidato SINAPI (seleção Muse registrada, sem preço inventado).

Regras da casa:
- Software é ferramenta; veredito é do profissional habilitado (RT).
  Selo RT vazio, estado anteprojeto RT 0/21 em toda saída.
- Nenhuma tabela normativa paga transcrita: pesos, coeficiente k,
  C de Hazen-Williams, UHC por aparelho, capacidade DN x UHC,
  declividade, pressões, velocidade máxima e IDF são PREMISSA
  DECLARADA de entrada, com fonte e data. Sem a premissa, recusa
  nomeada (fail-closed), nunca valor inventado, nunca clamp.
  UHC/DN dimensionado aqui é "premissa declarada — confirmação RT
  pendente", jamais veredito normativo.
- Número sem fonte/data não entra: premissa sem fonte/data recusa;
  ausência (ex.: IDF local) é declarada, não preenchida.
- Lavras dentro da lei: lote validado contra o mínimo do uso
  (LC 156/2008, Anexo III, redação LC 377/2018 — fonte registrada
  na memória do projeto; certidão do lote segue pendente do RT).
- SINAPI: critério de seleção Muse registrado por item; código só
  se declarado com fonte/data-base; preço nunca neste módulo
  (preço só da base oficial ingerida, no pipeline SINAPI).
- Determinístico: sem relógio, sem aleatoriedade; mesma entrada,
  mesma saída. Somente stdlib. Nenhuma UI/interface tocada.
"""
from __future__ import annotations

import math
import uuid
from dataclasses import asdict, dataclass, field
from xml.sax.saxutils import escape

__all__ = [
    "Recusa", "selo", "Ambiente", "Ponto", "KITS_APARELHOS",
    "gerar_pontos", "lancar_rede", "dimensionar_rede",
    "dimensionar_pluvial", "quantitativo_reconciliado",
    "isometrico_prancha_svg", "clash_trechos",
    "registrar_candidatos_sinapi", "validar_lote_lavras",
    "executar_fluxo_oa", "premissas_ensaio_kitnets", "demo_kitnets",
]

SELO = {
    "ferramenta": "Aurion BIM — Netuno OA hidrossanitário",
    "estado": "anteprojeto — RT 0/21",
    "rt": "",
    "veredito": "profissional habilitado (RT)",
    "aviso": ("Ferramenta de cálculo rastreável. Veredito, assinatura e "
              "responsabilidade técnica são do profissional habilitado (RT)."),
}

SISTEMAS = ("AF", "AQ", "esgoto")
CORES = {"AF": "#1f6fb2", "AQ": "#c0392b", "esgoto": "#555555",
         "pluvial": "#2e8b57"}


def selo() -> dict:
    return dict(SELO)


def _guid(prefixo: str, *partes) -> str:
    chave = prefixo + "|" + "|".join(str(p) for p in partes)
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "aurion-netuno-oa:" + chave))


class Recusa(Exception):
    """Recusa nomeada, sem clamp: código, motivo e o que destrava."""

    def __init__(self, codigo: str, motivo: str, destrave: str):
        super().__init__(f"{codigo}: {motivo} | destrave: {destrave}")
        self.codigo = codigo
        self.motivo = motivo
        self.destrave = destrave

    def como_dict(self) -> dict:
        return {"recusa": self.codigo, "motivo": self.motivo,
                "destrave": self.destrave, "selo": selo()}


def _positivo(valor, nome: str) -> float:
    v = float(valor)
    if not math.isfinite(v) or v <= 0:
        raise Recusa("ENTRADA_INVALIDA",
                     f"{nome} deve ser > 0 (recebido: {valor!r}); sem clamp",
                     f"informar {nome} positivo e rastreável")
    return v


# ----------------------------------------------------------------------------
# 1) Ambiente -> pontos AF/AQ/esgoto por kit reutilizável de aparelhos
# ----------------------------------------------------------------------------
@dataclass
class Ambiente:
    id: str
    unidade: str
    nome: str
    tipo: str  # chave do kit: banho | cozinha | area_servico | ...
    origem_xyz_m: tuple = (0.0, 0.0, 0.0)  # canto do ambiente na unidade


# Kit reutilizável: aparelho -> sistemas atendidos e posição esquemática
# (dx, dy, z em m, premissa de lançamento de anteprojeto — não executivo).
# Mesmo kit reaplicado em toda unidade/ambiente do tipo.
KITS_APARELHOS = {
    "banho": [
        {"aparelho": "chuveiro", "sistemas": ("AF", "AQ", "esgoto"),
         "posicao_m": (1.0, 1.0, 2.1)},
        {"aparelho": "lavatorio", "sistemas": ("AF", "esgoto"),
         "posicao_m": (1.8, 1.0, 0.6)},
        {"aparelho": "bacia", "sistemas": ("AF", "esgoto"),
         "posicao_m": (2.6, 1.0, 0.4)},
    ],
    "cozinha": [
        {"aparelho": "pia_cozinha", "sistemas": ("AF", "AQ", "esgoto"),
         "posicao_m": (4.5, 3.0, 0.9)},
    ],
    "area_servico": [
        {"aparelho": "tanque", "sistemas": ("AF", "esgoto"),
         "posicao_m": (5.5, 3.0, 0.9)},
    ],
}


@dataclass
class Ponto:
    id: str
    ambiente_id: str
    unidade: str
    aparelho: str
    sistema: str  # AF | AQ | esgoto
    xyz_m: tuple
    trecho_id: str | None = None


def gerar_pontos(ambientes, kits=None):
    """Arquitetura -> pontos. Kit desconhecido = recusa (não inventa
    aparelho); ambiente sem kit declarado não gera ponto silencioso."""
    kits = KITS_APARELHOS if kits is None else kits
    pontos, aparelhos = [], []
    for amb in ambientes:
        if amb.tipo not in kits:
            raise Recusa(
                "KIT_DESCONHECIDO",
                f"ambiente {amb.id!r} tipo {amb.tipo!r} sem kit de aparelhos",
                "declarar kit reutilizável para o tipo (aparelhos x sistemas)")
        ox, oy, oz = (float(v) for v in amb.origem_xyz_m)
        for item in kits[amb.tipo]:
            dx, dy, z = (float(v) for v in item["posicao_m"])
            aparelhos.append({
                "id": f"{amb.id}-{item['aparelho']}",
                "ambiente_id": amb.id, "unidade": amb.unidade,
                "aparelho": item["aparelho"],
                "sistemas": list(item["sistemas"]),
                "xyz_m": [ox + dx, oy + dy, oz + z],
            })
            for sistema in item["sistemas"]:
                if sistema not in SISTEMAS:
                    raise Recusa("SISTEMA_DESCONHECIDO",
                                 f"sistema {sistema!r} no kit {amb.tipo!r}",
                                 "sistemas AF, AQ ou esgoto")
                pontos.append(Ponto(
                    id=f"{amb.id}-{item['aparelho']}-{sistema}",
                    ambiente_id=amb.id, unidade=amb.unidade,
                    aparelho=item["aparelho"], sistema=sistema,
                    xyz_m=(ox + dx, oy + dy, oz + z)))
    if not pontos:
        raise Recusa("SEM_PONTOS", "nenhum ponto gerado dos ambientes",
                     "ambientes com kit de aparelhos declarado")
    return pontos, aparelhos


# ----------------------------------------------------------------------------
# 2) Pontos -> trechos/rede (ramal por ambiente/sistema + sub-ramal/ponto)
# ----------------------------------------------------------------------------
# Nós de origem por unidade/sistema (shaft/barrilete esquemático) e cota
# do nó de ramal: premissa de lançamento declarada, não executivo.
_ORIGEM = {"AF": (0.0, 0.0, 3.0), "AQ": (0.0, 0.0, 2.8),
           "esgoto": (0.0, 0.0, 0.1)}
_COTA_RAMAL = {"AF": 2.6, "AQ": 2.6, "esgoto": 0.15}

# Peças por trecho: regra de lançamento declarada (contagem, não norma).
_PECAS_RAMAL = {"AF": (("te", 1), ("registro", 1)),
                "AQ": (("te", 1), ("registro", 1)),
                "esgoto": (("juncao", 1), ("inspecao", 1))}
_PECAS_SUBRAMAL = {"AF": (("joelho_90", 2), ("te", 1), ("registro", 1)),
                   "AQ": (("joelho_90", 2), ("te", 1), ("registro", 1)),
                   "esgoto": (("joelho_90", 2), ("juncao", 1))}


def _manhattan(a, b) -> float:
    return sum(abs(float(a[i]) - float(b[i])) for i in range(3))


def lancar_rede(ambientes, pontos):
    """Rede em árvore por unidade/sistema: origem (shaft) -> ramal do
    ambiente -> sub-ramal de cada ponto. Esgoto escoa ponto -> ramal ->
    coletor (de/para no sentido do fluxo). Comprimento Manhattan =
    caminho esquemático declarado do tubo."""
    amb_por_id = {a.id: a for a in ambientes}
    trechos, nos = [], {}

    def no(no_id, xyz):
        nos.setdefault(no_id, [float(v) for v in xyz])
        return no_id

    grupos = {}
    for p in pontos:
        grupos.setdefault((p.unidade, p.ambiente_id, p.sistema), []).append(p)
    for (unidade, ambiente_id, sistema), pts in sorted(grupos.items()):
        amb = amb_por_id[ambiente_id]
        ox, oy, oz = (float(v) for v in amb.origem_xyz_m)
        ex, ey, ez = _ORIGEM[sistema]
        origem = no(f"{unidade}-origem-{sistema}", (ox + ex, oy + ey, oz + ez))
        # nó de ramal sobre o primeiro aparelho do grupo (esquemático)
        px, py, _ = pts[0].xyz_m
        ramal_no = no(f"{ambiente_id}-ramal-{sistema}",
                      (px, py, oz + _COTA_RAMAL[sistema]))
        ramal_id = f"{ambiente_id}-{sistema}-ramal"
        de, para = ((ramal_no, origem) if sistema == "esgoto"
                    else (origem, ramal_no))
        comprimento = _manhattan(nos[de], nos[para])
        if comprimento <= 0:
            raise Recusa("TRECHO_SEM_COMPRIMENTO",
                         f"ramal {ramal_id} com comprimento zero",
                         "coordenadas distintas origem/ramal")
        trechos.append({
            "id": ramal_id, "guid": _guid("trecho", ramal_id),
            "unidade": unidade, "ambiente_id": ambiente_id,
            "sistema": sistema, "tipo_trecho": "ramal",
            "de": de, "para": para, "comprimento_m": comprimento,
            "pontos_jusante": [p.id for p in pts],
            "aparelhos_jusante": sorted({p.aparelho for p in pts}),
            "pecas": [{"tipo": t, "quantidade": q}
                      for t, q in _PECAS_RAMAL[sistema]],
        })
        for p in pts:
            ponto_no = no(p.id, p.xyz_m)
            sub_id = f"{p.id}-subramal"
            de, para = ((ponto_no, ramal_no) if sistema == "esgoto"
                        else (ramal_no, ponto_no))
            comprimento = _manhattan(nos[de], nos[para])
            if comprimento <= 0:
                raise Recusa("TRECHO_SEM_COMPRIMENTO",
                             f"sub-ramal {sub_id} com comprimento zero",
                             "ponto fora do nó de ramal")
            p.trecho_id = sub_id
            trechos.append({
                "id": sub_id, "guid": _guid("trecho", sub_id),
                "unidade": unidade, "ambiente_id": ambiente_id,
                "sistema": sistema, "tipo_trecho": "subramal",
                "de": de, "para": para, "comprimento_m": comprimento,
                "pontos_jusante": [p.id], "aparelhos_jusante": [p.aparelho],
                "pecas": [{"tipo": t, "quantidade": q}
                          for t, q in _PECAS_SUBRAMAL[sistema]],
            })
    return trechos, nos


# ----------------------------------------------------------------------------
# 3) Dimensionamento por premissa declarada, fail-closed
# ----------------------------------------------------------------------------
def _exigir_premissas(premissas, chaves, codigo, destrave):
    if not isinstance(premissas, dict):
        raise Recusa(codigo, "premissas ausentes (não é um mapa de entradas)",
                     destrave)
    faltam = [c for c in chaves if premissas.get(c) is None]
    if faltam:
        raise Recusa(codigo, "premissa declarada ausente: " + ", ".join(faltam),
                     destrave)
    if not premissas.get("fonte") or not premissas.get("data"):
        raise Recusa("PREMISSA_SEM_FONTE_DATA",
                     "número de premissa sem fonte/data não entra",
                     "declarar fonte e data das premissas (ou ausência nomeada)")


def _hazen_williams(vazao_l_s, dn_mm, comprimento_m, coeficiente_c):
    """hf = 10,643·L·Q^1,85/(C^1,85·D^4,87) SI; v = Q/A. Método público;
    C e DN são premissa declarada."""
    q = vazao_l_s / 1000.0
    d = dn_mm / 1000.0
    hf = (10.643 * comprimento_m * q ** 1.85
          / (coeficiente_c ** 1.85 * d ** 4.87)) if q > 0 else 0.0
    velocidade = q / (math.pi * d ** 2 / 4) if q > 0 else 0.0
    return hf, velocidade


def dimensionar_rede(trechos, nos, premissas):
    """AF/AQ: Q = k·√(Σ pesos jusante); menor DN candidato declarado
    que atende velocidade máxima e pressão residual mínima declaradas
    (origem -> ramal -> ponto, hf com comprimento equivalente das
    peças). Esgoto: Σ UHC jusante contra tabela DN x UHC declarada.
    Sem candidato que atenda = recusa, sem clamp e sem DN inventado."""
    _exigir_premissas(
        premissas,
        ["pesos_por_aparelho", "coeficiente_pesos", "coeficiente_C",
         "pressao_origem_mca", "pressao_residual_min_mca",
         "velocidade_max_m_s", "diametros_candidatos_mm",
         "comprimento_equivalente_peca_m",
         "uhc_por_aparelho", "tabela_capacidade_esgoto", "declividade_pct"],
        "NETUNO_OA_SEM_PREMISSAS",
        "declarar pesos/k/C/pressões/velocidade/DN candidatos e "
        "UHC/tabela/declividade — premissa do RT, sem tabela paga transcrita")
    k = _positivo(premissas["coeficiente_pesos"], "coeficiente_pesos")
    c_hw = _positivo(premissas["coeficiente_C"], "coeficiente_C")
    p_origem = float(premissas["pressao_origem_mca"])
    p_min = float(premissas["pressao_residual_min_mca"])
    v_max = _positivo(premissas["velocidade_max_m_s"], "velocidade_max_m_s")
    comp_eq_peca = float(premissas["comprimento_equivalente_peca_m"])
    if comp_eq_peca < 0:
        raise Recusa("ENTRADA_INVALIDA", "comprimento equivalente negativo",
                     "comprimento equivalente >= 0 declarado")
    declividade = _positivo(premissas["declividade_pct"], "declividade_pct")

    def aparelhos_do_trecho(trecho):
        # um aparelho por ponto jusante (kit sem repetição no ambiente);
        # lista completa quando o lançamento a declarar
        return trecho.get("aparelhos_por_ponto_jusante") \
            or trecho["aparelhos_jusante"]

    def valor_tabela(tabela, aparelho, rotulo, codigo):
        if aparelho not in tabela:
            raise Recusa(codigo,
                         f"{rotulo} do aparelho {aparelho!r} não declarado",
                         f"RT declara {rotulo} por aparelho (premissa, "
                         "sem tabela normativa paga transcrita)")
        return float(tabela[aparelho])

    # ordem: ramais antes dos sub-ramais (pressão propaga origem->ponto)
    ordenados = sorted(trechos,
                       key=lambda t: (0 if t["tipo_trecho"] == "ramal" else 1,
                                      t["id"]))
    pressao_no = {}
    dimensionados = {}
    for trecho in ordenados:
        sistema = trecho["sistema"]
        aparelhos = aparelhos_do_trecho(trecho)
        n_pecas = sum(p["quantidade"] for p in trecho["pecas"])
        comp_total = trecho["comprimento_m"] + n_pecas * comp_eq_peca
        base = {**trecho, "comprimento_equivalente_pecas_m":
                n_pecas * comp_eq_peca}
        if sistema in ("AF", "AQ"):
            pesos = sum(valor_tabela(premissas["pesos_por_aparelho"], ap,
                                     "peso", "PESO_SEM_PREMISSA_RT")
                        for ap in aparelhos)
            vazao = k * math.sqrt(pesos)
            candidatos = premissas["diametros_candidatos_mm"].get(sistema)
            if not candidatos:
                raise Recusa("DN_SEM_CANDIDATOS_DECLARADOS",
                             f"sistema {sistema} sem DN candidatos declarados",
                             "RT declara a lista de DN candidatos do sistema")
            p_entrada = pressao_no.get(trecho["de"], p_origem)
            desnivel = nos[trecho["de"]][2] - nos[trecho["para"]][2]
            escolha = None
            for dn in sorted(float(d) for d in candidatos):
                hf, velocidade = _hazen_williams(vazao, dn, comp_total, c_hw)
                residual = p_entrada + desnivel - hf
                if velocidade <= v_max and residual >= p_min:
                    escolha = (dn, hf, velocidade, residual)
                    break
            if escolha is None:
                raise Recusa(
                    "DN_SEM_CANDIDATO_QUE_ATENDA",
                    f"trecho {trecho['id']}: nenhum DN declarado atende "
                    f"v<={v_max} m/s e pressão residual >={p_min} mca "
                    f"(Q={vazao:.3f} L/s); sem clamp",
                    "DN candidatos maiores ou pressão de origem revista (RT)")
            dn, hf, velocidade, residual = escolha
            pressao_no[trecho["para"]] = residual
            dimensionados[trecho["id"]] = {
                **base, "dn_mm": dn, "soma_pesos": pesos,
                "vazao_l_s": vazao, "velocidade_m_s": velocidade,
                "hf_mca": hf, "pressao_entrada_mca": p_entrada,
                "pressao_residual_mca": residual,
                "criterio": ("menor DN declarado com v e pressão residual "
                             "dentro dos limites declarados"),
                "estado_dimensionamento":
                    "premissa declarada — confirmação RT pendente",
            }
        else:  # esgoto por UHC, tabela declarada
            uhc = sum(valor_tabela(premissas["uhc_por_aparelho"], ap,
                                   "UHC", "ESGOTO_SEM_UHC_RT")
                      for ap in aparelhos)
            tabela = premissas["tabela_capacidade_esgoto"]
            if not tabela:
                raise Recusa("ESGOTO_SEM_TABELA_UHC_RT",
                             "tabela DN x UHC máxima vazia",
                             "RT declara UHC/DN (premissa; tabela normativa "
                             "paga não é transcrita)")
            opcoes = []
            for linha in tabela:
                for chave in ("dn_mm", "uhc_max", "declividade_min_pct"):
                    if linha.get(chave) is None:
                        raise Recusa("ESGOTO_TABELA_INVALIDA",
                                     f"linha sem {chave}",
                                     "linhas DN/UHC máxima/declividade mínima")
                if (float(linha["uhc_max"]) >= uhc
                        and declividade >= float(linha["declividade_min_pct"])):
                    opcoes.append(float(linha["dn_mm"]))
            if not opcoes:
                raise Recusa("ESGOTO_SEM_DN_NA_TABELA",
                             f"trecho {trecho['id']}: {uhc} UHC / "
                             f"declividade {declividade}% sem DN na tabela "
                             "declarada; sem clamp",
                             "tabela maior ou declividade revista pelo RT")
            dimensionados[trecho["id"]] = {
                **base, "dn_mm": min(opcoes), "uhc_total": uhc,
                "declividade_pct": declividade,
                "vazao_l_s": None, "pressao_residual_mca": None,
                "criterio": ("menor DN da tabela declarada com UHC máxima "
                             "e declividade mínima atendidas"),
                "estado_dimensionamento":
                    "premissa declarada (UHC/DN) — confirmação RT pendente",
            }
    return [dimensionados[t["id"]] for t in trechos]


def dimensionar_pluvial(premissas):
    """Pluvial só com IDF local declarada (fonte/data) + tabela de
    capacidade DN declarada. Sem IDF: recusa nomeada — a ausência é o
    resultado, não um número inventado."""
    _exigir_premissas(premissas, [], "PLUVIAL_SEM_PREMISSAS",
                      "premissas pluviais com fonte/data declaradas")
    if not premissas.get("idf"):
        raise Recusa("PLUVIAL_SEM_IDF_LOCAL",
                     "IDF local ausente: pluvial não dimensionado",
                     "equação IDF local (K,a,b,c,T,duração,fonte) do RT")
    idf = premissas["idf"]
    for chave in ("K", "a", "b", "c", "periodo_retorno_anos",
                  "duracao_min", "fonte"):
        if idf.get(chave) is None:
            raise Recusa("PLUVIAL_SEM_IDF_LOCAL",
                         f"IDF sem {chave}",
                         "IDF completa com fonte local citada")
    intensidade = (float(idf["K"])
                   * float(idf["periodo_retorno_anos"]) ** float(idf["a"])
                   / (float(idf["duracao_min"]) + float(idf["b"]))
                   ** float(idf["c"]))
    _exigir_premissas(premissas, ["area_contribuicao_m2"],
                      "PLUVIAL_SEM_GEOMETRIA",
                      "área de contribuição declarada")
    area = _positivo(premissas["area_contribuicao_m2"],
                     "area_contribuicao_m2")
    vazao_l_s = intensidade * area / 3600.0
    tabela = premissas.get("tabela_capacidade_pluvial")
    if not tabela:
        raise Recusa("PLUVIAL_SEM_TABELA_CAPACIDADE_RT",
                     "sem tabela DN x vazão máxima declarada",
                     "RT declara capacidade por DN (premissa)")
    opcoes = [float(l["dn_mm"]) for l in tabela
              if float(l["vazao_max_l_s"]) >= vazao_l_s]
    if not opcoes:
        raise Recusa("PLUVIAL_SEM_DN_NA_TABELA",
                     f"Q={vazao_l_s:.3f} L/s sem DN na tabela declarada",
                     "tabela maior declarada pelo RT")
    return {"selo": selo(), "premissas": premissas,
            "intensidade_mm_h": intensidade, "vazao_l_s": vazao_l_s,
            "dn_mm": min(opcoes),
            "estado_dimensionamento":
                "premissa declarada (IDF local) — confirmação RT pendente"}


# ----------------------------------------------------------------------------
# 4) Quantitativo reconciliado: peças + m de tubo por sistema/DN
# ----------------------------------------------------------------------------
def quantitativo_reconciliado(pontos, trechos_dimensionados, aparelhos):
    """Reconciliação dura: sub-ramais == pontos; soma dos m por
    sistema/DN == soma dos trechos; peças == soma das peças dos
    trechos. Divergência = recusa, nunca ajuste silencioso."""
    subramais = [t for t in trechos_dimensionados
                 if t["tipo_trecho"] == "subramal"]
    if len(subramais) != len(pontos):
        raise Recusa("NAO_RECONCILIA",
                     f"{len(subramais)} sub-ramais != {len(pontos)} pontos",
                     "um sub-ramal lançado por ponto")
    sem_trecho = [p.id for p in pontos if not p.trecho_id]
    if sem_trecho:
        raise Recusa("PONTO_SEM_TRECHO", ",".join(sem_trecho),
                     "lançar a rede antes do quantitativo")
    tubos, pecas = {}, {}
    for t in trechos_dimensionados:
        chave = f"{t['sistema']}/DN{t['dn_mm']:.0f}"
        tubos[chave] = tubos.get(chave, 0.0) + t["comprimento_m"]
        for peca in t["pecas"]:
            chave_p = f"{t['sistema']}/{peca['tipo']}"
            pecas[chave_p] = pecas.get(chave_p, 0) + int(peca["quantidade"])
    total_tubos = sum(tubos.values())
    soma_trechos = sum(t["comprimento_m"] for t in trechos_dimensionados)
    if abs(total_tubos - soma_trechos) > 1e-9:
        raise Recusa("NAO_RECONCILIA",
                     f"tubo por DN {total_tubos} != trechos {soma_trechos}",
                     "quantitativo derivado dos trechos dimensionados")
    por_sistema = {}
    for p in pontos:
        por_sistema[p.sistema] = por_sistema.get(p.sistema, 0) + 1
    return {
        "selo": selo(),
        "aparelhos": len(aparelhos),
        "pontos_total": len(pontos),
        "pontos_por_sistema": {s: por_sistema[s] for s in sorted(por_sistema)},
        "trechos": len(trechos_dimensionados),
        "ramais": len(trechos_dimensionados) - len(subramais),
        "subramais": len(subramais),
        "tubos_m_por_sistema_dn": {k: round(tubos[k], 3)
                                   for k in sorted(tubos)},
        "tubos_m_total": round(total_tubos, 3),
        "pecas_unidades": {k: pecas[k] for k in sorted(pecas)},
        "pecas_total": sum(pecas.values()),
        "reconciliado": True,
        "prova_numero_um_por_vez": (
            f"{len(pontos)} pontos AF/AQ/esgoto de {len(aparelhos)} "
            f"aparelhos -> {len(trechos_dimensionados)} trechos -> "
            f"{round(total_tubos, 1)} m de tubo e {sum(pecas.values())} "
            "peças, reconciliado ponto a ponto"),
    }


# ----------------------------------------------------------------------------
# 5) Isométrico / prancha SVG (dados, determinístico)
# ----------------------------------------------------------------------------
def isometrico_prancha_svg(nos, trechos_dimensionados, quantitativo,
                           titulo="Netuno OA — isométrico AF/AQ/esgoto "
                                  "(anteprojeto)"):
    cos30, sin30, escala = math.cos(math.radians(30)), 0.5, 13.0
    projetados = {}
    for no_id, (x, y, z) in nos.items():
        projetados[no_id] = ((x - y) * cos30 * escala,
                             (x + y) * sin30 * escala - z * escala)
    min_x = min(v[0] for v in projetados.values())
    min_y = min(v[1] for v in projetados.values())
    max_x = max(v[0] for v in projetados.values())
    max_y = max(v[1] for v in projetados.values())
    margem, painel = 36.0, 300.0
    largura = (max_x - min_x) + 2 * margem + painel
    altura = max((max_y - min_y) + 2 * margem + 40, 420.0)

    def proj(no_id):
        x, y = projetados[no_id]
        return x - min_x + margem, y - min_y + margem + 24

    partes = [f'<svg xmlns="http://www.w3.org/2000/svg" '
              f'width="{largura:.0f}" height="{altura:.0f}" '
              f'viewBox="0 0 {largura:.0f} {altura:.0f}">',
              '<rect width="100%" height="100%" fill="white"/>',
              f'<text x="{margem}" y="26" font-family="monospace" '
              f'font-size="15">{escape(titulo)}</text>']
    for t in trechos_dimensionados:
        x1, y1 = proj(t["de"])
        x2, y2 = proj(t["para"])
        partes.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{CORES.get(t["sistema"], "#000")}" stroke-width="1.6"/>')
    for no_id in sorted(nos):
        x, y = proj(no_id)
        partes.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="2.2" fill="#222"/>')
    tx = largura - painel + 16
    linhas = ["QUANTITATIVO RECONCILIADO",
              f"pontos: {quantitativo['pontos_total']} "
              f"{quantitativo['pontos_por_sistema']}",
              f"trechos: {quantitativo['trechos']} "
              f"(ramais {quantitativo['ramais']} + "
              f"sub-ramais {quantitativo['subramais']})",
              f"tubo total: {quantitativo['tubos_m_total']} m",
              f"peças total: {quantitativo['pecas_total']}", "",
              "TUBO m POR SISTEMA/DN"]
    linhas += [f"  {k}: {v} m" for k, v in
               quantitativo["tubos_m_por_sistema_dn"].items()]
    linhas += ["", "PEÇAS (un)"]
    linhas += [f"  {k}: {v}" for k, v in
               quantitativo["pecas_unidades"].items()]
    linhas += ["", "AF azul · AQ vermelho · esgoto cinza",
               "SELO: ferramenta Aurion; RT: (vazio)",
               "Estado: anteprojeto RT 0/21",
               "Veredito: profissional habilitado (RT)",
               "UHC/DN/IDF: premissa declarada,",
               "confirmação RT pendente"]
    for i, linha in enumerate(linhas):
        partes.append(f'<text x="{tx:.0f}" y="{margem + 18 * i:.0f}" '
                      f'font-family="monospace" font-size="12">'
                      f'{escape(linha)}</text>')
    partes.append("</svg>")
    return "\n".join(partes)


# ----------------------------------------------------------------------------
# 6) Clash nomeado com estrutura / elétrica (segmento x obstáculo 3D)
# ----------------------------------------------------------------------------
def _distancia_ponto_segmento(p, a, b) -> float:
    ab = [b[i] - a[i] for i in range(3)]
    ap = [p[i] - a[i] for i in range(3)]
    denom = sum(v * v for v in ab)
    t = 0.0 if denom == 0 else max(0.0, min(1.0,
                                   sum(ap[i] * ab[i] for i in range(3)) / denom))
    proj = [a[i] + t * ab[i] for i in range(3)]
    return math.sqrt(sum((p[i] - proj[i]) ** 2 for i in range(3)))


def clash_trechos(nos, trechos_dimensionados, obstaculos):
    """Obstáculo declarado {id, disciplina: estrutura|eletrica, xyz_m,
    raio_m}. Trecho dentro do raio do obstáculo + raio do tubo =
    clash nomeado; nada é movido sozinho. Obstáculo sem disciplina
    conhecida = recusa."""
    clashes = []
    for ob in obstaculos or []:
        if ob.get("disciplina") not in ("estrutura", "eletrica"):
            raise Recusa("CLASH_DISCIPLINA_DESCONHECIDA",
                         f"obstáculo {ob.get('id')!r} disciplina "
                         f"{ob.get('disciplina')!r}",
                         "disciplina estrutura ou eletrica declarada")
        raio_ob = _positivo(ob["raio_m"], "raio_m do obstáculo")
        centro = [float(v) for v in ob["xyz_m"]]
        for t in trechos_dimensionados:
            distancia = _distancia_ponto_segmento(
                centro, nos[t["de"]], nos[t["para"]])
            raio_tubo = t["dn_mm"] / 2000.0
            if distancia < raio_ob + raio_tubo:
                clashes.append({
                    "trecho": t["id"], "sistema": t["sistema"],
                    "obstaculo": ob["id"], "disciplina": ob["disciplina"],
                    "distancia_m": round(distancia, 4),
                    "folga_exigida_m": round(raio_ob + raio_tubo, 4),
                    "acao": "clash nomeado — resolver com RT das disciplinas; "
                            "trecho não foi movido",
                })
    clashes.sort(key=lambda c: (c["disciplina"], c["obstaculo"], c["trecho"]))
    return {"selo": selo(), "clashes": clashes, "total": len(clashes),
            "por_disciplina": {
                d: sum(1 for c in clashes if c["disciplina"] == d)
                for d in ("estrutura", "eletrica")}}


# ----------------------------------------------------------------------------
# 7) SINAPI candidato — seleção Muse registrada, sem preço inventado
# ----------------------------------------------------------------------------
_CRITERIO_SINAPI = {
    "AF": "tubo PVC soldável água fria DN{dn} (composição AF_ preferida)",
    "AQ": "tubo água quente DN{dn} material compatível declarado pelo RT",
    "esgoto": "tubo PVC esgoto DN{dn} (composição AF_ preferida)",
}


def registrar_candidatos_sinapi(quantitativo, candidatos_declarados=None):
    """Uma ficha por item do quantitativo. Critério de busca/seleção
    Muse registrado; código/descrição só se declarados com fonte e
    data-base; preço é recusado neste módulo (preço só da base
    oficial ingerida, no pipeline SINAPI) — nunca inventado aqui.
    Sem candidato declarado: ausência nomeada, item sem preço."""
    candidatos_declarados = candidatos_declarados or {}
    fichas = []
    itens = [(f"tubo {k}", v, "m") for k, v in
             quantitativo["tubos_m_por_sistema_dn"].items()]
    itens += [(f"peça {k}", v, "un") for k, v in
              quantitativo["pecas_unidades"].items()]
    for item, quantidade, unidade in itens:
        declarado = candidatos_declarados.get(item)
        if declarado is not None:
            if any("preco" in chave for chave in declarado):
                raise Recusa(
                    "SINAPI_PRECO_FORA_DO_MODULO",
                    f"item {item!r} com preço declarado fora da base oficial",
                    "preço só da base SINAPI oficial ingerida (pipeline), "
                    "com código/UF/mês/regime/fonte")
            for chave in ("codigo", "descricao", "fonte", "data_base"):
                if not declarado.get(chave):
                    raise Recusa("SINAPI_CANDIDATO_SEM_FONTE",
                                 f"candidato de {item!r} sem {chave}",
                                 "candidato com código, descrição, fonte e "
                                 "data-base declarados")
        sistema_dn = item.split(" ", 1)[1]
        if item.startswith("tubo "):
            sistema, dn = sistema_dn.split("/DN")
            criterio = _CRITERIO_SINAPI[sistema].format(dn=dn)
        else:
            criterio = f"conexão/peça {sistema_dn} compatível com o DN do trecho"
        fichas.append({
            "item": item, "quantidade": quantidade, "unidade": unidade,
            "criterio_selecao_muse": criterio,
            "candidato": declarado,
            "preco_unitario_rs": None,
            "estado": ("candidato declarado registrado — sem preço; "
                       "confirmação RT pendente" if declarado else
                       "sem candidato declarado — ausência nomeada, sem preço"),
            "rotulo": ("seleção Muse registrada; selo RT vazio 0/21; "
                       "veredito profissional do RT"),
        })
    return {"selo": selo(), "fichas": fichas,
            "itens": len(fichas),
            "com_candidato_declarado":
                sum(1 for f in fichas if f["candidato"]),
            "com_preco": 0,
            "nota": "preço nunca inventado; orçamento só no pipeline SINAPI "
                    "sobre a base oficial ingerida"}


# ----------------------------------------------------------------------------
# 8) Lavras dentro da lei (lote x uso)
# ----------------------------------------------------------------------------
_MINIMOS_LAVRAS = {  # (área mínima m², frente mínima m) por uso
    "residencial_popular_unifamiliar": (200.0, 10.0),
    "multifamiliar": (300.0, 12.0),
    "misto": (300.0, 12.0),
    "economico_local": (300.0, 12.0),
    "hotelaria": (1000.0, 20.0),
}
FONTE_LAVRAS = ("LC 156/2008 Anexo III (redação LC 377/2018), registrada "
                "na memória do projeto em 22/12/2026; certidão do lote "
                "e zoneamento conferidos pelo RT antes de compromisso")


def validar_lote_lavras(frente_m, profundidade_m, uso):
    """Ideia dimensionada dentro do zoneamento: uso fora da tabela ou
    lote abaixo do mínimo do uso = recusa nomeada, sem adaptar a lei."""
    if uso not in _MINIMOS_LAVRAS:
        raise Recusa("LAVRAS_USO_DESCONHECIDO", f"uso {uso!r}",
                     "uso declarado entre: " + ", ".join(sorted(_MINIMOS_LAVRAS)))
    frente = _positivo(frente_m, "frente_m")
    profundidade = _positivo(profundidade_m, "profundidade_m")
    area = frente * profundidade
    area_min, frente_min = _MINIMOS_LAVRAS[uso]
    if area < area_min or frente < frente_min:
        raise Recusa(
            "LAVRAS_LOTE_ABAIXO_DO_MINIMO",
            f"lote {frente}x{profundidade} m ({area:.0f} m²) abaixo do "
            f"mínimo do uso {uso}: {area_min:.0f} m² / frente {frente_min:.0f} m",
            "remembrar lotes ou rever o uso dentro do zoneamento (RT)")
    return {"selo": selo(), "frente_m": frente,
            "profundidade_m": profundidade, "area_m2": area, "uso": uso,
            "minimo_uso": {"area_m2": area_min, "frente_m": frente_min},
            "estado": "dentro do mínimo do uso pela premissa registrada; "
                      "certidão pendente",
            "fonte": FONTE_LAVRAS}


# ----------------------------------------------------------------------------
# Fluxo completo + ensaio kitnets 12x25 (premissa declarada de teste)
# ----------------------------------------------------------------------------
def executar_fluxo_oa(ambientes, premissas, obstaculos=None, lote=None,
                      candidatos_sinapi=None):
    """ambiente -> pontos -> rede -> dimensionamento -> quantitativo
    -> isométrico/prancha -> clash -> SINAPI candidato. Pluvial sem
    IDF entra como ausência declarada, não derruba o fluxo nem inventa
    número."""
    pontos, aparelhos = gerar_pontos(ambientes)
    trechos, nos = lancar_rede(ambientes, pontos)
    dimensionados = dimensionar_rede(trechos, nos, premissas)
    quantitativo = quantitativo_reconciliado(pontos, dimensionados, aparelhos)
    try:
        pluvial = dimensionar_pluvial(premissas.get("pluvial") or
                                      {"fonte": premissas.get("fonte"),
                                       "data": premissas.get("data")})
    except Recusa as recusa:
        pluvial = {"estado": "ausência declarada — pluvial não dimensionado",
                   **recusa.como_dict()}
    return {
        "selo": selo(),
        "ambientes": [asdict(a) for a in ambientes],
        "aparelhos": aparelhos,
        "pontos": [asdict(p) for p in pontos],
        "nos": nos,
        "trechos": dimensionados,
        "quantitativo": quantitativo,
        "pluvial": pluvial,
        "isometrico_prancha_svg": isometrico_prancha_svg(
            nos, dimensionados, quantitativo),
        "clash": clash_trechos(nos, dimensionados, obstaculos),
        "sinapi_candidatos": registrar_candidatos_sinapi(
            quantitativo, candidatos_sinapi),
        "lote_lavras": (validar_lote_lavras(**lote) if lote else
                        {"estado": "ausência declarada — lote não informado"}),
        "premissas": premissas,
        "ausencias_declaradas": [
            "UHC/DN, pesos e IDF: premissa declarada, confirmação RT pendente",
            "tabela normativa paga não transcrita (NBR 5626/8160/10844 citadas)",
            "preço SINAPI ausente neste módulo (base oficial no pipeline)",
            "certidão/zoneamento do lote e veredito: RT",
        ],
    }


def premissas_ensaio_kitnets():
    """Premissas DECLARADAS de ensaio (mesmos valores de teste da
    frente-a), fonte/data registradas. Não são tabela normativa:
    RT confirma ou troca cada número antes de qualquer executivo."""
    return {
        "fonte": ("ensaio kitnets 12x25 frente-a 27/12/2026 — premissas "
                  "declaradas de teste, não normativas; RT pendente"),
        "data": "2026-12-27",
        "pesos_por_aparelho": {"chuveiro": 0.4, "lavatorio": 0.3,
                               "bacia": 0.3, "pia_cozinha": 0.7,
                               "tanque": 0.7},
        "coeficiente_pesos": 0.30,
        "coeficiente_C": 140,
        "pressao_origem_mca": 8.0,
        "pressao_residual_min_mca": 1.0,
        "velocidade_max_m_s": 3.0,
        "diametros_candidatos_mm": {"AF": [20, 25, 32],
                                    "AQ": [15, 22, 28]},
        "comprimento_equivalente_peca_m": 1.2,
        "uhc_por_aparelho": {"chuveiro": 2, "lavatorio": 1, "bacia": 4,
                             "pia_cozinha": 2, "tanque": 2},
        "tabela_capacidade_esgoto": [
            {"dn_mm": 40, "uhc_max": 3, "declividade_min_pct": 2.0},
            {"dn_mm": 50, "uhc_max": 6, "declividade_min_pct": 2.0},
            {"dn_mm": 75, "uhc_max": 12, "declividade_min_pct": 1.0},
            {"dn_mm": 100, "uhc_max": 30, "declividade_min_pct": 1.0},
        ],
        "declividade_pct": 2.0,
        # sem IDF local: pluvial fica ausência declarada no ensaio
        "pluvial": None,
    }


def demo_kitnets(unidades=8, obstaculos=None):
    """Prova número um por vez: 8 kitnets no lote 12x25 (multifamiliar
    dentro da lei de Lavras pela premissa registrada), 3 ambientes por
    unidade (banho/cozinha/área de serviço) com kit reutilizável."""
    ambientes = []
    for u in range(1, unidades + 1):
        un = f"UN{u}"
        origem = ((u - 1) * 6.0, 0.0, 0.0)
        ambientes += [
            Ambiente(f"{un}-BAN", un, "banho", "banho", origem),
            Ambiente(f"{un}-COZ", un, "cozinha", "cozinha", origem),
            Ambiente(f"{un}-SERV", un, "área de serviço",
                     "area_servico", origem),
        ]
    return executar_fluxo_oa(
        ambientes, premissas_ensaio_kitnets(), obstaculos=obstaculos,
        lote={"frente_m": 12.0, "profundidade_m": 25.0,
              "uso": "multifamiliar"})
