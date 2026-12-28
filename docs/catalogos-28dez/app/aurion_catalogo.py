#!/usr/bin/env python3
"""Catálogo próprio Aurion (28/12/2026) — clean-room.

Famílias paramétricas originais por módulo/disciplina, com metadados
fonte/licença/data obrigatórios, LOD proxy leve × render detalhado,
versionamento com hash, importação IFC/CSV declarada com quarentena,
fabricante só autorizado/CC0 com registro, preço SINAPI só por
UF/regime/data-base exatos e confirmado por RT (ausência nomeada,
outra UF recusada, sem média entre estados), auditoria RT com decisão
vazia e família quebrada detectada/recusada sem clamp.
Nenhuma biblioteca, layout, ícone ou texto de concorrente copiado.
Software é ferramenta; veredito é do profissional habilitado.
"""
import copy, csv, hashlib, io, math, re, threading, unicodedata

MODULOS_17 = ["Vesta", "Lares", "Flora", "Naiade", "Topos", "Vulcano",
              "Jupiter", "Netuno", "Apolo", "Stadium", "Saturno", "Mercurio",
              "Minerva", "Hermes", "Muros", "Normas", "Biblioteca"]
LICENCAS = {"aurion-original", "CC0-1.0", "fabricante-autorizado"}
ORIGENS = {"propria", "cc0", "fabricante"}
SINAPI = {"uf_projeto": "MG", "regime": "sem_desoneracao", "data_base": "2026-11",
          "fonte": "SINAPI CAIXA/IBGE, base ingerida 2026-11",
          "selecao_claude": "54/147", "confirmado_rt": "0/147"}
_LOCK = threading.RLock()

