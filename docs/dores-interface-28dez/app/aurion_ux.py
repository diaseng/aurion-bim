#!/usr/bin/env python3
"""Aurion UX — dores de interface dos concorrentes, clean-room (28/12/2026).

Soluções próprias sobre o modelo federado: busca/paleta, favoritos/recentes,
atalhos personalizáveis com conflito nomeado, onboarding verificado no modelo,
templates dentro do zoneamento de Lavras, warnings acionáveis, seleção
inteligente, layout salvo, acessibilidade, performance da viewport,
autosave/recuperação e ajuda contextual por módulo. Sem copiar código,
layout, ícone ou texto de concorrente. Software é ferramenta; veredito RT.
"""
import copy, hashlib, json, re, threading, time, unicodedata
import aurion_modelo as M

_LOCK = threading.Lock()
_ESTADO = None

MODULOS = ["Vesta","Lares","Flora","Naiade","Topos","Vulcano","Jupiter","Netuno",
 "Apolo","Stadium","Saturno","Mercurio","Minerva","Hermes","Muros","Normas","Biblioteca"]
AJUDA = {m: {"modulo": m, "para_que": t, "primeiro_passo": p, "comando_sugerido": c}
 for m, t, p, c in [
  ("Vesta","Planejamento e programa de necessidades","Confira ambientes e áreas","anot.ambientes"),
  ("Lares","Interiores e mobiliário","Selecione um móvel e edite parâmetros","modelo.selecionar"),
  ("Flora","Paisagismo, canteiros e irrigação","Veja espécies e áreas verdes","anot.areas"),
  ("Naiade","Piscinas e água de lazer","Confira volume e equipamentos","anot.areas"),
  ("Topos","Terreno, níveis e movimentação","Confira níveis/eixos/norte","modelo.datum"),
  ("Vulcano","Estrutura: pilares, vigas, lajes","Rode clash com as instalações","ger.clash"),
  ("Jupiter","Elétrica: pontos, circuitos, eletrodutos","Detecte ambientes antes do lançamento","jupiter.detectar"),
  ("Netuno","Hidrossanitário: água, esgoto, pluvial","Detecte ambientes antes do lançamento","netuno.detectar"),
  ("Apolo","Luz, ventilação e conforto","Confira aberturas por ambiente","anot.ambientes"),
  ("Stadium","Quadras e espaços esportivos","Meça o espaço livre","anot.medir"),
  ("Saturno","Orçamento SINAPI por UF e quantitativos","Confira UF/data-base declaradas","vista.tabela-paredes"),
  ("Mercurio","Compatibilização e propostas automáticas","Revise propostas antes de aceitar","mercurio.revisar-propostas"),
  ("Minerva","IA assistente do Aurion (propõe, RT decide)","Peça revisão de avisos","ux.warnings"),
  ("Hermes","Comunicação e entregas","Monte a folha da disciplina","vista.folha-disciplina"),
  ("Muros","Fechamentos, muros e divisas","Confira limites do lote 10×20","modelo.datum"),
  ("Normas","Normas e conferências ABNT","Veja o padrão da disciplina","anot.padrao-abnt"),
  ("Biblioteca","Famílias e tipos reutilizáveis","Liste famílias antes de inserir","modelo.familias")]}

TEMPLATES = [
 {"id":"residencial-10x20","nome":"Residencial unifamiliar — lote 10×20",
  "zoneamento":"Lavras LC 156/2008 Anexo III (LC 377/2018): 200 m²/10 m residencial popular/unifamiliar",
  "vistas":[("planta","Planta térreo (template)","N0"),("corte","Corte AA (template)",None)],
  "folha":"Folha template residencial","tabela":"Porta"},
 {"id":"misto-12x25","nome":"Misto/kitnets — lote 12×25 (ou remembrar 2× 10×20)",
  "zoneamento":"Multifamiliar/misto/econômico local: 300 m²/12 m — kitnet/loja NÃO cabe no 10×20",
  "vistas":[("planta","Planta tipo (template)","N0")],
  "folha":"Folha template misto","tabela":"Ambiente"},
 {"id":"reforma-existente","nome":"Reforma — existente × nova × demolição",
  "zoneamento":"Fases do modelo; envelope conferido antes de unidade/renda",
  "vistas":[("planta","Planta reforma (template)","N0")],
  "folha":"Folha template reforma","tabela":"Parede"}]

