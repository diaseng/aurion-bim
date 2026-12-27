"""Aurion Mercurio OA compatibilização: matriz -> clash -> BCF -> mitigação.

Fluxo OA (engenharia reversa limpa do OA compatibilização/coordenação 3D
Construa Brasil; sem copiar Solibri/Navisworks tela/texto/dataset):
modelo federado (elementos AABB por disciplina, mesmo GUID) ->
matriz de interferência declarada (pares de disciplinas + folga) ->
detecção hard (sobreposição volumétrica) / soft-clearance (folga
insuficiente) / duplicado -> classificação por severidade ->
agrupamento por par de disciplinas e zona -> tópicos BCF (estrutura
declarada, GUIDs estáveis) -> mitigação sugerida no lançamento
(deslocamento mínimo determinístico, nunca aplicado sem aprovação) ->
relatório reconciliado (contagens fecham ponto a ponto).

Regras da casa: software é ferramenta, veredito do RT, selo RT vazio
0/21; folga/clearance é premissa declarada com fonte/data, sem ela
recusa nomeada fail-closed, sem clamp; SINAPI seleção Muse registrada
sem preço; determinístico, somente stdlib, nenhuma UI tocada.
"""
from __future__ import annotations
import json, uuid
from dataclasses import dataclass, field

SELO = {"ferramenta": "Aurion BIM — Mercurio OA compatibilização",
        "estado": "anteprojeto — RT 0/21", "rt": "",
        "veredito": "profissional habilitado (RT)",
        "aviso": "Ferramenta de compatibilização rastreável. Veredito e responsabilidade técnica são do RT."}
DISCIPLINAS = ("arquitetura","estrutura","eletrica","hidraulica","mep","paisagismo")

class Recusa(Exception):
    def __init__(self, codigo, motivo, destrave):
        super().__init__(f"{codigo}: {motivo} | destrave: {destrave}")
        self.codigo, self.motivo, self.destrave = codigo, motivo, destrave

def _guid(*p): return str(uuid.uuid5(uuid.NAMESPACE_URL, "aurion-mercurio-oa:"+"|".join(map(str,p))))

@dataclass
class Elemento:
    nome: str; disciplina: str
    minimo: tuple; maximo: tuple  # AABB metros (x,y,z)
    zona: str = "geral"
    @property
    def guid(self): return _guid(self.disciplina, self.nome, self.minimo, self.maximo)
    def validar(self):
        if self.disciplina not in DISCIPLINAS:
            raise Recusa("DISCIPLINA_DESCONHECIDA", self.disciplina, "usar disciplina do registro")
        if any(a >= b for a, b in zip(self.minimo, self.maximo)):
            raise Recusa("AABB_INVALIDO", self.nome, "minimo < maximo em todos os eixos")

def _sobreposicao(a, b):
    return tuple(min(a.maximo[i], b.maximo[i]) - max(a.minimo[i], b.minimo[i]) for i in range(3))

def _folga(a, b):
    # distância euclidiana entre AABBs (0 se sobrepõem)
    d = [max(a.minimo[i]-b.maximo[i], b.minimo[i]-a.maximo[i], 0.0) for i in range(3)]
    return sum(x*x for x in d) ** 0.5

def detectar(elementos, matriz):
    """matriz: {(disc_a, disc_b): {"folga_m": float, "fonte": str, "data": str}}"""
    for e in elementos: e.validar()
    for par, regra in matriz.items():
        if not regra.get("fonte") or not regra.get("data"):
            raise Recusa("FOLGA_SEM_FONTE_DATA", str(par), "declarar fonte e data da folga")
        if regra.get("folga_m") is None or regra["folga_m"] < 0:
            raise Recusa("FOLGA_INVALIDA", str(par), "folga_m >= 0 declarada")
    achados = []
    for i, a in enumerate(elementos):
        for b in elementos[i+1:]:
            par = tuple(sorted((a.disciplina, b.disciplina)))
            if a.disciplina == b.disciplina:
                tipo_par = "duplicado" if _sobreposicao(a,b) and all(x > 0 for x in _sobreposicao(a,b)) else None
                if not tipo_par: continue
                regra = {"folga_m": 0.0}
            else:
                if par not in matriz: continue
                regra = matriz[par]
            ov = _sobreposicao(a, b)
            if all(x > 0 for x in ov):
                volume = ov[0]*ov[1]*ov[2]
                tipo = "duplicado" if a.disciplina == b.disciplina else "hard"
                severidade = "alta" if min(ov) >= 0.05 else "media"
                achados.append(_achado(a, b, tipo, severidade, volume=volume, penetracao_m=min(ov)))
            elif a.disciplina != b.disciplina:
                f = _folga(a, b)
                if f < regra["folga_m"]:
                    achados.append(_achado(a, b, "soft_clearance", "baixa", folga_m=f, folga_exigida_m=regra["folga_m"]))
    achados.sort(key=lambda x: (x["par_disciplinas"], x["tipo"], x["guid_a"], x["guid_b"]))
    return achados