# (nome, categoria, tags, largura, profundidade, altura) — premissas próprias
_SEMENTES = {
 "Vesta": [("Porta de giro madeira", "Porta", "porta giro madeira abertura", .8, .05, 2.1),
           ("Janela de correr alumínio", "Janela", "janela correr ventilacao luz", 1.5, .08, 1.2),
           ("Parede alvenaria vedação", "Parede", "parede alvenaria bloco vedacao", 3.0, .14, 2.8),
           ("Escada reta premissa", "Escada", "escada degrau espelho piso", 1.0, 3.2, 2.8)],
 "Lares": [("Módulo cozinha base", "Marcenaria", "cozinha modulo bancada armario", .8, .6, .9),
           ("Guarda-roupa modular", "Marcenaria", "roupa closet armario modulo", 1.8, .6, 2.4),
           ("Mesa de trabalho", "Mobiliário", "mesa trabalho escritorio", 1.4, .7, .75),
           ("Sofá três lugares", "Mobiliário", "sofa estar assento", 2.1, .9, .85)],
 "Flora": [("Árvore copa média", "Vegetação", "arvore copa sombra plantio", 4.0, 4.0, 5.0),
           ("Canteiro plantio", "Paisagismo", "canteiro plantio forracao", 2.0, 1.0, .4),
           ("Deck réguas madeira", "Paisagismo", "deck madeira piso externo", 3.0, 2.0, .15),
           ("Aspersor irrigação", "Irrigação", "aspersor irrigacao agua jardim", .2, .2, .3)],
 "Naiade": [("Piscina retangular premissa", "Piscina", "piscina agua lamina", 6.0, 3.0, 1.4),
            ("Espelho d'água", "Água", "espelho agua lago ornamental", 3.0, 2.0, .4),
            ("Casa de máquinas piscina", "Equipamento", "bomba filtro piscina maquina", 1.2, 1.0, 1.0),
            ("Cascata parede água", "Água", "cascata queda agua", 1.5, .3, 1.2)],
 "Topos": [("Marco de divisa", "Topografia", "marco divisa lote levantamento", .15, .15, .5),
           ("Ponto cotado terreno", "Topografia", "ponto cota altimetria terreno", .1, .1, .1),
           ("Curva de nível premissa", "Topografia", "curva nivel relevo terreno", 10.0, .05, .05),
           ("Platô movimentação", "Terraplenagem", "plato corte aterro movimentacao", 10.0, 20.0, .5)],
 "Vulcano": [("Pilar concreto premissa", "Estrutura", "pilar concreto estrutura", .3, .3, 3.0),
             ("Viga concreto premissa", "Estrutura", "viga concreto estrutura", 4.0, .2, .5),
             ("Laje maciça premissa", "Estrutura", "laje concreto piso", 4.0, 3.0, .12),
             ("Sapata isolada premissa", "Fundação", "sapata fundacao concreto", 1.2, 1.2, .5)],
 "Jupiter": [("Ponto de luz teto", "Elétrica", "luz luminaria teto ponto", .3, .3, .1),
             ("Tomada parede", "Elétrica", "tomada ponto forca parede", .12, .05, .12),
             ("Quadro distribuição", "Elétrica", "quadro distribuicao disjuntor", .6, .15, .8),
             ("Eletroduto trecho", "Elétrica", "eletroduto conduto fiacao", 3.0, .032, .032)],
 "Netuno": [("Vaso sanitário premissa", "Hidrossanitário", "vaso sanitario bacia banheiro", .4, .65, .4),
            ("Caixa d'água premissa", "Hidráulica", "caixa agua reservatorio", 1.2, 1.2, 1.0),
            ("Ponto água fria", "Hidráulica", "agua fria ponto registro", .1, .1, .1),
            ("Ralo sifonado", "Hidrossanitário", "ralo esgoto dreno banheiro", .15, .15, .1)],
 "Apolo": [("Painel fotovoltaico premissa", "Fotovoltaico", "painel solar fotovoltaico placa", 1.1, .05, 2.0),
           ("Inversor fotovoltaico", "Fotovoltaico", "inversor solar energia", .5, .2, .7),
           ("Estrutura suporte FV", "Fotovoltaico", "suporte painel telhado estrutura", 2.2, 1.1, .4),
           ("String box premissa", "Fotovoltaico", "string box protecao cc", .3, .15, .4)],
 "Stadium": [("Quadra poliesportiva premissa", "Esporte", "quadra esporte jogo piso", 18.0, 9.0, .1),
             ("Tabela basquete premissa", "Esporte", "tabela basquete aro", 1.8, .3, 3.05),
             ("Alambrado quadra", "Esporte", "alambrado cerca quadra", 18.0, .05, 3.0),
             ("Banco reserva esporte", "Esporte", "banco reserva atleta", 3.0, .5, .9)],
 "Saturno": [("Composição orçamento genérica", "Orçamento", "composicao sinapi orcamento custo", 1.0, 1.0, .1),
             ("Insumo orçamento genérico", "Orçamento", "insumo sinapi preco custo", .5, .5, .5),
             ("Curva ABC item", "Orçamento", "abc curva prioridade custo", 1.0, .1, 1.0),
             ("Quantitativo elemento", "Orçamento", "quantitativo medicao levantamento", 1.0, 1.0, 1.0)],
 "Mercurio": [("Marcador clash hard", "Coordenação", "clash interferencia coordenacao", .3, .3, .3),
              ("Marcador clash soft folga", "Coordenação", "clash folga coordenacao", .3, .3, .3),
              ("Tópico revisão federada", "Coordenação", "topico revisao bcf federado", .2, .2, .2),
              ("Fantasma outra disciplina", "Coordenação", "fantasma disciplina referencia", 2.0, .2, 2.8)],
 "Minerva": [("Cartão citação rastreável", "IA auditável", "citacao fonte rastreavel ia", 1.0, .05, .6),
             ("Cartão abstenção sem lastro", "IA auditável", "abstencao sem lastro ia", 1.0, .05, .6),
             ("Proposta assistida revisável", "IA auditável", "proposta revisao aprovacao ia", 1.0, .05, .6),
             ("Registro decisão humana", "IA auditável", "decisao humana registro auditoria", 1.0, .05, .6)],
 "Hermes": [("Pacote entrega documento", "Documentação", "pacote entrega documento revisao", .4, .05, .3),
            ("Balão revisão delta", "Documentação", "revisao delta alteracao folha", .3, .05, .3),
            ("Carimbo revisão folha", "Documentação", "carimbo folha revisao data", .8, .05, .2),
            ("Lista documentos entrega", "Documentação", "lista documentos entrega indice", .6, .05, .8)],
 "Muros": [("Muro alvenaria premissa", "Contenção", "muro alvenaria divisa", 5.0, .2, 2.0),
           ("Muro arrimo conceitual", "Contenção", "arrimo contencao talude conceitual", 5.0, .6, 2.0),
           ("Gradil metálico premissa", "Fechamento", "gradil cerca metalico", 3.0, .05, 1.8),
           ("Portão correr premissa", "Fechamento", "portao correr garagem", 3.0, .08, 2.0)],
 "Normas": [("Folha desenho premissa", "Folha", "folha prancha desenho escala", .84, .01, .594),
            ("Carimbo folha genérico", "Folha", "carimbo selo folha identificacao", .18, .01, .1),
            ("Legenda símbolos folha", "Folha", "legenda simbolos folha", .3, .01, .4),
            ("Escala gráfica folha", "Folha", "escala grafica barra folha", .2, .01, .03)],
 "Biblioteca": [("Tipo família genérico", "Família", "tipo familia variacao parametro", .8, .8, 1.0),
                ("Proxy leve viewport", "LOD", "proxy leve viewport lod desempenho", 1.0, 1.0, 1.0),
                ("Modelo detalhado render", "LOD", "detalhado render lod modelo", 1.0, 1.0, 1.0),
                ("Amostra CC0 Aurion", "Família", "amostra cc0 livre reutilizavel", .6, .6, .6)],
}