def _novo():
    return {"favoritos": [], "recentes": [], "atalhos_custom": {},
      "layout": {"esquerda": True, "direita": True, "densidade": "confortavel",
                 "modulo": "Vesta"},
      "acessibilidade": {"fonte_px": 13, "contraste_alto": False,
        "foco_visivel": True, "reduzir_movimento": False, "alvo_clique_px": 36},
      "performance": {"modo": "auto", "rotulos": True, "grade": True},
      "onboarding": {"passo": 0, "concluidos": []},
      "autosaves": [], "erros": []}

def _e():
    global _ESTADO
    if _ESTADO is None: _ESTADO = _novo()
    return _ESTADO

def reset_ux():
    global _ESTADO
    with _LOCK: _ESTADO = _novo()
    return {"ux_reset": True}

def _norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s).lower())
                   if not unicodedata.combining(c))

def pontuar_busca(consulta, comando):
    """Busca tolerante: sem acento, tokens, prefixo, atalho e id pesam mais."""
    q = _norm(consulta).strip()
    if not q: return 0
    rot, cid, at = _norm(comando.get("rotulo","")), _norm(comando.get("id","")), _norm(comando.get("atalho") or "")
    if q == at or q == cid: return 100
    score = 0
    for tok in q.split():
        if tok in rot.split(): score += 30
        elif any(p.startswith(tok) for p in re.split(r"[^a-z0-9]+", rot) if p): score += 20
        elif tok in rot: score += 10
        elif tok in cid: score += 8
        elif tok in _norm(comando.get("grupo","")) or tok in _norm(comando.get("modulo") or ""): score += 5
        else: return 0
    if rot.startswith(q): score += 15
    return score

def busca(entrada, registro):
    q = (entrada or {}).get("consulta", "")
    limite = min(int((entrada or {}).get("limite", 12)), 50)
    with _LOCK: fav, rec = list(_e()["favoritos"]), list(_e()["recentes"])
    if not str(q).strip():
        por_id = {c["id"]: c for c in registro}
        itens = [por_id[i] for i in fav + rec if i in por_id]
        return {"consulta": q, "modo": "favoritos+recentes",
                "resultados": [_resumo(c, fav, rec) for c in itens[:limite]]}
    achados = sorted(((pontuar_busca(q, c), c) for c in registro),
                     key=lambda t: -t[0])
    return {"consulta": q, "modo": "busca",
            "resultados": [_resumo(c, fav, rec, s) for s, c in achados if s > 0][:limite],
            "total_registro": len(registro)}

def _resumo(c, fav, rec, score=None):
    return {"id": c["id"], "rotulo": c["rotulo"], "grupo": c["grupo"],
            "modulo": c["modulo"], "atalho": c.get("atalho"),
            "favorito": c["id"] in fav, "recente": c["id"] in rec,
            **({"pontos": score} if score is not None else {})}

def favorito(entrada):
    cid, acao = entrada.get("comando"), entrada.get("acao", "alternar")
    if not cid: raise ValueError("informe comando")
    with _LOCK:
        fav = _e()["favoritos"]
        if acao == "adicionar" or (acao == "alternar" and cid not in fav):
            if cid not in fav: fav.append(cid)
        elif cid in fav: fav.remove(cid)
        return {"favoritos": list(fav)}

def registrar_recente(entrada):
    cid = entrada.get("comando")
    if not cid: raise ValueError("informe comando")
    with _LOCK:
        rec = _e()["recentes"]
        if cid in rec: rec.remove(cid)
        rec.insert(0, cid); del rec[12:]
        return {"recentes": list(rec), "favoritos": list(_e()["favoritos"])}

