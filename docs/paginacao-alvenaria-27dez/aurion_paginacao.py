"""Aurion BIM — paginação de alvenaria F1 (27/12/2026, noite8).

Motor de fiadas + contagem reconciliada atrás da tela congelada.
Skill: paginacao-alvenaria-estrutural-aurion (F1) + demo-prova-numero-um-por-vez.

Leis aplicadas, fail-closed:
- Bloco só de catálogo/fixture DECLARADA (fonte/premissa nomeada); sem
  catálogo declarado o motor recusa — nunca dimensão "padrão" chutada.
- Comprimento fora do módulo: compensador declarado resolve; sem ele,
  recusa nomeando a sobra em mm. Corte só se declarado, contado e nomeado.
- Abertura sem verga (e janela sem contraverga) declarada: bloqueio nomeado.
- Amarração alternada declarada; encontros L/T com dono da fiada declarado.
- Contagem por tipo = soma das fiadas = elevações = quantitativo = lista 3D,
  mesmo GUID/hash. Divergiu 1 bloco: pacote recusado nomeando parede/fiada.
- Sem RT (0/21) parede nunca sai "estrutural": estudo declarado, RT vazio.
- Preço proibido: SINAPI MG só candidato, cobertura confirmada 0/147.
- Golden Lavras 10x20 só unifamiliar popular (LC 156/2008 Anexo III,
  LC 377/2018); multifamiliar/misto/econômico local 300 m²/12 m: recusa
  citando a lei. Hotelaria 1.000 m²/20 m: idem.
- Software é ferramenta; veredito é do profissional habilitado (RT).

Unidades: milímetros inteiros, dimensões NOMINAIS (bloco + junta declarada).
Determinístico: mesmo modelo, mesmo hash.
"""
from __future__ import annotations

import hashlib
import json
import uuid
from collections import Counter
from functools import lru_cache

NS = uuid.UUID("6f1c2a44-9b3e-4d2a-8f51-aurion000001".replace("aurion000001", "000000000001"))


class RecusaPaginacao(ValueError):
    """Recusa nomeada, sem clamp e sem pacote parcial."""


def guid_parede(id_parede: str) -> str:
    return str(uuid.uuid5(NS, f"aurion-parede:{id_parede}"))


# ---------------------------------------------------------------- fixture
def catalogo_fixture() -> dict:
    """Fixture DECLARADA de ensaio — premissa nomeada, não catálogo comercial.

    Dimensões nominais (com junta de 10 mm declarada): inteiro 400x200,
    meio 200x200, canaleta 400x200, compensador 100x200. Espessura 140.
    Trocar por catálogo de fabricante com fonte/data é a fatia F6.
    """
    return {
        "fonte": "FIXTURE DECLARADA de ensaio Aurion 27/12/2026 (premissa nomeada; "
                 "não é catálogo de fabricante nem padrão chutado)",
        "data": "2026-12-27",
        "junta_mm": 10,
        "espessura_mm": 140,
        "blocos": {
            "inteiro": {"comprimento_mm": 400, "altura_mm": 200},
            "meio": {"comprimento_mm": 200, "altura_mm": 200},
            "canaleta": {"comprimento_mm": 400, "altura_mm": 200},
            "compensador-100": {"comprimento_mm": 100, "altura_mm": 200},
        },
    }


# ---------------------------------------------------------------- validações
_CHAVES_PRECO = {"preco", "preço", "valor_unitario", "custo", "rs", "total_rs"}