def _norm(s):
    return "".join(c for c in unicodedata.normalize("NFKD", str(s or "").lower())
                   if not unicodedata.combining(c))

def _slug(s):
    return re.sub(r"[^a-z0-9]+", "-", _norm(s)).strip("-")

def _hash(obj):
    import json
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()

def _familia(modulo, nome, categoria, tags, larg, prof, alt, i):
    cc0 = nome.startswith("Amostra CC0")
    f = {
        "id": f"{_slug(modulo)}.{_slug(nome)}", "nome": nome, "modulo": modulo,
        "disciplina": modulo, "categoria": categoria, "tags": tags.split(),
        "origem": "cc0" if cc0 else "propria",
        "fabricante": None,
        "parametros": {
            "largura_m": {"padrao": larg, "min": round(larg * .5, 4), "max": round(larg * 1.6, 4), "unidade": "m"},
            "profundidade_m": {"padrao": prof, "min": round(prof * .5, 4), "max": round(prof * 1.6, 4), "unidade": "m"},
            "altura_m": {"padrao": alt, "min": round(alt * .5, 4), "max": round(alt * 1.6, 4), "unidade": "m"}},
        "tipos": ["compacto", "padrao", "amplo"],
        "metadados": {"fonte": "biblioteca própria Aurion, premissa declarada de anteprojeto",
                      "licenca": "CC0-1.0" if cc0 else "aurion-original",
                      "data": "2026-12-28", "autor": "Aurion (original)"},
        "lod": {"proxy_tri": 24, "proxy_kb": 6 + i, "render_tri": 1200 + 400 * i,
                "render_kb": 180 + 60 * i,
                "regra": "proxy leve na viewport; detalhado só no render, mesma GUID/hash"},
        "versao": 1, "historico": [],
        "sinapi": {"codigo": None, "preco": None, "estado": "sem_vinculo",
                   "ausencia": "sem código/preço SINAPI vinculado e confirmado por RT (0/147); preço não inventado"},
        "rt": {"decisao": "", "cobertura": "0/21"},
        "conceitual": "conceitual" in _norm(nome) or "premissa" in _norm(nome),
    }
    f["hash"] = _hash({k: v for k, v in f.items() if k != "hash"})
    return f

def _seed():
    fams = []
    for modulo in MODULOS_17:
        for i, s in enumerate(_SEMENTES[modulo]):
            fams.append(_familia(modulo, *s, i))
    return {f["id"]: f for f in fams}

_ESTADO = {}
def reset_catalogo():
    with _LOCK:
        _ESTADO.clear()
        _ESTADO.update({"familias": _seed(), "favoritos": [], "recentes": [],
                        "quarentena": [], "fabricantes": [], "insercoes": []})
    return {"familias": len(_ESTADO["familias"]), "modulos": MODULOS_17}
reset_catalogo()