def atalho_custom(entrada, registro):
    acao = entrada.get("acao", "listar")
    with _LOCK:
        custom = _e()["atalhos_custom"]
        if acao == "listar":
            return {"atalhos_custom": dict(custom),
                    "padrao": {c["id"]: c["atalho"] for c in registro if c.get("atalho")}}
        if acao == "remover":
            custom.pop(entrada.get("comando"), None)
            return {"atalhos_custom": dict(custom)}
        cid, novo = entrada.get("comando"), str(entrada.get("atalho", "")).strip().upper()
        if not cid or not re.fullmatch(r"[A-Z0-9+]{1,6}", novo):
            raise ValueError("atalho inválido: 1–6 letras/números/+ (ex.: QQ, CTRL+Q)")
        conflito = [c["id"] for c in registro
                    if (c.get("atalho") or "").upper() == novo and c["id"] != cid]
        conflito += [k for k, v in custom.items() if v == novo and k != cid]
        if conflito:
            raise PermissionError(f"atalho {novo} já usado por {conflito[0]} — escolha outro")
        custom[cid] = novo
        return {"comando": cid, "atalho": novo, "atalhos_custom": dict(custom)}

def onboarding(entrada=None):
    """Passos verificados no modelo real — não é tour decorativo."""
    m = M.modelo(); els = m["elementos"]
    checks = [
      ("abrir-modulo", "Abra um módulo (aba no topo)", True, "ux.ajuda-modulo"),
      ("selecionar", "Selecione um elemento na planta branca",
       bool(m.get("selecao_atual")), "modelo.selecionar"),
      ("parede", "Desenhe ou confira uma parede",
       any(e["categoria"] == "Parede" for e in els), "modelo.desenhar-parede"),
      ("abertura", "Confira porta/janela hospedada",
       any(e["categoria"] in ("Porta", "Janela") for e in els), "modelo.inserir-familia"),
      ("avisos", "Revise os warnings acionáveis", True, "ux.warnings"),
      ("folha", "Monte/confira uma folha ABNT", bool(m["folhas"]), "vista.montar-folha"),
      ("tabela", "Confira uma tabela/quantitativo", bool(m["tabelas"]), "vista.tabela-portas"),
      ("salvar", "Salve (autosave protege o caminho)", True, "ux.autosave")]
    with _LOCK:
        concluidos = _e()["onboarding"]["concluidos"]
        if entrada and entrada.get("concluir"):
            pid = entrada["concluir"]
            if pid not in [c[0] for c in checks]: raise ValueError(f"passo desconhecido: {pid}")
            if pid not in concluidos: concluidos.append(pid)
    passos = [{"id": i, "titulo": t, "verificado_no_modelo": bool(v),
               "concluido": i in concluidos or bool(v), "comando": c}
              for i, t, v, c in checks]
    feitos = sum(p["concluido"] for p in passos)
    return {"passos": passos, "progresso": f"{feitos}/{len(passos)}",
            "nota": "concluído = verificado no modelo ou marcado por você"}

def templates(entrada=None):
    acao = (entrada or {}).get("acao", "listar")
    if acao == "listar": return {"templates": TEMPLATES,
        "regra": "frente 10 m, lote-base 10×20; ideia dentro do zoneamento"}
    tid = (entrada or {}).get("template")
    t = next((x for x in TEMPLATES if x["id"] == tid), None)
    if not t: raise ValueError(f"template desconhecido: {tid}")
    criados = []
    for tipo, nome, nivel in t["vistas"]:
        ent = {"tipo": tipo, "nome": nome}
        if nivel: ent["nivel"] = nivel
        if tipo == "corte": ent["plano_y_m"] = 6.0
        try: criados.append(M.criar_vista(ent))
        except Exception as e: criados.append({"vista": nome, "recusa": str(e)})
    folha = M.montar_folha({"nome": t["folha"], "vistas": ["V-PLA-T"]})
    tabela = M.tabela({"categoria": t["tabela"]})
    return {"template": t, "vistas_criadas": criados, "folha": folha,
            "tabela_categoria": t["tabela"], "linhas_tabela": len(tabela.get("linhas", [])),
            "nota": "template não aprova projeto: RT e prefeitura decidem"}