def _achado(a, b, tipo, severidade, **kw):
    d = {"guid": _guid(a.guid, b.guid, tipo), "tipo": tipo, "severidade": severidade,
         "par_disciplinas": sorted((a.disciplina, b.disciplina)),
         "elemento_a": a.nome, "elemento_b": b.nome,
         "guid_a": a.guid, "guid_b": b.guid, "zona": a.zona if a.zona == b.zona else f"{a.zona}/{b.zona}",
         "estado": "aberto", "aprovacao_mitigacao": "pendente_usuario"}
    d.update({k: round(v, 6) if isinstance(v, float) else v for k, v in kw.items()})
    d["mitigacao_sugerida"] = _mitigacao(a, b, tipo, kw)
    return d

def _mitigacao(a, b, tipo, kw):
    if tipo == "duplicado":
        return "remover duplicado mantendo GUID mais antigo; aprovação do usuário"
    if tipo == "hard":
        ov = _sobreposicao(a, b); eixo = min(range(3), key=lambda i: ov[i])
        return (f"deslocar elemento de instalação {ov[eixo]:.3f} m no eixo {'xyz'[eixo]} "
                f"(menor penetração) já no lançamento; aprovação do usuário, nunca automático")
    falta = kw.get("folga_exigida_m", 0) - kw.get("folga_m", 0)
    return f"aumentar afastamento em {falta:.3f} m ou declarar exceção com fonte; aprovação do usuário"

def relatorio(achados, elementos):
    por_tipo, por_par, por_sev = {}, {}, {}
    for x in achados:
        por_tipo[x["tipo"]] = por_tipo.get(x["tipo"], 0) + 1
        k = "×".join(x["par_disciplinas"]); por_par[k] = por_par.get(k, 0) + 1
        por_sev[x["severidade"]] = por_sev.get(x["severidade"], 0) + 1
    total = len(achados)
    assert sum(por_tipo.values()) == total == sum(por_par.values()) == sum(por_sev.values())
    return {"selo": dict(SELO), "elementos": len(elementos), "achados": total,
            "por_tipo": por_tipo, "por_par_disciplinas": por_par, "por_severidade": por_sev,
            "reconciliado": True, "sinapi": {"selecao": "Muse registrada por autonomia do dono",
            "confirmado_rt": "0/147", "preco": None}}

def topicos_bcf(achados):
    """Estrutura de tópicos estilo BCF 2.1 (declarado; export .bcfzip fora deste kernel)."""
    return {"formato": "topicos-estilo-BCF-2.1-declarado", "selo": dict(SELO),
            "topicos": [{"guid": x["guid"], "title": f"{x['tipo']}: {x['elemento_a']} × {x['elemento_b']}",
                         "topic_type": "Clash", "topic_status": "Open", "priority": x["severidade"],
                         "labels": x["par_disciplinas"] + [x["zona"]],
                         "description": x["mitigacao_sugerida"],
                         "viewpoint_components": [x["guid_a"], x["guid_b"]]} for x in achados]}

def demo_kitnets():
    """Ensaio determinístico kitnets 12×25: estrutura × instalações × arquitetura."""
    els = []
    for i in range(8):  # pilares
        x = 1.0 + (i % 4) * 3.5; y = 1.0 + (i // 4) * 10.0
        els.append(Elemento(f"P{i+1}", "estrutura", (x, y, 0), (x+0.2, y+0.2, 3.0), "terreo"))
    for i in range(8):  # ramais hidráulicos atravessando 2 pilares (hard) + folga curta
        x = 1.05 + (i % 4) * 3.5; y = 0.5 + (i // 4) * 10.0
        els.append(Elemento(f"AF-ramal-{i+1}", "hidraulica", (x, y, 2.4), (x+0.05, y+1.2, 2.45), "terreo"))
    for i in range(8):  # eletrodutos próximos aos ramais (soft clearance)
        x = 1.13 + (i % 4) * 3.5; y = 0.5 + (i // 4) * 10.0
        els.append(Elemento(f"ELET-{i+1}", "eletrica", (x, y, 2.4), (x+0.03, y+1.2, 2.43), "terreo"))
    for i in range(4):  # paredes sem conflito
        els.append(Elemento(f"PAREDE-{i+1}", "arquitetura", (0.5+i*3.0, 20.0, 0), (2.5+i*3.0, 20.15, 3.0), "terreo"))
    els.append(Elemento("PAREDE-1-copia", "arquitetura", (0.5, 20.0, 0), (2.5, 20.15, 3.0), "terreo"))
    matriz = {tuple(sorted(p)): {"folga_m": 0.05, "fonte": "premissa declarada de ensaio", "data": "2026-12-27"}
              for p in [("estrutura","hidraulica"),("estrutura","eletrica"),("hidraulica","eletrica"),
                        ("arquitetura","hidraulica"),("arquitetura","eletrica"),("arquitetura","estrutura")]}
    achados = detectar(els, matriz)
    return els, achados, relatorio(achados, els), topicos_bcf(achados)

if __name__ == "__main__":
    els, ach, rel, bcf = demo_kitnets()
    print(json.dumps(rel, ensure_ascii=False, indent=1))