def validar_familia(f):
    """Detecta família quebrada; nunca corrige com clamp."""
    erros = []
    if not isinstance(f, dict):
        return {"valida": False, "erros": ["família não é objeto"]}
    for campo in ("id", "nome", "modulo", "categoria", "parametros", "metadados", "lod", "versao"):
        if not f.get(campo):
            erros.append(f"campo obrigatório ausente: {campo}")
    if f.get("modulo") and f["modulo"] not in MODULOS_17:
        erros.append(f"módulo desconhecido: {f['modulo']}")
    meta = f.get("metadados") or {}
    for campo in ("fonte", "licenca", "data"):
        if not str(meta.get(campo) or "").strip():
            erros.append(f"metadado obrigatório ausente: {campo}")
    if meta.get("licenca") and meta["licenca"] not in LICENCAS:
        erros.append(f"licença não permitida/desconhecida: {meta['licenca']}")
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(meta.get("data") or "")):
        erros.append("data de metadado inválida (esperado AAAA-MM-DD)")
    if f.get("origem") not in ORIGENS:
        erros.append(f"origem desconhecida: {f.get('origem')}")
    if f.get("origem") == "fabricante":
        fab = f.get("fabricante") or {}
        if not fab.get("nome") or not fab.get("autorizacao") or not fab.get("registro"):
            erros.append("fabricante sem nome/autorização/registro — recusado")
        if meta.get("licenca") != "fabricante-autorizado":
            erros.append("fabricante exige licença fabricante-autorizado")
    if f.get("origem") == "cc0" and meta.get("licenca") != "CC0-1.0":
        erros.append("origem CC0 exige licença CC0-1.0 registrada")
    if "preco" in f or (f.get("sinapi") or {}).get("preco") is not None:
        erros.append("preço embutido na família recusado — preço só SINAPI por UF/regime/data-base confirmado por RT")
    for nome, p in (f.get("parametros") or {}).items():
        try:
            padrao, mn, mx = float(p["padrao"]), float(p["min"]), float(p["max"])
        except Exception:
            erros.append(f"parâmetro {nome} sem padrão/min/max numéricos"); continue
        if isinstance(p.get("padrao"), bool) or not all(map(math.isfinite, (padrao, mn, mx))):
            erros.append(f"parâmetro {nome} não finito/booleano")
        elif mn > mx:
            erros.append(f"parâmetro {nome}: min maior que max")
        elif not mn <= padrao <= mx:
            erros.append(f"parâmetro {nome}: padrão {padrao} fora da faixa [{mn}, {mx}] — sem clamp, família quebrada")
        if not p.get("unidade"):
            erros.append(f"parâmetro {nome} sem unidade")
    lod = f.get("lod") or {}
    if not (0 < lod.get("proxy_tri", 0) < lod.get("render_tri", 0)):
        erros.append("LOD quebrado: proxy deve ser mais leve que o render")
    if lod.get("proxy_tri", 0) > 240:
        erros.append("proxy pesado demais para viewport (>240 tri declarados)")
    if not isinstance(f.get("versao"), int) or f.get("versao", 0) < 1:
        erros.append("versão inválida")
    if f.get("hash") and f["hash"] != _hash({k: v for k, v in f.items() if k != "hash"}):
        erros.append("hash não confere com o conteúdo — versão adulterada/quebrada")
    return {"valida": not erros, "erros": erros}

def _resumo(f):
    return {"id": f["id"], "nome": f["nome"], "modulo": f["modulo"],
            "disciplina": f["disciplina"], "categoria": f["categoria"],
            "origem": f["origem"], "licenca": f["metadados"]["licenca"],
            "fonte": f["metadados"]["fonte"], "data": f["metadados"]["data"],
            "versao": f["versao"], "hash": f["hash"][:16],
            "proxy_tri": f["lod"]["proxy_tri"], "proxy_kb": f["lod"]["proxy_kb"],
            "render_tri": f["lod"]["render_tri"], "conceitual": f["conceitual"],
            "sinapi_estado": f["sinapi"]["estado"],
            "favorita": f["id"] in _ESTADO["favoritos"],
            "recente": f["id"] in _ESTADO["recentes"],
            "valida": validar_familia(f)["valida"]}

def buscar(entrada=None):
    e = entrada or {}
    consulta = _norm(e.get("consulta", ""))
    tokens = consulta.split()
    peso_max = e.get("peso_max_kb")
    if peso_max is not None and (isinstance(peso_max, bool) or float(peso_max) <= 0):
        raise ValueError("peso_max_kb deve ser positivo")
    achados = []
    for f in _ESTADO["familias"].values():
        if e.get("modulo") and f["modulo"] != e["modulo"]:
            continue
        if e.get("categoria") and _norm(f["categoria"]) != _norm(e["categoria"]):
            continue
        if e.get("licenca") and f["metadados"]["licenca"] != e["licenca"]:
            continue
        if e.get("origem") and f["origem"] != e["origem"]:
            continue
        if peso_max is not None and f["lod"]["proxy_kb"] > float(peso_max):
            continue
        if e.get("somente_favoritos") and f["id"] not in _ESTADO["favoritos"]:
            continue
        texto = _norm(f"{f['nome']} {f['modulo']} {f['categoria']} {' '.join(f['tags'])} {f['id']}")
        palavras = texto.split()
        if tokens and not all(any(p.startswith(t) for p in palavras) or t in texto for t in tokens):
            continue
        pontos = sum(3 if _norm(f["nome"]).startswith(t) else 1 for t in tokens)
        achados.append((pontos, f))
    ordem = e.get("ordem", "relevancia")
    if ordem == "nome":
        achados.sort(key=lambda x: _norm(x[1]["nome"]))
    elif ordem == "peso":
        achados.sort(key=lambda x: x[1]["lod"]["proxy_kb"])
    elif ordem == "relevancia":
        achados.sort(key=lambda x: (-x[0], _norm(x[1]["nome"])))
    else:
        raise ValueError(f"ordem desconhecida: {ordem}; use relevancia/nome/peso")
    limite = min(int(e.get("limite", 60)), 200)
    return {"consulta": e.get("consulta", ""), "total": len(achados),
            "resultados": [_resumo(f) for _, f in achados[:limite]],
            "filtros": {k: e.get(k) for k in ("modulo", "categoria", "licenca", "origem", "peso_max_kb", "somente_favoritos")},
            "favoritos": list(_ESTADO["favoritos"]), "recentes": list(_ESTADO["recentes"]),
            "nota": "busca sem acento por token/prefixo em nome/módulo/categoria/tags; peso é proxy declarado"}