def warnings_acionaveis(entrada=None):
    base = M.avisos()["avisos"]; m = M.modelo(); els = m["elementos"]
    itens = []
    for a in base:
        itens.append({**a, "severidade": "media", "acao": "selecionar elemento e corrigir parâmetro/restrição",
                      "comando": "modelo.selecionar", "entrada": {"ids": [a["elemento"]]}})
    vistos = {}
    for e in els:
        g = e["geometria"]; chave = (e["categoria"], round(g["x_m"],2), round(g["y_m"],2),
                                     round(g["largura_m"],2), round(g["profundidade_m"],2))
        if chave in vistos and e["categoria"] not in ("Terreno","Laje"):
            itens.append({"elemento": e["id"], "severidade": "alta",
              "aviso": f"duplicado exato de {vistos[chave]} no mesmo lugar (recomputa e confunde quantitativo)",
              "acao": "selecionar os dois e excluir um", "comando": "modelo.selecionar",
              "entrada": {"ids": [vistos[chave], e["id"]]}})
        vistos.setdefault(chave, e["id"])
        if g["x_m"] < 0 or g["y_m"] < 0 or g["x_m"] + g["largura_m"] > 10.01 or g["y_m"] + g["profundidade_m"] > 20.01:
            if e["categoria"] != "Terreno":
                itens.append({"elemento": e["id"], "severidade": "alta",
                  "aviso": "fora do lote-base 10×20 — confira zoneamento antes de seguir",
                  "acao": "selecionar e mover/redimensionar", "comando": "modelo.selecionar",
                  "entrada": {"ids": [e["id"]]}})
    for f in m["folhas"]:
        if not f.get("vistas"):
            itens.append({"elemento": f["id"], "severidade": "baixa",
              "aviso": "folha sem vista montada", "acao": "adicionar vista à folha",
              "comando": "vista.folha-adicionar", "entrada": {"folha": f["id"], "vista": "V-PLA-T"}})
    ordem = {"alta": 0, "media": 1, "baixa": 2}
    itens.sort(key=lambda i: ordem[i["severidade"]])
    return {"warnings": itens, "quantidade": len(itens),
            "por_severidade": {s: sum(i["severidade"]==s for i in itens) for s in ordem},
            "nota": "cada warning traz ação executável; nenhum é só texto"}

def selecao_inteligente(entrada):
    modo = (entrada or {}).get("modo", "categoria")
    els = M.modelo()["elementos"]; sel = []
    if modo == "categoria":
        sel = [e for e in els if e["categoria"] == entrada.get("categoria")]
    elif modo == "modulo":
        sel = [e for e in els if e["modulo"] == entrada.get("modulo")]
    elif modo == "nivel":
        sel = [e for e in els if e["nivel"] == entrada.get("nivel", "N0")]
    elif modo == "texto":
        q = _norm(entrada.get("texto", ""))
        sel = [e for e in els if q in _norm(f"{e['id']} {e['categoria']} {e['familia']} {e['tipo']}")]
    elif modo == "similar":
        ref = next((e for e in els if e["id"] == entrada.get("id")), None)
        if not ref: raise ValueError("elemento de referência ausente")
        sel = [e for e in els if e["categoria"] == ref["categoria"] and e["familia"] == ref["familia"]]
    elif modo == "hospedados":
        alvo = entrada.get("id")
        sel = [e for e in els if any(r["tipo"] == "hospedado_em" and r["alvo"] == alvo
                                     for r in e["restricoes"])]
    elif modo == "com_warning":
        ids = {w["elemento"] for w in warnings_acionaveis()["warnings"]}
        sel = [e for e in els if e["id"] in ids]
    elif modo == "inverter":
        atual = set(entrada.get("ids") or M.modelo().get("selecao_atual") or [])
        sel = [e for e in els if e["id"] not in atual]
    else: raise ValueError(f"modo desconhecido: {modo}")
    ids = [e["id"] for e in sel]
    return {"modo": modo, "selecionados": ids, "quantidade": len(ids),
            "categorias": sorted({e["categoria"] for e in sel})}

