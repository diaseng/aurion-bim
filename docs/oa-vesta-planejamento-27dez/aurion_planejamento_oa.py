"""Saturno planejamento OA - item 7 fila OA (27/12/2026).
EAP/predecessoras/caminho critico/curva S ligada ao quantitativo.
Duracao so de produtividade declarada fonte/data; sem premissa recusa.
SINAPI por estado: custo so com UF/regime/data-base declarados.
"""
from dataclasses import dataclass, field
import json

@dataclass
class Tarefa:
    codigo: str; nome: str; quantidade: float; unidade: str
    produtividade_dia: float = None  # premissa declarada
    predecessoras: list = field(default_factory=list)
    custo_unitario: float = None; uf: str = None; regime: str = None; data_base: str = None
    @property
    def duracao(self):
        if not self.produtividade_dia:
            return None
        import math
        return max(1, math.ceil(self.quantidade / self.produtividade_dia))
    @property
    def custo(self):
        if self.custo_unitario is None or not (self.uf and self.regime and self.data_base):
            return None
        return round(self.quantidade * self.custo_unitario, 2)

def cronograma(tarefas):
    por = {t.codigo: t for t in tarefas}
    recusas, inicio, fim = [], {}, {}
    def visita(c, pilha):
        if c in fim: return fim[c]
        if c in pilha: raise ValueError("CICLO_PREDECESSORA:"+c)
        t = por[c]
        if t.duracao is None:
            recusas.append({"codigo": c, "recusa": "SEM_PRODUTIVIDADE_DECLARADA"})
            inicio[c] = fim[c] = None; return None
        ini = 1
        for p in t.predecessoras:
            f = visita(p, pilha+[c])
            if f is None:
                recusas.append({"codigo": c, "recusa": "PREDECESSORA_RECUSADA:"+p})
                inicio[c] = fim[c] = None; return None
            ini = max(ini, f+1)
        inicio[c] = ini; fim[c] = ini + t.duracao - 1
        return fim[c]
    for t in tarefas: visita(t.codigo, [])
    prazo = max([v for v in fim.values() if v], default=None)
    critico = [c for c in fim if fim[c] == prazo] if prazo else []
    return {"inicio": inicio, "fim": fim, "prazo_dias_uteis": prazo,
            "critico_final": critico, "recusas": recusas}

def curva_s(tarefas, cron):
    """% fisico acumulado por dia util, ponderado por quantidade normalizada
    via custo quando declarado; sem custo, ponderacao igual declarada."""
    pesos = {}
    for t in tarefas:
        pesos[t.codigo] = t.custo if t.custo else 1.0
    total = sum(pesos[c] for c in cron["fim"] if cron["fim"][c])
    if not total or not cron["prazo_dias_uteis"]:
        return {"recusa": "CURVA_S_SEM_BASE"}
    pontos = []
    for dia in range(1, cron["prazo_dias_uteis"]+1):
        feito = 0.0
        for t in tarefas:
            i, f = cron["inicio"][t.codigo], cron["fim"][t.codigo]
            if i is None: continue
            frac = min(1.0, max(0.0, (dia - i + 1) / t.duracao))
            feito += pesos[t.codigo] * frac
        pontos.append({"dia": dia, "pct": round(100*feito/total, 2)})
    return {"pontos": pontos, "ponderacao": "custo SINAPI por estado quando declarado; senao igual declarada"}

def prova():
    # quantitativos reais dos itens anteriores, produtividade ensaio declarada
    ts = [
        Tarefa("1.1","fundacoes sapatas",17.3862,"m3",4.0),
        Tarefa("1.2","estrutura concreto",53.52,"m3",6.0,["1.1"]),
        Tarefa("1.3","alvenaria paginada",98.24,"m2",12.0,["1.2"],96.54,"MG","sem_desoneracao","2026-11"),
        Tarefa("1.4","instalacoes hidrossanitarias",532.0,"m",60.0,["1.3"]),
        Tarefa("1.5","instalacoes eletricas",96,"pontos",16.0,["1.3"]),
    ]
    c = cronograma(ts)
    return {"ensaio_declarado": True, "cronograma": c, "curva_s": curva_s(ts, c),
            "custos": {t.codigo: t.custo for t in ts},
            "sinapi": "por estado - MG sem_desoneracao 2026-11 onde declarado",
            "rt": "0/21 selo vazio"}

if __name__ == "__main__":
    print(json.dumps(prova(), indent=1, ensure_ascii=False))