def detalhe(entrada):
    f = _ESTADO["familias"].get((entrada or {}).get("id", ""))
    if not f:
        raise ValueError(f"família desconhecida: {(entrada or {}).get('id')}")
    return {"familia": copy.deepcopy(f), "validacao": validar_familia(f),
            "sinapi": SINAPI, "rt_decisao": ""}

def favorito(entrada):
    fid, acao = entrada.get("id"), entrada.get("acao", "alternar")
    if fid not in _ESTADO["familias"]:
        raise ValueError(f"família desconhecida: {fid}")
    with _LOCK:
        favs = _ESTADO["favoritos"]
        if acao == "adicionar" and fid not in favs: favs.append(fid)
        elif acao == "remover" and fid in favs: favs.remove(fid)
        elif acao == "alternar":
            favs.remove(fid) if fid in favs else favs.append(fid)
        elif acao not in ("adicionar", "remover"):
            raise ValueError(f"ação desconhecida: {acao}")
        return {"favoritos": list(favs), "recentes": list(_ESTADO["recentes"])}

def recentes(entrada=None):
    return {"recentes": [_resumo(_ESTADO["familias"][i]) for i in _ESTADO["recentes"] if i in _ESTADO["familias"]],
            "favoritos": [_resumo(_ESTADO["familias"][i]) for i in _ESTADO["favoritos"] if i in _ESTADO["familias"]]}

def inserir(entrada):
    """Valida e registra inserção; parâmetro fora da faixa recusa sem clamp."""
    fid = entrada.get("id")
    f = _ESTADO["familias"].get(fid)
    if not f:
        raise ValueError(f"família desconhecida: {fid}")
    v = validar_familia(f)
    if not v["valida"]:
        raise ValueError("família quebrada recusada: " + "; ".join(v["erros"]))
    tipo = entrada.get("tipo", "padrao")
    if tipo not in f["tipos"]:
        raise ValueError(f"tipo desconhecido: {tipo}; tipos {f['tipos']}")
    escala = {"compacto": .8, "padrao": 1.0, "amplo": 1.25}[tipo]
    params = {}
    for nome, p in f["parametros"].items():
        valor = entrada.get("parametros", {}).get(nome, round(p["padrao"] * escala, 4))
        if isinstance(valor, bool) or not math.isfinite(float(valor)):
            raise ValueError(f"parâmetro {nome} inválido: {valor}")
        if not p["min"] <= float(valor) <= p["max"]:
            raise ValueError(f"parâmetro {nome}={valor} fora da faixa [{p['min']}, {p['max']}] {p['unidade']} — recusado sem clamp")
        params[nome] = float(valor)
    with _LOCK:
        _ESTADO["recentes"] = [fid] + [r for r in _ESTADO["recentes"] if r != fid]
        _ESTADO["recentes"] = _ESTADO["recentes"][:12]
        registro = {"familia": fid, "nome": f["nome"], "modulo": f["modulo"], "tipo": tipo,
                    "parametros": params, "versao": f["versao"], "hash": f["hash"][:16],
                    "lod_usado": "proxy", "proxy_tri": f["lod"]["proxy_tri"],
                    "x_m": float(entrada.get("x_m", 2.5)), "y_m": float(entrada.get("y_m", 3.0)),
                    "rt_decisao": ""}
        _ESTADO["insercoes"].append(registro)
    return {"insercao": registro, "recentes": list(_ESTADO["recentes"]),
            "nota": "instância usa proxy leve na viewport; render detalhado é LOD separado, mesma versão/hash"}