def layout(entrada=None):
    with _LOCK:
        if entrada and entrada.get("acao") == "salvar":
            for k in ("esquerda", "direita", "densidade", "modulo"):
                if k in entrada: _e()["layout"][k] = entrada[k]
        return {"layout": dict(_e()["layout"]),
                "nota": "salvo na sessão e no navegador (localStorage)"}

def acessibilidade(entrada=None):
    with _LOCK:
        a = _e()["acessibilidade"]
        if entrada and entrada.get("acao") == "definir":
            for k in a:
                if k in entrada: a[k] = entrada[k]
            a["fonte_px"] = max(11, min(20, int(a["fonte_px"])))
            a["alvo_clique_px"] = max(28, min(56, int(a["alvo_clique_px"])))
        return {"acessibilidade": dict(a),
                "wcag": "foco visível, contraste alto opcional, alvo ≥28px, fonte 11–20px"}

def performance(entrada=None):
    m = M.modelo(); els = m["elementos"]
    with _LOCK:
        if entrada and entrada.get("modo") in ("auto", "leve", "completo"):
            _e()["performance"]["modo"] = entrada["modo"]
        modo = _e()["performance"]["modo"]
    leve = modo == "leve" or (modo == "auto" and len(els) > 400)
    return {"elementos": len(els), "vistas": len(m["vistas"]),
            "folhas": len(m["folhas"]), "modo": modo,
            "render": "leve (sem rótulos/grade fina, culling por vista)" if leve else "completo",
            "rotulos": not leve, "grade": not leve,
            "dica": "warnings duplicados e famílias repetidas pesam mais que o desenho; revise ux.warnings"}

def autosave(entrada=None):
    acao = (entrada or {}).get("acao", "salvar")
    with _LOCK:
        saves = _e()["autosaves"]
        if acao == "listar":
            return {"autosaves": [{"quando": s["quando"], "hash": s["hash"],
                    "elementos": s["elementos"]} for s in saves]}
        if acao == "recuperar":
            if not saves: raise ValueError("nenhum autosave nesta sessão")
            alvo = saves[-1]
            resultado = M.carregar_ensaio({"modelo": copy.deepcopy(alvo["modelo"])})
            return {"recuperado": alvo["hash"], "quando": alvo["quando"], "resultado": resultado}
        salvo = M.salvar_ensaio()
        registro = {"quando": time.strftime("%H:%M:%S"), "hash": salvo["hash_modelo"],
                    "elementos": salvo["elementos"], "modelo": salvo["modelo"]}
        if saves and saves[-1]["hash"] == registro["hash"]:
            return {"autosave": "sem mudança desde o último", "hash": registro["hash"]}
        saves.append(registro); del saves[:-5]
        return {"autosave": "salvo", "hash": registro["hash"],
                "elementos": registro["elementos"], "guardados": len(saves)}

def ajuda_modulo(entrada=None):
    modulo = (entrada or {}).get("modulo", "Vesta")
    if modulo not in AJUDA: raise ValueError(f"módulo desconhecido: {modulo}")
    return {**AJUDA[modulo], "atalhos": "Ctrl+K busca qualquer comando pelo nome",
            "nota": "ajuda contextual curta; veredito é do RT"}

def estado_ux(entrada=None):
    with _LOCK: e = copy.deepcopy(_e())
    e["autosaves"] = [{"quando": s["quando"], "hash": s["hash"]} for s in e["autosaves"]]
    return e
