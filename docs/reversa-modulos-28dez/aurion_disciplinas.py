#!/usr/bin/env python3
"""Ferramentas paramétricas por disciplina (28/12/2026), clean-room.

Equivalência funcional genérica aos concorrentes de cada disciplina, sem
copiar código/texto/ícones/layout/famílias. Toda ferramenta: elemento
paramétrico + norma de referência citada (tabelas pagas não reproduzidas)
+ cálculo com premissa declarada + recusa sem clamp fora da faixa.
Veredito é do profissional habilitado (RT)."""
import hashlib, json, math

def _h(o): return hashlib.sha256(json.dumps(o, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]
def _pos(e, k, padrao):
    v = float(e.get(k, padrao))
    if v <= 0: raise ValueError(f"{k} deve ser positivo; sem clamp")
    return v
def _base(modulo, elemento, norma, premissas, resultado, integracao):
    return {"modulo": modulo, "elemento_parametrico": elemento,
            "norma_referencia": norma, "premissas_declaradas": premissas,
            "resultado": resultado, "integracao": integracao,
            "selo_rt": "", "veredito": "RT confirma; software é ferramenta",
            "hash": _h([modulo, elemento, resultado])}

# ---------- Jupiter: projeto elétrico completo tipo fluxo AltoQi ----------
# Capacidade de condução ensaio (método/premissa declarados, RT confirma tabela)
_AMP = [(1.5, 15.5), (2.5, 21), (4, 28), (6, 36), (10, 50), (16, 68),
        (25, 89), (35, 110), (50, 134), (70, 171), (95, 207)]
def jupiter_eletrico(e):
    e = e or {}
    circuitos_in = e.get("circuitos") or [
        {"nome": "Iluminação térreo", "potencia_w": 1200, "tensao_v": 127, "comprimento_m": 28, "fator_potencia": 0.95, "tipo": "iluminacao"},
        {"nome": "Tomadas cozinha", "potencia_w": 3500, "tensao_v": 127, "comprimento_m": 18, "fator_potencia": 0.95, "tipo": "tomada"},
        {"nome": "Chuveiro", "potencia_w": 5500, "tensao_v": 220, "comprimento_m": 12, "fator_potencia": 1.0, "tipo": "especial"},
        {"nome": "Ar-condicionado", "potencia_w": 2600, "tensao_v": 220, "comprimento_m": 20, "fator_potencia": 0.92, "tipo": "especial"}]
    fd = float(e.get("fator_demanda", 0.85))
    if not 0 < fd <= 1: raise ValueError("fator_demanda fora de (0,1]; sem clamp")
    queda_max = float(e.get("queda_max_pct", 4.0))
    rho = float(e.get("resistividade_ohm_mm2_m", 0.0178))  # cobre, premissa
    circuitos, total_w = [], 0.0
    for c in circuitos_in:
        p = _pos(c, "potencia_w", 0); v = _pos(c, "tensao_v", 0)
        comp = _pos(c, "comprimento_m", 0); fp = float(c.get("fator_potencia", 0.95))
        if not 0 < fp <= 1: raise ValueError("fator_potencia fora de (0,1]; sem clamp")
        ib = p / (v * fp)
        minimo = 1.5 if c.get("tipo") == "iluminacao" else 2.5
        escolhido = None
        for secao, amp in _AMP:
            if secao < minimo: continue
            queda = 100 * 2 * rho * comp * ib / (secao * v)
            if amp >= ib and queda <= queda_max:
                escolhido = (secao, amp, queda); break
        if not escolhido:
            raise ValueError(f"circuito {c.get('nome')}: nenhuma seção até 95mm² atende corrente/queda declaradas; sem clamp")
        secao, amp, queda = escolhido
        disj = next((d for d in [10, 16, 20, 25, 32, 40, 50, 63, 80, 100] if ib <= d <= amp), None)
        if disj is None: raise ValueError(f"circuito {c.get('nome')}: sem disjuntor coordenado Ib<=In<=Iz; sem clamp")
        # eletroduto: ocupação ensaio 40% premissa, cabo Ø aprox por seção
        area_cabos = 3 * math.pi * (math.sqrt(secao) * 1.9) ** 2 / 4
        eletro = next(d for d in [20, 25, 32, 40, 50, 60] if area_cabos <= 0.40 * math.pi * d * d / 4)
        total_w += p
        circuitos.append({"nome": c.get("nome"), "potencia_w": p, "tensao_v": v,
            "corrente_projeto_a": round(ib, 2), "condutor_mm2": secao,
            "capacidade_ensaio_a": amp, "queda_tensao_pct": round(queda, 2),
            "disjuntor_a": disj, "eletroduto_mm": eletro,
            "comprimento_condutor_m": round(3 * comp, 1)})
    demanda_w = total_w * fd
    entrada_a = demanda_w / (float(e.get("tensao_entrada_v", 220)) * 0.95)
    return _base("Jupiter",
        {"familia": "Quadro de distribuição paramétrico", "circuitos": len(circuitos),
         "parametros": ["potencia_w", "tensao_v", "comprimento_m", "fator_potencia", "tipo"]},
        "ABNT NBR 5410 (referência; tabelas pagas não reproduzidas) + NBR 5419 SPDA quando aplicável",
        {"fator_demanda": fd, "queda_max_pct": queda_max, "resistividade_cobre": rho,
         "capacidade_conducao": "tabela de ensaio declarada; RT confirma método/instalação",
         "secao_minima": "1,5mm² iluminação / 2,5mm² força (premissa declarada)"},
        {"circuitos": circuitos, "potencia_instalada_w": total_w,
         "demanda_w": round(demanda_w, 1), "corrente_entrada_a": round(entrada_a, 2),
         "quadro": {"vias": len(circuitos) + 4, "reserva_vias": 4},
         "lista_material": {"condutor_total_m": round(sum(c["comprimento_condutor_m"] for c in circuitos), 1),
                            "disjuntores": [c["disjuntor_a"] for c in circuitos]}},
        {"Vesta": "pontos por ambiente", "Apolo": "geração FV entra no quadro",
         "Saturno": "quantitativo SINAPI por UF", "Normas": "diagrama unifilar/folha",
         "Mercurio": "clash eletroduto × estrutura/hidráulica"})

# ---------- demais módulos: uma ferramenta profunda cada ----------
def vesta_ambiente(e):
    e = e or {}; larg = _pos(e, "largura_m", 4); prof = _pos(e, "profundidade_m", 5)
    pe = _pos(e, "pe_direito_m", 2.8); janela = float(e.get("area_janela_m2", 3.0))
    if janela < 0: raise ValueError("area_janela negativa; sem clamp")
    area = larg * prof; req = area / float(e.get("divisor_iluminacao", 6))
    return _base("Vesta", {"familia": "Ambiente paramétrico", "largura_m": larg, "profundidade_m": prof},
        "Código de obras municipal carregado pelo usuário + NBR 15575 desempenho (referência)",
        {"divisor_iluminacao": e.get("divisor_iluminacao", 6), "fonte": "premissa declarada; RT confirma lei local"},
        {"area_m2": round(area, 2), "volume_m3": round(area * pe, 2),
         "perimetro_m": round(2 * (larg + prof), 2), "janela_requerida_m2": round(req, 2),
         "janela_atende_premissa": janela >= req},
        {"Jupiter": "pontos por área", "Netuno": "pontos hidráulicos", "Saturno": "área p/ orçamento"})

def lares_mobiliario(e):
    e = e or {}; larg = _pos(e, "largura_m", 3.6); prof = _pos(e, "profundidade_m", 4.2)
    modulos = int(e.get("modulos_planejados", 6))
    if modulos < 1: raise ValueError("modulos <1; sem clamp")
    return _base("Lares", {"familia": "Cozinha planejada paramétrica", "modulos": modulos},
        "NBR 15575 / ergonomia premissa declarada",
        {"circulacao_min_m": e.get("circulacao_min_m", 0.9)},
        {"area_m2": round(larg * prof, 2), "bancada_linear_m": round(larg, 2),
         "pecas_corte_ensaio": modulos * 12, "circulacao_m": round(prof - 1.2, 2)},
        {"Saturno": "corte/chapa quantitativo", "Jupiter": "tomadas bancada", "Netuno": "ponto água/esgoto"})

def flora_canteiro(e):
    e = e or {}; area = _pos(e, "area_m2", 24); espac = _pos(e, "espacamento_m", 0.6)
    plantas = math.floor(area / (espac * espac))
    return _base("Flora", {"familia": "Canteiro paramétrico", "area_m2": area, "espacamento_m": espac},
        "Premissa paisagística declarada; espécie/catálogo com fonte e data",
        {"densidade": "malha quadrada declarada", "permeavel": True},
        {"plantas": plantas, "terra_m3": round(area * float(e.get("profundidade_terra_m", 0.3)), 2),
         "agua_irrigacao_l_dia": round(area * float(e.get("lamina_mm_dia", 5)), 1)},
        {"Netuno": "irrigação", "Topos": "permeabilidade/zoneamento", "Saturno": "quantitativo"})

def naiade_piscina(e):
    e = e or {}; larg = _pos(e, "largura_m", 4); comp = _pos(e, "comprimento_m", 8)
    prof = _pos(e, "profundidade_m", 1.4); vol = larg * comp * prof
    renov = _pos(e, "renovacao_h", 6)
    return _base("Naiade", {"familia": "Piscina paramétrica", "largura_m": larg, "comprimento_m": comp, "profundidade_m": prof},
        "ABNT NBR 10339 piscina (referência)",
        {"renovacao_h": renov, "fonte": "premissa declarada; RT confirma"},
        {"volume_m3": round(vol, 2), "vazao_filtro_m3_h": round(vol / renov, 2),
         "area_espelho_m2": round(larg * comp, 2), "carga_agua_kg": round(vol * 1000)},
        {"Vulcano": "carga", "Netuno": "casa de máquinas", "Jupiter": "bomba/iluminação", "Saturno": "quantitativo"})

def topos_terraplenagem(e):
    e = e or {}; area = _pos(e, "area_m2", 300); corte = float(e.get("corte_m3", 32.96))
    aterro = float(e.get("aterro_m3", 14.14)); emp = float(e.get("empolamento_pct", 25))
    if min(corte, aterro) < 0 or emp < 0: raise ValueError("volumes/empolamento negativos; sem clamp")
    return _base("Topos", {"familia": "Plataforma/terraplenagem paramétrica", "area_m2": area},
        "Levantamento do usuário/RT; OSM só referência ODbL",
        {"empolamento_pct": emp, "fonte": "premissa declarada"},
        {"corte_m3": corte, "aterro_m3": aterro, "balanco_m3": round(corte - aterro, 2),
         "transporte_solto_m3": round(max(corte - aterro, 0) * (1 + emp / 100), 2)},
        {"Vesta": "implantação", "Flora": "taludes/vegetação", "Saturno": "quantitativo"})

def vulcano_viga(e):
    e = e or {}; vao = _pos(e, "vao_m", 5); q = _pos(e, "carga_kn_m", 18)
    b = _pos(e, "largura_m", 0.2); h = _pos(e, "altura_m", 0.5)
    m = q * vao ** 2 / 8; v = q * vao / 2
    # armadura ensaio: As = M/(0,9*d*fyd), fyd premissa declarada
    d = h - 0.04; fyd = float(e.get("fyd_mpa", 435)) * 1000  # kN/m2
    as_cm2 = m / (0.9 * d * fyd) * 10000
    return _base("Vulcano", {"familia": "Viga paramétrica", "vao_m": vao, "secao_m": [b, h]},
        "ABNT NBR 6118 (referência; verificação completa é do RT)",
        {"carga_kn_m": q, "fyd_mpa": e.get("fyd_mpa", 435), "cobrimento_m": 0.04},
        {"momento_knm": round(m, 2), "cortante_kn": round(v, 2),
         "aco_ensaio_cm2": round(as_cm2, 2), "concreto_m3": round(b * h * vao, 3),
         "forma_m2": round((2 * h + b) * vao, 2)},
        {"Vesta": "eixos/vãos", "Saturno": "concreto/aço/forma SINAPI por UF", "Mercurio": "clash MEP"})

def netuno_hidraulico(e):
    e = e or {}; pessoas = int(e.get("pessoas", 8)); consumo = _pos(e, "consumo_l_pessoa_dia", 200)
    dias = _pos(e, "autonomia_dias", 2); diario = pessoas * consumo
    return _base("Netuno", {"familia": "Reservatório/rede paramétrica", "pessoas": pessoas},
        "ABNT NBR 5626 / 8160 / 10844 (referência)",
        {"consumo_l_pessoa_dia": consumo, "autonomia_dias": dias},
        {"consumo_diario_l": diario, "reserva_l": round(diario * dias),
         "caixa_adotada_l": next(c for c in [500, 750, 1000, 1500, 2000, 3000, 5000, 10000] if c >= diario * dias)},
        {"Vesta": "ambientes molhados", "Vulcano": "carga reservatório", "Saturno": "quantitativo"})

def apolo_fotovoltaico(e):
    e = e or {}; kwp = _pos(e, "potencia_kwp", 5.5); irr = _pos(e, "irradiacao_kwh_m2_dia", 5.2)
    pr = float(e.get("performance_ratio", 0.8))
    if not 0 < pr <= 1: raise ValueError("PR fora de (0,1]; sem clamp")
    if not e.get("fonte_irradiacao"): raise ValueError("fonte_irradiacao obrigatória; sem inventar geração")
    return _base("Apolo", {"familia": "Arranjo FV paramétrico", "potencia_kwp": kwp},
        "NBR 16690 / 16274 (referência); norte verdadeiro do projeto",
        {"irradiacao": irr, "fonte_irradiacao": e["fonte_irradiacao"], "pr": pr},
        {"geracao_dia_kwh": round(kwp * irr * pr, 2), "geracao_mes_kwh": round(kwp * irr * pr * 30, 1),
         "modulos_550w": math.ceil(kwp * 1000 / 550), "area_ensaio_m2": round(kwp * 5.5, 1)},
        {"Jupiter": "inversor/quadro", "Vesta": "telhado/rufos clash", "Saturno": "quantitativo"})

def stadium_quadra(e):
    e = e or {}; larg = _pos(e, "largura_m", 20); comp = _pos(e, "comprimento_m", 40)
    return _base("Stadium", {"familia": "Quadra paramétrica", "largura_m": larg, "comprimento_m": comp},
        "Dimensões de fonte pública declarada por modalidade; RT confirma federação",
        {"modalidade": e.get("modalidade", "futsal ensaio")},
        {"area_m2": round(larg * comp, 2), "perimetro_cerca_m": round(2 * (larg + comp), 2),
         "drenagem_q_l_s_ensaio": round(0.9 * 150 * larg * comp / 3600, 2)},
        {"Topos": "platô/drenagem", "Jupiter": "iluminação", "Flora": "entorno", "Saturno": "quantitativo"})

def saturno_orcamento(e):
    e = e or {}; uf = e.get("uf", "MG"); itens = e.get("itens") or [
        {"descricao": "Parede alvenaria ensaio", "quantidade": 98.24, "unidade": "m2", "preco_unitario": 96.54, "composicao": "103324"}]
    if len(uf) != 2: raise ValueError("UF obrigatória; SINAPI sempre por estado, sem média")
    total = 0.0; linhas = []
    for i in itens:
        q = _pos(i, "quantidade", 0)
        if i.get("preco_unitario") is None:
            linhas.append({**i, "subtotal": None, "ausencia": "preço ausente fora do total"}); continue
        sub = q * float(i["preco_unitario"]); total += sub
        linhas.append({**i, "subtotal": round(sub, 2)})
    bdi = e.get("bdi_pct")
    return _base("Saturno", {"familia": "Orçamento paramétrico SINAPI por UF", "uf": uf},
        "SINAPI CAIXA/IBGE por estado; regime/data-base declarados",
        {"uf": uf, "regime": e.get("regime", "sem desoneração"), "base": e.get("base", "2026-11"),
         "bdi": "declarado pelo usuário/RT" if bdi is not None else "ausente"},
        {"linhas": linhas, "total_sem_bdi": round(total, 2),
         "total_com_bdi": round(total * (1 + float(bdi) / 100), 2) if bdi is not None else None,
         "confirmado_rt": "0/147"},
        {"Todas": "quantitativos federados", "Normas": "planilha auditoria RT"})

def mercurio_clash(e):
    e = e or {}; pares = e.get("pares") or [
        {"a": "Viga V-12", "b": "Esgoto Ø100", "distancia_m": 0.0},
        {"a": "Eletroduto", "b": "Tubo AF", "distancia_m": 0.08}]
    folga = float(e.get("folga_min_m", 0.05))
    achados = [{**p, "tipo": "hard" if p["distancia_m"] <= 0 else "soft-clearance"}
               for p in pares if float(p["distancia_m"]) < folga]
    return _base("Mercurio", {"familia": "Coordenação/clash paramétrico", "pares": len(pares)},
        "Coordenação federada; mitigação sugerida, nunca automática",
        {"folga_min_m": folga},
        {"achados": achados, "total": len(achados), "topicos_bcf": len(achados)},
        {"Todas": "modelo federado mesmo GUID", "Normas": "relatório coordenação"})

def minerva_consulta(e):
    e = e or {}; pergunta = (e.get("pergunta") or "").strip()
    if not pergunta: raise ValueError("pergunta vazia; abstenção nomeada")
    return _base("Minerva", {"familia": "Copiloto IA do módulo", "avatar": "robô de coração aceso âmbar"},
        "Corpus público conferido; citação rastreável ou abstenção",
        {"corpus": e.get("corpus", "ensaio declarado"), "treino": "preparação noturna Colab/Oracle Always Free"},
        {"pergunta": pergunta, "resposta": "abstém-se sem trecho conferido no corpus de ensaio",
         "citacoes": [], "confianca": "sem lastro suficiente"},
        {"Normas": "fontes citadas", "Todas": "auxilia RT, não assina"})

def hermes_comunicacao(e):
    e = e or {}; destinatarios = int(e.get("destinatarios", 3))
    if destinatarios < 1: raise ValueError("destinatarios <1; sem clamp")
    return _base("Hermes", {"familia": "Comunicação/entrega paramétrica", "destinatarios": destinatarios},
        "Consentimento e canal conhecido; nada envia sem aprovação exata",
        {"canal": e.get("canal", "a definir pelo dono")},
        {"pacote": "pronto para aprovação", "enviado": False, "destinatarios": destinatarios},
        {"Normas": "documentos do pacote", "Mercurio": "revisões/BCF"})

def muros_contencao(e):
    e = e or {}; altura = _pos(e, "altura_m", 2.0); comp = _pos(e, "comprimento_m", 10)
    ka = float(e.get("ka", 0.33)); gama = float(e.get("gama_kn_m3", 18))
    empuxo = 0.5 * ka * gama * altura ** 2
    return _base("Muros", {"familia": "Muro de contenção paramétrico", "altura_m": altura, "comprimento_m": comp},
        "NBR 11682 / sondagem do RT (referência); sem sondagem, ensaio declarado",
        {"ka": ka, "gama_kn_m3": gama, "sondagem": e.get("sondagem", "ausente declarada")},
        {"empuxo_kn_m": round(empuxo, 2), "momento_tombamento_knm_m": round(empuxo * altura / 3, 2),
         "area_face_m2": round(altura * comp, 2)},
        {"Topos": "talude/drenagem", "Vulcano": "verificação RT", "Saturno": "quantitativo"})

def normas_folha(e):
    e = e or {}; folhas = int(e.get("folhas", 10))
    if folhas < 1: raise ValueError("folhas <1; sem clamp")
    return _base("Normas", {"familia": "Folha/selo paramétrico", "folhas": folhas},
        "ABNT NBR 16752 / 6492 desenho técnico (referência); selo municipal genérico",
        {"formato": e.get("formato", "A1"), "escala": e.get("escala", "1:100")},
        {"folhas": folhas, "selo_rt": "", "prefeitura": "NÃO APROVADO",
         "lista_folhas_hash": _h(folhas)},
        {"Todas": "vistas/tabelas mesmo GUID", "Saturno": "quantitativo na folha"})

def biblioteca_familia(e):
    e = e or {}; nome = e.get("familia", "Porta madeira")
    tipos = e.get("tipos") or ["70×210", "80×210", "90×210"]
    return _base("Biblioteca", {"familia": nome, "tipos": tipos,
        "parametros_tipo": ["largura_m", "altura_m", "material"],
        "parametros_instancia": ["nivel", "fase", "opcao", "workset"]},
        "Família original Aurion; fabricante só com fonte/data/licença",
        {"origem": "paramétrica própria", "proxy_viewport": True, "render_detalhado": True},
        {"tipos": len(tipos), "guid_deterministico": _h([nome, tipos]),
         "preco": "fora da família; Saturno SINAPI por UF"},
        {"Todas": "instâncias federadas", "Saturno": "quantitativo por tipo"})

def mep_climatizacao(e):
    e = e or {}; area = _pos(e, "area_m2", 120); carga = _pos(e, "carga_w_m2", 120)
    total_kw = area * carga / 1000
    return _base("MEP", {"familia": "Climatização/incêndio paramétrico", "area_m2": area},
        "NBR 16401 climatização / IT bombeiros local (referência; RT confirma)",
        {"carga_w_m2": carga, "fonte": "premissa declarada"},
        {"carga_termica_kw": round(total_kw, 2), "tr": round(total_kw / 3.517, 2),
         "hidrantes_ensaio": max(1, math.ceil(area / 600))},
        {"Jupiter": "alimentação", "Vesta": "forro/rota fuga", "Saturno": "quantitativo"})

FERRAMENTAS = {
    "disc.vesta-ambiente": ("Vesta", "Ambiente/iluminação", vesta_ambiente, {}),
    "disc.lares-cozinha": ("Lares", "Cozinha planejada", lares_mobiliario, {}),
    "disc.flora-canteiro": ("Flora", "Canteiro/plantio", flora_canteiro, {}),
    "disc.naiade-piscina": ("Naiade", "Piscina/filtro", naiade_piscina, {}),
    "disc.topos-terraplenagem": ("Topos", "Terraplenagem", topos_terraplenagem, {}),
    "disc.vulcano-viga": ("Vulcano", "Viga ELU ensaio", vulcano_viga, {}),
    "disc.jupiter-eletrico": ("Jupiter", "Projeto elétrico completo", jupiter_eletrico, {}),
    "disc.netuno-reserva": ("Netuno", "Reserva/consumo", netuno_hidraulico, {}),
    "disc.apolo-fv": ("Apolo", "Fotovoltaico", apolo_fotovoltaico, {"fonte_irradiacao": "ensaio declarado; confirmar atlas local"}),
    "disc.stadium-quadra": ("Stadium", "Quadra/drenagem", stadium_quadra, {}),
    "disc.saturno-orcamento": ("Saturno", "Orçamento SINAPI por UF", saturno_orcamento, {}),
    "disc.mercurio-clash": ("Mercurio", "Clash federado", mercurio_clash, {}),
    "disc.minerva-consulta": ("Minerva", "Consulta com abstenção", minerva_consulta, {"pergunta": "Qual a seção mínima do circuito?"}),
    "disc.hermes-pacote": ("Hermes", "Pacote de entrega", hermes_comunicacao, {}),
    "disc.muros-contencao": ("Muros", "Contenção/empuxo", muros_contencao, {}),
    "disc.normas-folha": ("Normas", "Folhas/selo honesto", normas_folha, {}),
    "disc.biblioteca-familia": ("Biblioteca", "Família paramétrica", biblioteca_familia, {}),
    "disc.mep-climatizacao": ("MEP", "Climatização/incêndio", mep_climatizacao, {}),
}

def executar(fid, entrada):
    if fid not in FERRAMENTAS: raise KeyError(fid)
    return FERRAMENTAS[fid][2](entrada or FERRAMENTAS[fid][3])