def nova_versao(entrada):
    fid = entrada.get("id")
    with _LOCK:
        f = _ESTADO["familias"].get(fid)
        if not f:
            raise ValueError(f"família desconhecida: {fid}")
        if entrada.get("base_hash") and entrada["base_hash"] not in (f["hash"], f["hash"][:16]):
            raise PermissionError(f"conflito de versão: base {entrada['base_hash']} != atual {f['hash'][:16]} — recarregue antes de versionar")
        nova = copy.deepcopy(f)
        for nome, valor in (entrada.get("parametros") or {}).items():
            if nome not in nova["parametros"]:
                raise ValueError(f"parâmetro desconhecido: {nome}")
            p = nova["parametros"][nome]
            if isinstance(valor, bool) or not math.isfinite(float(valor)) or not p["min"] <= float(valor) <= p["max"]:
                raise ValueError(f"novo padrão {nome}={valor} fora da faixa [{p['min']}, {p['max']}] — sem clamp")
            p["padrao"] = float(valor)
        nova["historico"] = f["historico"] + [{"versao": f["versao"], "hash": f["hash"][:16]}]
        nova["versao"] = f["versao"] + 1
        nova["hash"] = _hash({k: v for k, v in nova.items() if k != "hash"})
        v = validar_familia(nova)
        if not v["valida"]:
            raise ValueError("nova versão quebrada recusada: " + "; ".join(v["erros"]))
        _ESTADO["familias"][fid] = nova
        return {"id": fid, "versao_anterior": f["versao"], "versao": nova["versao"],
                "hash_anterior": f["hash"][:16], "hash": nova["hash"][:16],
                "historico": nova["historico"]}

def auditar(entrada=None):
    """Auditoria RT: lista estado, decisão sempre vazia (quem decide é o RT)."""
    quebradas = [{"id": f["id"], "erros": validar_familia(f)["erros"]}
                 for f in _ESTADO["familias"].values() if not validar_familia(f)["valida"]]
    return {"familias": len(_ESTADO["familias"]), "modulos": len(MODULOS_17),
            "por_modulo": {m: sum(1 for f in _ESTADO["familias"].values() if f["modulo"] == m) for m in MODULOS_17},
            "quebradas": quebradas, "quarentena": len(_ESTADO["quarentena"]),
            "fabricantes_autorizados": len(_ESTADO["fabricantes"]),
            "sinapi": SINAPI, "rt": {"decisao": "", "cobertura": "0/21",
            "nota": "decisão vazia: auditoria do RT, software não aprova"},
            "selo_prefeitura": "NÃO APROVADO"}

def preco_sinapi(entrada):
    """Preço só com linha exata UF/regime/data-base e confirmação RT."""
    e = entrada or {}
    uf = str(e.get("uf", SINAPI["uf_projeto"])).upper()
    regime = e.get("regime", SINAPI["regime"])
    data_base = e.get("data_base", SINAPI["data_base"])
    if uf != SINAPI["uf_projeto"]:
        raise ValueError(f"outra UF recusada: projeto é {SINAPI['uf_projeto']}, pedido {uf} — sem média entre estados")
    if regime != SINAPI["regime"] or data_base != SINAPI["data_base"]:
        raise ValueError(f"regime/data-base divergentes recusados: projeto {SINAPI['regime']}/{SINAPI['data_base']}, pedido {regime}/{data_base}")
    fid = e.get("id")
    if fid and fid not in _ESTADO["familias"]:
        raise ValueError(f"família desconhecida: {fid}")
    linhas = e.get("linhas") or []
    for linha in linhas:
        if str(linha.get("uf", "")).upper() != uf:
            raise ValueError(f"linha SINAPI de outra UF recusada: {linha.get('uf')} != {uf}")
        if linha.get("regime") != regime or linha.get("data_base") != data_base:
            raise ValueError("linha SINAPI com regime/data-base divergentes recusada")
        if not linha.get("fonte") or linha.get("preco") is None or not linha.get("codigo"):
            raise ValueError("linha SINAPI sem código/preço/fonte recusada")
    confirmadas = [l for l in linhas if l.get("confirmado_rt") is True]
    if not confirmadas:
        return {"preco": None, "estado": "ausencia_nomeada", "uf": uf, "regime": regime,
                "data_base": data_base, "familia": fid,
                "ausencia": "sem preço SINAPI confirmado por RT para esta família/UF/regime/data-base (confirmado 0/147, seleção Muse 54/147 em quarentena); preço não inventado nem emprestado de outra UF"}
    linha = confirmadas[0]
    return {"preco": float(linha["preco"]), "codigo": linha["codigo"], "uf": uf,
            "regime": regime, "data_base": data_base, "fonte": linha["fonte"],
            "estado": "confirmado_rt", "familia": fid}