def _sem_preco(obj, caminho="modelo"):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if str(k).lower() in _CHAVES_PRECO:
                raise RecusaPaginacao(
                    f"preço proibido em {caminho}.{k}: contagem não precifica; "
                    "SINAPI MG é só candidato, cobertura confirmada 0/147")
            _sem_preco(v, f"{caminho}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            _sem_preco(v, f"{caminho}[{i}]")


_USOS_300 = {"multifamiliar", "misto", "economico_local", "econômico_local"}


def _validar_terreno(modelo):
    lote = modelo.get("lote") or {}
    uso = (modelo.get("uso") or "").lower()
    frente, fundo = lote.get("frente_m"), lote.get("fundo_m")
    if uso in _USOS_300 and frente is not None and (frente < 12 or frente * fundo < 300):
        raise RecusaPaginacao(
            f"uso {uso} recusado no lote {frente}x{fundo} m: LC 156/2008 Anexo III "
            "(LC 377/2018) pede lote mínimo 300 m²/12 m para multifamiliar/misto/"
            "econômico local; 200 m²/10 m é só residencial popular/unifamiliar. "
            "Kitnet/loja só 12x25 ou remembrando dois 10x20.")
    if uso == "hotelaria" and frente is not None and (frente < 20 or frente * fundo < 1000):
        raise RecusaPaginacao(
            f"hotelaria recusada no lote {frente}x{fundo} m: LC 156/2008 Anexo III "
            "pede 1.000 m²/20 m.")


def _validar_catalogo(modelo):
    cat = modelo.get("catalogo")
    if not cat or not cat.get("fonte") or not cat.get("data"):
        raise RecusaPaginacao(
            "catálogo de blocos ausente ou sem fonte/data declaradas: paginação "
            "recusa e nomeia a ausência (nunca dimensão padrão chutada)")
    blocos = cat.get("blocos") or {}
    for tipo in ("inteiro", "meio"):
        if tipo not in blocos:
            raise RecusaPaginacao(f"catálogo declarado sem bloco '{tipo}'")
    return cat


def _validar_sinapi(modelo):
    s = modelo.get("sinapi") or {}
    estado = s.get("estado", "candidato")
    if estado == "confirmado":
        raise RecusaPaginacao(
            "SINAPI confirmado recusado: cobertura confirmada segue 0/147 até o "
            "RT confirmar na fila; candidato não precifica")
    return {"uf": s.get("uf", "MG"), "estado": "candidato",
            "cobertura_confirmada": "0/147", "precifica": False}


# ---------------------------------------------------------------- preenchimento
def _preencher(a, b, paridade, cat, corte_declarado, parede_id, fiada_idx):
    """Preenche o segmento [a,b) mm com blocos do catálogo declarado.

    Amarração alternada declarada: inteiro começa em múltiplo do módulo na
    fiada par e deslocado de meio módulo na ímpar (quebra declarada só no
    início do segmento, após abertura/verga/encontro). Objetivo escrito:
    minimizar cortes, depois compensadores, depois meios.
    """
    blocos = cat["blocos"]
    modulo = blocos["inteiro"]["comprimento_mm"]
    meio = blocos["meio"]["comprimento_mm"]
    opcoes = [(t, d["comprimento_mm"]) for t, d in blocos.items() if t != "canaleta"]

    @lru_cache(maxsize=None)
    def dp(pos):
        if pos == b:
            return (0, 0, 0, ())
        melhor = None
        for tipo, comp in opcoes:
            if pos + comp > b:
                continue
            if tipo == "inteiro" and pos != a:
                esperado = 0 if paridade == 0 else meio
                if pos % modulo != esperado:
                    continue
            if tipo == "meio" and pos != a and pos % meio != 0:
                continue
            resto = dp(pos + comp)
            if resto is None:
                continue
            custo = (resto[0], resto[1] + (1 if tipo.startswith("compensador") else 0),
                     resto[2] + (1 if tipo == "meio" else 0),
                     ((tipo, pos, comp),) + resto[3])
            if melhor is None or custo[:3] < melhor[:3]:
                melhor = custo
        if corte_declarado and b - pos > 0:
            # corte contado e nomeado, perda declarada como premissa; compete
            # no objetivo (1 corte) contra compensador+corte menor
            comp = b - pos
            candidato = (1, 0, 0, ((f"corte-{comp}", pos, comp),))
            if melhor is None or candidato[:3] < melhor[:3]:
                melhor = candidato
        return melhor

    res = dp(a)
    if res is None:
        sobra = (b - a) % modulo
        raise RecusaPaginacao(
            f"parede {parede_id} fiada {fiada_idx}: segmento {a}..{b} mm fora do "
            f"módulo de {modulo} mm — sobra de {sobra} mm sem compensador "
            "declarado que a feche e sem corte declarado; recusa nomeando a sobra")
    return list(res[3])


def _subtrair(segmentos, ini, fim):
    out = []
    for a, b in segmentos:
        if fim <= a or ini >= b:
            out.append((a, b))
            continue
        if ini > a:
            out.append((a, ini))
        if fim < b:
            out.append((fim, b))
    return [(a, b) for a, b in out if b > a]


# ---------------------------------------------------------------- motor
def paginar(modelo: dict) -> dict:
    _sem_preco(modelo)
    _validar_terreno(modelo)
    cat = _validar_catalogo(modelo)
    sinapi = _validar_sinapi(modelo)
    rt = modelo.get("rt") or ""
    if rt:
        raise RecusaPaginacao("RT preenchido pelo software: recusado (RT 0/21, "
                              "selo vazio até o profissional habilitado assinar)")
    if (modelo.get("prefeitura") or ""):
        raise RecusaPaginacao("caixa da prefeitura preenchida pelo software: recusado")

    altura_bloco = cat["blocos"]["inteiro"]["altura_mm"]
    modulo = cat["blocos"]["inteiro"]["comprimento_mm"]
    paredes = modelo.get("paredes") or []
    if not paredes:
        raise RecusaPaginacao("modelo sem paredes")
    guids = [p.get("guid") for p in paredes]
    if any(not g for g in guids) or len(set(guids)) != len(guids):
        raise RecusaPaginacao("parede sem GUID ou GUID duplicado: recusado")

    elevacoes, lista_3d = [], []
    for p in paredes:
        pid = p["id"]
        classif = (p.get("classificacao") or "ausente").lower()
        if classif == "estrutural":
            raise RecusaPaginacao(
                f"parede {pid} chamada de estrutural sem classificação/"
                "dimensionamento do RT com ART/RRT: recusa (sem RT é estudo "
                "declarado, selo do RT vazio 0/21)")
        comp, alt = p["comprimento_mm"], p["altura_mm"]
        if alt % altura_bloco:
            raise RecusaPaginacao(
                f"parede {pid}: altura {alt} mm fora do módulo vertical de "
                f"{altura_bloco} mm — sobra de {alt % altura_bloco} mm nomeada")
        n_fiadas = alt // altura_bloco
        aberturas = p.get("aberturas") or []
        for ab in aberturas:
            if not ab.get("verga_declarada"):
                raise RecusaPaginacao(
                    f"parede {pid}: abertura {ab['id']} ({ab['tipo']}) sem verga "
                    "declarada — fiada sobre o vão sem apoio declarado bloqueia")
            if ab["tipo"] == "janela" and not ab.get("contraverga_declarada"):
                raise RecusaPaginacao(
                    f"parede {pid}: janela {ab['id']} sem contraverga declarada "
                    "— bloqueio nomeado")
            if ab["posicao_mm"] < 0 or ab["posicao_mm"] + ab["largura_mm"] > comp:
                raise RecusaPaginacao(f"parede {pid}: abertura {ab['id']} fora da parede")
        encontros = p.get("encontros") or []
        for e in encontros:
            if e["tipo"] not in ("L", "T", "cruz"):
                raise RecusaPaginacao(f"parede {pid}: encontro {e['tipo']} não declarado")
            if "dono_fiada_par" not in e:
                raise RecusaPaginacao(
                    f"parede {pid}: encontro {e['tipo']} sem dono da fiada par "
                    "declarado (amarração do encontro é premissa nomeada)")

        fiadas = []
        for idx in range(n_fiadas):
            cota = idx * altura_bloco
            paridade = idx % 2
            segmentos = [(0, comp)]
            reservados = []  # (ini, fim, tipo) canaleta de verga/contraverga
            for ab in aberturas:
                ini, fim = ab["posicao_mm"], ab["posicao_mm"] + ab["largura_mm"]
                base, topo = ab["peitoril_mm"], ab["peitoril_mm"] + ab["altura_mm"]
                if cota < topo and cota + altura_bloco > base:
                    segmentos = _subtrair(segmentos, ini, fim)
                apoio = ab.get("apoio_verga_mm", 0)
                if cota == topo:  # fiada da verga
                    reservados.append((ini - apoio, fim + apoio, "canaleta",
                                       f"verga {ab['id']}"))
                if ab["tipo"] == "janela" and cota + altura_bloco == base:
                    reservados.append((ini - apoio, fim + apoio, "canaleta",
                                       f"contraverga {ab['id']}"))
            for e in encontros:
                dono_par = e["dono_fiada_par"] == "esta"
                if (paridade == 0) != dono_par:
                    # fiada da outra parede: recua 1 módulo declarado no encontro
                    pos = e.get("posicao_mm", 0)
                    segmentos = _subtrair(segmentos, pos, pos + modulo)
            blocos_fiada = []
            for ini, fim, tipo, rotulo in reservados:
                if ini < 0 or fim > comp or (fim - ini) % modulo:
                    raise RecusaPaginacao(
                        f"parede {pid} fiada {idx}: {rotulo} {ini}..{fim} mm não "
                        f"fecha no módulo de {modulo} mm com o apoio declarado")
                segmentos = _subtrair(segmentos, ini, fim)
                for x in range(ini, fim, modulo):
                    blocos_fiada.append({"tipo": tipo, "posicao_mm": x,
                                         "comprimento_mm": modulo, "rotulo": rotulo})
            for a, b in segmentos:
                for tipo, pos, c in _preencher(a, b, paridade, cat,
                                               bool(p.get("corte_declarado")),
                                               pid, idx):
                    blocos_fiada.append({"tipo": tipo, "posicao_mm": pos,
                                         "comprimento_mm": c, "rotulo": ""})
            blocos_fiada.sort(key=lambda x: x["posicao_mm"])
            fiadas.append({"indice": idx, "cota_mm": cota, "paridade": paridade,
                           "blocos": blocos_fiada})
            eixo = p.get("eixo") or {"inicio": [0, 0], "direcao": [1, 0]}
            for bl in blocos_fiada:
                centro = bl["posicao_mm"] + bl["comprimento_mm"] / 2
                lista_3d.append({
                    "parede_guid": p["guid"], "parede_id": pid, "fiada": idx,
                    "tipo": bl["tipo"],
                    "centro_mm": [eixo["inicio"][0] + eixo["direcao"][0] * centro,
                                  eixo["inicio"][1] + eixo["direcao"][1] * centro,
                                  cota + altura_bloco / 2]})
        elevacoes.append({"parede_id": pid, "guid": p["guid"],
                          "classificacao": "estudo declarado (sem RT)",
                          "comprimento_mm": comp, "altura_mm": alt,
                          "aberturas": aberturas, "fiadas": fiadas})

    cont_fiadas = Counter(b["tipo"] for e in elevacoes for f in e["fiadas"]
                          for b in f["blocos"])
    cont_elev = Counter()
    for e in elevacoes:  # recontagem independente a partir da elevação serializada
        for f in json.loads(json.dumps(e["fiadas"])):
            cont_elev.update(b["tipo"] for b in f["blocos"])
    cont_3d = Counter(b["tipo"] for b in lista_3d)
    quantitativo = dict(sorted(cont_fiadas.items()))
    reconciliar(quantitativo, dict(cont_elev), dict(cont_3d), elevacoes)

    pacote = {
        "status": "ESTUDO/ENSAIO DECLARADO — NÃO APROVADO",
        "rt": "", "rt_cobertura": "0/21",
        "prefeitura": "AGUARDANDO PROTOCOLO/APROVAÇÃO — NÃO APROVADO",
        "uso": modelo.get("uso"), "lote": modelo.get("lote"),
        "catalogo_fonte": cat["fonte"], "catalogo_data": cat["data"],
        "amarracao": "alternada declarada (fiada ímpar deslocada de meio módulo)",
        "sinapi": sinapi,
        "elevacoes": elevacoes,
        "lista_3d": lista_3d,
        "quantitativo_por_tipo": quantitativo,
        "total_blocos": sum(quantitativo.values()),
        "reconciliacao": "fiadas = elevações = lista 3D = quantitativo, mesmo GUID",
    }
    pacote["hash_modelo"] = hash_pacote(pacote)
    return pacote


def reconciliar(quantitativo, cont_elevacao, cont_3d, elevacoes=None):
    if quantitativo == cont_elevacao == cont_3d:
        return True
    divergentes = {t for t in set(quantitativo) | set(cont_elevacao) | set(cont_3d)
                   if not (quantitativo.get(t, 0) == cont_elevacao.get(t, 0)
                           == cont_3d.get(t, 0))}
    onde = ""
    if elevacoes:
        for e in elevacoes:
            for f in e["fiadas"]:
                if any(b["tipo"] in divergentes for b in f["blocos"]):
                    onde = f" (primeira ocorrência: parede {e['parede_id']} fiada {f['indice']})"
                    break
            if onde:
                break
    raise RecusaPaginacao(
        f"contagem divergiu em {sorted(divergentes)}: quantitativo={quantitativo} "
        f"elevações={cont_elevacao} 3D={cont_3d}{onde} — pacote recusado, "
        "sem ajuste silencioso")


def hash_pacote(pacote: dict) -> str:
    base = {k: v for k, v in pacote.items() if k != "hash_modelo"}
    return hashlib.sha256(json.dumps(base, sort_keys=True,
                                     ensure_ascii=False).encode()).hexdigest()


# ---------------------------------------------------------------- golden
def modelo_golden() -> dict:
    """Golden Lavras 10x20, projeção 8x12 (do DXF), sem dado de cliente.

    Premissas declaradas: altura 2.600 mm, porta 800x2.000 e janela
    1.200x1.000 (peitoril 1.000) na parede frontal, apoio de verga/
    contraverga 200 mm cada lado, encontros L com dono alternado.
    Classificação ausente = estudo declarado, nunca estrutural sem RT.
    """
    def parede(pid, comp, eixo, dono_par, aberturas=None):
        return {"id": pid, "guid": guid_parede(pid), "eixo": eixo,
                "comprimento_mm": comp, "altura_mm": 2600,
                "classificacao": "ausente", "corte_declarado": False,
                "encontros": [{"tipo": "L", "posicao_mm": 0,
                               "dono_fiada_par": dono_par}],
                "aberturas": aberturas or []}

    frontal = parede("P-FRONTAL", 8000, {"inicio": [1000, 3000], "direcao": [1, 0]},
                     "esta", aberturas=[
                         {"id": "PORTA-01", "tipo": "porta", "posicao_mm": 1200,
                          "largura_mm": 800, "peitoril_mm": 0, "altura_mm": 2000,
                          "verga_declarada": True, "apoio_verga_mm": 200},
                         {"id": "JANELA-01", "tipo": "janela", "posicao_mm": 4400,
                          "largura_mm": 1200, "peitoril_mm": 1000, "altura_mm": 1000,
                          "verga_declarada": True, "contraverga_declarada": True,
                          "apoio_verga_mm": 200}])
    return {
        "uso": "unifamiliar_popular", "lote": {"frente_m": 10, "fundo_m": 20},
        "catalogo": catalogo_fixture(), "rt": "", "prefeitura": "",
        "sinapi": {"uf": "MG", "estado": "candidato"},
        "paredes": [
            frontal,
            parede("P-LATERAL-D", 12000, {"inicio": [9000, 3000], "direcao": [0, 1]}, "outra"),
            parede("P-FUNDOS", 8000, {"inicio": [9000, 15000], "direcao": [-1, 0]}, "esta"),
            parede("P-LATERAL-E", 12000, {"inicio": [1000, 15000], "direcao": [0, -1]}, "outra"),
        ],
    }