def registrar_fabricante(entrada):
    e = entrada or {}
    nome, autorizacao = str(e.get("nome") or "").strip(), str(e.get("autorizacao") or "").strip()
    licenca, fonte, data = e.get("licenca"), str(e.get("fonte") or "").strip(), str(e.get("data") or "").strip()
    if licenca == "CC0-1.0":
        pass  # CC0 dispensa autorização, mas exige fonte/data abaixo
    elif not autorizacao:
        raise ValueError("fabricante sem autorização registrada recusado — só autorizado ou CC0")
    if licenca not in ("fabricante-autorizado", "CC0-1.0"):
        raise ValueError(f"licença de fabricante não permitida: {licenca}")
    if not nome or not fonte or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", data):
        raise ValueError("fabricante exige nome, fonte e data AAAA-MM-DD")
    registro = {"nome": nome, "autorizacao": autorizacao or "CC0 (dispensa autorização)",
                "licenca": licenca, "fonte": fonte, "data": data,
                "registro": _hash({"nome": nome, "fonte": fonte, "data": data})[:16]}
    with _LOCK:
        _ESTADO["fabricantes"].append(registro)
    return {"fabricante": registro, "total": len(_ESTADO["fabricantes"])}

def _quarentenar(itens, formato, meta):
    with _LOCK:
        for item in itens:
            item = {**item, "formato": formato, "metadados_importacao": meta,
                    "estado": "quarentena", "rt_decisao": ""}
            _ESTADO["quarentena"].append(item)
        return {"formato": formato, "quarentena_total": len(_ESTADO["quarentena"]),
                "itens": itens, "nota": "importado não entra no catálogo: quarentena até metadados/licença conferidos e decisão RT (vazia)"}

def importar_csv(entrada):
    e = entrada or {}
    meta = {"fonte": e.get("fonte", ""), "licenca": e.get("licenca", ""), "data": e.get("data", "")}
    texto = str(e.get("texto") or "")
    if not texto.strip():
        raise ValueError("CSV vazio recusado")
    leitor = csv.DictReader(io.StringIO(texto), delimiter=";" if ";" in texto.splitlines()[0] else ",")
    if not leitor.fieldnames or "nome" not in [c.strip().lower() for c in leitor.fieldnames]:
        raise ValueError("CSV exige cabeçalho com nome;modulo;categoria (declarado)")
    itens, recusados = [], []
    for i, linha in enumerate(leitor, 2):
        linha = {(k or "").strip().lower(): (v or "").strip() for k, v in linha.items()}
        if linha.get("modulo") not in MODULOS_17 or not linha.get("nome"):
            recusados.append({"linha": i, "motivo": f"nome/módulo inválidos: {linha.get('nome')}/{linha.get('modulo')}"})
            continue
        itens.append({"nome": linha["nome"], "modulo": linha["modulo"],
                      "categoria": linha.get("categoria") or "Importada"})
    if not itens:
        raise ValueError(f"nenhuma linha válida no CSV; recusadas: {recusados}")
    r = _quarentenar(itens, "CSV declarado", meta)
    r["recusados"] = recusados
    return r

def importar_ifc(entrada):
    e = entrada or {}
    meta = {"fonte": e.get("fonte", ""), "licenca": e.get("licenca", ""), "data": e.get("data", "")}
    texto = str(e.get("texto") or "")
    if "ISO-10303-21" not in texto and "IFC" not in texto.upper():
        raise ValueError("IFC declarado exige cabeçalho STEP ISO-10303-21 ou entidades IFC")
    itens = []
    for m in re.finditer(r"#\d+\s*=\s*(IFC[A-Z]+)\s*\(([^;]*)\)\s*;", texto, re.I):
        entidade, args = m.group(1).upper(), m.group(2)
        nome = re.search(r"'([^']{2,80})'", args)
        if entidade in ("IFCPROJECT", "IFCOWNERHISTORY", "IFCSIUNIT", "IFCUNITASSIGNMENT"):
            continue
        itens.append({"nome": nome.group(1) if nome else entidade.title(),
                      "entidade_ifc": entidade, "modulo": "Biblioteca", "categoria": "Importada IFC"})
    if not itens:
        raise ValueError("nenhuma entidade IFC de objeto encontrada no texto declarado")
    return _quarentenar(itens, "IFC declarado (subconjunto de entidades)", meta)

def promover_quarentena(entrada):
    """Promove só com metadados completos + licença permitida; RT segue vazio."""
    e = entrada or {}
    with _LOCK:
        if not _ESTADO["quarentena"]:
            raise ValueError("quarentena vazia — importe IFC/CSV antes")
        idx = int(e.get("indice", 0))
        if not 0 <= idx < len(_ESTADO["quarentena"]):
            raise ValueError(f"índice de quarentena inválido: {idx}")
        item = _ESTADO["quarentena"][idx]
        meta = {**item["metadados_importacao"],
                **{k: e[k] for k in ("fonte", "licenca", "data") if e.get(k)}}
        if not meta.get("fonte") or meta.get("licenca") not in LICENCAS or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(meta.get("data") or "")):
            raise ValueError(f"promoção recusada: metadados incompletos/licença não permitida {meta} — segue em quarentena")
        if meta["licenca"] == "fabricante-autorizado" and not any(
                fab["nome"] == e.get("fabricante") for fab in _ESTADO["fabricantes"]):
            raise ValueError("promoção de fabricante recusada: fabricante não registrado/autorizado")
        f = _familia(item["modulo"], item["nome"], item["categoria"], "importada quarentena promovida", .8, .6, 1.0, 0)
        f["metadados"] = {**meta, "autor": e.get("fabricante") or "importação declarada"}
        f["origem"] = "cc0" if meta["licenca"] == "CC0-1.0" else ("fabricante" if meta["licenca"] == "fabricante-autorizado" else "propria")
        if f["origem"] == "fabricante":
            fab = next(x for x in _ESTADO["fabricantes"] if x["nome"] == e.get("fabricante"))
            f["fabricante"] = fab
        f["hash"] = _hash({k: v for k, v in f.items() if k != "hash"})
        v = validar_familia(f)
        if not v["valida"]:
            raise ValueError("promoção recusada, família quebrada: " + "; ".join(v["erros"]))
        if f["id"] in _ESTADO["familias"]:
            raise PermissionError(f"família já existe no catálogo: {f['id']} — versione em vez de duplicar")
        _ESTADO["familias"][f["id"]] = f
        _ESTADO["quarentena"].pop(idx)
        return {"promovida": _resumo(f), "quarentena_restante": len(_ESTADO["quarentena"]),
                "rt_decisao": ""}

def exportar(entrada=None):
    formato = (entrada or {}).get("formato", "csv")
    fams = sorted(_ESTADO["familias"].values(), key=lambda f: (f["modulo"], f["nome"]))
    if formato == "csv":
        saida = io.StringIO()
        w = csv.writer(saida, delimiter=";")
        w.writerow(["id", "nome", "modulo", "categoria", "licenca", "fonte", "data", "versao", "hash", "proxy_tri", "render_tri", "sinapi_estado"])
        for f in fams:
            w.writerow([f["id"], f["nome"], f["modulo"], f["categoria"], f["metadados"]["licenca"],
                        f["metadados"]["fonte"], f["metadados"]["data"], f["versao"], f["hash"][:16],
                        f["lod"]["proxy_tri"], f["lod"]["render_tri"], f["sinapi"]["estado"]])
        texto = saida.getvalue()
    elif formato == "ifc":
        linhas = ["ISO-10303-21;", "HEADER;",
                  "FILE_DESCRIPTION(('Aurion catalogo declarado'),'2;1');",
                  "FILE_NAME('aurion-catalogo.ifc','2026-12-28',('Aurion'),(''),'','','');",
                  "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;"]
        for i, f in enumerate(fams, 1):
            nome = f["nome"].replace("'", "")
            linhas.append(f"#{i}=IFCBUILDINGELEMENTPROXY('{f['hash'][:22]}',$,'{nome}',$,'{f['modulo']}/{f['categoria']} v{f['versao']} licenca {f['metadados']['licenca']}',$,$,$);")
        linhas += ["ENDSEC;", "END-ISO-10303-21;"]
        texto = "\n".join(linhas)
    else:
        raise ValueError(f"formato desconhecido: {formato}; use csv/ifc")
    return {"formato": formato, "familias": len(fams), "texto": texto,
            "hash": _hash(texto)[:16],
            "nota": "exportação declarada do catálogo próprio; IFC é subconjunto de entidades, não certificação buildingSMART"}

def validar_externa(entrada):
    """Valida família candidata (ex.: importada/quebrada) sem inseri-la."""
    f = (entrada or {}).get("familia")
    if f is None:
        # ensaio: monta candidata quebrada declarada para a tela demonstrar recusa
        f = copy.deepcopy(next(iter(_ESTADO["familias"].values())))
        f["parametros"]["largura_m"]["padrao"] = 99.0
        f["metadados"]["licenca"] = ""
        f.pop("hash", None)
    v = validar_familia(f)
    return {"valida": v["valida"], "erros": v["erros"],
            "decisao": "recusada sem clamp" if not v["valida"] else "apta a quarentena/auditoria RT"}

COMANDOS_CATALOGO = {
    "buscar": buscar, "detalhe": detalhe, "favorito": favorito,
    "recentes": recentes, "inserir": inserir, "nova-versao": nova_versao,
    "auditar": auditar, "preco-sinapi": preco_sinapi,
    "registrar-fabricante": registrar_fabricante, "importar-csv": importar_csv,
    "importar-ifc": importar_ifc, "promover-quarentena": promover_quarentena,
    "exportar": exportar, "validar-externa": validar_externa,
    "reset": lambda e=None: reset_catalogo(),
}
